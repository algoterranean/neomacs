// The scale of the interface (FRONTEND 8.5): the engine's percentage, as the
// zoom factor of a window's page.  Zooming the page scales everything on it
// by the one factor (text, bars, sidebars, borders and the spaces between),
// which changing a font size would not.
//
// Nothing of Electron's is used here: the renderer works out the same factor
// with this, for the lengths that must not follow the zoom.

/** The least and the most the engine's option may be, in percent. */
export const MIN_PERCENT = 50;
export const MAX_PERCENT = 300;

/**
 * The zoom factor for PERCENT, or null where it is not a number to act on.
 * One outside the option's range is brought to the nearer end: the engine
 * refuses such a value, so this is only what keeps a page from being asked
 * for a size that nothing could be read at.
 */
export function zoomFactor(percent: unknown): number | null {
  if (typeof percent !== "number" || !Number.isFinite(percent)) return null;
  return Math.min(MAX_PERCENT, Math.max(MIN_PERCENT, percent)) / 100;
}
