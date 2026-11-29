// Whether a cursor glides to its new place or jumps there (doc/FRONTEND.md
// 5.5, F12).  The decision is here, apart from the page, so that a unit test
// can cover it; `view.ts` does the drawing.

/** How long a glide takes, in milliseconds.  Short, so that it does not read as lag. */
export const GLIDE_MS = 40;

/** A view with more cursors than this moves them without gliding. */
export const MANY_CURSORS = 8;

export interface Point {
  x: number;
  y: number;
}

export interface CursorMove {
  /** Whether cursor animation is on at all. */
  enabled: boolean;
  /** How many cursors the view has. */
  cursors: number;
  /** Whether the key that moved the cursor is auto-repeating. */
  repeating: boolean;
  /** Whether the lines were laid out afresh, so that `from` is not in the coordinates of `to`. */
  relaid: boolean;
  /** Where the primary cursor was last drawn; null if it was not. */
  from: Point | null;
  /** Where the primary cursor is now. */
  to: Point;
  /** The height of the view's page, in pixels. */
  pageHeight: number;
}

/** Whether two places differ by enough to see. */
export function moved(from: Point | null, to: Point): boolean {
  return from === null || Math.abs(from.x - to.x) > 0.5 || Math.abs(from.y - to.y) > 0.5;
}

/** Whether the cursors glide on this move.  They jump when a glide would read as lag. */
export function glides(move: CursorMove): boolean {
  if (!move.enabled || move.repeating || move.relaid || move.from === null) return false;
  if (move.cursors > MANY_CURSORS) return false;
  return Math.abs(move.to.y - move.from.y) <= move.pageHeight;
}
