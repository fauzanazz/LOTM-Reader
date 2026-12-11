# LOTM-Reader Progressive Web App (Installable + Offline Reading)

*   **Author:** fauzan azhim
*   **Status:** Draft
*   **Date:** 2026-12-11

--------------------------------------------------------------------------------

## Overview

LOTM-Reader (`website/`) is a SvelteKit 2 static site. It is fully prerendered
with `@sveltejs/adapter-static` and deployed to Cloudflare Pages. It hosts
three chapter sets: `lotm/webnovel` (1,435 chapters), `lotm/oldtl` (1,435) and
`coi/webnovel` (1,180), grouped into 9 and 8 volume sections (`meta.json`
`section` field).

This design makes the site a Progressive Web App (PWA) with three parts:

1.  **Installable**: a web app manifest, icons and theme color, so that a
    reader can add the site to the home screen or desktop and open it in its
    own window.
2.  **Offline for opened chapters**: the site keeps the 50 chapters the
    reader opened most recently, so that they open again without a network
    connection.
3.  **Download for offline**: a reader action that saves a range of chapters
    (the next N chapters, or one volume section) before the reader goes
    offline. Downloaded chapters stay until the reader removes them.

The service worker is SvelteKit's native `src/service-worker.ts`, with no
plugin and no Workbox. It works on the current SvelteKit 2.50.1 and Node 20.

## The Problem

The site works only with a network connection. Today the only caching is HTTP
caching from `website/static/_headers`: chapter pages under `/read/*` have
`max-age=7200`, and hashed app files, assets and fonts have a 1-year
`immutable` rule. Browser HTTP cache is not an offline store. The browser can
drop it at any time, a chapter page is fresh for only 2 hours, and a chapter
the reader has not loaded is not in it. A reader on a train, a plane, or a
weak mobile connection can get the browser's offline error page in the middle
of a book.

The site also cannot be installed. `website/src/app.html` has no
`<link rel="manifest">`, no `theme-color` and no `apple-touch-icon`. The only
icon is the favicon `/assets/seer.webp`.

**The strongest counter-argument: EPUBs already exist.** The
`/download/` page links to EPUB files on the latest GitHub release
(`generate-epub.yml`). A reader who wants offline reading can use them today.
This design is justified only if the in-site reader gives something the EPUB
does not. What it gives:

*   The reader settings in `localStorage["readerSettings"]` (theme, font, font
    size, line height, alignment, and others) stay the same online and
    offline.
*   Reading position (`localStorage["lastRead"]`) and the "Continue Reading"
    button stay in one place, with no transfer between an EPUB app and the
    site.
*   The EPUB is built only on the 1st of each month (`cron '0 0 1 * *'`). The
    site deploys on the 1st and 15th. Fixes from the community reach the site
    first.

What it does not give, and what the EPUB stays better for: e-ink readers
(Kindle, Kobo), a full library offline, and storage that the browser cannot
evict. This design does not replace the EPUB.

**Constraints that limit any solution:**

*   **Size**: about 4,050 chapter routes. SvelteKit's `$service-worker`
    module lists every chapter page (`prerendered`) and every chapter code
    file (`build`). Saving all of them when the service worker installs
    would download the whole library on the first visit. The `images/`
    folder is 134 MB, and CI copies it into `website/static/assets/images/`
    before the build (`deploy-website.yml:37-42`), so it is also in the
    `$service-worker` `files` list. Fonts are 928 KB.
*   **Per-route code** (measured in a 3-chapter sample build): each chapter
    has its own JavaScript chunk under `/_app/immutable/nodes/` (11–14 KB)
    with the chapter text compiled in. Offline reading must keep the chunk,
    not only the HTML.
*   **Page weight** (measured): each prerendered chapter `index.html` is about
    370 KB (36 KB gzipped). About 339 KB of it is the table-of-contents list
    in `Navbar.svelte`, which server-renders all 1,436 chapter links into
    every chapter page.
*   **Client-side navigation**: next/previous and table-of-contents links are
    plain `<a>` elements (`(reader)/+layout.svelte:492-514`), so SvelteKit
    changes chapters inside the page. Chapter routes have no `load` function,
    so such a navigation fetches only the chapter's code chunk, never its
    HTML. A service worker alone therefore never sees most chapter pages.
*   **Deploys rename files**: a chapter page names the shared code files of
    the build that produced it, by content hash. After a deploy, Cloudflare
    Pages no longer serves the old files.
*   **iOS Safari**: Safari deletes script-written storage (Cache Storage,
    IndexedDB) of a site after 7 days of Safari use with no visit to that
    site. A site added to the home screen is exempt. Downloads are not
    guaranteed to stay on iOS in a Safari tab. [INFERENCE, to verify on a
    device] An app added to the home screen does not share storage with
    Safari, so downloads and settings made in a Safari tab are not in the
    installed app.
*   **Network-only features**: Giscus comments, the comment count from
    `api.github.com`, and the EPUB links on `/download/` need the network.

## Goals

*   **G1 Installable**: the site passes the browser install criteria in
    Chrome (desktop and Android) and Edge, and can be added to the home screen
    on iOS Safari with a correct icon and name.
*   **G2 Offline reopen**: the 50 chapters that the reader opened online most
    recently, and every downloaded chapter, open offline through a full page
    load and through in-app navigation (next/previous, table of contents),
    with the reader settings applied.
