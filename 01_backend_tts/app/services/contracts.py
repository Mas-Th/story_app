from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


class UnknownVoiceError(ValueError):
    """The requested preset voice is not available in the configured model."""


class TTSUnavailableError(RuntimeError):
    """The speech engine could not load or generate audio."""


@dataclass(frozen=True)
class AudioResult:
    audio_id: str
    voice_id: str
    path: Path


class TtsEngine(Protocol):
    name: str

    @property
    def is_loaded(self) -> bool: ...

    def list_voices(self) -> list[tuple[str, str]]: ...

    def synthesize(self, text: str, voice_id: str | None) -> AudioResult: ...
