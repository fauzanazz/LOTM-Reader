# Donate Page (`/donate/`)

## Overview

Static support page: Patreon, gift-card/Steam options, email contact and crypto wallet addresses with copy buttons.

## Interface

- [`+page.svelte:btc`](+page.svelte), [`+page.svelte:eth`](+page.svelte), [`+page.svelte:sol`](+page.svelte) — hard-coded wallet addresses rendered in the crypto list.
- [`+page.svelte:copy`](+page.svelte) — copies a value to the clipboard and flashes "Copied to Clipboard!" on the clicked element for 1.5 s.

## Invariants

- None

## Side Effects

- Writes to the system clipboard via `navigator.clipboard.writeText` ([`+page.svelte:copy`](+page.svelte)).

## Verification

- Run: `cd website && npm run check` (svelte-kit sync + svelte-check; no test script exists in [`../../../../package.json:scripts`](../../../../package.json)).
