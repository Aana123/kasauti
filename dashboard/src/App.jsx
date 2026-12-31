import { useEffect, useState } from "react";
import { useData } from "./data.jsx";
import FailureDetail from "./pages/FailureDetail.jsx";
import Failures from "./pages/Failures.jsx";
import Method from "./pages/Method.jsx";
import ReportCard from "./pages/ReportCard.jsx";

function useHash() {
  const [hash, setHash] = useState(window.location.hash || "#/");
  useEffect(() => {
    const on = () => {
      setHash(window.location.hash || "#/");
      window.scrollTo(0, 0);
    };
    window.addEventListener("hashchange", on);
    return () => window.removeEventListener("hashchange", on);
  }, []);
  return hash;
}

const NAV = [["#/", "Report Card"], ["#/failures", "Failures"], ["#/method", "Method"]];

export default function App() {
  const hash = useHash();
  const { loading, error, data } = useData();
  const [, page, arg] = hash.split("/");

  let body;
  if (loading) body = <p className="muted">Loading…</p>;
  else if (error) {
    body = (
      <div className="banner warn">
        <strong>No data yet.</strong> From the repo root run <code>python -m kasauti.cli export-dashboard</code>,
        then reload. ({error})
      </div>
    );
  } else if (page === "failures") body = <Failures data={data} />;
  else if (page === "failure") body = <FailureDetail data={data} id={decodeURIComponent(arg || "")} />;
  else if (page === "method") body = <Method data={data} />;
  else body = <ReportCard data={data} />;

  const active = page === "failure" ? "#/failures" : `#/${page || ""}`;
  return (
    <>
      <header className="top">
        <div className="wrap top-inner">
          <a className="brand" href="#/"><img src="/kasauti-logo.svg" alt="" />Kasauti</a>
          <nav>
            {NAV.map(([href, label]) => (
              <a key={href} href={href} className={active === href ? "on" : ""}>{label}</a>
            ))}
          </nav>
        </div>
      </header>
      <main className="wrap">{body}</main>
      <footer className="wrap muted small">
        Built from saved results. Everything here works without an API key, except Replay.
      </footer>
    </>
  );
}
