import { SiteButton } from "@viglet/viglet-design-system/site";
import { quickstartUrl, repoUrl, words } from "../content";

// The first word: what urdido promises a product team, and the two ways in.
export function Intro() {
  const w = words.intro;
  return (
    <section id="top" className="intro">
      <div className="wrap">
        <p className="eyebrow">{w.eyebrow}</p>
        <h1>{w.title}</h1>
        <p className="intro-lead">{w.lead}</p>
        <div className="intro-actions">
          <SiteButton href={quickstartUrl} rel="noopener">{w.start}</SiteButton>
          <SiteButton variant="ghost" href={repoUrl} rel="noopener">{w.source}</SiteButton>
        </div>
      </div>
    </section>
  );
}
