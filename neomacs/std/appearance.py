"""Standard commands and options: how the editor looks (doc/THEMES.md)."""

from __future__ import annotations

from typing import Any

from neomacs.commands import command
from neomacs.completion import Candidate, FunctionCompleter, rank
from neomacs.display import faces, themes
from neomacs.editor import Editor, ed
from neomacs.errors import NeomacsError
from neomacs.hooks import ui_attached
from neomacs.options import Option
from neomacs.text.buffer import Buffer, after_save


def wanted() -> str:
    """The theme the options ask for."""
    return str(ed.options.theme)


def _show() -> None:
    """Show the theme the options ask for, if there is one of that name.

    One named before it is defined (in `settings.toml`, which is read before
    the code that may define it) is shown when it appears (THEMES T13)."""
    name = wanted()
    try:
        if not themes.exists(name) or ed.faces.theme == name:
            ed.faces.refresh()  # the one in use may have changed, or gone
        else:
            ed.faces.load_theme(name)
    except themes.ThemeError as exc:
        ed.message(str(exc), kind="error")  # and the colours stay as they were


def _apply(value: Any, buffer: Any) -> None:
    if buffer is not None:
        return
    if not themes.exists(value) and ed.frames:
        ed.message(f"There is no theme called {value}", kind="warning")
    _show()


theme = Option(
    "theme",
    str,
    faces.DEFAULT_THEME,
    "The theme: what colours everything has. Your own go in the `themes` directory"
    " of the configuration directory, as TOML files.",
    choices=themes.names,
    strict=False,
    group="Appearance",
)
theme.on_change.add(_apply)


def _current() -> Editor | None:
    from neomacs.editor import _current as current  # pyright: ignore[reportPrivateUsage]

    return current.get(None)


def _themes_changed() -> None:
    if _current() is not None:
        _show()


themes.changed.add(_themes_changed)


def _saved(buffer: Buffer) -> None:
    """A theme's file was saved: it is read again (THEMES T16)."""
    editor = _current()
    file = buffer.file
    if editor is None or file is None or not themes.holds(file):
        return
    themes.invalidate(file.resolve())
    name = file.stem
    try:
        themes.resolve(name)
        said, kind = f"Theme {name} read again", "info"
    except themes.ThemeError as exc:
        said, kind = str(exc), "error"
    loop = editor.loop
    if loop is not None:  # after what the command that saved it has to say
        loop.call_later(0.05, lambda: editor.guard("a message", editor.message, said, kind))
    else:
        editor.message(said, kind=kind)


after_save.add(_saved)


def _tell_of_a_missing_theme(frame: Any) -> None:
    name = wanted()
    if not themes.exists(name):
        ed.message(f"There is no theme called {name}", kind="warning", frame=frame)


ui_attached.add(_tell_of_a_missing_theme)


@command(name="theme.select")
async def select_theme() -> None:
    """Choose a theme.  Every window changes at once."""
    names = [Candidate(name) for name in themes.names()]
    name = await ed.minibuffer.read(
        "Theme: ", completer=FunctionCompleter(lambda text: rank(names, text)), history="themes"
    )
    if not themes.exists(name):
        raise NeomacsError(f"There is no theme called {name}")
    ed.options.theme = name
    ed.message(f"Theme: {name}")


@command(name="theme.check")
async def check_theme() -> None:
    """Say what the theme in use leaves unset, and what in it is hard to read."""
    name = ed.faces.theme
    lines = themes.describe(themes.check(name), verbose=True)
    ed.message("\n".join([f"Theme {name}", *(lines or ["nothing to report"])]))
