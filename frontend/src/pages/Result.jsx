import { useEffect, useState } from "react";
import { Link, useParams } from "react-router";

import * as api from "../api.js";
import Icon from "../components/Icon.jsx";
import { recall, remember } from "../useLoad.js";

const WAIT_SECONDS = 15;
const MAX_FAILURES = 5;

export default function Result() {
  const { id } = useParams();
  const [result, setResult] = useState(() => recall(`result ${id}`)); // A result never changes
  const [status, setStatus] = useState("Scoring your answers…");
  const [error, setError] = useState("");
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    if (recall(`result ${id}`)) return undefined;
    let isOpen = true;

    async function load() {
      try {
        const loaded = await getResult(
          id,
          (text) => isOpen && setStatus(text),
          () => isOpen,
        );
        if (!isOpen) return;
        remember(`result ${id}`, loaded);
        setResult(loaded);
      } catch (problem) {
        if (isOpen) setError(problem.message);
      }
    }

    // Started a moment later, so opening the page twice at once does not use the AI twice.
    const timer = setTimeout(load, 0);
    return () => {
      isOpen = false;
      clearTimeout(timer);
    };
  }, [id, attempt]);

  function tryAgain() {
    setError("");
    setStatus("Scoring your answers…");
    setAttempt(attempt + 1);
  }

  if (error) {
    return (
      <section className="card">
        <p role="alert" className="error">
          {error}
        </p>
        <p>Your answers are saved. You can come back later from the dashboard.</p>
        <button onClick={tryAgain}>Try again</button>
      </section>
    );
  }
  if (!result) {
    return (
      <section className="card">
        <p role="status" className="working">
          {status}
        </p>
      </section>
    );
  }

  return (
    <>
      <h1>
        Your <span>{result.level}</span> interview
      </h1>
      <section className="card summary">
        <div>
          <h2>Score</h2>
          <p className="score">
            <strong>{Math.round(result.overall_score)}</strong> of 100
          </p>
        </div>
        <Skills title="Strengths" skills={result.strengths} empty="No skill reached 7 of 10 yet." />
        <Skills title="To improve" skills={result.weak_areas} empty="No skill is below 5 of 10." />
      </section>

      <h2>Your answers</h2>
      {result.answers.length === 0 && <p className="muted">You ended before the first answer.</p>}
      {result.answers.map((answer) => (
        <details className="card answer" key={answer.number}>
          <summary>
            <span>
              {answer.number}. {answer.question}
            </span>
            <strong>{Number(answer.score.toFixed(1))} / 10</strong>
            <Icon name="down" />
          </summary>
          <h3>Your answer</h3>
          <p className="text">{answer.answer ?? "Skipped"}</p>
          {answer.missed_points.length > 0 && (
            <>
              <h3>What was missing</h3>
              <ul>
                {answer.missed_points.map((point, index) => (
                  <li key={index}>{point}</li>
                ))}
              </ul>
            </>
          )}
          <h3>A good answer</h3>
          <p className="text">{answer.sample_answer}</p>
        </details>
      ))}
      <Link className="button" to="/">
        Back to the dashboard
      </Link>
    </>
  );
}

function Skills({ title, skills, empty }) {
  return (
    <div>
      <h2>{title}</h2>
      {skills.length ? (
        <ul>
          {skills.map((skill) => (
            <li key={skill}>{skill}</li>
          ))}
        </ul>
      ) : (
        <p className="muted">{empty}</p>
      )}
    </div>
  );
}

/** An interview that was scored before has its result at once. */
async function getResult(id, onStatus, isOpen) {
  try {
    return await api.getResult(id);
  } catch (problem) {
    if (problem.status !== 404 && problem.status !== 409) throw problem;
  }
  await scoreAll(id, onStatus, isOpen);
  return isOpen() ? api.getResult(id) : null;
}

/** The server scores a few answers for each request, so this repeats until all are done. */
async function scoreAll(id, onStatus, isOpen) {
  let failures = 0;
  while (isOpen()) {
    try {
      const { scored, total } = await api.scoreAnswers(id);
      if (scored === total) return;
      failures = 0;
      onStatus(`Scoring your answers: ${scored} of ${total} done…`);
    } catch (problem) {
      failures += 1;
      if (problem.status !== 503 || failures === MAX_FAILURES) throw problem;
      onStatus("The AI is busy. Scoring continues in a few seconds…");
      await new Promise((resolve) => setTimeout(resolve, WAIT_SECONDS * 1000));
    }
  }
}
