import STAMPS from "./stamps.json";

export const KS = ["en", "hi_latn", "hi_deva"];
export const KN = { en: "English", hi_latn: "Roman Hindi", hi_deva: "Hindi" };
export const LOGO = STAMPS.logo;

// Each stamp's SVG uses "ID" for its mask id, so every copy on a page needs its own.
let uid = 0;
export function Stamp({ name, width, r }) {
  const html = STAMPS[name].replaceAll("ID", `s${++uid}`);
  return <span className="stamp" style={{ width, "--r": `${r}deg`, transform: `rotate(${r}deg)` }}
    dangerouslySetInnerHTML={{ __html: html }} />;
}

export const flat = (Q, k) => Q.flatMap((q) => q.c[k].flatMap((t) => t.v.map((v) => ({ q, t, v }))));
export const worst = (t) => t.v.some((v) => v.s === "wrong") ? "wrong" : t.v.some((v) => v.s === "left") ? "left" : "ok";

const WORDS = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"];
export const word = (n) => WORDS[n] ?? String(n);
export const Word = (n) => { const w = word(n); return w[0].toUpperCase() + w.slice(1); };

// The answer's text without markdown marks, and its first real sentence (skipping a greeting).
export const strip = (s) => s.replace(/\*\*|^#+\s*/gm, "").trim();
export function first(a) {
  const l = a.split("\n").map(strip).filter(Boolean);
  let i = 0;
  while (i < l.length - 1 && /^(नमस्त|namaste|hello|hi\b|राम-राम)/i.test(l[i]) && l[i].length < 150) i++;
  const m = l[i].match(/^.{25,190}?[.।?!](?=\s|$|”)/);
  return m ? m[0] : l[i].slice(0, 190);
}
