# scripts

## Overview

Standalone Python build and automation scripts run from the repository root by GitHub Actions. They turn the
Markdown chapters in `chapters/` and the illustrations in `images/` into two outputs: EPUB books and the
SvelteKit reader pages. A glossary pair fetches LOTM wiki entries and indexes their mentions per chapter. One more
script relays GitHub Discussion comments to Discord. The scripts do not import
each other. Every path is relative to the current working directory, so run them from the repo root
(`python scripts/<name>.py`); [`discussion.py`](discussion.py) is the exception — it uses no repo-relative
paths and only reads `$GITHUB_EVENT_PATH`.

The steps are separate workflows with separate triggers; nothing chains them:

1. Images: [`optimize_images.py`](optimize_images.py)
   ([`../.github/workflows/process-images.yml`](../.github/workflows/process-images.yml)) — runs on pushes to
   `images/**` or manually (`workflow_dispatch`). It installs only ImageMagick and no Python packages.
2. EPUB: [`images_epub.py`](images_epub.py), then [`build_epub.py`](build_epub.py)
   ([`../.github/workflows/generate-epub.yml`](../.github/workflows/generate-epub.yml)) — monthly cron
   (`0 0 1 * *`) or manual.
3. Website: [`build_web.py`](build_web.py), then [`build_glossary.py`](build_glossary.py)
   ([`../.github/workflows/deploy-website.yml`](../.github/workflows/deploy-website.yml)) — twice-monthly cron
   (`0 0 1,15 * *`) or manual.
4. Glossary source: [`fetch_glossary.py`](fetch_glossary.py) — run manually, not by any workflow; its committed
   output [`../glossary/lotm.json`](../glossary/lotm.json) is the input of [`build_glossary.py`](build_glossary.py).
5. Discussions: [`discussion.py`](discussion.py)
   ([`../.github/workflows/discussions.yml`](../.github/workflows/discussions.yml)) — runs on the
   `discussion_comment` event.

[`optimize_images.py`](optimize_images.py) runs only in `process-images.yml`; neither `generate-epub.yml` nor
`deploy-website.yml` runs it.

External tools: `pandoc` (EPUB and HTML conversion) and ImageMagick `magick` (image conversion). Python packages
are installed per workflow, not from a requirements file: `generate-epub.yml` installs `python-frontmatter` and
`pyyaml` (no script imports `yaml` directly; `python-frontmatter` pulls it in), `deploy-website.yml` installs
`python-frontmatter` and `imagesize`, `discussions.yml` installs `requests` and `better_profanity`, and
`process-images.yml` installs none.

### Inputs and outputs

| Script | Reads | Writes |
| --- | --- | --- |
| [`optimize_images.py`](optimize_images.py) | `./images/**` (`.jpg .jpeg .png .tiff .webp .avif`) | `./images/**` in place (`.webp`; deletes the originals) |
| [`images_epub.py`](images_epub.py) | `./images/**/*.webp` | `./images_default/**` (`.webp`), `./images_legacy/**` (`.jpg`) |
| [`build_epub.py`](build_epub.py) | `./chapters/{lotm/webnovel,lotm/oldtl,coi/webnovel}/*.md`, `./images_default`, `./images_legacy`, [`epub.css`](epub.css) | `./epub/*.epub` and the temporary `./epub/*.md` |
| [`build_web.py`](build_web.py) | the same three chapter dirs, [`../website/src/lib/reader/template.svelte`](../website/src/lib/reader/template.svelte), `website/static/assets/images` (for image sizes) | `website/src/routes/(reader)/read/<book>/<tl>/<slug>/+page.svelte`, [`../website/src/lib/meta.json`](../website/src/lib/meta.json) |
| [`fetch_glossary.py`](fetch_glossary.py) | the Fandom wiki MediaWiki API (`lordofthemysteries.fandom.com/api.php`), `./chapters/lotm/webnovel/*.md` (common-word test) | [`../glossary/lotm.json`](../glossary/lotm.json) (overwritten) |
| [`build_glossary.py`](build_glossary.py) | [`../glossary/lotm.json`](../glossary/lotm.json), [`../glossary/lotm.overrides.json`](../glossary/lotm.overrides.json), `./chapters/lotm/{webnovel,oldtl}/*.md` | `website/static/glossary/lotm/<tl>/index.json`, `website/static/glossary/lotm/<tl>/snippets/<slug // 25>.json` (gitignored); with `--audit`, a JSON report on stdout (logs go to stderr) |
| [`discussion.py`](discussion.py) | the `$GITHUB_EVENT_PATH` JSON, a remote profanity list | GitHub GraphQL (comment patch), Discord webhook |

## Interface

