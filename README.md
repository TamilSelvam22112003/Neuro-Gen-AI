# Neuro-Gen AI

AI-assisted neurological developmental support for caregivers and clinicians.

> **Safety boundary:** This MVP provides educational and organizational support only. It does not diagnose, prescribe, interpret symptoms as a diagnosis, or replace a qualified clinician. Do not use it for emergencies.

## MVP scope
- Caregiver dashboard and child profiles (local demo data in this first frontend iteration).
- Developmental observation and progress tracking.
- Clinician-reviewed activity library placeholder.
- AI caregiver information assistant through a FastAPI backend.
- Provider adapter interface: OpenAI initially, Claude can be added without changing the UI.
- Safety notice and emergency escalation language.

## Architecture
- `frontend/`: React + Vite web client.
- `backend/`: FastAPI API and provider adapter.
- PostgreSQL is the intended persistent database; this starter keeps demo records in browser memory/local state and does not store real patient data.

## Run locally

### Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Add OPENAI_API_KEY to .env to enable live AI responses.
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```
Open the Vite URL shown in the terminal. Set `VITE_API_URL=http://localhost:8000` in `frontend/.env.local` if the backend runs elsewhere.

## Configuration
- `OPENAI_API_KEY`: optional; without it the API returns a safe demo response.
- `OPENAI_MODEL`: defaults to `gpt-4.1-mini`.
- `AI_PROVIDER`: currently `openai`; provider abstraction is isolated in `backend/app/ai.py`.
- `CORS_ORIGINS`: comma-separated allowed frontend origins.

## Before any real-world pilot
1. Obtain clinical review from pediatric neurologists, developmental pediatricians, and speech/occupational therapists.
2. Complete privacy, security, consent, retention, and regulatory assessments applicable in India.
3. Implement authenticated accounts, verified parental consent, role-based access, audit logs, encryption, backups, and a production database.
4. Validate all content and workflows with clinicians and caregivers.
5. Do not upload identifiable patient data or use real patient records with this starter.

## Status
Starter MVP scaffold. Not clinically validated or production-ready.
