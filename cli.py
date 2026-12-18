"""Command-line entry point for the spam-risk classifier."""

import argparse
from email import policy
from email.parser import BytesParser
import json
import os
from pathlib import Path
import sys

from integrations import fetch_gmail, fetch_outlook
from spam_detector import classify_email


def _read_eml(path):
    message = BytesParser(policy=policy.default).parsebytes(Path(path).read_bytes())
    body_parts = []
    parts = message.walk() if message.is_multipart() else (message,)
    for part in parts:
        if part.get_content_type() == "text/plain" and part.get_content_disposition() != "attachment":
            content = part.get_content()
            if isinstance(content, str):
                body_parts.append(content)
    return {
        "subject": str(message.get("subject", "")),
        "sender": str(message.get("from", "")),
        "body": "\n".join(body_parts),
    }


def _format_result(message):
    result = classify_email(
        message.get("subject", ""), message.get("sender", ""), message.get("body", "")
    )
    return {
        "subject": message.get("subject", ""),
        "sender": message.get("sender", ""),
        **result,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check an email for common spam signals.")
    parser.add_argument("text", nargs="?", help="Email body text (or read from stdin)")
    parser.add_argument("--subject", default="", help="Email subject")
    parser.add_argument("--sender", default="", help="Email sender")
    parser.add_argument("--file", help="Read a plain-text or .eml message from a file")
    parser.add_argument("--gmail", action="store_true", help="Check recent Gmail inbox messages")
    parser.add_argument("--outlook", action="store_true", help="Check recent Outlook messages")
    parser.add_argument("--limit", type=int, default=10, help="Maximum mailbox messages to check")
    args = parser.parse_args(argv)

    if args.gmail and args.outlook:
        parser.error("Choose either --gmail or --outlook.")
    if args.limit < 1 or args.limit > 100:
        parser.error("--limit must be between 1 and 100.")
    if (args.gmail or args.outlook) and (args.file or args.text or args.subject or args.sender):
        parser.error("Mailbox mode cannot be combined with a local message.")

    if args.gmail or args.outlook:
        provider, env_name, fetch = (
            ("Gmail", "GMAIL_ACCESS_TOKEN", fetch_gmail)
            if args.gmail
            else ("Outlook", "MICROSOFT_GRAPH_ACCESS_TOKEN", fetch_outlook)
        )
        token = os.environ.get(env_name)
        if not token:
            parser.error(f"Set {env_name} to a read-only OAuth access token for {provider}.")
        messages = fetch(token, args.limit)
        results = [_format_result(message) for message in messages]
        print(json.dumps(results, indent=2, ensure_ascii=False))
        return 0

    if args.file:
        path = Path(args.file)
        message = _read_eml(path) if path.suffix.lower() == ".eml" else {
            "subject": args.subject,
            "sender": args.sender,
            "body": path.read_text(encoding="utf-8"),
        }
    else:
        body = args.text
        if body is None:
            if sys.stdin.isatty():
                parser.error("Provide message text, --file, or pipe email text on stdin.")
            body = sys.stdin.read()
        message = {"subject": args.subject, "sender": args.sender, "body": body}
    print(json.dumps(_format_result(message), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        raise SystemExit(1) from error
