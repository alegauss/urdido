import { SiteButton } from "@viglet/viglet-design-system/site";
import { asset, repoUrl, shortUrl, startUrl, words } from "../content";
import { declared, facts, said, short } from "../hero";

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
          <SiteButton href={startUrl}>{w.start}</SiteButton>
          <SiteButton variant="ghost" href={repoUrl} rel="noopener">{w.source}</SiteButton>
        </div>
        <Showcase />
      </div>
    </section>
  );
}

// UR100: the file on the left, the video urdido built from it on the right, and what the build
// measured under them, so the claim is something to watch rather than to believe.
function Showcase() {
  const w = words.intro.showcase;
  return (
    <div className="showcase">
      <figure className="showcase-file">
        <figcaption>{w.file}</figcaption>
        <pre>{declared()}</pre>
        <figcaption>{w.says}</figcaption>
        <ul className="showcase-said">
          {said.map((line) => <li key={line}>{line}</li>)}
        </ul>
      </figure>
      <p className="showcase-becomes" aria-hidden="true">
        <span>{w.becomes}</span>
      </p>
      <figure className="showcase-video">
        <video
          src={short.video}
          poster={short.poster}
          aria-label={w.label}
          muted
          autoPlay
          loop
          playsInline
          controls
          preload="metadata"
        >
          <track kind="captions" src={asset("hero/urdido-short.en.vtt")} srcLang="en" label="English" default />
        </video>
        <figcaption>{w.video}</figcaption>
        <ul className="showcase-facts">
          {w.facts(facts.seconds, facts.takes, facts.languages).map((fact) => (
            <li key={fact.label}><b>{fact.value}</b> {fact.label}</li>
          ))}
        </ul>
        <a className="showcase-source" href={shortUrl} rel="noopener">{w.source}</a>
      </figure>
    </div>
  );
}
