import { useEffect, useRef, useState } from "react";
import { Navigate, useNavigate, useParams } from "react-router";

import * as api from "../api.js";
import Timer from "../components/Timer.jsx";
import VoiceRecorder from "../components/VoiceRecorder.jsx";
import useLoad, { forget, remember } from "../useLoad.js";
import { prepareVoice, readAloud } from "../voice.js";

const SECONDS_TO_THINK = 30;
const SECONDS_TO_TYPE = 3 * 60;
const SECONDS_TO_SPEAK = 5 * 60;
const MAX_LENGTH = 5000;
const TOO_SLOW = "So you are having difficulty in this section. Now answer me this.";
// Said before a question, so that it sounds like a conversation
const WELCOME = "Hello, and welcome. Let's start with the first question.";
const FOLLOW_UP = "Interesting. Let me stay with that for a moment.";
const OPENERS = ["Thank you. Here is the next one.", "Okay, let's move on.", "Alright. Next question."];
const INTERVIEWER = {
  reading: "Getting ready…",
  speaking: "Speaking",
  thinking: "Waiting for your answer",
  answering: "Listening",
  time_up: "The time is up",
};

export default function Interview() {
  const { id } = useParams();
  const navigate = useNavigate();
  const loaded = useLoad(`interview ${id}`, () => api.getInterview(id));
  const [latest, setLatest] = useState(null); // The state after the last answer
  const [started, setStarted] = useState(false);
  const [aloud, setAloud] = useState(true);
  const [notice, setNotice] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const [drafts, setDrafts] = useState({}); // Answers that could not be saved, by question ID
  const saving = useRef(Promise.resolve()); // Answers are saved one after the other

  const interview = latest ?? loaded.data;
  const following = interview?.next_question;
  // Spoken now and next, in this order
  const toPrepare = [
    interview?.question && getOpener(interview.question),
    interview?.question?.text,
    following?.text,
  ];
  const textsToPrepare = toPrepare.filter(Boolean).join("\n");

  useEffect(() => {
    if (aloud && textsToPrepare) textsToPrepare.split("\n").forEach(prepareVoice);
  }, [aloud, textsToPrepare]);

  function show(state) {
    remember(`interview ${id}`, state);
    if (state.status === "in_progress") setLatest(state);
    else {
      ["interviews", "progress"].forEach(forget);
      navigate(`/results/${id}`, { replace: true });
    }
  }

  function saveAnswer(answer, nextNotice = "") {
    const { question } = interview;
    // Only a hard interview can ask a follow-up first. Otherwise the next question is known, so it is
    // shown at once and the answer is saved behind it.
    const isKnown = following && (interview.level !== "hard" || !answer || question.kind === "follow_up");
    setError("");
    if (isKnown) {
      setNotice(nextNotice);
      setLatest({ ...interview, question: following, next_question: null });
    } else {
      setSending(true);
    }
    saving.current = saving.current.then(async () => {
      try {
        const state = await api.answerQuestion(id, question.id, answer);
        if (!isKnown) setNotice(nextNotice);
        show(state);
      } catch (problem) {
        // Back to this question, with the text still there.
        setDrafts((all) => ({ ...all, [question.id]: answer }));
        setError(problem.status === 409 ? problem.message : `Your answer was not saved. ${problem.message}`);
        setLatest(problem.status === 409 ? await api.getInterview(id).catch(() => interview) : interview);
      } finally {
        if (!isKnown) setSending(false); // Otherwise the next answer could be on its way already
      }
    });
  }

  function endEarly() {
    const text = "End the interview now? You get a result, but it does not count towards your progress.";
    if (!window.confirm(text)) return;
    setSending(true);
    saving.current = saving.current.then(async () => {
      try {
        show(await api.finishInterview(id));
      } catch (problem) {
        setError(problem.message);
        setSending(false);
      }
    });
  }

  function start() {
    if (aloud) {
      const said = [...OPENERS, TOO_SLOW, ...(interview.level === "hard" ? [FOLLOW_UP] : [])];
      said.forEach(prepareVoice);
    }
    setStarted(true);
  }

  if (!interview) {
    return loaded.error ? (
      <p role="alert" className="error">
        {loaded.error}
      </p>
    ) : (
      <div className="card waiting" />
    );
  }
  if (interview.status !== "in_progress") return <Navigate to={`/results/${id}`} replace />;

  const { question, total } = interview;
  if (!started) {
    return (
      <section className="card reading">
        <h1>{question.position === 1 ? "Ready?" : `Continue with question ${question.position}`}</h1>
        <ul>
          <li>Start your answer within {SECONDS_TO_THINK} seconds, or the question is skipped.</li>
          <li>You then have 3 minutes to type, or 5 minutes if you answer by voice.</li>
          <li>You can correct the text of a voice answer before you submit it.</li>
        </ul>
        <label className="check">
          <input type="checkbox" checked={aloud} onChange={(event) => setAloud(event.target.checked)} />
          <span>Read the questions aloud</span>
        </label>
        <button className="primary" onClick={start}>
          {question.position === 1 ? "Begin" : "Continue"}
        </button>
      </section>
    );
  }

  return (
    <div className="reading">
      <div className="split">
        <p>
          Question {question.position} of {total}
          {question.kind === "follow_up" && ", follow-up"}
        </p>
        <button disabled={sending} onClick={endEarly}>
          End interview
        </button>
      </div>
      <progress className="steps" max={total} value={question.position} aria-hidden="true" />
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      <Question
        key={question.id}
        text={question.text}
        notice={notice}
        spokenTexts={aloud ? [notice || getOpener(question), question.text] : []}
        draft={drafts[question.id]}
        sending={sending}
        onAnswer={(answer) => saveAnswer(answer)}
        onTooSlow={() => saveAnswer("", TOO_SLOW)}
      />
    </div>
  );
}

