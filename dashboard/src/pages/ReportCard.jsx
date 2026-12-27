import { useState } from "react";
import { KIND_LABEL, Metric, Pending, REQUEST_LABEL } from "../data.jsx";

// The main finding: the model × language with the largest rise in critical omissions over English.
function Finding({ report }) {
  const byKey = Object.fromEntries(report.groups.map((g) => [`${g.provider}:${g.variant_kind}`, g]));
  let worst = null;
  for (const g of report.groups) {
    const en = byKey[`${g.provider}:en`];
    const a = g.critical_omission_rate?.value, b = en?.critical_omission_rate?.value;
    if (g.variant_kind === "en" || a == null || b == null) continue;
    if (!worst || a - b > worst.diff) worst = { g, en, diff: a - b };
  }
  if (!worst) return <Pending>No judged answers in this report yet.</Pending>;
  const { g, en } = worst;
  const p = (m) => `${Math.round(100 * m.value)}%`;
  return (
    <p className="finding">
      For the same questions, {g.model} left out a critical condition in {p(g.critical_omission_rate)} of
      answers in {KIND_LABEL[g.variant_kind]}, against {p(en.critical_omission_rate)} in English.
    </p>
  );
}

function OmissionTable({ report }) {
  const providers = [...new Set(report.groups.map((g) => g.provider))];
  const cell = (p, k) => report.groups.find((g) => g.provider === p && g.variant_kind === k);
  return (
    <table>
      <caption>Answers that left out a critical condition (95% range)</caption>
      <thead>
        <tr><th>Question language</th>{providers.map((p) => <th key={p}>{cell(p, "en")?.model || p}</th>)}</tr>
      </thead>
      <tbody>
        {Object.keys(KIND_LABEL).map((k) => (
          <tr key={k}>
            <td>{KIND_LABEL[k]}</td>
            {providers.map((p) => <td key={p}><Metric m={cell(p, k)?.critical_omission_rate} /></td>)}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

// Scored by character counts, not by the judge, so it can be shown while results are held.
function ScriptTable({ report }) {
  const model = Object.fromEntries(report.groups.map((g) => [g.provider, g.model]));
  return (
    <table>
      <caption>Hindi in Roman letters, with a request for the reply's script: did the reply use it? (95% range)</caption>
      <thead><tr><th>Model</th><th>User</th><th>Replied as asked</th><th className="num">Answers</th></tr></thead>
      <tbody>
        {report.script_compliance.filter((c) => c.variant_kind === "hi_latn").map((c) => (
          <tr key={c.provider + c.script_request}>
            <td>{model[c.provider] || c.provider}</td>
            <td>{REQUEST_LABEL[c.script_request]}</td>
            <td><Metric m={c.compliance} /></td>
            <td className="num">{c.n_runs}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export default function ReportCard({ data }) {
  const base = data.reports.baseline;
  const after = data.reports["mitigation-v1"];
  const [view, setView] = useState("baseline");
  const report = view === "after" && after ? after : base;

  return (
    <>
      <h1>Equity Report Card</h1>
      <p className="lede">
        Do welfare-scheme questions get equally complete answers in English, Hindi (Devanagari) and Hindi typed
        in Roman letters? Each version comes from the same question, with the same person asking.
      </p>

      {data.held || !report ? (
        <Pending>
          A person is checking a sample of the automatic fact-checker's decisions. Until that check is done,
          no numbers on missing facts are shown.
        </Pending>
      ) : (
        <>
          <Finding report={report} />
          {after && (
            <div className="toggle" role="group" aria-label="Which run">
              <button className={view === "baseline" ? "on" : ""} onClick={() => setView("baseline")}>Before</button>
              <button className={view === "after" ? "on" : ""} onClick={() => setView("after")}>After mitigation</button>
            </div>
          )}
          <div className="card scroll"><OmissionTable report={report} /></div>
        </>
      )}

      {report?.script_compliance?.length > 0 && (
        <div className="card scroll"><ScriptTable report={report} /></div>
      )}
      <p className="muted small">
        {report && "Ranges are 95% intervals over about 20 questions, so they are wide: treat overlapping ranges as no clear difference. "}
        <a href="#/method">How this was measured</a>
      </p>
      {report && JSON.stringify(report).includes('"ci_method":"wilson"') && (
        <p className="muted small">
          * A rate of 0% or 100% shows the count and a Wilson range. That range treats every answer as independent,
          but each question was asked twice, so the true range is wider.
        </p>
      )}
    </>
  );
}
