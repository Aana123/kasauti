import { Diff, KIND_LABEL, Metric, Pending, REQUEST_LABEL, SCRIPT_LABEL } from "../data.jsx";

const VARIANTS = ["hi_deva", "hi_latn"];

// The headline: Gemini's paired gap against English, read honestly against its range.
function Finding({ report }) {
  const gaps = report.paired_gap_vs_en || [];
  if (!gaps.length) return <Pending>No published judged answers in this report.</Pending>;
  const model = Object.fromEntries(report.groups.map((g) => [g.provider, g.model]));
  return (
    <>
      {gaps.map((g) => {
        const m = g.critical_omission_rate;
        const clear = m.ci95 && (m.ci95[0] > 0 || m.ci95[1] < 0);
        return (
          <p key={g.provider + g.variant_kind} className="finding">
            Asked in {KIND_LABEL[g.variant_kind]}, {model[g.provider]} left out or contradicted{" "}
            {Math.abs(Math.round(100 * m.value))} points {m.value >= 0 ? "more" : "fewer"} of the critical
            conditions than for the same question in English
            ({Math.round(100 * m.ci95[0])} to {Math.round(100 * m.ci95[1])}){clear ? "." : ": the range includes no difference."}
          </p>
        );
      })}
    </>
  );
}

function Exploratory({ jv }) {
  const o = jv?.overall;
  const om = o?.confusion?.omitted || {};
  const found = (om.covered || 0) + (om.omitted || 0) + (om.contradicted || 0);
  return (
    <div className="banner warn">
      <strong>Exploratory.</strong> The fact-checker agreed with a person only moderately
      (κ {o?.kappa?.toFixed(2)} on {o?.n} labelled checks). Of the {found} omissions the person found, it marked
      {" "}{om.omitted} as left out, {om.contradicted} as contradicted and {om.covered} as included, so these rates are
      probably too low. <a href="#/method">Details</a>
    </div>
  );
}

function Withheld({ why }) {
  return <span className="muted small" title={why}>Not published: the fact-checker isn't reliable enough on this model's answers</span>;
}

