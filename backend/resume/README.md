# Resume service

Reads resumes: checks the file, removes parts with hidden instructions for an AI, finds the job profile, and finds the
right parts of a resume for a question.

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
- The `AWS_...` values: see *File storage* below

Create the tables. This is safe to run again:

```powershell
python create_tables.py
```

Download the two small AI models that run inside this service, about 170 MB. They go into the `models` folder, and this is
needed only once:

```powershell
python local_models.py
```

## File storage

The original files are kept in Neon Object Storage, which is part of the free plan (5 GB for each project). Without it,
everything else works, but the original file is not kept and cannot be downloaded.

1. In the [Neon Console](https://console.neon.tech), open the project of the Resume service, and then its **Object
   storage** page.
2. Click **Create bucket**. Name it `resumes` and choose **Private**. This cannot be changed later.
3. Click **Connect** at the top of the sidebar, open the **Storage** tab, and choose **Parameters only**.
4. Copy the four `AWS_...` values into `.env`. Neon uses these names because its storage works like Amazon S3. No Amazon
   account is needed.
5. Restart the service.

If an upload fails with `NoSuchBucket`, the keys belong to another project or branch than the bucket. Each branch has its own
buckets, so create the bucket in the same branch in which you copied the keys.

## Run

```powershell
uvicorn main:app --reload --port 8002
```

All routes are listed at http://localhost:8002/docs.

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
| `files.py` | Checks files, reads their text, and splits it into parts |
| `local_models.py` | Embeddings, and the check for hidden instructions |
| `ai.py` | Asks Groq for the job profile |
| `storage.py` | Keeps the original files in Neon Object Storage |
| `config.py` | Reads the settings |
| `vercel.json` | Settings for the live site on Vercel, and downloads the two local models during the build |
| `.python-version` | The Python version for the live site. The newest one does not work with all packages yet |
| `database.py`, `create_tables.py` | Database connection, and creating the tables |
