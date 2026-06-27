# Kamal — Architecture

## Overview

Kamal is a **single Cloud Run container**. A multi-stage Docker build compiles the React/Vite SPA
to static assets, and the FastAPI backend serves both the JSON API (`/api/*`) and the SPA (every
other path), listening on `$PORT`. This keeps deployment to one image and one `gcloud run deploy`.

```
Browser ──HTTP──▶ FastAPI (Cloud Run)
                   ├─ /api/*  → routes → Orchestrator → Agents → Tools → Google APIs / Gemini
                   └─ /*      → built React SPA (app/static)
                   state ↔ Firestore (or in-memory store)
```

## The multi-agent system (agentic core)

A control-loop **Orchestrator** holds per-user shared state, decides which agent runs next,
handles retries, and enforces human-in-the-loop **approval gates** for side-effectful actions.
Each agent is a distinct module with a clear contract (inputs, tools, outputs). Agents call Gemini
with **function-calling** tool declarations and **structured JSON** output; the Orchestrator
executes the chosen tool and feeds the result back until the agent is done.

| Agent | Responsibility | Key tools |
|-------|----------------|-----------|
| **Orchestrator** | Routing, shared state, retries, approval gates | — |
| **Watcher** | Extract `Commitment`s from Gmail / Calendar / docs / voice | `scan_gmail`, `read_calendar_freebusy`, `extract_from_document`, `transcribe_voice` |
| **Planner** | Decompose into ordered, effort-estimated subtasks; book real free slots | `read_calendar_freebusy`, `create_calendar_event` |
| **Risk Monitor** | Deterministic miss-probability score (0–100) + tier + escalation trigger | `score_risk` |
| **Executor** | The nudge → draft → do escalation ladder | `send_email_draft`, `create_calendar_event`, `create_task`, `save_to_drive`, `web_grounded_lookup` |
| **Negotiator** | Draft extension / reschedule when a miss is unavoidable | `propose_reschedule`, `send_email_draft` |

### Function-calling tools

Every tool is a real, validated, logged Python function exposed to Gemini:
`scan_gmail`, `read_calendar_freebusy`, `create_calendar_event`, `send_email_draft`,
`create_task`, `save_to_drive`, `transcribe_voice`, `web_grounded_lookup` (Gemini Google-Search
grounding), `extract_from_document`, `score_risk`, `propose_reschedule`.

**Approval gate:** side-effectful tools (`send_email_draft`, `create_calendar_event`,
`create_task`, `save_to_drive`) do not fire directly — they write a `proposed` `Action` to the
store (and the Approvals tray). The real Google call only runs when the user approves, unless the
user's standing `approval_rules` pre-authorize that action type.

## The Risk Engine (the novel differentiator)

The miss-probability is computed by an explicit, auditable formula (not a single prompt), so judges
can see the engine. Components (each surfaced in `RiskScore.factors`):

- **Time pressure** — how little time remains until the deadline.
- **Effort gap** — remaining effort vs. available free calendar time before the deadline.
- **Behavioral factor** — the user's historical tendency to slip.
- **Stakeholder weight** — importance of the people depending on it.

These combine into `score ∈ [0,100]` → tier: **Green** (low), **Amber** (rising), **Red** (danger).
Gemini adds a qualitative `rationale`, but the number is deterministic. Crossing a tier threshold
triggers the Executor's next escalation rung. (Exact weights are defined in Phase 3.)

## Data model

Firestore collections (mirrored by the in-memory store and the pydantic models in
`backend/app/models`):

| Collection | Shape (key fields) |
|------------|--------------------|
| `users` | profile, timezone, working hours, `approval_rules`; OAuth tokens stored encrypted separately |
| `commitments` | title, source, `source_ref`, hard/soft deadline, estimated effort, stakeholders, status, `current_risk_score`, `risk_tier` |
| `plans` | `commitment_id`, `subtasks[]` (effort, deps, scheduled block), version |
| `actions` | `commitment_id`, agent, `action_type`, tier, payload, preview, status (proposed/approved/executed/declined/failed) — the **autonomy audit trail** |
| `risk_history` | time-series of `RiskScore`s per commitment — powers the **Risk Radar** |

## Configuration & secrets

All config flows through `backend/app/config.py` (pydantic-settings). Secrets come from `.env`
locally and Cloud Run env / Secret Manager in prod. Nothing is hardcoded. See `.env.example`.

## Store backend selection

`get_store()` returns a singleton chosen by `STORE_BACKEND`. If Firestore is requested but
unavailable, it falls back to the in-memory store and logs a warning — local dev and the demo
never break.

## Resilience & graceful degradation

Kamal is built to keep working when its dependencies don't:

- **Gemini quota.** The free Gemini tier has a daily request cap. `app/gemini/function_calling.py`
  adds a client-side throttle, bounded 429 backoff, and a **circuit breaker** (after a rate-limit
  exhaustion, calls fail fast for a cooldown window, then auto-resume).
- **Canned demo fallback.** For the demo user, if Gemini is unavailable, the Watcher/Planner/Executor
  fall back to pre-baked LLM outputs in `app/demo/canned.py`. The *deterministic* parts — the
  Planner's scheduler and the Risk engine — still run for real over that data, so the demo exercises
  the genuine pipeline and the killer demo always lands.
- **Offline tools.** Every Google-API tool returns a simulated result when no account is connected,
  so the full agent loop runs end-to-end in demo mode without touching anyone's real data.
- **Voice.** The cockpit mic uses the browser Web Speech API for instant feedback; an alternate
  server path (`tools/voice_tools.py`, `/api/capture/voice-audio`) uses Google Cloud Speech-to-Text
  for uploaded audio and degrades cleanly if the API/credentials are absent.

## Frontend

React + Vite + TypeScript + Tailwind v4. The cockpit (built in Phase 4): **Today Cockpit**, the
signature **Risk Radar** (commitments plotted deadline × miss-probability), **Agent Activity Feed**,
**Approvals tray**, **Capture bar** (text / doc / voice), and **Onboarding** (connect Google, set
working hours + approval rules). In dev, Vite proxies `/api` to the backend; in prod the same
container serves both.
