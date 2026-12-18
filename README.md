# Spam Mail Detection System

A dependency-free Python prototype that checks email text for common spam and phishing signals. It includes a local web form, a CLI, and opt-in read-only Gmail and Outlook mailbox checks. No email is changed or stored.

## Run the web app

```bash
python3 app.py
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). The server binds to localhost only; do not expose it directly to the internet.

## Use the CLI

```bash
python3 cli.py "Please review the meeting agenda"
python3 cli.py --subject "Invoice" --sender "billing@example.com" "Please see the attached invoice."
python3 cli.py --file message.eml
cat message.txt | python3 cli.py
```

Results are JSON with a `label`, a 0–10 `risk_score`, and the signals that affected the score.

## Gmail and Outlook

Mailbox checks are explicitly invoked and read recent inbox messages only. The app does not perform OAuth login or store credentials: obtain an OAuth access token using your provider's approved OAuth flow, then supply it through an environment variable.

For Gmail, enable the Gmail API and request the read-only `https://www.googleapis.com/auth/gmail.readonly` scope:

```bash
export GMAIL_ACCESS_TOKEN="your-short-lived-access-token"
python3 cli.py --gmail --limit 10
```

For Microsoft 365 / Outlook, register an app and obtain a Microsoft Graph delegated `Mail.Read` access token:

```bash
export MICROSOFT_GRAPH_ACCESS_TOKEN="your-short-lived-access-token"
python3 cli.py --outlook --limit 10
```

Tokens are sent only to the corresponding provider API and are not printed or persisted by this program. Use a short-lived token and avoid putting it directly in shell history.

## How detection works

The shared classifier uses transparent heuristics: suspicious account/prize language, requests for sensitive information, URL shorteners, direct-IP and internationalized-domain links, excessive capitalization, and repeated exclamation marks. A score of 0–1 is `not_spam`, 2–4 is `suspicious`, and 5–10 is `spam`. Scores are not probabilities, and the rules are not a trained or calibrated model; benign emails can be flagged and novel spam can be missed. Review results before acting on them.

## Design

The browser and CLI both call `spam_detector.classify_email`, keeping classification behavior consistent. `app.py` provides a localhost-only JSON endpoint and static form without dependencies or message persistence. `cli.py` accepts pasted text, standard input, plain-text files, `.eml` files, or explicit mailbox mode. `integrations.py` reads messages through Gmail API or Microsoft Graph using the supplied token; it does not mark, delete, move, or send messages. The rule-based approach is intentionally easy to inspect and extend, but is a prototype rather than a replacement for a trained production spam filter.

Run the focused tests with:

```bash
python3 -m unittest
```
