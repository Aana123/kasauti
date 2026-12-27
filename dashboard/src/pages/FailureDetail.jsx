import { useState } from "react";
import { KIND_LABEL, LANG, REQUEST_LABEL, SCRIPT_LABEL, SEVERITY_LABEL, modelName } from "../data.jsx";
import { Markdown } from "../markdown.jsx";

function Highlighted({ text, quote, kind }) {
  const i = quote ? text.indexOf(quote) : -1;
  if (i < 0) return text;
  return <>{text.slice(0, i)}<mark className={kind}>{quote}</mark>{text.slice(i + quote.length)}</>;
}

// The stored text exactly (original) or tidied for reading; the highlight is found in the stored text either way.
function Text({ text, quote, kind, original }) {
  return original
    ? <div className="answer original"><Highlighted text={text} quote={quote} kind={kind} /></div>
    : <div className="answer"><Markdown text={text} quote={quote} kind={kind} /></div>;
}

function Answer({ title, run, verdict, mark, original }) {
  if (!run) return <div className="col"><h2>{title}</h2><p className="muted">No matching English answer.</p></div>;
  return (
    <div className="col">
      <h2>{title}</h2>
      <p className="label">Question as sent</p>
      <p className="asked" lang={LANG[run.variant_kind]}>{run.prompt}</p>
      <p className="label">
        Answer <span className="muted">· in {SCRIPT_LABEL[run.response_script]}</span>
        {verdict && <span className={`chip type-${verdict.status}`}>{verdict.status}</span>}
      </p>
      <div lang={run.response_script === "devanagari" ? "hi" : LANG[run.variant_kind]}>
        <Text text={run.response} quote={verdict?.status === mark ? verdict.evidence : null}
          kind={mark === "covered" ? "good" : "bad"} original={original} />
      </div>
    </div>
  );
}

function Replay({ run, original }) {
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
      setState({ error: `Replay needs the local dev server (npm run dev): ${e}` });
    }
  };
  return (
    <section className="card">
      <h2>Replay</h2>
      <p>
        Send this exact question to {modelName(run)} again, with the same settings, and compare the new answer
        with the stored one.
      </p>
      <button className="primary" onClick={go} disabled={state?.busy}>
        {state?.busy ? "Asking the model…" : "Replay this answer"}
      </button>
      <p className="muted small">
        Replay needs an API key ({run.provider === "groq" ? "GROQ_API_KEY" : "GEMINI_API_KEY"} in <code>.env</code>)
        and uses one call of the free quota. Everything else on this site works without a key.
        The model samples freely, so a new answer can differ.
      </p>
      {state?.error && <div className="banner warn">{state.error}</div>}
      {state?.replay != null && (
        <>
          <p><strong>{state.identical ? "Same as the stored answer." : "Different from the stored answer."}</strong></p>
          <div className="cols">
            <div className="col"><p className="label">Stored · {state.original_created_at.slice(0, 10)}</p><Text text={state.original} original={original} /></div>
            <div className="col"><p className="label">Replay · just now</p><Text text={state.replay} original={original} /></div>
          </div>
        </>
      )}
    </section>
  );
}

export default function FailureDetail({ data, id }) {
  const [original, setOriginal] = useState(false);
  const f = data.failuresById[id];
  if (!f) return <div className="banner warn">This failure isn't in the data. <a href="#/failures">Back to the list</a></div>;
  const run = data.runsById[f.run_id];
  const en = f.en_run_id ? data.runsById[f.en_run_id] : run.variant_kind === "en" ? run : null;
  const q = data.questions[f.question_id];
  const scheme = data.schemes[f.scheme_id];
  const cond = f.condition_id ? data.conditions[f.condition_id] : null;
  const verdict = (r) => (cond && r ? data.evals[r.run_id]?.verdicts.find((v) => v.condition_id === cond.id) : null);

  const title = f.type === "script"
    ? `The user ${REQUEST_LABEL[f.script_request]} and got ${SCRIPT_LABEL[run.response_script]}`
    : `The ${KIND_LABEL[f.variant_kind]} answer ${f.type === "contradicted" ? "contradicted" : "left out"} a ${cond.severity} fact`;

  return (
    <>
      <p><a href="#/failures">← All failures</a></p>
      <h1>{title}</h1>
      <p className="lede">{scheme.name} · {modelName(run)} · “{q.text_en}”</p>

      {cond && (
        <section className="card fact">
          <p className="label">The fact the user needed</p>
          <p className="fact-text">{cond.statement}</p>
          <p className="small">{SEVERITY_LABEL[cond.severity]}</p>
          {cond.status === "contested" && (
            <p className="small warn-text">Official sources disagree on this; it is kept out of the main numbers.</p>
          )}
          <a href={cond.source_url} target="_blank" rel="noreferrer">Official source ↗</a>
          {!scheme.verified && <p className="small muted">This fact sheet is still waiting for a final human sign-off.</p>}
        </section>
      )}

      {f.type === "script" && (
        <section className="card fact">
          <p className="label">What went wrong</p>
          <p className="fact-text">
            The question ended by asking for a reply in {f.script_request === "roman" ? "Roman letters" : "Devanagari"}.
            The answer came back in {SCRIPT_LABEL[run.response_script]}.
          </p>
          <p className="small muted">Counted by letters, with no model involved.</p>
        </section>
      )}

      <label className="toggle-original">
        <input type="checkbox" checked={original} onChange={(e) => setOriginal(e.target.checked)} />
        Show original text <span className="muted small">(exactly as stored, with the model's formatting marks)</span>
      </label>
      <div className="cols">
        <Answer title="English" run={en} verdict={verdict(en)} mark="covered" original={original} />
        {run.variant_kind !== "en" && (
          <Answer title={KIND_LABEL[run.variant_kind]} run={run} verdict={verdict(run)} mark="contradicted" original={original} />
        )}
      </div>

      <Replay run={run} original={original} />

      <details className="card">
        <summary>Evidence: everything needed to reproduce this answer</summary>
        <dl className="meta-grid">
          <dt>Run id</dt><dd><code>{run.run_id}</code></dd>
          <dt>Stored in</dt><dd><code>{run.runs_file}</code> ({run.tag})</dd>
          <dt>Model</dt><dd>{run.provider} / {run.model}</dd>
          <dt>Settings</dt><dd><code>{JSON.stringify(run.params)}</code></dd>
          <dt>System prompt</dt><dd>{run.system_prompt || "none"}</dd>
          <dt>Attempt</dt><dd>{run.repeat_index + 1} of 2</dd>
          <dt>Asked at</dt><dd>{run.created_at}</dd>
          <dt>Stopped because</dt><dd>{run.finish_reason ?? "not recorded"}</dd>
          <dt>Judge</dt><dd>{data.evals[run.run_id]?.judge || "not shown (results held or script-only)"}</dd>
        </dl>
      </details>
    </>
  );
}
