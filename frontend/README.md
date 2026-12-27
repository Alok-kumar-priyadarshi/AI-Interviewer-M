# Website

The website of the AI interview app, made with React.

## Run

You need Node.js 22 or newer. If there is no `.env` yet, copy `.env.example` to `.env`. It has the addresses of the five
services. Then run these in this folder:

```powershell
npm install
npm run dev
```

Open http://localhost:5173. The five services must be running too, each in its own terminal. Use Chrome, Edge or Firefox,
because Safari does not keep the login on `localhost`.

`npm run build` creates the files for a live site in `dist`.

## Put it online on Vercel

Put the five services online first: [backend/README.md](../backend/README.md).

1. In Vercel, add a new project from the same repository, with `frontend` as its **Root Directory**.
2. Before the first deployment, add these five values under **Environment Variables**, with the live address of each
   service: `USER_URL`, `RESUME_URL`, `INTERVIEW_URL`, `EVALUATION_URL` and `SPEECH_URL`. Without them the build stops and
   says which one is missing.
3. Deploy. Then open the website, register, and do one easy interview.

If an address changes, change its value in Vercel and deploy again.

## Files

| File | Job |
|---|---|
| `vite.config.js` | Sends each `/api/...` address to the right service on your computer |
| `vercel.mjs` | The same for the live site, and its security headers |
| `.env` | The addresses of the services on your computer. They never reach the browser |
| `src/App.jsx` | Login state, menu and pages |
| `src/api.js` | All calls to the backend, and the login token |
| `src/useLoad.js` | Loads the data of a page, and shows known data at once |
| `src/voice.js` | Reads questions aloud |
| `src/styles.css` | All styles, light and dark |
| `src/pages/` | Login, Dashboard, Interview, Result, Progress |
| `src/components/` | Timer, voice recorder, score chart and other parts |
