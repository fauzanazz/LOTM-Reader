# Book Detail Page (`/book/[book]/`)

## Overview

Landing page for one novel: cover, synopsis, "Read/Continue" and download buttons, translation (TL) picker and a searchable chapter list built from the generated chapter index. Prerendered for each book slug the crawler reaches from [`../+page.svelte`](../+page.svelte) (`lotm`, `coi`).

## Interface

- [`+page.svelte:bookConfigs`](+page.svelte) — static per-book display config keyed by slug (`lotm`, `coi`): `title`, `author`, `synopsis`, `title_accent`, `button_primary`, `button_secondary`, `cover`, `external_link`.
- [`+page.svelte:bookSlug`](+page.svelte) — `page.params.book`, defaulting to `lotm`.
- [`+page.svelte:availableTLs`](+page.svelte) / [`+page.svelte:chapters`](+page.svelte) / [`+page.svelte:filteredChapters`](+page.svelte) — TL keys and chapter entries read from [`../../../../lib/meta.json`](../../../../lib/meta.json), filtered by title/slug search and optionally reversed (`isReversed`).
- [`+page.svelte:handleReadClick`](+page.svelte) — follows the continue link when reading history exists, otherwise opens the TL selection modal (`tlSelectionModal`). State: `selectedTL` (TL picker `<select bind:value={selectedTL}>`), `searchQuery`, `isReversed`, `continueData`.
- `<svelte:head>` — `<title>` and `twitter:title` from `book.title`, `description`/`og:description`/`twitter:description` from `book.synopsis`; `og:title` is the fixed `"LOTM-Reader"`, `og:type` `website`, `twitter:card` `summary_large_image`.
- Other UI: a mobile-only synopsis preview button opening `synopsisModal`, and a "No chapters found" empty state when the filtered list is empty.
- Links produced: `../../read/{bookSlug}/{selectedTL}/{ch.slug}`, `../../read/lotm/webnovel/1`, `../../read/lotm/oldtl/1`, `../../read/coi/webnovel/1`, `../../download`, the "Continue Reading" link `../../read/{continueData.book}/{continueData.tl}/{continueData.slug}` (href falls back to `#` without history), and `book.external_link` (Webnovel.com official source, `target="_blank"`, in both TL pickers).

## Invariants

- Only slugs present in [`+page.svelte:bookConfigs`](+page.svelte) render; `book` is `undefined` for any other slug.
- TL options are exactly the keys under the book in [`../../../../lib/meta.json`](../../../../lib/meta.json); the default TL is `webnovel`.
- Reader links are relative (`../../read/...`) and rely on `trailingSlash = "always"` from [`../../../+layout.ts:trailingSlash`](../../../+layout.ts).
- `continueData` is `getLastRead()[bookSlug]` from [`../../../../lib/progress.ts`](../../../../lib/progress.ts); when it exists, `selectedTL` switches to its `tl`.

## Side Effects

- Reads `localStorage["lastRead"]` and `localStorage["readChapters"]` after mount through [`../../../../lib/progress.ts`](../../../../lib/progress.ts); read chapters get a check mark in the list.
- Opens `<dialog>` modals (`synopsisModal`, `tlSelectionModal`).

## Verification

- Run: `cd website && npm run check` (svelte-kit sync + svelte-check; no test script exists in [`../../../../../package.json:scripts`](../../../../../package.json)).
