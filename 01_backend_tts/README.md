# 01 — Backend TTS API

FastAPI service for the YouTube project. It uses the downloadable VieNeu-TTS
v3 Turbo SDK on CPU/ONNX, pinned to `vieneu==3.7.1`. That SDK release exposes
23 preset voices across Vietnamese regions and supports Vietnamese-English
code-switching.

## Structure

```text
01_backend_tts/
├── app/
│   ├── api/v1/routes/    HTTP endpoints
│   ├── core/             settings
│   ├── schemas/          request/response contracts
│   └── services/         engine interface, dependency provider and adapters
├── outputs/              generated WAV files
├── run-local.sh          local-only development launcher
├── requirements.txt      pinned runtime dependencies
└── .env.example          local configuration reference
```

Routes depend on a small `TtsEngine` interface, while the VieNeu SDK stays
inside its adapter. This keeps HTTP handling, validation, configuration and
model inference separate and makes it possible to add another engine later.

## API contract for Remotion and AI tools

Base URL: `http://127.0.0.1:8000`  
OpenAPI JSON: `GET /openapi.json`  
Interactive docs: `GET /docs`

| Method | Path | Request | Response |
|---|---|---|---|
| `GET` | `/api/v1/health` | none | JSON service/model status |
| `GET` | `/api/v1/tts/voices` | none | JSON `{engine, voices:[{voice_id,label}]}` |
| `POST` | `/api/v1/tts/generate` | JSON `{"text":"...","voice_id":"..."}` | WAV file, 48 kHz |

`voice_id` is optional; omit it to use the model default. Use IDs returned by
`GET /api/v1/tts/voices`. Requests accept 1–10,000 characters. Invalid IDs get
HTTP 422; unavailable engine/model downloads get HTTP 503.

The API does not take a separate language field: pass Vietnamese, English, or
mixed text as `text`. In this model version, reading style is part of each
preset voice; a generic `style` option is ignored. Emotion tags are experimental.

Example:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/tts/generate \
  -H 'Content-Type: application/json' \
  -d '{"text":"Xin chào, đây là lời dẫn thử nghiệm."}' \
  --output sample.wav
```

## Install and run

```bash
cd ~/youtube/01_backend_tts
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
./run-local.sh
```

The first `/voices` or generation request downloads the model assets from Hugging
Face and may take a while. Later runs use the local model cache. Generated WAVs
are saved in `outputs/` and returned directly to the caller. The service binds
to loopback only.

For a valid `voice_id`, fetch `/api/v1/tts/voices` and pass one of the IDs from
that response. Omitting `voice_id` selects VieNeu's default preset.

## Commercial use and version stability

The v3 Turbo model card declares Apache-2.0 for its model, preset voice assets,
and generated audio, and explicitly allows monetized commercial videos. Keep
the model's license/attribution notices if redistributing the SDK or weights.
This backend uses the on-device SDK, not the hosted API. Clone only a voice you
own or have permission to use. The model-card permission covers the bundled
preset voices; hosted-service terms are separate. YouTube still reviews the
originality and value of the videos themselves.
