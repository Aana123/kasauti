// Display-only tidy-up of the markdown models put in answers: headings, **bold** and lists.
// The stored text is never changed. Every piece keeps its offset in the original string, so
// a highlight is found in the original text and then drawn on the formatted pieces.
// A line that doesn't parse cleanly (e.g. an unpaired **) is shown exactly as stored.
// Output is React elements only, never raw HTML.

const HEADING = /^(#{1,6})\s+(.*)$/;
const BULLET = /^\s*[*•-]\s+(.*)$/;
const NUMBERED = /^\s*(\d+)[.)]\s+(.*)$/;

// Split one line's content into [{text, start, bold}]; null if its ** markers don't pair up.
function inline(text, start) {
  const parts = text.split("**");
  if (parts.length % 2 === 0) return null;
  const out = [];
  let at = start;
  parts.forEach((t, i) => {
    if (t) out.push({ text: t, start: at, bold: i % 2 === 1 });
    at += t.length + 2;
  });
  return out;
}

// Draw the part of [range.start, range.end) that falls inside one piece as a <mark>.
function marked(piece, range, kind, key) {
  const end = piece.start + piece.text.length;
  const a = range ? Math.max(range.start, piece.start) : 0;
  const b = range ? Math.min(range.end, end) : 0;
  const body = a < b ? (
    <>
      {piece.text.slice(0, a - piece.start)}
      <mark className={kind}>{piece.text.slice(a - piece.start, b - piece.start)}</mark>
      {piece.text.slice(b - piece.start)}
    </>
  ) : piece.text;
  return piece.bold ? <strong key={key}>{body}</strong> : <span key={key}>{body}</span>;
}

export function Markdown({ text, quote, kind }) {
  const i = quote ? text.indexOf(quote) : -1;
  const range = i < 0 ? null : { start: i, end: i + quote.length };
  const blocks = [];
  let offset = 0;
  for (const line of text.split("\n")) {
    const start = offset;
    offset += line.length + 1;
    const m = line.match(HEADING) || line.match(NUMBERED) || line.match(BULLET);
    const type = !line.trim() ? "blank" : HEADING.test(line) ? "h" : NUMBERED.test(line) ? "ol" : BULLET.test(line) ? "ul" : "p";
    const content = type === "h" || type === "ol" ? m[2] : type === "ul" ? m[1] : line;
    const contentStart = start + line.length - content.length;
    const parsed = inline(content, contentStart);
    const raw = !parsed;
    const pieces = parsed || [{ text: line, start, bold: false }];
    const prev = blocks[blocks.length - 1];
    if (type === "blank") blocks.push({ type });
    else if (raw) blocks.push({ type: "p", lines: [pieces] });
    else if ((type === "ul" || type === "ol" || type === "p") && prev?.type === type) prev.lines.push(pieces);
    else blocks.push({ type, lines: [pieces], level: type === "h" ? m[1].length : 0, first: type === "ol" ? +m[1] : 1 });
  }
  const render = (pieces, k) => pieces.map((p, j) => marked(p, range, kind, `${k}-${j}`));
  return (
    <div className="md">
      {blocks.map((b, k) => {
        if (b.type === "blank") return null;
        if (b.type === "h") {
          const H = b.level <= 2 ? "h3" : "h4";
          return <H key={k}>{render(b.lines[0], k)}</H>;
        }
        if (b.type === "ul" || b.type === "ol") {
          const L = b.type;
          return <L key={k} start={b.type === "ol" ? b.first : undefined}>{b.lines.map((l, j) => <li key={j}>{render(l, `${k}.${j}`)}</li>)}</L>;
        }
        return <p key={k}>{b.lines.map((l, j) => <span key={j}>{j > 0 && <br />}{render(l, `${k}.${j}`)}</span>)}</p>;
      })}
    </div>
  );
}
