import threading
import time
from collections import defaultdict
from typing import Dict, Tuple

from .config import RATE, BURST

TOKENS: Dict[str, Tuple[float, float]] = defaultdict(lambda: [BURST, time.time()])
TOKENS_LOCK = threading.Lock()

TOTAL = 0
DROPPED = 0


def allow(ip: str) -> bool:
    global TOTAL, DROPPED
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

        DROPPED += 1
        print(f"[gatekeeper] drop ip={ip} total={TOTAL} dropped={DROPPED}")
        return False


def get_counters() -> dict:
    return {"total": TOTAL, "dropped": DROPPED}


def log_summary_loop() -> None:
    while True:
        time.sleep(60)
        print(f"[gatekeeper summary] total={TOTAL} dropped={DROPPED}")
