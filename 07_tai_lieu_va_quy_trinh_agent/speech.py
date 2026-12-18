import fcntl
from http.client import HTTPException
from importlib.metadata import version
from delivery import TemporaryFailure
import hashlib
import json
import os
import subprocess
import sys
import time
import wave
from contextlib import contextmanager
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BACKEND = Path(__file__).resolve().parents[1] / "01_backend_tts"


def endpoint(port):
    return f"http://127.0.0.1:{port}/api/v1"


def ready(port=8000):
    try:
        with urlopen(endpoint(port) + "/health", timeout=2) as res:
            data = json.load(res)
            if (
                data.get("service") != "youtube-backend-tts"
                or data.get("status") != "ok"
            ):
                raise RuntimeError("Unexpected service or engine on TTS port")
            return True
    except HTTPError:
        raise
    except URLError:
        return False


@contextmanager
def local_service(log, port=8000):
    if ready(port):
        yield
        return
    with log.open("ab") as out:
        proc = subprocess.Popen(
            [
                str(BACKEND / ".venv/bin/python"),
                "-m",
                "uvicorn",
                "app.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
            ],
            cwd=BACKEND,
            env=dict(
                os.environ,
                OMP_NUM_THREADS="2",
                OPENBLAS_NUM_THREADS="1",
                MKL_NUM_THREADS="2",
            ),
            stdout=out,
            stderr=subprocess.STDOUT,
        )
        try:
            for _ in range(60):
                if proc.poll() is not None:
                    raise RuntimeError(f"Cannot start TTS. See {log}")
                if ready(port):
                    break
                time.sleep(0.25)
            else:
                raise TimeoutError("TTS startup timeout")
            yield
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()


def live_ports(stack, log, total):
    for attempt in range(3):
        ports = []
        for port in range(8000, 8000 + total):
            try:
                stack.enter_context(local_service(log, port))
            except (OSError, RuntimeError, HTTPException, ValueError) as exc:
                print(f"TTS {port} chưa sẵn sàng: {exc}", file=sys.stderr, flush=True)
            else:
                ports.append(port)
        if ports:
            return ports
        if attempt < 2:
            time.sleep(2**attempt)
    return []


def request_audio(text, voice, path, port=8000):
    payload = json.dumps({"text": text, "voice_id": voice}).encode()
    # Serialize equal requests even when port 8000 runs an older server.
    locks = BACKEND.parent / "02_frontend_remotion/output/.speech-locks"
    locks.mkdir(exist_ok=True)
    with (locks / hashlib.sha256(payload).hexdigest()[:2]).open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        _fetch(payload, path, port)


def _fetch(payload, path, port):
    req = Request(
        endpoint(port) + "/tts/generate",
        payload,
        {"Content-Type": "application/json"},
    )
    data = json.loads(payload)
    key = json.dumps(
        ["vieneu-v3-turbo", version("vieneu"), data["voice_id"], data["text"]]
    ).encode()
    expected = hashlib.sha256(key).hexdigest()
    for attempt in range(4):
        try:
            with urlopen(req, timeout=300) as res:
                if res.headers.get_content_type() != "audio/wav":
                    raise ValueError("Expected audio/wav")
                if res.headers.get("X-TTS-Audio-Id") != expected:
                    raise ValueError("Sai mã phản hồi TTS")
                raw = res.read()
                if int(res.headers.get("Content-Length", len(raw))) != len(raw):
                    raise ValueError("WAV thiếu dữ liệu")
                sha = res.headers.get("X-TTS-SHA256")
                if sha and sha != hashlib.sha256(raw).hexdigest():
                    raise ValueError("Sai SHA-256 WAV")
                path.write_bytes(raw)
                samples(path)
                return
        except HTTPError as exc:
            detail = exc.read().decode(errors="replace")[:600]
            if exc.code not in (408, 429, 500, 502, 503, 504):
                raise RuntimeError(f"HTTP {exc.code} {detail}") from exc
            if attempt == 3:
                raise TemporaryFailure(f"HTTP {exc.code} {detail}") from exc
            delay = exc.headers.get("Retry-After", "") if exc.headers else ""
            time.sleep(min(120, int(delay)) if delay.isdigit() else 2**attempt)
        except (
            URLError,
            TimeoutError,
            ConnectionError,
            HTTPException,
            EOFError,
            wave.Error,
            ValueError,
        ) as exc:
            if attempt == 3:
                raise TemporaryFailure(f"TTS chưa có phản hồi hợp lệ: {exc}") from exc
            time.sleep(2**attempt)


def samples(path):
    with wave.open(str(path)) as wav:
        n = wav.getnframes()
        data = wav.readframes(n)
        if (
            wav.getframerate() != 48000
            or not any(data)
            or len(data) != n * wav.getsampwidth() * wav.getnchannels()
        ):
            raise ValueError("Invalid audio")
        return n
