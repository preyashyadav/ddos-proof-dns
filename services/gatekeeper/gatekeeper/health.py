import socket
import threading
import time
from typing import Optional, Tuple

from dnslib import DNSRecord

from .config import (
    PRIMARY_HOST,
    SECONDARY_HOST,
    BACKEND_PORT,
    FAILURE_THRESHOLD,
    HEALTHCHECK_INTERVAL,
)

BACKEND_LOCK = threading.Lock()
PRIMARY_UP = True
FAILURE_COUNT = 0

PRIMARY_MANUAL_DOWN = False
SECONDARY_MANUAL_DOWN = False


def current_backend() -> Tuple[Optional[str], Optional[int], str]:
    with BACKEND_LOCK:
        if PRIMARY_UP and not PRIMARY_MANUAL_DOWN:
            return PRIMARY_HOST, BACKEND_PORT, "primary"
        if not SECONDARY_MANUAL_DOWN:
            return SECONDARY_HOST, BACKEND_PORT, "secondary"
        return None, None, "none"


def mark_primary_failure() -> None:
    global FAILURE_COUNT, PRIMARY_UP
    with BACKEND_LOCK:
        if not PRIMARY_UP:
            return
        FAILURE_COUNT += 1
        if FAILURE_COUNT >= FAILURE_THRESHOLD:
            PRIMARY_UP = False
            print("[gatekeeper] primary considered DOWN (healthcheck)")


def mark_primary_success() -> None:
    global FAILURE_COUNT, PRIMARY_UP
    with BACKEND_LOCK:
        FAILURE_COUNT = 0
        if not PRIMARY_UP:
            PRIMARY_UP = True
            print("[gatekeeper] primary considered UP again (healthcheck)")


def set_primary_manual_down(flag: bool) -> None:
    global PRIMARY_MANUAL_DOWN
    with BACKEND_LOCK:
        PRIMARY_MANUAL_DOWN = flag
        state = "DOWN" if flag else "UP"
        print(f"[gatekeeper-http] primary manual state -> {state}")


def set_secondary_manual_down(flag: bool) -> None:
    global SECONDARY_MANUAL_DOWN
    with BACKEND_LOCK:
        SECONDARY_MANUAL_DOWN = flag
        state = "DOWN" if flag else "UP"
        print(f"[gatekeeper-http] secondary manual state -> {state}")


def get_status() -> dict:
    host, port, backend_name = current_backend()
    with BACKEND_LOCK:
        primary_up_val = PRIMARY_UP
        primary_manual = PRIMARY_MANUAL_DOWN
        secondary_manual = SECONDARY_MANUAL_DOWN

    return {
        "primary_up": primary_up_val,
        "primary_manual_down": primary_manual,
        "secondary_manual_down": secondary_manual,
        "active_backend": backend_name,
        "backend_host": host,
        "backend_port": port,
    }


def healthcheck_loop() -> None:
    while True:
        time.sleep(HEALTHCHECK_INTERVAL)
        with BACKEND_LOCK:
            if PRIMARY_MANUAL_DOWN:
                continue

        try:
            q = DNSRecord.question("testdomain.com", "A")
            payload = q.pack()

            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.settimeout(2.0)
            s.sendto(payload, (PRIMARY_HOST, BACKEND_PORT))
            _resp, _ = s.recvfrom(65535)

            mark_primary_success()
        except Exception:
            mark_primary_failure()
        finally:
            try:
                s.close()
            except Exception:
                pass
