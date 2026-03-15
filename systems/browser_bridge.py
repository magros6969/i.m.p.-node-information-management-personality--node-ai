from __future__ import annotations

import json
import queue
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class BrowserBridge:
    def __init__(self, host: str = "127.0.0.1", port: int = 48765):
        self.host = host
        self.port = int(port)
        self.queue: "queue.Queue[dict]" = queue.Queue(maxsize=200)
        self.server = None
        self.thread = None
        self.running = False

    def _make_handler(self):
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def do_OPTIONS(self):
                self.send_response(204)
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Access-Control-Allow-Headers", "Content-Type")
                self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
                self.end_headers()

            def do_POST(self):
                if self.path != "/activity":
                    self.send_response(404)
                    self.end_headers()
                    return
                length = int(self.headers.get("Content-Length", "0") or 0)
                raw = self.rfile.read(length) if length > 0 else b"{}"
                try:
                    payload = json.loads(raw.decode("utf-8"))
                except Exception:
                    payload = {}
                event = {
                    "title": str(payload.get("title", "") or ""),
                    "url": str(payload.get("url", "") or ""),
                    "hostname": str(payload.get("hostname", "") or ""),
                    "category": str(payload.get("category", "browser") or "browser"),
                    "site_hint": str(payload.get("site_hint", "web") or "web"),
                    "selection": str(payload.get("selection", "") or "")[:1200],
                    "excerpt": str(payload.get("excerpt", "") or "")[:2400],
                    "browser": True,
                    "changed": True,
                    "source": "extension",
                }
                while outer.queue.qsize() > 50:
                    try:
                        outer.queue.get_nowait()
                    except queue.Empty:
                        break
                try:
                    outer.queue.put_nowait(event)
                except queue.Full:
                    pass
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(b'{"ok":true}')

            def log_message(self, *_args):
                return

        return Handler

    def start(self):
        if self.running:
            return True
        try:
            self.server = ThreadingHTTPServer((self.host, self.port), self._make_handler())
        except OSError:
            return False
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.running = True
        return True

    def stop(self):
        if not self.running:
            return
        try:
            self.server.shutdown()
            self.server.server_close()
        except Exception:
            pass
        self.server = None
        self.thread = None
        self.running = False

    def poll_event(self):
        try:
            return self.queue.get_nowait()
        except queue.Empty:
            return None
