// The window's size and place, kept from one run of the application to the
// next.  It is the application's own business, not the engine's: a file in
// the application's data directory, written when the window is moved or
// resized and when it closes.  Nothing here touches Electron, so it can be
// tested without it.

import { mkdirSync, readFileSync, renameSync, writeFileSync } from "node:fs";
import path from "node:path";

export interface Bounds {
  x?: number;
  y?: number;
  width: number;
  height: number;
  maximized?: boolean;
}

/** A screen's usable area, as Electron gives it. */
export interface Area {
  x: number;
  y: number;
  width: number;
  height: number;
}

export const DEFAULT: Bounds = { width: 1000, height: 700 };
const MIN_WIDTH = 400;
const MIN_HEIGHT = 300;
// As much of the window's top edge as must be on a screen for it to be put
// back where it was: enough to take hold of and drag.
const GRIP = 80;

const whole = (value: unknown): value is number => typeof value === "number" && Number.isFinite(value);

/** What the file holds, or null if there is none or it cannot be read as bounds. */
export function read(file: string): Bounds | null {
  let data: unknown;
  try {
    data = JSON.parse(readFileSync(file, "utf8"));
  } catch {
    return null;
  }
  if (typeof data !== "object" || data === null) return null;
  const record = data as Record<string, unknown>;
  if (!whole(record["width"]) || !whole(record["height"])) return null;
  const bounds: Bounds = { width: Math.round(record["width"]), height: Math.round(record["height"]) };
  if (whole(record["x"]) && whole(record["y"])) {
    bounds.x = Math.round(record["x"]);
    bounds.y = Math.round(record["y"]);
  }
  if (record["maximized"] === true) bounds.maximized = true;
  return bounds;
}

/** Replace the file with these bounds.  A failure is the caller's to ignore: nothing depends on it. */
export function write(file: string, bounds: Bounds): void {
  mkdirSync(path.dirname(file), { recursive: true });
  const tmp = `${file}.${process.pid}.tmp`;
  writeFileSync(tmp, JSON.stringify(bounds));
  renameSync(tmp, file);
}

/**
 * The bounds to open a window with, given what was kept and the screens there
 * are now.  The size is kept, cut down to the largest screen; the place is
 * kept only if enough of the window's top edge is still on some screen (a
 * monitor may have been unplugged), and otherwise left for the system to choose.
 */
export function fit(saved: Bounds | null, screens: Area[]): Bounds {
  if (!saved) return { ...DEFAULT };
  const widest = Math.max(MIN_WIDTH, ...screens.map((s) => s.width));
  const tallest = Math.max(MIN_HEIGHT, ...screens.map((s) => s.height));
  const fitted: Bounds = {
    width: Math.min(Math.max(saved.width, MIN_WIDTH), screens.length > 0 ? widest : saved.width),
    height: Math.min(Math.max(saved.height, MIN_HEIGHT), screens.length > 0 ? tallest : saved.height),
  };
  if (saved.maximized) fitted.maximized = true;
  const { x, y } = saved;
  if (x === undefined || y === undefined) return fitted;
  const reachable = screens.some((s) => {
    const across = Math.min(x + fitted.width, s.x + s.width) - Math.max(x, s.x);
    return across >= Math.min(GRIP, fitted.width) && y >= s.y && y <= s.y + s.height - 30;
  });
  if (reachable) {
    fitted.x = x;
    fitted.y = y;
  }
  return fitted;
}
