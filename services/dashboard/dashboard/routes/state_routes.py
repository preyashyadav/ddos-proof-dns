from flask import Blueprint, jsonify, request

from config import PRIMARY_BASE, SECONDARY_BASE
from http_client import timed_get, timed_post
from gatekeeper_client import get_gatekeeper_metrics

state_bp = Blueprint("state", __name__)


@state_bp.route("/api/state/<node>")
def api_state(node: str):
    if node not in ("primary", "secondary"):
        return jsonify({"error": "invalid node"}), 400

    gate_info = {}
    if node == "primary":
        g_ok, g_data, _ = get_gatekeeper_metrics()
        primary_up = None
        primary_manual_down = None
        if g_ok and isinstance(g_data, dict):
            primary_up = g_data.get("primary_up")
            primary_manual_down = g_data.get("primary_manual_down")
        gate_info = {
            "primary_up": primary_up,
            "primary_manual_down": primary_manual_down,
        }

        if (primary_up is False) or (primary_manual_down is True):
            return jsonify({
                "ok": False,
                "latency_ms": None,
                "error": "primary_down",
                "reason": "manual_flag" if primary_manual_down else "healthcheck",
                "gatekeeper": gate_info,
            }), 200

    base = PRIMARY_BASE if node == "primary" else SECONDARY_BASE
    ok, data, latency_ms = timed_get(f"{base}/state")

    if not ok:
        resp = {
            "ok": False,
            "latency_ms": latency_ms,
            "error": data,
        }
        if gate_info:
            resp["gatekeeper"] = gate_info
        return jsonify(resp), 502

    users = data.get("users", {})
    user_count = len(users) if isinstance(users, dict) else 0
    version = data.get("version")

    resp = {
        "ok": True,
        "latency_ms": latency_ms,
        "version": version,
        "user_count": user_count,
        "raw": data,
    }
    if gate_info:
        resp["gatekeeper"] = gate_info

    return jsonify(resp)


@state_bp.route("/api/update-user", methods=["POST"])
def api_update_user():
    try:
        body = request.get_json(force=True)
    except Exception:
        return jsonify({"error": "invalid_json"}), 400

    node = body.get("node")
    user_id = body.get("user_id")
    payload = body.get("payload")

    if node not in ("primary", "secondary"):
        return jsonify({"error": "node must be primary|secondary"}), 400
    if not user_id:
        return jsonify({"error": "user_id required"}), 400
    if not isinstance(payload, dict):
        return jsonify({"error": "payload must be JSON object"}), 400

    requested_node = node
    effective_node = node
    fallback_info = None

    if node == "primary":
        g_ok, g_data, _ = get_gatekeeper_metrics()
        primary_up = None
        primary_manual_down = None
        if g_ok and isinstance(g_data, dict):
            primary_up = g_data.get("primary_up")
            primary_manual_down = g_data.get("primary_manual_down")

        if (primary_up is False) or (primary_manual_down is True):
            effective_node = "secondary"
            base = SECONDARY_BASE
            fallback_info = {
                "reason": "primary_unavailable",
                "primary_up": primary_up,
                "primary_manual_down": primary_manual_down,
            }
        else:
            base = PRIMARY_BASE
    else:
        base = SECONDARY_BASE

    ok, data, latency_ms = timed_post(f"{base}/user/{user_id}", json_body=payload)
    status_code = 200 if ok else 502

    resp = {
        "ok": ok,
        "latency_ms": latency_ms,
        "raw": data,
        "requested_node": requested_node,
        "effective_node": effective_node,
        "user_id": user_id,
    }
    if fallback_info is not None:
        resp["fallback"] = fallback_info

    return jsonify(resp), status_code


@state_bp.route("/api/metrics")
def api_metrics():
    p_ok, p_data, p_lat = timed_get(f"{PRIMARY_BASE}/state")
    if p_ok:
        p_users = p_data.get("users", {})
        p_user_count = len(p_users) if isinstance(p_users, dict) else 0
        p_version = p_data.get("version")
    else:
        p_user_count = None
        p_version = None

    s_ok, s_data, s_lat = timed_get(f"{SECONDARY_BASE}/state")
    if s_ok:
        s_users = s_data.get("users", {})
        s_user_count = len(s_users) if isinstance(s_users, dict) else 0
        s_version = s_data.get("version")
    else:
        s_user_count = None
        s_version = None

    g_ok, g_data, g_lat = get_gatekeeper_metrics()

    return jsonify({
        "primary": {
            "ok": p_ok,
            "latency_ms": p_lat,
            "version": p_version,
            "user_count": p_user_count,
            "raw": None if not p_ok else p_data,
        },
        "secondary": {
            "ok": s_ok,
            "latency_ms": s_lat,
            "version": s_version,
            "user_count": s_user_count,
            "raw": None if not s_ok else s_data,
        },
        "gatekeeper": {
            "ok": g_ok,
            "latency_ms": g_lat,
            "raw": g_data,
        },
    })
