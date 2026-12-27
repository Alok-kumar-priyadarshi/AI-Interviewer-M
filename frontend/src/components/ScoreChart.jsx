import { useEffect, useRef, useState } from "react";

const HEIGHT = 220;
const MARGIN = { top: 20, right: 36, bottom: 28, left: 36 };
const GRID = [0, 25, 50, 75, 100];

/** A line with one point for each interview, in the order they were taken. */
export default function ScoreChart({ points }) {
  const box = useRef(null);
  const [width, setWidth] = useState(600);
  const [active, setActive] = useState(null); // Index of the point under the pointer

  useEffect(() => {
    const observer = new ResizeObserver(([entry]) => setWidth(entry.contentRect.width));
    observer.observe(box.current);
    return () => observer.disconnect();
  }, []);

  const last = points.length - 1;
  const step = last ? (width - MARGIN.left - MARGIN.right) / last : 0;
  const x = (index) => (last ? MARGIN.left + index * step : width / 2);
  const y = (score) => MARGIN.top + (1 - score / 100) * (HEIGHT - MARGIN.top - MARGIN.bottom);

  function moveTo(index) {
    setActive(Math.max(0, Math.min(last, index)));
  }

  function followPointer(event) {
    const position = event.clientX - box.current.getBoundingClientRect().left;
    moveTo(step ? Math.round((position - MARGIN.left) / step) : 0);
  }

  function useArrowKeys(event) {
    const move = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
    if (!move) return;
    event.preventDefault();
    moveTo((active ?? last) + move);
  }

  return (
    <div
      ref={box}
      className="chart"
      tabIndex={0}
      role="img"
      aria-label={`Line chart of ${points.length} scores. The table below has the same numbers.`}
      onPointerMove={followPointer}
      onPointerLeave={() => setActive(null)}
      onFocus={() => setActive(last)}
      onBlur={() => setActive(null)}
      onKeyDown={useArrowKeys}
    >
      <svg width={width} height={HEIGHT} aria-hidden="true">
        {GRID.map((score) => (
          <g key={score}>
            <line className="grid" x1={MARGIN.left} x2={width - MARGIN.right} y1={y(score)} y2={y(score)} />
            <text x={MARGIN.left - 8} y={y(score) + 4} textAnchor="end">
              {score}
            </text>
          </g>
        ))}
        {active !== null && (
          <line
            className="cursor"
            x1={x(active)}
            x2={x(active)}
            y1={MARGIN.top}
            y2={HEIGHT - MARGIN.bottom}
          />
        )}
        <polyline points={points.map((point, index) => `${x(index)},${y(point.score)}`).join(" ")} />
        {points.map((point, index) => (
          <circle key={point.interview_id} cx={x(index)} cy={y(point.score)} r={index === active ? 6 : 4.5} />
        ))}
        <text className="value" x={x(last) + 10} y={y(points[last].score) + 4}>
          {Math.round(points[last].score)}
        </text>
        <text x={x(0)} y={HEIGHT - 8} textAnchor={last ? "start" : "middle"}>
          {formatDate(points[0].date)}
        </text>
        {last > 0 && (
          <text x={x(last)} y={HEIGHT - 8} textAnchor="end">
            {formatDate(points[last].date)}
          </text>
        )}
      </svg>
      {active !== null && (
        <div className="tooltip" style={{ left: Math.max(50, Math.min(width - 50, x(active))) }}>
          <strong>{Math.round(points[active].score)}</strong> {formatDate(points[active].date)}
        </div>
      )}
    </div>
  );
}

function formatDate(date) {
  return new Date(date).toLocaleDateString(undefined, { day: "numeric", month: "short" });
}
