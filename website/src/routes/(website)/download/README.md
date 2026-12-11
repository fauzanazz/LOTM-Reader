# Download Page (`/download/`)

## Overview

Offline-archive page: pick a book, then download each translation's EPUB in "standard" or "legacy" format from the latest GitHub release.

## Interface

- [`+page.svelte:archives`](+page.svelte) — static data keyed by `lotm` / `coi`: `title`, `id`, `coverColor`, and `tls[]` with `name`, `translator`, `description`, `downloads.standard`, `downloads.legacy`.
- [`+page.svelte:selectedBook`](+page.svelte) / [`+page.svelte:activeData`](+page.svelte) — selected book and its archive entry (legacy `$:` reactive statement).

## Invariants

- Download URLs point to `https://github.com/Bittu5134/LOTM-Reader/releases/latest/download/<file>.epub`; the file names must match the EPUB assets attached to the latest release.

## Side Effects

- None (plain outbound links).

## Verification

- Run: `cd website && npm run check` (svelte-kit sync + svelte-check; no test script exists in [`../../../../package.json:scripts`](../../../../package.json)).
