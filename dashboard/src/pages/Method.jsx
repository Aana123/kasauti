import { Pending, pct } from "../data.jsx";

function Agreement({ name, a }) {
  return (
    <tr>
      <td>{name}</td>
      <td className="num">{a.n}</td>
      <td className="num">
        {a.kappa == null ? "–" : a.kappa.toFixed(2)}
        {a.kappa != null && a.kappa_ci95 && ` [${a.kappa_ci95[0].toFixed(2)}, ${a.kappa_ci95[1].toFixed(2)}]`}
      </td>
      <td className="num">{pct(a.accuracy)}</td>
      <td className="num">{pct(a.false_omission_rate)}</td>
    </tr>
  );
}

export default function Method({ data }) {
  const v1 = data.reports.judge_validation;
  const v2 = data.reports.judge_validation_test_v2;
  const om = v2?.overall?.confusion?.omitted || {};
  const found = (om.covered || 0) + (om.omitted || 0) + (om.contradicted || 0);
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
          isn't there (ignoring formatting), the condition counts as left out. The reply's script is counted by letters, with no model.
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
        {!v2 ? (
          <Pending>
            A person labels a sample of the fact-checker's decisions, split across both models. Results appear
            here, and on the Report Card, only after that comparison.
          </Pending>
        ) : (
          <>
            <div className="prose">
              <p>
                <strong>First version: failed (κ {v1?.overall?.kappa?.toFixed(2) ?? "0.22"}).</strong> On 30 labelled
                Gemini answers it agreed with the person only {pct(v1?.overall?.accuracy)} of the time. It graded each
                answer against the full, multi-part condition, so it had to guess what counted as stating it: it called
                5 of 9 omissions "included". And its quote check needed an exact copy of the answer, so 4 correct
                "included" calls became "left out" over formatting (bold marks, spacing). Those 30 answers were then used
                to see what went wrong, so they can't test any later version.
              </p>
              <p>
                <strong>Second version: κ {v2.overall.kappa.toFixed(2)} [{v2.overall.kappa_ci95[0].toFixed(2)},
                {" "}{v2.overall.kappa_ci95[1].toFixed(2)}].</strong> Each condition got one short checkable key point,
                the person and the fact-checker read it by the same written rules, and the quote check ignores
                formatting. It was tested on {v2.overall.n} new pairs (15 per model), labelled by one person before any
                second-version result was seen. That is a small test with a single labeller, so κ is uncertain, which is
                why its 95% range is shown. Between 0.40 and 0.60 the rule set in advance says: report the rates, as
                exploratory.
              </p>
              <p>
                <strong>It under-counts omissions.</strong> Of the {found} conditions the person marked as left out, the
                fact-checker marked {om.omitted} as left out, {om.contradicted} as contradicted and {om.covered} as
                included. Missing facts are probably more common than the Report Card shows.
              </p>
              <p>
                <strong>It may favour Gemini.</strong> The fact-checker is itself a Gemini model. It agreed more on
                Gemini's answers (κ {v2.per_target_model.gemini?.kappa?.toFixed(2)}) than on gpt-oss-120b's
                (κ {v2.per_target_model.groq?.kappa?.toFixed(2)}). The ranges overlap, so this is a warning, not
                proof. Because gpt-oss-120b's κ is below 0.40, its rates of missing and contradicted facts are not
                published; its script results, which need no fact-checker, are.
              </p>
            </div>
            <div className="scroll">
              <table>
                <caption>Second version, on the 30 test pairs</caption>
                <thead><tr><th>Answers written by</th><th className="num">Labels</th><th className="num">Cohen's κ [95% range]</th><th className="num">Agreement</th><th className="num">Wrongly “left out”</th></tr></thead>
                <tbody>
                  <Agreement name="Both models" a={v2.overall} />
                  {Object.entries(v2.per_target_model).map(([p, a]) => <Agreement key={p} name={p} a={a} />)}
                </tbody>
              </table>
            </div>
            {v1 && (
              <div className="scroll">
                <table>
                  <caption>First version, on the 30 development pairs (Gemini answers only)</caption>
                  <thead><tr><th>Answers written by</th><th className="num">Labels</th><th className="num">Cohen's κ</th><th className="num">Agreement</th><th className="num">Wrongly “left out”</th></tr></thead>
                  <tbody><Agreement name="gemini" a={v1.overall} /></tbody>
                </table>
              </div>
            )}
            <p className="muted small">
              “Wrongly left out”: the person found the condition in the answer, the fact-checker didn't. The κ range
              resamples labelled pairs as if independent; some share an answer or a question, so it is probably a
              little too narrow.
            </p>
          </>
        )}
      </section>
    </>
  );
}
