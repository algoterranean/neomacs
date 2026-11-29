// The colours of what the frontend draws around the text (FRONTEND 5.2).
//
// The engine names a face for each (`ui_faces`), and the stylesheet reads them
// as custom properties, so a change of theme changes the chrome as it changes
// the text: by rewriting rules, with no element touched.

import { colour } from "./faces.ts";
import type { FaceAttrs } from "./model.ts";

// Custom property -> [the face it comes from, which of its colours].  The
// face "default" is face 0.  The faces are those of doc/THEMES.md 5; the
// stylesheet has no colour of its own, so every one it uses is here.
const SOURCES: [string, string, "fg" | "bg"][] = [
  ["--nm-bg", "default", "bg"],
  ["--nm-fg", "default", "fg"],
  ["--nm-dim", "dim", "fg"],
  ["--nm-placeholder", "placeholder", "fg"],
  ["--nm-link", "link", "fg"],
  ["--nm-info", "info", "fg"],
  ["--nm-error", "error", "fg"],
  ["--nm-warning", "warning", "fg"],
  ["--nm-added", "added", "fg"],
  ["--nm-surface", "popup", "bg"],
  ["--nm-surface-fg", "popup", "fg"],
  ["--nm-selected", "popup-selected", "bg"],
  ["--nm-selected-fg", "popup-selected", "fg"],
  ["--nm-popup-note", "popup-note", "fg"],
  ["--nm-prompt", "prompt", "fg"],
  ["--nm-prompt-bg", "prompt", "bg"],
  ["--nm-raised", "toast", "bg"],
  ["--nm-raised-fg", "toast", "fg"],
  ["--nm-shadow", "shadow", "fg"],
  ["--nm-border", "chrome-border", "fg"],
  ["--nm-divider", "divider", "fg"],
  ["--nm-accent", "accent", "fg"],
  ["--nm-scroll", "scrollbar", "fg"],
  ["--nm-hover", "hover", "bg"],
  ["--nm-list-selected", "list-selected", "bg"],
  ["--nm-list-selected-fg", "list-selected", "fg"],
  ["--nm-input", "input", "bg"],
  ["--nm-input-fg", "input", "fg"],
  ["--nm-button", "button", "bg"],
  ["--nm-button-fg", "button", "fg"],
  ["--nm-modeline", "modeline-bar", "bg"],
  ["--nm-modeline-fg", "modeline-bar", "fg"],
  ["--nm-meta", "metabar", "bg"],
  ["--nm-meta-fg", "metabar", "fg"],
  ["--nm-sidebar", "sidebar", "bg"],
  ["--nm-sidebar-fg", "sidebar", "fg"],
  ["--nm-sidebar-heading", "sidebar-heading", "fg"],
  ["--nm-status", "statusbar", "bg"],
  ["--nm-status-fg", "statusbar", "fg"],
  ["--nm-tabbar", "tabbar", "bg"],
  ["--nm-tabbar-fg", "tabbar", "fg"],
  ["--nm-tab", "tab", "bg"],
  ["--nm-tab-fg", "tab", "fg"],
  ["--nm-tab-active", "tab-active", "bg"],
  ["--nm-tab-active-fg", "tab-active", "fg"],
  ["--nm-git-modified", "git-modified", "fg"],
  ["--nm-git-staged", "git-staged", "fg"],
  ["--nm-git-untracked", "git-untracked", "fg"],
  ["--nm-git-conflicted", "git-conflicted", "fg"],
  ["--nm-git-deleted", "git-deleted", "fg"],
  ["--nm-git-renamed", "git-renamed", "fg"],
  ["--nm-git-ignored", "git-ignored", "fg"],
  // The pieces of a line of the git panel (WORKSPACE 5.5).
  ["--nm-git-heading", "git-heading", "fg"],
  ["--nm-git-hash", "git-hash", "fg"],
  ["--nm-git-local", "git-branch-local", "fg"],
  ["--nm-git-remote", "git-branch-remote", "fg"],
  ["--nm-git-current", "git-branch-current", "fg"],
  ["--nm-git-tag", "git-tag", "fg"],
  ["--nm-hue-red", "hue-red", "fg"],
  ["--nm-hue-orange", "hue-orange", "fg"],
  ["--nm-hue-yellow", "hue-yellow", "fg"],
  ["--nm-hue-green", "hue-green", "fg"],
  ["--nm-hue-cyan", "hue-cyan", "fg"],
  ["--nm-hue-blue", "hue-blue", "fg"],
  ["--nm-hue-magenta", "hue-magenta", "fg"],
  ["--nm-hue-grey", "hue-grey", "fg"],
  ["--nm-media-backdrop", "media-backdrop", "bg"],
];

// Custom property -> the face whose weight it is, where a face may be bold.
const WEIGHTS: [string, string][] = [
  ["--nm-prompt-weight", "prompt"],
  ["--nm-tab-active-weight", "tab-active"],
];

// Custom property -> the face whose box it is the colour of.  A high contrast
// theme tells things apart by a line around them where another tells them
// apart by their ground (doc/THEMES.md 17.4).  A box that is given as true,
// with no colour, is in the colour of the text.
const BOXES: [string, string][] = [
  ["--nm-tab-box", "tab"],
  ["--nm-tab-active-box", "tab-active"],
  ["--nm-hover-box", "hover"],
  ["--nm-list-selected-box", "list-selected"],
  ["--nm-selected-box", "popup-selected"],
  ["--nm-input-box", "input"],
  ["--nm-button-box", "button"],
];

/** Whether a colour is nearer white than black.  Only #rgb and #rrggbb are judged. */
export function isLight(value: string): boolean {
  let hex = value.startsWith("#") ? value.slice(1) : "";
  if (hex.length === 3 || hex.length === 4) hex = [...hex.slice(0, 3)].map((c) => c + c).join("");
  if (hex.length !== 6 && hex.length !== 8) return false;
  const [r, g, b] = [0, 2, 4].map((i) => parseInt(hex.slice(i, i + 2), 16)) as [number, number, number];
  return 0.2126 * r + 0.7152 * g + 0.0722 * b > 140;
}

/** The custom properties for these faces.  A colour that is not one is left out. */
export function themeVariables(faces: Map<number, FaceAttrs>, uiFaces: Record<string, number>): Record<string, string> {
  const out: Record<string, string> = {};
  for (const [property, face, which] of SOURCES) {
    const id = face === "default" ? 0 : uiFaces[face];
    if (id === undefined) continue;
    const value = colour(faces.get(id)?.[which]);
    if (value) out[property] = value;
  }
  for (const [property, face] of BOXES) {
    const box = faces.get(uiFaces[face] ?? -1)?.box;
    const value = box === true ? "currentColor" : colour(box);
    if (value) out[property] = value;
  }
  for (const [property, face] of WEIGHTS) {
    const weight = faces.get(uiFaces[face] ?? -1)?.weight;
    if (weight === "bold" || weight === "normal") out[property] = weight;
  }
  const background = out["--nm-bg"];
  if (background) out["color-scheme"] = isLight(background) ? "light" : "dark";
  return out;
}

export function applyTheme(target: HTMLElement, variables: Record<string, string>): void {
  for (const [property] of [...SOURCES, ...WEIGHTS, ...BOXES]) {
    const value = variables[property];
    if (value) target.style.setProperty(property, value);
    else target.style.removeProperty(property);
  }
  target.style.setProperty("color-scheme", variables["color-scheme"] ?? "dark");
  // (For a rule that must outdo another only where the theme gives this colour.)
  target.classList.toggle("nm-list-selected-has-fg", "--nm-list-selected-fg" in variables);
}
