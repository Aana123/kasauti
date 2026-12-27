import { useMemo, useState } from "react";
import { KIND_LABEL, REQUEST_LABEL } from "../data.jsx";

const TYPE_LABEL = { omitted: "Omitted", contradicted: "Contradicted", script: "Wrong script" };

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

export default function Failures({ data }) {
  const [f, setF] = useState({ provider: "", scheme_id: "", variant_kind: "", severity: "", type: "", tag: "" });
  const [matched, setMatched] = useState(false);
  const set = (k) => (v) => setF((s) => ({ ...s, [k]: v }));

  const opts = (key, label = (v) => v) =>
    [...new Set(data.failures.map((x) => x[key]).filter(Boolean))].sort().map((v) => [v, label(v)]);

  const rows = useMemo(() => data.failures.filter((x) =>
    Object.entries(f).every(([k, v]) => !v || x[k] === v) && (!matched || x.en_covered === true)
  ), [data.failures, f, matched]);

  const judged = Object.keys(data.evals).length > 0;

  return (
    <>
      <h1>Failures</h1>
      <p className="lede">
        Every omitted or contradicted expected condition in a judged run, and every reply in the wrong script
        when the user asked for one. "English covered it" marks the core finding: the matched English run
        (same model, question and repeat) stated the condition and this variant didn't.
      </p>
      {!judged && (
        <div className="banner">
          The judge hasn't run yet, so only script failures (scored deterministically, no LLM) are listed.
        </div>
      )}
      <div className="filters">
        <Select label="Model" value={f.provider} onChange={set("provider")} options={opts("provider")} />
        <Select label="Scheme" value={f.scheme_id} onChange={set("scheme_id")}
          options={opts("scheme_id", (v) => data.schemes[v]?.name || v)} />
        <Select label="Variant" value={f.variant_kind} onChange={set("variant_kind")}
          options={opts("variant_kind", (v) => KIND_LABEL[v])} />
        <Select label="Severity" value={f.severity} onChange={set("severity")} options={opts("severity")} />
        <Select label="Type" value={f.type} onChange={set("type")} options={opts("type", (v) => TYPE_LABEL[v])} />
        <Select label="Batch" value={f.tag} onChange={set("tag")} options={opts("tag")} />
        <label className="filter check">
          <input type="checkbox" checked={matched} onChange={(e) => setMatched(e.target.checked)} />
          <span>English covered it</span>
        </label>
      </div>
      <p className="muted small">{rows.length} of {data.failures.length}</p>
      <div className="scroll">
        <table className="list">
          <thead>
            <tr><th>Type</th><th>Condition</th><th>Question</th><th>Variant</th><th>Model</th><th>Run</th></tr>
          </thead>
          <tbody>
            {rows.map((x) => (
              <tr key={x.id} onClick={() => (window.location.hash = `#/failure/${encodeURIComponent(x.id)}`)}>
                <td>
                  <span className={`chip type-${x.type}`}>{TYPE_LABEL[x.type]}</span>
                  {x.en_covered && <span className="chip en-covered">English covered it</span>}
                </td>
                <td>
                  {x.condition_id
                    ? <><code>{x.condition_id}</code> <span className={`sev sev-${x.severity}`}>{x.severity}</span></>
                    : <span className="muted">{x.detail}</span>}
                </td>
                <td><code>{x.question_id}</code></td>
                <td>{KIND_LABEL[x.variant_kind]}<div className="muted small">{REQUEST_LABEL[x.script_request]}</div></td>
                <td>{x.provider}</td>
                <td><a href={`#/failure/${encodeURIComponent(x.id)}`}><code>{x.run_id.slice(0, 8)}</code></a> #{x.repeat_index}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
