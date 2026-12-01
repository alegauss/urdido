import { BASE, repoUrl, words } from "./content";

// The route table the design system's prerender reads.
export const SITE_ORIGIN = "https://alegauss.com";

// Absolute, because a platform fetching the social card is not on this origin.
export const OG_IMAGE = `${SITE_ORIGIN}${BASE}og.png`;

export const ROUTES = [
  { path: "/", title: words.meta.title, description: words.meta.description },
  // UR105: the privacy policy.
  { path: words.policy.path, title: words.policy.title, description: words.policy.description },
];

/** UR105: the page's schema.org description of urdido. The author is the Person the alegauss.com
 *  hub declares, by its @id, so search engines tie the pages together, as modelado's does. */
export function jsonLd() {
  return {
    "@context": "https://schema.org",
    "@type": "SoftwareApplication",
    name: "urdido",
    description: words.meta.description,
    url: canonicalUrl("/"),
    image: OG_IMAGE,
    applicationCategory: "MultimediaApplication",
    operatingSystem: "Windows, macOS, Linux (Python 3.12 or newer)",
    isAccessibleForFree: true,
    offers: { "@type": "Offer", price: "0", priceCurrency: "USD" },
    downloadUrl: repoUrl,
    sameAs: [repoUrl],
    author: { "@type": "Person", "@id": `${SITE_ORIGIN}/#person`, name: "Alexandre Oliveira", url: "https://github.com/alegauss" },
  };
}

/** The canonical and og:url for a route, carrying the base. */
export function canonicalUrl(path: string): string {
  const rel = path === "/" ? "" : `${path.replace(/^\/|\/$/g, "")}/`;
  return `${SITE_ORIGIN}${BASE}${rel}`;
}

/** Where a route's HTML is written, relative to dist/: "" for the root. */
export function outputDir(path: string): string {
  return path === "/" ? "" : path.replace(/^\/|\/$/g, "");
}
