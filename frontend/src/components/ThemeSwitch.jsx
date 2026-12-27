import { useEffect, useState } from "react";

import Icon from "./Icon.jsx";

const prefersDark = window.matchMedia("(prefers-color-scheme: dark)");
const saved = localStorage.getItem("theme");
if (saved) document.documentElement.dataset.theme = saved; // Before the first page is shown

/** Light or dark. Starts with the setting of the device, and remembers the choice. */
export default function ThemeSwitch() {
  const [theme, setTheme] = useState(
    () => localStorage.getItem("theme") ?? (prefersDark.matches ? "dark" : "light"),
  );
  const other = theme === "dark" ? "light" : "dark";

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
  }, [theme]);

  function change() {
    localStorage.setItem("theme", other);
    setTheme(other);
  }

  return (
    <button
      className="round"
      onClick={change}
      aria-label={`Use the ${other} view`}
      title={`Use the ${other} view`}
    >
      <Icon name={other === "dark" ? "moon" : "sun"} />
    </button>
  );
}
