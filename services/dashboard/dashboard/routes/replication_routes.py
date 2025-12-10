from flask import Blueprint, jsonify

from config import PRIMARY_BASE, SECONDARY_BASE, GATEKEEPER_BASE
from diff_utils import diff_users
from http_client import timed_get, timed_post

replication_bp = Blueprint("replication", __name__)


@replication_bp.route("/api/control/<node>/<action>", methods=["POST"])
def api_control(node: str, action: str):
    if node not in ("primary", "secondary"):
        return jsonify({"error": "invalid node"}), 400
    if action not in ("up", "down"):
        return jsonify({"error": "invalid action"}), 400

    path = f"/control/{node}/{action}"
    ok, data, latency_ms = timed_post(f"{GATEKEEPER_BASE}{path}")

    result = {
        "ok": ok,
        "latency_ms": latency_ms,
        "node": node,
        "action": action,
        "raw": data,
    }

    if node == "primary" and action == "up" and ok:
        resync = {
            "step": "secondary_to_primary_full_sync",
            "pull_ok": False,
            "push_ok": False,
        }

        s_ok, s_state, s_lat = timed_get(f"{SECONDARY_BASE}/state")
        resync["pull_ok"] = s_ok
        resync["pull_latency_ms"] = s_lat

        if s_ok and isinstance(s_state, dict):
            r_ok, r_data, r_lat = timed_post(
                f"{PRIMARY_BASE}/replicate/full",
                json_body={
                    "version": s_state.get("version"),
                    "users": s_state.get("users", {}),
                },
            )
            resync["push_ok"] = r_ok
            resync["push_latency_ms"] = r_lat
            resync["push_raw"] = r_data

        result["resync"] = resync

    return jsonify(result), (200 if ok else 502)


@replication_bp.route("/api/replicate/<node>/axfr", methods=["POST"])
def api_replicate_axfr(node: str):
    if node not in ("primary", "secondary"):
        return jsonify({"error": "invalid node"}), 400

    if node == "primary":
        src = SECONDARY_BASE
        dst = PRIMARY_BASE
        src_name, dst_name = "secondary", "primary"
    else:
        src = PRIMARY_BASE
        dst = SECONDARY_BASE
        src_name, dst_name = "primary", "secondary"

    ok_src, src_state, read_lat = timed_get(f"{src}/state")
    if not ok_src:
        return jsonify({
            "ok": False,
            "mode": "AXFR",
            "error": "source_state_fetch_failed",
            "latency_ms": read_lat,
        }), 502

    snapshot = {
        "version": src_state.get("version"),
        "users": src_state.get("users", {}),
    }

    ok_dst, dst_resp, write_lat = timed_post(
        f"{dst}/replicate/full",
        json_body=snapshot,
    )
    total_lat = read_lat + write_lat

    return jsonify({
        "ok": ok_dst,
        "mode": "AXFR",
        "target": dst_name,
        "source": src_name,
        "latency_ms": total_lat,
        "changed": "FULL",
        "raw": src_state,
        "replicate_response": dst_resp,
    }), (200 if ok_dst else 502)


@replication_bp.route("/api/replicate/<node>/ixfr", methods=["POST"])
def api_replicate_ixfr(node: str):
    if node not in ("primary", "secondary"):
        return jsonify({"error": "invalid node"}), 400

    if node == "primary":
        src = SECONDARY_BASE
        dst = PRIMARY_BASE
        src_name, dst_name = "secondary", "primary"
    else:
        src = PRIMARY_BASE
        dst = SECONDARY_BASE
        src_name, dst_name = "primary", "secondary"

    ok_dst, dst_state, dst_lat = timed_get(f"{dst}/state")
    ok_src, src_state, src_lat = timed_get(f"{src}/state")

    if not (ok_dst and ok_src):
        return jsonify({
            "ok": False,
            "mode": "IXFR",
            "error": "state_fetch_failed",
        }), 502

    total_lat = dst_lat + src_lat
    user_diffs = diff_users(dst_state, src_state)
    changed_paths = []
    version = src_state.get("version")

    for uid, fields in user_diffs.items():
        changed_paths.extend([f"{uid}.{f}" for f in fields])
        payload = {
            "id": uid,
            "user": src_state.get("users", {}).get(uid, {}),
            "version": version,
        }
        ok_delta, _, delta_lat = timed_post(
            f"{dst}/replicate/delta",
            json_body=payload,
        )
        total_lat += delta_lat

    return jsonify({
        "ok": True,
        "mode": "IXFR",
        "target": dst_name,
        "source": src_name,
        "latency_ms": total_lat,
        "changed": changed_paths,
        "raw": src_state,
    })
