"""Voice tool — transcribe spoken commitments with Google Speech-to-Text.

The cockpit's mic uses the browser Web Speech API for instant feedback, but this
server-side path uses Google Cloud Speech-to-Text for uploaded audio (and is what
runs on Cloud Run, where the runtime service account is authorized). Degrades
gracefully with a clear error if the API/credentials are unavailable.

Google API: Google Cloud Speech-to-Text.
"""

from __future__ import annotations

from app.logging_config import get_logger

log = get_logger("tools.voice")


def transcribe_voice(content: bytes, *, encoding: str = "WEBM_OPUS", sample_rate_hz: int = 48000, language: str = "en-US") -> dict:
    """Transcribe audio bytes to text. Returns {"transcript", "ok"} or an error."""
    try:
        from google.cloud import speech
    except Exception as exc:  # noqa: BLE001
        log.warning("google-cloud-speech unavailable: %s", exc)
        return {"ok": False, "transcript": "", "error": "speech library unavailable"}

    try:
        client = speech.SpeechClient()
        audio = speech.RecognitionAudio(content=content)
        config = speech.RecognitionConfig(
            encoding=getattr(speech.RecognitionConfig.AudioEncoding, encoding),
            sample_rate_hertz=sample_rate_hz,
            language_code=language,
            enable_automatic_punctuation=True,
        )
        response = client.recognize(config=config, audio=audio)
        transcript = " ".join(r.alternatives[0].transcript for r in response.results if r.alternatives)
        log.info("transcribe_voice -> %d chars", len(transcript))
        return {"ok": True, "transcript": transcript.strip()}
    except Exception as exc:  # noqa: BLE001 - missing creds / API not enabled / bad audio
        log.warning("transcription failed: %s", exc)
        return {"ok": False, "transcript": "", "error": str(exc)}
