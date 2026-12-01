import { docsUrl, words } from "../content";

// UR102: the five steps, numbered, for someone who will not open a terminal.
export function Journey() {
  const w = words.journey;
  return (
    <section id="how">
      <div className="wrap">
        <div className="sec-head">
          <p className="eyebrow">{w.eyebrow}</p>
          <h2>{w.title}</h2>
        </div>
        <ol className="journey-steps">
          {w.steps.map((step, i) => (
            <li key={step.title} className="journey-step">
              <span className="journey-n" aria-hidden="true">{i + 1}</span>
              <h3>{step.title}</h3>
              <p>{step.body}</p>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}

// UR103: the checks, as the mistakes they keep from going out, and the nothing-staged rule.
export function Trust() {
  const w = words.trust;
  return (
    <section id="trust">
      <div className="wrap">
        <div className="sec-head">
          <p className="eyebrow">{w.eyebrow}</p>
          <h2>{w.title}</h2>
          <p className="sec-lead">{w.lead}</p>
        </div>
        <ul className="card-grid">
          {w.items.map((item) => (
            <li key={item.title} className="card">
              <h3>{item.title}</h3>
              <p>{item.body}</p>
            </li>
          ))}
        </ul>
        <div className="staged">
          <h3>{w.staged.title}</h3>
          <p>{w.staged.body}</p>
          <a className="card-more" href={docsUrl("checks.md")} rel="noopener">
            {w.more}
          </a>
        </div>
      </div>
    </section>
  );
}

// UR102: the source kinds as use cases, each linking to how it is built.
export function Kinds() {
  const w = words.kinds;
  return (
    <section id="kinds" className="band">
      <div className="wrap">
        <div className="sec-head">
          <p className="eyebrow">{w.eyebrow}</p>
          <h2>{w.title}</h2>
        </div>
        <ul className="card-grid card-grid-4">
          {w.items.map((item) => (
            <li key={item.kind} className="card">
              <p className="card-kind">{item.kind}</p>
              <h3>{item.title}</h3>
              <p>{item.body}</p>
              <a className="card-more" href={docsUrl(`sources.md#${item.kind}`)} rel="noopener">
                {w.more}
              </a>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}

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
