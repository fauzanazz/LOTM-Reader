<script lang="ts">
  import Icon from "@iconify/svelte";
  import { loadSnippets, type Glossary, type GlossaryEntry } from "$lib/glossary";
  import bookMeta from "$lib/meta.json";

  let {
    glossary,
    bookSlug,
    tl,
    chapter,
  }: { glossary: Glossary; bookSlug: string; tl: string; chapter: number } = $props();

  const TYPES = [
    ["all", "All"],
    ["character", "Characters"],
    ["location", "Locations"],
    ["item", "Items"],
    ["organization", "Organizations"],
  ] as const;
  const TYPE_ICONS: Record<GlossaryEntry["type"], string> = {
    character: "material-symbols:person-outline-rounded",
    location: "material-symbols:location-on-outline-rounded",
    item: "material-symbols:diamond-outline-rounded",
    organization: "material-symbols:groups-outline-rounded",
  };
  const KEY_CHAPTERS = 3;

  let dialog: HTMLDialogElement;
  let query = $state("");
  let typeFilter = $state<(typeof TYPES)[number][0]>("all");
  let selected = $state<GlossaryEntry | null>(null);
  let snippets = $state<Record<number, string>>({});

  function lastSeen(e: GlossaryEntry) {
    let seen = 0;
    for (const m of e.mentions) {
      if (m > chapter) break;
      seen = m;
    }
    return seen;
  }

  const known = $derived(
    glossary.entries
      .map((entry) => ({ entry, seen: lastSeen(entry) }))
      .filter((x) => x.seen > 0)
      .sort((a, b) => b.seen - a.seen),
  );

  const visible = $derived.by(() => {
    const q = query.trim().toLowerCase();
    return known.filter(
      ({ entry }) =>
        (typeFilter === "all" || entry.type === typeFilter) &&
        (!q || entry.forms.some((f) => f.toLowerCase().includes(q)) || entry.name.toLowerCase().includes(q)),
    );
  });

  const titles = $derived(
    new Map(
      ((bookMeta as Record<string, Record<string, { slug: number; title: string }[]>>)[bookSlug]?.[tl] ?? []).map(
        (c) => [c.slug, c],
      ),
    ),
  );

  const history = $derived.by(() => {
    if (!selected) return null;
    const seen = selected.mentions
      .map((slug, i) => ({ slug, count: selected!.counts?.[i] ?? 1 }))
      .filter((m) => m.slug <= chapter);
    const before = seen.filter((m) => m.slug < chapter);
    const key = [...before]
      .sort((a, b) => b.count - a.count || a.slug - b.slug)
      .slice(0, KEY_CHAPTERS)
      .sort((a, b) => a.slug - b.slug);
    return {
      chapters: seen.length,
      inThis: seen.at(-1)?.slug === chapter,
      first: before[0]?.slug,
      last: before.length > 1 ? before.at(-1)!.slug : undefined,
      key,
      image: selected.images?.findLast((i) => i.chapter <= chapter),
    };
  });

  const chapterLabel = (slug: number) => {
    const title = titles.get(slug)?.title;
    return title ? `Chapter ${slug}: ${title}` : `Chapter ${slug}`;
  };

  $effect(() => {
    const entry = selected;
    const h = history;
    snippets = {};
    if (!entry || !h) return;
    const slugs = [h.first, h.last].filter((s): s is number => s !== undefined);
    Promise.all(slugs.map(async (slug) => [slug, (await loadSnippets(bookSlug, tl, slug))[entry.id] ?? ""] as const)).then(
      (list) => {
        if (selected === entry) snippets = Object.fromEntries(list);
      },
    );
  });

  export function open(id?: string) {
    selected = id ? (glossary.byId.get(id) ?? null) : null;
    dialog.showModal();
  }
</script>

