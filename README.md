# Thrive95 Tool – Sample Site (Static HTML/JS + FastAPI)

This is a lightweight template to build an AI-assisted Thrive95 staging tool:
- **Frontend**: static `tool.html` + `app.js` (calls the API)
- **Backend**: FastAPI `app.py` with `/api/analyze`

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app:app --reload
```
Open: http://localhost:8000/tool.html

## Configure AI (optional)

Copy `.env.example` to `.env` and set either OpenAI or Azure OpenAI variables.
If you leave `MOCK_MODE=true`, the API returns deterministic heuristic analysis (no external calls).

## Deploy on Render (suggested)

1. Push this folder to GitHub.
2. In Render: New → Web Service → connect repo.
3. Build command: `pip install -r requirements.txt`
4. Start command: `uvicorn app:app --host 0.0.0.0 --port $PORT`
5. Add env vars from `.env.example`.
