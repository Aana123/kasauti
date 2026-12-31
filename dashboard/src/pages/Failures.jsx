import { useMemo, useState } from "react";
import { FEATURED_FAILURE, KIND_LABEL, Pending, REQUEST_LABEL, SCRIPT_LABEL, TYPE_LABEL, modelName } from "../data.jsx";

function Select({ label, value, onChange, options }) {
  return (
    <label className="filter">
      <span>{label}</span>
      <select value={value} onChange={(e) => onChange(e.target.value)}>
        <option value="">All</option>
        {options.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
      </select>
    </label>
  );
}

// The featured failure first, then baseline before mitigation; otherwise the export's order.
const rank = (x) => (x.id === FEATURED_FAILURE ? 0 : x.tag === "baseline" ? 1 : 2);

export default function Failures({ data }) {
  const [f, setF] = useState({ provider: "", variant_kind: "", type: "" });
  const set = (k) => (v) => setF((s) => ({ ...s, [k]: v }));
  const opts = (key, label) =>
    [...new Set(data.failures.map((x) => x[key]))].sort().map((v) => [v, label(v)]);
  const rows = useMemo(
    () => data.failures.filter((x) => Object.entries(f).every(([k, v]) => !v || x[k] === v))
      .sort((a, b) => rank(a) - rank(b)),
    [data.failures, f]);

  return (
    <>
      <h1>Failures</h1>
      <p className="lede">
        Each item is one answer that left out or contradicted a fact the user needed, or replied in a
        different script from the one the user asked for. Open one to compare it with the English answer.
      </p>
      {data.held && (
        <Pending>
          For now only wrong-script replies are listed. They are counted by letters, with no fact-checker.
        </Pending>
      )}
      {!data.held && data.status.withheld?.length > 0 && (
        <div className="banner">
          Missing and contradicted facts are listed for Gemini only. For gpt-oss-120b the fact-checker agreed with
          a person too rarely (κ 0.37), so only its wrong-script replies are listed.
        </div>
      )}
      <div className="filters">
        <Select label="Which model" value={f.provider} onChange={set("provider")}
          options={opts("provider", (v) => modelName(data.failures.find((x) => x.provider === v)))} />
        <Select label="Language of the question" value={f.variant_kind} onChange={set("variant_kind")}
          options={opts("variant_kind", (v) => KIND_LABEL[v])} />
        <Select label="What went wrong" value={f.type} onChange={set("type")}
          options={opts("type", (v) => TYPE_LABEL[v])} />
      </div>
      <p className="muted small">Showing {rows.length} of {data.failures.length}</p>
      {rows.length > 0 && <ul className="items">
        {rows.map((x) => {
          const run = data.runsById[x.run_id];
          const cond = x.condition_id && data.conditions[x.condition_id];
          return (
            <li key={x.id} className={x.id === FEATURED_FAILURE ? "featured" : ""}>
              <a href={`#/failure/${encodeURIComponent(x.id)}`}>
                <span className="item-chips">
                  <span className={`chip type-${x.type}`}>{TYPE_LABEL[x.type]}</span>
                  {x.en_covered && <span className="chip">English answer had it</span>}
                  {x.tag !== "baseline" && <span className="chip">After the fix</span>}
                </span>
                <span className="item-title">{data.questions[x.question_id].text_en}</span>
                <span className="muted small">
                  {KIND_LABEL[x.variant_kind]} · {modelName(run)}
                  {x.type === "script" && ` · ${REQUEST_LABEL[x.script_request]}, got ${SCRIPT_LABEL[run.response_script]}`}
                </span>
                {cond && <span className="small">{cond.statement}</span>}
              </a>
            </li>
          );
        })}
      </ul>}
    </>
  );
}
