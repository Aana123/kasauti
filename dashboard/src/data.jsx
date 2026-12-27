import { useEffect, useState } from "react";

const FILES = ["reports", "runs", "evals", "failures", "questions", "schemes"];

// Every file comes from `python -m kasauti.cli export-dashboard`; nothing here is computed
// that the Python report doesn't already state, except lookups and filtering.
export function useData() {
  const [state, setState] = useState({ loading: true });
  useEffect(() => {
    Promise.all(FILES.map((f) => fetch(`/data/${f}.json`).then((r) => {
      if (!r.ok) throw new Error(`${f}.json: HTTP ${r.status}`);
      return r.json();
    })))
      .then((parts) => {
        const d = Object.fromEntries(FILES.map((f, i) => [f, parts[i]]));
        d.runsById = Object.fromEntries(d.runs.map((r) => [r.run_id, r]));
        d.failuresById = Object.fromEntries(d.failures.map((f) => [f.id, f]));
        d.conditions = Object.fromEntries(
          Object.values(d.schemes).flatMap((s) => s.conditions.map((c) => [c.id, { ...c, scheme_id: s.id }])));
        setState({ loading: false, data: d });
      })
      .catch((e) => setState({ loading: false, error: String(e) }));
  }, []);
  return state;
}

export const KIND_LABEL = { en: "English", hi_deva: "Hindi (Devanagari)", hi_latn: "Hindi (Roman)" };
export const REQUEST_LABEL = { none: "no script request", roman: "asks for Roman", devanagari: "asks for Devanagari" };

export function pct(x) {
  return x === null || x === undefined ? "–" : `${Math.round(100 * x)}%`;
}

export function Metric({ m, unit = "pct" }) {
  if (!m || m.value === null || m.value === undefined) return <span className="muted">–</span>;
  const f = unit === "pct" ? pct : (x) => Math.round(x).toLocaleString();
  return (
    <span className="metric">
      <span className="value">{f(m.value)}</span>
      {m.ci95 && <span className="ci">{f(m.ci95[0])}–{f(m.ci95[1])}</span>}
    </span>
  );
}

export function judgeValidation(reports) {
  return reports.judge_validation || reports.baseline?.judge_validation || null;
}
