# Book Index Page (`/book/`)

## Overview

Book picker: two 3D-hover cover cards linking to the per-book detail pages.

## Interface

- [`+page.svelte`](+page.svelte) — renders covers `imgLOTM` and `imgCOI` (enhanced images from `$lib/assets`) linking to `./lotm` and `./coi`, below [`../../../lib/ContinueReading.svelte`](../../../lib/ContinueReading.svelte).
- [`[book]/README.md`](%5Bbook%5D/README.md) — dynamic per-book detail page (`/book/[book]/`).

## Invariants

- The set of linked books (`lotm`, `coi`) must match the keys of [`[book]/+page.svelte:bookConfigs`](%5Bbook%5D/%2Bpage.svelte) and the top-level keys of [`../../../lib/meta.json`](../../../lib/meta.json).

## Side Effects

- None

## Verification

- Run: `cd website && npm run check` (svelte-kit sync + svelte-check; no test script exists in [`../../../../package.json:scripts`](../../../../package.json)).
