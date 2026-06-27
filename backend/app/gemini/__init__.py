"""Gemini integration package.

The shipped product's intelligence is Google Gemini (2.5 family) accessed via the
``google-genai`` SDK with an AI Studio API key. ``client.py`` owns model selection
and a single shared client; ``schemas.py`` (added in later phases) holds the
structured-output schemas agents use.
"""
