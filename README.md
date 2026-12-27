# AI Interview

Practise job interviews with questions made from your own resume. Answer by typing or by voice, and get a score that
shows what to improve.

## What it does

- Reads a resume (PDF or DOCX) and finds the job role, for technical and other jobs
- Creates an easy, medium or hard interview. Hard interviews also ask follow-up questions
- Reads the questions aloud with a natural voice, and turns spoken answers into text that can be corrected
- Scores every answer, and shows what was missing and a good answer
- Shows the progress over time for each level

## Live Link

[Click here](https://ai-interviewer-m-oid8.vercel.app/)

## How it works

```mermaid
flowchart LR
    WEB[React website] --> USER[User] --> D1[(Database)]
    WEB --> RESUME[Resume] --> D2[(Database)]
    WEB --> INTERVIEW[Interview] --> D3[(Database)]
    WEB --> EVAL[Evaluation] --> D4[(Database)]
    WEB --> SPEECH[Speech] --> D5[(Database)]
```

Five services, each with its own database, and each deployed on its own. They call each other only when needed.

- **Fair scores:** the AI only marks which key points it finds in an answer, and must quote the answer. Normal code
  calculates the score.
- **Safe with AI:** resumes are checked for hidden instructions by a small AI model that runs inside the Resume service.
- **Private:** recordings are never saved, and users can delete everything.
- **Fast:** the next question and its voice are prepared while the user answers.
- **Reliable:** an answer is saved before any AI is asked, so it is not lost if the AI is busy.

**Made with:** React, FastAPI, PostgreSQL (Neon), Groq, and three small Hugging Face models. It uses only free plans.

## Run it on your computer

You need Python 3.11 or newer, Node.js 22 or newer, a free [Neon](https://neon.com) account and a free [Groq](https://console.groq.com)
account.

1. Set up and start the five services: [backend/README.md](backend/README.md)
2. Start the website: [frontend/README.md](frontend/README.md)
3. Open http://localhost:5173

## Folders

| Folder | What is in it |
|---|---|
| [backend](backend/README.md) | The five services |
| [frontend](frontend/README.md) | The website |
