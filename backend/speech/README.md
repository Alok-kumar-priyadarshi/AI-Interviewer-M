# Speech service

Turns a recorded answer into text, and reads questions aloud with a natural voice. Recordings and texts stay in memory
only. Neither is saved.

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

Create the tables, and download the voice model (165 MB, only once). Both are safe to run again:

```powershell
python create_tables.py
python voice.py
```

## Choose the interviewer's voice

1. Run `python voice.py`. It creates a sample of each voice in `models/samples`.
2. Listen to them, and write the name of the best one after `VOICE=` in `.env`.
3. Restart the service. On Vercel, change `VOICE` in the project's settings and deploy again.

| Accent | Women | Men |
|---|---|---|
| American | `af_heart` (best quality), `af_bella`, `af_nicole` (soft, close to a whisper), `af_sarah`, `af_aoede` | `am_michael`, `am_fenrir`, `am_puck` |
| British | `bf_emma`, `bf_isabella` | `bm_george`, `bm_fable` |
| Indian | `hf_alpha`, `hf_beta` | `hm_omega`, `hm_psi` |

`VOICE_SPEED` makes the voice slower or faster. `0.95` sounds calm, `1.1` lively. All English voices of
[Kokoro](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md) work, not only these. The voice runs on this
computer, so it is free and has no daily limit.

## Run

```powershell
uvicorn main:app --reload --port 8005
```

All routes are listed at http://localhost:8005/docs.

## Test

```powershell
pytest
```

Every test is undone at the end, so the tests never change real data. They do not use Groq, the voice model or other services.

## Files

| File | Job |
|---|---|
| `main.py` | Routes |
| `service.py` | What each route does |
| `models.py` | Database tables |
| `schemas.py` | Shapes of requests and replies |
| `auth.py` | Checks the login token, and the key of other services |
| `ai.py` | Asks Groq to turn the recording into text |
| `voice.py` | Turns text into voice, with a model that runs inside this service |
| `models/` | The downloaded voice model and the samples |
| `config.py` | Reads the settings |
| `vercel.json` | Settings for the live site on Vercel, and downloads the voice model during the build |
| `.python-version` | The Python version for the live site. The newest one does not work with all packages yet |
| `database.py`, `create_tables.py` | Database connection, and creating the tables |
