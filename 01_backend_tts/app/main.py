from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.errors import install_errors
from app.api.v1.router import api_router
from app.core.settings import settings

app = FastAPI(
    title="YouTube Media Backend API",
    version="1.0.0",
    description="Local TTS API. Contract: /openapi.json; interactive docs: /docs.",
)

install_errors(app)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
    expose_headers=[
        "X-Request-ID",
        "Retry-After",
        "X-TTS-Audio-Id",
        "X-TTS-SHA256",
        "X-TTS-Voice",
        "X-TTS-Engine",
        "X-TTS-Sample-Rate",
    ],
)

app.include_router(api_router, prefix="/api/v1")
