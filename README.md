<div align="center">

# Kamal

### Everyone builds reminders. Kamal *executes.*

An autonomous, escalating **chief-of-staff** that ingests your real commitments, scores each
one's **miss-probability**, and escalates from **nudge → draft → do** as a deadline gets
dangerous — taking real action on your behalf.

Built for the **Vibe2Ship** hackathon (Coding Ninjas × Google for Developers).
The shipped product's intelligence is **Google Gemini**.

</div>

---

## The problem

Students, professionals, and founders miss deadlines because existing tools only send **passive
reminders** that are easy to ignore and do nothing to actually finish the task. The commitment is
often buried in an email you never logged anywhere.

## The solution

Kamal is a **multi-agent system** that:

1. **Watches** your real commitments — Gmail, Calendar, uploaded docs, and voice — and extracts
   them into normalized `Commitment` objects (even the ones buried in an email).
2. **Plans** each one into ordered, effort-estimated subtasks and books time-boxed work blocks
   into your real calendar's free slots.
3. **Monitors risk** continuously with a transparent, deterministic **miss-probability score
   (0–100)** → Green / Amber / Red.
4. **Executes** on an escalating ladder as risk rises:
   - **Nudge** (Green→Amber): a smart, context-aware prompt.
   - **Draft** (Amber): generates the actual deliverable first draft, staged for one-click approval.
   - **Do** (Red): sends the email, creates the calendar block / task, files the doc — every
     side-effect passing through an approval gate unless you pre-authorized it.
5. **Negotiates** when a miss is unavoidable: drafts the extension / reschedule message to the
   right stakeholder.

> **The killer demo:** Kamal finds a commitment buried in an email you never logged → breaks it
> into subtasks → books a focus block on your real calendar → hands you a near-finished first
> draft → the Risk Radar lights up → an Executor action is taken.

## Key features

- **Escalating Risk Engine** — autonomy *increases* as the deadline gets dangerous (the literal
  "last-minute life saver").
- **Transparent scoring** — the miss-probability is a documented, auditable formula, not a black box.
- **Real action via tool-calling** — agents invoke real Gmail/Calendar/Tasks/Drive operations.
- **Human-in-the-loop** — every side-effectful action is staged in an Approvals tray with a clear
  preview; standing rules can pre-authorize low-risk actions.
- **Demo mode** — seeded Gmail/Calendar data so the full flow runs reliably with no live account.

## Tech stack

| Layer | Technology |
|------|-------------|
| Frontend | React 19 + Vite + TypeScript + Tailwind CSS v4 |
| Backend | Python 3.12 + FastAPI (single container) |
| AI brain | **Google Gemini 2.5** (Flash + Pro) via the `google-genai` SDK |
| Agents | Custom Orchestrator over 6 agents using Gemini function-calling + structured JSON |
| State | **Google Cloud Firestore** (in-memory fallback for local/demo) |
| Auth | **Google OAuth 2.0** (Gmail, Calendar, Tasks, Drive scopes) |
| Voice | **Google Speech-to-Text** |
| Deploy | **Google Cloud Run** (single container), Secret Manager |

### Google technologies used

- **Google Gemini API** (`google-genai`) — the product's reasoning brain (function-calling,
  structured output, Google-Search grounding, URL context).
- **Google OAuth 2.0** — sign-in + scoped access.
- **Gmail, Google Calendar, Google Tasks, Google Drive APIs** — ingestion + real action.
- **Google Speech-to-Text** — voice capture.
- **Google Cloud Firestore** — serverless state.
- **Google Cloud Run + Cloud Build + Secret Manager** — containerized deploy.

## Repository layout

```
backend/    FastAPI app, agents, tools, Gemini + Google integrations, store
frontend/   React + Vite + Tailwind cockpit (Today, Risk Radar, Activity, Approvals)
Dockerfile  Single-container build (SPA built in, served by FastAPI on $PORT)
deploy.sh   gcloud run deploy to asia-south1
scripts/    dev.sh (one-command local run), smoke_test.py (integration checks)
```

See [ARCHITECTURE.md](ARCHITECTURE.md) for the agent design and data model, and
[CREDITS.md](CREDITS.md) for full attribution of every library, API, and model used.

## Run locally

```bash
# 1. Configure
cp .env.example .env        # then fill in GEMINI_API_KEY etc. as you reach each phase

# 2. One command — starts backend (:8000) + frontend (:5173)
bash scripts/dev.sh
# open http://localhost:5173
```

The first run auto-creates the Python venv and installs all dependencies. Without any keys, the
app runs in scaffold/demo mode; Gemini and Google OAuth light up as you configure them.

### Build the production container

```bash
docker build -t kamal .
docker run -p 8080:8080 --env-file .env kamal
# open http://localhost:8080
```

## Deployment (Google Cloud Run)

Full step-by-step instructions are added in **Phase 6** (project + billing, enabling APIs, the
Gemini key, OAuth consent screen + redirect URIs, Secret Manager, and `./deploy.sh`).

## Demo

```bash
bash scripts/dev.sh          # start the app, open http://localhost:5173
# then click "Seed demo" (or "Run Kamal") in the cockpit
```

Or run the narrated end-to-end demo in the terminal:

```bash
backend/.venv/bin/python scripts/demo.py
```

**Resilience built in:** the free Gemini tier has a daily request quota. Kamal throttles
calls, backs off on rate limits with a circuit breaker, and — for the demo user — falls back to
**pre-baked LLM outputs** if the quota is exhausted, so the killer demo *always* runs end-to-end.
Crucially, the deterministic parts (the Planner's scheduler and the Risk engine) still run for
real over that data. When quota is healthy, the identical pipeline uses live Gemini.

## Status

Built in phases. Core product complete; deployment guide in [DEPLOYMENT.md](DEPLOYMENT.md).

| Phase | Scope | Status |
|------:|-------|:------:|
| 0 | Scaffold (FastAPI + Vite + Docker + config) | ✅ |
| 1 | Google plumbing (OAuth, Gmail/Calendar, Firestore, Gemini function-calling) | ✅ |
| 2 | Watcher + Planner | ✅ |
| 3 | Risk Engine + Executor + Orchestrator | ✅ |
| 4 | Negotiator + Cockpit UI | ✅ |
| 5 | Polish + demo mode + Speech-to-Text | ✅ |
| 6 | Cloud Run deploy | ✅ (see DEPLOYMENT.md) |

## Credits

This project uses many third-party libraries, APIs, and Google services. Every one is credited in
[CREDITS.md](CREDITS.md). The application's intelligence is Google Gemini; Claude Code was used as
a development tool only.
