# 03 — n8n automation

This project uses the globally installed n8n CLI. Start it from a terminal:

```bash
cd ~/youtube/03_n8n
bash run-local.sh
```

Open <http://127.0.0.1:5678>. If that port is already in use, run it on 5679:

```bash
N8N_PORT=5680 bash run-local.sh
```

The launcher binds n8n to loopback, stores its database and encryption settings
under `03_n8n/data/.n8n`, and allows file nodes to read and write only under the
`youtube/` directory. It also blocks workflows from reading n8n's own settings
files. Keep `data/` private; it contains workflow credentials and instance data.

For a workflow to be callable by an AI client through n8n's MCP support, enable
MCP access in n8n and explicitly expose only the workflows intended for that
client. The n8n MCP URL is local to this computer; a remote ChatGPT client cannot
reach `127.0.0.1` directly. Connecting it from ChatGPT requires a supported MCP
connection and a reachable HTTPS endpoint. Do not expose the editor or MCP port
to the public internet without authentication and an HTTPS reverse proxy.

Export workflows intended for source control to `workflows/` after reviewing
them for credentials or personal data.

The local task broker uses 127.0.0.1:5679. SQLite uses two read connections.
Node access to environment variables and bare Git repositories is disabled by default.