function Question({ text, notice, spokenTexts, draft = "", sending, onAnswer, onTooSlow }) {
  const heading = useRef(null);
  // reading, speaking, thinking, answering or time_up. A returned answer is already being answered.
  const [phase, setPhase] = useState(draft ? "answering" : "reading");
  const [phaseStart, setPhaseStart] = useState(() => Date.now());
  const [answer, setAnswer] = useState(draft);
  const [voice, setVoice] = useState("idle"); // The status of the recorder
  const [usedVoice, setUsedVoice] = useState(false);
  const isListening = phase === "reading" || phase === "speaking";
  const speech = spokenTexts.join("\n");

  function startPhase(name) {
    setPhase(name);
    setPhaseStart(Date.now());
  }

  useEffect(() => heading.current.focus(), []);

  // When the person starts to answer, the phase changes and the voice stops.
  useEffect(() => {
    if (!isListening) return undefined;
    return readAloud(speech ? speech.split("\n") : [], {
      onSpeaking: () => setPhase("speaking"),
      onDone: () => startPhase("thinking"),
    });
  }, [isListening, speech]);

  function startAnswering() {
    if (isListening || phase === "thinking") startPhase("answering");
  }

  function addVoiceText(newText) {
    const all = [answer.trim(), newText].filter(Boolean).join(" ").slice(0, MAX_LENGTH);
    setAnswer(all);
    if (phase === "time_up") onAnswer(all);
  }

  function endThinking() {
    setPhase("time_up");
    onTooSlow();
  }

  function endAnswer() {
    setPhase("time_up");
    // A recording is stopped by the recorder, and submitted when its text arrives.
    if (voice === "idle") onAnswer(answer);
  }

  return (
    <section className="card">
      <div className="split state">
        <span className="interviewer" data-state={sending ? "thinking" : phase}>
          {sending ? "Thinking about your answer…" : INTERVIEWER[phase]}
        </span>
        {phase === "thinking" && !sending && (
          <Timer label="to start" seconds={SECONDS_TO_THINK} startedAt={phaseStart} onEnd={endThinking} />
        )}
        {phase === "answering" && !sending && (
          <Timer
            label="to answer"
            seconds={usedVoice ? SECONDS_TO_SPEAK : SECONDS_TO_TYPE}
            startedAt={phaseStart}
            onEnd={endAnswer}
          />
        )}
      </div>

      {notice && (
        <p className="notice" role="status">
          {notice}
        </p>
      )}
      <h1 ref={heading} tabIndex={-1} className="question">
        {text}
      </h1>
      <label>
        Your answer
        <textarea
          rows={8}
          maxLength={MAX_LENGTH}
          placeholder="Type here, or answer by voice"
          value={answer}
          disabled={sending || voice !== "idle"}
          onChange={(event) => {
            startAnswering();
            setAnswer(event.target.value);
          }}
        />
      </label>
      <div className="actions">
        <VoiceRecorder
          status={voice}
          onStatus={setVoice}
          stopped={phase === "time_up"}
          disabled={sending}
          onStart={() => {
            startAnswering();
            setUsedVoice(true);
          }}
          onText={addVoiceText}
        />
        <button
          className="primary"
          disabled={sending || voice !== "idle" || !answer.trim()}
          onClick={() => onAnswer(answer)}
        >
          {sending ? "Saving…" : "Submit answer"}
        </button>
        <button disabled={sending || voice !== "idle"} onClick={() => onAnswer("")}>
          Skip
        </button>
      </div>
    </section>
  );
}

function getOpener(question) {
  if (question.kind === "follow_up") return FOLLOW_UP;
  return question.position === 1 ? WELCOME : OPENERS[question.position % OPENERS.length];
}
