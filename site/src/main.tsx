import { StrictMode } from "react";
import { hydrateRoot } from "react-dom/client";
import { App } from "./App";
import { BASE } from "./content";
import "./index.css";

const root = document.getElementById("root");
if (!root) {
  throw new Error("#root is missing from index.html");
}

// The prerender wrote the markup; the client hydrates it in place, as the route it was served.
const path = `/${window.location.pathname.slice(BASE.length)}`.replace(/\/?$/, "/").replace(/^\/+$/, "/");
hydrateRoot(
  root,
  <StrictMode>
    <App path={path} />
  </StrictMode>,
);
