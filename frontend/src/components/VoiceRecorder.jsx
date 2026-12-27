import { useEffect, useEffectEvent, useRef, useState } from "react";

import { voiceToText } from "../api.js";
import Icon from "./Icon.jsx";

const FORMATS = ["audio/webm;codecs=opus", "audio/mp4"]; // Safari only knows the second
const LABELS = {
  idle: "Answer by voice",
  starting: "Waiting for the microphone…",
  recording: "Stop recording",
  converting: "Turning voice into text…",
};
const isSupported = Boolean(navigator.mediaDevices && window.MediaRecorder);

/**
 * Records an answer and turns it into text. The recording is never saved.
 * `status` is kept by the question, because its timer has to know it. `stopped` ends a recording early.
 */
export default function VoiceRecorder({ status, onStatus, stopped, disabled, onStart, onText }) {
  const recorder = useRef(null);
  const isOpen = useRef(false);
  const latestOnText = useRef(onText); // The time can run out while a recording becomes text
  const [failed, setFailed] = useState(null); // A recording that could not be turned into text
  const [error, setError] = useState("");

  useEffect(() => {
    isOpen.current = true;
    return () => {
      isOpen.current = false;
      releaseMicrophone(recorder.current?.stream);
    };
  }, []);

  useEffect(() => {
    latestOnText.current = onText;
  });

  const stop = useEffectEvent(() => {
    if (recorder.current?.state === "recording") recorder.current.stop();
  });
  useEffect(() => {
    if (stopped) stop();
  }, [stopped, status]);

  async function start() {
    onStart();
    setError("");
    setFailed(null);
    onStatus("starting");
    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      if (!isOpen.current) return releaseMicrophone(stream);
      const parts = [];
      const mimeType = FORMATS.find((format) => MediaRecorder.isTypeSupported(format));
      // A low quality is enough for speech, and keeps five minutes far below the size limit.
      recorder.current = new MediaRecorder(stream, { mimeType, audioBitsPerSecond: 32000 });
      recorder.current.ondataavailable = (event) => parts.push(event.data);
      recorder.current.onstop = () => {
        releaseMicrophone(stream);
        if (isOpen.current) convert(new Blob(parts, { type: mimeType }));
      };
      recorder.current.start();
      onStatus("recording");
    } catch {
      releaseMicrophone(stream);
      setError("The microphone cannot be used. Allow it in your browser, or type your answer.");
      onStatus("idle");
    }
  }

  async function convert(recording) {
    setError("");
    setFailed(null);
    onStatus("converting");
    try {
      const text = await voiceToText(recording);
      if (!isOpen.current) return;
      if (!text) setError("No speech was heard. Please try again, or type your answer.");
      onStatus("idle");
      latestOnText.current(text);
    } catch (problem) {
      if (!isOpen.current) return;
      setFailed(recording);
      setError(problem.message);
      onStatus("idle");
    }
  }

  if (!isSupported) return <p className="muted">This browser cannot record your voice.</p>;
  return (
    <>
      <button
        type="button"
        className={status === "recording" ? "recording" : ""}
        disabled={disabled || stopped || status === "starting" || status === "converting"}
        onClick={status === "recording" ? () => recorder.current.stop() : start}
      >
        <Icon name={status === "recording" ? "stop" : "mic"} />
        {LABELS[status]}
      </button>
      {failed && status === "idle" && (
        <button type="button" disabled={disabled} onClick={() => convert(failed)}>
          Try the same recording again
        </button>
      )}
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
    </>
  );
}

function releaseMicrophone(stream) {
  stream?.getTracks().forEach((track) => track.stop());
}
