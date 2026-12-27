# Components

Parts of a page that have their own logic.

| File | Used by | Job |
|---|---|---|
| `Timer.jsx` | Interview | Counts down, and tells the page when the time is over |
| `VoiceRecorder.jsx` | Interview | Records an answer and turns it into text. The recording is never saved |
| `ScoreChart.jsx` | Progress | Line chart of the scores |
| `ThemeSwitch.jsx` | Menu, Login | Light or dark view. The choice is remembered |
| `Icon.jsx` | Many | All icons |

Something that only one page needs and that is short can stay in the file of that page.
