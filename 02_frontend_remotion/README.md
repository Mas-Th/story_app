# YouTube Remotion frontend

This project uses the local FastAPI service in `../01_backend_tts`.

```bash
source "$HOME/.nvm/nvm.sh"
npm run dev
```

Remotion Studio uses port 3000. Its current CLI binds a wildcard interface,
so the Studio should not be started until the host firewall restricts port 3000
to loopback. API requests go to `http://127.0.0.1:8000`; FastAPI is explicitly
started on loopback only.

`src/api/ttsClient.ts` is the typed client for the backend contract. It fetches
voices from `GET /api/v1/tts/voices` and WAV blobs from
`POST /api/v1/tts/generate`. FastAPI publishes the authoritative schema at
`http://127.0.0.1:8000/openapi.json`.

The current `node_modules` is shared with `~/media-tools/remotion-video` so this
starter can run without downloading packages again. To make dependencies local
and independent when npm registry access is available, replace the symlink with
`npm ci` in this directory.
