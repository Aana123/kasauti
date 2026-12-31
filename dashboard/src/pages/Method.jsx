import { Stamp, Word, word } from "../story.jsx";

const RESULTS_URL = "https://github.com/Aana123/kasauti/blob/main/docs/RESULTS.md";

export default function Method({ N }) {
  const D = N.design, J = N.judge, R = N.rules;
  return (
    <>
      <section id="method">
        <h1 className="big">How we tested</h1>
        <div className="eq">
          <div><p className="k">{D.questions}</p><p>everyday questions about five welfare schemes</p></div><span className="x">×</span>
          <div><p className="k">{D.forms}</p><p>ways of asking, from English to typed Hindi</p></div><span className="x">×</span>
          <div><p className="k">{D.tries}</p><p>tries, because AI answers change</p></div><span className="x">×</span>
          <div><p className="k">{D.models}</p><p>AI models, Gemini and gpt-oss</p></div><span className="x">=</span>
          <div className="t"><p className="k">{D.answers}</p><p>answers, all saved word for word</p></div>
        </div>
      </section>

      <section id="rules">
        <h2 className="big">Then we needed<br />the real rules</h2>
        <div className="g">
          <p className="num k">{R.scored}</p>
          <div style={{ maxWidth: "44ch" }}>
            <p style={{ fontSize: "1.25em", fontWeight: 600 }}>
              rules from official government pages, each one checked and signed off by a person.
            </p>
            <p style={{ marginTop: 14 }}>
              {Word(R.unsettled)} more couldn’t be settled. In {word(R.contested)} of them, official sources disagree
              with each other, so we don’t score them.
            </p>
          </div>
        </div>
      </section>

      <section id="judge" className="see">
        <h2 className="big">We tested our<br />own judge too</h2>
        <div className="pair" style={{ marginTop: 56 }}>
          <div className="slip" style={{ "--r": "-1.2deg" }}>
            <p className="lang">AI judge, first attempt</p>
            <p className="k">{J.v1_agree}%</p>
            <p>agreement with a human. We threw its results out.</p>
            <Stamp name="failed" width="42%" r={-7} />
          </div>
          <div className="slip" style={{ "--r": "1.2deg" }}>
            <p className="lang">AI judge, second attempt</p>
            <p className="k">{J.v2_agree}%</p>
            <p>agreement, on {J.v2_n} new answers a human had already marked.</p>
            <Stamp name="passed" width="42%" r={6} />
          </div>
        </div>
        <p className="after">
          We wrote down the pass mark before the test. The second judge only passed as “exploratory”
          (kappa {J.kappa.toFixed(2)}), so that’s how we label our results.
        </p>
      </section>

      <section id="limits">
        <h2 className="big">What we can’t say</h2>
        <ul>
          <li><b>It’s a small test</b>{D.questions} questions, {word(D.models)} models and one human marker.</li>
          <li><b>We may be undercounting</b>Of {J.human_omitted} missing rules a human found, our judge let {J.judge_covered} through.</li>
          <li><b>The judge could be biased</b>It is a Gemini model, and it was weaker on gpt-oss. We don’t publish those scores.</li>
          <li><b>We don’t rank models</b>This shows where answers go wrong, not which AI is best.</li>
        </ul>
        <p className="after"><a href={RESULTS_URL}>Every number, with its range</a></p>
      </section>
    </>
  );
}
