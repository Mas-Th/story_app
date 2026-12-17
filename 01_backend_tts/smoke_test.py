import json
import io
import wave
from urllib.request import Request, urlopen
from urllib.error import HTTPError

BASE = "http://127.0.0.1:8000/api/v1"

def call(path, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = Request(BASE + path, data, {"Content-Type": "application/json"})
    with urlopen(req, timeout=150) as response:
        return response.read()

if __name__ == "__main__":
    voices = json.loads(call("/tts/voices"))["voices"]
    print(len(voices), "voices", flush=True)
    for voice in (None, "Anh Khôi"):
        raw = call("/tts/generate", {"text": "Xin chào Việt Nam.", "voice_id": voice})
        with wave.open(io.BytesIO(raw)) as audio:
            assert audio.getframerate() == 48000
            frames = audio.getnframes()
            assert frames > 0 and any(audio.readframes(frames))
            print(voice, frames / 48000, "seconds")
    for payload in ({"text": "  "}, {"text": "test", "voice_id": "__invalid__"}):
        try:
            call("/tts/generate", payload)
        except HTTPError as error:
            assert error.code == 422, error.code
        else:
            raise AssertionError(payload)
    print("Invalid inputs rejected")

