# Reader Components

## Overview

UI pieces used by the chapter reader: the navbar with its modals, a rotating info banner, and the Svelte template that [`../../../../scripts/build_web.py`](../../../../scripts/build_web.py) fills to produce every chapter page.

## Interface

- [`Navbar.svelte`](Navbar.svelte) — props `prefs` (the layout's `UserPreferences`), `bookSlug`, `bookData` (meta.json), bindable `navState` (`searchQuery`, `selectedTL`), optional `onglossary` (shows the Glossary button and the "Highlight Glossary Names" setting). Renders the toolbar (or a floating menu button when `navbarVisible` is false) and three `<dialog>`s: contents (read chapters get a check mark from [`../progress.ts:getReadChapters`](../progress.ts), re-read on each `openTOC`), settings, contribute/edit.
- [`Glossary.svelte`](Glossary.svelte) — props `glossary` (from [`../glossary.ts:loadGlossary`](../glossary.ts)), `bookSlug`, `tl`, `chapter`; exported `open(id?)`. List view: entries whose first mention is at or before `chapter`, newest mention first, with search and type filter. Detail view, from data up to `chapter` only: the newest character image (`entry.images`) whose `chapter` is at or before `chapter`, a "last seen … chapters ago" line, the first and the last earlier mention with snippets from [`../glossary.ts:loadSnippets`](../glossary.ts), the 3 earlier chapters with the most mentions (by `counts`, with titles from [`../meta.json`](../meta.json)), and the wiki summary inside a closed "may contain spoilers" `<details>` with a CC BY-SA link.
  - [`Navbar.svelte:openTOC`](Navbar.svelte), [`Navbar.svelte:openSettings`](Navbar.svelte), [`Navbar.svelte:openEdit`](Navbar.svelte) — exported methods called by the reader layout's keyboard handler; `openTOC` also scrolls the active (`.btn-primary`) chapter of the contents modal into view.
  - [`Navbar.svelte:chapterList`](Navbar.svelte) — chapters of `navState.selectedTL` filtered by title/slug.
  - [`Navbar.svelte:PRIORITY_THEMES`](Navbar.svelte), [`Navbar.svelte:ALL_THEMES`](Navbar.svelte), [`Navbar.svelte:BOOK_FONTS`](Navbar.svelte), [`Navbar.svelte:SYSTEM_FONTS`](Navbar.svelte) — options for the settings modal.
- [`InfoBanner.svelte`](InfoBanner.svelte) — no props; picks one banner per URL change (`ratioyt`, `donate`, `discord`, `orv`, `download`, `github`, `keybinds`, `formatting`, `none` — weight 0, renders only a `<br>`).
  - [`InfoBanner.svelte:BANNERS`](InfoBanner.svelte) / [`InfoBanner.svelte:getWeightedBanner`](InfoBanner.svelte) — weighted random selection.
  - [`InfoBanner.svelte:getRatioYTUrl`](InfoBanner.svelte) — Firefox/Chrome store link by user agent, defaulting to `https://ratioyt.bittu.dev/` for other browsers.
  - Also renders a "Chat Rules & Formatting" `<dialog>` (`rulesModal`), opened from the formatting banner's "Read Rules" button.
- [`template.svelte`](template.svelte) — chapter page skeleton with placeholders `// [IMG_IMPORT]`, `// [METADATA]` (replaced with `let ch_meta = {...}`) and `<!-- [DATA] -->` (replaced with pandoc HTML); assigns `readerState.ch_meta = ch_meta` and links `reader.css`.

## Invariants

- [`template.svelte`](template.svelte) imports `../../../../reader.css?url`, which only resolves from the generated location `routes/(reader)/read/<book>/<tl>/<slug>/+page.svelte`.
- The three placeholder strings must stay byte-identical to the ones replaced in [`../../../../scripts/build_web.py:convert_chapter`](../../../../scripts/build_web.py).
- On mobile user agents the `ratioyt` and `keybinds` banners are never shown ([`InfoBanner.svelte`](InfoBanner.svelte) `$effect`).
- The edit link targets `chapters/{book}/{tl}/{slug padded to 4 digits}.md` on GitHub `main`.

## Side Effects

- [`Navbar.svelte`](Navbar.svelte) mutates `prefs.config` (persisted to `localStorage` by the layout), calls `prefs.reset()`, and toggles the Fullscreen API ([`Navbar.svelte:toggleFullscreen`](Navbar.svelte)). Its Comments button dispatches a window `CustomEvent("open-comments")` — listened for by [`../../routes/(reader)/+layout.svelte`](../../routes/%28reader%29/%2Blayout.svelte) — and scrolls `#comments` into view.
- [`template.svelte`](template.svelte) writes the shared `readerState.ch_meta` from [`../reader.svelte.ts`](../reader.svelte.ts).

## Verification

- Run: `cd website && npm run check` (svelte-kit sync + svelte-check; no test script exists in [`../../../package.json:scripts`](../../../package.json)).
