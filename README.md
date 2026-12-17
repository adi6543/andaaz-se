# Andaaz Se

**AWS Winter Hacks 2026** — Turn a grandmother's spoken cooking instructions (Hindi/Hinglish audio) into a structured, shareable recipe card.

## Project Structure

- `backend/` — FastAPI service with swappable transcription (`mock` / `aws`) and Strands Agents SDK recipe extraction (`mock` / `ollama` / `bedrock`).
- `frontend/` — Warm, Indian-kitchen-inspired React + Vite web app.
- `.env.example` — Environment variable template (copy to `.env` for local overrides).

## Quick Start

### 1. Backend

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend

```powershell
cd frontend
npm install
npm run dev
```
