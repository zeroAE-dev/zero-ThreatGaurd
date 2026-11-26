# zero ThreatGaurd

An unofficial scam-awareness demo in English, Arabic, and Urdu. Includes file, text, website, screenshot, and phone checks, plus the illustrated UAE Scam Guide.

## Why I built it

Scam messages often pressure people to pay, click a link, or share a verification code before they can think. I built this free demo to make those warning signs easier to spot, explain what to do next in plain language, and point people to official reporting channels in Abu Dhabi.

## How it works

- **Text and files:** Finds phrases that suggest urgency, payment demands, or requests for sensitive information. Files support PDF and UTF-8 TXT.
- **Websites:** Displays the actual hostname and detects misleading address formats. The curated UAE and international directory uses exact hostname matches and links to the organization's reference homepage. A website outside the directory can still be legitimate. The checker does not visit submitted links.
- **Screenshots:** With consent, Gemini reads the image and generates a short explanation. The app also applies its rules to Gemini’s transcription.
- **Phone:** Checks numbering format, line type, and original carrier when available. Optional call notes can reveal scam warning signs. The app has no access to police records.
- **UAE Scam Guide and reporting help:** Includes six illustrated examples, official Aman contact buttons, and an optional Gemini chatbot for reporting guidance.

The results are warning signs, not proof of fraud or a guarantee of safety. ThreatGaurd is an independent demo and does not file reports.

## Windows setup

Choose **Code → Download ZIP** on GitHub, extract it, and install Python 3.10 or newer. Double-click `Start-ThreatGuard.cmd` to start the app at http://127.0.0.1:5001.

## Free-tier cloud AI

Create a key in [Google AI Studio](https://aistudio.google.com/apikey) for a free-tier project with billing disabled. From PowerShell in the extracted folder, run:

```powershell
.\Start-ThreatGuard.cmd --cloud-key
```

Enter the key at the hidden prompt. It stays in the running server process for that session. A hosted Flask deployment can set `GEMINI_API_KEY` through its server-side secret settings. Keep the key out of GitHub.

Text, files, and call notes are sent to Gemini only if you select the checkbox. Screenshot scanning requires Gemini and sends the selected image after consent. Google says free-tier inputs may be used to improve its products. Use redacted material and see the [pricing and quota information](https://ai.google.dev/gemini-api/docs/pricing).

Website explanations send only the parsed hostname and local warning flags to Gemini after consent. The **Ask about reporting a scam** panel offers unofficial AI guidance with the same opt-in. The contact buttons open official reporting channels and work without AI. The chat cannot submit reports.

Basic checks for messages, PDF or UTF-8 TXT files, addresses, and phone numbers work without a key. Link checks inspect the address without opening it. Phone information comes from offline numbering data, which cannot verify the owner, spoofing, current carrier, or police reports.

## UAE Scam Guide

The illustrated scenarios are fictional. Check source links in each card and use [Abu Dhabi Police’s official contact page](https://www.adpolice.gov.ae/en/ContactUs) for reporting options. The result layout was informed by [TruthScan](https://github.com/camyngo/TruthScan).
