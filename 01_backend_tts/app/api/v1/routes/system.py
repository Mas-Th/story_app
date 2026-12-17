from typing import Annotated

from fastapi import APIRouter, Depends
from tokenizers import Tokenizer

from app.schemas.system import HealthResponse
from app.services.contracts import TtsEngine
from app.services.dependencies import get_tts_engine
from app.services.scheduler import Scheduler, get_scheduler

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health(
    engine: Annotated[TtsEngine, Depends(get_tts_engine)],
    queue: Annotated[Scheduler, Depends(get_scheduler)],
) -> HealthResponse:
    return HealthResponse(
        status="ok"
        if callable(getattr(Tokenizer, "encode", None))
        else "incompatible_tokenizer",
        service="youtube-backend-tts",
        engine=engine.name,
        model_loaded=engine.is_loaded,
        output_format="wav",
        sample_rate_hz=48000,
        pending=queue.pending,
        capacity=queue.capacity,
    )
