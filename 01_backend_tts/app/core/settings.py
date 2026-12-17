import os
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Settings:
    cors_origins: tuple[str, ...]
    tts_output_dir: Path


def load_settings() -> Settings:
    origins = os.getenv(
        "CORS_ORIGINS",
        "http://127.0.0.1:3000,http://localhost:3000",
    )
    output_dir = Path(os.getenv("TTS_OUTPUT_DIR", "outputs")).expanduser()
    if not output_dir.is_absolute():
        output_dir = PROJECT_ROOT / output_dir

    return Settings(
        cors_origins=tuple(
            origin.strip() for origin in origins.split(",") if origin.strip()
        ),
        tts_output_dir=output_dir,
    )


settings = load_settings()
