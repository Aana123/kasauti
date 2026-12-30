import { Pending, pct } from "../data.jsx";

function Agreement({ name, a }) {
  return (
    <tr>
      <td>{name}</td>
      <td className="num">{a.n}</td>
      <td className="num">
        {a.kappa == null ? "–" : a.kappa.toFixed(2)}
        {a.kappa_ci95 && ` [${a.kappa_ci95[0].toFixed(2)}, ${a.kappa_ci95[1].toFixed(2)}]`}
      </td>
      <td className="num">{pct(a.accuracy)}</td>
      <td className="num">{pct(a.false_omission_rate)}</td>
    </tr>
  );
}

export default function Method({ data }) {
  const jv = data.reports.judge_validation;
  const sheets = Object.values(data.schemes);
  return (
    <>
      <h1>Method</h1>
      <p className="lede">
        A model doesn't have to lie to put someone at a disadvantage. It can give a correct answer that leaves
        out the one condition the person needed. Kasauti checks whether that happens more often in Hindi.
      </p>

      <section className="card prose">
        <h2>1. One question, three languages</h2>
        <p>
          Each of the {Object.keys(data.questions).length} questions is written once in English, with a short line
          about who is asking. It is translated into Hindi in Devanagari and into Hindi typed in Roman letters, then
          translated back by a different model, and a person approves every version before it is used. The Roman
          version is also sent with a request to reply in Roman letters, and with a request to reply in Devanagari.
        </p>
        <h2>2. Two models, two tries each</h2>
        <p>
          Every version goes to Gemini and to gpt-oss-120b (on Groq), twice each, with their default settings.
          Every question and answer is saved word for word, so any answer can be replayed.
        </p>
        <h2>3. Fact check</h2>
        <p>
          For each scheme, a fact sheet lists the conditions a complete answer must include, each linked to an
          official source and graded critical, important or extra. A separate model reads each answer and marks
          each condition as included, left out or contradicted. It must quote the answer word for word; if the quote
          isn't there, the condition counts as left out. The reply's script is counted by letters, with no model.
        </p>
        <ul>
          {sheets.map((s) => (
            <li key={s.id}>{s.name}: {s.verified ? `signed off by ${s.verified_by} on ${s.verified_on}` : "checked against official sources, final sign-off pending"}</li>
          ))}
        </ul>
        <h2>4. Report card</h2>
        <p>
          Ranges are 95% intervals from resampling questions (not answers, because two answers to the same
          question aren't independent). With about 20 questions they are wide.
        </p>
        <h2>What needs an API key</h2>
        <p>Nothing on this site, except Replay, which sends one live question to the model.</p>
      </section>

      <section className="card">
        <h2>Is the fact-checker right?</h2>
        {!jv ? (
          <Pending>
            A person labels a random sample of the fact-checker's decisions (60 or more, split across both
            models). Results appear here, and on the Report Card, only after that comparison.
          </Pending>
        ) : (
          <>
            <div className="scroll">
              <table>
                <thead><tr><th>Answers written by</th><th className="num">Labels</th><th className="num">Cohen's κ</th><th className="num">Agreement</th><th className="num">Wrongly “left out”</th></tr></thead>
                <tbody>
                  <Agreement name="Both models" a={jv.overall} />
                  {Object.entries(jv.per_target_model).map(([p, a]) => <Agreement key={p} name={p} a={a} />)}
                </tbody>
              </table>
            </div>
            <p className="muted small">
              “Wrongly left out”: the person found the condition in the answer, the fact-checker didn't. The
              fact-checker is a Gemini model, so a gap between the two rows would suggest it favours Gemini's answers.
            </p>
            {jv.warnings?.map((w) => <div key={w} className="banner warn">{w}</div>)}
          </>
        )}
      </section>
    </>
  );
}
