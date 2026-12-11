# Website Route Group (`(website)`)

## Overview

SvelteKit route group for the marketing/navigation pages (home, book pages, donate, download). Shares one layout with a blurred background image, OpenGraph/Twitter meta tags and a back button.

## Interface

- [`+layout.svelte`](%2Blayout.svelte) — imports [`../../app.css`](../../app.css); sets `<title>` and OG/Twitter meta; renders `children`; shows a back button on every page except `/`.
- [`+layout.svelte:handleBack`](%2Blayout.svelte) — `goto("../")` when browser history exists, else `goto("/")`.
- [`+page.svelte`](%2Bpage.svelte) — home page (`/`): a 3D hover card (`imgTheFool`, `hover-3d`), the `<h1>` "Lord of the Mysteries" with the quote, "Read Now" (`/book`, with `data-sveltekit-preload-data`), "Download" (`/download`), [`../../lib/ContinueReading.svelte`](../../lib/ContinueReading.svelte) and a side rail: Donate (`/donate`), "Info" tooltip linking to `https://github.com/Bittu5134/LOTM-Reader`, contributing guide (`.../blob/main/contributing.md`), Discord (`https://discord.gg/XmzJVsyuTQ`).
- [`test.md`](test.md) — stray Markdown sample; not routed because it is not named `+page` (the extension list in [`../../../svelte.config.js:config`](../../../svelte.config.js) is irrelevant to that).
- [`book/README.md`](book/README.md) — `/book/` and `/book/[book]/`.
- [`donate/README.md`](donate/README.md) — `/donate/`.
- [`download/README.md`](download/README.md) — `/download/`.

## Invariants

- The layout forces `data-theme="sunset"` on `<html>` whenever the URL changes ([`+layout.svelte`](%2Blayout.svelte) `$effect`), overriding any reader theme.

## Side Effects

- Mutates `document.documentElement` `data-theme` attribute ([`+layout.svelte`](%2Blayout.svelte)).
- `<svelte:head>` ([`+layout.svelte`](%2Blayout.svelte)) — static `<title>`/`og:title`/`twitter:title` `"LOTM-Reader"`, `description`/`og:description`/`twitter:description` quote text, `og:type` `website`, `twitter:card` `summary_large_image`; `og:image` and `twitter:image` are hard-coded to `http://beyonder.pages.dev` + [`../../lib/assets/web-the-fool.jpg`](../../lib/assets/web-the-fool.jpg) (`?url`).
- Client-side navigation via `goto` ([`+layout.svelte:handleBack`](%2Blayout.svelte)).

## Verification

- Run: `cd website && npm run check` (svelte-kit sync + svelte-check; no test script exists in [`../../../package.json:scripts`](../../../package.json)).
