# Ollama Local AI Setup

Nova supports two AI backends for text generation (research, script, scene planning, SEO):

| Mode | Service | Requires |
|---|---|---|
| Cloud AI (default) | Google Gemini | `GEMINI_API_KEY` in `.env` |
| Local AI | Ollama (local LLM) | Ollama installed + model pulled |

---

## Setup Ollama

1. Download and install Ollama: https://ollama.com/download
2. Pull a model (run in terminal):
   ```
   ollama pull llama3.1
   ```
   Other good options: `ollama pull mistral`, `ollama pull gemma2`
3. Ollama starts automatically on `http://localhost:11434` — nothing else needed.

---

## Configure (optional)

Add to `backend/.env` to override defaults:

```
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1
```

---

## Fallback behavior

- **Local AI selected + Ollama fails** → falls back to Gemini once (no retry loop)
- **Cloud AI selected + Gemini fails** → falls back to Ollama once (no retry loop)
- **Both fail** → pipeline errors out with a clear message

---

## Frontend

On the Generate Project page, the AI Model toggle sends:
- `ai_model: "cloud_ai"` for Gemini
- `ai_model: "local_ai"` for Ollama
