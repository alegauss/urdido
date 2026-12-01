import { Footer, Nav } from "./components/Chrome";
import { Intro } from "./components/Intro";
import { Journey, Kinds, Pain, Trust } from "./components/Sections";
import { Start } from "./components/Start";

// The page between the design system's nav and footer is urdido's own. It is written for the
// person who decides whether a team adopts urdido, usually a product manager: the promise
// first, then (in the sections Block E adds) the proof, the pain, how it works, why it can be
// trusted, and the first build.
export function App(_props: Readonly<{ path?: string }>) {
  return (
    <>
      <Nav />
      <main>
        <Intro />
        <Pain />
        <Journey />
        <Kinds />
        <Trust />
        <Start />
      </main>
      <Footer />
    </>
  );
}
