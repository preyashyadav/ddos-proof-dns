let prevStates = {
  primary: null,
  secondary: null,
};

let lastAXFRtime = null;
let lastIXFRtime = null;

async function jsonFetch(url, options = {}) {
  const res = await fetch(url, options);
  let data = {};
  try { data = await res.json(); } catch (e) {}
  if (!res.ok) throw { status: res.status, data };
  return data;
}

function setStatusPill(elem, ok) {
  elem.classList.remove("status-ok", "status-bad");
  if (ok === true) {
    elem.classList.add("status-ok");
    elem.textContent = "OK";
  } else if (ok === false) {
    elem.classList.add("status-bad");
    elem.textContent = "ERROR";
  } else {
    elem.textContent = "–";
  }
}


// ==============================
// Diff helpers for IXFR highlight
// ==============================
function diffUsers(prevRaw, currRaw) {
  const changedPaths = [];
  const prevUsers = (prevRaw && prevRaw.users) || {};
  const currUsers = (currRaw && currRaw.users) || {};

  const userIds = new Set([
    ...Object.keys(prevUsers),
    ...Object.keys(currUsers),
  ]);

  for (const uid of userIds) {
    const p = prevUsers[uid] || {};
    const c = currUsers[uid] || {};
    const keys = new Set([...Object.keys(p), ...Object.keys(c)]);
    for (const k of keys) {
      const pv = p[k];
      const cv = c[k];
      if (JSON.stringify(pv) !== JSON.stringify(cv)) {
        changedPaths.push(`${uid}.${k}`);
      }
    }
  }

  return changedPaths;
}

function fullAXFRHighlight(preElem) {
  preElem.classList.add("axfr-highlight");
  setTimeout(() => preElem.classList.remove("axfr-highlight"), 3500);
}

function applyIXFRHighlights(preElem, rawJson, changedPaths) {
  if (!changedPaths || changedPaths.length === 0) {
    preElem.textContent = JSON.stringify(rawJson, null, 2);
    return;
  }

  const text = JSON.stringify(rawJson, null, 2);
  const lines = text.split("\n");
  const highlighted = [];

  for (let line of lines) {
    const trimmed = line.trim();
    let match = false;

    for (const path of changedPaths) {
      const [uid, field] = path.split(".");
      if (trimmed.includes(`"${uid}"`) || trimmed.includes(`"${field}"`)) {
        match = true;
        break;
      }
    }

    if (match) {
      highlighted.push(
        `<span class="ixfr-field-highlight">${line}</span>`
      );
    } else {
      highlighted.push(line);
    }
  }

  preElem.innerHTML = highlighted.join("\n");

  setTimeout(() => {
    preElem.textContent = JSON.stringify(rawJson, null, 2);
  }, 3500);
}


function renderState(node, data, replicationInfo = null) {
  const preId = node === "primary" ? "p-json" : "s-json";
  const infoId = node === "primary" ? "p-repl-info" : "s-repl-info";

  const pre = document.getElementById(preId);
  const info = document.getElementById(infoId);

  const raw = data.raw || {};
  const prev = prevStates[node] || {};

  // default: just dump JSON
  pre.textContent = JSON.stringify(raw, null, 2);

  let infoText = "Last replication: –";

  if (replicationInfo && info) {
    const mode = replicationInfo.mode;

    if (mode === "AXFR") {
      fullAXFRHighlight(pre);
      infoText = `Last replication: AXFR (full snapshot) at ${new Date().toLocaleTimeString()}`;
    } else if (mode === "IXFR") {
      const changedPaths = diffUsers(prev, raw);
      applyIXFRHighlights(pre, raw, changedPaths);

      if (changedPaths.length > 0) {
        infoText =
          `Last replication: IXFR (changed: ${changedPaths.join(", ")}) at ${new Date().toLocaleTimeString()}`;
      } else {
        infoText =
          `Last replication: IXFR (already in sync, no differences) at ${new Date().toLocaleTimeString()}`;
      }
    }
  }

  if (info) {
    info.textContent = infoText;
  }

  prevStates[node] = raw;
}


async function refreshState(node) {
  const btnId = node === "primary" ? "btn-refresh-primary" : "btn-refresh-secondary";
  const btn = document.getElementById(btnId);
  if (btn) btn.disabled = true;

  try {
    const data = await jsonFetch(`/api/state/${node}`);

    if (node === "primary") {
      document.getElementById("p-version").textContent = data.version ?? "–";
      document.getElementById("p-users").textContent = data.user_count ?? "–";
      document.getElementById("p-latency").textContent = data.latency_ms ?? "–";
      setStatusPill(document.getElementById("p-status-pill"), data.ok);
    } else {
      document.getElementById("s-version").textContent = data.version ?? "–";
      document.getElementById("s-users").textContent = data.user_count ?? "–";
      document.getElementById("s-latency").textContent = data.latency_ms ?? "–";
      setStatusPill(document.getElementById("s-status-pill"), data.ok);
    }

    renderState(node, data);
  } catch (e) {
    console.error(`Refresh ${node} failed`, e);
  } finally {
    if (btn) btn.disabled = false;
  }
}


function updateModeButtons(mode) {
  const axfrBtn = document.getElementById("btn-mode-axfr");
  const ixfrBtn = document.getElementById("btn-mode-ixfr");
  if (!axfrBtn || !ixfrBtn) return;

  if (mode === "AXFR") {
    axfrBtn.classList.remove("secondary");
    ixfrBtn.classList.add("secondary");
  } else if (mode === "IXFR") {
    ixfrBtn.classList.remove("secondary");
    axfrBtn.classList.add("secondary");
  }
}

