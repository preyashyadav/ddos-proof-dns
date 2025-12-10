import time
from typing import Any, Dict, Tuple, Optional
import requests


def timed_get(url: str, timeout: float = 1.5) -> Tuple[bool, Dict[str, Any], Optional[int]]:
    start = time.perf_counter()
    try:
        resp = requests.get(url, timeout=timeout)
        latency_ms = int((time.perf_counter() - start) * 1000)
        if resp.ok:
            return True, resp.json(), latency_ms
        return False, {"status": resp.status_code, "text": resp.text}, latency_ms
    except Exception as e:
        latency_ms = int((time.perf_counter() - start) * 1000)
        return False, {"error": str(e)}, latency_ms


def timed_post(
    url: str,
    json_body: Any = None,
    timeout: float = 1.5,
) -> Tuple[bool, Dict[str, Any], Optional[int]]:
    start = time.perf_counter()
    try:
        resp = requests.post(url, json=json_body, timeout=timeout)
        latency_ms = int((time.perf_counter() - start) * 1000)
        if resp.ok:
            return True, resp.json(), latency_ms
        return False, {"status": resp.status_code, "text": resp.text}, latency_ms
    except Exception as e:
        latency_ms = int((time.perf_counter() - start) * 1000)
        return False, {"error": str(e)}, latency_ms
