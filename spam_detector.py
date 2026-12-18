"""Explainable, dependency-free spam-risk checks for email text."""

import re
from urllib.parse import urlsplit


_PHRASES = {
    "Urgent account or security language": (
        "urgent action required",
        "immediate action",
        "account suspended",
        "verify your account",
        "password expires",
    ),
    "Prize or unsolicited money language": (
        "you have won",
        "claim your prize",
        "gift card",
        "free cash",
        "wire transfer",
    ),
    "Requests for sensitive information": (
        "social security number",
        "credit card details",
        "confirm your password",
        "bank details",
    ),
}
_URL_RE = re.compile(r"https?://[^\s<>()\"']+", re.IGNORECASE)
_SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "is.gd", "ow.ly"}


def classify_email(subject="", sender="", body=""):
    """Return a heuristic risk score, label, and the signals behind the result."""
    subject = str(subject or "")
    sender = str(sender or "")
    body = str(body or "")
    text = f"{subject}\n{sender}\n{body}"
    lowered = text.lower()
    score = 0
    reasons = []

    for reason, phrases in _PHRASES.items():
        if any(phrase in lowered for phrase in phrases):
            score += 2 if reason != "Requests for sensitive information" else 3
            reasons.append(reason)

    urls = _URL_RE.findall(text)
    hosts = []
    malformed_url = False
    for url in urls:
        try:
            host = (urlsplit(url).hostname or "").lower()
        except ValueError:
            malformed_url = True
        else:
            if host:
                hosts.append(host)
    if malformed_url:
        score += 2
        reasons.append("Malformed link address")
    if any(host in _SHORTENERS for host in hosts):
        score += 2
        reasons.append("Link uses a URL-shortening service")
    if any(re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}", host) for host in hosts):
        score += 3
        reasons.append("Link points directly to an IP address")
    if any("xn--" in host for host in hosts):
        score += 2
        reasons.append("Link contains an internationalized domain")

    letters = [char for char in subject + " " + body if char.isalpha()]
    if len(letters) >= 20 and sum(char.isupper() for char in letters) / len(letters) > 0.45:
        score += 1
        reasons.append("Unusually high use of capital letters")
    if (subject + body).count("!") >= 3:
        score += 1
        reasons.append("Repeated exclamation marks")

    score = min(score, 10)
    label = "spam" if score >= 5 else "suspicious" if score >= 2 else "not_spam"
    if not reasons:
        reasons.append("No common high-risk signals found")
    return {"label": label, "risk_score": score, "reasons": reasons}
