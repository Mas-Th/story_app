import json
import subprocess
import time
import wave
from contextlib import contextmanager
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BACKEND = Path(__file__).resolve().parents[1] / "01_backend_tts"
BASE = "http://127.0.0.1:8000/api/v1"


def ready():
    try:
        with urlopen(BASE + "/health", timeout=2) as res:
            data = json.load(res)
            if (
                data.get("service") != "youtube-backend-tts"
                or data.get("status") != "ok"
            ):
                raise RuntimeError("Unexpected service or engine on 8000")
            return True
    except HTTPError:
        raise
    except URLError:
        return False


@contextmanager
def local_service(log):
    if ready():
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
                "8000",
            ],
            cwd=BACKEND,
            stdout=out,
            stderr=subprocess.STDOUT,
        )
        try:
            for _ in range(60):
                if proc.poll() is not None:
                    raise RuntimeError(f"Cannot start TTS. See {log}")
                if ready():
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


def request_audio(text, voice, path):
    payload = json.dumps({"text": text, "voice_id": voice}).encode()
    req = Request(BASE + "/tts/generate", payload, {"Content-Type": "application/json"})
    for attempt in range(3):
        try:
            with urlopen(req, timeout=300) as res:
                if res.headers.get_content_type() != "audio/wav":
                    raise ValueError("Expected audio/wav")
                path.write_bytes(res.read())
                samples(path)
                return
        except HTTPError as exc:
            detail = exc.read().decode(errors="replace")[:600]
            if exc.code not in (429, 502, 504) or attempt == 2:
                raise RuntimeError(f"HTTP {exc.code} {detail}") from exc
            time.sleep(min(65, int(exc.headers.get("Retry-After", 2**attempt))))
        except (URLError, TimeoutError, EOFError, wave.Error, ValueError):
            if attempt == 2:
                raise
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
