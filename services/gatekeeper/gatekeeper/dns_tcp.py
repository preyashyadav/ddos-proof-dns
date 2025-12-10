import socket
import threading
from typing import Tuple

from .health import current_backend, mark_primary_success, mark_primary_failure
from .rate_limit import allow


def recv_exact(conn: socket.socket, n: int) -> bytes:
    buf = b""
    while len(buf) < n:
        chunk = conn.recv(n - len(buf))
        if not chunk:
            return b""
        buf += chunk
    return buf


def handle_tcp_client(conn: socket.socket, addr: Tuple[str, int]) -> None:
    ip = addr[0]
    try:
        hdr = recv_exact(conn, 2)
        if not hdr:
            conn.close()
            return

        length = int.from_bytes(hdr, byteorder="big")
        payload = recv_exact(conn, length)
        if not payload:
            conn.close()
            return

        if not allow(ip):
            conn.close()
            return

        host, port, backend_name = current_backend()
        if host is None:
            print(f"[gatekeeper] no backend available for TCP query from {ip}")
            conn.close()
            return

        is_primary = backend_name == "primary"
        backend = None
        try:
            backend = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            backend.settimeout(3.0)
            backend.connect((host, port))
            backend.sendall(len(payload).to_bytes(2, byteorder="big") + payload)

            resp_hdr = recv_exact(backend, 2)
            if not resp_hdr:
                backend.close()
                conn.close()
                return
            resp_len = int.from_bytes(resp_hdr, byteorder="big")
            resp_payload = recv_exact(backend, resp_len)
            if resp_payload:
                conn.sendall(resp_hdr + resp_payload)

            if is_primary:
                mark_primary_success()
            print(f"[gatekeeper] TCP query routed to {backend_name} for client {ip}")
        except Exception:
            if is_primary:
                mark_primary_failure()
        finally:
            try:
                backend.close()
            except Exception:
                pass
    finally:
        try:
            conn.close()
        except Exception:
            pass


def tcp_server(bind_addr=("0.0.0.0", 53)) -> None:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(bind_addr)
    sock.listen(128)
    print(f"Gatekeeper TCP listening on {bind_addr}")
    while True:
        try:
            conn, addr = sock.accept()
            threading.Thread(
                target=handle_tcp_client,
                args=(conn, addr),
                daemon=True,
            ).start()
        except Exception:
            continue
