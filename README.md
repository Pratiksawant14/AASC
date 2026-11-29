# AI Autonomous Supply Chain Ecosystem

Local-only development setup. See `PROJECT_KNOWLEDGE.md` for the full architecture, agent specs, and current project status — this file only covers running the app.

## Prerequisites

- Python 3.13
- Node.js 22+
- A local PostgreSQL instance

## Backend setup

```
cd backend
python -m venv venv
./venv/Scripts/python.exe -m pip install -r requirements.txt
```

Create `backend/.env` (see `backend/config.py` for required keys: `DATABASE_URL`, `JWT_SECRET`, `LLM_PROVIDER`, `LLM_MODEL`, and provider API keys for `openrouter` and/or `gemini`). Never commit this file.

```
./venv/Scripts/python.exe -m alembic upgrade head
./venv/Scripts/python.exe -m db.seed     # loads labeled sample data
./venv/Scripts/python.exe -m uvicorn main:app --port 8000
```

Run tests: `./venv/Scripts/python.exe -m pytest tests/ -v`

## Frontend setup

```
cd frontend
npm install
npm run dev
```

App runs at `http://localhost:3000`, backend at `http://localhost:8000`.

## Default login (seeded sample data)

- `planner@aasc.com` / `password` — Supply Chain Planner
- `manager@aasc.com` / `password` — Supply Chain Manager
