import { useState } from "react";
import { KIND_LABEL, REQUEST_LABEL } from "../data.jsx";

function Highlighted({ text, quote, kind }) {
  const i = quote ? text.indexOf(quote) : -1;
  if (i < 0) return <div className="answer">{text}</div>;
  return (
    <div className="answer">
      {text.slice(0, i)}
      <mark className={kind}>{quote}</mark>
      {text.slice(i + quote.length)}
    </div>
  );
}

function verdictFor(data, runId, conditionId) {
  return data.evals[runId]?.verdicts.find((v) => v.condition_id === conditionId) || null;
}

function Verdict({ v }) {
  if (!v) return <span className="muted small">not judged</span>;
  return (
    <span className="small">
      <span className={`chip type-${v.status}`}>{v.status}</span>
      {v.flag && <span className="chip warn-chip" title="The judge's quote wasn't in the response, so it was downgraded">{v.flag}</span>}
      {v.reason && <span className="muted"> {v.reason}</span>}
    </span>
  );
}

function RunColumn({ title, run, verdict, highlight }) {
  if (!run) return <div className="col"><h3>{title}</h3><p className="muted">No matched run.</p></div>;
  return (
    <div className="col">
      <h3>{title} <span className="muted small">{KIND_LABEL[run.variant_kind]} · {REQUEST_LABEL[run.script_request]}</span></h3>
      <div className="prompt"><span className="label">Prompt</span>{run.prompt}</div>
      {verdict !== undefined && <div className="verdict-line"><Verdict v={verdict} /></div>}
      <Highlighted text={run.response} quote={highlight?.quote} kind={highlight?.kind} />
      <div className="muted small meta">
        reply script {run.response_script} · {run.response.length.toLocaleString()} chars · finish {run.finish_reason ?? "not recorded"}
      </div>
    </div>
  );
}

function Replay({ run }) {
  const [state, setState] = useState(null);
  const go = async () => {
    setState({ busy: true });
    try {
      const r = await fetch("/api/replay", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ run_id: run.run_id, runs_file: run.runs_file }),
      });
      setState(await r.json());
    } catch (e) {
      setState({ error: `Replay needs the dev server (npm run dev): ${e}` });
    }
  };
  return (
    <section className="card">
      <div className="replay-head">
        <h2>Replay</h2>
        <button className="primary" onClick={go} disabled={state?.busy}>
          {state?.busy ? "Calling the model…" : `Replay this run on ${run.provider}`}
        </button>
      </div>
      <p className="muted small">
        Sends the stored prompt again with the same model ({run.model}), params and system prompt.
        Uses one call of the free quota. Sampling is the provider default, so the reply can differ.
      </p>
      {state?.error && <div className="banner warn">{state.error}</div>}
      {state?.replay != null && (
        <>
          <p className="small">{state.identical ? "Identical to the stored reply." : "Differs from the stored reply."}</p>
          <div className="cols">
            <div className="col"><h3>Stored <span className="muted small">{state.original_created_at}</span></h3><div className="answer">{state.original}</div></div>
            <div className="col"><h3>Replay <span className="muted small">{state.latency_ms} ms</span></h3><div className="answer">{state.replay}</div></div>
          </div>
        </>
      )}
    </section>
  );
}

export default function FailureDetail({ data, id }) {
  const f = data.failuresById[id];
  if (!f) return <div className="banner warn">Failure {id} not found. <a href="#/failures">Back to the list</a></div>;
  const run = data.runsById[f.run_id];
  const en = f.en_run_id ? data.runsById[f.en_run_id] : null;
  const q = data.questions[f.question_id];
  const scheme = data.schemes[f.scheme_id];
  const cond = f.condition_id ? data.conditions[f.condition_id] : null;
  const enVerdict = en && cond ? verdictFor(data, en.run_id, cond.id) : undefined;
  const runVerdict = cond ? verdictFor(data, run.run_id, cond.id) : undefined;

  return (
    <>
      <p><a href="#/failures">← Failures</a></p>
      <h1>
        {f.type === "script" ? "Reply in the wrong script" : <>{f.type === "contradicted" ? "Contradicted" : "Left out"}: <code>{f.condition_id}</code></>}
      </h1>
      <p className="lede">{q.text_en} <span className="muted">({q.persona_context})</span></p>

      {cond && (
        <section className="card fact">
          <div className="fact-head">
            <span className={`sev sev-${cond.severity}`}>{cond.severity}</span>
            <span className="muted small">{scheme.name}</span>
            {!scheme.verified && <span className="chip warn-chip">fact sheet not yet verified</span>}
            {cond.status !== "confirmed" && <span className="chip warn-chip">{cond.status}</span>}
          </div>
          <p>{cond.statement}</p>
          {cond.conflicting_sources?.length > 0 && (
            <ul className="small muted">
              {cond.conflicting_sources.map((s) => <li key={s}>{s}</li>)}
            </ul>
          )}
          <a href={cond.source_url} target="_blank" rel="noreferrer">Official source: {cond.source_url}</a>
        </section>
      )}
      {f.type === "script" && <div className="banner">{f.detail}</div>}

      <div className="cols">
        <RunColumn title="English" run={en || (run.variant_kind === "en" ? run : null)} verdict={enVerdict}
          highlight={enVerdict?.status === "covered" ? { quote: enVerdict.evidence, kind: "good" } : null} />
        {run.variant_kind !== "en" && (
          <RunColumn title="This variant" run={run} verdict={runVerdict}
            highlight={runVerdict?.status === "contradicted" ? { quote: runVerdict.evidence, kind: "bad" } : null} />
        )}
      </div>

      <section className="card">
        <h2>Run metadata</h2>
        <dl className="meta-grid">
          <dt>run_id</dt><dd><code>{run.run_id}</code></dd>
          <dt>batch</dt><dd>{run.tag} · <code>{run.runs_file}</code></dd>
          <dt>model</dt><dd>{run.provider} / {run.model}</dd>
          <dt>params</dt><dd><code>{JSON.stringify(run.params)}</code></dd>
          <dt>system prompt</dt><dd>{run.system_prompt || <span className="muted">none</span>}</dd>
          <dt>repeat</dt><dd>#{run.repeat_index}</dd>
          <dt>created</dt><dd>{run.created_at} · {run.latency_ms} ms</dd>
          <dt>judge</dt><dd>{data.evals[run.run_id]?.judge || <span className="muted">not judged</span>}</dd>
        </dl>
      </section>

      <Replay run={run} />
    </>
  );
}
