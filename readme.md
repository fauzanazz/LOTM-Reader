![title image](.github/banner.jpg)

# LOTM-Reader

**LOTM-Reader** is a fan-made project hosting unofficial fan translations of the popular webnovel ***Lord of the Mysteries!***

🌐: [beyonder.pages.dev](https://beyonder.pages.dev) \
📥: [Download EPUBs](https://beyonder.pages.dev/download/) \
⭐: Don't forget to star this repository!

[![GitHub Actions Workflow Status](https://img.shields.io/github/actions/workflow/status/Bittu5134/LOTM-Reader/deploy-website.yml?branch=main&style=flat-square)](https://img.shields.io/github/actions/workflow/status/bittu5134/lotm-reader/deploy-website.yml?style=flat-square)
![GitHub Discussions](https://img.shields.io/github/discussions/Bittu5134/LOTM-Reader?style=flat-square)
![GitHub Repo stars](https://img.shields.io/github/stars/Bittu5134/LOTM-Reader?style=flat-square)

---

## 📖 About LOTM

**Lord of the Mysteries (LOTM)** is a masterpiece of steampunk, fantasy, and eldritch horror following Zhou Mingrui, who transmigrates into the body of Klein Moretti in a Victorian-era world filled with machinery, cannons, and Beyonders. The series includes:

![Dynamic JSON Badge](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fgithub.com%2FBittu5134%2FLOTM-Reader%2Fraw%2Frefs%2Fheads%2Fmain%2Fwebsite%2Fsrc%2Flib%2Fmeta.json&query=%24.lotm.webnovel.length&suffix=%20Chapters&style=flat-square&label=LOTM) \
![Dynamic JSON Badge](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fgithub.com%2FBittu5134%2FLOTM-Reader%2Fraw%2Frefs%2Fheads%2Fmain%2Fwebsite%2Fsrc%2Flib%2Fmeta.json&query=%24.coi.webnovel.length&suffix=%20Chapters&style=flat-square&label=COI&color=e87952) 

Learn more about the author, **Cuttlefish That Loves Diving**:

[![Qidian Profile](https://img.shields.io/badge/Qidian-Profile-BD2C00?style=for-the-badge&logo=book&logoColor=white)](https://my.qidian.com/author/4362088) \
[![Author Weibo](https://img.shields.io/badge/Author%20Cuttlefish-red?style=for-the-badge&logo=sinaweibo&logoColor=white)](https://www.weibo.com/u/3898277412)

---

## ✨ Features

* **Custom Themes:** Multiple themes to fit the atmosphere of the stories.
* **High-Quality Illustrations:** Official art and community-curated illustrations have been added to the site to enhance immersion.
* **Reader Settings:** Customize your reading experience with adjustable font size, line height, and more.
* **EPUB Downloads:** Download the complete volumes as EPUB files for offline reading on your Kindle, Kobo, or phone.
* **Community Driven:** The website is built with the latest fan translations and can be edited by the community. That includes you, too!
* **Privacy Focused:** The website does **NOT** have any kind of trackers or ads. We prefer the purity of the Beyonder characteristics.

---

## 🤝 Contributing

We welcome contributions from the community! Whether it's fixing typos, improving formatting, or adding new features.

- [**Contribution Guide**](./contributing.md).

Have questions? Join our [Discord Server](https://discord.gg/XmzJVsyuTQ).

---

## 📥 Download EPUBs

You can download the complete volumes as EPUB files for offline reading. All EPUBs include high-quality illustrations and are compatible with most e-readers.

📚 **[Go to Download Page](https://beyonder.pages.dev/download/)**

---

## Official Links

### Novel

* [Official English Translation (Webnovel)](https://www.webnovel.com/book/lord-of-mysteries_110227330062345055)

### Circle of Inevitability

* [Book 2 English (Webnovel)](https://www.webnovel.com/book/lord-of-mysteries-2-circle-of-inevitability_25759730405792805)

### Donghua (Anime)

* [WeTV Trailer](https://wetv.vip/en/play/7o961rwa3bmfgob-Lord_of_Mysteries)
* [Anilist Entry](https://anilist.co/anime/137667/Guimi-Zhi-Zhu)
* [MyAnimeList Entry](https://myanimelist.net/anime/49818/Guimi_Zhi_Zhu__Xiaochou_Pian)

---

## 💖 Support the Project

If you enjoy LOTM-Reader and would like to support the project server costs, you can donate using **Crypto**, **Gift Cards**, or **Steam games**.

**[Visit Donation Page](https://beyonder.pages.dev/donate.html)**

You can also contact me directly via Discord **@bittu5134** or email [ssr7a5134@gmail.com](mailto:ssr7a5134@gmail.com).

---

## 📜 Sources

The content is sourced from fan translations and online communities, including:

[![Fandom Wiki](https://img.shields.io/badge/WIKI-%23032133?style=for-the-badge&logo=fandom&logoColor=fff)](https://lordofthemysteries.fandom.com/wiki/Lord_of_the_Mysteries_Wiki)
[![Reddit](https://img.shields.io/badge/Reddit-FF4500?style=for-the-badge&logo=reddit&logoColor=white)](https://www.reddit.com/r/LordofTheMysteries/)
[![Discord](https://img.shields.io/badge/Official%20Discord-5865F2?style=for-the-badge&logo=discord&logoColor=white)](https://discord.gg/lordofthemysteries)

---

## ⚖️ Legal Information

**We do not own the rights to the original novel.** All translations available on this page are fan translations sourced from the public Internet.

Support the creator, **Cuttlefish That Loves Diving**, by purchasing official releases through the links above.

* **[View Full License & Credits](./license.md)** - Includes art credits and DMCA info.
* **[Source Code License](./license.md#-website-code-license)** - MIT License for the website engine.

For any inquiries, reach out via email at <a href="mailto: ssr7a5134@gmail.com">ssr7a5134@gmail.com</a>.

---

## 🧭 Repository Blueprint

This section is the EGM contract for developers and AI agents. The text above is the project description for readers.

### System Overview

The repository is a static reader for fan translations of *Lord of the Mysteries* (`lotm`) and *Circle of Inevitability* (`coi`). Markdown chapters in `chapters/` and illustrations in `images/` are the source content. Python scripts in `scripts/` turn the content into SvelteKit chapter pages and EPUB files. The SvelteKit site in `website/` is fully prerendered and deployed to Cloudflare Pages. GitHub Actions workflows in `.github/workflows/` run every pipeline.

```mermaid
flowchart LR
  chapters["chapters/*/*/NNNN.md"] --> build_web["scripts/build_web.py"]
  images["images/"] --> optimize["scripts/optimize_images.py"] --> images
  images -->|"deploy-website.yml xcopy"| static["website/static/assets/images"]
  static --> build_web
  build_web --> routes["website/src/routes/(reader)/read/**"]
  build_web --> meta["website/src/lib/meta.json"]
  routes --> site["npm run build → website/build/"]
  meta --> site
  site -->|"wrangler pages deploy"| pages["Cloudflare Pages (beyonder)"]
  images --> images_epub["scripts/images_epub.py"] --> imgout["images_default/, images_legacy/"]
  chapters --> build_epub["scripts/build_epub.py"]
  imgout --> build_epub
  build_epub --> epub["epub/*.epub → GitHub Release"]
  comment["GitHub Discussion comment"] -->|"discussions.yml"| discussion["scripts/discussion.py"]
  discussion -->|"GraphQL updateDiscussionComment"| comment
  discussion -->|"webhook DISCORD_MAIN"| discord["Discord"]
```

### Subdirectories & System Boundaries

- `scripts/`: [./scripts/README.md](./scripts/README.md) - Python build and automation scripts: image optimization, EPUB image sets, EPUB build with pandoc, website page generation, and the Discord discussion bridge.
- `website/`: [./website/README.md](./website/README.md) - SvelteKit 2 / Svelte 5 static site (adapter-static, Tailwind v4, daisyUI). It consumes the pages and `meta.json` that `scripts/build_web.py` generates.
- `chapters/` - Content only, no contract. Markdown chapters per book and translation (`lotm/webnovel`, `lotm/oldtl`, `coi/webnovel`). Each folder has a `0000.md` front-matter file.
- `images/` - Content only, no contract. Illustrations per book (`lotm/`, `coi/`).
- `.github/workflows/` - CI only, no contract. `deploy-website.yml`, `generate-epub.yml`, `process-images.yml`, `discussions.yml`.

### Global Invariants

- Run every script from the repository root. All script paths are relative to the working directory (`scripts/build_web.py:TEMPLATE_PATH`, `scripts/build_epub.py`).
- `scripts/build_web.py` must run before `npm run build`. The generated `website/src/routes/(reader)/read/**` pages and `website/src/lib/meta.json` are build output; do not edit them by hand. `read/**` is git-ignored.
- `images/` must be copied to `website/static/assets/images/` before `scripts/build_web.py` runs, because it reads image sizes from there (`deploy-website.yml` step "Sync Images to Static", `scripts/build_web.py:process_html_images`). `website/static/assets/images/**` is git-ignored, so every checkout needs this copy step.
- EPUB order: `scripts/images_epub.py` runs before `scripts/build_epub.py` (`generate-epub.yml`). `scripts/images_epub.py` reads only `.webp` files, which `scripts/optimize_images.py` produces.
- The book slugs `lotm` and `coi` and the translation keys `webnovel` and `oldtl` must match across `chapters/`, `meta.json`, and `website/src/routes/(website)/book/[book]/+page.svelte:bookConfigs`.
- The EPUB file names in `website/src/routes/(website)/download/+page.svelte:archives` must match the assets of the latest GitHub release.
- All site URLs end in a slash (`website/src/routes/+layout.ts:trailingSlash`); relative page links depend on it.

### Global Side Effects

- `deploy-website.yml` deploys `website/build/` to Cloudflare Pages project `beyonder` with the secrets `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`.
- `generate-epub.yml` creates a GitHub Release `v<YYYY.MM.DD>` with `epub/*.epub`.
- `process-images.yml` rewrites files in `images/` (`scripts/optimize_images.py` renames files and deletes non-WebP originals) and auto-commits them.
- `discussions.yml` runs `scripts/discussion.py`, which can edit GitHub Discussion comments and posts to the Discord webhook `DISCORD_MAIN`.
- The reader fetches discussion data from `api.github.com` and stores settings and progress in browser `localStorage`.

### System Verification

- Run: `cd website && npm run check`
- No test suite exists for `scripts/`.

---

## ⭐ Star History

<a href="https://www.star-history.com/#Bittu5134/LOTM-Reader&Date">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=Bittu5134/LOTM-Reader&type=Date&theme=dark" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/svg?repos=Bittu5134/LOTM-Reader&type=Date" />
   <img alt="Star History Chart" src="https://api.star-history.com/svg?repos=Bittu5134/LOTM-Reader&type=Date" />
 </picture>
</a>

<a href="https://github.com/Bittu5134/LOTM-Reader/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=Bittu5134/LOTM-Reader" />
</a>
