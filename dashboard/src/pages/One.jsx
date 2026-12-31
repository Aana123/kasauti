import { useState } from "react";
import { KN, KS, Stamp, first, strip } from "../story.jsx";
import Answers from "./Answers.jsx";

const STAMP = { ok: "right", wrong: "wrong", left: "left" };

// The whole answer, with the judge's quote highlighted where it appears.
function Marked({ a, q }) {
  const t = strip(a), c = strip(q || "");
  const i = c ? t.indexOf(c) : -1;
  if (i < 0) return t;
  return <>{t.slice(0, i)}<mark>{c}</mark>{t.slice(i + c.length)}</>;
}

// Replay re-sends this stored question through the local dev server (dashboard/vite.config.js).
function useReplay(t) {
  const [state, setState] = useState(null);
  const go = async () => {
    setState({ busy: true });
    let body;
    try {
      const r = await fetch("/api/replay", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ run_id: t.id, runs_file: t.f }),
      });
      body = await r.json();
    } catch {
      return setState({ error: "Replay works only while the site runs with npm run dev." });
    }
    const key = /([A-Z_]+_API_KEY) is not set/.exec(body.error || "");
    if (key) setState({ error: `No API key found. Add a free ${key[1]} to .env, then restart npm run dev.` });
    else if (body.error || body.replay == null) setState({ error: `The call failed: ${body.error || "no answer came back"}` });
    else setState({ replay: body.replay, identical: body.identical });
  };
  return [state, go];
}

function Side({ kk, x, bad }) {
  const [replay, go] = useReplay(x);
  const v = x.v.find((v) => v.id === bad.id) || {}, hi = kk !== "en";
  const lead = strip(v.s === "left" || !v.q || v.q.length > 210 ? first(x.a) : v.q).replace(/^(?=[a-z])/, hi ? "" : "… ");
  return (
    <div className="col">
      <div className="slip">
        <p className="lang">Asked in {KN[kk]}</p>
        <p className="v" lang={hi ? "hi" : undefined}>“{lead}”</p>
        <Stamp name={STAMP[v.s] || "right"} width="30%" r={-6} />
        <p className="why">{v.s === "ok" ? "It gets this rule right." : (v.why || (v.s === "left" ? "It never mentions this rule." : ""))}</p>
        <details open>
          <summary>The whole answer</summary>
          <div className={`full ${v.s === "ok" ? "g" : ""}`} lang={hi ? "hi" : undefined}><Marked a={x.a} q={v.q} /></div>
        </details>
        <div className="filter replay">
          <button onClick={go} disabled={replay?.busy}>{replay?.busy ? "Asking again…" : "Replay"}</button>
          <small>Asks Gemini again. Needs a free API key.</small>
        </div>
        {replay?.error && <p className="replay-msg" role="alert">{replay.error}</p>}
      </div>
      {replay?.replay != null && (
        <div className="slip" aria-live="polite">
          <p className="lang">Asked again just now</p>
          <p className="why">{replay.identical ? "Word for word the same as the saved answer." : "Not the same words as the saved answer."}</p>
          <details open>
            <summary>The whole answer</summary>
            <div className="full" lang={hi ? "hi" : undefined}>{strip(replay.replay)}</div>
          </details>
        </div>
      )}
    </div>
  );
}

export default function One({ Q, id }) {
  let q, k, n;
  for (const x of Q) for (const j of KS) x.c[j].forEach((t, i) => { if (t.id === id) { q = x; k = j; n = i; } });
  if (!q) return <Answers Q={Q} />;
  const t = q.c[k][n];
  const bad = t.v.find((v) => v.s === "wrong") || t.v.find((v) => v.s === "left") || t.v[0];
  const pk = k === "en" ? "hi_deva" : "en";
  const pt = [q.c[pk][n], q.c[pk][1 - n]].find((x) => x.v.find((v) => v.id === bad.id)?.s === "ok") || q.c[pk][n];
  const L = k === "en" ? [[k, t], [pk, pt]] : [[pk, pt], [k, t]];
  return (
    <section id="one">
      <div><a className="back" href="#answers">All answers</a><h1 className="v q">“{q.t}”</h1></div>
      <div className="pair">{L.map(([kk, x]) => <Side key={x.id} kk={kk} x={x} bad={bad} />)}</div>
      <div className="rule">
        <b>The rule: {bad.rule}</b>
        <a href={bad.src} target="_blank" rel="noopener">See the official page</a>
      </div>
    </section>
  );
}
