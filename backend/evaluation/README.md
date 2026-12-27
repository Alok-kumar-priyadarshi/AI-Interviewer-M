# Evaluation service

Scores the answers of a finished interview, and shows results and progress. The AI only marks which key points it found in
an answer. The score is calculated by `scoring.py`.

It runs and is deployed on its own, with its own database, packages and settings.

## Set up

You need Python 3.11 or newer. Run these in this folder, in PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

If there is no `.env` yet, copy `.env.example` to `.env`. Then fill in:

- `DATABASE_URL`: the connection string of this service's own Neon project
- `JWT_SECRET` and `SERVICE_KEY`: the same values as in the User service
- `GROQ_API_KEY`: from https://console.groq.com/keys
- The address of the Interview service. The given one is right for your own computer

Create the tables. This is safe to run again:

```powershell
python create_tables.py
```

## Run

```powershell
uvicorn main:app --reload --port 8004
```

All routes are listed at http://localhost:8004/docs.

## Test

```powershell
pytest
```

Every test is undone at the end, so the tests never change real data. They do not use Groq or other services.

## Files

| File | Job |
|---|---|
| `main.py` | Routes |
| `service.py` | What each route does |
| `models.py` | Database tables |
| `schemas.py` | Shapes of requests and replies |
| `auth.py` | Checks the login token, and the key of other services |
| `scoring.py` | Calculates the scores |
| `ai.py` | Asks Groq which key points are in an answer |
| `other_services.py` | Gets the answers from the Interview service |
| `config.py` | Reads the settings |
| `vercel.json` | Settings for the live site on Vercel |
| `.python-version` | The Python version for the live site. The newest one does not work with all packages yet |
| `database.py`, `create_tables.py` | Database connection, and creating the tables |
