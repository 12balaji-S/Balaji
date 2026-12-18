"""Local web interface for the spam-risk classifier."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path

from spam_detector import classify_email


_PAGE = Path(__file__).with_name("index.html")
_MAX_REQUEST_BYTES = 100_000


class SpamHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/":
            self.send_error(404)
            return
        page = _PAGE.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(page)))
        self.end_headers()
        self.wfile.write(page)

    def do_POST(self):
        if self.path != "/api/classify":
            self.send_error(404)
            return
        if self.headers.get("Content-Type", "").split(";", 1)[0].strip() != "application/json":
            self._json_response(415, {"error": "Content-Type must be application/json."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._json_response(400, {"error": "Invalid Content-Length."})
            return
        if length < 1 or length > _MAX_REQUEST_BYTES:
            self._json_response(413, {"error": "Request must be between 1 and 100000 bytes."})
            return
        try:
            data = json.loads(self.rfile.read(length))
        except (json.JSONDecodeError, UnicodeDecodeError):
            self._json_response(400, {"error": "Request body must be valid JSON."})
            return
        if not isinstance(data, dict) or any(
            not isinstance(data.get(field, ""), str) for field in ("subject", "sender", "body")
        ):
            self._json_response(400, {"error": "subject, sender, and body must be strings."})
            return
        result = classify_email(data.get("subject", ""), data.get("sender", ""), data.get("body", ""))
        self._json_response(200, result)

    def _json_response(self, status, payload):
        response = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(response)))
        self.end_headers()
        self.wfile.write(response)

    def log_message(self, format, *args):
        return


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 8000), SpamHandler)
    print("Spam detector available at http://127.0.0.1:8000 (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
