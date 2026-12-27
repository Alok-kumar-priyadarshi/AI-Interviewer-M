// Reads texts aloud with the voice of the Speech service.

import { textToVoice } from "./api.js";

const prepared = new Map(); // Text to a promise of its audio address
const MAX_PREPARED = 30;
const LONGEST_WAIT = 8000;
// One or more sentences of at least 60 characters. A long text can start before its end is ready.
const PARTS = /.{60,}?[.?!](?=\s|$)|.+$/gs;

/** Creates the voice in advance, so that it can start without waiting. */
export function prepareVoice(text) {
  split(text).forEach(prepare);
}

function prepare(text) {
  if (!prepared.has(text)) {
    const audio = textToVoice(text).then((blob) => URL.createObjectURL(blob));
    audio.catch(() => prepared.delete(text)); // The next try asks again
    prepared.set(text, audio);
    if (prepared.size > MAX_PREPARED) forget(prepared.keys().next().value);
  }
  return prepared.get(text);
}

/** Reads the texts one after the other, then calls `onDone`. Returns a function that stops it. */
export function readAloud(texts, { onSpeaking, onDone }) {
  const player = new Audio();
  let isActive = true;
  const parts = texts.flatMap(split);
  parts.forEach(prepare);

  async function read() {
    for (const text of parts) {
      if (!isActive) return;
      try {
        await play(player, await withTimeLimit(prepare(text)), () => isActive && onSpeaking());
      } catch {
        // The voice of the browser is better than silence.
        if (isActive) await playWithBrowser(text, onSpeaking);
      }
    }
    if (isActive) onDone();
  }

  read();
  return () => {
    isActive = false;
    player.pause();
    window.speechSynthesis?.cancel();
  };
}

function split(text) {
  return (text.match(PARTS) ?? []).map((part) => part.trim()).filter(Boolean);
}

function play(player, address, onStart) {
  return new Promise((resolve, reject) => {
    player.onplaying = onStart;
    player.onended = resolve;
    player.onerror = reject;
    player.src = address;
    player.play().catch(reject);
  });
}

function playWithBrowser(text, onStart) {
  return new Promise((resolve) => {
    if (!window.speechSynthesis) return resolve();
    const speech = new SpeechSynthesisUtterance(text);
    speech.lang = "en-US";
    speech.onstart = onStart;
    speech.onend = resolve;
    speech.onerror = resolve;
    window.speechSynthesis.speak(speech);
    setTimeout(resolve, 5000 + text.length * 100); // Some browsers never say when they are done
  });
}

function withTimeLimit(promise) {
  return Promise.race([
    promise,
    new Promise((_, reject) => setTimeout(() => reject(new Error("Too slow")), LONGEST_WAIT)),
  ]);
}

function forget(text) {
  prepared.get(text).then(URL.revokeObjectURL, () => {});
  prepared.delete(text);
}
