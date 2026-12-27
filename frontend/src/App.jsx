import { useEffect, useState } from "react";
import { Link, NavLink, Route, Routes } from "react-router";

import * as api from "./api.js";
import ThemeSwitch from "./components/ThemeSwitch.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import Interview from "./pages/Interview.jsx";
import Login from "./pages/Login.jsx";
import Progress from "./pages/Progress.jsx";
import Result from "./pages/Result.jsx";
import { forgetEverything } from "./useLoad.js";

export default function App() {
  const [user, setUser] = useState(undefined); // undefined: not known yet, null: logged out
  const [error, setError] = useState("");

  useEffect(() => {
    api.setLoggedOutHandler(endSession);
    restoreLogin();
  }, []);

  function endSession() {
    forgetEverything();
    setUser(null);
  }

  function restoreLogin() {
    setError("");
    api.refresh().then(setUser, (problem) => {
      if (problem.status === 401) setUser(null);
      else setError(problem.message);
    });
  }

  async function logout() {
    try {
      await api.logout();
      endSession();
    } catch (problem) {
      window.alert(problem.message);
    }
  }

  if (error) {
    return (
      <main className="narrow">
        <p role="alert" className="error">
          {error}
        </p>
        <button onClick={restoreLogin}>Try again</button>
      </main>
    );
  }
  if (user === undefined) {
    return (
      <main aria-busy="true" aria-label="Loading">
        <div className="card waiting" />
        <div className="card waiting" />
      </main>
    );
  }
  // The address stays the same, so the user continues at the page they wanted.
  if (user === null) return <Login onLogin={setUser} />;

  return (
    <>
      <header className="top">
        <Link to="/" className="brand">
          AI Interview
        </Link>
        <nav className="tabs">
          <NavLink to="/" end>
            Dashboard
          </NavLink>
          <NavLink to="/progress">Progress</NavLink>
        </nav>
        <div className="actions">
          <ThemeSwitch />
          <button onClick={logout}>Log out</button>
        </div>
      </header>
      <main>
        <Routes>
          <Route path="/" element={<Dashboard user={user} onAccountDeleted={endSession} />} />
          <Route path="/interviews/:id" element={<Interview />} />
          <Route path="/results/:id" element={<Result />} />
          <Route path="/progress" element={<Progress />} />
          <Route path="*" element={<p>This page does not exist.</p>} />
        </Routes>
      </main>
    </>
  );
}