<dialog bind:this={dialog} class="modal modal-bottom sm:modal-middle">
  <div class="modal-box bg-base-100 p-0 rounded-t-2xl sm:rounded-box max-h-[80vh] flex flex-col">
    <div class="sticky top-0 z-10 bg-base-100/95 backdrop-blur border-b border-base-content/10 p-4 space-y-3">
      <div class="flex justify-between items-center gap-2">
        {#if selected}
          <button class="btn btn-sm btn-ghost gap-1 -ml-2" onclick={() => (selected = null)}>
            <Icon icon="material-symbols:arrow-back-rounded" class="size-5" /> Glossary
          </button>
        {:else}
          <h3 class="font-bold text-lg text-primary">Glossary</h3>
        {/if}
        <form method="dialog">
          <button class="btn btn-sm btn-circle btn-ghost" aria-label="Close">
            <Icon icon="material-symbols:close-rounded" class="size-5" />
          </button>
        </form>
      </div>
      {#if !selected}
        <input
          type="search"
          bind:value={query}
          placeholder="Search names..."
          class="input input-bordered input-sm w-full rounded-btn focus:input-primary"
        />
        <div class="flex gap-1 overflow-x-auto" role="group" aria-label="Type">
          {#each TYPES as [value, label]}
            <button
              class="btn btn-xs rounded-btn {typeFilter === value ? 'btn-primary' : 'btn-ghost'}"
              aria-pressed={typeFilter === value}
              onclick={() => (typeFilter = value)}>{label}</button
            >
          {/each}
        </div>
        <p class="text-xs opacity-60">Only names you have reached by chapter {chapter}, most recent first.</p>
      {/if}
    </div>

    <div class="overflow-y-auto p-2">
      {#if selected && history}
        <div class="p-2 space-y-5">
          <div class="flex gap-4 items-start">
            {#if history.image}
              <a href={history.image.src} target="_blank" rel="noopener noreferrer" class="shrink-0">
                <img
                  src={history.image.src}
                  alt={history.image.caption}
                  loading="lazy"
                  class="w-24 h-36 object-cover object-top rounded-box bg-base-200"
                />
              </a>
            {/if}
            <div class="min-w-0">
              <h4 class="text-xl font-bold flex items-center gap-2">
                <Icon icon={TYPE_ICONS[selected.type]} class="size-5 opacity-70" />
                {selected.name}
              </h4>
              <p class="text-sm opacity-80 mt-1">
                {#if history.first === undefined}
                  First appears in this chapter.
                {:else}
                  Last seen
                  {#if history.inThis}
                    in this chapter
                  {:else}
                    in chapter {history.last ?? history.first},
                    <strong>{chapter - (history.last ?? history.first)} chapters ago</strong>
                  {/if}
                  · in {history.chapters} of your {chapter} chapters
                {/if}
              </p>
            </div>
          </div>

          {#each [["Introduced", history.first], ["Last appearance", history.last]] as const as [label, slug]}
            {#if slug !== undefined}
              <a
                class="block rounded-box bg-base-200 p-3 hover:bg-base-300 transition-colors"
                href="/read/{bookSlug}/{tl}/{slug}"
                onclick={() => dialog.close()}
              >
                <span class="block text-xs font-semibold opacity-70">{label} · {chapterLabel(slug)}</span>
                {#if snippets[slug]}<span class="block text-sm italic mt-1">{snippets[slug]}</span>{/if}
              </a>
            {/if}
          {/each}

          {#if history.key.length > 1}
            <section>
              <h5 class="text-xs font-semibold opacity-70 mb-1">Chapters with the most mentions</h5>
              <ul>
                {#each history.key as k (k.slug)}
                  <li>
                    <a
                      class="flex gap-3 items-baseline rounded-btn px-2 py-1.5 -mx-2 hover:bg-base-200"
                      href="/read/{bookSlug}/{tl}/{k.slug}"
                      onclick={() => dialog.close()}
                    >
                      <span class="truncate grow text-sm">{chapterLabel(k.slug)}</span>
                      <span class="text-xs tabular-nums opacity-70 shrink-0">{k.count}×</span>
                    </a>
                  </li>
                {/each}
              </ul>
            </section>
          {/if}
          {#if selected.summary}
            <details class="collapse collapse-arrow bg-base-200 rounded-box">
              <summary class="collapse-title text-sm font-semibold">
                Wiki summary
                <span class="badge badge-warning badge-sm ml-1">may contain spoilers</span>
              </summary>
              <div class="collapse-content text-sm space-y-2">
                <p>{selected.summary}</p>
                <p class="text-xs opacity-60">
                  From the <a class="link" href={selected.wiki} target="_blank" rel="noopener noreferrer">LOTM Wiki</a>,
                  CC BY-SA.
                </p>
              </div>
            </details>
          {/if}
        </div>
      {:else}
        {#each visible as { entry, seen } (entry.id)}
          <button
            class="btn btn-sm btn-ghost justify-start w-full font-normal mb-1 rounded-btn"
            onclick={() => (selected = entry)}
          >
            <Icon icon={TYPE_ICONS[entry.type]} class="size-4 opacity-60 shrink-0" />
            <span class="truncate grow text-left">{entry.name}</span>
            <span class="font-mono text-xs opacity-50">{seen === chapter ? "this ch." : `ch. ${seen}`}</span>
          </button>
        {:else}
          <p class="p-4 text-center text-sm opacity-60">No names found.</p>
        {/each}
      {/if}
    </div>
  </div>
  <form method="dialog" class="modal-backdrop"><button>close</button></form>
</dialog>
