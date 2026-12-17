from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from starlette.concurrency import run_in_threadpool
from urllib.parse import quote

from app.schemas.tts import TTSGenerateRequest, Voice, VoiceListResponse
from app.services.dependencies import get_tts_engine
from app.services.contracts import TtsEngine, TTSUnavailableError, UnknownVoiceError

router = APIRouter()


@router.get("/voices", response_model=VoiceListResponse)
async def list_voices(engine: TtsEngine = Depends(get_tts_engine)) -> VoiceListResponse:
    try:
        voices = await run_in_threadpool(engine.list_voices)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"TTS engine unavailable: {exc}") from exc

    return VoiceListResponse(
        engine=engine.name,
        voices=[Voice(voice_id=voice_id, label=label) for voice_id, label in voices],
    )


@router.post("/generate", response_class=FileResponse, responses={200: {"content": {"audio/wav": {}}}})
async def generate_audio(
    payload: TTSGenerateRequest,
    engine: TtsEngine = Depends(get_tts_engine),
) -> FileResponse:
    try:
        result = await run_in_threadpool(engine.synthesize, payload.text, payload.voice_id)
    except UnknownVoiceError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except TTSUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return FileResponse(
        path=result.path,
        media_type="audio/wav",
        filename=f"{result.audio_id}.wav",
        headers={
            "X-TTS-Engine": engine.name,
            "X-TTS-Voice": quote(result.voice_id, safe=""),
            "X-TTS-Sample-Rate": "48000",
            "X-TTS-Audio-Id": result.audio_id,
        },
    )
