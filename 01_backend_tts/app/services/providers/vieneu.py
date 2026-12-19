from __future__ import annotations

import fcntl
import hashlib
import os
import json
import wave
from importlib.metadata import version
from pathlib import Path
from threading import Lock

from app.core.settings import settings
from app.services.contracts import (
    AudioResult,
    TTSUnavailableError,
    UnknownVoiceError,
)


class VieneuTtsEngine:
    """VieNeu SDK adapter. The model loads lazily and runs on CPU/ONNX."""

    name = "vieneu-v3-turbo"

    def __init__(self) -> None:
        self._model = None
        self._model_lock = Lock()
        self._inference_lock = Lock()

    @property
    def is_loaded(self) -> bool:
        return self._model is not None

    def _get_model(self):
        if self._model is None:
            with self._model_lock:
                if self._model is None:
                    try:
                        from vieneu import Vieneu

                        self._model = Vieneu(backend="onnx")
                    except Exception as exc:
                        raise TTSUnavailableError(
                            "Could not load VieNeu. Check the pinned Python dependencies "
                            "and internet access for the first model download."
                        ) from exc
        return self._model

    def list_voices(self) -> list[tuple[str, str]]:
        model = self._get_model()
        # SDK order is (label, voice_id); API order is (voice_id, label).
        return [(voice_id, label) for label, voice_id in model.list_preset_voices()]

    def synthesize(self, text: str, voice_id: str | None) -> AudioResult:
        model = self._get_model()
        valid_voices = {item[0] for item in self.list_voices()}
        if voice_id is not None and voice_id not in valid_voices:
            raise UnknownVoiceError(
                "Unknown voice_id. Fetch GET /api/v1/tts/voices for valid IDs."
            )

        settings.tts_output_dir.mkdir(parents=True, exist_ok=True)
        key = json.dumps([self.name, version("vieneu"), voice_id, text]).encode()
        audio_id = hashlib.sha256(key).hexdigest()
        bucket = settings.tts_output_dir / "audio" / audio_id[0]
        bucket.mkdir(parents=True, exist_ok=True)
        path = bucket / f"{audio_id}.wav"
        temp = path.with_suffix(f".{os.getpid()}.partial.wav")
        with (
            self._inference_lock,
            (settings.tts_output_dir / (".tts-" + audio_id[:2])).open("a") as lock,
        ):
            fcntl.flock(lock, fcntl.LOCK_EX)
            if not valid_wav(path):
                try:
                    model.save(model.infer(text, voice=voice_id), str(temp))
                    if not valid_wav(temp):
                        raise TTSUnavailableError("Invalid WAV")
                    temp.replace(path)
                except OSError:
                    raise
                except Exception as exc:
                    raise TTSUnavailableError("Speech generation failed") from exc
                finally:
                    temp.unlink(missing_ok=True)
        return AudioResult(audio_id, voice_id or "default", path)


def valid_wav(path: Path) -> bool:
    try:
        with wave.open(str(path)) as wav:
            frames = wav.getnframes()
            size = frames * wav.getnchannels() * wav.getsampwidth()
            data = wav.readframes(frames)
            return wav.getframerate() == 48000 and len(data) == size and any(data)
    except (FileNotFoundError, wave.Error, EOFError):
        return False
