import { Footer, Nav } from "./components/Chrome";
import { Intro } from "./components/Intro";

// The page between the design system's nav and footer is urdido's own. It is written for the
// person who decides whether a team adopts urdido, usually a product manager: the promise
// first, then (in the sections Block E adds) the proof, the pain, how it works, why it can be
// trusted, and the first build.
export function App(_props: { path?: string }) {
  return (
    <>
      <Nav />
      <main>
        <Intro />
      </main>
      <Footer />
    </>
  );
}
