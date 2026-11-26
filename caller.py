import re
import unicodedata

import phonenumbers
from phonenumbers import PhoneNumberType, carrier, geocoder


def inspect_caller(value, language):
    value = unicodedata.normalize("NFKC", value).strip()
    value = "".join(str(unicodedata.decimal(char, char)) for char in value
                    if unicodedata.category(char) != "Cf")
    if not re.fullmatch(r"\+?[\d ().-]{3,48}", value):
        return None
    compact = re.sub(r"[ ().-]", "", value)
    if compact.startswith("00"):
        compact = "+" + compact[2:]
    elif compact.startswith("971") and len(compact) in (11, 12):
        compact = "+" + compact
    try:
        number = phonenumbers.parse(compact, "AE")
    except phonenumbers.NumberParseException:
        return None
    formatted = phonenumbers.format_number(number, phonenumbers.PhoneNumberFormat.INTERNATIONAL)
    valid = phonenumbers.is_valid_number(number)
    region = phonenumbers.region_code_for_number(number)
    countries = {"ar": "الإمارات العربية المتحدة", "ur": "متحدہ عرب امارات", "en": "United Arab Emirates"}
    country = countries[language] if region == "AE" else (
        geocoder.country_name_for_number(number, language) if valid else ""
    )
    line = {
        PhoneNumberType.FIXED_LINE: "Landline",
        PhoneNumberType.MOBILE: "Mobile",
        PhoneNumberType.FIXED_LINE_OR_MOBILE: "Landline or mobile",
        PhoneNumberType.TOLL_FREE: "Toll-free",
        PhoneNumberType.PREMIUM_RATE: "Premium rate",
        PhoneNumberType.VOIP: "VoIP",
    }.get(phonenumbers.number_type(number), "Unknown")
    original_carrier = carrier.name_for_valid_number(number, language) if valid else ""
    return {"number": formatted, "valid": valid, "country": country, "line": line,
            "carrier": original_carrier}
