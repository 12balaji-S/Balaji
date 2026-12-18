import base64
import unittest
from unittest.mock import patch

import integrations


class MailboxIntegrationTests(unittest.TestCase):
    @patch("integrations._request_json")
    def test_gmail_message_is_extracted_without_modifying_mail(self, request_json):
        body = base64.urlsafe_b64encode(b"Please verify your account").decode().rstrip("=")
        request_json.side_effect = [
            {"messages": [{"id": "message-1"}]},
            {
                "payload": {
                    "headers": [
                        {"name": "Subject", "value": "Account notice"},
                        {"name": "From", "value": "sender@example.com"},
                    ],
                    "mimeType": "text/plain",
                    "body": {"data": body},
                }
            },
        ]

        result = integrations.fetch_gmail("token", 1)

        self.assertEqual(
            result,
            [
                {
                    "subject": "Account notice",
                    "sender": "sender@example.com",
                    "body": "Please verify your account",
                }
            ],
        )
        self.assertEqual(request_json.call_count, 2)

    @patch("integrations._request_json")
    def test_outlook_html_body_is_converted_to_text(self, request_json):
        request_json.return_value = {
            "value": [
                {
                    "subject": "Notice",
                    "from": {"emailAddress": {"address": "sender@example.com"}},
                    "body": {"contentType": "html", "content": "<p>Review <b>this</b></p>"},
                }
            ]
        }

        result = integrations.fetch_outlook("token", 1)

        self.assertEqual(result[0]["body"], "Review this")
        self.assertEqual(result[0]["sender"], "sender@example.com")
        self.assertIn("/me/mailFolders/inbox/messages?", request_json.call_args.args[0])


if __name__ == "__main__":
    unittest.main()
