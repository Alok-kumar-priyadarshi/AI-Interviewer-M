import { useState } from "react";
import { Link } from "react-router";

import * as api from "../api.js";
import ScoreChart from "../components/ScoreChart.jsx";
import useLoad from "../useLoad.js";

const LEVELS = ["easy", "medium", "hard"];

export default function Progress() {
  const [level, setLevel] = useState("easy");
  const { data, error } = useLoad(`progress ${level}`, () => api.getProgress(level));

  return (
    <>
      <h1>Your progress</h1>
      <p className="muted">Only complete interviews count. Each level has its own scores.</p>
      <div className="tabs" role="group" aria-label="Level">
        {LEVELS.map((name) => (
          <button key={name} className="level" aria-pressed={name === level} onClick={() => setLevel(name)}>
            {name}
          </button>
        ))}
      </div>
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      {!data && !error && <div className="card waiting" />}
      {data?.length === 0 && (
        <p className="card">
          Finish your first {level} interview to see your score here. <Link to="/">Go to the dashboard</Link>
        </p>
      )}
      {data?.length > 0 && (
        <section className="card">
          <h2>Score of each {level} interview, from 0 to 100</h2>
          <ScoreChart points={data} />
          <table>
            <thead>
              <tr>
                <th>Date</th>
                <th>Score</th>
                <th>Details</th>
              </tr>
            </thead>
            <tbody>
              {data.toReversed().map((point) => (
                <tr key={point.interview_id}>
                  <td>{new Date(point.date).toLocaleDateString()}</td>
                  <td>{Math.round(point.score)}</td>
                  <td>
                    <Link to={`/results/${point.interview_id}`}>Result</Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}
    </>
  );
}
