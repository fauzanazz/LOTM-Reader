<script lang="ts">
  import { onMount } from "svelte";
  import Icon from "@iconify/svelte";
  import bookData from "$lib/meta.json";
  import { getLastRead, type LastRead } from "$lib/progress";

  const BOOK_TITLES: Record<string, string> = {
    lotm: "Lord of the Mysteries",
    coi: "Circle of Inevitability",
  };

  let entries = $state<LastRead[]>([]);

  onMount(() => {
    entries = Object.values(getLastRead()).sort((a, b) => b.timestamp - a.timestamp);
  });

  function chapterTitle(e: LastRead) {
    const chapters: { slug: number; title: string }[] =
      (bookData as Record<string, Record<string, { slug: number; title: string }[]>>)[e.book]?.[e.tl] ?? [];
    return chapters.find((ch) => ch.slug === e.slug)?.title ?? "";
  }

  const rtf = new Intl.RelativeTimeFormat("en", { numeric: "auto" });
  function ago(timestamp: number) {
    const minutes = (timestamp - Date.now()) / 60000;
    const units: [Intl.RelativeTimeFormatUnit, number][] = [
      ["year", 525600],
      ["month", 43200],
      ["week", 10080],
      ["day", 1440],
      ["hour", 60],
    ];
    for (const [unit, size] of units) {
      if (Math.abs(minutes) >= size) return rtf.format(Math.round(minutes / size), unit);
    }
    return rtf.format(Math.round(minutes), "minute");
  }
</script>

{#if entries.length}
  <div class="flex flex-col gap-2 w-full max-w-md">
    {#each entries as e (e.book)}
      <a
        href="/read/{e.book}/{e.tl}/{e.slug}"
        class="btn btn-soft btn-primary h-auto py-3 justify-start text-left"
        data-sveltekit-preload-data
      >
        <Icon icon="material-symbols:resume" class="size-6 shrink-0" />
        <span class="flex flex-col min-w-0">
          <span class="text-xs opacity-70 font-normal">
            Continue {BOOK_TITLES[e.book] ?? e.book.toUpperCase()} · {ago(e.timestamp)}
          </span>
          <span class="truncate">Chapter {e.slug}{chapterTitle(e) ? `: ${chapterTitle(e)}` : ""}</span>
        </span>
      </a>
    {/each}
  </div>
{/if}
