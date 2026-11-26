import ipaddress
import os
import re
import sys
import webbrowser
from io import BytesIO
from getpass import getpass
from pathlib import Path
from threading import Timer
from urllib.parse import urlsplit

from flask import Flask, render_template, request
from PIL import Image, ImageOps, UnidentifiedImageError
from pypdf import PdfReader
from pypdf.errors import PyPdfError
from caller import inspect_caller
from cloud_ai import CloudAIError, review as cloud_review
from scam_guide import PATTERNS
from translations import LANGUAGES, STRINGS


app = Flask(__name__, template_folder=".")
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024 + 65536
FILE_LIMIT = 5 * 1024 * 1024
IMAGE_LIMIT = 8 * 1024 * 1024
TEXT_LIMIT = 20_000
SIGNALS = {
    "Urgency or threats": r"\burgent\b|act now|final notice|within \d+ hours?|account.{0,15}suspend|فوراً?|الحين|إيقاف|فوری|اکاؤنٹ بند",
    "Payment request": r"\b(?:pay(?:ment)?|wire transfer|gift card|crypto)\b|ادفع|حوّل|تحويل|ادائیگی|رقم بھیج",
    "Request involving sensitive information": r"\b(?:send|share|enter|give|provide|confirm).{0,45}\b(?:otp|pin|cvv|password|verification code|card number)\b|(?:أرسل|ارسل|شارك|أدخل|ادخل|عطنا).{0,30}(?:رمز التحقق|كلمة المرور|رقم البطاقة)|(?:پاس ورڈ|تصدیقی کوڈ|کارڈ نمبر).{0,18}(?:دیں|بھیج|بتائیں)",
    "Unexpected reward": r"\bfree\s+(?:ps5|playstation|iphone|gift card)\b|\byou(?:'ve| have)? won\b|جائزة مجانية|ربحت|مفت انعام|انعام جیت",
    "Overpayment or refund request": r"\boverpa(?:id|yment)\b|\b(?:refund|send (?:it |the money )?back) the (?:difference|extra)\b|refund the difference|أعد الفرق|رجّع الفرق|اضافی رقم واپس",
    "Remote access request": r"\b(?:install|download|open)\s+(?:the\s+)?(?:anydesk|teamviewer|a remote access app)\b|(?:نزّل|حمّل|ثبّت)\s+(?:برنامج\s+)?(?:التحكم عن بعد|anydesk)|(?:anydesk|ریموٹ ایکسس).{0,15}(?:انسٹال|ڈاؤن لوڈ)",
}
MODES = ("files", "text", "website", "screenshots", "phone")
POLICE_OFFICIAL_URL = "https://www.adpolice.gov.ae/"
POLICE_HOSTS = {"adpolice.ae", "www.adpolice.ae", "adpolice.gov.ae", "www.adpolice.gov.ae"}


def current_language():
    language = request.args.get("lang", "en")
    return language if language in LANGUAGES else "en"


def page(mode="files", status=200, **context):
    language = current_language()
    signals = context.get("file_signals") or context.get("warnings") or []
    sensitive = "Request involving sensitive information" in signals
    high = (sensitive and len(signals) >= 2
            or "Remote access request" in signals and len(signals) >= 2
            or "Overpayment or refund request" in signals and "Payment request" in signals
            or "Text before @ can disguise the actual hostname." in signals and len(signals) >= 2)
    risk = "high" if high else "caution" if signals else "none"
    return render_template(
        "index.html", mode=mode, modes=MODES, lang=language, languages=LANGUAGES,
        t=lambda key: STRINGS.get(key, {}).get(language, key),
        show_scam_alert=high, risk=risk,
        **context,
    ), status


def find_signals(text):
    findings = {}
    for label, pattern in SIGNALS.items():
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            findings[label] = match.group()[:110]
    links = re.finditer(r"https?://[^\s<>]+|(?<![@\w])(?:[a-z0-9-]+\.)+[a-z]{2,24}(?![\w@])", text, re.IGNORECASE)
    for match in links:
        address = match.group().rstrip(".,!?;)")
        try:
            host, warnings = inspect_url(address)
        except ValueError:
            continue
        if "Unexpected reward" in findings:
            findings.setdefault("Link in a prize offer", host)
        for warning in warnings:
            findings.setdefault(warning, host)
    return findings


