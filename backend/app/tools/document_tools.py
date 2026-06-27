"""Document tools: extract text from an uploaded file (PDF / text).

The Watcher then runs Gemini over the extracted text to find commitments
(deliverables + due dates) in syllabi, project briefs, contracts, etc.
"""

from __future__ import annotations

import io

from app.logging_config import get_logger

log = get_logger("tools.document")


def extract_text_from_pdf(data: bytes) -> str:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(data))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def extract_from_document(*, filename: str, data: bytes) -> str:
    """Return extracted plain text from a document, dispatching on extension."""
    name = (filename or "").lower()
    if name.endswith(".pdf"):
        text = extract_text_from_pdf(data)
    else:
        # Treat everything else as utf-8 text (.txt, .md, pasted content).
        text = data.decode("utf-8", errors="replace")
    log.info("extract_from_document %s -> %d chars", filename, len(text))
    return text.strip()
