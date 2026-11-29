// The margin that the Dock's icon has (ALG-23). The icon's file has nothing
// around its picture. In the Dock that picture would be drawn larger than its
// neighbours, because an icon made from Apple's template leaves a margin: the
// picture is 824 wide on a canvas of 1024. The same margin is added here.
// This file has no Electron in it, so that a unit test can cover it.

/** The width of the picture on a square canvas of the given width. */
export function bodySize(canvas: number): number {
  return Math.round((canvas * 824) / 1024);
}

/**
 * A square bitmap of four bytes to the pixel, `size` wide, placed at the centre
 * of a transparent one that is `canvas` wide.
 */
export function centred(bitmap: Uint8Array, size: number, canvas: number): Buffer {
  if (bitmap.length !== size * size * 4) throw new Error(`a bitmap of ${bitmap.length} bytes is not ${size} pixels square`);
  if (size > canvas) throw new Error(`a picture ${size} wide does not fit on a canvas ${canvas} wide`);
  const out = Buffer.alloc(canvas * canvas * 4);
  const offset = Math.floor((canvas - size) / 2);
  for (let row = 0; row < size; row++) {
    out.set(bitmap.subarray(row * size * 4, (row + 1) * size * 4), ((row + offset) * canvas + offset) * 4);
  }
  return out;
}