async function loadReplicationMode() {
  try {
    const data = await jsonFetch("/api/replication-mode");
    const mode = data.mode || "AXFR";
    document.getElementById("replication-mode-label").textContent = mode;
    updateModeButtons(mode);
  } catch {
    document.getElementById("replication-mode-label").textContent = "error";
  }
}

async function setReplicationMode(mode) {
  try {
    const data = await jsonFetch("/api/replication-mode", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({ mode })
    });
    const effective = data.mode || mode;
    document.getElementById("replication-mode-label").textContent = effective;
    updateModeButtons(effective);
  } catch {
    alert("Failed to set mode");
  }
}


function updateReplicationSummary({ mode, target, source, latency, changed }) {
  document.getElementById("rep-sum-mode").textContent = mode;
  document.getElementById("rep-sum-target").textContent = target;
  document.getElementById("rep-sum-source").textContent = source;
  document.getElementById("rep-sum-lat").textContent = latency;

  let changedLabel;
  if (mode === "AXFR") {
    changedLabel = "Full snapshot (all records copied)";
  } else if (mode === "IXFR") {
    changedLabel = changed && changed.length
      ? changed.join(", ")
      : "Already in sync (no differences)";
  } else {
    changedLabel = changed && changed.length ? changed.join(", ") : "–";
  }
  document.getElementById("rep-sum-changed").textContent = changedLabel;

  document.getElementById("rep-sum-ts").textContent =
    new Date().toLocaleTimeString();
}


async function replicate(node, mode) {
  const data = await jsonFetch(`/api/replicate/${node}/${mode}`, {
    method: "POST",
  });

  if (mode === "axfr") {
    lastAXFRtime = data.latency_ms;
    document.getElementById("axfr-time").textContent = lastAXFRtime;
  } else {
    lastIXFRtime = data.latency_ms;
    document.getElementById("ixfr-time").textContent = lastIXFRtime;
  }

  const changedList = Array.isArray(data.changed) ? data.changed : [];

  updateReplicationSummary({
    mode: mode.toUpperCase(),
    target: data.target,
    source: data.source,
    latency: data.latency_ms,
    changed: changedList,
  });

  // Re-fetch state AFTER backend finished updating
  const newState = await jsonFetch(`/api/state/${node}`);

  renderState(node, newState, {
    mode: mode.toUpperCase(),
  });

  return data;
}

function replicatePrimaryAXFR() { replicate("primary", "axfr"); }
function replicatePrimaryIXFR() { replicate("primary", "ixfr"); }
function replicateSecondaryAXFR() { replicate("secondary", "axfr"); }
function replicateSecondaryIXFR() { replicate("secondary", "ixfr"); }


async function sendUpdate() {
  const btn = document.getElementById("btn-send-update");
  btn.disabled = true;

  try {
    const node = document.getElementById("input-node").value;
    const id = document.getElementById("input-user-id").value.trim();
    const rawJson = document.getElementById("input-json").value;

    let payload;
    try { payload = JSON.parse(rawJson); }
    catch { alert("Invalid JSON"); return; }

    const data = await jsonFetch("/api/update-user", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({ node, user_id: id, payload }),
    });

    document.getElementById("update-result").textContent =
      JSON.stringify(data, null, 2);

    refreshState("primary");
    refreshState("secondary");

  } catch (e) {
    console.error("update failed", e);
  } finally {
    btn.disabled = false;
  }
}


async function sendControl(node, action) {
  try {
    await jsonFetch(`/api/control/${node}/${action}`, { method: "POST" });
    refreshState("primary");
    refreshState("secondary");
  } catch (e) {
    console.error("control failed", e);
  }
}


function init() {
  loadReplicationMode();
  refreshState("primary");
  refreshState("secondary");

  document.getElementById("btn-refresh-primary")
    .addEventListener("click", () => refreshState("primary"));
  document.getElementById("btn-refresh-secondary")
    .addEventListener("click", () => refreshState("secondary"));

  document.getElementById("btn-replicate-primary-card")
    .addEventListener("click", () => {
      const mode = document.getElementById("replication-mode-label").textContent;
      mode === "AXFR" ? replicatePrimaryAXFR() : replicatePrimaryIXFR();
    });

  document.getElementById("btn-replicate-secondary-card")
    .addEventListener("click", () => {
      const mode = document.getElementById("replication-mode-label").textContent;
      mode === "AXFR" ? replicateSecondaryAXFR() : replicateSecondaryIXFR();
    });

  document.getElementById("btn-mode-axfr")
    .addEventListener("click", () => setReplicationMode("AXFR"));
  document.getElementById("btn-mode-ixfr")
    .addEventListener("click", () => setReplicationMode("IXFR"));
r
  document.getElementById("btn-send-update")
    .addEventListener("click", sendUpdate);

  document.getElementById("btn-primary-down")
    .addEventListener("click", () => sendControl("primary", "down"));
  document.getElementById("btn-primary-up")
    .addEventListener("click", () => sendControl("primary", "up"));
  document.getElementById("btn-secondary-down")
    .addEventListener("click", () => sendControl("secondary", "down"));
  document.getElementById("btn-secondary-up")
    .addEventListener("click", () => sendControl("secondary", "up"));
}

document.addEventListener("DOMContentLoaded", init);
