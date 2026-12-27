import { useEffect, useEffectEvent, useState } from "react";

// What was loaded before is shown at once, while the newest data loads behind it.
const cache = new Map();

export const recall = (key) => cache.get(key);
export const remember = (key, data) => cache.set(key, data);
/** For data that has changed, so that the old state is not shown again. */
export const forget = (start) =>
  [...cache.keys()].forEach((key) => key.startsWith(start) && cache.delete(key));
/** For when another person could use the browser next. */
export const forgetEverything = () => cache.clear();

/** Loads data when a page opens, and again when `key` changes or `reload` is called. */
export default function useLoad(key, load) {
  const [result, setResult] = useState({});
  const [version, setVersion] = useState(0);
  const start = useEffectEvent(load);

  useEffect(() => {
    let current = true;
    start().then(
      (data) => {
        if (!current) return;
        remember(key, data);
        setResult({ key, data });
      },
      (error) => current && setResult({ key, data: recall(key), error: error.message }),
    );
    return () => {
      current = false;
    };
  }, [key, version]);

  // Data of another key must never be shown.
  const { data, error } = result.key === key ? result : { data: recall(key) };
  return {
    data,
    error,
    reload: () => setVersion((number) => number + 1),
    /** Shows a change at once, before the server has confirmed it. */
    change: (newData) => {
      remember(key, newData);
      setResult({ key, data: newData });
    },
  };
}
