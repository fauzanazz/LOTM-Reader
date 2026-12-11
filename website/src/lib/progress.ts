export type LastRead = {
  book: string;
  tl: string;
  slug: number;
  scroll: number;
  timestamp: number;
};

const LAST_READ = "lastRead";
const READ_CHAPTERS = "readChapters";

function load<T extends object>(key: string): Partial<T> {
  try {
    return JSON.parse(localStorage.getItem(key) || "{}") ?? {};
  } catch {
    return {};
  }
}

export function getLastRead(): Record<string, LastRead> {
  const data = load<Record<string, LastRead> & Partial<LastRead>>(LAST_READ);
  return typeof data.book === "string"
    ? { [data.book]: data as LastRead }
    : (data as Record<string, LastRead>);
}

export function saveLastRead(entry: LastRead) {
  localStorage.setItem(
    LAST_READ,
    JSON.stringify({ ...getLastRead(), [entry.book]: entry }),
  );
}

export function getReadChapters(book: string, tl: string): Set<number> {
  return new Set(load<Record<string, number[]>>(READ_CHAPTERS)[`${book}/${tl}`]);
}

export function markRead(book: string, tl: string, slug: number) {
  const all = load<Record<string, number[]>>(READ_CHAPTERS);
  const key = `${book}/${tl}`;
  const list = all[key] ?? [];
  if (list.includes(slug)) return;
  all[key] = [...list, slug];
  localStorage.setItem(READ_CHAPTERS, JSON.stringify(all));
}
