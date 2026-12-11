export type GlossaryEntry = {
  id: string;
  name: string;
  type: "character" | "location" | "item" | "organization";
  forms: string[];
  summary: string;
  wiki: string;
  mentions: number[];
  counts: number[];
  images?: { src: string; chapter: number; caption: string }[];
};

export type Glossary = {
  entries: GlossaryEntry[];
  byId: Map<string, GlossaryEntry>;
  pattern: RegExp;
  byForm: Map<string, GlossaryEntry>;
};

const SNIPPET_BLOCK = 25;
const indexCache = new Map<string, Promise<Glossary | null>>();
const snippetCache = new Map<string, Promise<Record<string, Record<string, string>>>>();

const escape = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

async function fetchIndex(book: string, tl: string): Promise<Glossary | null> {
  const res = await fetch(`/glossary/${book}/${tl}/index.json`);
  if (!res.ok) return null;
  const { entries, exclude = [] }: { entries: GlossaryEntry[]; exclude?: string[] } = await res.json();
  const byForm = new Map<string, GlossaryEntry>();
  for (const e of entries) for (const f of e.forms) byForm.set(f, e);
  const forms = [...new Set([...byForm.keys(), ...exclude])].sort((a, b) => b.length - a.length).map(escape);
  return {
    entries,
    byId: new Map(entries.map((e) => [e.id, e])),
    byForm,
    pattern: new RegExp(`(?<![\\p{L}\\p{N}])(?:${forms.join("|")})(?![\\p{L}\\p{N}])`, "gu"),
  };
}

export function loadGlossary(book: string, tl: string): Promise<Glossary | null> {
  const key = `${book}/${tl}`;
  if (!indexCache.has(key)) {
    indexCache.set(key, fetchIndex(book, tl).catch(() => {
      indexCache.delete(key);
      return null;
    }));
  }
  return indexCache.get(key)!;
}

export async function loadSnippets(book: string, tl: string, slug: number) {
  const url = `/glossary/${book}/${tl}/snippets/${Math.floor(slug / SNIPPET_BLOCK)}.json`;
  if (!snippetCache.has(url)) {
    snippetCache.set(
      url,
      fetch(url)
        .then((r) => (r.ok ? r.json() : {}))
        .catch(() => {
          snippetCache.delete(url);
          return {};
        }),
    );
  }
  return (await snippetCache.get(url)!)[slug] ?? {};
}

const SKIP = "a, button, h1, h2, h3, h4, h5, h6, sup, figcaption, .footnotes, .littlefoot, .littlefoot__content";

export function clearHighlights(root: HTMLElement) {
  for (const el of root.querySelectorAll<HTMLElement>("[data-glossary-id]")) {
    const parent = el.parentNode!;
    parent.replaceChild(document.createTextNode(el.textContent ?? ""), el);
    parent.normalize();
  }
}

export function highlight(root: HTMLElement, glossary: Glossary, onSelect: (id: string) => void) {
  const seen = new Set<string>();
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
    acceptNode: (n) =>
      n.parentElement && n.parentElement !== root && !n.parentElement.closest(SKIP)
        ? NodeFilter.FILTER_ACCEPT
        : NodeFilter.FILTER_REJECT,
  });
  const nodes: Text[] = [];
  while (walker.nextNode()) nodes.push(walker.currentNode as Text);

  for (const node of nodes) {
    const text = node.data;
    const parts: (string | HTMLElement)[] = [];
    let last = 0;
    for (const m of text.matchAll(glossary.pattern)) {
      const entry = glossary.byForm.get(m[0]);
      if (!entry || seen.has(entry.id)) continue;
      seen.add(entry.id);
      const term = document.createElement("button");
      term.type = "button";
      term.className = "glossary-term";
      term.dataset.glossaryId = entry.id;
      term.textContent = m[0];
      term.onclick = () => onSelect(entry.id);
      parts.push(text.slice(last, m.index), term);
      last = m.index + m[0].length;
    }
    if (!parts.length) continue;
    parts.push(text.slice(last));
    node.replaceWith(...parts);
  }
}
