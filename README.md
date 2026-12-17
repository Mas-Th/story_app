# YouTube video project

```text
youtube/
├── 01_backend_tts/        FastAPI + VieNeu local speech API
├── 02_frontend_remotion/  Remotion composition and rendering
└── 03_n8n/                n8n workflows and local automation
```

## Start all servers

From a terminal, run one command:

```bash
cd ~/youtube
./start-all.sh
```

The servers run together in that terminal. Their log lines are prefixed with
the server name and also saved separately under `logs/`. Press `Ctrl+C` to stop
all of them. Edit `servers.json` to add, remove, or disable a server.
The Remotion CLI binds an IPv4 network interface; keep the machine firewall
from accepting unwanted inbound connections to its Studio port.

- Backend API: <http://127.0.0.1:8000/docs>
- Remotion Studio: <http://localhost:3000>
- n8n: <http://127.0.0.1:5678>

The backend API is versioned at `/api/v1`, documented by OpenAPI, and bound to
`127.0.0.1:8000`. Remotion should read the backend contract from
`01_backend_tts/README.md`; generated WAVs are returned by the API and also
stored under `01_backend_tts/outputs/`.

The on-device VieNeu-TTS v3 Turbo model is selected for its built-in Vietnamese
voices, bilingual Vietnamese/English support, CPU/ONNX runtime, and Apache-2.0
commercial-use terms for preset voices and generated audio. The Python SDK is
pinned to keep the API and voice roster stable.

n8n setup and its loopback-only launcher are documented in `03_n8n/README.md`.
