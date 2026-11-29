import assert from "node:assert/strict";
import { test } from "node:test";
import type { MenuItemConstructorOptions } from "electron";
import { type EngineMenuItem, template } from "../src/main/menuitems.ts";

const items: EngineMenuItem[] = [
  { label: "File", children: [{ label: "Open…", command: "files.find", key: "C-x C-f" }, { label: "Nothing" }] },
  { label: "Help", children: [{ label: "Describe Key…", command: "describe_key" }] },
];

function host(mac: boolean) {
  const ran: string[] = [];
  let about = 0;
  return { mac, name: "Neomacs", run: (command: string) => ran.push(command), about: () => about++, ran, shown: () => about };
}

const submenu = (menu: MenuItemConstructorOptions | undefined) => (menu?.submenu ?? []) as MenuItemConstructorOptions[];
const click = (item: MenuItemConstructorOptions | undefined) => (item?.click as (() => void) | undefined)?.();

test("an item runs its command, and one with no command cannot be chosen", () => {
  const h = host(false);
  const [file] = template(items, h);
  const [open, nothing] = submenu(file);
  click(open);
  assert.deepEqual(h.ran, ["files.find"]);
  assert.equal(open?.enabled, true);
  assert.equal(nothing?.enabled, false);
});

test("on macOS the application menu comes first, and About is its first item", () => {
  const h = host(true);
  const menus = template(items, h);
  assert.deepEqual(menus.map((m) => m.label), ["Neomacs", "File", "Help"]);
  const about = submenu(menus[0])[0];
  assert.equal(about?.label, "About Neomacs");
  // Not the system's own panel, which says what Electron is (ALG-22).
  assert.equal(about?.role, undefined);
  click(about);
  assert.equal(h.shown(), 1);
  assert.deepEqual(h.ran, []);
  assert.deepEqual(submenu(menus[2]).map((i) => i.label), ["Describe Key…"]);
});

test("elsewhere About is the last item of Help, after a separator", () => {
  const h = host(false);
  const menus = template(items, h);
  assert.deepEqual(menus.map((m) => m.label), ["File", "Help"]);
  const help = submenu(menus[1]);
  assert.deepEqual(help.map((i) => i.label ?? i.type), ["Describe Key…", "separator", "About Neomacs"]);
  click(help[2]);
  assert.equal(h.shown(), 1);
});

test("elsewhere, before the engine has sent a menu, Help holds About alone", () => {
  const menus = template([], host(false));
  assert.deepEqual(menus.map((m) => m.label), ["Help"]);
  assert.deepEqual(submenu(menus[0]).map((i) => i.label), ["About Neomacs"]);
});
