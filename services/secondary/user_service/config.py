import os

NODE_ROLE = os.environ.get("NODE_ROLE", "unknown")
PORT = int(os.environ.get("USER_SERVICE_PORT", "8080"))

DEFAULT_PEER = "secondary" if NODE_ROLE == "primary" else "primary"
PEER_HOST = os.environ.get("PEER_HOST", DEFAULT_PEER)
PEER_PORT = int(os.environ.get("PEER_PORT", "8080"))

REPL_INTERVAL = float(os.environ.get("REPL_INTERVAL", "5.0"))

DEFAULT_REPLICATION_MODE = os.environ.get("REPLICATION_MODE", "axfr").lower()
