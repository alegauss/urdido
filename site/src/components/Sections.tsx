import { words } from "../content";

// UR101: the pain a product team lives with, each row answered by what changes with urdido.
export function Pain() {
  const w = words.pain;
  return (
    <section id="problem" className="band">
      <div className="wrap">
        <div className="sec-head">
          <p className="eyebrow">{w.eyebrow}</p>
          <h2>{w.title}</h2>
          <p className="sec-lead">{w.lead}</p>
        </div>
        <div className="pain" role="table" aria-label={w.title}>
          <div className="pain-row pain-head" role="row">
            <span role="columnheader">{w.before}</span>
            <span role="columnheader">{w.after}</span>
          </div>
          {w.rows.map((row) => (
            <div key={row.pain} className="pain-row" role="row">
              <p className="pain-before" role="cell">{row.pain}</p>
              <p className="pain-after" role="cell">{row.answer}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
