from functools import lru_cache

from app.services.contracts import TtsEngine
from app.services.providers.vieneu import VieneuTtsEngine


@lru_cache(maxsize=1)
def get_tts_engine() -> TtsEngine:
    """Dependency provider; routes depend on the interface, not the SDK."""
    return VieneuTtsEngine()