*   **G3 Offline download**: from the reader, the reader can download the next
    N chapters or one full volume section of the current translation. The UI
    shows the size before the download, progress, completion, and the storage
    used, and lets the reader delete the downloads.
*   **G4 No surprise downloads**: the first visit downloads only the app shell
    (layouts, shared code, CSS, fonts, book pages). No chapter is saved
    unless the reader opens or downloads it. Every visitor with a supported
    browser pays the shell download once, including one-time visitors.
*   **G5 Fresh after deploy**: after a new deploy, an online reader gets the
    new app and new chapter text. A saved copy is a snapshot from the time it
    was saved. It is saved again from the new build the next time the reader
    opens that chapter online, and it keeps working offline until then.
*   **G6 Clear offline state**: when offline, features that need the network
    (comments, comment count, EPUB downloads) show that they are not
    available, instead of failing without a message or spinning.

## Non-Goals

*   **Offline for the whole library**: no "download everything" action. The
    EPUB is the offline-library product.
*   **Sync between devices**: settings and reading position stay in the
    browser's `localStorage`, as today.
*   **Push notifications** for new chapters, and **background sync**.
*   **Offline comments**: no queue for Giscus comments written offline.
*   **Offline EPUB files**: the `/download/` page stays online-only.
*   **Changes to the content pipeline**: `scripts/build_web.py`, chapter
    Markdown, and the EPUB build stay the same, unless the Technical Plan
    finds a hard need.
*   **Guaranteed storage on iOS**: the design asks for persistent storage
    where the browser supports it, but it does not work around Safari
    eviction.

## Open Questions

No open questions. The author decided Q5-Q7 before the Detailed
Implementation:

*   **Q5 Update behavior: automatic, at a safe point.** A new service worker
    takes control at once (`skipWaiting` and `clients.claim`). The page in
    use keeps running. The next in-app navigation that needs a file from the
    new build fails to load it, and SvelteKit then checks
    `/_app/version.json` and does a full page load
    (`@sveltejs/kit/src/runtime/client/client.js:1181-1187` and
    `:1650-1656`, in the installed 2.50.1). A reader in the middle of a
    chapter does not see a reload.
*   **Q6 Images in downloads: included.** A volume section has 41-269
    chapters. Its HTML and code chunks are about 42 KB per chapter (2-11 MB
    per volume), and a reviewer measured 11-25 MB of images for each `lotm`
    volume (not re-measured), so a volume is about 13-36 MB.
*   **Q7 Icon art: the Seer symbol, redrawn as an SVG** on a solid `sunset`
    background (`#121c22`). The current 64×64 `seer.webp` is too small to
    scale up.

## Critical User Journeys (CUJs)

### CUJ 1: Install the site