def ai_result(evidence, signals, purpose="scan"):
    if request.form.get("use_cloud_ai") != "yes":
        return {}
    try:
        summary, _ = cloud_review(current_language(), evidence, signals, purpose=purpose)
    except CloudAIError as error:
        return {"cloud_error": str(error)}
    return {"cloud_summary": summary}


def inspect_url(value):
    if not value or len(value) > 2048 or re.search(r"[\s\\\x00-\x1f\x7f]", value):
        raise ValueError("Enter one valid website address, up to 2,048 characters.")
    parsed = urlsplit(value if "://" in value else "https://" + value)
    host = parsed.hostname
    if parsed.scheme not in {"http", "https"} or not host:
        raise ValueError("Enter an HTTP or HTTPS website address.")
    port = parsed.port
    warnings = []
    try:
        ipaddress.ip_address(host)
    except ValueError:
        host = host.rstrip(".").encode("idna").decode("ascii").lower()
        if "." not in host or len(host) > 253 or any(
            not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
            for label in host.split(".")
        ):
            raise ValueError("The hostname is missing or invalid.") from None
        if any(label.startswith("xn--") for label in host.split(".")):
            warnings.append("Internationalized domain. Compare its spelling with an official address.")
    else:
        warnings.append("The link points to an IP address.")
    if parsed.username is not None or parsed.password is not None:
        warnings.append("Text before @ can disguise the actual hostname.")
    if parsed.scheme == "http":
        warnings.append("The address uses unencrypted HTTP.")
    if host in {"bit.ly", "tinyurl.com", "t.co", "is.gd"}:
        warnings.append("A shortened link hides its destination.")
    if port is not None and port != (443 if parsed.scheme == "https" else 80):
        warnings.append("The link specifies a non-default port.")
    if host not in POLICE_HOSTS and any(domain in host for domain in ("adpolice.ae", "adpolice.gov.ae")):
        warnings.append("This hostname resembles an Abu Dhabi Police address. Use the official website instead.")
    return host, warnings


def extract_text(file):
    extension = Path(file.filename).suffix.lower()
    if extension == ".txt":
        return file.read().decode("utf-8-sig")[:TEXT_LIMIT]
    if extension != ".pdf":
        raise ValueError("Choose a PDF or UTF-8 TXT file.")
    reader = PdfReader(file.stream)
    if reader.is_encrypted:
        raise ValueError("Choose an unlocked PDF.")
    parts = []
    remaining = TEXT_LIMIT
    for page in reader.pages[:30]:
        text = (page.extract_text() or "")[:remaining]
        parts.append(text)
        remaining -= len(text)
        if remaining <= 0:
            break
    return "\n".join(parts)



@app.get("/")
@app.get("/<any(files,text,website,screenshots,phone):mode>")
def home(mode="files"):
    return page(mode)


@app.get("/scam-guide")
def scam_guide():
    return page("guide", patterns=PATTERNS)


@app.post("/text")
def analyze_text():
    mode = "text"
    text = request.form.get("text", "").strip()
    if not text or len(text) > TEXT_LIMIT:
        return page(mode, 400, message="Enter between 1 and 20,000 characters.")
    signals = find_signals(text)
    return page(mode, scanned=True, file_signals=signals, input_text=text,
                **ai_result(text, signals))


@app.post("/screenshots")
def scan_screenshot():
    if request.form.get("use_cloud_ai") != "yes":
        return page("screenshots", 400, message="Confirm that Google Gemini can receive the screenshot.")
    upload = request.files.get("image")
    if not upload or not upload.filename:
        return page("screenshots", 400, message="Choose a PNG, JPEG or WebP screenshot up to 8 MB.")
    raw = upload.stream.read(IMAGE_LIMIT + 1)
    if len(raw) > IMAGE_LIMIT:
        return page("screenshots", 413, message="Choose a PNG, JPEG or WebP screenshot up to 8 MB.")
    try:
        with Image.open(BytesIO(raw), formats=("PNG", "JPEG", "WEBP")) as image:
            if image.width * image.height > 24_000_000:
                raise ValueError("Screenshot dimensions too large")
            prepared = ImageOps.exif_transpose(image).convert("RGB")
            prepared.thumbnail((1800, 2400))
            buffer = BytesIO()
            prepared.save(buffer, format="JPEG", quality=92)
    except (OSError, ValueError, UnidentifiedImageError, Image.DecompressionBombError):
        return page("screenshots", 400, message="Choose a valid PNG, JPEG or WebP screenshot.")
    try:
        summary, text = cloud_review(current_language(), image=buffer.getvalue())
    except CloudAIError as error:
        return page("screenshots", 503, message=str(error))
    if not text:
        return page("screenshots", 422, message="No readable text was found. Try a clearer screenshot.")
    signals = find_signals(text)
    return page("screenshots", scanned=True, file_signals=signals,
                screenshot_excerpt=text, cloud_summary=summary)


