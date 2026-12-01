/// <reference types="vite/client" />

// UR104: read at build time by vite.config.ts: the version PyPI serves, or null before the first
// release (or offline), when the page installs from the source.
declare const __VERSION__: string | null;
