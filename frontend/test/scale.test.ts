import assert from "node:assert/strict";
import { test } from "node:test";

import { MAX_PERCENT, MIN_PERCENT, zoomFactor } from "../src/main/scale.ts";

test("a percentage is the zoom factor a hundredth of it", () => {
  assert.equal(zoomFactor(100), 1);
  assert.equal(zoomFactor(110), 1.1);
  assert.equal(zoomFactor(67), 0.67);
  assert.equal(zoomFactor(MIN_PERCENT), 0.5);
  assert.equal(zoomFactor(MAX_PERCENT), 3);
});

test("one out of range is brought to the nearer end", () => {
  assert.equal(zoomFactor(10), 0.5);
  assert.equal(zoomFactor(0), 0.5);
  assert.equal(zoomFactor(-200), 0.5);
  assert.equal(zoomFactor(5000), 3);
});

test("what is not a number is not acted on", () => {
  for (const bad of [null, undefined, "150", Number.NaN, Number.POSITIVE_INFINITY, {}, [150]]) {
    assert.equal(zoomFactor(bad), null, String(bad));
  }
});
