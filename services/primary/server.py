import socketserver
import socket
import threading
from dnslib import DNSRecord, RR, QTYPE, A

ZONE = {
    "preyashyadav.com.": {
        "A": "127.0.0.1"
    }
}

class BaseHandler:
    def build_reply(self, data):
        try:
            req = DNSRecord.parse(data)
        except Exception:
            return None
        q = req.questions[0]
        qname = str(q.get_qname())
        qtype = QTYPE[q.qtype]
        reply = req.reply()
        if qname in ZONE and qtype == "A":
            reply.add_answer(RR(qname, QTYPE.A, rdata=A(ZONE[qname]["A"]), ttl=60))
        return reply.pack()

class UDPHandler(socketserver.BaseRequestHandler, BaseHandler):
    def handle(self):
        data = self.request[0]
        sock = self.request[1]
        resp = self.build_reply(data)
        if resp:
            sock.sendto(resp, self.client_address)

class TCPHandler(socketserver.BaseRequestHandler, BaseHandler):
    def handle(self):
        conn = self.request
        hdr = conn.recv(2)
        if not hdr or len(hdr) < 2:
            return
        length = int.from_bytes(hdr, byteorder="big")
        data = b""
        while len(data) < length:
            chunk = conn.recv(length - len(data))
            if not chunk:
                return
            data += chunk
        resp = self.build_reply(data)
        if resp:
            resp_hdr = len(resp).to_bytes(2, byteorder="big")
            try:
                conn.sendall(resp_hdr + resp)
            except Exception:
                pass

def serve_udp(bind=("0.0.0.0", 53)):
    server = socketserver.ThreadingUDPServer(bind, UDPHandler)
    server.allow_reuse_address = True
    server.serve_forever()

def serve_tcp(bind=("0.0.0.0", 53)):
    server = socketserver.ThreadingTCPServer(bind, TCPHandler)
    server.allow_reuse_address = True
    server.serve_forever()

if __name__ == "__main__":
    t1 = threading.Thread(target=serve_udp, daemon=True)
    t2 = threading.Thread(target=serve_tcp, daemon=True)
    t1.start()
    t2.start()
    try:
        while True:
            threading.Event().wait(3600)
    except KeyboardInterrupt:
        pass
