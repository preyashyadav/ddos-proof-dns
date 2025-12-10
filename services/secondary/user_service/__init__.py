import threading

from .http_server import run_server
from .replication import bootstrap_from_peer, replication_loop
from .config import NODE_ROLE


def start() -> None:
    threading.Thread(target=bootstrap_from_peer, daemon=True).start()
    threading.Thread(target=replication_loop, daemon=True).start()
    run_server()


if __name__ == "__main__":
    start()
