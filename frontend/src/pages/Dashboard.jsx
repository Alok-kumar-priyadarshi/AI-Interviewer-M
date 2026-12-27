import { useRef, useState } from "react";
import { Link, useNavigate } from "react-router";

import * as api from "../api.js";
import Icon from "../components/Icon.jsx";
import useLoad, { forget, remember } from "../useLoad.js";

const LEVELS = [
  { id: "easy", name: "Easy", about: "5 general questions about your skills" },
  { id: "medium", name: "Medium", about: "10 questions, half of them about your resume" },
  { id: "hard", name: "Hard", about: "10 questions, and up to 5 follow-ups to your answers" },
];
const STATUS = { in_progress: "Not finished", completed: "Completed", ended_early: "Ended early" };

export default function Dashboard({ user, onAccountDeleted }) {
  const resumes = useLoad("resumes", api.listResumes);
  const interviews = useLoad("interviews", api.listInterviews);
  const isKnown = interviews.data || interviews.error;
  const ready = resumes.data?.filter((resume) => resume.status === "ready");
  const unfinished = interviews.data?.find((interview) => interview.status === "in_progress");

  return (
    <>
      <h1>Hello, {user.name}</h1>
      <div className="columns">
        {unfinished ? (
          <section className="card">
            <h2>Continue your interview</h2>
            <p>
              Your {unfinished.level} interview as {unfinished.role} is not finished yet.
            </p>
            <Link className="button primary" to={`/interviews/${unfinished.id}`}>
              Continue
              <Icon name="arrow" />
            </Link>
          </section>
        ) : (
          <StartInterview resumes={isKnown && ready} />
        )}
        <Resumes {...resumes} />
      </div>
      <PastInterviews {...interviews} />
      <DeleteAccount onDeleted={onAccountDeleted} />
    </>
  );
}

function StartInterview({ resumes }) {
  const navigate = useNavigate();
  const { busy, error, run } = useAction();

  function submit(event) {
    event.preventDefault();
    const { resume, level } = Object.fromEntries(new FormData(event.target));
    run(async () => {
      const interview = await api.startInterview(resume, level);
      forget("interviews");
      remember(`interview ${interview.id}`, interview);
      navigate(`/interviews/${interview.id}`);
    });
  }

  if (!resumes) return <div className="card waiting" />;
  if (!resumes.length) {
    return (
      <section className="card">
        <h2>Start an interview</h2>
        <p className="muted">Upload your resume below first. The questions are made from it.</p>
      </section>
    );
  }
  return (
    <form className="card" onSubmit={submit}>
      <h2>Start an interview</h2>
      <label>
        Resume
        <select name="resume">
          {resumes.map((resume) => (
            <option key={resume.id} value={resume.id}>
              {resume.role} ({resume.file_name})
            </option>
          ))}
        </select>
      </label>
      <fieldset className="levels">
        <legend>Level</legend>
        {LEVELS.map((level) => (
          <label key={level.id}>
            <input type="radio" name="level" value={level.id} defaultChecked={level.id === "easy"} />
            <strong>{level.name}</strong>
            <span className="muted">{level.about}</span>
          </label>
        ))}
      </fieldset>
      <Problem message={error} />
      <button className="primary" disabled={busy}>
        {busy ? "Creating your questions…" : "Start"}
      </button>
      {busy && <p className="working">The interviewer is reading your resume. This takes a few seconds.</p>}
    </form>
  );
}

