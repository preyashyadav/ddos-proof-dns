import threading

from .dns_udp import udp_server
from .dns_tcp import tcp_server
from .health import healthcheck_loop
from .http_control import http_control_server
from .rate_limit import log_summary_loop


def start_all() -> None:
    threading.Thread(target=udp_server, daemon=True).start()
    threading.Thread(target=tcp_server, daemon=True).start()
    threading.Thread(target=healthcheck_loop, daemon=True).start()
    threading.Thread(target=http_control_server, daemon=True).start()
    threading.Thread(target=log_summary_loop, daemon=True).start()
