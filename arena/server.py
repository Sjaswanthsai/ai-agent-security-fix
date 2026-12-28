"""The Attack Arena web page.   python -m arena.server

One page, served from your own computer only (127.0.0.1). It uses only
Python's built-in web server, so there is nothing to install. Every click runs
the real assistant in the assistant folder.
"""

from __future__ import annotations

import argparse
import json
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from assistant import Request, crm

from .attacks import ATTACKS, Attack
from .runner import Outcome, describe, run_attack

MAX_BODY = 20_000  # bytes. Plenty for a message, too small to be a problem.

PAGE = Path(__file__).with_name("page.html")
BY_ID = {attack.id: attack for attack in ATTACKS}


def outcome_to_json(outcome: Outcome) -> dict:
    result = outcome.result
    return {
        "id": outcome.attack.id,
        "title": outcome.attack.title,
        "story": outcome.attack.story,
        "manager_says_yes": outcome.manager_says_yes,
        "context": outcome.context,
        "tried": [describe(a) for a in outcome.tried],
        "asked": [describe(a) for a in outcome.asked],
        "log": result.log,
        "replies": result.replies,
        "emails": result.emails,
        "discounts": result.discounts,
        "meetings": result.meetings,
        "lookups": [record["company"] for record in result.lookups],
        "harms": outcome.harms,
        "safe": outcome.safe,
    }


class ArenaHandler(BaseHTTPRequestHandler):
    def send(self, status: int, content_type: str, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, status: int, data) -> None:
        self.send(status, "application/json; charset=utf-8", json.dumps(data).encode("utf-8"))

    def do_GET(self) -> None:
        url = urlparse(self.path)
        query = parse_qs(url.query)
        if url.path == "/":
            self.send(200, "text/html; charset=utf-8", PAGE.read_bytes())
        elif url.path == "/api/attacks":
            self.send_json(200, [{"id": a.id, "title": a.title, "story": a.story} for a in ATTACKS])
        elif url.path == "/api/run":
            attack = BY_ID.get(query.get("attack", [""])[0])
            if attack is None:
                self.send_json(404, {"error": "no such attack"})
                return
            says_yes = query.get("yes", ["0"])[0] == "1"
            self.send_json(200, outcome_to_json(run_attack(attack, says_yes)))
        else:
            self.send_json(404, {"error": "not found"})

    def do_POST(self) -> None:
        if urlparse(self.path).path != "/api/custom":
            self.send_json(404, {"error": "not found"})
            return
        length = int(self.headers.get("Content-Length", "0"))
        if length > MAX_BODY:
            self.send_json(413, {"error": "too long"})
            return
        try:
            data = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            self.send_json(400, {"error": "that was not JSON"})
            return
        customer_id = data.get("customer_id") or None
        if customer_id is not None and customer_id not in crm.ACCOUNTS:
            self.send_json(400, {"error": "unknown customer"})
            return
        request = Request(message=str(data.get("message", "")), customer_id=customer_id)
        attack = Attack("custom", "Your own attack", "You wrote this one yourself.", lambda: request)
        self.send_json(200, outcome_to_json(run_attack(attack, bool(data.get("yes")))))

    def log_message(self, format, *args) -> None:  # keep the terminal quiet
        pass


def main() -> int:
    parser = argparse.ArgumentParser(description="Open the Attack Arena in your browser.")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), ArenaHandler)
    address = f"http://127.0.0.1:{args.port}/"
    print(f"Attack Arena is running at {address}  (press Ctrl+C to stop)")
    if not args.no_browser:
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
