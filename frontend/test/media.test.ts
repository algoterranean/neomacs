// Files that are looked at (doc/MEDIA.md): what is worked out apart from the page.

import assert from "node:assert/strict";
import { test } from "node:test";

import { byteRange } from "../src/main/range.ts";
import { fitScale, readableDuration, readableSize, stepScale } from "../src/renderer/media.ts";

test("a range is the bytes it asks for, or none", () => {
  assert.deepEqual(byteRange("bytes=0-99", 1000), [0, 99]);
  assert.deepEqual(byteRange("bytes=500-", 1000), [500, 999]);
  assert.deepEqual(byteRange("bytes=-200", 1000), [800, 999]); // the last two hundred
  assert.deepEqual(byteRange("bytes=-5000", 1000), [0, 999]);
  assert.deepEqual(byteRange("bytes=900-5000", 1000), [900, 999]); // past the end: to the end
  assert.deepEqual(byteRange(" bytes=0-0 ", 1000), [0, 0]);
  for (const none of ["bytes=1000-", "bytes=5-2", "bytes=-0", "bytes=-", "bytes=a-b", "items=0-5", "bytes=0-5,10-15", ""]) {
    assert.equal(byteRange(none, 1000), null, none);
  }
  assert.equal(byteRange("bytes=0-", 0), null); // nothing in it to ask for
});

test("an image is fitted to the window and never drawn larger than it is", () => {
  assert.equal(fitScale(100, 50, 800, 600), 1);
  assert.equal(fitScale(1600, 600, 800, 600), 0.5);
  assert.equal(fitScale(800, 1200, 800, 600), 0.5);
  assert.equal(fitScale(0, 0, 800, 600), 1);
  assert.equal(fitScale(100, 100, 0, 0), 1); // not laid out yet
});

test("a step larger or smaller stops at its own size on the way by", () => {
  assert.equal(stepScale(1, true), 1.25);
  assert.equal(stepScale(1, false), 0.8);
  assert.equal(stepScale(0.9, true), 1);
  assert.equal(stepScale(1.1, false), 1);
  assert.equal(stepScale(32, true), 32);
  assert.equal(stepScale(0.05, false), 0.05);
});

test("sizes and lengths are said as people say them", () => {
  assert.deepEqual([0, 512, 1536, 5 * 1024 ** 2, 3 * 1024 ** 3].map(readableSize), ["0 bytes", "512 bytes", "1.5 KiB", "5.0 MiB", "3.0 GiB"]);
  assert.equal(readableSize(null), "");
  assert.deepEqual([0, 5.4, 75.4, 3723].map(readableDuration), ["0:00", "0:05", "1:15", "1:02:03"]);
  assert.equal(readableDuration(Number.NaN), "");
  assert.equal(readableDuration(Number.POSITIVE_INFINITY), "");
});
