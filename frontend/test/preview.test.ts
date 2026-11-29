import assert from "node:assert/strict";
import { test } from "node:test";
import { FrameModel } from "../src/renderer/model.ts";
import { codePlaces, findPlace, headingOf, indexIn, inSourceOrder, linesSeen, type Measured, type Place, sourceOf } from "../src/renderer/preview.ts";

// The pieces of a small document, in the order of the source: a heading on
// line 1, and a paragraph on lines 3 and 4 with emphasis in its first line.
const places: Place[] = [
  { line: 1, col: -1, length: 0 }, // the heading
  { line: 1, col: 2, length: 5 }, // "Title"
  { line: 3, col: -1, length: 0 }, // the paragraph
  { line: 3, col: 0, length: 5 }, // "Some "
  { line: 3, col: 6, length: 5 }, // "words", inside *...*
  { line: 3, col: 12, length: 6 }, // " here,"
  { line: 4, col: 0, length: 9 }, // "and more."
];

test("a place in the source is in the last piece that starts at or before it", () => {
  assert.equal(findPlace(places, 1, 0), 0); // on the mark of the heading: the heading itself
  assert.equal(findPlace(places, 1, 4), 1);
  assert.equal(findPlace(places, 3, 0), 3);
  assert.equal(findPlace(places, 3, 5), 3); // on the mark of the emphasis: the text before it
  assert.equal(findPlace(places, 3, 8), 4);
  assert.equal(findPlace(places, 3, 99), 5);
  assert.equal(findPlace(places, 4, 3), 6);
});

test("a place between blocks or outside the document is the nearest piece before it", () => {
  assert.equal(findPlace(places, 2, 0), 1); // the blank line after the heading
  assert.equal(findPlace(places, 99, 0), 6);
  assert.equal(findPlace(places, 0, 0), 0);
  assert.equal(findPlace([], 1, 0), -1);
});

test("how far into a piece a place is", () => {
  const words = places[4]!;
  assert.equal(indexIn(words, "words", 3, 6), 0);
  assert.equal(indexIn(words, "words", 3, 8), 2);
  assert.equal(indexIn(words, "words", 3, 99), 5);
  assert.equal(indexIn(words, "words", 3, 2), 0); // before it
  assert.equal(indexIn(words, "words", 4, 0), 5); // a later line: the end of it
  assert.equal(indexIn(words, "words", 2, 9), 0);
});

test("a point in a piece of text is a place in the source", () => {
  assert.deepEqual(sourceOf(places[4]!, "words", 2), { line: 3, offset: 8 });
  assert.deepEqual(sourceOf(places[4]!, "words", 99), { line: 3, offset: 11 });
  // A block stands for the start of its line.
  assert.deepEqual(sourceOf(places[2]!, "", 0), { line: 3, offset: 0 });
});

test("the engine counts characters, and a character outside the first plane is one", () => {
  const place: Place = { line: 1, col: 4, length: 4 }; // "a😀bc"
  const text = "a\u{1f600}bc";
  assert.equal(indexIn(place, text, 1, 6), 3); // after the face, which is two units here
  assert.deepEqual(sourceOf(place, text, 3), { line: 1, offset: 6 });
  assert.deepEqual(sourceOf(place, text, 5), { line: 1, offset: 8 });
});

test("each line of a block of code is a line of the source", () => {
  const lines = codePlaces({ t: "code", line: 5, first: 6, text: "x = 1\n\n  y", cols: [2, 0, 2] });
  assert.deepEqual(lines, [
    { text: "x = 1", place: { line: 6, col: 2, length: 5 } },
    { text: "", place: { line: 7, col: 0, length: 0 } },
    { text: "  y", place: { line: 8, col: 2, length: 3 } },
  ]);
  // A fence with nothing in it has no lines.
  assert.deepEqual(codePlaces({ t: "code", line: 5, first: 6, text: "", cols: [] }), []);
});

// Blocks that start on lines 1, 3, 10 and 20, each 100 pixels tall.
const blocks: Measured[] = [1, 3, 10, 20].map((line, index) => ({ line, top: index * 100, bottom: index * 100 + 100 }));

