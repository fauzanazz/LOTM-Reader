import gzip
import json
import os
import re
import shutil
import sys
import unicodedata
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

import frontmatter

GLOSSARY_PATH = Path("glossary/lotm.json")
OVERRIDES_PATH = Path("glossary/lotm.overrides.json")
OUTPUT_ROOT = Path("website/static/glossary/lotm")
TLS = {
    "webnovel": "./chapters/lotm/webnovel/",
    "oldtl": "./chapters/lotm/oldtl/",
}
BLOCK_SIZE = 25
SNIPPET_MAX = 180
AUDIT_EXAMPLES = 3
NEXT_NAME = re.compile(r"[ \t]+([A-Z]\w*)")

FOOTNOTE_DEF = re.compile(r"^\[\^[^\]]+\]:.*$", re.MULTILINE)
FOOTNOTE_REF = re.compile(r"\[\^[^\]]+\]")
IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)(\{[^}]*\})?")
ATTRIBUTES = re.compile(r"\{[.#][^}]*\}")
HTML_TAG = re.compile(r"<[^>]+>")
HEADING = re.compile(r"^#+[ \t]*", re.MULTILINE)
EMPHASIS = re.compile(r"[*_]")
LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
CHARACTER_IMAGE = re.compile(r"!\[([^\]]*)\]\([^)]*?images/(lotm/characters/(?:[^)/]+/)*([^)/]+))\.\w+\)")
IMAGE_PREFIX = "/assets/images/"


