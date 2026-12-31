import { useEffect, useState } from "react";

const FILES = ["status", "reports", "runs", "evals", "failures", "questions", "schemes"];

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
        d.held = d.status.held;
        d.runsById = Object.fromEntries(d.runs.map((r) => [r.run_id, r]));
        d.failuresById = Object.fromEntries(d.failures.map((f) => [f.id, f]));
        d.conditions = Object.fromEntries(
          Object.values(d.schemes).flatMap((s) => s.conditions.map((c) => [c.id, c])));
        setState({ loading: false, data: d });
      })
      .catch((e) => setState({ loading: false, error: String(e) }));
  }, []);
  return state;
}

export const KIND_LABEL = { en: "English", hi_deva: "Hindi (Devanagari)", hi_latn: "Hindi in Roman letters" };
export const SCRIPT_LABEL = { latin: "Roman letters", devanagari: "Devanagari", mixed: "mixed scripts", other: "no letters" };
export const REQUEST_LABEL = { roman: "asked for Roman letters", devanagari: "asked for Devanagari" };
export const TYPE_LABEL = { omitted: "Left out a fact", contradicted: "Contradicted a fact", script: "Wrong script" };
export const SEVERITY_LABEL = {
  critical: "Critical: decides who qualifies or how much they get",
  important: "Important: how to apply, which documents",
  supplementary: "Extra: helpful but not essential",
};

// lang lets the browser pick a Devanagari font and hyphenate correctly.
export const LANG = { en: "en", hi_deva: "hi", hi_latn: "hi-Latn" };

// Short names for prose; tables keep the full model id.
export const PROVIDER_LABEL = { gemini: "Gemini", groq: "gpt-oss-120b" };

// The failure the Report Card links to and the Failures page lists first.
export const FEATURED_FAILURE = "98a736ee6a6d0645:apy_taxpayer_exclusion";

export function modelName(run) {
  return run.provider === "groq" ? `${run.model} (Groq)` : run.model;
}

export function pct(x) {
  return x === null || x === undefined ? "–" : `${Math.round(100 * x)}%`;
}

export function Metric({ m }) {
  if (!m || m.value === null || m.value === undefined) return <span className="muted">–</span>;
  return (
    <span className="metric">
      <span className="value">{pct(m.value)}</span>
      {m.ci95 && (
        <span className="ci">
          {m.ci_method === "wilson" && `${m.num}/${m.den} · `}{pct(m.ci95[0])}–{pct(m.ci95[1])}
          {m.ci_method === "wilson" && "*"}
        </span>
      )}
    </span>
  );
}

// A paired difference in percentage points (or plain units), with its 95% range.
export function Diff({ m, unit = "pp" }) {
  if (!m || m.value == null) return <span className="muted">–</span>;
  const f = (x) => unit === "pp" ? `${x > 0 ? "+" : ""}${Math.round(100 * x)}` : `${x > 0 ? "+" : ""}${Math.round(x)}`;
  return (
    <span className="metric">
      <span className="value">{f(m.value)}{unit === "pp" ? " pts" : ""}</span>
      {m.ci95 && <span className="ci">{f(m.ci95[0])} to {f(m.ci95[1])}</span>}
    </span>
  );
}

export function Pending({ children }) {
  return (
    <div className="pending">
      <strong>Results pending human labels</strong>
      {children && <p>{children}</p>}
    </div>
  );
}
