# Website Source (`src/`)

## Overview

SvelteKit application source: the HTML shell, global styles and ambient types, plus the `$lib` code and route tree.

## Interface

- [`app.html`](app.html) — page shell; `data-theme="sunset"` on `<html>`, favicon `/assets/seer.webp`, `data-sveltekit-preload-data="hover"`.
- [`app.css`](app.css) — Tailwind v4 entry: imports `tailwindcss` and `littlefoot` CSS, plugins `@tailwindcss/typography` and `daisyui` (`themes: all`), body font `Alegreya`, `@font-face` rules for EB Garamond, Crimson Pro, Alegreya and Bookerly (Bookerly from `/fonts/*.woff`).
- [`app.d.ts`](app.d.ts) — empty `App` namespace and a `declare module "*.md"` ambient type (`default` component, `metadata`).
- [`lib/README.md`](lib/README.md) — `$lib`: shared state, chapter index data, reader components.
- [`routes/README.md`](routes/README.md) — route tree and layouts.

## Invariants

- [`app.css`](app.css) is imported by each root layout (`(website)`, `(reader)`) and the error page, not by [`app.html`](app.html).

## Side Effects

- None

## Verification

- Run: `cd website && npm run check` (svelte-kit sync + svelte-check; no test script exists in [`../package.json:scripts`](../package.json)).
