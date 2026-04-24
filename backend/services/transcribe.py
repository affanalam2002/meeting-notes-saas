"""Whisper-based transcription.

We wrap ``faster-whisper`` behind a simple ``transcribe(path) -> str`` function
so tests can monkey-patch it without touching the model.
"""

from __future__ import annotations

import os
from functools import lru_cache
from typing import Protocol


class Transcriber(Protocol):
    def transcribe(self, file_path: str) -> str: ...


@lru_cache(maxsize=1)
def _model():
    # Imported lazily so the test suite doesn't need faster-whisper installed.
    from faster_whisper import WhisperModel

    name = os.environ.get("WHISPER_MODEL", "base.en")
    device = os.environ.get("WHISPER_DEVICE", "cpu")
    compute_type = os.environ.get("WHISPER_COMPUTE_TYPE", "int8")
    return WhisperModel(name, device=device, compute_type=compute_type)


class WhisperTranscriber:
    def transcribe(self, file_path: str) -> str:
        segments, _info = _model().transcribe(file_path, beam_size=1, vad_filter=True)
        return " ".join(seg.text.strip() for seg in segments).strip()
