"""Read-only Gmail API and Microsoft Graph mailbox access."""

import base64
import json
from html.parser import HTMLParser
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


class _TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def _plain_text(html):
    parser = _TextExtractor()
    parser.feed(html)
    return " ".join(" ".join(parser.parts).split())


def _request_json(url, access_token):
    request = Request(
        url,
        headers={
            "Authorization": f"Bearer {access_token}",
            "Accept": "application/json",
        },
    )
    try:
        with urlopen(request, timeout=20) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Mailbox API returned HTTP {error.code}: {detail[:500]}") from error
    except URLError as error:
        raise RuntimeError(f"Could not reach mailbox API: {error.reason}") from error


def _gmail_text(payload):
    if payload.get("mimeType") == "text/plain" and payload.get("body", {}).get("data"):
        encoded = payload["body"]["data"]
        return base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4)).decode(
            "utf-8", errors="replace"
        )
    for part in payload.get("parts", []):
        text = _gmail_text(part)
        if text:
            return text
    return ""


def fetch_gmail(access_token, limit):
    query = urlencode({"maxResults": limit, "q": "in:inbox"})
    listing = _request_json(f"https://gmail.googleapis.com/gmail/v1/users/me/messages?{query}", access_token)
    messages = []
    for item in listing.get("messages", []):
        message = _request_json(
            f"https://gmail.googleapis.com/gmail/v1/users/me/messages/{item['id']}?format=full",
            access_token,
        )
        headers = {
            header["name"].lower(): header["value"]
            for header in message.get("payload", {}).get("headers", [])
        }
        messages.append(
            {
                "subject": headers.get("subject", ""),
                "sender": headers.get("from", ""),
                "body": _gmail_text(message.get("payload", {})) or message.get("snippet", ""),
            }
        )
    return messages


def fetch_outlook(access_token, limit):
    query = urlencode(
        {
            "$top": limit,
            "$select": "subject,from,body,bodyPreview",
            "$orderby": "receivedDateTime desc",
        }
    )
    response = _request_json(
        f"https://graph.microsoft.com/v1.0/me/mailFolders/inbox/messages?{query}", access_token
    )
    messages = []
    for item in response.get("value", []):
        body = item.get("body", {}).get("content", "") or item.get("bodyPreview", "")
        if item.get("body", {}).get("contentType", "").lower() == "html":
            body = _plain_text(body)
        messages.append(
            {
                "subject": item.get("subject", ""),
                "sender": item.get("from", {}).get("emailAddress", {}).get("address", ""),
                "body": body,
            }
        )
    return messages