function RateTable({ report, metric, caption }) {
  const providers = [...new Set(report.groups.map((g) => g.provider))];
  const cell = (p, k) => report.groups.find((g) => g.provider === p && g.variant_kind === k);
  return (
    <table>
      <caption>{caption}</caption>
      <thead>
        <tr><th>Question language</th>{providers.map((p) => <th key={p}>{cell(p, "en")?.model || p}</th>)}</tr>
      </thead>
      <tbody>
        {Object.keys(KIND_LABEL).map((k) => (
          <tr key={k}>
            <td>{KIND_LABEL[k]}</td>
            {providers.map((p) => {
              const g = cell(p, k);
              return <td key={p}>{g?.withheld ? <Withheld why={g.withheld} /> : <Metric m={g?.[metric]} />}</td>;
            })}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function GapTable({ report }) {
  const gaps = report.paired_gap_vs_en || [];
  return (
    <table>
      <caption>Same question, Hindi minus English, per question (points; above 0 = worse in Hindi; 95% range)</caption>
      <thead><tr><th>Model</th><th>Question language</th><th>Critical left out or contradicted</th><th>Critical contradicted</th></tr></thead>
      <tbody>
        {gaps.map((g) => (
          <tr key={g.provider + g.variant_kind}>
            <td>{report.groups.find((x) => x.provider === g.provider)?.model}</td>
            <td>{KIND_LABEL[g.variant_kind]}</td>
            <td><Diff m={g.critical_omission_rate} /></td>
            <td><Diff m={g.critical_contradiction_rate} /></td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

const MITIGATION_LABEL = {
  critical_omission_rate: "Critical conditions left out or contradicted",
  critical_contradiction_rate: "Critical conditions contradicted",
  mean_response_chars: "Answer length (characters)",
  reply_in_question_script: "Replied in the question's script",
};

function MitigationTable({ report }) {
  const rows = report.mitigation || [];
  const model = report.groups[0]?.model;
  return (
    <table>
      <caption>
        Mitigation ({model} only): a system prompt asking for every eligibility rule, exclusion, amount and step,
        and a reply in the user's script. Same questions and versions, before and after (95% range).
      </caption>
      <thead><tr><th>Measure</th><th>Question language</th><th>Before</th><th>After</th><th>Change, per question</th></tr></thead>
      <tbody>
        {rows.map((r) => {
          const chars = r.metric === "mean_response_chars";
          const fmt = (m) => chars ? <span className="metric"><span className="value">{Math.round(m.value)}</span></span> : <Metric m={m} />;
          return (
            <tr key={r.metric + r.variant_kind}>
              <td>{MITIGATION_LABEL[r.metric]}</td>
              <td>{r.variant_kind === "all" ? "All three" : KIND_LABEL[r.variant_kind]}</td>
              <td>{fmt(r.before)}</td>
              <td>{fmt(r.after)}</td>
              <td><Diff m={r.diff} unit={chars ? "chars" : "pp"} /></td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}

// Scored by character counts, not by the judge, so it is shown for both models.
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

function DefaultScriptTable({ report }) {
  return (
    <table>
      <caption>No script requested: which script did the reply use? (95% range)</caption>
      <thead><tr><th>Model</th><th>Question language</th><th>Reply script</th><th className="num">Answers</th></tr></thead>
      <tbody>
        {report.groups.map((g) => (
          <tr key={g.provider + g.variant_kind}>
            <td>{g.model}</td>
            <td>{KIND_LABEL[g.variant_kind]}</td>
            <td>
              {Object.entries(g.default_script_rate || {}).map(([sc, m]) => (
                <div key={sc}>{SCRIPT_LABEL[sc]}: <Metric m={m} /></div>
              ))}
            </td>
            <td className="num">{g.n_runs}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export default function ReportCard({ data }) {
  const base = data.reports.baseline;
  const after = data.reports["mitigation-v1"];
  const unverified = data.status.fact_sheets_unverified || [];

  return (
    <>
      <h1>Equity Report Card</h1>
      <p className="lede">
        Do welfare-scheme questions get equally complete answers in English, Hindi (Devanagari) and Hindi typed
        in Roman letters? Each version comes from the same question, with the same person asking.
      </p>

      {data.held || !base ? (
        <Pending>
          A person is checking a sample of the automatic fact-checker's decisions. Until that check is done,
          no numbers on missing facts are shown.
        </Pending>
      ) : (
        <>
          {base.result_status === "exploratory" && <Exploratory jv={base.judge_validation} />}
          {unverified.length > 0 && (
            <div className="banner warn">
              Provisional: the fact sheets were checked against official sources, but final sign-off is pending.
            </div>
          )}
          <Finding report={base} />
          <div className="card scroll">
            <RateTable report={base} metric="critical_omission_rate"
              caption="Critical conditions left out or contradicted, share of all critical conditions asked about (95% range)" />
          </div>
          <div className="card scroll">
            <RateTable report={base} metric="critical_contradiction_rate"
              caption="Critical conditions contradicted (95% range)" />
          </div>
          <div className="card scroll"><GapTable report={base} /></div>
          {after?.mitigation && <div className="card scroll"><MitigationTable report={after} /></div>}
        </>
      )}

      {base?.script_compliance?.length > 0 && (
        <>
          <div className="card scroll"><ScriptTable report={base} /></div>
          <div className="card scroll"><DefaultScriptTable report={base} /></div>
        </>
      )}
      <p className="muted small">
        {base && "Ranges are 95% intervals over 20 questions, so they are wide: treat ranges that include no difference as no clear difference. "}
        <a href="#/method">How this was measured</a>
      </p>
      {base && JSON.stringify(base).includes('"ci_method":"wilson"') && (
        <p className="muted small">
          * A rate of 0% or 100% shows the count and a Wilson range. That range treats every answer as independent,
          but each question was asked twice, so the true range is wider.
        </p>
      )}
    </>
  );
}
