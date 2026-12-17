from tokenizers import Tokenizer
from fastapi import APIRouter, Depends

from app.schemas.system import HealthResponse
from app.services.dependencies import get_tts_engine
from app.services.contracts import TtsEngine

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health(engine: TtsEngine = Depends(get_tts_engine)) -> HealthResponse:
    return HealthResponse(
        status="ok" if callable(getattr(Tokenizer, "encode", None)) else "incompatible_tokenizer",
        service="youtube-backend-tts",
        engine=engine.name,
        model_loaded=engine.is_loaded,
        output_format="wav",
        sample_rate_hz=48000,
    )
