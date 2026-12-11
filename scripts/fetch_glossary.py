import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path

API = "https://lordofthemysteries.fandom.com/api.php"
WIKI = "https://lordofthemysteries.fandom.com/wiki/"
USER_AGENT = "LOTM-Reader glossary fetch/1.0 (https://github.com/Bittu5134/LOTM-Reader)"
DELAY = 0.5
WORKERS = 1
BATCH = 50

CORPUS_DIR = Path("chapters/lotm/webnovel")
OUTPUT_PATH = Path("glossary/lotm.json")

ROOTS = {
    "character": ["Category:Book One Characters"],
    "location": ["Category:Locations"],
    "item": ["Category:Sealed Artifacts", "Category:Items"],
    "organization": ["Category:Organizations"],
}
PRIORITY = ["character", "organization", "location", "item"]
EXCLUDED_CATEGORY = re.compile(
    r"Book Two|Confidential Information|Image|Gallery|List|Donghua|Manhua|Disambiguation|Meta|Template",
    re.IGNORECASE,
)
SUMMARY_MAX = 600

STOPWORDS = {
    "Mr", "Mrs", "Miss", "Ms", "Dr", "Old", "The", "Saint", "Lord", "Lady", "Sir", "King", "Queen",
    "Prince", "Princess", "Duke", "Duchess", "Earl", "Count", "Baron", "Emperor", "Empress",
    "Captain", "General", "Colonel", "Major", "Admiral", "Sergeant", "Professor", "Doctor",
    "Father", "Mother", "Brother", "Sister", "Uncle", "Aunt", "Master", "Madam", "Madame",
    "Bishop", "Cardinal", "Pope", "Pastor", "Chief", "Elder", "Great", "High", "Holy", "Grand",
    "Little", "Young", "God", "Goddess", "Angel", "Saint", "Sainte", "Hidden", "First", "Second",
}

SKIP_TAGS = {"aside", "table", "sup", "style", "script", "figure", "ul", "ol", "dl", "h2", "h3", "h4"}
SKIP_CLASSES = re.compile(
    r"quote|tabs|dropdown|toc|navbox|reference|spoiler|notice|infobox|gallery|thumb|caption|error|hatnote|dablink|mbox",
    re.IGNORECASE,
)
BLOCK_TAGS = {"p", "div", "li"}
VOID_TAGS = {"br", "img", "hr", "input", "meta", "link", "wbr"}
IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
CJK_PARENS = re.compile(r"\s*\([^()]*[\u3000-\u9fff\uff00-\uffef][^()]*\)")
SENTENCE_SPLIT = re.compile(
    r"(?<=[.!?])(?<!\bMr\.)(?<!\bMrs\.)(?<!\bDr\.)(?<!\bSt\.)(?<!\bJr\.)(?<!\bSr\.)(?<!\bNo\.)[\"”’']?\s+(?=[A-Z“\"'‘])"
)


def api(params):
    query = urllib.parse.urlencode(params | {"format": "json", "formatversion": "2"})
    request = urllib.request.Request(f"{API}?{query}", headers={"User-Agent": USER_AGENT})
    for attempt in range(6):
        try:
            time.sleep(DELAY)
            with urllib.request.urlopen(request, timeout=60) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            if attempt == 5:
                raise
            time.sleep(int(error.headers.get("Retry-After") or 30 * (attempt + 1)))
        except Exception:
            if attempt == 5:
                raise
            time.sleep(5 * 2**attempt)


def category_members(category):
    pages, subcategories, cont = [], [], {}
    while True:
        data = api(
            {
                "action": "query",
                "list": "categorymembers",
                "cmtitle": category,
                "cmlimit": "500",
                "cmtype": "page|subcat",
            }
            | cont
        )
        for member in data.get("query", {}).get("categorymembers", []):
            (pages if member["ns"] == 0 else subcategories).append(member["title"])
        if "continue" not in data:
            return pages, subcategories
        cont = data["continue"]


def collect(roots):
    visited, titles, stack = set(), set(), list(roots)
    while stack:
        category = stack.pop()
        if category in visited or (category not in roots and EXCLUDED_CATEGORY.search(category)):
            continue
        visited.add(category)
        pages, subcategories = category_members(category)
        titles.update(pages)
        stack.extend(subcategories)
    return titles


def fetch_wikitext(titles):
    texts = {}
    titles = sorted(titles)
    for start in range(0, len(titles), BATCH):
        data = api(
            {
                "action": "query",
                "prop": "revisions",
                "rvprop": "content",
                "rvslots": "main",
                "titles": "|".join(titles[start : start + BATCH]),
            }
        )
        for page in data["query"]["pages"]:
            if "revisions" in page:
                texts[page["title"]] = page["revisions"][0]["slots"]["main"]["content"]
    return texts


def exclusion_reason(title, text):
    if "/" in title or title.startswith("List of"):
        return "subpage or list"
    if re.match(r"\s*#redirect", text, re.IGNORECASE):
        return "redirect"
    if re.search(r"\{\{\s*disambiguation", text, re.IGNORECASE):
        return "disambiguation"
    novel = re.search(r"\|\s*novel\s*=([^\n]*)", text)
    if novel:
        volumes = re.findall(r"\{\{\s*Cite Book\s*\|\s*(\d+)", novel.group(1), re.IGNORECASE)
        if volumes and set(volumes) == {"2"}:
            return "book 2 only"
    theme = re.search(r"\|\s*theme\s*=\s*(\w+)", text)
    if theme and theme.group(1) == "Book2" and not re.search(r"Cite Book\s*\|\s*1\s*\|", text, re.IGNORECASE):
        return "book 2 infobox, no book 1 citation"
    return None


class LeadParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.paragraphs = []
        self.current = []
        self.bold = False

    def skipping(self):
        return any(skip for _, skip in self.stack)

    def flush(self):
        self.paragraphs.append(("".join(self.current), self.bold))
        self.current = []
        self.bold = False

    def handle_starttag(self, tag, attrs):
        if tag in VOID_TAGS:
            if tag == "br":
                self.current.append(" ")
            return
        classes = " ".join(value or "" for name, value in attrs if name in ("class", "id"))
        skip = tag in SKIP_TAGS or bool(SKIP_CLASSES.search(classes))
        self.stack.append((tag, skip))
        if tag in BLOCK_TAGS and not self.skipping():
            self.flush()
        if tag in ("strong", "b") and not self.skipping():
            self.bold = True

    def handle_endtag(self, tag):
        if tag in VOID_TAGS:
            return
        while self.stack:
            popped, _ = self.stack.pop()
            if popped == tag:
                break
        if tag in BLOCK_TAGS and not self.skipping():
            self.flush()

    def handle_data(self, data):
        if not self.skipping():
            self.current.append(data)

    def close(self):
        super().close()
        self.flush()


def clean_paragraph(text):
    text = CJK_PARENS.sub("", text)
    text = re.sub(r"\[(\d+|\?|citation needed)\]", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return re.sub(r"\s+([,.;:!?])", r"\1", text)


def trim_summary(paragraphs):
    text = " ".join(p for p in paragraphs if p)
    if len(text) <= SUMMARY_MAX:
        return text
    kept = ""
    for sentence in SENTENCE_SPLIT.split(text):
        candidate = f"{kept} {sentence}".strip()
        if len(candidate) > SUMMARY_MAX:
            break
        kept = candidate
    if kept:
        return kept
    cut = text[:SUMMARY_MAX].rsplit(" ", 1)[0].rstrip(",;:")
    return cut + "…"


def fetch_summary(title):
    data = api(
        {
            "action": "parse",
            "page": title,
            "prop": "text",
            "section": "0",
            "disablelimitreport": "1",
            "disableeditsection": "1",
        }
    )
    parser = LeadParser()
    parser.feed(data["parse"]["text"])
    parser.close()
    paragraphs = parser.paragraphs
    first = next((i for i, (_, bold) in enumerate(paragraphs) if bold), 0)
    return trim_summary([clean_paragraph(text) for text, _ in paragraphs[first:]])


def base_name(title):
    return re.sub(r"\s*\([^()]*\)$", "", title).strip()


def make_id(title):
    return re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")


def wiki_url(title):
    return WIKI + urllib.parse.quote(title.replace(" ", "_"), safe="()',:!")


def corpus_words():
    words = Counter()
    for path in CORPUS_DIR.glob("*.md"):
        text = IMAGE.sub("", path.read_text(encoding="utf-8").split("---", 2)[-1])
        words.update(re.findall(r"[A-Za-z]+", text))
    return words


def is_common_word(form, words):
    return not re.search(r"[A-Za-z]", form) or (" " not in form and words[form.lower()] > 3)


def derived_first_name(name):
    tokens = name.split()
    if not 2 <= len(tokens) <= 3:
        return None
    if any(token[0].islower() for token in tokens):
        return None
    first = tokens[0]
    if not re.fullmatch(r"[A-Z][A-Za-z]{2,}", first) or first in STOPWORDS:
        return None
    return first


def main():
    started = time.time()
    by_type = {kind: collect(roots) for kind, roots in ROOTS.items()}
    assigned = {}
    for kind in PRIORITY:
        for title in by_type[kind]:
            assigned.setdefault(title, kind)
    print(f"candidates: {len(assigned)}")

    texts = fetch_wikitext(assigned)
    excluded, kept = [], []
    for title in sorted(assigned):
        reason = "missing" if title not in texts else exclusion_reason(title, texts[title])
        if reason:
            excluded.append((title, reason))
        else:
            kept.append(title)
    for title, reason in excluded:
        print(f"excluded: {title} ({reason})")

    with ThreadPoolExecutor(WORKERS) as pool:
        summaries = dict(zip(kept, pool.map(fetch_summary, kept)))

    words = corpus_words()
    entries = []
    for title in kept:
        name = base_name(title)
        kind = assigned[title]
        derived = derived_first_name(name) if kind == "character" else None
        entries.append({"title": title, "name": name, "type": kind, "derived": derived})

    real_owners = Counter(e["name"] for e in entries)
    derived_owners = Counter(e["derived"] for e in entries if e["derived"])
    result, seen_ids = [], set()
    for entry in entries:
        forms = []
        if real_owners[entry["name"]] == 1:
            forms.append(entry["name"])
        derived = entry["derived"]
        if derived and derived not in real_owners and derived_owners[derived] == 1:
            forms.append(derived)
        forms = [f for f in forms if not is_common_word(f, words)]
        if not forms:
            print(f"dropped (no usable form): {entry['title']}")
            continue
        entry_id = make_id(entry["title"])
        suffix = 2
        while entry_id in seen_ids:
            entry_id = f"{make_id(entry['title'])}_{suffix}"
            suffix += 1
        seen_ids.add(entry_id)
        result.append(
            {
                "id": entry_id,
                "name": entry["name"],
                "type": entry["type"],
                "forms": forms,
                "summary": summaries[entry["title"]],
                "wiki": wiki_url(entry["title"]),
            }
        )
    result.sort(key=lambda e: (e["name"], e["id"]))

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    counts = Counter(e["type"] for e in result)
    print(f"wrote {len(result)} entries to {OUTPUT_PATH}: {dict(counts)}")
    print(f"elapsed: {time.time() - started:.0f}s")


if __name__ == "__main__":
    main()