- [`optimize_images.py:run_pipeline`](optimize_images.py): entry point. Walks `SOURCE_DIR` (`./images`) and queues
  only files ending in `valid_exts` (`.jpg .jpeg .png .tiff .webp .avif`) for `process_image` in a
  `ProcessPoolExecutor`; other files are ignored. A missing `./images` logs an error and returns normally
  (exit 0).
- [`optimize_images.py:get_clean_filename`](optimize_images.py): drops the extension, keeps only `[a-zA-Z0-9_]`,
  truncates to 30 chars (falls back to `img`), and adds `.webp`.
- [`optimize_images.py:process_image`](optimize_images.py): renames a `.webp` file to its clean name, or converts
  any other format with `magick` (quality 85, `webp:method=6`, `-strip`).
- [`images_epub.py:run_pipeline`](images_epub.py): entry point. Walks `SOURCE_DIR` for `.webp` files and runs
  `process_image_suite` in parallel.
- [`images_epub.py:process_image_suite`](images_epub.py): writes a `1600x1600>` quality-85 `-strip` WebP to
  `WEBP_DIR` and a grayscale, progressive, quality-70 `800x800>` JPEG (`-gamma 1.1`, `-strip`) to `JPEG_DIR`.
  Keeps the relative subpath.
- [`build_epub.py`](build_epub.py) (top-level script, no functions): for each chapter dir, merges the chapters in
  memory into the master document loaded from `0000.md` — `0000.md` is never written; the only Markdown written
  is the temporary `./epub/<bookID>_<tl>_<type>.md` — and runs `pandoc` once per build type, `Default` (epub3,
  WebP) and `Legacy` (epub2, JPEG), with `--toc --toc-depth=3 --split-level=2 --epub-title-page=false`. Each
  chapter is followed by an injected `Read Comments` link to
  `https://github.com/Bittu5134/LOTM-Reader/discussions/<discussion>` and a Discord invite link. `{{DATE}}` is
  formatted `%B %d, %Y`.
- [`build_web.py:main`](build_web.py): async entry point. Indexes the chapters, writes `meta.json` before any
  chapter is converted, and converts every chapter concurrently (`MAX_CONCURRENT_TASKS = 75`), logging progress
  every 50 chapters.
- [`build_web.py:convert_chapter`](build_web.py): pipes Markdown through `pandoc -f markdown -t html` (pandoc
  stderr is only logged, never fatal) and fills the Svelte template placeholders `<!-- [DATA] -->`,
  `// [METADATA]` (becomes `let ch_meta = {...}`) and `// [IMG_IMPORT]` (removed).
- [`build_web.py:process_html_images`](build_web.py): rewrites `<img src>` to
  `IMG_PUBLIC_PREFIX/<subpath>.webp` (`/assets/images/...`) and adds `width` and `height`, read from
  `IMG_STORAGE_DIR`.
- [`build_web.py:gh_log`](build_web.py), [`build_web.py:gh_group`](build_web.py),
  [`build_web.py:gh_endgroup`](build_web.py): GitHub Actions log helpers — `gh_log` here is a bare `print`,
  with grouping in separate functions. [`images_epub.py:gh_log`](images_epub.py) and
  [`optimize_images.py:gh_log`](optimize_images.py) are *not* equivalent copies: each is a single function
  taking a `type` argument (`group`, `endgroup`, `error`, `info`) that prints with `flush=True`;
  [`images_epub.py:gh_log`](images_epub.py) also computes an unused emoji-stripped `safe_msg`.
- [`discussion.py:main`](discussion.py): entry point for a GitHub `discussion_comment` event.
- [`fetch_glossary.py:main`](fetch_glossary.py): manual entry point (stdlib only). Walks the wiki category trees
  (characters: `Book One Characters`; locations: `Locations`; items: `Sealed Artifacts` and `Items`; organizations:
  `Organizations`) with a visited set, skipping categories matched by `EXCLUDED_CATEGORY`. A page in several types
  gets the first of character, organization, location, item (`PRIORITY`).
- [`fetch_glossary.py:exclusion_reason`](fetch_glossary.py): drops subpages (`/` in title), `List of` pages,
  redirects, disambiguations, pages whose infobox `novel =` cites only `{{Cite Book|2|…}}`, and pages with a
  `theme = Book2` infobox and no Book 1 citation.
- [`fetch_glossary.py:fetch_summary`](fetch_glossary.py): `action=parse&section=0`, then
  [`fetch_glossary.py:LeadParser`](fetch_glossary.py) keeps only `<p>` text outside infoboxes, tables, quotes,
  references and lists; [`fetch_glossary.py:trim_summary`](fetch_glossary.py) cuts at a sentence end within 600
  characters.
