import threading

from .config import NODE_ROLE, DEFAULT_REPLICATION_MODE

STATE_LOCK = threading.Lock()
STATE = {
    "node": NODE_ROLE,
    "version": 0,
    "users": {},
}

MODE_LOCK = threading.Lock()
REPLICATION_MODE = DEFAULT_REPLICATION_MODE


def get_replication_mode() -> str:
    with MODE_LOCK:
        return REPLICATION_MODE


def set_replication_mode(mode: str) -> None:
    global REPLICATION_MODE
    mode = mode.lower()
    if mode not in ("axfr", "ixfr"):
        raise ValueError("invalid mode")
    with MODE_LOCK:
        REPLICATION_MODE = mode
    print(f"[user-service:{NODE_ROLE}] replication mode set to {REPLICATION_MODE}")
