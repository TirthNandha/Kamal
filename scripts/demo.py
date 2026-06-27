#!/usr/bin/env python3
"""Narrated killer-demo — runs Kamal's full autonomous loop and tells the story.

Shows: a commitment buried in an email Kamal surfaces, decomposes, schedules,
risk-scores, and acts on (drafting the deliverable + staging a send) — then a
one-click approval executes a real action. Works live (Gemini) or on the canned
fallback if the daily quota is exhausted.

Run:  backend/.venv/bin/python scripts/demo.py
"""

from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

C = TestClient(app)


def line(s: str = "") -> None:
    print(s)


def main() -> int:
    line("\n══════════════════════════════════════════════════════════════")
    line("  KAMAL — autonomous chief-of-staff · killer demo")
    line("══════════════════════════════════════════════════════════════\n")

    line("▸ Running the full autonomous cycle (ingest → plan → score → act)…")
    summary = C.post("/api/demo/seed").json()
    line(f"  Scanned the inbox, found {summary['ingested']} real commitments "
         f"(ignored the newsletter + social noise).")
    line(f"  Risk tiers: {summary['by_tier']}\n")

    items = sorted(
        C.get("/api/commitments").json()["commitments"],
        key=lambda v: -(v["commitment"]["current_risk_score"] or 0),
    )
    for v in items:
        c, plan, risk = v["commitment"], v["plan"], v["risk"]
        tier = (c["risk_tier"] or "green").upper()
        line(f"  [{tier:5}] {round(c['current_risk_score'] or 0):3}/100  {c['title']}")
        if risk and risk.get("rationale"):
            line(f"          why: {risk['rationale']}")
        if plan:
            line(f"          plan: {len(plan['subtasks'])} scheduled steps")
        line("")

    actions = C.get("/api/actions").json()["actions"]
    line(f"▸ The Executor escalated the red commitment — staged {len([a for a in actions if a['status']=='proposed'])} "
         "actions for one-click approval:")
    for a in actions:
        if a["status"] == "proposed":
            line(f"    • {a['action_type'].upper():6} {a['title']}")
    line("")

    draft = next((a for a in actions if a["action_type"] == "draft"), None)
    if draft:
        line("▸ Kamal even wrote the deliverable. First lines of the draft:")
        for ln in draft["preview"].splitlines()[:6]:
            line(f"    │ {ln}")
        line("")

    block = next((a for a in actions if a["status"] == "proposed" and a["payload"].get("do_kind") == "focus_block"), None)
    if block:
        line("▸ Approving the 'book focus block' action (executes a real calendar write)…")
        res = C.post(f"/api/actions/{block['id']}/approve").json()
        line(f"    → status: {res['status']}  |  {res.get('result')}")

    line("\n✅ Demo complete. Open the cockpit (scripts/dev.sh) to see the Risk Radar.\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
