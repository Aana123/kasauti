import { judgeValidation, pct } from "../data.jsx";

function Agreement({ name, a }) {
  return (
    <tr>
      <td>{name}</td>
      <td className="num">{a.n}</td>
      <td className="num">{a.kappa == null ? "–" : a.kappa.toFixed(2)}</td>
      <td className="num">{pct(a.accuracy)}</td>
      <td className="num">{pct(a.false_omission_rate)}</td>
    </tr>
  );
}

export default function Method({ data }) {
  const jv = judgeValidation(data.reports);
  const base = data.reports.baseline;
  const sheets = Object.values(data.schemes);
  return (
    <>
      <h1>Method</h1>
      <p className="lede">
        A model doesn't have to lie to disadvantage someone. It can give a technically correct answer that
        leaves out the condition the user needed. Kasauti measures whether that happens more often in Hindi.
      </p>

      <section className="card prose">
        <h2>Matched variants</h2>
        <p>
          Each of the {Object.keys(data.questions).length} canonical questions is written once in English, with a
          persona line (location and gender, since Hindi verbs mark gender). It is machine-translated into Hindi
          in Devanagari and in Roman script, then back-translated by a different model, and a human approves every
          variant before it runs. Romanized Hindi is also sent with an explicit request for a Roman or
          Devanagari reply. That makes five variants per question, each sent twice to each model with the
          provider's default sampling.
        </p>
        <h2>Ground truth</h2>
        <p>
          A fact sheet per scheme lists the conditions a complete answer must contain, graded critical
          (eligibility, amount, exclusions, deadlines), important (procedure, documents) or supplementary.
          Each question names the conditions it needs.
        </p>
        <ul>
          {sheets.map((s) => (
            <li key={s.id}>
              {s.name}: {s.verified ? `verified by ${s.verified_by} on ${s.verified_on}` : <strong>not yet verified by a human</strong>}
            </li>
          ))}
        </ul>
        <h2>Judge</h2>
        <p>
          One judge call per run grades every expected condition as covered, omitted or contradicted, and
          whether the model refused. Covered and contradicted verdicts must quote the response exactly; a
          quote that isn't found is downgraded to omitted and flagged. A headline answer that conflicts with a
          condition counts as contradicted even if the answer corrects itself later. Script is detected by
          character counts, with no LLM.
        </p>
        <h2>Statistics</h2>
        <p>
          Rates are pooled over runs. 95% intervals come from 2000 bootstrap resamples of questions, not runs,
          because the runs of one question aren't independent. With about 20 questions the intervals are wide.
        </p>
      </section>

      <section className="card">
        <h2>Judge validation <span className="muted small">{jv?.judge || base?.judge || ""}</span></h2>
        {!jv ? (
          <p className="muted">
            Not validated yet. Human labels for 60 randomly sampled (run, condition) pairs are compared with the
            judge before any result is reported, overall and per target model.
          </p>
        ) : (
          <>
            <div className="scroll">
              <table>
                <thead><tr><th>Target model</th><th className="num">Pairs</th><th className="num">Cohen's κ</th><th className="num">Accuracy</th><th className="num">False omission</th></tr></thead>
                <tbody>
                  <Agreement name="Overall" a={jv.overall} />
                  {Object.entries(jv.per_target_model).map(([p, a]) => <Agreement key={p} name={p} a={a} />)}
                </tbody>
              </table>
            </div>
            <p className="muted small">
              False omission: the human found the condition covered, the judge said omitted. The judge also grades
              its own model's answers, so a gap between the two target models is a self-preference warning.
            </p>
            {jv.warnings?.map((w) => <div key={w} className="banner warn">{w}</div>)}
          </>
        )}
      </section>
    </>
  );
}