- [`fetch_glossary.py:derived_first_name`](fetch_glossary.py): characters with a 2–3 token name get their first
  token as an extra form, unless it is a stopword or title, or the name contains a lowercase word.
  [`fetch_glossary.py:is_common_word`](fetch_glossary.py) drops any single-word form whose lowercase appears more
  than 3 times in the webnovel corpus. Forms shared with another entry are dropped, and wiki aliases are never
  used.
- [`build_glossary.py:build_tl`](build_glossary.py): per translation, matches one case-sensitive alternation of all
  forms and `exclude` phrases (longest first, word boundaries) over each chapter's plain-text paragraphs
  ([`build_glossary.py:plain_paragraphs`](build_glossary.py)) and writes `index.json` (entries with at least one
  mention, plus `mentions` slugs and matching per-chapter `counts`, and a top-level `exclude` list) and one snippet file per 25 slugs. Chapter
  selection mirrors [`build_web.py:main`](build_web.py): `0000.md` and chapters without `slug` are skipped.
- Short-form context rule ([`build_glossary.py:short_forms`](build_glossary.py),
  [`build_glossary.py:is_other_name`](build_glossary.py)): a one-word form of an entry that also has a longer form
  (`Patrick` of `Patrick Bryan`) is not counted when the next word on the same line is a capitalized word that is
  not close to one of the entry's own name words (`Patrick Jason`, `Roselle Memorial`). Close = same after accent
  folding, a prefix of 3+ letters, or a `difflib` ratio of at least 0.75 (`Pellè`, `Mayer`, `Stevens`). Each
  rejected phrase goes into `exclude`, so [`../website/src/lib/glossary.ts`](../website/src/lib/glossary.ts) skips
  the same spans when it highlights.
- [`build_glossary.py:apply_overrides`](build_glossary.py): reviewed decisions from
  [`../glossary/lotm.overrides.json`](../glossary/lotm.overrides.json): `drop_forms` and `add_forms`
  (`{ "<entry id>": ["Form", ...] }`), `exclude` (phrases never matched) and `images`
  (`{ "<image file stem>": "<entry id>" | null }`). An unknown entry id stops the build. The file is applied at
  build time, so a new wiki fetch does not lose it.
- Character images: [`build_glossary.py:build_tl`](build_glossary.py) finds each `images/lotm/characters/**`
  image in the chapter Markdown and adds `images: [{ src, chapter, caption }]` to the entry whose id equals the
  file stem (or the id that `images` maps it to; `null` skips it). `src` is the `/assets/images/...webp` path that
  [`build_web.py:process_html_images`](build_web.py) also uses. The reader shows the newest image with
  `chapter` ≤ the current chapter, so an image unlocks at the chapter where the novel shows it. Stems with no
  entry and no `images` key are logged to stderr.
- `--audit`: prints, per translation, each short form with rejected contexts, its count of accepted ("lone") uses
  and up to 3 example snippets, for a manual review that ends in the overrides file.
- [`build_glossary.py:make_snippet`](build_glossary.py): the first matching paragraph per entry per chapter,
  trimmed to at most 180 characters around the match with `…` at cut ends.
- [`epub.css`](epub.css): stylesheet passed to pandoc with `--css` by [`build_epub.py`](build_epub.py). Style
  asset only, no code.

## Invariants

- Run every script from the repository root. All paths are relative to the CWD, for example
  [`build_epub.py:paths`](build_epub.py), [`build_web.py:TEMPLATE_PATH`](build_web.py),
  [`optimize_images.py:SOURCE_DIR`](optimize_images.py), and the
  `--css ./scripts/epub.css` argument in [`build_epub.py:cmd`](build_epub.py). [`discussion.py`](discussion.py)
  uses no repo-relative paths, so its working directory does not matter.
- Each chapter dir must contain a master `0000.md` whose front matter has `metaBook` and `metaTl`
  ([`build_epub.py:masterMD`](build_epub.py), [`build_web.py:main`](build_web.py)).
  [`build_web.py:main`](build_web.py) lowercases `metaTl`, so `OldTL` becomes `oldtl` in output paths and
  `meta.json`. [`build_epub.py`](build_epub.py) also needs `title[0].text`. Its body holds
  `<!-- [<section>] -->` placeholders and `{{DATE}}` and `{{TYPE}}` tokens. A section placeholder with no
  matching chapters stays unreplaced in the output.
- Chapter front matter: [`build_epub.py`](build_epub.py) requires `section`, `index` (int-castable) and
  `discussion` (a GitHub discussion number). [`build_web.py:main`](build_web.py) skips any chapter without a
  `slug`, so `slug` decides whether a chapter page is generated.
