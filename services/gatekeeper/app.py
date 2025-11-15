import socket, threading, time
from collections import defaultdict
from dnslib import DNSRecord

BACKEND_HOST = "primary"
BACKEND_PORT = 53

RATE = 100.0
BURST = 200.0
TOKENS = defaultdict(lambda: [BURST, time.time()])
TOKENS_LOCK = threading.Lock()


TOTAL = 0
DROPPED = 0
LAST_SUMMARY = time.time()

def allow(ip: str) -> bool:
    global TOTAL, DROPPED, LAST_SUMMARY
    with TOKENS_LOCK:
        tokens, last = TOKENS[ip]
        now = time.time()
        dt = now - last
        refill = dt * RATE
        tokens = min(BURST, tokens + refill)
        TOKENS[ip] = [tokens, now]
        TOTAL += 1
        if TOKENS[ip][0] >= 1.0:
            TOKENS[ip][0] -= 1.0
            if TOTAL % 100 == 0:
                print(f"[gatekeeper] seen={TOTAL} dropped={DROPPED}")
            return True
        else:
            DROPPED += 1
            print(f"[gatekeeper] drop ip={ip} total={TOTAL} dropped={DROPPED}")
            return False

def forward_udp(data: bytes, client_addr, server_sock: socket.socket):
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(2.0)
        s.sendto(data, (BACKEND_HOST, BACKEND_PORT))
        resp, _ = s.recvfrom(65535)
        server_sock.sendto(resp, client_addr)
    except Exception:
        pass
    finally:
        try: s.close()
        except: pass

def udp_server(bind_addr=("0.0.0.0", 53)):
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
        threading.Thread(target=forward_udp, args=(data, addr, sock), daemon=True).start()

def recv_exact(conn: socket.socket, n: int) -> bytes:
    buf = b""
    while len(buf) < n:
        chunk = conn.recv(n - len(buf))
        if not chunk:
            return b""
        buf += chunk
    return buf

def handle_tcp_client(conn: socket.socket, addr):
    ip = addr[0]
    try:
        hdr = recv_exact(conn, 2)
        if not hdr:
            conn.close(); return
        length = int.from_bytes(hdr, byteorder="big")
        payload = recv_exact(conn, length)
        if not payload:
            conn.close(); return
        if not allow(ip):
            conn.close(); return
        try:
            backend = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            backend.settimeout(3.0)
            backend.connect((BACKEND_HOST, BACKEND_PORT))
            backend.sendall(len(payload).to_bytes(2, byteorder="big") + payload)
            resp_hdr = recv_exact(backend, 2)
            if not resp_hdr:
                backend.close(); conn.close(); return
            resp_len = int.from_bytes(resp_hdr, byteorder="big")
            resp_payload = recv_exact(backend, resp_len)
            if resp_payload:
                conn.sendall(resp_hdr + resp_payload)
        except Exception:
            pass
        finally:
            try: backend.close()
            except: pass
    finally:
        try: conn.close()
        except: pass

def tcp_server(bind_addr=("0.0.0.0", 53)):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(bind_addr)
    sock.listen(128)
    print(f"Gatekeeper TCP listening on {bind_addr}")
    while True:
        try:
            conn, addr = sock.accept()
            threading.Thread(target=handle_tcp_client, args=(conn, addr), daemon=True).start()
        except Exception:
            continue

if __name__ == "__main__":
    threading.Thread(target=udp_server, daemon=True).start()
    threading.Thread(target=tcp_server, daemon=True).start()

    #log summary
    while True:
        time.sleep(60)
        print(f"[gatekeeper summary] total={TOTAL} dropped={DROPPED}")
