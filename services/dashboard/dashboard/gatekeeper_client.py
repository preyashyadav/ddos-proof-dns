from typing import Any, Dict, Tuple, Optional

from http_client import timed_get
from config import GATEKEEPER_BASE


def get_gatekeeper_metrics() -> Tuple[bool, Dict[str, Any], Optional[int]]:
    return timed_get(f"{GATEKEEPER_BASE}/metrics")
