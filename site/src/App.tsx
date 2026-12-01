import { Footer, Nav } from "./components/Chrome";
import { Intro } from "./components/Intro";
import { PrivacyPolicy } from "./components/Policy";
import { Journey, Kinds, Pain, Trust } from "./components/Sections";
import { Start } from "./components/Start";
import { words } from "./content";

// The page between the design system's nav and footer is urdido's own. It is written for the
// person who decides whether a team adopts urdido, usually a product manager: the promise first,
// then the pain, how it works, what it makes, why it can be trusted, and the first build. A
// second route, the privacy policy (UR105), is chosen by path: the prerender renders each
// route's path and the client hydrates the one it was served.
export function App({ path = "/" }: Readonly<{ path?: string }>) {
  return (
    <>
      <Nav />
      <main>{path === words.policy.path ? <PrivacyPolicy /> : <Home />}</main>
      <Footer />
    </>
  );
}

function Home() {
  return (
    <>
      <Intro />
      <Pain />
      <Journey />
      <Kinds />
      <Trust />
      <Start />
    </>
  );
}
