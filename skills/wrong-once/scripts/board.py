#!/usr/bin/env python3
"""Wrong Once board: the rules card as a page with switches, on this computer only.

Listens on 127.0.0.1 with a secret address made at each start. Saves to rules.json.
"""
import argparse
import hmac
import http.server
import json
import secrets
import sys
import webbrowser
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ledger  # noqa: E402
import rules  # noqa: E402

PAGE = HERE.parent / "assets" / "board.html"


def snapshot(folder):
    data, events = rules.read(folder), rules.seen(folder)
    return {**data, "study": {r["id"]: rules.study(events, r["id"]) for r in data["rules"]}}


def handler(folder, key, port):
    class Board(http.server.BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def reply(self, code, body, kind="application/json"):
            body = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            for name, value in (("Content-Type", kind + "; charset=utf-8"), ("Content-Length", str(len(body))), ("Cache-Control", "no-store"),
                                ("X-Frame-Options", "DENY"), ("Referrer-Policy", "no-referrer"), ("X-Content-Type-Options", "nosniff")):
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(body)

        def allowed(self):
            """Only this page: right host (no DNS tricks) and right secret."""
            host = self.headers.get("Host", "")
            return host in (f"127.0.0.1:{port()}", f"localhost:{port()}") and hmac.compare_digest(self.path.split("/")[1], key)

        def guarded(self, work):
            try:
                self.reply(200, work())
            except SystemExit:
                self.reply(400, {"error": "The card was not saved: a field is not valid. See the terminal."})
            except (ValueError, KeyError, TypeError) as error:
                self.reply(400, {"error": str(error)[:200]})

        def do_GET(self):
            if not self.allowed():
                return self.reply(404, {"error": "not found"})
            if self.path == f"/{key}/":
                return self.reply(200, PAGE.read_bytes(), "text/html")
            if self.path == f"/{key}/card":
                return self.guarded(lambda: snapshot(folder))
            self.reply(404, {"error": "not found"})

        def do_POST(self):
            size = int(self.headers.get("Content-Length") or 0)
            if not self.allowed() or self.path != f"/{key}/card" or size > 1_000_000 or self.headers.get("Content-Type") != "application/json":
                return self.reply(404, {"error": "not found"})
            sent = json.loads(self.rfile.read(size) or b"{}")

            def save():
                now = rules.read(folder)
                if sent.get("rev") != now["rev"]:
                    raise ValueError("The card changed somewhere else. It was read again: repeat your change.")
                for r in sent["rules"]:
                    if rules.problem(r):
                        raise ValueError(f"{r.get('id')}: {rules.problem(r)}")
                rules.write({"rev": now["rev"], "night": {**now["night"], **sent["night"]}, "rules": sent["rules"]}, folder)
                return snapshot(folder)
            self.guarded(save)
    return Board


def serve(folder, number=0):
    key = secrets.token_urlsafe(18)
    server = None
    server = http.server.ThreadingHTTPServer(("127.0.0.1", number), handler(folder, key, lambda: server.server_address[1]))
    return server, f"http://127.0.0.1:{server.server_address[1]}/{key}/"


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--port", type=int, default=0)
    p.add_argument("--no-open", action="store_true", help="print the address, do not open the browser")
    a = p.parse_args()
    folder = ledger.home()
    if not (folder / "ledger.jsonl").exists():
        ledger.stop("no ledger here. Run 'ledger.py init' first.")
    server, address = serve(folder, a.port)
    print(f"The card is open at {address}\nStop it with Ctrl+C.", flush=True)
    if not a.no_open:
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
