import { useState } from "react";
import { KN, KS, worst } from "../story.jsx";

const SAYS = { wrong: "a rule stated wrongly", left: "a rule left out", ok: "all critical rules right" };
const SHORT = { en: "Eng", hi_latn: "Roman", hi_deva: "हिंदी" };
const WEIGHT = { wrong: 10, left: 1, ok: 0 };

export default function Answers({ Q }) {
  const [only, setOnly] = useState(false);
  const bad = (q) => KS.reduce((n, k) => n + q.c[k].reduce((m, t) => m + WEIGHT[worst(t)], 0), 0);
  const rows = [...Q].sort((a, b) => bad(b) - bad(a))
    .filter((q) => !only || KS.some((k) => q.c[k].some((t) => worst(t) === "wrong")));
  const answers = Q.reduce((n, q) => n + KS.reduce((m, k) => m + q.c[k].length, 0), 0);

  return (
    <section id="answers">
      <h1 className="big">{Q.length} questions,<br />{answers} answers</h1>
      <p style={{ marginTop: 18, maxWidth: "52ch" }}>
        Everyday questions we wrote about five welfare schemes. Gemini answered each one twice in every form. The
        worst are at the top. Pick any slip to read it.
      </p>
      <p className="key">
        <span><i className="ok" />All critical rules right</span>
        <span><i className="left" />A rule was left out</span>
        <span><i className="wrong" />A rule was wrong</span>
      </p>
      <div className="filter">
        <button aria-pressed={!only} onClick={() => setOnly(false)}>All {Q.length} questions</button>
        <button aria-pressed={only} onClick={() => setOnly(true)}>Only ones with a wrong answer</button>
      </div>
      <div className="hd"><span /><span>English</span><span>Roman Hindi</span><span>Hindi script</span></div>
      {rows.map((q) => (
        <div className="row" key={q.id}>
          <div><p className="v">{q.t}</p><small>{q.scheme}</small></div>
          {KS.map((k) => (
            <div className="try" data-l={SHORT[k]} key={k}>
              {q.c[k].map((t, i) => (
                <a key={t.id} className={worst(t)} href={`#a-${t.id}`}
                  aria-label={`${KN[k]}, try ${i + 1}: ${SAYS[worst(t)]}`} />
              ))}
            </div>
          ))}
        </div>
      ))}
      <p className="fine">
        Scored by our AI judge, which sometimes misses a gap. gpt-oss-120b isn’t shown here because the judge wasn’t
        reliable enough on its answers.
      </p>
    </section>
  );
}
