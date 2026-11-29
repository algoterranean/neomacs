// The application's icon (ALG-23): `assets/icon.png`, which the build puts
// beside the main bundle. It is a square PNG with nothing around the picture:
// what was white in the drawing is transparent.
import { app, nativeImage, type NativeImage } from "electron";
import path from "node:path";

export function appIconPath(): string {
  return path.join(__dirname, "icon.png");
}

export function appIcon(): NativeImage {
  return nativeImage.createFromPath(appIconPath());
}

/** Put the icon in the Dock. Only macOS has one; elsewhere a window carries the icon (`icon:` in main.ts). */
export function showAppIcon(): void {
  if (process.platform !== "darwin") return;
  const icon = appIcon();
  // Electron's own icon stays when the file cannot be read.
  if (!icon.isEmpty()) app.dock?.setIcon(icon);
}
