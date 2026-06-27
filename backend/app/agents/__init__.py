"""Multi-agent system (the agentic-depth core).

Implemented across phases 2-4:
- orchestrator: control loop, shared state, retries, approval gates
- watcher:      extract commitments from Gmail / Calendar / docs / voice
- planner:      decompose commitments into time-boxed subtasks on the calendar
- risk_monitor: deterministic miss-probability scoring + escalation triggers
- executor:     the nudge -> draft -> do escalation ladder
- negotiator:   reschedule / extension drafting when a miss is unavoidable
"""
