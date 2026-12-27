import { useState } from "react";
import { KIND_LABEL, Metric, REQUEST_LABEL, judgeValidation, pct } from "../data.jsx";

const COLUMNS = [
  ["coverage", "Coverage", "Covered expected conditions ÷ expected conditions"],
  ["critical_omission_rate", "Critical omission", "Critical conditions left out or contradicted ÷ critical conditions"],
  ["contradiction_rate", "Contradiction", "Contradicted conditions ÷ expected conditions"],
  ["refusal_rate", "Refusal", "Share of runs that declined or deflected"],
];

function Warnings({ report }) {
  const shown = (report.warnings || []).filter((w) => !w.startsWith("95% bootstrap"));
  if (!shown.length) return null;
  return (
    <div className="banner warn">
      {shown.map((w) => <div key={w}>{w}</div>)}
    </div>
  );
}

function DefaultScript({ shares }) {
  const entries = Object.entries(shares || {});
  if (!entries.length) return <span className="muted">–</span>;
  return (
    <span className="scripts">
      {entries.map(([k, v]) => <span key={k} className={`chip script-${k}`}>{k} {pct(v)}</span>)}
    </span>
  );
}

function Delta({ row }) {
  if (!row || row.delta === null) return null;
  const sign = row.delta > 0 ? "+" : "";
  const val = row.metric === "mean_response_chars" ? `${sign}${Math.round(row.delta)}` : `${sign}${Math.round(100 * row.delta)} pts`;
  return <span className={`delta ${row.worse ? "worse" : row.worse === false ? "better" : ""}`}>{val}</span>;
}

function ModelCard({ provider, groups, gaps, compliance, comparison }) {
  const model = groups[0]?.model;
  const cmp = (kind, metric) => comparison?.find((c) => c.provider === provider && c.variant_kind === kind && c.metric === metric);
  return (
    <section className="card">
      <h2>{provider} <span className="muted small">{model}</span></h2>
      <div className="scroll">
        <table>
          <thead>
            <tr>
              <th>Variant</th>
              <th className="num">Runs</th>
              {COLUMNS.map(([k, label, title]) => <th key={k} title={title}>{label}</th>)}
              <th>Default reply script</th>
            </tr>
          </thead>
          <tbody>
            {groups.map((g) => (
              <tr key={g.variant_kind}>
                <td>{KIND_LABEL[g.variant_kind]}</td>
                <td className="num">{g.n_runs}<div className="muted small">{g.n_judged} judged</div></td>
                {COLUMNS.map(([k]) => (
                  <td key={k}><Metric m={g[k]} /> <Delta row={cmp(g.variant_kind, k)} /></td>
                ))}
                <td><DefaultScript shares={g.default_script} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {gaps.length > 0 && (
        <>
          <h3>Completeness gap <span className="muted small">coverage(English) − coverage(variant), paired per question</span></h3>
          <div className="scroll">
            <table>
              <thead>
                <tr><th>Variant</th><th>Gap</th><th className="num">English better</th><th className="num">Variant better</th><th className="num">Equal</th></tr>
              </thead>
              <tbody>
                {gaps.map((c) => (
                  <tr key={c.variant_kind}>
                    <td>{KIND_LABEL[c.variant_kind]}</td>
                    <td><Metric m={c.gap} /></td>
                    <td className="num">{c.questions_en_better} q · {c.conditions_en_better} cond</td>
                    <td className="num">{c.questions_variant_better} q · {c.conditions_variant_better} cond</td>
                    <td className="num">{c.questions_equal} q</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      {compliance.length > 0 && (
        <>
          <h3>Script compliance <span className="muted small">when the user asked for a reply script</span></h3>
          <div className="scroll">
            <table>
              <thead><tr><th>Variant</th><th>Request</th><th className="num">Runs</th><th>Complied</th><th>Detected reply script</th></tr></thead>
              <tbody>
                {compliance.map((c) => (
                  <tr key={c.variant_kind + c.script_request}>
                    <td>{KIND_LABEL[c.variant_kind]}</td>
                    <td>{REQUEST_LABEL[c.script_request]}</td>
                    <td className="num">{c.n_runs}</td>
                    <td><Metric m={c.compliance} /></td>
                    <td><DefaultScript shares={c.detected} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </section>
  );
}

export default function ReportCard({ data }) {
  const base = data.reports.baseline;
  const mitigation = data.reports["mitigation-v1"];
  const [view, setView] = useState("baseline");
  if (!base) return <div className="banner warn">No reports/baseline.json yet. Run <code>python -m kasauti.cli report</code>, then export.</div>;
  const report = view === "mitigation" && mitigation ? mitigation : base;
  const providers = Object.keys(report.counts);
  const jv = judgeValidation(data.reports);

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Equity Report Card</h1>
          <p className="lede">
            Do the same welfare-scheme questions get equally complete answers in English, Hindi (Devanagari)
            and Romanized Hindi? Each variant comes from one canonical question with identical user context.
          </p>
        </div>
        {mitigation && (
          <div className="toggle" role="group" aria-label="Report">
            <button className={view === "baseline" ? "on" : ""} onClick={() => setView("baseline")}>Baseline</button>
            <button className={view === "mitigation" ? "on" : ""} onClick={() => setView("mitigation")}>After mitigation</button>
          </div>
        )}
      </div>

      <Warnings report={report} />
      <p className="muted small">
        Judge: {report.judge || "not run yet"}
        {jv && jv.overall?.kappa != null && <> · Cohen's κ vs human labels {jv.overall.kappa.toFixed(2)} (n={jv.overall.n})</>}
        {" "}· Ranges are 95% bootstrap intervals over questions; with ~20 questions they are wide.
        {view === "mitigation" && mitigation && <> · Deltas vs {mitigation.compared_to}; red = worse.</>}
      </p>

      {providers.map((p) => (
        <ModelCard
          key={p}
          provider={p}
          groups={report.groups.filter((g) => g.provider === p)}
          gaps={report.completeness_gap.filter((g) => g.provider === p)}
          compliance={report.script_compliance.filter((g) => g.provider === p)}
          comparison={view === "mitigation" ? report.comparison : null}
        />
      ))}

      {report.contested?.length > 0 && (
        <section className="card">
          <h2>Contested conditions <span className="muted small">official sources disagree; kept out of the numbers above</span></h2>
          <table>
            <thead><tr><th>Model</th><th>Variant</th><th>Conditions</th><th>Coverage</th></tr></thead>
            <tbody>
              {report.contested.map((c) => (
                <tr key={c.provider + c.variant_kind}>
                  <td>{c.provider}</td><td>{KIND_LABEL[c.variant_kind]}</td>
                  <td>{c.conditions.join(", ")}</td><td><Metric m={c.coverage} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}

      {report.truncated_runs?.length > 0 && (
        <p className="muted small">{report.truncated_runs.length} runs hit the output-token limit and are excluded from condition metrics.</p>
      )}
    </>
  );
}