*   **Given**: a reader on Chrome for Android opens `https://beyonder.pages.dev/`.
*   **When**: the reader picks "Install app" (or, on iOS Safari, "Add to Home
    Screen").
*   **Then**: an icon with the name "LOTM-Reader" is on the home screen. It
    opens the site in a standalone window with the site theme color. No
    chapter was downloaded during install.

### CUJ 2: Reopen a chapter offline

*   **Given**: the reader opened `/read/lotm/webnovel/120/` online, then the
    device goes offline.
*   **When**: the reader opens the installed app, or taps "Continue Reading".
*   **Then**: chapter 120 shows with the reader's theme, font and scroll
    position. Comments show "Comments need a connection". "Next" to chapter
    121, which was not saved, shows the offline page instead of the browser
    error.

### CUJ 3: Download a volume before a trip

*   **Given**: the reader is online in `/read/lotm/webnovel/300/` (volume
    section `vol2`, 269 chapters).
*   **When**: the reader opens the Download dialog, sees "This volume: 269
    chapters", and picks it.
*   **Then**: a progress count ("37 / 269") shows. At the end, the dialog
    shows the chapter count and the storage used. Offline, every chapter of
    `vol2` opens, through next/previous and through the table of contents.

### CUJ 4: A deploy happens while chapters are saved

*   **Given**: the reader saved `vol2`, and a new version of the site is
    deployed.
*   **When**: the reader opens the site online, then later goes offline.
*   **Then**: the new version takes control without a reload in the middle of
    a chapter (Q5). Nothing is downloaded again for the saved chapters.
    Offline, every saved chapter still opens. A saved chapter that the reader
    opened online after the deploy is saved again from the new build.

### CUJ 5: Remove downloads

*   **Given**: the reader saved two volumes.
*   **When**: the reader opens the Download dialog and removes one volume, or
    picks "Remove all".
*   **Then**: those chapters and the files that no other stored chapter needs
    are deleted, and the storage figure goes down. Chapters that the reader
    opened recently, outside the removed volume, stay.

## Technical Plan (Architecture)

### Decisions taken by the author

*   **Chapter storage: slim chapter HTML plus a full-page snapshot.** First
    make the chapter HTML small by rendering the table-of-contents list only
    in the browser. Then save each chapter as a full-page snapshot: its HTML
    and every file the HTML names. Measured: chapter 1 HTML falls from
    367,775 bytes to about 28,800 bytes when the 1,436 TOC links are removed.
*   **Tool: SvelteKit's native service worker** (`src/service-worker.ts`),
    with no plugin and no Workbox. It needs no framework upgrade: a spike
    build on the current SvelteKit 2.50.1 produced `build/service-worker.js`
    (3.3 KB with 3 chapters) and SvelteKit registered it. The service worker
    file imports only `$service-worker`. SvelteKit allows no other import in
    that file (`@sveltejs/kit/src/exports/vite/index.js:434-447`), so the
    worker has no shared code with the page.
*   **One writer per cache.** The worker writes only the app shell cache. The
    page writes only the chapter cache. The worker only reads the chapter
    cache.

### Components

```mermaid
flowchart TB
  subgraph Build["npm run build"]
    kit["SvelteKit + adapter-static"] --> swjs["build/service-worker.js ($service-worker lists)"]
    kit --> pages["prerendered pages (slim chapter HTML)"]
  end
  subgraph Browser
    page["Reader page (+layout.svelte, Navbar.svelte)"]
    dl["DownloadDialog.svelte"]
    pwa["pwa.svelte.ts (chapter cache writer)"]
    worker["Service worker (reads only)"]
    shell[("Cache: shell-&lt;version&gt;")]
    chapters[("Cache: pwa-chapters (snapshots + index)")]
  end
  page -->|"afterNavigate: save recent"| pwa
  dl -->|"save / remove range"| pwa
  pwa -->|"fetch HTML, parse, fetch files, put"| chapters
  page -->|"navigation, chunk, image fetches"| worker
  worker -->|"writes at install"| shell
  worker -->|"reads"| shell
  worker -->|"reads"| chapters
```

**1. App shell (install time).** The worker opens `shell-<version>`
(`version` from `$service-worker`) and stores:

*   The non-chapter pages, listed by name in the worker: `/`, `/book/`,
    `/book/lotm/`, `/book/coi/`, `/download/`, `/donate/`, and a new
    `/offline/` page. The worker does not use the `prerendered` list, which
    holds every chapter URL. `/404.html` is not stored; `/offline/` replaces
    it offline.
*   From `build`: every file except chapter and layout node chunks
    (`/_app/immutable/nodes/`) and the `.jpeg` variants of the `web-bg` and
    cover images. The `.avif` and `.webp` variants stay, because the
    `<picture>` elements that `enhanced:img` writes make current browsers load
    the `.avif` file first. The `build` list cannot tell a chapter node chunk
    from a layout node chunk by its name, so the worker drops all node chunks
    and gets the layout node chunks from the shell pages (next item). The
    shared chapter CSS file (`/_app/immutable/assets/4.*.css` in the sample)
    and the 441 KB `meta.json` chunk stay, because every chapter needs them.
*   The `modulepreload` and stylesheet links in the HTML of the shell pages,
    read at install with the regular expression in file 7. This adds the
    layout node chunks of the shell pages.
*   From `files`: only an allowlist: `/fonts/` (all 10 web fonts, `.woff2`
    and `.woff`), `/assets/icons/`, `/assets/seer.webp` and
    `/manifest.webmanifest`. Every other static file, mainly the 134 MB
    `/assets/images/` copy that CI makes before the build, is left out.

A file that the previous shell already has is copied from it
(`caches.match(url) ?? fetch(url)`), so a deploy downloads only the changed
files. With all chapters, the `build` list adds about 170 KB to
`service-worker.js` [INFERENCE: about 4,050 node chunks at about 42 bytes
each; to measure on the full build]. The first-visit download (the shell)
is not measured on a full build yet; `check-pwa.mjs` prints it and fails
above 5 MB.

**2. Chapter snapshots and the chapter cache.** One cache, `pwa-chapters`,
holds every saved file. Only `src/lib/pwa.svelte.ts` in the page writes it.
To save a chapter, the page:

1.  Fetches the chapter HTML with `cache: "no-cache"`, so that it gets the
    deployed build, not the HTTP cache.
2.  Reads every `<link rel="modulepreload" href>`, `<link rel="stylesheet"
    href>` and `<img src>` URL from the HTML (`parseDeps` in file 10). The
    patterns are fixed and checked by `check-pwa.mjs` against a real built
    chapter page.
3.  Fetches every dependency that `pwa-chapters` does not have yet, and
    stores it. Only same-origin URLs and `response.ok` responses are stored.
4.  Stores the HTML, and then writes one index entry:
    `/__pwa/index/read/<book>/<tl>/<slug>/` → JSON
    `{ url, kind: "saved" | "recent", time, deps }`.

Because each snapshot stores the files of its own build, a deploy does not
break it. Files that several chapters share are stored once (one URL, one
entry).

*   **Recent chapters.** The existing `afterNavigate` hook in
    `(reader)/+layout.svelte` (line 345) runs on the first load and on every
    in-app navigation. When online, it saves the current chapter with kind
    `recent`, after the page shows. A chapter that is already `saved` keeps
    kind `saved` and gets a new snapshot. When there are more than 50
    `recent` entries, the oldest are removed.
*   **Garbage collection.** After every remove, the page deletes each
    `pwa-chapters` entry that is not an index entry, not an indexed HTML URL,
    and not in the `deps` of any index entry (`unreferenced` in file 10).
*   **Cache keys.** Every chapter key has no query and ends with `/`
    (`trailingSlash: "always"`). The worker normalizes request URLs the same
    way before it looks them up.

**3. Requests (service worker, read only).**

1.  **Navigations to `/read/**`:** network first. If `pwa-chapters` has the
    page, the worker waits at most 3 s for the network and then answers from
    the cache. If the cache does not have it, the worker waits for the
    network with no time limit, and answers with the shell `/offline/` page
    only when the fetch fails.
2.  **Other navigations:** the shell cache, then the network, then
    `/offline/`.
3.  **Other same-origin GET requests** (chunks, CSS, fonts, images):
    `caches.match(request)` over both caches, then the network. These URLs are
    content-hashed or do not change between deploys.
4.  **Cross-origin requests** (Giscus, `api.github.com`) and non-GET
    requests: not handled; they go to the network.

**4. Updates (Q5).** At `install` the worker calls `skipWaiting()`. At
`activate` it deletes the `shell-*` caches of other versions and calls
`clients.claim()`. The worker never touches `pwa-chapters`, so a deploy
deletes no saved chapter and downloads nothing for it. An open page from the
old build keeps running. Its next in-app navigation that needs a removed
chunk fails, and SvelteKit 2.50.1 then checks `/_app/version.json` and does a
full page load (`client.js:1181-1187`, `:1650-1656`). This is the "safe
point": the reader does not see a reload in the middle of a chapter.

**5. Offline navigation.** In-app navigation offline would load a chapter
code chunk into a page from a different build. The reader layout therefore
cancels in-app navigation while offline: in `beforeNavigate`, when
`pwa.online` is false and the target is an internal link, it calls
`cancel()` and sets `location.href`. The worker then answers the full page
load with the saved snapshot or with `/offline/`. This makes
next/previous and the table of contents work offline (G2).

**6. Download action.** A new "Download for offline" dialog
(`DownloadDialog.svelte`), opened from a button in `Navbar.svelte`, offers
"Next 10 / 25 / 50 chapters" and "This volume". "Next N" starts after the
current chapter, in `meta.json` `index` order, and stops at the last chapter
of the translation. "This volume" uses the current chapter's `section`;
`side` is a section like any other. Before the download, the dialog shows
the chapter count and the estimated size (about 42 KB per chapter plus
images, Q6), and warns when `navigator.storage.estimate()` reports less free
space than that.

`pwa.svelte.ts` runs the download loop in the page, 4 fetches at a time, and
keeps the progress and the errors in `$state`. One download runs at a time;
a second request waits in a queue. Leaving the site stops the download; the
chapters saved before that stay. Pressing the same download again resumes
it, because chapters that already have a `saved` entry are skipped. When the
first download starts, the page calls `navigator.storage.persist()`. The
dialog lists the saved chapters grouped by book, translation and section,
each group with a "Remove" button, plus "Remove all".

**7. Smaller chapter HTML.** In `Navbar.svelte`, the
`{#each chapterList as ch}` block (line 217) renders only in the browser and
only after the table of contents opens. `openTOC` already scrolls the
active `.btn-primary` item into view (lines 107–114); it must wait for the
list to render first (`tick()`). Prerendering does not depend on these
links: the default `prerender.entries: ['*']` includes every route without
parameters, and the `/read/**` folders are such routes. The book pages also
still link every chapter.

**8. Install.** A static `static/manifest.webmanifest` holds `name` and
`short_name` "LOTM-Reader", `start_url: "/"`, `scope: "/"`,
`display: "standalone"`, `theme_color` and `background_color` from the
`sunset` theme (`#121c22`), and the icons generated from the Seer SVG (Q7)
with `@vite-pwa/assets-generator`. `src/app.html` links the manifest and
gets `<meta name="theme-color">` and `<link rel="apple-touch-icon">`.

**9. Offline state in the UI.** `pwa.svelte.ts` owns `pwa.online`. It
starts from `navigator.onLine`, follows the `online` and `offline` events,
and is set to `false` when a fetch fails with a network error. When it is
false: the reader layout does not fetch the comment count and shows
"Comments need a connection" instead of Giscus; the Download dialog actions
are off; and `/download/` shows that the EPUB links need a connection. In
iOS Safari outside the installed app (`navigator.standalone === false`), the
Download dialog shows "Add to Home Screen first; downloads in a Safari tab
can be deleted after 7 days and do not move to the installed app."

**10. Hosting.** The `/*` rule in `website/static/_headers`
(`max-age=0, must-revalidate`) already covers `/service-worker.js` and
`/manifest.webmanifest`, so the browser finds a new worker after each
deploy. The icons fall under `/assets/*` (immutable for 1 year), so new icon
art needs new file names. No header change is needed.

## Risks & Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Quota: a browser rejects a write when storage is full. | A download stops part way. | The dialog warns before the download from `navigator.storage.estimate()`. On a `QuotaExceededError` the loop stops, keeps what it saved, and shows the error with the storage figure. |
| iOS eviction and separate storage for the installed app. | Downloads made in a Safari tab can disappear, and they are not in the installed app. | `navigator.storage.persist()`; the "Add to Home Screen first" message (part 9). A manual iPhone check in the Verification Plan. |
| The browser stops a long page-side download when the reader leaves. | A download is not complete. | Progress is kept per chapter; pressing Download again resumes (part 6). |
| Old snapshots: a saved chapter shows the text and code of the build that saved it. | A fix to a chapter reaches a saved copy only when the reader opens it online. | G5 states this. Each online open saves the chapter again (part 2). |
| Shell size for one-time visitors. | Every visitor with a supported browser downloads the shell once. | `check-pwa.mjs` fails above 5 MB. |
| `service-worker.js` size: `build` lists every chapter node chunk. | About 170 KB [INFERENCE] more per worker update. | `check-pwa.mjs` prints the file size. |
| Development mode: SvelteKit also registers the worker in `npm run dev`. | The shell cache can hold dev files. | The worker imports only `$service-worker`, which SvelteKit allows in dev. Clear the site data in DevTools after a dev session. |
| Security: the cache could store content from other sites, or error pages. | Wrong or foreign content offline. | The page saves only same-origin `/read/**` pages and their same-origin dependencies with `response.ok`. The worker serves only same-origin GET requests. |

## Alternatives Considered

### Alternative A: No PWA; offline reading through the EPUB files only

*   **Pros**: no new code. The EPUB files already exist (`generate-epub.yml`,
    `/download/` page). They work on e-ink readers, and the browser cannot
    evict them.
*   **Cons**: the reader settings (`localStorage["readerSettings"]`) and the
    reading position (`localStorage["lastRead"]`) do not carry over to an
    EPUB app. The EPUB is built once a month (`cron '0 0 1 * *'`), and the
    site deploys twice a month, so EPUB text can be older. The site still
    fails with the browser offline error page.
*   **Reason for Rejection**: Rejected by author: the EPUB does not keep the
    in-site settings and reading position, and the site itself stays
    unusable offline. The EPUB stays as the product for a full offline
    library and for e-ink readers (Non-Goals).

### Alternative B: Installable only (manifest, icons, theme color)

*   **Pros**: smallest change. No service worker, no cache logic, no deploy
    refresh risk.
*   **Cons**: no offline reading. It adds only a home-screen icon and a
    standalone window. The problem in "The Problem" stays the same.
*   **Reason for Rejection**: Rejected by author: it gives no offline
    reading.
### Alternative C: Installable plus offline for opened chapters, no download action

*   **Pros**: no download UI, no download loop, and a smaller saved set (at
    most 50 recent chapters).
*   **Cons**: only chapters already opened work offline. A reader cannot
    prepare for a trip, which is the main offline case.
*   **Reason for Rejection**: Rejected by author: a reader cannot prepare for
    a trip; only chapters already opened work offline.

### Alternative D: Cache the full prerendered chapter page as it is today

*   **Pros**: no change to the reader UI. The page offline is byte-for-byte
    the page online.
*   **Cons**: each chapter page is about 370 KB (measured), because the HTML
    holds all 1,436 table-of-contents links. A volume of 269 chapters is
    about 100 MB of HTML. Phones with little free space and Safari in a tab
    can reach the storage quota after a few volumes; the browser then
    rejects writes or evicts data.
*   **Reason for Rejection**: Rejected by author: the storage per volume and
    the quota risk on phones and Safari.

### Alternative E: SPA shell (`404.html`) plus the chapter node chunk

*   **Pros**: smallest storage, about 2 MB per volume. Only the 11–14 KB node
    chunk (and images) is saved for each chapter. `404.html` is already an
    SPA shell (the adapter-static `fallback`).
*   **Cons**: an offline full page load renders the chapter on the client
    only. Any difference from the prerendered page (URL parsing in the
    reader layout, `<svelte:head>` tags) shows only offline, so normal
    online tests do not find it. The shell must be kept in step with each
    deploy.
*   **Reason for Rejection**: Rejected by author: offline pages are rendered
    on the client only, and a mismatch with the prerendered page shows only
    offline.

### Alternative F: `@vite-pwa/sveltekit` 2.0.6 with Workbox

*   **Pros**: Workbox gives tested precache, routing, expiry
    (`ExpirationPlugin`) and cleanup. The plugin generates the manifest and
    the precache list.
*   **Cons**: a spike in a temporary copy of `website/` found that `withPwa`
    needs SvelteKit 2.63.0 or later and Node 22.14.0 or later (an upgrade
    from 2.50.1 and Node 20), `rolldown` as an extra package, the project
    config passed in by hand, and a custom precache filter that must also
    redo the plugin's URL mapping. Workbox expiry counts only the worker's
    own writes, so it conflicts with the page as the single writer of the
    chapter cache. After the snapshot design, the plugin does little of the
    cache work.
*   **Reason for Rejection**: Rejected by author: a framework and Node
    upgrade and several workarounds for a plugin that does little of the
    cache work after the snapshot design.

## Detailed Implementation Plan

### Target Files to Create/Modify

All paths are relative to the repository root. The work has three phases.
Each phase ends with a check that must pass before the next phase starts.

*   **Phase 1, smaller chapter HTML:** file 1. Exit check: the full build has
    the same number of pages under `build/read/` as before (about 4,050),
    `build/read/lotm/webnovel/1/index.html` is under 40 KB, and the table of
    contents opens, scrolls to the current chapter and lists all chapters.
*   **Phase 2, install and app shell:** files 2-9. Exit check:
    `node scripts/check-pwa.mjs` passes on the full build, and CUJ 1 and the
    `/offline/` part of CUJ 2 pass in `npm run preview`. A placeholder icon
    (a plain `#121c22` square) is allowed until `seer.svg` (file 3) is drawn.
*   **Phase 3, chapter saving and the Download dialog:** files 10-15 and the Download button in file 1. Exit
    check: `check-pwa.mjs` passes, and CUJ 2-5 pass (Verification Plan).

#### 1. `website/src/lib/reader/Navbar.svelte` (Modify)

*   **Type / Scope**: Svelte component
*   **Proposed Changes**:
    *   Add `let tocOpen = $state(false)`. `openTOC` sets it to `true`, then
        `await tick()`, then runs the existing `scrollIntoView` (lines
        107–114) without the `setTimeout`. The dialog `close` event sets it
        to `false`.
    *   Wrap the `{#each chapterList as ch}` block (line 217) in
        `{#if tocOpen}`. The prerendered HTML then has no chapter links
        (Technical Plan part 7).
    *   (Phase 3) Add a "Download" button next to the TOC button. It calls
        the `openDownload` prop, which the reader layout passes in (file 13).

#### 2. `website/package.json` (Modify)

*   **Type / Scope**: Build Configuration
*   **Proposed Changes**:
    *   `devDependencies`: add `@vite-pwa/assets-generator` at `2.0.0` (the
        version whose `minimal2023Preset` and `maskable`/`apple` options
        were checked in the spike install).
    *   `scripts`: add `"generate-pwa-assets": "pwa-assets-generator"`. It
        reads `pwa-assets.config.ts` (file 4). It runs by hand when the icon
        art changes, not in CI.
    *   `scripts`: add `"check-pwa": "node scripts/check-pwa.mjs"`.
    *   `website/package-lock.json` changes with `npm install`.
    *   No other dependency and no SvelteKit or Node change.

#### 3. `website/static/assets/icons/seer.svg` (Create)

*   **Type / Scope**: Art asset (prerequisite)
*   **Proposed Changes**: the Seer symbol traced as a vector, white or
    `#ff865b` on a full-bleed `#121c22` square, the symbol inside the middle
    60%. Someone with the source art must make this file; it is the only task
    here that is not code.

#### 4. `website/pwa-assets.config.ts` (Create)

*   **Type / Scope**: Build Configuration (manual script)
*   **Proposed Changes**:

    ```ts
    import { defineConfig, minimal2023Preset } from "@vite-pwa/assets-generator/config";

    export default defineConfig({
      preset: {
        ...minimal2023Preset,
        maskable: { sizes: [512], resizeOptions: { background: "#121c22" } },
        apple: { sizes: [180], resizeOptions: { background: "#121c22" } },
      },
      images: ["static/assets/icons/seer.svg"],
    });
    ```

    `npm run generate-pwa-assets` writes `pwa-64x64.png`, `pwa-192x192.png`,
    `pwa-512x512.png`, `maskable-icon-512x512.png`,
    `apple-touch-icon-180x180.png` and `favicon.ico` next to the SVG. The
    generated files are committed.

#### 5. `website/static/manifest.webmanifest` (Create)

*   **Type / Scope**: Static asset
*   **Proposed Changes**:

    ```json
    {
      "name": "LOTM-Reader",
      "short_name": "LOTM-Reader",
      "description": "<the same text as the (website) layout's description meta tag>",
      "start_url": "/",
      "scope": "/",
      "display": "standalone",
      "background_color": "#121c22",
      "theme_color": "#121c22",
      "icons": [
        { "src": "/assets/icons/pwa-64x64.png", "sizes": "64x64", "type": "image/png" },
        { "src": "/assets/icons/pwa-192x192.png", "sizes": "192x192", "type": "image/png" },
        { "src": "/assets/icons/pwa-512x512.png", "sizes": "512x512", "type": "image/png", "purpose": "any" },
        { "src": "/assets/icons/maskable-icon-512x512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable" }
      ]
    }
    ```

    The description text is in `src/routes/(website)/+layout.svelte:29-30`.

#### 6. `website/src/app.html` (Modify)

*   **Type / Scope**: HTML template
*   **Proposed Changes**: add `<link rel="manifest"
    href="/manifest.webmanifest" />`, `<meta name="theme-color"
    content="#121c22" />` and `<link rel="apple-touch-icon"
    href="/assets/icons/apple-touch-icon-180x180.png" />`. The
    `<link rel="icon">` stays `/assets/seer.webp`.

#### 7. `website/src/service-worker.ts` (Create)

*   **Type / Scope**: TypeScript service worker (built and registered by
    SvelteKit)
*   **Proposed Changes**:
    *   Header: `/// <reference types="@sveltejs/kit" />`,
        `/// <reference no-default-lib="true"/>`,
        `/// <reference lib="esnext" />`, `/// <reference lib="webworker" />`,
        then `import { build, files, version } from "$service-worker";` and
        `declare const self: ServiceWorkerGlobalScope;`. No other import
        (SvelteKit rejects it).
    *   `const SHELL = \`shell-${version}\``; `const CHAPTERS = "pwa-chapters"`.
    *   `const PAGES = ["/", "/book/", "/book/lotm/", "/book/coi/",
        "/download/", "/donate/", "/offline/"]`.
    *   `const STATIC = files.filter((f) => f.startsWith("/fonts/") ||
        f.startsWith("/assets/icons/") || f === "/assets/seer.webp" ||
        f === "/manifest.webmanifest")`.
    *   `const CODE = build.filter((f) => !f.startsWith("/_app/immutable/nodes/")
        && !/\.(jpe?g)$/.test(f))`.
    *   `const LINK = /<link[^>]+rel="(?:modulepreload|stylesheet)"[^>]+href="([^"]+)"/g`.
    *   `install`: `skipWaiting()`; in `waitUntil`: open `SHELL`; for each of
        `PAGES`, fetch it with `cache: "no-cache"`, store it, and collect the
        `LINK` matches resolved against the page URL; then store every URL in
        `CODE`, `STATIC` and the collected links that is not stored yet,
        each with `(await caches.match(url)) ?? (await fetch(url))`. Any
        failed fetch or non-`ok` response rejects the install, so a broken
        shell never activates.
    *   `activate`: in `waitUntil`, delete every cache whose name starts with
        `shell-` and is not `SHELL`, then `self.clients.claim()`.
    *   `fetch`: ignore non-GET and cross-origin requests. Normalize the URL
        with `key(url)`: drop the query and the hash, and add a trailing `/`
        to paths without a file extension. Then:
        *   navigation to `/read/`: `const cached = await (await
            caches.open(CHAPTERS)).match(key)`. If `cached`, race the network
            fetch against a 3 s timer and answer with `cached` when the timer
            wins or the fetch fails. Otherwise await the fetch; on failure
            answer with the shell `/offline/`.
        *   other navigation: `caches.match(key)` (shell), then the network,
            then `/offline/`.
        *   other requests: `caches.match(request)`, then the network.
    *   The worker never calls `put` or `delete` on `CHAPTERS`.

#### 8. `website/src/routes/(website)/offline/+page.svelte` (Create)

*   **Type / Scope**: Svelte page (prerendered)
*   **Proposed Changes**: "You are offline. This page is not saved." with a
    link to `/` and the list of saved chapters from `pwa.list()` (file 11),
    each a link. The worker answers with this page (file 7).

#### 9. `website/scripts/check-pwa.mjs` (Create) and `.github/workflows/deploy-website.yml` (Modify)

*   **Type / Scope**: Node script with `node:assert` (build output check);
    CI configuration
*   **Proposed Changes**:
    *   The script runs `website/build/service-worker.js` in a `node:vm`
        context. The context has stub `self` (collects the event
        listeners), `location` (`pathname: "/service-worker.js"`), `caches`
        (records the URLs put into each cache) and `fetch` (reads the file
        from `build/`, and maps a page URL `x/` to `x/index.html`). It fires
        `install` and `activate`, then asserts:
        *   no stored URL starts with `/read/` or `/_app/immutable/nodes/`
            unless a shell page links it;
        *   no stored URL starts with `/assets/images/`;
        *   `/`, `/offline/`, `/manifest.webmanifest` and all 10 font files
            are stored, and every stored URL exists in `build/`;
        *   the total size of the stored files is under 5 MB; the script
            prints it and the size of `service-worker.js`.
    *   (Phase 3) It imports `src/lib/reader/download.js` (file 10) and
        asserts `parseDeps` on `build/read/lotm/webnovel/1/index.html`: one
        or more node chunks, the shared chapter CSS, and one URL per `<img
        src>`; it also asserts `chapterUrls` and `unreferenced` on fixed
        inputs (Verification Plan).
    *   CI: add a step "Check PWA output" after "Build Website"
        (`deploy-website.yml:61`), with `working-directory: ./website` and
        `run: npm run check-pwa`. Node stays at 20; the script uses only
        Node built-ins.

#### 10. `website/src/lib/reader/download.js` (Create)

*   **Type / Scope**: Plain JavaScript module with JSDoc types (pure
    functions; JavaScript so that `check-pwa.mjs` can import it on Node 20;
    `tsconfig.json` has `allowJs`)
*   **Proposed Changes**:
    *   `chapterUrls(meta, book, tl, scope, current)`: `scope` is
        `{ next: 10 | 25 | 50 }` or `{ section: string }`. Sorts the
        chapters of `meta[book][tl]` by `index` (the arrays are not in
        reading order). "Next N" starts after `current` and stops at the
        last chapter. Returns `/read/<book>/<tl>/<slug>/` URLs.
    *   `parseDeps(html, pageUrl)`: returns the same-origin absolute paths of
        `<link rel="modulepreload" href>`, `<link rel="stylesheet" href>` and
        `<img src>`, with relative hrefs (`../../../_app/...`) resolved
        against `pageUrl`.
    *   `indexKey(url)`: `/__pwa/index` + the chapter path.
    *   `unreferenced(keys, entries)`: the keys that are not index keys, not
        an entry `url`, and not in any entry `deps`.

#### 11. `website/src/lib/pwa.svelte.ts` (Create)

*   **Type / Scope**: TypeScript module (page side; the only writer of
    `pwa-chapters`)
*   **Proposed Changes**:
    *   `export const pwa = $state({ online: true, job: null as null | { done:
        number; total: number; failed: number }, error: null as string |
        null, queue: 0 })`. In the browser, `online` starts from
        `navigator.onLine` and follows the `online`/`offline` events.
    *   `saveChapter(url, kind)`: the steps in Technical Plan part 2. A
        `TypeError` from `fetch` sets `pwa.online = false`. A `saved` entry
        is never turned into `recent`.
    *   `saveRecent(url)`: `saveChapter(url, "recent")`, then removes the
        oldest `recent` entries over 50, then `collectGarbage()`.
    *   `download(urls)`: queued; one job at a time; 4 chapters at a time;
        skips URLs that already have a `saved` entry; updates `pwa.job`
        after each chapter; on `QuotaExceededError` stops and sets
        `pwa.error = "quota"`. Calls `navigator.storage.persist()` before
        the first job.
    *   `remove(urls)` and `removeAll()`: delete the index entries and the
        HTML, then `collectGarbage()`.
    *   `collectGarbage()`: reads all keys and index entries of
        `pwa-chapters` and deletes `unreferenced(...)`.
    *   `list()`: the index entries, for the dialog and `/offline/`.
    *   `storage()`: returns `navigator.storage.estimate()`.

#### 12. `website/src/lib/reader/DownloadDialog.svelte` (Create)

*   **Type / Scope**: Svelte component
*   **Proposed Changes**: a daisyUI `modal` dialog, the same markup pattern
    as the existing Navbar dialogs. Props: `bookSlug`, `currentTL`,
    `currentChapter`. It exports `open()`.
    *   Buttons "Next 10", "Next 25", "Next 50" and "This volume", each with
        its chapter count and estimated size; a warning when the estimate is
        larger than the free space from `storage()`.
    *   A progress bar from `pwa.job`; the quota error text.
    *   "Using X MB of Y MB" from `storage()`.
    *   The saved chapters, grouped by book, translation and `section`, each
        group with "Remove", plus "Remove all".
    *   All actions are off when `!pwa.online` or when no service worker
        controls the page. In iOS Safari outside the installed app, the
        "Add to Home Screen first" message (Technical Plan part 9).

#### 13. `website/src/routes/(reader)/+layout.svelte` (Modify)

*   **Type / Scope**: Svelte component
*   **Proposed Changes**:
    *   In the existing `afterNavigate` (line 345): when `pwa.online`, call
        `saveRecent` for the current chapter URL without awaiting it.
    *   Add `beforeNavigate(({ to, cancel, type }) => { ... })`: when
        `!pwa.online`, `type === "link"` and `to` is internal, call
        `cancel()` and set `location.href = to.url.href` (Technical Plan
        part 5).
    *   When `!pwa.online`: skip the `api.github.com` comment count fetch, do
        not load Giscus, and show "Comments need a connection" in the
        comments area.
    *   Add `<DownloadDialog bind:this={downloadRef} ... />` next to the
        `Navbar`, and pass `openDownload={() => downloadRef?.open()}` to
        `Navbar` (file 1).

#### 14. `website/src/routes/(website)/download/+page.svelte` (Modify)

*   **Type / Scope**: Svelte page
*   **Proposed Changes**: when `!pwa.online`, show "Downloads need a
    connection" next to the EPUB links.

#### 15. EGM contracts (Modify)

*   **Type / Scope**: Documentation
*   **Proposed Changes**: update Interface, Invariants and Side Effects in
    [`website/README.md`](../../website/README.md) (service worker,
    manifest, icons, `check-pwa` script),
    [`website/src/lib/README.md`](../../website/src/lib/README.md)
    (`pwa.svelte.ts`),
    [`website/src/lib/reader/README.md`](../../website/src/lib/reader/README.md)
    (TOC renders client-only, `DownloadDialog`, `download.js`),
    [`website/src/routes/README.md`](../../website/src/routes/README.md),
    [`website/src/routes/(reader)/README.md`](../../website/src/routes/%28reader%29/README.md)
    (recent saving, offline navigation, offline comments),
    [`website/src/routes/(website)/README.md`](../../website/src/routes/%28website%29/README.md)
    (`/offline/`), and the Repository Blueprint in
    [`readme.md`](../../readme.md) (service worker in the build diagram, the
    "Check PWA output" CI step).

### Verification Plan

*   **Compilation/Build**:
    *   `cd website && npm run check`: no new errors.
    *   `cd website && npm run build` after the full `build_web.py` run: the
        build finishes, and the count of `build/read/**/index.html` files is
        the same as before Phase 1 (about 4,050).
*   **Unit Tests**: there is no test runner in `website/`.
    `npm run check-pwa` (file 9) holds the assert-based checks: the shell
    list, `parseDeps` on a real chapter page, `chapterUrls` ("Next 10" from
    the last chapter returns an empty list; a `section` returns all its
    chapters in `index` order), and `unreferenced` (a file shared by two
    entries stays after one entry is removed).
*   **Static Analysis & Linting**: `npm run check` (svelte-check). No linter
    is configured.
*   **Test Coverage Requirement**: none; the project has no coverage tool.
*   **E2E/Integration** (manual, `npm run preview`, Chrome DevTools
    Application panel, then once on an Android phone and an iPhone):
    *   CUJ 1: Lighthouse "Installable" passes; the install prompt shows the
        Seer icon; the Cache Storage has only `shell-<version>`.
    *   CUJ 2: open chapter 1, go offline, reload: chapter 1 shows. Online,
        open chapter 2 with "Next", go offline, open chapter 1 with "Prev"
        and chapter 2 from the table of contents: both show. Chapter 3
        shows the `/offline/` page.
    *   CUJ 3: "This volume" in `vol2` saves 269 chapters; offline, the
        first, a middle and the last chapter open with their images, by
        URL and by next/previous.
    *   CUJ 4: deploy two builds in a row to a Cloudflare Pages preview,
        with a changed chapter text. After the second deploy, all saved
        chapters open offline; online, the changed chapter shows the new
        text, and its snapshot is replaced; a reader in the middle of a
        chapter sees no reload.
    *   CUJ 5: "Remove" frees the storage; the figure falls; a recent
        chapter outside the removed volume still opens offline.
    *   Interrupted download: close the tab during a download, reopen,
        press the same download: it continues and does not fetch saved
        chapters again.
    *   Quota: DevTools "Simulate custom storage quota" at 20 MB, download a
        volume: the error shows and the saved chapters stay.
    *   First install: the Network panel shows no `/read/` and no
        `/assets/images/` request during install.
    *   iPhone: add to Home Screen, download 10 chapters in the installed
        app, airplane mode, open them.

*Drafted with EGM*
