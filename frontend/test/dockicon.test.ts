import assert from "node:assert/strict";
import { test } from "node:test";
import { bodySize, centred } from "../src/main/dockicon.ts";

test("the picture takes 824 parts in 1024 of the canvas", () => {
  assert.equal(bodySize(1024), 824);
  assert.equal(bodySize(512), 412);
});

test("a bitmap is placed at the centre of a transparent canvas", () => {
  // Two pixels square, each pixel a different colour, on a canvas of four.
  const bitmap = Uint8Array.from([1, 1, 1, 255, 2, 2, 2, 255, 3, 3, 3, 255, 4, 4, 4, 255]);
  const out = centred(bitmap, 2, 4);
  assert.equal(out.length, 4 * 4 * 4);
  const pixel = (x: number, y: number) => [...out.subarray((y * 4 + x) * 4, (y * 4 + x) * 4 + 4)];
  assert.deepEqual(pixel(1, 1), [1, 1, 1, 255]);
  assert.deepEqual(pixel(2, 1), [2, 2, 2, 255]);
  assert.deepEqual(pixel(1, 2), [3, 3, 3, 255]);
  assert.deepEqual(pixel(2, 2), [4, 4, 4, 255]);
  // Everything around the picture is transparent.
  for (let y = 0; y < 4; y++) {
    for (let x = 0; x < 4; x++) {
      if (x === 0 || x === 3 || y === 0 || y === 3) assert.deepEqual(pixel(x, y), [0, 0, 0, 0], `${x},${y}`);
    }
  }
});

test("a space of odd width puts the spare pixel at the right and the bottom", () => {
  const out = centred(Uint8Array.from([9, 9, 9, 255]), 1, 4);
  assert.equal(out[(1 * 4 + 1) * 4 + 3], 255);
  assert.equal(out.filter((byte) => byte !== 0).length, 4);
});

test("a bitmap of the wrong length, or one wider than the canvas, is refused", () => {
  assert.throws(() => centred(new Uint8Array(15), 2, 4), /not 2 pixels square/);
  assert.throws(() => centred(new Uint8Array(5 * 5 * 4), 5, 4), /does not fit/);
});
