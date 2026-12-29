# dlite — Natural Language SQL Analytics System

Full-stack web application that translates plain-English business questions into **validated, read-only SQL** queries with live charts, SQL inspection, role-based access control, table allow-lists, and audit trails.

## Stack

- **Frontend:** React 18 + TypeScript + Vite + Tailwind CSS + Recharts (Neo-Brutalist UI: `#ffe17c` Yellow, `#171e19` Charcoal, `#b7c6c2` Sage, Cabinet Grotesk & Satoshi fonts)
- **Backend:** Python FastAPI + SQLAlchemy + SQLGlot AST Validator + PyJWT
- **Databases:** Separate Application DB (`app.db` / PostgreSQL) and Read-Only Analytics DB (`analytics.db` / PostgreSQL)
- **AI Adapter:** Provider-agnostic (`local` schema-aware NL-to-SQL engine out-of-the-box, plus `openai` and `gemini` via `.env`)

## Quick Start (Local Development — Runs Immediately)

### 1. Start the Backend
```powershell
cd backend
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

### 2. Start the Frontend
```powershell
cd frontend
npm run dev
```

Open `http://localhost:5173` in your browser.

## Demo Accounts

| Role | Email | Password |
| :--- | :--- | :--- |
| Business User | `maya@dlite.io` | `DemoUser123!` |
| Analyst | `alex@dlite.io` | `DemoAnalyst123!` |
| Administrator | `admin@dlite.io` | `DemoAdmin123!` |

## Run Tests

```powershell
cd backend
.\.venv\Scripts\pytest.exe -v
```
