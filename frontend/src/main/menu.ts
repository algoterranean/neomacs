// The application menu, built from the engine's `menu` event (FRONTEND 8.4, ENGINE 8.6).

import { app, type BrowserWindow, Menu } from "electron";
import { type EngineMenuItem, template } from "./menuitems.ts";

export type { EngineMenuItem } from "./menuitems.ts";

export function install(window: BrowserWindow | null, items: EngineMenuItem[], run: (command: string) => void, about: () => void): Menu {
  const mac = process.platform === "darwin";
  const menu = Menu.buildFromTemplate(template(items, { mac, name: app.name, run, about }));
  // One application menu on macOS; a menu per window elsewhere.
  if (mac || window === null) Menu.setApplicationMenu(menu);
  else window.setMenu(menu);
  return menu;
}
