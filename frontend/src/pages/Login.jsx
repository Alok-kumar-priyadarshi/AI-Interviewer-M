import { useState } from "react";

import * as api from "../api.js";
import ThemeSwitch from "../components/ThemeSwitch.jsx";

export default function Login({ onLogin }) {
  const [isNew, setIsNew] = useState(false);
  const [error, setError] = useState("");
  const [sending, setSending] = useState(false);

  async function submit(event) {
    event.preventDefault();
    const { email, password, name } = Object.fromEntries(new FormData(event.target));
    setSending(true);
    setError("");
    try {
      onLogin(
        isNew
          ? await api.register({ email, password, name, accept_privacy: true })
          : await api.login(email, password),
      );
    } catch (problem) {
      setError(problem.message);
      setSending(false);
    }
  }

  function switchForm() {
    setIsNew(!isNew);
    setError("");
  }

  return (
    <>
      <header className="top">
        <span className="brand">AI Interview</span>
        <ThemeSwitch />
      </header>
      <main className="narrow">
        <h1>{isNew ? "Create an account" : "Log in"}</h1>
        <p className="muted">Practise job interviews with questions made from your own resume.</p>
        <form className="card" onSubmit={submit}>
          {isNew && (
            <label>
              Name
              <input name="name" autoComplete="name" required maxLength={100} />
            </label>
          )}
          <label>
            Email
            <input name="email" type="email" autoComplete="email" required maxLength={254} />
          </label>
          <label>
            Password
            <input
              name="password"
              type="password"
              autoComplete={isNew ? "new-password" : "current-password"}
              required
              minLength={isNew ? 10 : undefined}
              maxLength={128}
            />
            {isNew && <small className="muted">At least 10 characters</small>}
          </label>
          {isNew && (
            <label className="check">
              <input type="checkbox" required />
              <span>
                I agree that my resume, answers and voice are sent to Groq, an AI company, to create and score
                my interviews. My resume, answers and results are stored with Neon, a database company.
                Recordings are never stored. I can delete everything at any time.
              </span>
            </label>
          )}
          {error && (
            <p role="alert" className="error">
              {error}
            </p>
          )}
          <button className="primary" disabled={sending}>
            {sending ? "Please wait…" : isNew ? "Create account" : "Log in"}
          </button>
        </form>
        <button className="link" onClick={switchForm}>
          {isNew ? "I already have an account" : "Create a new account"}
        </button>
      </main>
    </>
  );
}
