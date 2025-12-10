import json
import time
from urllib import request as urlrequest

from .config import NODE_ROLE, PEER_HOST, PEER_PORT, REPL_INTERVAL
from .state import STATE, STATE_LOCK, get_replication_mode


def replicate_full_to_peer() -> None:
    if NODE_ROLE != "primary":
        return

    with STATE_LOCK:
        snapshot = {
            "version": STATE["version"],
            "users": STATE["users"],
        }

    data = json.dumps(snapshot).encode("utf-8")
    url = f"http://{PEER_HOST}:{PEER_PORT}/replicate/full"
    req = urlrequest.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    t0 = time.time()
    try:
        with urlrequest.urlopen(req, timeout=2.0) as resp:
            _ = resp.read()
        dt = (time.time() - t0) * 1000.0
        print(
            f"[user-service:{NODE_ROLE}] AXFR full replicate "
            f"to {PEER_HOST}:{PEER_PORT} ok in {dt:.2f} ms"
        )
    except Exception as e:
        print(f"[user-service:{NODE_ROLE}] AXFR full replicate failed: {e}")


def replicate_delta_to_peer(user_id: str, user: dict, version: int) -> None:
    if NODE_ROLE != "primary":
        return

    payload = {
        "id": user_id,
        "user": user,
        "version": version,
    }
    data = json.dumps(payload).encode("utf-8")
    url = f"http://{PEER_HOST}:{PEER_PORT}/replicate/delta"
    req = urlrequest.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    t0 = time.time()
    try:
        with urlrequest.urlopen(req, timeout=2.0) as resp:
            _ = resp.read()
        dt = (time.time() - t0) * 1000.0
        print(
            f"[user-service:{NODE_ROLE}] IXFR delta replicate {user_id} "
            f"to {PEER_HOST}:{PEER_PORT} ok in {dt:.2f} ms"
        )
    except Exception as e:
        print(f"[user-service:{NODE_ROLE}] IXFR delta replicate failed: {e}")


def replication_loop() -> None:
    if NODE_ROLE != "primary":
        return

    print(f"[user-service:{NODE_ROLE}] replication loop started (interval={REPL_INTERVAL}s)")
    while True:
        time.sleep(REPL_INTERVAL)
        mode = get_replication_mode()
        if mode != "axfr":
            continue
        replicate_full_to_peer()


def bootstrap_from_peer() -> None:
    if NODE_ROLE != "primary":
        return

    time.sleep(3.0)
    for attempt in range(5):
        with STATE_LOCK:
            if STATE["version"] > 0:
                return

        try:
            url = f"http://{PEER_HOST}:{PEER_PORT}/state"
            t0 = time.time()
            with urlrequest.urlopen(url, timeout=2.0) as resp:
                body = resp.read()
            dt = (time.time() - t0) * 1000.0
            data = json.loads(body.decode("utf-8"))

            if isinstance(data, dict) and isinstance(data.get("version"), int):
                with STATE_LOCK:
                    if data["version"] >= STATE["version"]:
                        STATE["version"] = data["version"]
                        STATE["users"] = data.get("users", {})
                print(
                    f"[user-service:{NODE_ROLE}] bootstrap from {PEER_HOST} ok "
                    f"in {dt:.2f} ms, version={STATE['version']}"
                )
                return
        except Exception as e:
            print(f"[user-service:{NODE_ROLE}] bootstrap attempt {attempt+1} failed: {e}")

        time.sleep(3.0)
