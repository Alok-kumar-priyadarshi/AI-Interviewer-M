# User service

Accounts: register, log in, stay logged in, log out, and delete the account with everything in it.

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
- `JWT_SECRET` and `SERVICE_KEY`: long random texts, the same in all five services. This prints one:
  `python -c "import secrets; print(secrets.token_urlsafe(48))"`
- The addresses of the other services. The given ones are right for your own computer

Create the tables. This is safe to run again:

```powershell
python create_tables.py
```

## Run

```powershell
uvicorn main:app --reload --port 8001
```

All routes are listed at http://localhost:8001/docs.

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
| `auth.py` | Passwords, login tokens, and the login session |
| `other_services.py` | Asks the other four services to delete a user's data |
| `config.py` | Reads the settings |
| `vercel.json` | Settings for the live site on Vercel |
| `.python-version` | The Python version for the live site. The newest one does not work with all packages yet |
| `database.py`, `create_tables.py` | Database connection, and creating the tables |

The login cookie is only sent over a secure connection. Chrome, Edge and Firefox accept `localhost` as secure. Safari does
not.
