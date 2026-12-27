# Backend

Five services. Each one has its own folder, database, packages and settings, and is deployed on its own.

| Folder | Job | Port |
|---|---|---|
| [user](user/README.md) | Accounts and login | 8001 |
| [resume](resume/README.md) | Reads resumes and finds the job profile | 8002 |
| [interview](interview/README.md) | Creates questions and saves answers | 8003 |
| [evaluation](evaluation/README.md) | Scores, results and progress | 8004 |
| [speech](speech/README.md) | Turns a recorded answer into text, and reads questions aloud | 8005 |

## Start the backend

1. Set up each service once. The steps are in the README of its folder.
2. Open one terminal for each service, and run these in its folder. Use the port from the table:

```powershell
.venv\Scripts\activate
uvicorn main:app --reload --port 8001
```

3. Open http://localhost:8001/health. It shows `{"status":"ok"}` when the service runs. The other ports work the same way.

All five must run to use the whole app. If one stops, the others keep running.

## Settings

Each service has its own `.env`:

- `DATABASE_URL` is different in each service.
- `JWT_SECRET` and `SERVICE_KEY` must be the same in all five. If they differ, logins or calls between services fail.
- `GROQ_API_KEY` is needed by all services except User.
- `VOICE` in the Speech service is the voice of the interviewer. Its README shows how to hear and choose one.
- Write `127.0.0.1` instead of `localhost` in the addresses. On Windows, `localhost` is 0.2 seconds slower for each call.

## How the services work together

They call each other over HTTP, on addresses that start with `/internal`. These calls need the `SERVICE_KEY`.

| Service | Calls | Why |
|---|---|---|
| Interview | Resume | Get the job profile and the right parts of the resume |
| Evaluation | Interview | Get the finished answers |
| Interview | Evaluation | Delete the result of a deleted interview |
| User | The other four | Delete all data of a deleted account |

## Put it online on Vercel

Each service is its own Vercel project. The `vercel.json` in its folder has the settings.

1. In Vercel, add a new project from the GitHub repository. Set its **Root Directory** to the folder of the service, such
   as `backend/user`. Do this for all five. The first deployment can fail, because the values are still missing.
2. Add the values below under **Settings > Environment Variables**. Never upload a `.env` file.
3. Create the tables in each live database. In the folder of the service, with its virtual environment active:
   `$env:DATABASE_URL="<live address>"; python create_tables.py`. Then close this terminal.
4. Deploy again, because new values only work after a new deployment.
5. Open `/health` on the address of each service. It shows `{"status":"ok"}`.
6. Put the website online: [frontend/README.md](../frontend/README.md).

| Value | User | Resume | Interview | Evaluation | Speech |
|---|---|---|---|---|---|
| `DATABASE_URL`: a live database, different for each | Yes | Yes | Yes | Yes | Yes |
| `JWT_SECRET`, `SERVICE_KEY`: new ones, the same in all five | Yes | Yes | Yes | Yes | Yes |
| `GROQ_API_KEY` | | Yes | Yes | Yes | Yes |
| `RESUME_URL` | Yes | | Yes | | |
| `INTERVIEW_URL` | Yes | | | Yes | |
| `EVALUATION_URL` | Yes | | Yes | | |
| `SPEECH_URL` | Yes | | | | |
| `CLIENT_IP_HEADER`: `x-real-ip` | Yes | | | | |
| `AWS_...` (four values) and `STORAGE_BUCKET` | | Yes | | | |
| `VOICE`, `VOICE_SPEED` (optional) | | | | | Yes |

- Create each new secret with `python -c "import secrets; print(secrets.token_urlsafe(48))"`.
- The `..._URL` values are the live addresses, such as `https://my-resume-service.vercel.app`, without a `/` at the end.
- `cle1` in `vercel.json` is the region next to Neon in Ohio. If the databases move to Singapore, write `sin1`. Far away
  from its database, a service is slow.

## Rules

- A service never imports code from another service, and never uses another service's database.
- Small files such as `auth.py` and `database.py` are copied. If you change one, check the copies in the other services.

## Test

Run `pytest` in the folder of a service. The other services do not need to run.