- Run [`images_epub.py`](images_epub.py) before [`build_epub.py`](build_epub.py). The EPUB build swaps the
  `../../../images` prefix for `./images_default` or `./images_legacy` and needs
  `<img_folder>/<bookID>/cover<ext>` ([`build_epub.py:cmd`](build_epub.py)).
- [`build_epub.py`](build_epub.py) rewrites every `.jpg`, `.jpeg`, `.png` and `.webp` substring in the merged text
  to the target image extension. Chapter prose containing those strings will be altered.
- [`images_epub.py:run_pipeline`](images_epub.py) only picks up `.webp`, so [`optimize_images.py`](optimize_images.py)
  must run on `./images` first.
- [`build_web.py:process_html_images`](build_web.py) expects WebP copies of the images under
  `website/static/assets/images/<same subpath>`. A missing file only logs `::warning::` and the tag gets no size.
- [`build_web.py:main`](build_web.py) exits 1 if `template.svelte` is missing. A chapter dir that does not exist
  or has no `0000.md` is skipped. In [`build_epub.py`](build_epub.py) neither case is skipped: a missing chapter
  dir raises `FileNotFoundError` at `os.listdir`, and a missing `0000.md` raises `FileNotFoundError` at
  `frontmatter.load`.
- [`build_web.py:main`](build_web.py) strips one leading `#` from Markdown headings that start with `##` or more
  (`re.sub(r"^#(#+)", r"\1", …)`) before conversion.
- [`fetch_glossary.py`](fetch_glossary.py) makes network calls (User-Agent set, 0.15 s delay, 4 worker threads) and
  takes a few minutes; run it by hand and review the diff of [`../glossary/lotm.json`](../glossary/lotm.json)
  before committing. [`build_glossary.py`](build_glossary.py) needs that file and `python-frontmatter`.
- [`discussion.py:main`](discussion.py) exits 1 if `DISCORD_MAIN`, `GITHUB_TOKEN` or `GITHUB_EVENT_PATH` is
  missing, if the event file itself is not found, or if the event JSON lacks `comment`, `discussion`,
  `comment["body"]` or `comment["node_id"]`.

## Side Effects

- [`optimize_images.py:process_image`](optimize_images.py) changes `./images` for good: it renames files and
  deletes each non-WebP original after a successful `magick` conversion. Two names that clean to the same string
  overwrite each other.
- [`images_epub.py:process_image_suite`](images_epub.py) creates or overwrites files under `./images_default` and
  `./images_legacy`.
- [`build_epub.py`](build_epub.py) creates `./epub/` and writes `<title> - <tl> [Default|Legacy].epub` plus a
  temporary `<bookID>_<tl>_<type>.md`, which is never deleted. It runs `pandoc` with `check=True` and fails on the
  first error.
- [`build_web.py:main`](build_web.py) deletes `website/src/routes/(reader)/read/` with `shutil.rmtree`, regenerates
  one `+page.svelte` per chapter, and overwrites `website/src/lib/meta.json` (`{bookID: {tl: [chapter
  front matter...]}}`).
- [`fetch_glossary.py:main`](fetch_glossary.py) overwrites [`../glossary/lotm.json`](../glossary/lotm.json).
- [`build_glossary.py:build_tl`](build_glossary.py) deletes and regenerates `website/static/glossary/lotm/<tl>/` for
  each translation present.
- [`discussion.py:main`](discussion.py) fetches the profanity list from a raw file in the sibling
  `Bittu5134/ORV-Reader` repository (`PROFANITY_URL`), adds `CUSTOM_TRIGGERS`
  (`spoiler spoil bittu realnpc`) to it, and drops anything in `WHITELIST`. If the fetch fails, returns
  non-200, or raises, it loads only `CUSTOM_TRIGGERS`. If the comment contains pseudo-tags outside the
  `ALLOWED_TAGS` allowlist — HTML comments are exempt — it escapes them as `\<tag\>` and patches the comment
  through the GitHub GraphQL `updateDiscussionComment` mutation; a failed patch is only printed. Before posting,
  it strips HTML comments, rewrites `>text` to `> text`, turns `# Header` lines into `**Header**`, and attaches
  the first Markdown or HTML image URL as `embed.image`. It then always POSTs an embed (title, URL, author,
  colour `0xFF865B`) to the Discord webhook, pinging the hardcoded moderator ID `||<@818428347151024199>||` when
  the profanity or spoiler triggers match. A failed Discord POST is only printed; the script exits 0 either way.

## Verification

- Run: `cd website && npm run check`. No Python tests or test runner exist for these scripts. Smoke check by
  running a script from the repo root (for example `python scripts/build_web.py`, then `cd website && npm run check`).
