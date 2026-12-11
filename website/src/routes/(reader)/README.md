# Reader Route Group (`(reader)`)

## Overview

Chapter-reading shell. The chapter pages themselves live under `read/<book>/<tl>/<slug>/+page.svelte`, generated (and git-ignored) by [`../../../../scripts/build_web.py`](../../../../scripts/build_web.py) from [`../../lib/reader/template.svelte`](../../lib/reader/template.svelte). This directory holds the shared layout that wraps every generated chapter with preferences, navigation, keyboard shortcuts, reading-progress tracking and Giscus comments.

## Interface

- Routes produced (via generated children): `/read/{book}/{tl}/{chapter}/`.
- [`+layout.svelte:DEFAULT_CONFIG`](%2Blayout.svelte) — defaults for new readers and `reset()`: theme `black`, font `Bookerly`, size 20, weight 400, line height 1.7, left aligned. Saved `readerSettings` always win, so readers who already have settings keep them. Chapter text uses the full `base-content` color (`--tw-prose-body` in the `.chapter-content` style), not the 80% color of the typography plugin.
- [`+layout.svelte:UserPreferences`](%2Blayout.svelte) — `$state` `config` (`theme`, `font`, `fontSize`, `fontWeight`, `lineHeight`, `textAlign`, `hyphens`, `indent`, `navbarVisible`, `navbarSticky`, `showComments`, `showBottomBanner`, `solidBackground`, `glossaryHighlights`), `load()`, `reset()` (only after a blocking `confirm("Reset settings?")` dialog).
- [`+layout.svelte:getGiscusTheme`](%2Blayout.svelte) — maps a daisyUI theme name to a Giscus theme (default `dark`).
- [`+layout.svelte:readerPathId`](%2Blayout.svelte) — `book/tl/slug` id of a `/read/...` URL, or `null`.
- [`+layout.svelte:bookSlug`](%2Blayout.svelte), [`+layout.svelte:currentTL`](%2Blayout.svelte), [`+layout.svelte:currentChapter`](%2Blayout.svelte) — parsed from `page.url.pathname` segments 1–3 (defaults `lotm`, `webnovel`, `1`).
- [`+layout.svelte:currentChapterMeta`](%2Blayout.svelte) / `chapterSlug` / `chapterTitle` / `githubID` / `totalChapters` — derived from [`../../lib/meta.json`](../../lib/meta.json), falling back to `readerState.ch_meta` and then to `currentChapter` (`chapterSlug`), `""` (`chapterTitle`) or `1` (`githubID`, `totalChapters`).
- [`+layout.svelte:handleKeydown`](%2Blayout.svelte) — shortcuts: `h` book page, `e` edit modal, `t` table of contents, `s` settings, `g` glossary, `c` comments, `f` fullscreen, `n`/`ArrowRight` next, `p`/`ArrowLeft` previous.
- [`+layout.svelte:revealComments`](%2Blayout.svelte) / [`+layout.svelte:fetchCommentCount`](%2Blayout.svelte) — lazy Giscus loading (`repo="bittu5134/lotm-reader"`, `mapping="number"`, `term=githubID`); the count fetch returns early when `githubID <= 0`.
- `<svelte:head>` — `<title>`, `description`, `og:type` (`article`), `og:site_name`, `og:title`, `og:description`, `twitter:card`, `twitter:title` and `twitter:description`, all derived from `bookSlug`, `chapterSlug` and `chapterTitle`.
- Comments error UI: when `giscusStatus === "error"` a "Comments Rate Limit Exceeded" card replaces the Giscus widget; when open but logged out a "Having trouble loading comments?" banner shows. Both link to `https://giscus.app/api/oauth/authorize?redirect_uri=…#comments` (login) and `https://github.com/bittu5134/lotm-reader/discussions/{githubID}` (new tab).
- [`reader.css`](reader.css) — chapter typography (centered headings with underline accents, image sizing, `hidden-caption`, `hr` ornament); loaded by the generated pages via `?url`.
- Child components: [`../../lib/reader/Navbar.svelte`](../../lib/reader/Navbar.svelte) (rendered with `prefs`, `bookSlug`, `bookData`, `bind:navState` and `onglossary` when a glossary loaded), [`../../lib/reader/Glossary.svelte`](../../lib/reader/Glossary.svelte) (only when [`../../lib/glossary.ts:loadGlossary`](../../lib/glossary.ts) resolved an index for the book/TL) and [`../../lib/reader/InfoBanner.svelte`](../../lib/reader/InfoBanner.svelte) (only when `prefs.config.showBottomBanner`), documented in [`../../lib/reader/README.md`](../../lib/reader/README.md). The layout also imports [`../../app.css`](../../app.css).

