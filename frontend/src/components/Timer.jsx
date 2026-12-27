import { useEffect, useEffectEvent, useState } from "react";

/** Counts down from `seconds`, starting at `startedAt`, and calls `onEnd` once. */
export default function Timer({ label, seconds, startedAt, onEnd }) {
  const [now, setNow] = useState(startedAt);
  const end = useEffectEvent(onEnd);
  const endsAt = startedAt + seconds * 1000;

  useEffect(() => {
    // Compares with the clock, because browsers slow down timers in tabs that are not visible.
    const timer = setInterval(() => {
      setNow(Date.now());
      if (Date.now() >= endsAt) {
        clearInterval(timer);
        end();
      }
    }, 250);
    return () => clearInterval(timer);
  }, [endsAt]);

  const left = Math.max(0, Math.ceil((endsAt - now) / 1000));
  return (
    <span className={left <= 10 ? "timer ending" : "timer"}>
      <strong role="timer">
        {Math.floor(left / 60)}:{String(left % 60).padStart(2, "0")}
      </strong>{" "}
      {label}
    </span>
  );
}
