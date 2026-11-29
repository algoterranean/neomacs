import assert from "node:assert/strict";
import { test } from "node:test";
import { type CursorMove, GLIDE_MS, MANY_CURSORS, glides, moved } from "../src/renderer/glide.ts";

const move = (changes: Partial<CursorMove> = {}): CursorMove => ({
  enabled: true,
  cursors: 1,
  repeating: false,
  relaid: false,
  from: { x: 10, y: 20 },
  to: { x: 18, y: 20 },
  pageHeight: 600,
  ...changes,
});

test("a short move of one cursor glides", () => {
  assert.equal(glides(move()), true);
  assert.equal(glides(move({ to: { x: 10, y: 620 } })), true); // a whole page, and no more
});

test("a glide is over within three frames at 60 Hz", () => {
  assert.ok(GLIDE_MS > 0 && GLIDE_MS <= 50, String(GLIDE_MS));
});

test("the cursor jumps when a glide would read as lag", () => {
  assert.equal(glides(move({ enabled: false })), false);
  assert.equal(glides(move({ repeating: true })), false);
  assert.equal(glides(move({ relaid: true })), false);
  assert.equal(glides(move({ from: null })), false);
  assert.equal(glides(move({ to: { x: 10, y: 621 } })), false); // farther than the page is tall
  assert.equal(glides(move({ to: { x: 10, y: -581 } })), false);
});

test("a handful of cursors glide, and more than that do not", () => {
  assert.equal(glides(move({ cursors: MANY_CURSORS })), true);
  assert.equal(glides(move({ cursors: MANY_CURSORS + 1 })), false);
});

test("a cursor has moved when its place differs by enough to see", () => {
  assert.equal(moved(null, { x: 0, y: 0 }), true);
  assert.equal(moved({ x: 10, y: 20 }, { x: 10, y: 20 }), false);
  assert.equal(moved({ x: 10, y: 20 }, { x: 10.3, y: 19.8 }), false); // rounding in the layout
  assert.equal(moved({ x: 10, y: 20 }, { x: 18, y: 20 }), true);
  assert.equal(moved({ x: 10, y: 20 }, { x: 10, y: 40 }), true);
});