def plain_paragraphs(markdown):
    text = FOOTNOTE_DEF.sub("", markdown)
    text = IMAGE.sub("", text)
    text = FOOTNOTE_REF.sub("", text)
    text = LINK.sub(r"\1", text)
    text = HTML_TAG.sub("", text)
    text = ATTRIBUTES.sub("", text)
    text = HEADING.sub("", text)
    text = EMPHASIS.sub("", text)
    paragraphs = (re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n\s*\n", text))
    return [p for p in paragraphs if p]


def fold(word):
    return unicodedata.normalize("NFKD", word).encode("ascii", "ignore").decode().lower()


def is_other_name(word, own_tokens):
    w = fold(word)
    return not any(
        (len(w) >= 3 and (w.startswith(t) or t.startswith(w))) or SequenceMatcher(None, w, t).ratio() >= 0.75
        for t in own_tokens
    )


def load_overrides():
    if not OVERRIDES_PATH.exists():
        return {}
    return json.loads(OVERRIDES_PATH.read_text(encoding="utf-8"))


def apply_overrides(entries, overrides):
    drop = overrides.get("drop_forms", {})
    add = overrides.get("add_forms", {})
    images = overrides.get("images", {})
    unknown = (set(drop) | set(add) | {i for i in images.values() if i}) - {entry["id"] for entry in entries}
    if unknown:
        raise SystemExit(f"Unknown ids in {OVERRIDES_PATH}: {sorted(unknown)}")
    result = []
    for entry in entries:
        forms = [f for f in entry["forms"] if f not in drop.get(entry["id"], [])]
        forms += [f for f in add.get(entry["id"], []) if f not in forms]
        if forms:
            result.append(dict(entry, forms=forms))
    return result


def short_forms(entries):
    shorts = {}
    for entry in entries:
        own = {fold(t) for form in entry["forms"] for t in form.split()}
        for form in entry["forms"]:
            if " " not in form and any(len(other) > len(form) for other in entry["forms"]):
                shorts[form] = own
    return shorts


def make_pattern(entries, excluded):
    owners = {}
    for entry in entries:
        for form in entry["forms"]:
            owners[form] = entry["id"]
    for phrase in excluded:
        owners.setdefault(phrase, None)
    forms = sorted(owners, key=lambda f: (-len(f), f))
    alternation = "|".join(re.escape(f) for f in forms)
    return re.compile(rf"(?<!\w)(?:{alternation})(?!\w)"), owners


def make_snippet(paragraph, start, end):
    if len(paragraph) <= SNIPPET_MAX:
        return paragraph
    window = SNIPPET_MAX - 2
    centre = (start + end) // 2
    lo = max(0, min(centre - window // 2, len(paragraph) - window))
    hi = lo + window
    return ("…" if lo > 0 else "") + paragraph[lo:hi].strip() + ("…" if hi < len(paragraph) else "")


def load_chapters(path):
    master = os.path.join(path, "0000.md")
    if not os.path.exists(master):
        print(f"Skipping: {path} (0000.md missing)")
        return []
    chapters = []
    for file in sorted(os.listdir(path)):
        if not file.endswith(".md") or file == "0000.md":
            continue
        post = frontmatter.load(os.path.join(path, file))
        slug = post.metadata.get("slug")
        if not slug:
            continue
        chapters.append((int(slug), post.content))
    return chapters


def dump(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    path.write_text(text, encoding="utf-8")
    return len(text.encode("utf-8"))


def build_tl(tl, path, entries, overrides):
    out_dir = OUTPUT_ROOT / tl
    if out_dir.exists():
        shutil.rmtree(out_dir)
    pattern, owners = make_pattern(entries, overrides.get("exclude", []))
    shorts = short_forms(entries)
    rejected = {form: Counter() for form in shorts}
    lone = {form: [] for form in shorts}
    lone_count = Counter()
    mentions = {entry["id"]: [] for entry in entries}
    counts = {entry["id"]: [] for entry in entries}
    images = {entry["id"]: [] for entry in entries}
    image_owners = overrides.get("images", {})
    unmatched = set()
    blocks = {}
    for slug, content in sorted(load_chapters(path)):
        for match in CHARACTER_IMAGE.finditer(content):
            caption, subpath, stem = match.groups()
            entry_id = image_owners.get(stem, stem)
            if entry_id is None:
                continue
            if entry_id not in images:
                unmatched.add(stem)
                continue
            images[entry_id].append(
                {"src": f"{IMAGE_PREFIX}{subpath}.webp", "chapter": slug, "caption": EMPHASIS.sub("", caption).strip()}
            )
        found = {}
        per_chapter = Counter()
        for paragraph in plain_paragraphs(content):
            for match in pattern.finditer(paragraph):
                form = match.group()
                entry_id = owners[form]
                if entry_id is None:
                    continue
                if form in shorts:
                    following = NEXT_NAME.match(paragraph, match.end())
                    if following and is_other_name(following.group(1), shorts[form]):
                        rejected[form][f"{form} {following.group(1)}"] += 1
                        continue
                    lone_count[form] += 1
                    if len(lone[form]) < AUDIT_EXAMPLES and all(s != slug for s, _ in lone[form]):
                        lone[form].append((slug, make_snippet(paragraph, match.start(), match.end())))
                per_chapter[entry_id] += 1
                if entry_id not in found:
                    found[entry_id] = make_snippet(paragraph, match.start(), match.end())
        for entry_id in found:
            mentions[entry_id].append(slug)
            counts[entry_id].append(per_chapter[entry_id])
        if found:
            blocks.setdefault(slug // BLOCK_SIZE, {})[str(slug)] = found
    excluded = sorted(set(overrides.get("exclude", [])) | {p for c in rejected.values() for p in c})
    index = [
        dict(entry, mentions=mentions[entry["id"]], counts=counts[entry["id"]])
        | ({"images": images[entry["id"]]} if images[entry["id"]] else {})
        for entry in entries
        if mentions[entry["id"]]
    ]
    if unmatched:
        print(f"{tl}: character images without a glossary entry: {sorted(unmatched)}", file=sys.stderr)
    index_size = dump(out_dir / "index.json", {"entries": index, "exclude": excluded})
    sizes = [dump(out_dir / "snippets" / f"{block}.json", data) for block, data in sorted(blocks.items())]
    gzipped = [
        len(gzip.compress((out_dir / "snippets" / f"{block}.json").read_bytes())) for block in blocks
    ]
    print(
        f"{tl}: {len(index)}/{len(entries)} entries with mentions, {len(excluded)} excluded phrases, "
        f"index.json {index_size} B, {len(sizes)} snippet files, total {sum(sizes)} B, "
        f"max {max(sizes, default=0)} B (gzip max {max(gzipped, default=0)} B)",
        file=sys.stderr,
    )
    names = {form: entry for entry in entries for form in entry["forms"]}
    return [
        {
            "id": names[form]["id"],
            "name": names[form]["name"],
            "form": form,
            "lone": lone_count[form],
            "rejected": dict(rejected[form].most_common()),
            "examples": [{"slug": s, "text": t} for s, t in lone[form]],
        }
        for form in sorted(shorts, key=lambda f: -sum(rejected[f].values()))
        if rejected[form]
    ]


def main():
    overrides = load_overrides()
    entries = apply_overrides(json.loads(GLOSSARY_PATH.read_text(encoding="utf-8")), overrides)
    print(f"Glossary entries: {len(entries)}", file=sys.stderr)
    audits = {}
    for tl, path in TLS.items():
        if not os.path.exists(path):
            print(f"Skipping: {path} (Not found)", file=sys.stderr)
            continue
        audits[tl] = build_tl(tl, path, entries, overrides)
    if "--audit" in sys.argv[1:]:
        print(json.dumps(audits, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
