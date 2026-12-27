# Website

The website of the AI interview app, made with React.

## Run

You need Node.js 22 or newer. Run these in this folder:

```powershell
npm install
npm run dev
```

Open http://localhost:5173. The five services must be running too, each in its own terminal. Use Chrome, Edge or Firefox,
because Safari does not keep the login on `localhost`.

`npm run build` creates the files for a live site in `dist`.

## Files

| File | Job |
|---|---|
| `vite.config.js` | Sends each `/api/...` address to the right service |
| `src/App.jsx` | Login state, menu and pages |
| `src/api.js` | All calls to the backend, and the login token |
| `src/useLoad.js` | Loads the data of a page, and shows known data at once |
| `src/voice.js` | Reads questions aloud |
| `src/styles.css` | All styles, light and dark |
| `src/pages/` | Login, Dashboard, Interview, Result, Progress |
| `src/components/` | Timer, voice recorder, score chart and other parts |
