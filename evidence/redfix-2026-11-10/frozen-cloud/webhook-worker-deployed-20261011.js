--a5946daca0e46922072209fe0e045afc56698d13ab6fbf8b08ece3fe5aad
Content-Disposition: form-data; name="worker.js"

var __defProp = Object.defineProperty;
var __name = (target, value) => __defProp(target, "name", { value, configurable: true });

// worker.js
var __defProp2 = Object.defineProperty;
var __name2 = /* @__PURE__ */ __name((target, value) => __defProp2(target, "name", { value, configurable: true }), "__name");
var OUTBOX_BATCH = 25;
var OUTBOX_DEAD_AFTER_MS = 2592e6;
var OUTBOX_BACKOFF_CAP_MS = 216e5;
var OUTBOX_BACKOFF_BASE_MS = 6e5;
var OUTBOX_BACKOFF_MAX_EXP = 6;
var R1_WAITING_MAX = 200;
var R1_WAITING_TTL_MS = 7 * 24 * 3600 * 1e3;
var R1_REPLAY_WINDOW_MS = 24 * 3600 * 1e3;
var R1_DISPATCH_FAIL_LIMIT = 2;
var R1_EVOLUTION_LABELS = ["evolution-found", "r1-cleared"];
var R1_EVOLUTION_TITLE_PREFIX = "[evolution]";
function utcDayKey(ts) {
  return new Date(ts).toISOString().slice(0, 10);
}
__name(utcDayKey, "utcDayKey");
function envInt(v, fallback) {
  const n = parseInt(v, 10);
  return Number.isFinite(n) && n > 0 ? n : fallback;
}
__name(envInt, "envInt");
var OutboxDO = class {
  static {
    __name(this, "OutboxDO");
  }
  constructor(ctx) {
    this.ctx = ctx;
  }
  async ensureSchema() {
    if (this._schemaReady) return;
    this.ctx.storage.sql.exec(
      "CREATE TABLE IF NOT EXISTS outbox (id INTEGER PRIMARY KEY AUTOINCREMENT, request_id TEXT NOT NULL, route TEXT NOT NULL, path TEXT NOT NULL, token_secret TEXT NOT NULL, body TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending', attempts INTEGER NOT NULL DEFAULT 0, next_attempt_at INTEGER NOT NULL, created_at INTEGER NOT NULL, delivered_at INTEGER NOT NULL DEFAULT 0, last_error TEXT)"
    );
    this.ctx.storage.sql.exec(
      "CREATE INDEX IF NOT EXISTS idx_outbox_due ON outbox(status, next_attempt_at)"
    );
    this.ctx.storage.sql.exec(
      "CREATE TABLE IF NOT EXISTS r1_breaker (key TEXT PRIMARY KEY, tripped_at INTEGER NOT NULL DEFAULT 0, reason TEXT, epoch TEXT NOT NULL DEFAULT '')"
    );
    this.ctx.storage.sql.exec(
      "CREATE TABLE IF NOT EXISTS r1_budget (day_key TEXT PRIMARY KEY, used INTEGER NOT NULL DEFAULT 0)"
    );
    this.ctx.storage.sql.exec(
      "CREATE TABLE IF NOT EXISTS r1_attempts (card_uuid TEXT PRIMARY KEY, n INTEGER NOT NULL DEFAULT 0, updated_at INTEGER NOT NULL)"
    );
    this.ctx.storage.sql.exec(
      "CREATE TABLE IF NOT EXISTS r1_reservations (id TEXT PRIMARY KEY, card_uuid TEXT, kind TEXT, created_at INTEGER NOT NULL)"
    );
    this.ctx.storage.sql.exec(
      "CREATE TABLE IF NOT EXISTS r1_waiting (uuid TEXT PRIMARY KEY, body TEXT NOT NULL, updated_from TEXT, status TEXT NOT NULL DEFAULT 'waiting', drop_reason TEXT, queued_at INTEGER NOT NULL, updated_at INTEGER NOT NULL)"
    );
    this.ctx.storage.sql.exec(
      "CREATE TABLE IF NOT EXISTS r1_verdicts (delivery TEXT PRIMARY KEY, verdict TEXT NOT NULL, created_at INTEGER NOT NULL)"
    );
    this._schemaReady = true;
  }
  async fetch(request) {
    const url = new URL(request.url);
    try {
      if (url.pathname === "/enqueue" && request.method === "POST") {
        await this.ensureSchema();
        const { requestId, route: route2, path, tokenSecret, body } = await request.json();
        const now = Date.now();
        this.ctx.storage.sql.exec(
          "INSERT INTO outbox (request_id, route, path, token_secret, body, status, attempts, next_attempt_at, created_at) VALUES (?, ?, ?, ?, ?, 'pending', 0, ?, ?)",
          requestId || `synthetic-${now}`,
          route2,
          path,
          tokenSecret,
          body,
          now,
          now
        );
        return jsonResponse({ ok: true, queued: true });
      }
      if (url.pathname === "/gate" && request.method === "POST") {
        await this.ensureSchema();
        const { kind, card, receipt, epoch, dayKey, budget, maxAttempts, dispatchFailLimit } = await request.json();
        return jsonResponse(r1GateDecide(this.ctx.storage.sql, {
          kind,
          card,
          receipt,
          epoch,
          dayKey,
          budget,
          maxAttempts,
          dispatchFailLimit
        }));
      }
      if (url.pathname === "/waiting" && request.method === "POST") {
        await this.ensureSchema();
        const { uuid, body, updatedFrom } = await request.json();
        const now = Date.now();
        this.ctx.storage.sql.exec(
          "INSERT INTO r1_waiting (uuid, body, updated_from, status, drop_reason, queued_at, updated_at) VALUES (?, ?, ?, 'waiting', NULL, ?, ?) ON CONFLICT(uuid) DO UPDATE SET body=excluded.body, updated_from=excluded.updated_from, status='waiting', drop_reason=NULL, updated_at=excluded.updated_at",
          uuid,
          body,
          updatedFrom || "",
          now,
          now
        );
        const cnt = this.ctx.storage.sql.exec("SELECT COUNT(*) AS n FROM r1_waiting WHERE status='waiting'").one();
        if (Number(cnt.n) > R1_WAITING_MAX) {
          const oldest = this.ctx.storage.sql.exec(
            "SELECT uuid FROM r1_waiting WHERE status='waiting' ORDER BY updated_at ASC LIMIT 1"
          ).toArray();
          for (const row of oldest) {
            this.ctx.storage.sql.exec(
              "UPDATE r1_waiting SET status='expired', body='', updated_at=? WHERE uuid=?",
              now,
              row.uuid
            );
          }
        }
        return jsonResponse({ ok: true, queued: true });
      }
      if (url.pathname === "/waiting-replay" && request.method === "POST") {
        await this.ensureSchema();
        const { replayWindowMs, limit } = await request.json();
        const now = Date.now();
        const rows = this.ctx.storage.sql.exec(
          "SELECT uuid, body, updated_from, queued_at FROM r1_waiting WHERE status='waiting' AND queued_at >= ? ORDER BY queued_at ASC LIMIT ?",
          now - (replayWindowMs || R1_REPLAY_WINDOW_MS),
          Math.min(limit || 25, OUTBOX_BATCH)
        ).toArray();
        return jsonResponse({ ok: true, rows });
      }
      if (url.pathname === "/waiting-sweep" && request.method === "POST") {
        await this.ensureSchema();
        const { ttlMs } = await request.json();
        const now = Date.now();
        const stale = this.ctx.storage.sql.exec(
          "SELECT uuid FROM r1_waiting WHERE status='waiting' AND queued_at < ?",
          now - (ttlMs || R1_WAITING_TTL_MS)
        ).toArray();
        for (const row of stale) {
          this.ctx.storage.sql.exec(
            "UPDATE r1_waiting SET status='expired', body='', updated_at=? WHERE uuid=?",
            now,
            row.uuid
          );
        }
        return jsonResponse({ ok: true, expired: stale.length });
      }
      if (url.pathname === "/waiting-mark" && request.method === "POST") {
        await this.ensureSchema();
        const { uuid, status, dropReason } = await request.json();
        this.ctx.storage.sql.exec(
          "UPDATE r1_waiting SET status=?, drop_reason=?, updated_at=? WHERE uuid=?",
          status,
          dropReason || "",
          Date.now(),
          uuid
        );
        return jsonResponse({ ok: true });
      }
      if (url.pathname === "/verdict" && request.method === "POST") {
        await this.ensureSchema();
        const { delivery, verdict } = await request.json();
        if (!delivery) return jsonResponse({ ok: true, cached: null });
        if (verdict) {
          this.ctx.storage.sql.exec(
            "INSERT OR IGNORE INTO r1_verdicts (delivery, verdict, created_at) VALUES (?, ?, ?)",
            delivery,
            JSON.stringify(verdict),
            Date.now()
          );
          return jsonResponse({ ok: true, cached: null });
        }
        const vRows = this.ctx.storage.sql.exec(
          "SELECT verdict FROM r1_verdicts WHERE delivery=?",
          delivery
        ).toArray();
        const vRow = vRows[0];
        return jsonResponse({ ok: true, cached: vRow && vRow.verdict ? JSON.parse(vRow.verdict) : null });
      }
      if (url.pathname === "/drain" && request.method === "POST") {
        await this.ensureSchema();
        const tokens = await request.json();
        const drainFlags = tokens.flags || {};
        const now = Date.now();
        const rows = this.ctx.storage.sql.exec(
          "SELECT id, route, path, token_secret, body, attempts, created_at FROM outbox WHERE status='pending' AND next_attempt_at <= ? ORDER BY next_attempt_at LIMIT ?",
          now,
          OUTBOX_BATCH
        ).toArray();
        const summary = { attempted: rows.length, delivered: 0, retried: 0, dead: 0, skipped: 0 };
        for (const row of rows) {
          try {
            if (row.path === "github-dispatch") {
              let parsed;
              try {
                parsed = JSON.parse(row.body);
              } catch {
                parsed = {};
              }
              const payload = parsed.payload || parsed;
              if (payload && payload.kind === "linear-gateway") {
                if (!r1FlagOn(drainFlags.R1_ROUTE_LINEAR)) {
                  summary.skipped++;
                  continue;
                }
                const gateOut = doDrainGateCheck(this.ctx.storage.sql, row, payload, drainFlags);
                if (gateOut.hold) {
                  summary.skipped++;
                  continue;
                }
                if (gateOut.skip) {
                  console.log(`[outbox] gate-skip github-dispatch row ${row.id} (${payload.task_id || "?"}): ${gateOut.reason}`);
                  this.ctx.storage.sql.exec(
                    "UPDATE outbox SET status='skipped', delivered_at=?, last_error=? WHERE id=?",
                    Date.now(),
                    gateOut.reason,
                    row.id
                  );
                  summary.skipped++;
                  continue;
                }
              }
              const dispatchUrl2 = `${GITHUB_API_BASE}/repos/${EXECUTOR_HOST_REPO}/dispatches`;
              const resp = await fetch(dispatchUrl2, {
                method: "POST",
                headers: {
                  "Authorization": `Bearer ${tokens.GH_DISPATCH_TOKEN || ""}`,
                  "Accept": "application/vnd.github+json",
                  "Content-Type": "application/json",
                  "User-Agent": "webhook-gateway/1.0"
                },
                body: JSON.stringify({ event_type: "droid-task", client_payload: payload })
              });
              if (!resp.ok) {
                throw new Error("dispatch redelivery: " + resp.status + " " + await resp.text().catch(() => ""));
              }
              this.ctx.storage.sql.exec(
                "UPDATE outbox SET status='delivered', delivered_at=?, last_error=NULL WHERE id=?",
                Date.now(),
                row.id
              );
              summary.delivered++;
              if (payload && (parsed.gate_verdict?.reservation_id || payload.kind === "error-gateway")) {
                const receiptUuid = parsed.gate_verdict?.reservation_id && this.ctx.storage.sql.exec(
                  "SELECT card_uuid FROM r1_reservations WHERE id=?",
                  parsed.gate_verdict.reservation_id
                ).toArray()[0]?.card_uuid || "";
                try {
                  const receiptOut = r1GateDecide(this.ctx.storage.sql, {
                    kind: "dispatch-receipt",
                    receipt: "accepted",
                    card: { uuid: receiptUuid, kind: payload.kind || "" },
                    epoch: String(drainFlags.BREAKER_EPOCH || ""),
                    dayKey: utcDayKey(Date.now()),
                    dispatchFailLimit: R1_DISPATCH_FAIL_LIMIT
                  });
                  if (receiptOut && receiptOut.breakerTripped) {
                    console.log(`[r1-gate] drain receipt breaker-tripped: ${receiptOut.reason || ""}`);
                  }
                } catch (receiptErr) {
                  console.error("[r1-gate] drain receipt failed:", receiptErr && receiptErr.message);
                }
              }
            } else {
              const headers = {
                "Content-Type": "application/json",
                "User-Agent": "webhook-gateway/1.0"
              };
              if (row.token_secret === "CI_TOKEN") headers["X-CI-Token"] = tokens.CI_TOKEN || "";
              else if (row.token_secret === "WIKI_TOKEN") {
                headers["X-Wiki-Token"] = tokens.WIKI_TOKEN || "";
                headers["X-GitHub-Event"] = "push";
              } else if (row.token_secret === "LINEAR_WEBHOOK_TOKEN") headers["X-Webhook-Token"] = tokens.LINEAR_WEBHOOK_TOKEN || "";
              else if (row.token_secret === "POSTHOG_PASSTHROUGH") headers["X-Posthog-Token"] = tokens.POSTHOG_TOKEN || "";
              withGatewaySecret(headers, tokens);
              await fetchWithRetry(CI_WEBHOOK_BASE + row.path, { method: "POST", headers, body: row.body });
              this.ctx.storage.sql.exec(
                "UPDATE outbox SET status='delivered', delivered_at=?, last_error=NULL WHERE id=?",
                Date.now(),
                row.id
              );
              summary.delivered++;
            }
          } catch (err) {
            const attempts = row.attempts + 1;
            const msg = String(err && err.message || err);
            if (now - row.created_at > OUTBOX_DEAD_AFTER_MS) {
              this.ctx.storage.sql.exec(
                "UPDATE outbox SET status='dead', attempts=?, last_error=? WHERE id=?",
                attempts,
                msg,
                row.id
              );
              summary.dead++;
            } else {
              const backoff = Math.min(OUTBOX_BACKOFF_CAP_MS, OUTBOX_BACKOFF_BASE_MS * Math.pow(2, Math.min(OUTBOX_BACKOFF_MAX_EXP, attempts)));
              this.ctx.storage.sql.exec(
                "UPDATE outbox SET attempts=?, next_attempt_at=?, last_error=? WHERE id=?",
                attempts,
                now + backoff,
                msg,
                row.id
              );
              summary.retried++;
            }
          }
        }
        return jsonResponse({ ok: true, ...summary });
      }
      if (url.pathname === "/stats" && request.method === "GET") {
        await this.ensureSchema();
        const pending = this.ctx.storage.sql.exec(
          "SELECT COUNT(*) AS n FROM outbox WHERE status='pending'"
        ).one();
        const dead = this.ctx.storage.sql.exec(
          "SELECT COUNT(*) AS n FROM outbox WHERE status='dead'"
        ).one();
        const waiting = this.ctx.storage.sql.exec(
          "SELECT COUNT(*) AS n FROM r1_waiting WHERE status='waiting'"
        ).one();
        return jsonResponse({ ok: true, pending: Number(pending.n), dead: Number(dead.n), waiting: Number(waiting.n) });
      }
      if (url.pathname === "/list" && request.method === "GET") {
        await this.ensureSchema();
        const waitingCount = this.ctx.storage.sql.exec(
          "SELECT COUNT(*) AS n FROM r1_waiting WHERE status='waiting'"
        ).one();
        const waitingRows = this.ctx.storage.sql.exec(
          "SELECT uuid, status, drop_reason, queued_at, updated_at FROM r1_waiting ORDER BY updated_at DESC LIMIT 50"
        ).toArray();
        const pendingRows = this.ctx.storage.sql.exec(
          "SELECT id, request_id, route, path, attempts, created_at, last_error, body FROM outbox WHERE status='pending' ORDER BY created_at DESC LIMIT 50"
        ).toArray();
        const deadRows = this.ctx.storage.sql.exec(
          "SELECT id, request_id, route, path, attempts, created_at, last_error, body FROM outbox WHERE status='dead' ORDER BY created_at DESC LIMIT 50"
        ).toArray();
        const sanitize = /* @__PURE__ */ __name((r) => ({
          id: r.id,
          request_id: r.request_id,
          route: r.route,
          path: r.path,
          attempts: r.attempts,
          created_at: r.created_at,
          last_error: (r.last_error || "").slice(0, 200),
          body: (r.body || "").slice(0, 200)
        }), "sanitize");
        return jsonResponse({
          ok: true,
          pending: pendingRows.map(sanitize),
          dead: deadRows.map(sanitize),
          waiting: Number(waitingCount.n),
          waiting_rows: waitingRows
        });
      }
      return jsonResponse({ ok: false, error: "Not Found" }, 404);
    } catch (err) {
      return jsonResponse({ ok: false, error: String(err && err.message || err) }, 500);
    }
  }
};
__name2(OutboxDO, "OutboxDO");
function r1GateDecide(sql, { kind, card, receipt, epoch, dayKey, budget, maxAttempts, dispatchFailLimit }) {
  const now = Date.now();
  budget = budget || 2;
  maxAttempts = maxAttempts || 2;
  dispatchFailLimit = dispatchFailLimit || R1_DISPATCH_FAIL_LIMIT;
  const isEvolutionKind = kind === "linear-gateway";
  const uuid = card && card.uuid || "";
  const checkBreaker = /* @__PURE__ */ __name(() => {
    const rows = sql.exec("SELECT epoch, reason FROM r1_breaker WHERE key='breaker'").toArray();
    const row = rows[0];
    if (!row || !row.epoch) return { tripped: false, epoch: "" };
    if (epoch && String(row.epoch) !== String(epoch)) {
      sql.exec("DELETE FROM r1_breaker WHERE key='breaker'");
      return { tripped: false, epoch: "" };
    }
    return { tripped: true, reason: String(row.reason || "breaker tripped") };
  }, "checkBreaker");
  const failBreaker = /* @__PURE__ */ __name((reason) => {
    sql.exec(
      "INSERT INTO r1_breaker (key, tripped_at, reason, epoch) VALUES ('breaker', ?, ?, ?) ON CONFLICT(key) DO UPDATE SET tripped_at=excluded.tripped_at, reason=excluded.reason, epoch=excluded.epoch",
      now,
      reason,
      epoch || ""
    );
  }, "failBreaker");
  const budgetUsed = /* @__PURE__ */ __name(() => {
    const rows = sql.exec("SELECT used FROM r1_budget WHERE day_key=?", dayKey).toArray();
    const row = rows[0];
    return row && row.used !== void 0 ? Number(row.used) : 0;
  }, "budgetUsed");
  const consumeBudget = /* @__PURE__ */ __name(() => {
    sql.exec("INSERT OR IGNORE INTO r1_budget (day_key, used) VALUES (?, 0)", dayKey);
    sql.exec("UPDATE r1_budget SET used = used + 1 WHERE day_key=? AND used < ?", dayKey, budget);
    const rows = sql.exec("SELECT used FROM r1_budget WHERE day_key=?", dayKey).toArray();
    const used = rows[0] && rows[0].used !== void 0 ? Number(rows[0].used) : 0;
    return used > 0;
  }, "consumeBudget");
  const failRowN = /* @__PURE__ */ __name(() => {
    const rows = sql.exec("SELECT reason FROM r1_breaker WHERE key='dispatch-fails'").toArray();
    const r = rows[0];
    return r && r.reason !== null && r.reason !== void 0 && r.reason !== "" ? parseInt(r.reason, 10) || 0 : 0;
  }, "failRowN");
  const setFails = /* @__PURE__ */ __name((n) => {
    sql.exec(
      "INSERT INTO r1_breaker (key, tripped_at, reason, epoch) VALUES ('dispatch-fails', 0, ?, '') ON CONFLICT(key) DO UPDATE SET reason=excluded.reason, tripped_at=0",
      String(n)
    );
  }, "setFails");
  if (kind === "dispatch-receipt") {
    if (receipt === "accepted") {
      const receiptUuid = card && card.uuid || "";
      if (receiptUuid && (card && card.kind) !== "error-gateway") {
        sql.exec(
          "INSERT INTO r1_attempts (card_uuid, n, updated_at) VALUES (?, 1, ?) ON CONFLICT(card_uuid) DO UPDATE SET n=n+1, updated_at=excluded.updated_at",
          receiptUuid,
          now
        );
      }
      setFails(0);
      return { ok: true, breakerTripped: false };
    }
    const cur = failRowN();
    const next = cur + 1;
    setFails(next);
    if (next >= dispatchFailLimit) {
      failBreaker(`dispatch failed ${next} consecutive times`);
      return { ok: true, breakerTripped: true, reason: `gate:breaker \u2014 dispatch failed ${next} consecutive times` };
    }
    return { ok: true, breakerTripped: false };
  }
  const bk = checkBreaker();
  if (bk.tripped) return { admitted: false, reason: `gate:breaker \u2014 ${bk.reason}` };
  let attempts = 0;
  if (isEvolutionKind) {
    if (!uuid || !card.identifier) return { admitted: false, reason: "gate:identifier \u2014 missing id/identifier (task_id drift risk)" };
    const attRows = sql.exec("SELECT n FROM r1_attempts WHERE card_uuid=?", uuid).toArray();
    const att = attRows[0];
    attempts = att && att.n !== void 0 ? Number(att.n) : 0;
    const haltedRows = sql.exec("SELECT reason FROM r1_breaker WHERE key=?", `halted:${uuid}`).toArray();
    const halted = haltedRows[0];
    if (halted && halted.reason) return { admitted: false, reason: `gate:halted \u2014 card isolated: ${halted.reason}` };
  }
  if (isEvolutionKind) {
    const labels = (card.labels || []).map((s) => String(s || "").trim().toLowerCase());
    const hasDual = R1_EVOLUTION_LABELS.every((need) => labels.includes(need));
    if (!hasDual) return { admitted: false, reason: "gate:not-whitelisted \u2014 dual labels required" };
    const pilotList = String(card.pilotUuids || "").split(",").map((s) => s.trim()).filter(Boolean);
    if (!pilotList.includes(uuid)) return { admitted: false, reason: "gate:not-whitelisted \u2014 uuid not in R1_PILOT_UUIDS" };
    const updatedFromLabelIds = Array.isArray(card.updatedFromLabelIds) ? card.updatedFromLabelIds : null;
    const r1ClearedLabelId = card.r1ClearedLabelId || "";
    const migrationHit = !!(card.action === "update" && updatedFromLabelIds && r1ClearedLabelId && labels.includes("r1-cleared") && !updatedFromLabelIds.includes(r1ClearedLabelId));
    if (!migrationHit) {
      return { admitted: false, reason: "gate:migration \u2014 r1-cleared label transition required (update + updatedFrom without r1-cleared)" };
    }
  }
  let replayed = false;
  if (isEvolutionKind) {
    if (card.reservationId) {
      const resRows = sql.exec("SELECT id FROM r1_reservations WHERE id=?", card.reservationId).toArray();
      if (resRows[0] && resRows[0].id) replayed = true;
    }
    if (!replayed) {
      if (attempts >= maxAttempts) {
        sql.exec(
          "INSERT INTO r1_breaker (key, tripped_at, reason, epoch) VALUES (?, ?, ?, ?) ON CONFLICT(key) DO UPDATE SET tripped_at=excluded.tripped_at, reason=excluded.reason",
          `halted:${uuid}`,
          now,
          `attempts=${attempts} >= max ${maxAttempts}`,
          epoch || ""
        );
        return { admitted: false, reason: `gate:card-limit \u2014 attempts=${attempts} >= ${maxAttempts}, halted` };
      }
    }
  }
  let reservationId = null;
  if (isEvolutionKind && replayed) {
    reservationId = card.reservationId;
  } else {
    if (budgetUsed() >= budget) {
      failBreaker(`daily budget ${budget} exhausted (${dayKey})`);
      return { admitted: false, reason: `gate:budget \u2014 daily budget ${budget} exhausted` };
    }
    if (!consumeBudget()) {
      return { admitted: false, reason: "gate:budget \u2014 concurrent race lost" };
    }
    if (isEvolutionKind) {
      reservationId = `r1-${now}-${Math.random().toString(36).slice(2, 8)}`;
      sql.exec(
        "INSERT INTO r1_reservations (id, card_uuid, kind, created_at) VALUES (?, ?, ?, ?)",
        reservationId,
        uuid || "",
        kind || "",
        now
      );
    }
  }
  return { admitted: true, reservationId, verdict: "gate:admit \u2014 dispatch allowed" };
}
__name(r1GateDecide, "r1GateDecide");
__name2(r1GateDecide, "r1GateDecide");
function outboxStub(env) {
  if (!env.OUTBOX) return null;
  return env.OUTBOX.get(env.OUTBOX.idFromName("singleton"));
}
__name(outboxStub, "outboxStub");
function parseLinearLabels(data) {
  const labels = data ? data.labels : void 0;
  let names = [];
  if (Array.isArray(labels)) {
    names = labels.map((n) => typeof n === "string" ? n : n && n.name);
  } else if (labels && Array.isArray(labels.nodes)) {
    names = labels.nodes.map((n) => n && n.name);
  }
  return names.filter((n) => typeof n === "string" && n.trim()).map((n) => n.trim().toLowerCase());
}
__name(parseLinearLabels, "parseLinearLabels");
__name2(parseLinearLabels, "parseLinearLabels");
function isEvolutionEvent(data) {
  if (!data) return false;
  const title = typeof data.title === "string" ? data.title.toLowerCase() : "";
  if (title.startsWith(R1_EVOLUTION_TITLE_PREFIX)) return true;
  return parseLinearLabels(data).includes("evolution-found");
}
__name(isEvolutionEvent, "isEvolutionEvent");
__name2(isEvolutionEvent, "isEvolutionEvent");
function linearLabelId(data, labelName) {
  const labels = data && data.labels;
  if (Array.isArray(labels)) {
    const hit2 = labels.find((n) => n && typeof n.name === "string" && n.name.trim().toLowerCase() === labelName);
    return hit2 && hit2.id ? String(hit2.id) : null;
  }
  const nodes = labels && Array.isArray(labels.nodes) ? labels.nodes : [];
  const hit = nodes.find((n) => n && typeof n.name === "string" && n.name.trim().toLowerCase() === labelName);
  return hit && hit.id ? String(hit.id) : null;
}
__name(linearLabelId, "linearLabelId");
__name2(linearLabelId, "linearLabelId");
async function reportDispatchOutcome(env, outcome, card) {
  const stub = outboxStub(env);
  if (!stub) return null;
  try {
    const resp = await stub.fetch("https://outbox/gate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        kind: "dispatch-receipt",
        receipt: outcome,
        card: { uuid: card && card.uuid || "", kind: card && card.kind || "" },
        epoch: String(env.BREAKER_EPOCH || ""),
        dayKey: utcDayKey(Date.now()),
        dispatchFailLimit: R1_DISPATCH_FAIL_LIMIT
      })
    });
    if (!resp.ok) return null;
    return await resp.json();
  } catch (err) {
    console.error("[r1-gate] receipt failed:", err && err.message);
    return null;
  }
}
__name(reportDispatchOutcome, "reportDispatchOutcome");
__name2(reportDispatchOutcome, "reportDispatchOutcome");
function r1FlagOn(v) {
  return v === "true" || v === true;
}
__name(r1FlagOn, "r1FlagOn");
__name2(r1FlagOn, "r1FlagOn");
function doDrainGateCheck(sql, row, payload, flags) {
  let parsedBody;
  try {
    parsedBody = JSON.parse(row.body);
  } catch {
    parsedBody = {};
  }
  const gateVerdict = parsedBody && parsedBody.gate_verdict;
  if (gateVerdict && gateVerdict.reservation_id) {
    const resRows = sql.exec("SELECT id FROM r1_reservations WHERE id=?", gateVerdict.reservation_id).toArray();
    if (resRows[0] && resRows[0].id) return {};
  }
  const ctx2 = payload.context || {};
  const isEvo = (ctx2.title || "").toLowerCase().startsWith(R1_EVOLUTION_TITLE_PREFIX) || (ctx2.labels || []).some((n) => String(n || "").trim().toLowerCase() === "evolution-found");
  if (!isEvo) {
    const gate = shouldSkipLinearDispatch({
      action: ctx2.action,
      type: ctx2.type,
      data: {
        title: ctx2.title,
        ...Array.isArray(ctx2.labels) ? { labels: { nodes: ctx2.labels.map((name) => ({ name })) } } : {}
      }
    });
    return gate ? { skip: true, reason: gate.reason } : {};
  }
  const bkRows = sql.exec("SELECT epoch, reason FROM r1_breaker WHERE key='breaker'").toArray();
  const bkRow = bkRows[0];
  if (bkRow && bkRow.epoch && String(bkRow.epoch) === String(flags.BREAKER_EPOCH || "")) {
    return { skip: true, reason: `gate:breaker \u2014 ${bkRow.reason || "tripped"}` };
  }
  const haltedRows = sql.exec("SELECT reason FROM r1_breaker WHERE key=?", `halted:${ctx2.id || ""}`).toArray();
  const halted = haltedRows[0];
  if (halted && halted.reason) return { skip: true, reason: `gate:halted \u2014 ${halted.reason}` };
  const labels = (ctx2.labels || []).map((s) => String(s || "").trim().toLowerCase());
  const hasDual = R1_EVOLUTION_LABELS.every((need) => labels.includes(need));
  const pilotList = String(flags.R1_PILOT_UUIDS || "").split(",").map((s) => s.trim()).filter(Boolean);
  if (!hasDual || !pilotList.includes(ctx2.id || "")) {
    return { skip: true, reason: "gate:not-whitelisted \u2014 evolution backlog outside pilot whitelist" };
  }
  return {};
}
__name(doDrainGateCheck, "doDrainGateCheck");
__name2(doDrainGateCheck, "doDrainGateCheck");
function gateFieldFromReason(reason) {
  const s = String(reason || "");
  if (s.startsWith("gate:card-limit")) return "halted";
  const m = s.match(/^gate:([a-z-]+)/);
  return m ? m[1] : "unknown";
}
__name(gateFieldFromReason, "gateFieldFromReason");
__name2(gateFieldFromReason, "gateFieldFromReason");
function r1Report(env, ctx, fields) {
  capturePostHog(env, ctx, {
    event_name: "r1_gate_event",
    task_id: String(fields.task_id || ""),
    gate: String(fields.gate || ""),
    reason: String(fields.reason || "").slice(0, 200),
    outcome: String(fields.outcome || ""),
    kind: String(fields.kind || ""),
    http_status: 200,
    request_id: String(fields.request_id || ""),
    event: "r1-gate"
  });
}
__name(r1Report, "r1Report");
__name2(r1Report, "r1Report");
async function admitDispatch(kind, card, env, opts) {
  const stub = outboxStub(env);
  if (!stub) return null;
  opts = opts || {};
  try {
    const now = Date.now();
    const resp = await stub.fetch("https://outbox/gate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        kind,
        card: {
          uuid: card && card.uuid || "",
          identifier: card && card.identifier || "",
          // 统一归一化（数组/nodes/null 形态都折叠成字符串数组，DO 侧不再做形状分派）
          labels: parseLinearLabels({ labels: card && card.labels }),
          action: card && card.action || "",
          updatedFromLabelIds: card && card.updatedFromLabelIds || null,
          r1ClearedLabelId: card && card.r1ClearedLabelId || "",
          pilotUuids: env.R1_PILOT_UUIDS || "",
          reservationId: card && card.reservationId || opts.reservationId || ""
        },
        epoch: String(env.BREAKER_EPOCH || ""),
        dayKey: utcDayKey(now),
        budget: envInt(env.R1_DAILY_BUDGET, 2),
        maxAttempts: envInt(env.R1_MAX_ATTEMPTS, 2),
        dispatchFailLimit: R1_DISPATCH_FAIL_LIMIT
      })
    });
    if (!resp.ok) {
      console.error("[r1-gate] DO non-ok:", resp.status);
      return null;
    }
    const verdict = await resp.json();
    if (!verdict || typeof verdict !== "object" || typeof verdict.admitted !== "boolean") return null;
    if (opts.dispatchOutcome === "accepted") {
      await reportDispatchOutcome(env, "accepted", { uuid: card && card.uuid || "", kind });
    } else if (opts.dispatchOutcome === "failed") {
      const rec = await reportDispatchOutcome(env, "failed", { uuid: card && card.uuid || "" });
      if (rec && rec.breakerTripped) {
        r1Report(env, null, {
          task_id: card.identifier || card.uuid || "",
          gate: "breaker",
          reason: rec.reason || "dispatch failures",
          outcome: "breaker-tripped",
          kind,
          request_id: ""
        });
      }
    }
    return verdict;
  } catch (err) {
    console.error("[r1-gate] DO unreachable, fail-closed:", err && err.message);
    return null;
  }
}
__name(admitDispatch, "admitDispatch");
__name2(admitDispatch, "admitDispatch");
async function enqueueEvolutionWaiting(env, payload) {
  const stub = outboxStub(env);
  if (!stub) return false;
  try {
    const resp = await stub.fetch("https://outbox/waiting", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        uuid: payload.data && payload.data.id || `synthetic-${Date.now()}`,
        body: JSON.stringify(payload),
        updatedFrom: JSON.stringify(payload.updatedFrom || null)
      })
    });
    return resp.ok;
  } catch (err) {
    console.error("[r1-waiting] enqueue failed:", err && err.message);
    return false;
  }
}
__name(enqueueEvolutionWaiting, "enqueueEvolutionWaiting");
__name2(enqueueEvolutionWaiting, "enqueueEvolutionWaiting");
async function handleWaitingReplay(env, ctx) {
  const stub = outboxStub(env);
  if (!stub) return;
  let rows;
  try {
    const resp = await stub.fetch("https://outbox/waiting-replay", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ replayWindowMs: R1_REPLAY_WINDOW_MS })
    });
    if (!resp.ok) return;
    rows = (await resp.json()).rows || [];
  } catch (err) {
    console.error("[r1-waiting] replay fetch failed:", err && err.message);
    return;
  }
  for (const row of rows) {
    let payload;
    try {
      payload = JSON.parse(row.body);
    } catch {
      payload = null;
    }
    const card = {
      uuid: row.uuid,
      identifier: payload && payload.data && payload.data.identifier || "",
      labels: parseLinearLabels(payload && payload.data),
      action: payload && payload.action || "",
      updatedFromLabelIds: payload && payload.updatedFrom && Array.isArray(payload.updatedFrom.labelIds) ? payload.updatedFrom.labelIds : null,
      r1ClearedLabelId: linearLabelId(payload && payload.data, "r1-cleared"),
      pilotUuids: env.R1_PILOT_UUIDS || ""
    };
    const data = payload && payload.data || {};
    const verdict = await admitDispatch("linear-gateway", card, env);
    if (!verdict || !verdict.admitted) {
      const reason = verdict && verdict.reason || "gate:do-unreachable \u2014 fail-closed";
      await markWaiting(env, row.uuid, "dropped", reason);
      r1Report(env, ctx, { task_id: card.identifier || row.uuid, gate: gateFieldFromReason(reason), reason, outcome: "rejected", kind: "linear-gateway", request_id: `waiting:${row.uuid}` });
      continue;
    }
    const dispatchPayload = {
      kind: "linear-gateway",
      task_id: card.identifier || row.uuid,
      repo: resolveLinearRepo(data.team && data.team.key || ""),
      context: {
        action: payload.action,
        type: payload.type,
        identifier: card.identifier,
        id: row.uuid,
        team_key: data.team && data.team.key || "",
        title: data.title || "",
        labels: parseLinearLabels(data),
        labelTransition: true,
        updatedFromLabelIds: card.updatedFromLabelIds || []
      },
      source: "linear-waiting-replay"
    };
    try {
      await dispatchToGitHub(env, dispatchPayload);
      await reportDispatchOutcome(env, "accepted", { uuid: card.uuid, kind: "linear-gateway" });
      await markWaiting(env, row.uuid, "dispatched", null, verdict.reservationId);
      r1Report(env, ctx, { task_id: dispatchPayload.task_id, gate: "dispatch", reason: "", outcome: "dispatched", kind: "linear-gateway", request_id: `waiting:${row.uuid}` });
    } catch (err) {
      const outboxBody = JSON.stringify({ type: "github-dispatch", payload: dispatchPayload, gate_verdict: { reservation_id: verdict.reservationId } });
      const queued = await enqueueOutbox(env, ctx, `waiting-${row.uuid}`, "linear-to-droid", "github-dispatch", "GH_DISPATCH_TOKEN", outboxBody);
      await markWaiting(env, row.uuid, queued ? "queued" : "dropped", queued ? null : "re-enqueue failed", verdict.reservationId);
      const rec = await reportDispatchOutcome(env, "failed", { identifier: card.identifier });
      if (rec && rec.breakerTripped) {
        r1Report(env, ctx, { task_id: card.identifier || row.uuid, gate: "breaker", reason: rec.reason || "dispatch failures", outcome: "breaker-tripped", kind: "linear-gateway", request_id: `waiting:${row.uuid}` });
      }
      r1Report(env, ctx, { task_id: dispatchPayload.task_id, gate: "dispatch", reason: err && err.message || "dispatch failed", outcome: "dispatch-failed", kind: "linear-gateway", request_id: `waiting:${row.uuid}` });
    }
  }
}
__name(handleWaitingReplay, "handleWaitingReplay");
__name2(handleWaitingReplay, "handleWaitingReplay");
async function markWaiting(env, uuid, status, dropReason, reservationId) {
  const stub = outboxStub(env);
  if (!stub) return;
  try {
    await stub.fetch("https://outbox/waiting-mark", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ uuid, status, dropReason: dropReason || "", reservationId: reservationId || "" })
    });
  } catch (err) {
    console.error("[r1-waiting] mark failed:", err && err.message);
  }
}
__name(markWaiting, "markWaiting");
__name2(markWaiting, "markWaiting");
async function enqueueOutbox(env, ctx, requestId, route2, path, tokenSecret, body) {
  const stub = outboxStub(env);
  if (!stub) return false;
  try {
    const resp = await stub.fetch("https://outbox/enqueue", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ requestId, route: route2, path, tokenSecret, body })
    });
    if (!resp.ok) console.error("[outbox] enqueue non-ok:", resp.status);
    return resp.ok;
  } catch (err) {
    console.error("[outbox] enqueue failed:", err && err.message);
    return false;
  }
}
__name(enqueueOutbox, "enqueueOutbox");
async function drainOutbox(env, ctx) {
  const stub = outboxStub(env);
  if (!stub) return;
  try {
    const resp = await stub.fetch("https://outbox/drain", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        CI_TOKEN: env.CI_TOKEN || "",
        GATEWAY_SECRET: env.GATEWAY_SECRET || "",
        WIKI_TOKEN: env.WIKI_TOKEN || "",
        LINEAR_WEBHOOK_TOKEN: env.LINEAR_WEBHOOK_TOKEN || "",
        POSTHOG_TOKEN: env.POSTHOG_TOKEN || "",
        GH_DISPATCH_TOKEN: env.GH_DISPATCH_TOKEN || "",
        // R1 四闸：drain 内部对 linear-gateway 行检查 env flag（flag 随请求体传入 DO）
        flags: {
          R1_ROUTE_LINEAR: env.R1_ROUTE_LINEAR,
          R1_PILOT_UUIDS: env.R1_PILOT_UUIDS || "",
          BREAKER_EPOCH: String(env.BREAKER_EPOCH || "")
        }
      })
    });
    const r = await resp.json();
    if (r.attempted > 0) console.log("[outbox] drain:", JSON.stringify(r));
    if (r.delivered > 0 || r.dead > 0) {
      capturePostHog(env, ctx, {
        route: "outbox",
        event: "drain",
        outcome: r.dead > 0 ? "error" : "forwarded",
        http_status: 200,
        request_id: `outbox-drain-${Date.now()}`
      });
    }
  } catch (err) {
    console.error("[outbox] drain failed:", err && err.message);
  }
}
__name(drainOutbox, "drainOutbox");
__name2(drainOutbox, "drainOutbox");
function detectLinear(githubEvent, payload) {
  if (!payload || !payload.webhookId) return { isLinear: false };
  if (!payload.action || !payload.type || !payload.data) {
    return { isLinear: false };
  }
  return { isLinear: true, resourceType: payload.type };
}
__name(detectLinear, "detectLinear");
__name2(detectLinear, "detectLinear");
function route(githubEvent, payload, headers) {
  const event = githubEvent || "";
  const hdrs = headers || {};
  const posthogToken = hdrs["x-posthog-token"] || hdrs["X-Posthog-Token"] || "";
  if (posthogToken) {
    return {
      action: "forward",
      route: "posthog-error",
      event: "posthog",
      path: "/hooks/posthog-error",
      tokenSecret: "POSTHOG_PASSTHROUGH"
    };
  }
  const linearDetect = detectLinear(event, payload);
  if (linearDetect.isLinear) {
    if (linearDetect.resourceType === "Issue" || linearDetect.resourceType === "Comment") {
      return {
        action: "forward",
        route: "linear-to-droid",
        event: `linear-${linearDetect.resourceType.toLowerCase()}`,
        path: "/hooks/linear-to-droid",
        tokenSecret: "LINEAR_WEBHOOK_TOKEN"
      };
    }
    return {
      action: "none",
      route: "none",
      event: `linear-${(linearDetect.resourceType || "unknown").toLowerCase()}`,
      reason: `Linear resource type '${linearDetect.resourceType}' \u2014 no forwarding rule`
    };
  }
  if (!event && payload && payload.repo && payload.pr_number !== void 0) {
    return {
      action: "forward",
      route: "ci-complete",
      event: "actions-notify",
      path: "/hooks/ci-complete",
      tokenSecret: "CI_TOKEN"
    };
  }
  if (event === "push") {
    return {
      action: "forward",
      route: "wiki-refresh",
      event: "push",
      path: "/hooks/wiki-refresh",
      tokenSecret: "WIKI_TOKEN"
    };
  }
  if (event === "ping") {
    return {
      action: "none",
      route: "none",
      event: "ping",
      reason: "ping event \u2014 handshake only"
    };
  }
  if (event === "check_run") {
    const action = payload && payload.action;
    const conclusion = payload && payload.check_run && payload.check_run.conclusion;
    if (action === "completed") {
      const okConclusions = ["success", "skipped", "neutral"];
      if (conclusion && !okConclusions.includes(conclusion)) {
        return {
          action: "none",
          route: "none",
          event: "check_run",
          reason: `check_run completed with conclusion=${conclusion} \u2014 log only, ci-complete channel covers CI notification`
        };
      }
      return {
        action: "none",
        route: "none",
        event: "check_run",
        reason: `check_run completed with conclusion=${conclusion || "unknown"} \u2014 no forwarding, ci-complete channel covers`
      };
    }
    return {
      action: "none",
      route: "none",
      event: "check_run",
      reason: "check_run \u2014 no forwarding for this action/conclusion"
    };
  }
  return {
    action: "none",
    route: "none",
    event: event || "unknown",
    reason: `event '${event || "unknown"}' \u2014 no forwarding rule`
  };
}
__name(route, "route");
__name2(route, "route");
var ERROR_REPO_MAP = [
  { prefix: "infra_core", repo: "hdot123/infraro-core" },
  { prefix: "infraro_core", repo: "hdot123/infraro-core" },
  { prefix: "infraro", repo: "hdot123/infraro" },
  { prefix: "memory_core", repo: "hdot123-org/memory" },
  { prefix: "memory", repo: "hdot123-org/memory" },
  { prefix: "mencbo", repo: "hdot123-org/mencbo" }
];
var ERROR_REPO_DEFAULT = "hdot123/infraro-core";
var EXECUTOR_HOST_REPO = "hdot123/infraro-core";
var LINEAR_TEAM_REPO_MAP = {
  "INFRA": "hdot123/infraro-core",
  "GW": "hdot123/gateway-admin",
  "WB": "hdot123/workbot",
  "TIKU": "hdot123/tiku",
  "JX": "hdot123/jiaoxue",
  "YZ": "hdot123/youzy"
};
function resolveErrorRepo(failedEvent) {
  const prefix = (failedEvent || "").split(".")[0];
  for (const entry of ERROR_REPO_MAP) {
    if (prefix && prefix.includes(entry.prefix)) return entry.repo;
  }
  return ERROR_REPO_DEFAULT;
}
__name(resolveErrorRepo, "resolveErrorRepo");
__name2(resolveErrorRepo, "resolveErrorRepo");
function resolveLinearRepo(teamKey) {
  return LINEAR_TEAM_REPO_MAP[(teamKey || "").toUpperCase()] || "hdot123/infraro-core";
}
__name(resolveLinearRepo, "resolveLinearRepo");
__name2(resolveLinearRepo, "resolveLinearRepo");
var LINEAR_FINGERPRINT_TITLE_PREFIX = "droid-task \u6267\u884C\u5931\u8D25";
var LINEAR_SKIP_LABELS = ["automation", "infra-failed"];
function linearLabelNames(data) {
  const nodes = data && data.labels && Array.isArray(data.labels.nodes) ? data.labels.nodes : [];
  return nodes.map((n) => n && n.name).filter(Boolean);
}
__name(linearLabelNames, "linearLabelNames");
__name2(linearLabelNames, "linearLabelNames");
function shouldSkipLinearDispatch(event) {
  const action = event && event.action;
  const type = event && event.type;
  const data = event && event.data;
  if (type !== "Issue" || action !== "create") {
    return { reason: `gate:action \u2014 only Issue.create dispatches, got ${type || "unknown"}.${action || "unknown"}` };
  }
  const title = data && data.title || data && data.issue && data.issue.title || "";
  if (typeof title === "string" && title.startsWith(LINEAR_FINGERPRINT_TITLE_PREFIX)) {
    return { reason: `gate:title \u2014 fingerprint title prefix '${LINEAR_FINGERPRINT_TITLE_PREFIX}' (fallback-issue loop)` };
  }
  const hitLabel = linearLabelNames(data).find((n) => LINEAR_SKIP_LABELS.includes(n));
  if (hitLabel) {
    return { reason: `gate:label \u2014 skip label '${hitLabel}'` };
  }
  return null;
}
__name(shouldSkipLinearDispatch, "shouldSkipLinearDispatch");
__name2(shouldSkipLinearDispatch, "shouldSkipLinearDispatch");
async function dispatchToGitHub(env, payload) {
  const { kind, task_id, repo, context, source } = payload;
  const dispatchUrl = `${GITHUB_API_BASE}/repos/${EXECUTOR_HOST_REPO}/dispatches`;
  const headers = {
    "Authorization": `Bearer ${env.GH_DISPATCH_TOKEN}`,
    "Accept": "application/vnd.github+json",
    "Content-Type": "application/json",
    "User-Agent": "webhook-gateway/1.0"
  };
  const body = JSON.stringify({
    event_type: "droid-task",
    client_payload: { kind, task_id, repo, context, source }
  });
  const resp = await fetch(dispatchUrl, { method: "POST", headers, body });
  if (!resp.ok) {
    const text = await resp.text().catch(() => "");
    throw new Error(`dispatch failed: ${resp.status} ${text}`);
  }
  return resp;
}
__name(dispatchToGitHub, "dispatchToGitHub");
__name2(dispatchToGitHub, "dispatchToGitHub");
var CI_WEBHOOK_BASE = "https://ci-webhook.exa.edu.kg";
function withGatewaySecret(headers, env) {
  if (env && env.GATEWAY_SECRET) headers["X-Gateway-Secret"] = env.GATEWAY_SECRET;
  return headers;
}
__name(withGatewaySecret, "withGatewaySecret");
var GITHUB_API_BASE = "https://api.github.com";
var POSTHOG_CAPTURE_URL = "https://us.posthog.com/capture/";
var MAX_RETRIES = 2;
var RETRY_BASE_MS = 500;
var IDEMPOTENCY_WINDOW_SEC = 600;
var POSTHOG_CAPTURE_TIMEOUT_MS = 2e3;
async function verifySignature(payload, signature, secret) {
  if (!secret) {
    return false;
  }
  if (!signature) {
    return false;
  }
  const encoder = new TextEncoder();
  const key = await crypto.subtle.importKey(
    "raw",
    encoder.encode(secret),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"]
  );
  const sig = await crypto.subtle.sign("HMAC", key, encoder.encode(payload));
  const expected = "sha256=" + arrayBufferToHex(sig);
  if (expected.length !== signature.length) return false;
  let diff = 0;
  for (let i = 0; i < expected.length; i++) {
    diff |= expected.charCodeAt(i) ^ signature.charCodeAt(i);
  }
  return diff === 0;
}
__name(verifySignature, "verifySignature");
__name2(verifySignature, "verifySignature");
function arrayBufferToHex(buffer) {
  return Array.from(new Uint8Array(buffer)).map((b) => b.toString(16).padStart(2, "0")).join("");
}
__name(arrayBufferToHex, "arrayBufferToHex");
__name2(arrayBufferToHex, "arrayBufferToHex");
async function fetchWithRetry(url, options, retries = MAX_RETRIES) {
  let lastError;
  for (let attempt = 0; attempt <= retries; attempt++) {
    try {
      const resp = await fetch(url, options);
      if (resp.ok || resp.status >= 300 && resp.status < 500) {
        return resp;
      }
      lastError = new Error(`HTTP ${resp.status}`);
    } catch (err) {
      lastError = err;
    }
    if (attempt < retries) {
      const delay = RETRY_BASE_MS * Math.pow(2, attempt);
      await sleep(delay);
    }
  }
  throw lastError;
}
__name(fetchWithRetry, "fetchWithRetry");
__name2(fetchWithRetry, "fetchWithRetry");
function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}
__name(sleep, "sleep");
__name2(sleep, "sleep");
var POSTHOG_ALLOWED_FIELDS = /* @__PURE__ */ new Set([
  "route",
  "event",
  "repo",
  "outcome",
  "http_status",
  "duration_ms",
  "request_id",
  // R1 四闸扩展字段（r1_gate_event 独立通道用；与 cf_worker_request 天然隔离）
  "gate",
  "reason",
  "task_id",
  "kind"
]);
function capturePostHog(env, ctx, metadata) {
  if (metadata === void 0 && ctx && typeof ctx.waitUntil !== "function") {
    metadata = ctx;
    ctx = null;
  }
  const key = env.POSTHOG_CAPTURE_KEY;
  if (!key) {
    console.warn("[posthog] POSTHOG_CAPTURE_KEY not configured, capture skipped");
    return;
  }
  const eventName = metadata.event_name === "r1_gate_event" ? "r1_gate_event" : "cf_worker_request";
  const properties = {};
  for (const k of Object.keys(metadata)) {
    try {
      if (POSTHOG_ALLOWED_FIELDS.has(k)) {
        properties[k] = metadata[k];
      }
    } catch (err) {
      console.warn(`[posthog] field ${k} read failed, skipped: ${err && err.message}`);
    }
  }
  let body;
  try {
    body = JSON.stringify({
      api_key: key,
      event: eventName,
      properties: {
        distinct_id: "webhook-gateway",
        ...properties
      }
    });
  } catch (err) {
    console.warn(`[posthog] payload build failed, event dropped: ${err && err.message}`);
    return Promise.resolve();
  }
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), POSTHOG_CAPTURE_TIMEOUT_MS);
  const promise = fetch(POSTHOG_CAPTURE_URL, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body,
    signal: controller.signal
  }).then((resp) => {
    clearTimeout(timeout);
    if (!resp.ok) {
      console.warn(`[posthog] capture response ${resp.status}`);
    }
  }).catch((err) => {
    clearTimeout(timeout);
    console.warn(`[posthog] capture failed: ${err.message}`);
  });
  if (ctx && typeof ctx.waitUntil === "function") {
    ctx.waitUntil(promise);
  }
  return promise;
}
__name(capturePostHog, "capturePostHog");
__name2(capturePostHog, "capturePostHog");
async function handleFetch(request, env, ctx) {
  const url = new URL(request.url);
  const method = request.method.toUpperCase();
  const pathname = url.pathname;
  if ((pathname === "/webhook/events" || pathname === "/webhook/posthog-error") && method !== "POST") {
    return jsonResponse(
      { status: "error", error: "Method Not Allowed" },
      405
    );
  }
  if (pathname === "/hooks/ci-complete" && method === "POST") {
    return handleGitHubWebhook(request, env, ctx);
  }
  if (pathname === "/webhook/events" && method === "POST") {
    return handleGitHubWebhook(request, env, ctx);
  }
  if (pathname === "/webhook/posthog-error" && method === "POST") {
    return handlePosthogError(request, env, ctx);
  }
  if (pathname === "/health") {
    return jsonResponse({ status: "ok" });
  }
  if (pathname === "/outbox" && method === "GET") {
    const stub = outboxStub(env);
    if (!stub) return jsonResponse({ status: "error", error: "Outbox not configured" }, 503);
    try {
      const resp = await stub.fetch("https://outbox/list");
      const data = await resp.json();
      return jsonResponse(data);
    } catch (err) {
      console.error("[outbox] list failed:", err && err.message);
      return jsonResponse({ status: "error", error: "Failed to fetch outbox" }, 500);
    }
  }
  if (pathname === "/" || pathname === "/health") {
    let outbox = null;
    const stub = outboxStub(env);
    if (stub) {
      try {
        const r = await (await stub.fetch("https://outbox/stats")).json();
        outbox = { pending: r.pending, dead: r.dead, waiting: r.waiting };
      } catch (err) {
        outbox = { error: String(err && err.message || err) };
      }
    }
    return jsonResponse({ status: "ok", service: "webhook-gateway", outbox });
  }
  return jsonResponse({ status: "error", error: "Not Found" }, 404);
}
__name(handleFetch, "handleFetch");
__name2(handleFetch, "handleFetch");
async function handleGitHubWebhook(request, env, ctx) {
  const startTime = Date.now();
  const body = await request.text();
  const signature = request.headers.get("x-hub-signature-256");
  const githubEvent = request.headers.get("x-github-event") || "";
  const requestId = request.headers.get("linear-delivery") || request.headers.get("x-github-delivery") || "";
  const secret = env.GITHUB_WEBHOOK_SECRET || null;
  const ciToken = env.CI_TOKEN || null;
  const inboundCiToken = request.headers.get("x-ci-token") || "";
  let hmacValid = false;
  let tokenValid = false;
  if (secret && signature) {
    hmacValid = await verifySignature(body, signature, secret);
  }
  if (ciToken && inboundCiToken && ciToken === inboundCiToken) {
    tokenValid = true;
  }
  const linearSignature = request.headers.get("linear-signature") || request.headers.get("x-linear-signature") || "";
  let linearValid = false;
  if (env.LINEAR_WEBHOOK_TOKEN && linearSignature) {
    linearValid = await verifySignature(body, "sha256=" + linearSignature, env.LINEAR_WEBHOOK_TOKEN);
  }
  const inboundPosthogToken = request.headers.get("x-posthog-token") || "";
  let posthogValid = false;
  if (env.POSTHOG_TOKEN && inboundPosthogToken && env.POSTHOG_TOKEN === inboundPosthogToken) {
    posthogValid = true;
  }
  if (!hmacValid && !tokenValid && !linearValid && !posthogValid) {
    const duration = Date.now() - startTime;
    capturePostHog(env, ctx, {
      route: "github-webhook",
      event: githubEvent,
      outcome: "rejected",
      http_status: 401,
      duration_ms: duration,
      request_id: requestId
    });
    return jsonResponse(
      { status: "error", error: "Authentication failed" },
      401
    );
  }
  let payload;
  try {
    payload = JSON.parse(body);
  } catch {
    const duration = Date.now() - startTime;
    capturePostHog(env, ctx, {
      route: "github-webhook",
      event: githubEvent,
      outcome: "rejected",
      http_status: 400,
      duration_ms: duration,
      request_id: requestId
    });
    return jsonResponse({ status: "error", error: "Invalid JSON" }, 400);
  }
  const headersObj = {};
  for (const [key, value] of request.headers.entries()) {
    headersObj[key.toLowerCase()] = value;
  }
  const decision = route(githubEvent, payload, headersObj);
  const repo = payload.repository?.full_name || "";
  if (decision.action === "none") {
    const duration = Date.now() - startTime;
    capturePostHog(env, ctx, {
      route: decision.route,
      event: decision.event,
      repo,
      outcome: "ok",
      http_status: 200,
      duration_ms: duration,
      request_id: requestId
    });
    return jsonResponse({
      status: "ok",
      route: decision.route,
      event: decision.event,
      forwarded: false,
      reason: decision.reason || "no forwarding required"
    });
  }
  const targetUrl = CI_WEBHOOK_BASE + decision.path;
  const headers = {
    "Content-Type": "application/json",
    "User-Agent": "webhook-gateway/1.0"
  };
  withGatewaySecret(headers, env);
  if (decision.tokenSecret === "CI_TOKEN") {
    headers["X-CI-Token"] = env.CI_TOKEN || "";
  } else if (decision.tokenSecret === "WIKI_TOKEN") {
    headers["X-Wiki-Token"] = env.WIKI_TOKEN || "";
    headers["X-GitHub-Event"] = "push";
  } else if (decision.tokenSecret === "LINEAR_WEBHOOK_TOKEN") {
    headers["X-Webhook-Token"] = env.LINEAR_WEBHOOK_TOKEN || "";
  } else if (decision.tokenSecret === "POSTHOG_PASSTHROUGH") {
    headers["X-Posthog-Token"] = headersObj["x-posthog-token"] || "";
  }
  let forwardBody = body;
  if (decision.tokenSecret === "LINEAR_WEBHOOK_TOKEN") {
    const linearDetect = detectLinear(githubEvent, payload);
    if (linearDetect.isLinear && (linearDetect.resourceType === "Issue" || linearDetect.resourceType === "Comment")) {
      const reconstructed = {
        action: payload.action,
        type: payload.type,
        data: payload.data
      };
      if (payload.updatedFrom !== void 0) reconstructed.updatedFrom = payload.updatedFrom;
      forwardBody = JSON.stringify(reconstructed);
    }
  }
  if (decision.route === "linear-to-droid") {
    let parsed;
    try {
      parsed = JSON.parse(forwardBody);
    } catch {
      parsed = {};
    }
    const { action, type, data, updatedFrom } = parsed;
    const linearHeaders = request.headers;
    const deliveryId = linearHeaders.get("linear-delivery") || requestId;
    if (isEvolutionEvent(data)) {
      const flagOn = r1FlagOn(env.R1_ROUTE_LINEAR);
      if (!flagOn) {
        const queuedOk = await enqueueEvolutionWaiting(env, { action, type, data, updatedFrom });
        const duration = Date.now() - startTime;
        capturePostHog(env, ctx, {
          route: decision.route,
          event: decision.event,
          repo: resolveLinearRepo(data?.team?.key || ""),
          outcome: queuedOk ? "queued" : "error",
          http_status: queuedOk ? 200 : 502,
          duration_ms: duration,
          request_id: deliveryId
        });
        if (queuedOk) {
          return jsonResponse({
            status: "ok",
            route: decision.route,
            event: decision.event,
            forwarded: false,
            queued: true,
            waiting: true,
            detail: "evolution event queued for R1 channel (gate closed \u2014 queued, not forwarded)"
          });
        }
        return jsonResponse({
          status: "error",
          error: "Evolution queue unavailable",
          route: decision.route,
          event: decision.event
        }, 502);
      }
      let cached = null;
      if (deliveryId) {
        try {
          const vresp = await (outboxStub(env) || { fetch: /* @__PURE__ */ __name(async () => ({ ok: false }), "fetch") }).fetch("https://outbox/verdict", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ delivery: deliveryId })
          });
          if (vresp.ok) cached = (await vresp.json()).cached;
        } catch {
          cached = null;
        }
      }
      if (cached && cached.admitted) {
        const dispatchPayload2 = {
          kind: "linear-gateway",
          task_id: data?.identifier || data?.id || `linear-${Date.now()}`,
          repo: resolveLinearRepo(data?.team?.key || ""),
          context: {
            action,
            type,
            identifier: data?.identifier || "",
            id: data?.id || "",
            team_key: data?.team?.key || "",
            title: data?.title || "",
            labels: parseLinearLabels(data),
            labelTransition: true,
            updatedFromLabelIds: Array.isArray(updatedFrom?.labelIds) ? updatedFrom.labelIds : [],
            replay: true
          },
          source: "linear-webhook"
        };
        try {
          await dispatchToGitHub(env, dispatchPayload2);
          return jsonResponse({ status: "ok", route: decision.route, event: decision.event, forwarded: true, dispatched: true, deduped: true });
        } catch {
          return jsonResponse({ status: "error", error: "Dispatch failed", route: decision.route, event: decision.event }, 502);
        }
      }
      const card = {
        uuid: data?.id || "",
        identifier: data?.identifier || "",
        labels: parseLinearLabels(data),
        action,
        updatedFromLabelIds: Array.isArray(updatedFrom?.labelIds) ? updatedFrom.labelIds : null,
        r1ClearedLabelId: linearLabelId(data, "r1-cleared") || ""
      };
      const verdict = await admitDispatch("linear-gateway", card, env);
      if (!verdict || !verdict.admitted) {
        const reason = verdict && verdict.reason || "gate:do-unreachable \u2014 fail-closed (DO unavailable)";
        console.log(`[r1-gate] reject evolution dispatch: ${reason}`);
        const duration = Date.now() - startTime;
        r1Report(env, ctx, {
          task_id: card.identifier || card.uuid,
          gate: gateFieldFromReason(reason),
          reason,
          outcome: "rejected",
          kind: "linear-gateway",
          request_id: deliveryId
        });
        capturePostHog(env, ctx, {
          route: decision.route,
          event: decision.event,
          repo: resolveLinearRepo(data?.team?.key || ""),
          outcome: "gated",
          http_status: 200,
          duration_ms: duration,
          request_id: deliveryId
        });
        return jsonResponse({
          status: "ok",
          route: decision.route,
          event: decision.event,
          forwarded: false,
          gated: true,
          reason
        });
      }
      if (deliveryId) {
        try {
          await outboxStub(env).fetch("https://outbox/verdict", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ delivery: deliveryId, verdict })
          });
        } catch {
        }
      }
      const teamKey = data?.team?.key || "";
      const issueRef = data?.identifier || "";
      const issueUuid = data?.id || "";
      const title = data?.title || "";
      const repo2 = resolveLinearRepo(teamKey);
      const dispatchPayload = {
        kind: "linear-gateway",
        task_id: issueRef || issueUuid || `linear-${Date.now()}`,
        repo: repo2,
        context: {
          action,
          type,
          identifier: issueRef,
          id: issueUuid,
          team_key: teamKey,
          title,
          labels: parseLinearLabels(data),
          // 入队时算好的标签迁移标记（update 且 updatedFrom 无 r1-cleared 而当前有）
          labelTransition: !!(action === "update" && card.updatedFromLabelIds && card.r1ClearedLabelId && !card.updatedFromLabelIds.includes(card.r1ClearedLabelId)),
          updatedFromLabelIds: card.updatedFromLabelIds || []
        },
        source: "linear-webhook"
      };
      try {
        await dispatchToGitHub(env, dispatchPayload);
        await reportDispatchOutcome(env, "accepted", { uuid: card.uuid, kind: "linear-gateway" });
        const duration = Date.now() - startTime;
        r1Report(env, ctx, {
          task_id: dispatchPayload.task_id,
          gate: "dispatch",
          reason: "",
          outcome: "dispatched",
          kind: "linear-gateway",
          request_id: deliveryId
        });
        capturePostHog(env, ctx, {
          route: decision.route,
          event: decision.event,
          repo: repo2,
          outcome: "dispatched",
          http_status: 200,
          duration_ms: duration,
          request_id: deliveryId
        });
        return jsonResponse({
          status: "ok",
          route: decision.route,
          event: decision.event,
          forwarded: true,
          dispatched: true
        });
      } catch (err) {
        console.error("[r1-dispatch] failed:", err && err.message);
        const duration = Date.now() - startTime;
        const outboxBody = JSON.stringify({ type: "github-dispatch", payload: dispatchPayload, gate_verdict: { reservation_id: verdict.reservationId } });
        const queued = await enqueueOutbox(env, ctx, deliveryId, decision.route, "github-dispatch", "GH_DISPATCH_TOKEN", outboxBody);
        const rec = await reportDispatchOutcome(env, "failed", { identifier: dispatchPayload.task_id });
        if (rec && rec.breakerTripped) {
          r1Report(env, ctx, { task_id: dispatchPayload.task_id, gate: "breaker", reason: rec.reason || "dispatch failures", outcome: "breaker-tripped", kind: "linear-gateway", request_id: deliveryId });
        }
        capturePostHog(env, ctx, {
          route: decision.route,
          event: decision.event,
          repo: repo2,
          outcome: queued ? "queued" : "error",
          http_status: queued ? 200 : 502,
          duration_ms: duration,
          request_id: deliveryId
        });
        if (queued) {
          return jsonResponse({
            status: "ok",
            route: decision.route,
            event: decision.event,
            forwarded: false,
            queued: true,
            detail: "dispatch failed \u2014 persisted to durable outbox, cron will redeliver"
          });
        }
        return jsonResponse({
          status: "error",
          error: "Dispatch failed",
          detail: err.message,
          route: decision.route,
          event: decision.event
        }, 502);
      }
    }
    if (r1FlagOn(env.R1_ROUTE_LINEAR)) {
      const gate = shouldSkipLinearDispatch({ action, type, data });
      if (gate) {
        console.log(`[r1-gate] skip dispatch: ${gate.reason}`);
        const duration = Date.now() - startTime;
        capturePostHog(env, ctx, {
          route: decision.route,
          event: decision.event,
          repo: resolveLinearRepo(data?.team?.key || ""),
          outcome: "skipped",
          http_status: 200,
          duration_ms: duration,
          request_id: requestId
        });
        return jsonResponse({
          status: "ok",
          route: decision.route,
          event: decision.event,
          forwarded: false,
          dispatched: false,
          skipped: true,
          reason: gate.reason
        });
      }
      const teamKey = data?.team?.key || "";
      const issueRef = data?.identifier || "";
      const issueUuid = data?.id || "";
      const title = data?.title || "";
      const repo2 = resolveLinearRepo(teamKey);
      const dispatchPayload = {
        kind: "linear-gateway",
        task_id: issueRef || issueUuid || `linear-${Date.now()}`,
        repo: repo2,
        context: { action, type, identifier: issueRef, id: issueUuid, team_key: teamKey, title, labels: parseLinearLabels(data) },
        source: "linear-webhook"
      };
      try {
        await dispatchToGitHub(env, dispatchPayload);
        const duration = Date.now() - startTime;
        capturePostHog(env, ctx, {
          route: decision.route,
          event: decision.event,
          repo: repo2,
          outcome: "dispatched",
          http_status: 200,
          duration_ms: duration,
          request_id: requestId
        });
        return jsonResponse({
          status: "ok",
          route: decision.route,
          event: decision.event,
          forwarded: true,
          dispatched: true
        });
      } catch (err) {
        console.error("[r1-dispatch] failed:", err && err.message);
        const duration = Date.now() - startTime;
        const outboxBody = JSON.stringify({ type: "github-dispatch", payload: dispatchPayload });
        const queued = await enqueueOutbox(env, ctx, requestId, decision.route, "github-dispatch", "GH_DISPATCH_TOKEN", outboxBody);
        capturePostHog(env, ctx, {
          route: decision.route,
          event: decision.event,
          repo: repo2,
          outcome: queued ? "queued" : "error",
          http_status: queued ? 200 : 502,
          duration_ms: duration,
          request_id: requestId
        });
        if (queued) {
          return jsonResponse({
            status: "ok",
            route: decision.route,
            event: decision.event,
            forwarded: false,
            queued: true,
            detail: "dispatch failed \u2014 persisted to durable outbox, cron will redeliver"
          });
        }
        return jsonResponse({
          status: "error",
          error: "Dispatch failed",
          detail: err.message,
          route: decision.route,
          event: decision.event
        }, 502);
      }
    }
  }
  try {
    await fetchWithRetry(targetUrl, {
      method: "POST",
      headers,
      body: forwardBody
    });
    const duration = Date.now() - startTime;
    capturePostHog(env, ctx, {
      route: decision.route,
      event: decision.event,
      repo,
      outcome: "forwarded",
      http_status: 200,
      duration_ms: duration,
      request_id: requestId
    });
  } catch (err) {
    const duration = Date.now() - startTime;
    const queued = await enqueueOutbox(env, ctx, requestId, decision.route, decision.path, decision.tokenSecret, forwardBody);
    capturePostHog(env, ctx, {
      route: decision.route,
      event: decision.event,
      repo,
      outcome: queued ? "queued" : "error",
      http_status: queued ? 200 : 502,
      duration_ms: duration,
      request_id: requestId
    });
    if (queued) {
      return jsonResponse({
        status: "ok",
        route: decision.route,
        event: decision.event,
        forwarded: false,
        queued: true,
        detail: "target unreachable \u2014 persisted to durable outbox, cron will redeliver"
      });
    }
    return jsonResponse(
      {
        status: "error",
        error: "Forwarding failed",
        detail: err.message,
        route: decision.route,
        event: decision.event
      },
      502
    );
  }
  return jsonResponse({
    status: "ok",
    route: decision.route,
    event: decision.event,
    forwarded: true
  });
}
__name(handleGitHubWebhook, "handleGitHubWebhook");
__name2(handleGitHubWebhook, "handleGitHubWebhook");
async function handlePosthogError(request, env, ctx) {
  const startTime = Date.now();
  const body = await request.text();
  const posthogToken = request.headers.get("x-posthog-token") || "";
  if (!env.POSTHOG_TOKEN || posthogToken !== env.POSTHOG_TOKEN) {
    const duration = Date.now() - startTime;
    capturePostHog(env, ctx, {
      route: "posthog-error",
      event: "posthog-error",
      outcome: "rejected",
      http_status: 401,
      duration_ms: duration
    });
    return jsonResponse(
      { status: "error", error: "Authentication failed" },
      401
    );
  }
  if (r1FlagOn(env.R1_ROUTE_ERROR)) {
    let parsed;
    try {
      parsed = JSON.parse(body);
    } catch {
      parsed = {};
    }
    const { error_type, method, failed_event, count, last_seen, trigger_type } = parsed;
    const repo = resolveErrorRepo(failed_event);
    const verdict = await admitDispatch("error-gateway", { uuid: "", identifier: "", labels: [] }, env);
    if (!verdict || !verdict.admitted) {
      const reason = verdict && verdict.reason || "gate:do-unreachable \u2014 fail-closed (DO unavailable)";
      console.log(`[r1-gate] reject error-gateway dispatch: ${reason}`);
      r1Report(env, ctx, {
        task_id: `${error_type || "unknown"}:${method || "unknown"}:${failed_event || "unknown"}`,
        gate: gateFieldFromReason(reason),
        reason,
        outcome: "rejected",
        kind: "error-gateway",
        request_id: ""
      });
      return jsonResponse({
        status: "ok",
        route: "posthog-error",
        forwarded: false,
        gated: true,
        reason
      });
    }
    const dispatchPayload = {
      kind: "error-gateway",
      task_id: `${error_type || "unknown"}:${method || "unknown"}:${failed_event || "unknown"}`,
      repo,
      context: { error_type, method, failed_event, count, last_seen, trigger_type },
      source: "posthog-webhook"
    };
    try {
      await dispatchToGitHub(env, dispatchPayload);
      await reportDispatchOutcome(env, "accepted", { uuid: "", kind: "error-gateway" });
      const duration = Date.now() - startTime;
      capturePostHog(env, ctx, {
        route: "posthog-error",
        event: "posthog-error",
        outcome: "dispatched",
        http_status: 200,
        duration_ms: duration
      });
      return jsonResponse({ status: "ok", route: "posthog-error", forwarded: true, dispatched: true });
    } catch (err) {
      console.error("[r1-dispatch] failed:", err && err.message);
      const duration = Date.now() - startTime;
      const rec = await reportDispatchOutcome(env, "failed", { identifier: dispatchPayload.task_id });
      if (rec && rec.breakerTripped) {
        r1Report(env, ctx, { task_id: dispatchPayload.task_id, gate: "breaker", reason: rec.reason || "dispatch failures", outcome: "breaker-tripped", kind: "error-gateway", request_id: "" });
      }
      const outboxBody = JSON.stringify({ type: "github-dispatch", payload: dispatchPayload });
      const queued = await enqueueOutbox(env, ctx, "", "posthog-error", "github-dispatch", "GH_DISPATCH_TOKEN", outboxBody);
      capturePostHog(env, ctx, {
        route: "posthog-error",
        event: "posthog-error",
        outcome: queued ? "queued" : "error",
        http_status: queued ? 200 : 502,
        duration_ms: duration
      });
      if (queued) {
        return jsonResponse({
          status: "ok",
          route: "posthog-error",
          forwarded: false,
          queued: true,
          detail: "dispatch failed \u2014 persisted to durable outbox, cron will redeliver"
        });
      }
      return jsonResponse(
        { status: "error", error: "Dispatch failed", detail: err.message },
        502
      );
    }
  }
  const targetUrl = CI_WEBHOOK_BASE + "/hooks/posthog-error";
  const headers = {
    "Content-Type": "application/json",
    "User-Agent": "webhook-gateway/1.0",
    "X-Posthog-Token": posthogToken
  };
  withGatewaySecret(headers, env);
  try {
    await fetchWithRetry(targetUrl, {
      method: "POST",
      headers,
      body
    });
    const duration = Date.now() - startTime;
    capturePostHog(env, ctx, {
      route: "posthog-error",
      event: "posthog-error",
      outcome: "forwarded",
      http_status: 200,
      duration_ms: duration
    });
  } catch (err) {
    const duration = Date.now() - startTime;
    const queued = await enqueueOutbox(env, ctx, "", "posthog-error", "/hooks/posthog-error", "POSTHOG_PASSTHROUGH", body);
    capturePostHog(env, ctx, {
      route: "posthog-error",
      event: "posthog-error",
      outcome: queued ? "queued" : "error",
      http_status: queued ? 200 : 502,
      duration_ms: duration
    });
    if (queued) {
      return jsonResponse({
        status: "ok",
        route: "posthog-error",
        forwarded: false,
        queued: true,
        detail: "target unreachable \u2014 persisted to durable outbox, cron will redeliver"
      });
    }
    return jsonResponse(
      { status: "error", error: "Forwarding failed", detail: err.message },
      502
    );
  }
  return jsonResponse({ status: "ok", route: "posthog-error", forwarded: true });
}
__name(handlePosthogError, "handlePosthogError");
__name2(handlePosthogError, "handlePosthogError");
async function handleScheduled(event, env, ctx) {
  const startTime = Date.now();
  await drainOutbox(env, ctx);
  const sweepStub = outboxStub(env);
  if (sweepStub) {
    try {
      await sweepStub.fetch("https://outbox/waiting-sweep", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ttlMs: R1_WAITING_TTL_MS })
      });
    } catch (err) {
      console.error("[r1-waiting] sweep failed:", err && err.message);
    }
    if (r1FlagOn(env.R1_ROUTE_LINEAR)) {
      await handleWaitingReplay(env, ctx);
    }
  }
  const dispatchToken = env.DISPATCH_TOKEN || null;
  const kv = env.IDEMPOTENCY_KV || null;
  const idempotencyKey = `dispatch:${Math.floor(event.scheduledTime / 1e3 / IDEMPOTENCY_WINDOW_SEC)}`;
  if (kv) {
    const existing = await kv.get(idempotencyKey);
    if (existing) {
      console.log(`[scheduled] Idempotency hit: ${idempotencyKey}, skipping`);
      const duration = Date.now() - startTime;
      capturePostHog(env, ctx, {
        route: "scheduled",
        event: "cron",
        outcome: "ok",
        duration_ms: duration,
        request_id: `scheduled-${idempotencyKey}`
      });
      return;
    }
    await kv.put(idempotencyKey, "1", {
      expirationTtl: IDEMPOTENCY_WINDOW_SEC * 2
    });
  }
  console.log(
    `[scheduled] Triggered at ${new Date(event.scheduledTime).toISOString()}, key=${idempotencyKey}`
  );
  if (!dispatchToken) {
    console.warn("[scheduled] DISPATCH_TOKEN not configured, dispatch skipped");
    const duration = Date.now() - startTime;
    capturePostHog(env, ctx, {
      route: "scheduled",
      event: "cron",
      outcome: "rejected",
      duration_ms: duration,
      request_id: `scheduled-${idempotencyKey}`
    });
    return;
  }
  const dispatchUrl = `${GITHUB_API_BASE}/repos/hdot123/infraro-core/dispatches`;
  const headers = {
    Authorization: `token ${dispatchToken}`,
    Accept: "application/vnd.github+json",
    "Content-Type": "application/json",
    "User-Agent": "webhook-gateway/1.0"
  };
  const body = JSON.stringify({
    event_type: "webhook-gateway-heartbeat",
    client_payload: {
      source: "webhook-gateway",
      scheduled_time: new Date(event.scheduledTime).toISOString()
    }
  });
  try {
    const resp = await fetch(dispatchUrl, {
      method: "POST",
      headers,
      body
    });
    console.log(`[scheduled] dispatch status=${resp.status}`);
    const duration = Date.now() - startTime;
    capturePostHog(env, ctx, {
      route: "scheduled",
      event: "cron",
      outcome: resp.ok ? "forwarded" : "error",
      http_status: resp.status,
      duration_ms: duration,
      request_id: `scheduled-${idempotencyKey}`
    });
  } catch (err) {
    console.error(`[scheduled] dispatch failed: ${err.message}`);
    const duration = Date.now() - startTime;
    capturePostHog(env, ctx, {
      route: "scheduled",
      event: "cron",
      outcome: "error",
      duration_ms: duration,
      request_id: `scheduled-${idempotencyKey}`
    });
  }
}
__name(handleScheduled, "handleScheduled");
__name2(handleScheduled, "handleScheduled");
function jsonResponse(data, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { "Content-Type": "application/json" }
  });
}
__name(jsonResponse, "jsonResponse");
__name2(jsonResponse, "jsonResponse");
var worker_default = {
  fetch: handleFetch,
  scheduled: handleScheduled
};
export {
  ERROR_REPO_MAP,
  LINEAR_TEAM_REPO_MAP,
  OutboxDO,
  admitDispatch,
  capturePostHog,
  worker_default as default,
  dispatchToGitHub,
  isEvolutionEvent,
  linearLabelId,
  parseLinearLabels,
  r1FlagOn,
  reportDispatchOutcome,
  resolveErrorRepo,
  resolveLinearRepo,
  shouldSkipLinearDispatch
};
//# sourceMappingURL=worker.js.map

--a5946daca0e46922072209fe0e045afc56698d13ab6fbf8b08ece3fe5aad--