@app.post("/phone")
def check_phone():
    value = request.form.get("phone", "").strip()
    notes = request.form.get("text", "").strip()
    caller = inspect_caller(value, current_language())
    if caller is None or len(notes) > TEXT_LIMIT:
        return page("phone", 400, message="Enter a UAE number or include the international calling code.",
                    input_phone=value[:48], input_text=notes[:TEXT_LIMIT])
    signals = find_signals(notes)
    if caller["line"] == "Premium rate":
        signals["Premium-rate number"] = ""
    if not caller["valid"]:
        signals["Number does not match the numbering plan"] = ""
    return page("phone", scanned=True, caller=caller, file_signals=signals,
                input_phone=value, input_text=notes, **(ai_result(notes, signals) if notes else {}))


@app.errorhandler(413)
def too_large(_error):
    if request.path == "/screenshots":
        return page("screenshots", 413, message="Choose a PNG, JPEG or WebP screenshot up to 8 MB.")
    return page(message="The upload is too large. Choose a file under 5 MB.", status=413)


@app.post("/scam/")
def detect_scam():
    file = request.files.get("file")
    if not file or not file.filename:
        return page(message="Choose a PDF or TXT file.", status=400)
    file.stream.seek(0, 2)
    size = file.stream.tell()
    file.stream.seek(0)
    if size > FILE_LIMIT:
        return too_large(None)
    try:
        text = extract_text(file)
    except UnicodeDecodeError:
        return page(message="Save the TXT file as UTF-8 and try again.", status=400)
    except PyPdfError:
        return page(message="This PDF could not be read.", status=400)
    except ValueError as error:
        return page(message=str(error), status=400)
    if not text.strip():
        return page(message="No readable text found. Image-only PDFs need OCR.", status=400)

    signals = find_signals(text)
    return page(scanned=True, file_signals=signals, **ai_result(text, signals))


@app.post("/predict")
def predict_url():
    value = request.form.get("url", "").strip()
    try:
        host, warnings = inspect_url(value)
    except ValueError as error:
        return page("website", 400, message=str(error), input_url=value[:2048])
    official_url = POLICE_OFFICIAL_URL if host in POLICE_HOSTS else None
    return page("website", hostname=host, warnings=warnings, input_url=value,
                official_url=official_url, official_match=bool(official_url and not warnings),
                **ai_result(host, warnings, purpose="website"))


@app.post("/reporting-help")
def reporting_help():
    language = current_language()
    def localized(key):
        return STRINGS.get(key, {}).get(language, key)

    question = request.form.get("question", "").strip()
    if request.form.get("use_cloud_ai") != "yes" or not 1 <= len(question) <= 500:
        return {"answer": localized("Enter a question and agree to send it to Gemini.")}, 400
    try:
        summary, _ = cloud_review(language, question, purpose="reporting")
    except CloudAIError as error:
        return {"answer": localized(str(error))}, 503
    if not summary:
        return {"answer": localized("Cloud AI is unavailable. Try again later.")}, 503
    return {"answer": summary}


if __name__ == "__main__":
    if "--cloud-key" in sys.argv and not os.environ.get("GEMINI_API_KEY"):
        os.environ["GEMINI_API_KEY"] = getpass("Gemini API key (hidden, Enter to skip): ").strip()
    if "--open" in sys.argv:
        Timer(1, webbrowser.open, args=("http://127.0.0.1:5001",)).start()
    app.run(host="127.0.0.1", port=5001)