test("the lines of the source that are seen", () => {
  assert.deepEqual(linesSeen(blocks, 0, 150), [1, 9]);
  assert.deepEqual(linesSeen(blocks, 0, 100), [1, 2]);
  assert.deepEqual(linesSeen(blocks, 150, 250), [3, 19]);
  // The last block goes on to the end of the text.
  assert.deepEqual(linesSeen(blocks, 250, 400), [10, Number.MAX_SAFE_INTEGER]);
  assert.deepEqual(linesSeen([], 0, 100), [1, Number.MAX_SAFE_INTEGER]);
});

test("half way down a long block, what is seen is what is there and not where the block starts", () => {
  // A list of 100 items from line 5, each 20 pixels tall, between two paragraphs.
  let asked = 0;
  const items = (): Measured[] => {
    asked += 1;
    return Array.from({ length: 100 }, (_, n) => ({ line: 5 + n, top: 100 + n * 20, bottom: 120 + n * 20 }));
  };
  const long: Measured[] = [
    { line: 1, top: 0, bottom: 100 },
    { line: 5, top: 100, bottom: 2100, inside: items },
    { line: 110, top: 2100, bottom: 2200 },
  ];
  assert.deepEqual(linesSeen(long, 1000, 1400), [50, 69]);
  // Only the block at an edge is measured inside.
  asked = 0;
  assert.deepEqual(linesSeen(long, 0, 50), [1, 4]);
  assert.equal(asked, 0);
  // The end of the list and the paragraph after it.
  assert.deepEqual(linesSeen(long, 2000, 2150), [100, Number.MAX_SAFE_INTEGER]);
  // A list inside an item: the search goes as deep as the pieces do.
  const nested: Measured[] = [{ line: 1, top: 0, bottom: 400, inside: () => [{ line: 1, top: 0, bottom: 400, inside: () => [1, 2, 3, 4].map((line, n) => ({ line, top: n * 100, bottom: n * 100 + 100 })) }] }];
  assert.deepEqual(linesSeen(nested, 150, 250), [2, 3]);
});

test("pieces are searched in the order of the source, whatever order they were drawn in", () => {
  // A block of code whose lines were remembered before the block itself.
  const drawn: Place[] = [
    { line: 2, col: 0, length: 5 },
    { line: 3, col: 0, length: 5 },
    { line: 1, col: -1, length: 0 },
  ];
  const ordered = inSourceOrder(drawn);
  assert.deepEqual(ordered.map((place) => place.line), [1, 2, 3]);
  assert.equal(ordered[findPlace(ordered, 3, 2)]?.line, 3);
  // Pieces that start at the same place keep the order they were drawn in: a list, then its first item.
  const list = { line: 5, col: -1, length: 0 };
  const item = { line: 5, col: -1, length: 0 };
  assert.deepEqual(inSourceOrder([list, item]), [list, item]);
  assert.equal(inSourceOrder([list, item])[0], list);
});

test("a link that starts with # leads to a heading of the document", () => {
  assert.equal(headingOf("#Getting-Started"), "getting-started");
  assert.equal(headingOf("#caf%C3%A9"), "café");
  assert.equal(headingOf("#bad%"), "bad%");
  assert.equal(headingOf("#"), null);
  assert.equal(headingOf("other.md#part"), null);
  assert.equal(headingOf("https://example.com/#part"), null);
});

test("the model keeps the document a view is to draw, and what to do to it", () => {
  const model = new FrameModel();
  const doc = { version: 7, blocks: [{ t: "p", line: 1, c: [["t", "hello", 1, 0]] }] };
  model.apply([["preview", 4, doc], ["preview_action", 4, "reveal", 1, 0, "same"], ["preview_action", 4, "page_down"], ["flush", 1]]);
  const view = model.view(4);
  assert.deepEqual(view.preview, doc);
  assert.deepEqual(view.pendingPreviewActions, [["reveal", 1, 0, "same"], ["page_down"]]);
  model.apply([["preview", 4, null], ["flush", 2]]);
  assert.equal(view.preview, null);
});
