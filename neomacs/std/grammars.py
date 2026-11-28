"""Standard commands: grammars the editor builds for itself (doc/GRAMMARS.md)."""

from __future__ import annotations

from neomacs.commands import command
from neomacs.editor import current, ed
from neomacs.errors import NeomacsError
from neomacs.syntax import grammars
from neomacs.syntax import tree as tree_module


def _pin(name: str) -> grammars.Pin:
    known = grammars.pins()
    pin = known.get(name.strip().replace("-", "_"))
    if pin is None:
        raise NeomacsError(
            f"No grammar called {name} is pinned. There are: {', '.join(sorted(known))}"
        )
    return pin


def _look_again(name: str) -> None:
    """The grammar NAME was built or taken away: buffers with a parse tree
    decide again.  All of them, since a language may be inside another (a
    fence in Markdown) and not only the language of the buffer."""
    tree_module.forget(name)
    for buffer in ed.buffers:
        if getattr(buffer.mode, "grammar", None):
            buffer.syntax.reconsider_tree()
    ed.update_frames()


@command(name="grammars.install")
async def install_grammar(name: str = "") -> None:
    """Fetch a grammar's sources and build it, after asking.  They come from
    the grammar's own repository at a pinned release, are checked against a
    pinned checksum, and are compiled with this machine's C compiler."""
    if not name:
        name = await ed.minibuffer.read("Build the grammar for: ", history="grammars")
    pin = _pin(name)
    if grammars.compiler() is None:
        raise NeomacsError("A C compiler is needed to build a grammar, and none was found")
    answer = await ed.minibuffer.read(f"Fetch {pin.url} and compile it on this machine? (y or n) ")
    if answer.strip().lower() not in ("y", "yes"):
        ed.message("Nothing was fetched")
        return
    ed.message(f"Building the grammar for {pin.name}…")
    try:
        await current().in_thread(grammars.install_pin, pin)
    except grammars.GrammarError as exc:
        raise NeomacsError(str(exc)) from None
    _look_again(pin.name)
    ed.message(f"Built the grammar for {pin.name} ({pin.version})")


@command(name="grammars.remove")
async def remove_grammar(name: str = "") -> None:
    """Take away a grammar that was built.  Its language is highlighted from
    its table again."""
    if not name:
        name = await ed.minibuffer.read("Remove the grammar for: ", history="grammars")
    pin = _pin(name)
    if not grammars.remove(pin.name):
        raise NeomacsError(f"The grammar for {pin.name} was not built")
    _look_again(pin.name)
    ed.message(f"Removed the grammar for {pin.name}")


@command(name="grammars.list")
def list_grammars() -> None:
    """Say which grammars can be built, and which have been."""
    have = grammars.installed()
    names = [f"{name}{' (built)' if name in have else ''}" for name in sorted(grammars.pins())]
    ed.message("Grammars: " + ", ".join(names))
