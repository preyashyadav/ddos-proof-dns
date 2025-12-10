import threading
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import ThreadingMixIn
from urllib.parse import urlparse

from .config import NODE_ROLE, PORT
from .state import STATE, STATE_LOCK, get_replication_mode, set_replication_mode
from .replication import replicate_delta_to_peer


class ThreadedHTTPServer(ThreadingMixIn, HTTPServer):
    daemon_threads = True


class UserHandler(BaseHTTPRequestHandler):
    def _send_json(self, obj, status=200):
        data = json.dumps(obj).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, fmt, *args):
        print(f"[user-service:{NODE_ROLE}] {self.address_string()} - {fmt % args}")

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/health":
            self._send_json({"status": "ok", "node": NODE_ROLE})
            return

        if path == "/state":
            with STATE_LOCK:
                self._send_json(STATE)
            return

        if path == "/control/replication-mode":
            self._send_json({"mode": get_replication_mode()})
            return

        if path.startswith("/user/"):
            user_id = path[len("/user/"):]
            with STATE_LOCK:
                user = STATE["users"].get(user_id)
            if user is None:
                self._send_json({"error": "not found", "id": user_id}, status=404)
            else:
                out = {"id": user_id}
                out.update(user)
                self._send_json(out)
            return

        self._send_json({"error": "not_found", "path": path}, status=404)

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/replicate/full":
            self.handle_full_replication()
            return

        if path == "/replicate/delta":
            self.handle_delta_replication()
            return

        if path == "/control/replication-mode":
            self.handle_set_mode()
            return

        if path.startswith("/user/"):
            self.handle_user_update(path)
            return

        self._send_json({"error": "invalid_path"}, status=404)

    def _read_json_body(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        body = self.rfile.read(length) if length > 0 else b"{}"
        try:
            return json.loads(body.decode("utf-8"))
        except Exception:
            return None

    def handle_user_update(self, path: str):
        user_id = path[len("/user/"):]
        payload = self._read_json_body()
        if payload is None:
            self._send_json({"error": "invalid_json"}, status=400)
            return

        with STATE_LOCK:
            user = STATE["users"].get(user_id, {})
            user.update(payload)
            user["updated_by"] = NODE_ROLE
            STATE["users"][user_id] = user
            STATE["version"] += 1
            version = STATE["version"]

        self._send_json(
            {
                "ok": True,
                "node": NODE_ROLE,
                "version": version,
                "id": user_id,
                "user": user,
            }
        )

        if NODE_ROLE == "primary":
            mode = get_replication_mode()
            if mode == "ixfr":
                threading.Thread(
                    target=replicate_delta_to_peer,
                    args=(user_id, user, version),
                    daemon=True,
                ).start()

    def handle_full_replication(self):
        payload = self._read_json_body()
        if payload is None:
            self._send_json({"error": "invalid_json"}, status=400)
            return

        version = payload.get("version")
        users = payload.get("users")
        if not isinstance(version, int) or not isinstance(users, dict):
            self._send_json({"error": "invalid_payload"}, status=400)
            return

        with STATE_LOCK:
            if version >= STATE["version"]:
                STATE["version"] = version
                STATE["users"] = users
                STATE["node"] = NODE_ROLE

        self._send_json(
            {
                "ok": True,
                "mode": get_replication_mode(),
                "applied_version": STATE["version"],
            }
        )

    def handle_delta_replication(self):
        payload = self._read_json_body()
        if payload is None:
            self._send_json({"error": "invalid_json"}, status=400)
            return

        user_id = payload.get("id")
        user = payload.get("user")
        version = payload.get("version")

        if not isinstance(user_id, str) or not isinstance(user, dict) or not isinstance(
            version, int
        ):
            self._send_json({"error": "invalid_payload"}, status=400)
            return

        with STATE_LOCK:
            if version >= STATE["version"]:
                STATE["users"][user_id] = user
                STATE["version"] = version

        self._send_json({"ok": True, "applied_version": STATE["version"]})

    def handle_set_mode(self):
        payload = self._read_json_body()
        if payload is None:
            self._send_json({"error": "invalid_json"}, status=400)
            return

        mode = str(payload.get("mode", "")).lower()
        if mode not in ("axfr", "ixfr"):
            self._send_json({"error": "invalid_mode"}, status=400)
            return

        try:
            set_replication_mode(mode)
        except ValueError:
            self._send_json({"error": "invalid_mode"}, status=400)
            return

        self._send_json({"ok": True, "mode": mode})


def run_server() -> None:
    server = ThreadedHTTPServer(("0.0.0.0", PORT), UserHandler)
    print(
        f"[user-service:{NODE_ROLE}] listening on 0.0.0.0:{PORT}, "
        f"mode={get_replication_mode()}"
    )
    server.serve_forever()
