import unittest

from spam_detector import classify_email


class ClassifyEmailTests(unittest.TestCase):
    def test_suspicious_phishing_message_reports_signals(self):
        result = classify_email(
            "URGENT action required!!!",
            "Support",
            "Verify your account and confirm your password at https://bit.ly/account",
        )
        self.assertEqual(result["label"], "spam")
        self.assertGreaterEqual(result["risk_score"], 5)
        self.assertIn("Requests for sensitive information", result["reasons"])
        self.assertIn("Link uses a URL-shortening service", result["reasons"])

    def test_benign_message_has_low_risk(self):
        result = classify_email("Team lunch", "Alex <alex@example.com>", "See you at noon.")
        self.assertEqual(result["label"], "not_spam")
        self.assertEqual(result["risk_score"], 0)

    def test_single_low_signal_is_suspicious(self):
        result = classify_email(body="Review the agenda at https://bit.ly/agenda")
        self.assertEqual(result["label"], "suspicious")
        self.assertEqual(result["risk_score"], 2)

    def test_malformed_link_is_reported_instead_of_crashing(self):
        result = classify_email(body="Visit http://[invalid")
        self.assertEqual(result["label"], "suspicious")
        self.assertIn("Malformed link address", result["reasons"])

    def test_score_is_capped(self):
        message = " ".join(
            [
                "URGENT ACTION REQUIRED",
                "account suspended",
                "you have won a gift card",
                "confirm your password",
                "https://192.168.1.1",
                "https://bit.ly/claim",
            ]
        )
        result = classify_email(body=message + "!!!")
        self.assertEqual(result["risk_score"], 10)
        self.assertEqual(result["label"], "spam")


if __name__ == "__main__":
    unittest.main()
