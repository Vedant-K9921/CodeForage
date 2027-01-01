// Coloured diff. `lines` is [{ text, kind }] where kind is
// add | del | hunk | meta | ctx (the CSS classes already exist in index.css).
export default function DiffView({ lines }) {
  return (
    <pre className="diff">
      {lines.map((l, i) => (
        <span key={i} className={l.kind}>{l.text || ' '}</span>
      ))}
    </pre>
  );
}
