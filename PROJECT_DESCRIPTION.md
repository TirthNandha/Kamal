# Kamal — Project Description

*Vibe2Ship Hackathon (Coding Ninjas × Google for Developers). Paste this into a Google Doc for submission.*

## One line

Everyone else builds reminders; **Kamal** is an autonomous chief-of-staff that *executes* — and gets
**more autonomous as a deadline gets dangerous**, escalating from nudge → draft → do.

## Problem statement

Students, professionals, and founders miss deadlines not for lack of reminders but because existing
tools are **passive**: they ping you and stop there, doing nothing to actually complete the task. The
most dangerous commitments are the ones **buried in an email you never logged anywhere**. By the time
a normal reminder fires, the window to act well has already closed.

## Solution overview

Kamal is a **multi-agent system** that turns commitments into completed work:

1. **Watcher** ingests your real commitments — Gmail, Calendar, uploaded documents, and voice — and
   extracts them into structured tasks (filtering out newsletters and noise).
2. **Planner** decomposes each commitment into effort-estimated subtasks and **schedules them into
   your real free calendar slots** before the deadline.
3. **Risk Monitor** continuously computes a transparent, deterministic **miss-probability score
   (0–100)** and a Green/Amber/Red tier.
4. **Executor** escalates as risk rises: **Nudge** (a context-aware prompt) → **Draft** (it writes the
   actual deliverable) → **Do** (it books a focus block and stages the send) — every side effect
   passing through a one-click **approval gate**.
5. **Negotiator** handles damage control: when a miss is unavoidable, it drafts the extension/
   reschedule message to the right person.

An **Orchestrator** coordinates the agents and maintains per-user state. Agents act through real,
validated **Gemini function-calling tools**.

## The signature idea: an escalating Risk Engine

The miss-probability is a documented formula, not a black box, so it's auditable:

```
score = 100 · ( 0.45·effort_pressure + 0.35·deadline_proximity
              + 0.10·stakeholder_weight + 0.10·behavioral_factor )
```

- **effort_pressure** — remaining work vs. free time before the deadline (can it even fit?)
- **deadline_proximity** — how close the deadline is
- **stakeholder_weight** — importance of who's depending on it
- **behavioral_factor** — the user's historical tendency to slip

Crossing a tier threshold is what triggers the Executor's next, more autonomous rung. This is the
literal embodiment of "last-minute life saver."

## Key features

- **Autonomy that scales with danger** — nudge → draft → do.
- **It writes the deliverable** — a near-complete first draft, staged for one-click approval.
- **Real action via tool-calling** — Gmail, Calendar, Tasks, Drive operations behind an approval gate.
- **Risk Radar** — a live visualization plotting every commitment by deadline × miss-probability.
- **Capture anything** — type, paste, dictate (voice), or upload a document.
- **Bulletproof demo mode** — seeded data + graceful degradation so it always runs during judging.

## Technologies used

**Frontend:** React 19, Vite, TypeScript, Tailwind CSS v4.
**Backend:** Python 3.12, FastAPI (single container).
**AI:** Google Gemini 2.5 (Flash + Pro) via the `google-genai` SDK — function calling, structured
JSON output, and Google-Search grounding.

### Google technologies utilized

- **Google Gemini API** — the shipped product's reasoning brain (function calling, structured output,
  grounding with Google Search).
- **Google OAuth 2.0** + **Gmail, Google Calendar, Google Tasks, Google Drive APIs** — sign-in,
  ingestion, and real action on the user's behalf.
- **Google Cloud Speech-to-Text** — voice commitment capture.
- **Google Cloud Firestore** — serverless state (optional; in-memory fallback for the demo).
- **Google Cloud Run + Cloud Build + Secret Manager** — containerized build, deploy, and secrets.

## What makes it original

A passive reminder tells you what's due. Kamal **changes its own level of autonomy based on a
quantified risk score** and takes graduated, approved action to actually get the thing done —
including writing the deliverable and booking the time. The escalating Risk Engine is, to our
knowledge, a novel framing for a productivity agent.

## Links

- **Live app (Cloud Run):** _<paste your deployed URL>_
- **GitHub repo:** _<paste your repo URL>_
- **Architecture & credits:** see `ARCHITECTURE.md` and `CREDITS.md` in the repo.
