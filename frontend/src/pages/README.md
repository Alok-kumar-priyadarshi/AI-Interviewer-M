# Pages

One file for each page. `App.jsx` decides which address shows which page.

| File | Address | Shows |
|---|---|---|
| `Login.jsx` | Any, when logged out | Log in or register |
| `Dashboard.jsx` | `/` | Resumes, start an interview, past interviews, delete account |
| `Interview.jsx` | `/interviews/:id` | One question at a time, with timer, answer box and voice |
| `Result.jsx` | `/results/:id` | Scores the answers, then shows the result |
| `Progress.jsx` | `/progress` | Scores over time for each level |

The times to think, type and speak, and what the interviewer says between questions, are at the top of `Interview.jsx`.
It shows the next question at once and saves the answer behind it. If saving fails, the question comes back with its text.
