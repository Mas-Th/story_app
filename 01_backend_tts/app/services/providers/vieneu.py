from __future__ import annotations

from pathlib import Path
from threading import Lock
from uuid import uuid4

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
        audio_id = uuid4().hex
        output_path = settings.tts_output_dir / f"{audio_id}.wav"
        try:
            # Serialize CPU inference so concurrent requests do not overcommit RAM.
            with self._inference_lock:
                audio = model.infer(text, voice=voice_id)
                model.save(audio, str(output_path))
        except Exception as exc:
            output_path.unlink(missing_ok=True)
            raise TTSUnavailableError(f"Speech generation failed: {exc}") from exc

        return AudioResult(audio_id, voice_id or "default", output_path)
