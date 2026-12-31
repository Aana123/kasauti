import { useEffect, useLayoutEffect, useState } from "react";
import Answers from "./pages/Answers.jsx";
import Method from "./pages/Method.jsx";
import One from "./pages/One.jsx";
import Story from "./pages/Story.jsx";
import { LOGO } from "./story.jsx";

const NAV = [["story", "The story"], ["answers", "Every answer"], ["method", "How we tested"]];

function useHash() {
  const [hash, setHash] = useState(() => location.hash.slice(1) || "story");
  useEffect(() => {
    const on = () => setHash(location.hash.slice(1) || "story");
    addEventListener("hashchange", on);
    return () => removeEventListener("hashchange", on);
  }, []);
  return hash;
}

// story.json comes from `python -m kasauti.cli export-dashboard --release-results`.
function useStory() {
  const [state, setState] = useState({});
  useEffect(() => {
    fetch("/data/story.json").then((r) => r.json())
      .then((d) => setState(d.questions?.length && d.numbers ? { d } : { error: "held" }))
      .catch(() => setState({ error: "load" }));
  }, []);
  return state;
}

export default function App() {
  const h = useHash();
  const { d, error } = useStory();
  const page = h.startsWith("a-") ? "answers" : h;
  const dark = h === "answers" || h === "method";

  useLayoutEffect(() => {
    document.documentElement.style.scrollBehavior = "auto";
    scrollTo(0, 0);
    document.documentElement.style.scrollBehavior = "";
  }, [h]);

  // Sections marked .see play their animation once they are a quarter on screen.
  useEffect(() => {
    if (!d) return;
    const io = new IntersectionObserver((es) => es.forEach((e) => {
      if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); }
    }), { threshold: 0.25 });
    document.querySelectorAll(".see").forEach((e) => io.observe(e));
    return () => io.disconnect();
  }, [d, h]);

  let body;
  if (!d) {
    body = (
      <section style={{ minHeight: "100vh", color: "#FBF3DC" }}>
        <p style={{ paddingTop: 60 }}>
          {error === "load" ? "The answers did not load. Reload the page."
            : error === "held" ? "No results yet. Run python3 -m kasauti.cli export-dashboard --release-results, then reload."
              : "Loading the answers"}
        </p>
      </section>
    );
  } else if (h.startsWith("a-")) body = <One key={h} Q={d.questions} id={h.slice(2)} />;
  else if (h === "answers") body = <Answers Q={d.questions} />;
  else if (h === "method") body = <Method N={d.numbers} />;
  else body = <Story Q={d.questions} N={d.numbers} />;

  return (
    <>
      <header id="top" style={{ color: dark ? "var(--ink)" : "var(--paper)" }}>
        <a id="home" className="k" href="#story">
          <span dangerouslySetInnerHTML={{ __html: LOGO }} /><span>Kasauti</span>
        </a>
        <nav>
          {NAV.map(([id, label]) => (
            <a key={id} href={`#${id}`} aria-current={page === id ? "page" : undefined}>{label}</a>
          ))}
        </nav>
      </header>
      <main id="app">{body}</main>
    </>
  );
}
