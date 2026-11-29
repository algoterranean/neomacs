// The application's icon (ALG-23): `assets/icon.png`, which the build puts
// beside the main bundle. It is a square PNG with nothing around the picture:
// what was white in the drawing is transparent.
import { app, nativeImage, type NativeImage } from "electron";
import path from "node:path";
import { bodySize, centred } from "./dockicon.ts";

export function appIconPath(): string {
  return path.join(__dirname, "icon.png");
}

export function appIcon(): NativeImage {
  return nativeImage.createFromPath(appIconPath());
}

/**
 * The icon as the Dock draws it: the same picture, smaller, with the margin
 * that the Dock's other icons have (dockicon.ts). The canvas keeps its size.
 */
export function dockIcon(): NativeImage {
  const icon = appIcon();
  if (icon.isEmpty()) return icon;
  const canvas = icon.getSize().width;
  const body = bodySize(canvas);
  const picture = icon.resize({ width: body, height: body, quality: "best" });
  return nativeImage.createFromBitmap(centred(picture.toBitmap(), body, canvas), { width: canvas, height: canvas });
}

/** Put the icon in the Dock. Only macOS has one; elsewhere a window carries the icon (`icon:` in main.ts). */
export function showAppIcon(): void {
  if (process.platform !== "darwin") return;
  const icon = dockIcon();
  // Electron's own icon stays when the file cannot be read.
  if (!icon.isEmpty()) app.dock?.setIcon(icon);
}