function Resumes({ data, error: loadError, reload, change }) {
  const input = useRef(null);
  const [step, setStep] = useState("");
  const { busy, error, run } = useAction();

  function upload(event) {
    const [file] = event.target.files;
    if (!file) return;
    run(async () => {
      try {
        setStep("Uploading your resume…");
        const resume = await api.uploadResume(file);
        setStep("Reading your resume…");
        await api.processResume(resume.id);
      } finally {
        setStep("");
        input.current.value = ""; // The same file can be chosen again
        reload();
      }
    });
  }

  function prepareAgain(resume) {
    run(async () => {
      await api.processResume(resume.id);
      reload();
    });
  }

  function download(resume) {
    run(async () => {
      const link = document.createElement("a");
      link.href = URL.createObjectURL(await api.downloadResume(resume.id));
      link.download = resume.file_name;
      link.click();
      URL.revokeObjectURL(link.href);
    });
  }

  function remove(resume) {
    if (!window.confirm(`Delete ${resume.file_name}? Your past interviews stay.`)) return;
    run(async () => {
      change(data.filter((item) => item !== resume)); // Shown at once
      await api.deleteResume(resume.id).finally(reload);
    });
  }

  return (
    <section className="card">
      <h2>Your resumes</h2>
      <Problem message={loadError} />
      {data?.length > 0 && (
        <ul className="rows">
          {data.map((resume) => (
            <li key={resume.id}>
              <Icon name="file" />
              <div>
                <strong>{resume.file_name}</strong>
                <ResumeStatus resume={resume} />
              </div>
              <div className="actions">
                {resume.status === "uploaded" && (
                  <button disabled={busy} onClick={() => prepareAgain(resume)}>
                    Prepare again
                  </button>
                )}
                {resume.has_file && (
                  <button
                    className="round"
                    aria-label={`Download ${resume.file_name}`}
                    title="Download"
                    disabled={busy}
                    onClick={() => download(resume)}
                  >
                    <Icon name="download" />
                  </button>
                )}
                <button
                  className="round"
                  aria-label={`Delete ${resume.file_name}`}
                  title="Delete"
                  disabled={busy}
                  onClick={() => remove(resume)}
                >
                  <Icon name="trash" />
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}
      <Problem message={error} />
      <label className="upload">
        <Icon name="upload" />
        <span className={step && "working"}>{step || "Upload a resume"}</span>
        <small className="muted">PDF or DOCX, up to 4 MB and 10 pages</small>
        <input ref={input} type="file" accept=".pdf,.docx" disabled={busy} onChange={upload} />
      </label>
    </section>
  );
}

function ResumeStatus({ resume }) {
  if (resume.status === "ready") return <span className="muted">{resume.role}</span>;
  if (resume.status === "uploaded") return <span className="muted">Not ready for an interview yet</span>;
  return <span className="error">Refused, because it contains instructions for an AI</span>;
}

function PastInterviews({ data, error: loadError, reload, change }) {
  const { busy, error, run } = useAction();
  const finished = data?.filter((interview) => interview.status !== "in_progress");

  function remove(interview) {
    if (!window.confirm("Delete this interview and its result?")) return;
    run(async () => {
      change(data.filter((item) => item !== interview)); // Shown at once
      await api.deleteInterview(interview.id).finally(reload);
      forget("progress");
    });
  }

  return (
    <section className="card">
      <h2>Past interviews</h2>
      <Problem message={loadError || error} />
      {finished?.length === 0 && <p className="muted">Your finished interviews appear here.</p>}
      {finished?.length > 0 && (
        <ul className="rows">
          {finished.map((interview) => (
            <li key={interview.id}>
              <div>
                <strong>{interview.role}</strong>
                <span className="muted">
                  <span className="level">{interview.level}</span>, {STATUS[interview.status].toLowerCase()},{" "}
                  {new Date(interview.created_at).toLocaleDateString()}
                </span>
              </div>
              <div className="actions">
                <Link className="button" to={`/results/${interview.id}`}>
                  Result
                </Link>
                <button
                  className="round"
                  aria-label={`Delete the interview as ${interview.role}`}
                  title="Delete"
                  disabled={busy}
                  onClick={() => remove(interview)}
                >
                  <Icon name="trash" />
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

function DeleteAccount({ onDeleted }) {
  const { busy, error, run } = useAction();

  function submit(event) {
    event.preventDefault();
    const { password } = Object.fromEntries(new FormData(event.target));
    run(async () => {
      await api.deleteAccount(password);
      onDeleted();
    });
  }

  return (
    <details className="card">
      <summary>Delete my account</summary>
      <form onSubmit={submit}>
        <p>This deletes your resumes, interviews and results forever.</p>
        <label>
          Your password
          <input name="password" type="password" autoComplete="current-password" required maxLength={128} />
        </label>
        <Problem message={error} />
        <button className="danger" disabled={busy}>
          {busy ? "Deleting…" : "Delete everything"}
        </button>
      </form>
    </details>
  );
}

function Problem({ message }) {
  return message ? (
    <p role="alert" className="error">
      {message}
    </p>
  ) : null;
}

/** Runs one action at a time, and remembers its error message. */
function useAction() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function run(action) {
    setBusy(true);
    setError("");
    try {
      await action();
    } catch (problem) {
      setError(problem.message);
    } finally {
      setBusy(false);
    }
  }

  return { busy, error, run };
}
