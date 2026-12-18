import hashlib
from typing import Annotated
from starlette.concurrency import run_in_threadpool
from urllib.parse import quote

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse

from app.schemas.tts import Problem, TTSGenerateRequest, Voice, VoiceListResponse
from app.services.contracts import TtsEngine
from app.services.dependencies import get_tts_engine
from app.services.scheduler import Scheduler, get_scheduler

router = APIRouter(
    responses={
        status: {"model": Problem, "description": message}
        for status, message in {
            411: "Content-Length required",
            413: "Request exceeds 128 KiB",
            422: "Invalid input or voice",
            429: "Queue busy or rate limited. See Retry-After",
            500: "Internal error. Check request_id",
            503: "TTS unavailable after retries",
        }.items()
    }
)


@router.get("/voices", response_model=VoiceListResponse)
async def list_voices(
    engine: Annotated[TtsEngine, Depends(get_tts_engine)],
    queue: Annotated[Scheduler, Depends(get_scheduler)],
):
    voices = await queue.run(engine.list_voices)
    return VoiceListResponse(
        engine=engine.name,
        voices=[Voice(voice_id=key, label=label) for key, label in voices],
    )


def wav_digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


@router.post(
    "/generate",
    response_class=FileResponse,
    responses={200: {"content": {"audio/wav": {}}}},
)
async def generate_audio(
    payload: TTSGenerateRequest,
    engine: Annotated[TtsEngine, Depends(get_tts_engine)],
    queue: Annotated[Scheduler, Depends(get_scheduler)],
):
    result = await queue.run(engine.synthesize, payload.text, payload.voice_id)
    return FileResponse(
        result.path,
        media_type="audio/wav",
        filename=f"{result.audio_id}.wav",
        headers={
            "X-TTS-Engine": engine.name,
            "X-TTS-Voice": quote(result.voice_id, safe=""),
            "X-TTS-Sample-Rate": "48000",
            "X-TTS-Audio-Id": result.audio_id,
            "X-TTS-SHA256": await run_in_threadpool(wav_digest, result.path),
        },
    )
