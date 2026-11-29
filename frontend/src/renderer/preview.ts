// A buffer drawn as a document in place of its text (doc/PREVIEW.md): the
// document as the engine sends it, and what turns a place in the text into a
// piece of the document and back.  Nothing here needs a page, so that it can
// be tested without one; `previewview.ts` does the drawing.

import { cpLength, cpToUtf16, utf16ToCp } from "./positions.ts";

/** Text, as it is in the source from that line and offset on. */
export type TextInline = ["t", string, number, number];
export type Inline =
  | TextInline
  // Code holds text only: a run for each line of the source that it is on.
  | ["em" | "strong" | "del" | "code", Inline[]]
  | ["a", string, string, Inline[]]
  // source, description, title, line, offset, then the resource to draw (or null) and its version
  | ["img", string, string, string, number, number, number | null, string]
  | ["br"];

export interface TextBlock {
  t: "heading" | "p";
  line: number;
  c: Inline[];
  level?: number;
  id?: string;
}
export interface CodeBlock {
  t: "code" | "html" | "front";
  line: number;
  /** The line of the source that is the first line of `text`. */
  first: number;
  text: string;
  /** For each line of `text`, the offset in its source line at which it begins. */
  cols: number[];
  lang?: string;
}
export interface ContainerBlock {
  t: "quote" | "list" | "item";
  line: number;
  c: Block[];
  ordered?: boolean;
  tight?: boolean;
  start?: number;
  task?: boolean;
}
export interface RuleBlock {
  t: "rule";
  line: number;
}
export interface TableBlock {
  t: "table";
  line: number;
  align: (string | null)[];
  head: Inline[][];
  rows: { line: number; c: Inline[][] }[];
}
export type Block = TextBlock | CodeBlock | ContainerBlock | RuleBlock | TableBlock;

export interface PreviewDoc {
  /** Another number for each state of the text, and for each buffer. */
  version: number;
  blocks: Block[];
}

/** What the engine asks be done to a view's preview. */
export type PreviewAction =
  | ["reveal", number, number, string]
  | ["page_down" | "page_up" | "line_down" | "line_up" | "top" | "bottom"];

/**
 * A piece of the drawn document and the place in the source that it was made
 * from.  A piece of text has the offset at which it starts and how many
 * characters of the source it is; a block or a picture has an offset of -1
 * when it stands for its whole line.
 */
export interface Place {
  line: number;
  col: number;
  length: number;
}

/** Whether a piece starts at or before a place in the source. */
function before(a: Place, line: number, col: number): boolean {
  return a.line < line || (a.line === line && a.col <= col);
}

/**
 * The pieces in the order of the source, which `findPlace` needs.  Pieces
 * that start at the same place stay in the order they were drawn in: a block
 * comes before the blocks inside it.
 */
export function inSourceOrder<T extends Place>(places: T[]): T[] {
  return places
    .map((place, index) => ({ place, index }))
    .sort((a, b) => a.place.line - b.place.line || a.place.col - b.place.col || a.index - b.index)
    .map(({ place }) => place);
}

/**
 * The index of the piece that a place in the source is in: the last one that
 * starts at or before it.  `places` is in the order of the source.  A place
 * before all of them is the first; -1 only when there are none.
 */
export function findPlace(places: readonly Place[], line: number, offset: number): number {
  let low = 0;
  let high = places.length; // the first that starts after the place
  while (low < high) {
    const middle = (low + high) >> 1;
    if (before(places[middle]!, line, offset)) low = middle + 1;
    else high = middle;
  }
  return places.length === 0 ? -1 : Math.max(0, low - 1);
}

/**
 * How far into a piece of text a place in the source is, as an index into
 * the text as JavaScript counts it.  A place on a later line is the end of it.
 */
export function indexIn(place: Place, text: string, line: number, offset: number): number {
  if (line > place.line) return cpToUtf16(text, place.length);
  if (line < place.line) return 0;
  return cpToUtf16(text, Math.max(0, Math.min(place.length, offset - place.col)));
}

/** The place in the source of an index into a piece of text. */
export function sourceOf(place: Place, text: string, index: number): { line: number; offset: number } {
  const col = Math.max(0, place.col);
  return { line: place.line, offset: col + Math.min(place.length, utf16ToCp(text, Math.max(0, index))) };
}

/** The place of each line of a block of code. */
export function codePlaces(block: CodeBlock): { text: string; place: Place }[] {
  if (block.cols.length === 0) return [];
  return block.text.split("\n").map((text, index) => ({
    text,
    place: { line: block.first + index, col: block.cols[index] ?? 0, length: cpLength(text) },
  }));
}

/**
 * A piece of the drawn document as it is measured: the line of the source
 * that it starts on, its top and bottom edges, and the pieces inside it.
 * Those are asked for only where they are needed, because measuring is not free.
 */
export interface Measured {
  line: number;
  top: number;
  bottom: number;
  inside?: () => Measured[];
}

/**
 * The first and the last line of the source that are seen, given the blocks
 * of the document, in order, and the top and bottom edges of the window.
 *
 * The search goes into the block at each edge, so that half way down a long
 * list, table or block of code the answer is the item, row or line there
 * and not the line that the whole block starts on.  The last piece of the
 * document goes on to the end of the text, which is not known here:
 * `Number.MAX_SAFE_INTEGER` stands for it.
 */
export function linesSeen(blocks: Measured[], top: number, bottom: number): [number, number] {
  let first = blocks[0]?.line ?? 1;
  for (let level = blocks; level.length > 0; ) {
    const at = level.find((piece) => piece.bottom > top);
    if (!at) break;
    first = at.line;
    level = at.inside?.() ?? [];
  }
  // The first piece that starts below the bottom edge: the line before it is the last one seen.
  let below: number | null = null;
  for (let level = blocks; level.length > 0; ) {
    let last = -1;
    while (last + 1 < level.length && level[last + 1]!.top < bottom) last += 1;
    if (last + 1 < level.length) below = level[last + 1]!.line;
    if (last < 0) break;
    level = level[last]!.inside?.() ?? [];
  }
  return [first, below === null ? Number.MAX_SAFE_INTEGER : Math.max(first, below - 1)];
}

/** The heading that a link inside the document leads to, or null for a link that leads elsewhere. */
export function headingOf(destination: string): string | null {
  if (!destination.startsWith("#") || destination.length < 2) return null;
  try {
    return decodeURIComponent(destination.slice(1)).toLowerCase();
  } catch {
    return destination.slice(1).toLowerCase();
  }
}
