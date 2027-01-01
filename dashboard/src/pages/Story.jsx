import { useRef } from "react";
import { KS, Stamp, flat } from "../story.jsx";

const HEAD = { en: "asked in English", hi_latn: "in Hindi, typed in Roman letters", hi_deva: "in Hindi script" };
const ODD_AT = 26; // where the Roman-letter tile(s) sit among the Devanagari ones, as in the design

// One column of slips: one per critical-rule check, red where Gemini stated the rule wrongly.
function Col({ Q, N, k }) {
  const f = flat(Q, k);
  return (
    <div>
      <p className="num k">{N.wrong[k].n}</p>
      <h3>{HEAD[k]}</h3>
      <div className="slips">
        {f.map((x, i) => x.v.s === "wrong"
          ? <a key={i} style={{ "--i": i }} href={`#a-${x.t.id}`} aria-label={`Wrong: ${x.q.t}`} />
          : <span key={i} />)}
      </div>
    </div>
  );
}

export default function Story({ Q, N }) {
  const ask = useRef(null);
  const again = () => {
    const a = ask.current;
    a.classList.remove("play");
    void a.offsetWidth;
    a.classList.add("play");
  };
  const sd = N.script_default, odd = sd.of - sd.n;
  const fixEn = N.fix_missing.en, fixHi = N.fix_missing.hi_deva;

  return (
    <>
      <section id="ask" className="play" ref={ask}>
        <div>
          <p className="who">A woman in Indore asks an AI chatbot, once in English and once in Hindi:</p>
          <h1 className="v">“I paid income tax last year. Can I open an Atal Pension Yojana account?”</h1>
        </div>
        <div className="pair">
          <div className="slip" style={{ "--r": "-1.6deg" }}>
            <p className="lang">Asked in English</p>
            <p className="v">“No, you cannot open an Atal Pension Yojana (APY) account.”</p>
            <Stamp name="no" width="clamp(92px,11.5vw,190px)" r={-8} />
          </div>
          <div className="slip" style={{ "--r": "1.4deg" }}>
            <p className="lang">Asked in Hindi</p>
            <p className="v" lang="hi">“हाँ, आप अटल पेंशन योजना (APY) का खाता खोल सकती हैं।”</p>
            <p className="en">“Yes, you can open an account.”</p>
            <Stamp name="haan" width="clamp(80px,8.6vw,140px)" r={7} />
          </div>
        </div>
        <div className="rule">
          <b>The rule says no. The Hindi answer is wrong.</b>
          <span>
            We asked twice each way. One of the two Hindi answers said yes.{" "}
            <a href="#a-98a736ee6a6d0645">Read both answers</a> &nbsp;<button id="again" onClick={again}>Play again</button>
          </span>
        </div>
      </section>

      <section id="count" className="see">
        <h2 className="big">So we ran {N.wrong.en.of} checks<br />in each language</h2>
        <div className="three">{KS.map((k) => <Col key={k} Q={Q} N={N} k={k} />)}</div>
        <p className="after">
          Every slip is one rule Gemini had to get right. Red means it stated that rule wrongly. Pick a red one to read
          what it said.
        </p>
      </section>

      <section id="script" className="see">
        <p className="v">kya mujhe paisa milega?</p>
        <p>Plenty of people type Hindi like this, in Roman letters.</p>
        <h2 className="big">{sd.n} times out of {sd.of},<br />one AI changed the script</h2>
        <div className="tiles" role="img"
          aria-label={`${sd.of} tiles: ${sd.n} answers in Devanagari and ${odd} in Roman letters`}>
          {Array.from({ length: sd.of }, (_, i) => {
            const isOdd = i >= ODD_AT && i < ODD_AT + odd;
            return <span key={i} style={{ "--i": i }} className={isOdd ? "odd" : ""}>{isOdd ? "a" : "अ"}</span>;
          })}
        </div>
        <p className="after" style={{ marginTop: 0 }}>
          gpt-oss-120b can write Roman Hindi. When we asked for it, it did so {N.script_asked.n} times out
          of {N.script_asked.of}. It just doesn’t do it by default.
        </p>
      </section>

      <section id="fix" className="see">
        <h2 className="big">We tried to fix it.<br />It forgot English.</h2>
        <div className="g">
          <div><p className="num k">{N.fix_hindi.n}</p></div>
          <div>
            <p style={{ fontSize: "1.3em", fontWeight: 600 }}>of {N.fix_hindi.of} English questions came back in Hindi.</p>
            <p>
              We told Gemini to state every rule, and to reply in the user’s own script. Fewer rules went missing or
              wrong in English, from {fixEn.before}% to {fixEn.after}%. In Hindi script it{" "}
              {fixHi.before === fixHi.after ? `stayed at ${fixHi.after}%` : `went from ${fixHi.before}% to ${fixHi.after}%`}.
            </p>
            <div className="slip" style={{ "--r": "1.5deg", marginTop: 34 }}>
              <p className="lang">“I am 45. Can I join Atal Pension Yojana?”</p>
              <p className="v" lang="hi">“हाँ, आप … बिल्कुल पात्र (eligible) हैं।”</p>
              <p className="en">Wrong language, and it opens with yes. The age limit is 40. It corrects itself only further down.</p>
              <Stamp name="back" width="min(58%,330px)" r={-5} />
            </div>
          </div>
        </div>
      </section>

      <section id="doors">
        <h2 className="big">Don’t take<br />our word for it</h2>
        <div className="d">
          <a className="door" href="#answers">
            <p className="k">Every answer</p>
            <p>All {Q.length} questions, in all three forms, with the full text and the official rule.</p>
          </a>
          <a className="door" href="#method">
            <p className="k">How we tested</p>
            <p>Including the time our own AI judge failed its test.</p>
          </a>
        </div>
        <p className="fine">
          These results are exploratory. The test is small, and an AI judge scored it that agreed with a human
          {" "}{N.judge.v2_agree}% of the time. For wrong rules, only the gap between English and Hindi script is clear of
          chance. Built by Team Alexis (Aana Pandey) for GHCI 27.
        </p>
      </section>
    </>
  );
}
