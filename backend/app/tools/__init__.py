"""Function-calling tools invoked by agents via Gemini.

Each tool is a real, validated, logged Python function exposed to Gemini as a
callable. Implemented across phases 1-4: scan_gmail, read_calendar_freebusy,
create_calendar_event, send_email_draft, create_task, save_to_drive,
transcribe_voice, web_grounded_lookup, extract_from_document, score_risk,
propose_reschedule.
"""