## Invariants

- Chapter identity comes from the URL, not route params: `page.params` is empty for the generated static routes ([`+layout.svelte:pathSegments`](%2Blayout.svelte)).
- Chapter `n` of a TL is `bookData[book][tl][n-1]` when its `slug` matches, else found by slug search ([`+layout.svelte:currentChapterMeta`](%2Blayout.svelte)).
- Prev/next stay within `1..totalChapters`; at either end the footer `<a>` link goes to `/book/{bookSlug}`, while the `n`/`ArrowRight` and `p`/`ArrowLeft` keyboard shortcuts do nothing.
- The `?comments=1` query is carried across prev/next while comments are open and removed from the address bar after being honored.
- Keyboard shortcuts are ignored while focus is in an `INPUT` or `TEXTAREA`.
- Giscus is marked `error` if no `giscus.app` message arrives within 12 s ([`+layout.svelte:startGiscusTimeout`](%2Blayout.svelte)).
- Comments auto-open instead of showing the lazy-load button when `localStorage["giscusLoggedIn"] === "true"`, the URL has a `comments`, `giscus` or `code` query param, or the hash is `#comments`; only otherwise is the comment count fetched ([`+layout.svelte`](%2Blayout.svelte) navigation `$effect`).

## Side Effects

- `localStorage["readerSettings"]` read on construction and written on every `config` change ([`+layout.svelte:UserPreferences`](%2Blayout.svelte)).
- `localStorage["lastRead"]` (per book, via [`../../lib/progress.ts`](../../lib/progress.ts)) written when a different chapter opens (`afterNavigate`, scroll `0`) and on scroll, and used on mount to restore the scroll position when book, TL and chapter match ([`+layout.svelte:handleScroll`](%2Blayout.svelte)).
- `localStorage["readChapters"]` gets the chapter once the bottom of the chapter `<article>` is on screen ([`+layout.svelte:handleScroll`](%2Blayout.svelte)).
- After each navigation, and when the glossary or `glossaryHighlights` changes, the chapter `<article>` DOM is rewritten by [`../../lib/glossary.ts:highlight`](../../lib/glossary.ts) / `clearHighlights`; a click on a term opens the glossary dialog on that entry.
- `localStorage["giscusLoggedIn"]` read on init and on each navigation, written from Giscus `postMessage` viewer data, and reset to `"false"` when Giscus reports an error.
- Sets `data-theme` on `document.documentElement`.
- `fetch` to `https://api.github.com/repos/bittu5134/lotm-reader/discussions/{id}` for the comment count ([`+layout.svelte:fetchCommentCount`](%2Blayout.svelte)).
- Window listeners: `scroll`, `message`, `open-comments`, `click` (reveals comments when an `href="#comments"` link is clicked; `preventDefault` is never called, so the anchor navigation still happens), `keydown`.
- `history.replaceState` to strip `comments`; fullscreen API ([`+layout.svelte:toggleFullscreen`](%2Blayout.svelte)); dynamic import of `littlefoot` on every navigation including first load, configured with `activateOnHover`, `hoverDelay: 50` and `dismissOnUnhover`; scroll to top when the chapter changes.

## Verification

- Run: `cd website && npm run check` (svelte-kit sync + svelte-check; no test script exists in [`../../../package.json:scripts`](../../../package.json)).
