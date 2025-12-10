import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .health import (
    get_status,
    set_primary_manual_down,
    set_secondary_manual_down,
)
from .rate_limit import get_counters


class ControlHandler(BaseHTTPRequestHandler):
    def _send_json(self, obj, status=200):
        data = json.dumps(obj).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, fmt, *args):
        print(f"[gatekeeper-http] {self.address_string()} - {fmt % args}")

    def do_GET(self):
        if self.path == "/metrics":
            status = get_status()
            counters = get_counters()
            self._send_json({**counters, **status})
            return

        self._send_json({"error": "not_found"}, status=404)

    def do_POST(self):
        if self.path == "/control/primary/down":
            set_primary_manual_down(True)
            self._send_json({"ok": True, "primary_manual_down": True})
            return

        if self.path == "/control/primary/up":
            set_primary_manual_down(False)
            self._send_json({"ok": True, "primary_manual_down": False})
            return

        if self.path == "/control/secondary/down":
            set_secondary_manual_down(True)
            self._send_json({"ok": True, "secondary_manual_down": True})
            return

        if self.path == "/control/secondary/up":
            set_secondary_manual_down(False)
            self._send_json({"ok": True, "secondary_manual_down": False})
            return

        self._send_json({"error": "not_found"}, status=404)


def http_control_server(bind_addr=("0.0.0.0", 8081)) -> None:
    httpd = ThreadingHTTPServer(bind_addr, ControlHandler)
    print(f"Gatekeeper HTTP control listening on {bind_addr}")
    httpd.serve_forever()
