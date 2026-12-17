import logging
from uuid import uuid4

from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.schemas.tts import ErrorDetail, Problem
from app.services.contracts import TTSUnavailableError, UnknownVoiceError
from app.services.scheduler import Busy

log = logging.getLogger(__name__)


def problem(request, status, code, message, retry=0, fields=None):
    headers = {"X-Request-ID": request.state.trace}
    if retry:
        headers["Retry-After"] = str(retry)
    body = Problem(
        request_id=request.state.trace,
        detail=message,
        error=ErrorDetail(
            code=code,
            retryable=bool(retry),
            retry_after_seconds=retry,
            fields=fields or [],
        ),
    )
    return JSONResponse(status_code=status, headers=headers, content=body.model_dump())


def install_errors(app):
    @app.middleware("http")
    async def trace(request, call_next):
        request.state.trace = uuid4().hex
        if request.method == "POST":
            length = request.headers.get("content-length", "")
            if not length.isdecimal() or "transfer-encoding" in request.headers:
                return problem(request, 411, "length_required", "Cần Content-Length.")
            if len(length) > 10 or int(length) > 131072:
                return problem(request, 413, "too_large", "Tối đa 128 KiB.")
        response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.trace
        return response

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        fields = [{"path": list(e["loc"]), "reason": e["msg"]} for e in exc.errors()]
        return problem(
            request, 422, "invalid_input", "Dữ liệu không hợp lệ.", fields=fields
        )

    @app.exception_handler(UnknownVoiceError)
    async def voice(request, exc):
        return problem(
            request, 422, "unknown_voice", "Kiểm tra GET /api/v1/tts/voices."
        )

    @app.exception_handler(Busy)
    async def busy(request, exc):
        return problem(request, 429, exc.code, "Hệ thống đang bận.", exc.seconds)

    @app.exception_handler(TTSUnavailableError)
    async def unavailable(request, exc):
        log.exception("TTS %s", request.state.trace)
        return problem(
            request, 503, "engine_unavailable", "TTS tạm thời không khả dụng.", 5
        )

    @app.exception_handler(HTTPException)
    async def http_error(request, exc):
        return problem(request, exc.status_code, "http_error", str(exc.detail))

    @app.exception_handler(Exception)
    async def internal(request, exc):
        log.exception("API %s", request.state.trace)
        return problem(
            request, 500, "internal_error", "Kiểm tra nhật ký theo request_id."
        )
