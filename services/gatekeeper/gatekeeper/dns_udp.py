import socket
import threading
from typing import Tuple

from .health import current_backend, mark_primary_success, mark_primary_failure
from .rate_limit import allow


def forward_udp(data: bytes, client_addr: Tuple[str, int], server_sock: socket.socket) -> None:
    host, port, backend_name = current_backend()
    if host is None:
        print(f"[gatekeeper] no server available for UDP query from {client_addr[0]}")
        return

    is_primary = backend_name == "primary"

    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(2.0)
        s.sendto(data, (host, port))
        resp, _ = s.recvfrom(65535)
        server_sock.sendto(resp, client_addr)

        if is_primary:
            mark_primary_success()
        print(f"[gatekeeper] UDP query routed to {backend_name} for client {client_addr[0]}")
    except Exception:
        if is_primary:
            mark_primary_failure()
    finally:
        try:
            s.close()
        except Exception:
            pass


def udp_server(bind_addr=("0.0.0.0", 53)) -> None:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(bind_addr)
    print(f"Gatekeeper UDP listening on {bind_addr}")
    while True:
        try:
            data, addr = sock.recvfrom(65535)
        except Exception:
            continue

        ip = addr[0]
        if not allow(ip):
            continue

        threading.Thread(
            target=forward_udp,
            args=(data, addr, sock),
            daemon=True,
        ).start()
