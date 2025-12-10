PRIMARY_BASE = "http://primary:8080"
SECONDARY_BASE = "http://secondary:8080"
GATEKEEPER_BASE = "http://gatekeeper:8081"

REPLICATION_MODE = "AXFR"
VALID_MODES = ("AXFR", "IXFR")


def get_replication_mode() -> str:
    return REPLICATION_MODE


def set_replication_mode(mode: str) -> str:
    global REPLICATION_MODE
    mode = str(mode).upper()
    if mode not in VALID_MODES:
        raise ValueError(f"invalid mode: {mode}")
    REPLICATION_MODE = mode
    return REPLICATION_MODE
