// Which bytes of a file a request asks for (doc/MEDIA.md 4).

/** The bytes a `Range` header asks for of a file of SIZE bytes: [first, last], or null if it asks for none there are. */
export function byteRange(header: string, size: number): [number, number] | null {
  const asked = /^bytes=(\d*)-(\d*)$/.exec(header.trim());
  if (!asked || (asked[1] === "" && asked[2] === "")) return null;
  let first: number;
  let last: number;
  if (asked[1] === "") {
    // The last so many bytes.
    const count = Number(asked[2]);
    if (count === 0) return null;
    first = Math.max(0, size - count);
    last = size - 1;
  } else {
    first = Number(asked[1]);
    last = asked[2] === "" ? size - 1 : Math.min(Number(asked[2]), size - 1);
  }
  if (!Number.isSafeInteger(first) || !Number.isSafeInteger(last) || first > last || first >= size) return null;
  return [first, last];
}
