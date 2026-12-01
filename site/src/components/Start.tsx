import { useState } from "react";
import { SiteButton } from "@viglet/viglet-design-system/site";
import { docsUrl, quickstartUrl, repoUrl, skillUrl, words } from "../content";

// UR104: the page ends on a first build. One path for whoever will drive urdido, the commands
// copyable; one for the manager who hands it over. The install line follows what PyPI serves at
// build time: `pip install urdido` once released, the source until then.
export function Start() {
  const w = words.start;
  const lines = __VERSION__ ? w.build.released(__VERSION__) : w.build.fromSource;
  return (
    <section id="start" className="band">
      <div className="wrap">
        <div className="sec-head">
          <p className="eyebrow">{w.eyebrow}</p>
          <h2>{w.title}</h2>
          <p className="sec-lead">{w.lead}</p>
        </div>
        <div className="start-grid">
          <div className="card start-card">
            <h3>{w.build.title}</h3>
            <p>{w.build.body}</p>
            <Commands lines={lines} />
            <div className="start-actions">
              <SiteButton href={quickstartUrl} rel="noopener">{w.build.guide}</SiteButton>
              <SiteButton variant="ghost" href={docsUrl("specs/declaration.md")} rel="noopener">
                {w.build.reference}
              </SiteButton>
            </div>
          </div>
          <div className="card start-card">
            <h3>{w.handOver.title}</h3>
            <p>{w.handOver.body}</p>
            <div className="start-actions">
              <SiteButton href={skillUrl} rel="noopener">{w.handOver.skill}</SiteButton>
              <SiteButton variant="ghost" href={repoUrl} rel="noopener">{w.handOver.source}</SiteButton>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

function Commands({ lines }: Readonly<{ lines: readonly string[] }>) {
  const w = words.start.build;
  const [copied, setCopied] = useState(false);
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(lines.join("\n"));
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1600);
    } catch {
      // A browser that refuses the clipboard leaves the commands selectable.
    }
  };
  return (
    <div className="commands">
      <pre>
        <code>{lines.join("\n")}</code>
      </pre>
      <button type="button" className="commands-copy" onClick={copy}>
        {copied ? w.copied : w.copy}
      </button>
    </div>
  );
}
