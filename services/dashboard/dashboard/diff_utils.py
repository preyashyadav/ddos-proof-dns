import json
from typing import Dict, List, Any


def diff_users(prev: Dict[str, Any], curr: Dict[str, Any]) -> Dict[str, List[str]]:
    changed: Dict[str, List[str]] = {}

    prev_users = prev.get("users", {}) if isinstance(prev, dict) else {}
    curr_users = curr.get("users", {}) if isinstance(curr, dict) else {}

    user_ids = set(prev_users.keys()) | set(curr_users.keys())
    for uid in user_ids:
        p = prev_users.get(uid, {})
        c = curr_users.get(uid, {})
        if json.dumps(p, sort_keys=True) == json.dumps(c, sort_keys=True):
            continue

        fields = set(p.keys()) | set(c.keys())
        diff_fields: List[str] = []
        for k in fields:
            if json.dumps(p.get(k), sort_keys=True) != json.dumps(c.get(k), sort_keys=True):
                diff_fields.append(k)

        if diff_fields:
            changed[uid] = diff_fields

    return changed
