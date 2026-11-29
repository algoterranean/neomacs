"""Step 12, F5: themes; and ALG-14, themes as files (doc/THEMES.md)."""

from __future__ import annotations

import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from neomacs.display import faces, themes
from neomacs.testing import Client, RemoteError, running_engine
from neomacs.testing.headless import HeadlessUI


def value(client: Client, expr: str) -> Any:
    return eval(client.eval(expr))  # noqa: S307 - a repr from our own engine


@pytest.fixture
def ui(engine_path: Path) -> Iterator[HeadlessUI]:
    with HeadlessUI(engine_path, rows=10, cols=60) as session:
        session.eval(
            f"_w = ed.frames[{session.frame_id}].window; _b = ed.buffers.new('code.py'); "
            "_b.set_mode('python'); _b.insert(0, 'def f():\\n    return \"s\"\\n'); _w.show(_b)"
        )
        yield session
        session.eval("ed.options.theme = 'dark'; ed.faces.own.clear(); ed.faces.load_theme('dark')")
        session.client.notify("ui.detach")


def colours(ui: HeadlessUI) -> dict[str, Any]:
    """What the frontend has been told: the default face, a keyword's, and the chrome's."""
    model = ui.model
    line = ui.view.line(1)
    assert line is not None
    keyword = next(run[2] for run in line[1] if run[1] == "def")
    return {
        "default": model.faces[0],
        "keyword": model.faces[keyword],
        "popup": model.faces[model.ui_faces["popup"]],
        "modeline": model.faces[model.ui_faces["modeline"]],
    }


def test_both_themes_give_every_face_the_frontend_draws_with() -> None:
    assert faces.themes == {}  # the two that come with the editor are files now
    for name in ("dark", "light"):
        theme = themes.resolve(name).faces
        assert set(faces.UI_FACES) <= set(theme)
        assert all(set(attrs) <= faces.ATTRIBUTES for attrs in theme.values())


def test_selecting_a_theme_recolours_everything_and_sends_no_text_again(ui: HeadlessUI) -> None:
    dark = colours(ui)
    assert dark["default"] == {"fg": "#d4d4d4", "bg": "#1e1e1e"}
    assert dark["keyword"] == {"fg": "#c586c0"} and dark["popup"]["bg"] == "#252526"
    ui.eval("_lines_before = _w._held")
    ui.keys("M-x")
    ui.type("theme.select")
    ui.keys("<return>")
    assert ui.candidates() == ["dark", "light"]
    ui.type("light")
    ui.keys("<return>")
    assert ui.message == "Theme: light"
    light = colours(ui)
    assert light["default"] == {"fg": "#1f2328", "bg": "#ffffff"}
    assert light["keyword"] == {"fg": "#a626a4"}
    assert light["popup"] == {"fg": "#1f2328", "bg": "#f6f8fa"}
    assert light["modeline"] == {"fg": "#1f2328", "bg": "#d0d7de"}
    assert value(ui.client, "(ed.options.theme, ed.faces.theme)") == ("light", "light")
    # The same lines are held, with the same face ids: only the faces were sent.
    assert value(ui.client, "_w._held == _lines_before") is True
    assert ui.text_rows_shown()[0] == " 1 def f():"


def test_a_second_frame_changes_too_and_a_new_one_starts_in_the_theme(
    ui: HeadlessUI, engine_path: Path
) -> None:
    with HeadlessUI(engine_path, rows=6, cols=40) as second:
        ui.eval("ed.options.theme = 'light'")
        second.idle()
        assert second.model.faces[0] == {"fg": "#1f2328", "bg": "#ffffff"}
    with HeadlessUI(engine_path, rows=6, cols=40) as third:
        assert third.model.faces[0] == {"fg": "#1f2328", "bg": "#ffffff"}


def test_a_face_the_user_defined_keeps_its_attributes_across_themes(ui: HeadlessUI) -> None:
    ui.eval("ed.faces.define('keyword', fg='#ff0000', weight='bold')")
    assert colours(ui)["keyword"] == {"fg": "#ff0000", "weight": "bold"}
    ui.eval("ed.options.theme = 'light'")
    after = colours(ui)
    assert after["keyword"] == {"fg": "#ff0000", "weight": "bold"}
    assert after["default"]["bg"] == "#ffffff"


def test_a_theme_can_be_defined_and_goes_with_whoever_defined_it(ui: HeadlessUI) -> None:
    ui.eval(
        "from neomacs.display.faces import define_theme\n"
        "define_theme('sepia', {'default': {'fg': '#433422', 'bg': '#f4ecd8'}}, base='light')"
    )
    ui.eval("ed.options.theme = 'sepia'")
    sepia = colours(ui)
    assert sepia["default"] == {"fg": "#433422", "bg": "#f4ecd8"}
    assert sepia["keyword"] == {"fg": "#a626a4"}  # from the theme it was built on
    with pytest.raises(RemoteError, match="unknown face attributes in default"):
        ui.client.eval("define_theme('bad', {'default': {'colour': 'red'}})")
    with pytest.raises(RemoteError, match="no theme called nowhere"):
        ui.client.eval("define_theme('bad', {}, base='nowhere')")
    ui.eval("ed.options.theme = 'dark'")
    ui.eval("__import__('neomacs.ownership').ownership.ownership.release('neomacs_scratch')")
    assert (
        value(ui.client, "'sepia' in __import__('neomacs.display.faces').display.faces.themes")
        is False
    )


def test_a_theme_that_does_not_exist_is_kept_until_there_is_one(ui: HeadlessUI) -> None:
    # (THEMES T13.)  It may be defined later, by code that has not run yet.
    ui.eval("ed.options.theme = 'no-such-theme'")
    assert ui.message == "There is no theme called no-such-theme"
    assert value(ui.client, "ed.faces.theme") == "dark"
    assert colours(ui)["default"] == {"fg": "#d4d4d4", "bg": "#1e1e1e"}
    ui.eval(
        "from neomacs.display.faces import define_theme\n"
        "define_theme('no-such-theme', {'default': {'fg': '#111111', 'bg': '#eeeeee'}},"
        " base='light')"
    )
    assert value(ui.client, "ed.faces.theme") == "no-such-theme"
    assert colours(ui)["default"] == {"fg": "#111111", "bg": "#eeeeee"}
    # Taken away while it is shown: the editor goes to the one of the two that it was like.
    ui.eval("__import__('neomacs.ownership').ownership.ownership.release('neomacs_scratch')")
    assert colours(ui)["default"] == {"fg": "#1f2328", "bg": "#ffffff"}
    ui.eval("ed.options.theme = 'dark'")
    ui.keys("M-x")
    ui.type("theme.select")
    ui.keys("<return>")
    ui.type("no-such-theme")
    ui.keys("<return>")
    assert ui.message == "There is no theme called no-such-theme"


def test_a_theme_made_in_code_may_write_its_colours_as_a_file_does(ui: HeadlessUI) -> None:
    ui.eval(
        "from neomacs.display.faces import define_theme\n"
        "define_theme('roles', {'keyword': {'fg': 'red'}, 'string': {'fg': 'darken(fg, 0.5)'},"
        " 'type': {'fg': 'rebeccapurple'}}, base='light', family='Mine')"
    )
    found = themes_of(ui, "roles")
    assert found["keyword"] == {"fg": "#cf222e"}  # light's red
    assert found["string"] == {"fg": themes.blend("#000000", "#1f2328", 0.5)}
    assert found["type"] == {"fg": "rebeccapurple"}  # not one of ours: passed on as it was
    assert value(ui.client, "[(i.family, i.appearance, i.origin) for i in "
                 "[__import__('neomacs.display.themes').display.themes.info('roles')]]") == [
        ("Mine", "light", "code")
    ]  # fmt: skip
    ui.eval("__import__('neomacs.ownership').ownership.ownership.release('neomacs_scratch')")


def themes_of(ui: HeadlessUI, name: str) -> dict[str, Any]:
    return value(
        ui.client, f"__import__('neomacs.display.themes').display.themes.resolve({name!r}).faces"
    )


def said(ui: HeadlessUI, text: str) -> None:
    """Wait for a message with TEXT in it: it is said a moment after the save."""
    deadline = time.monotonic() + 5
    while text not in ui.message:
        assert time.monotonic() < deadline, f"not said: {text!r}; the message is {ui.message!r}"
        time.sleep(0.02)
        ui.idle()


MINE = """
[theme]
title = "Mine"
appearance = "dark"

[palette]
bg = "#001122"
fg = "#ddeeff"

[faces]
keyword = { fg = "#ff8800" }
"""


def test_a_persons_own_file_is_found_chosen_and_read_again_when_saved(tmp_path: Path) -> None:
    config = tmp_path / "config"
    (config / "themes").mkdir(parents=True)
    file = config / "themes" / "mine.toml"
    file.write_text(MINE)
    (tmp_path / "meta").mkdir()
    (tmp_path / "meta" / "settings.toml").write_text('[options]\ntheme = "mine"\n')
    env = {"NEOMACS_CONFIG_DIR": str(config), "NEOMACS_META_DIR": str(tmp_path / "meta")}
    with running_engine(env=env) as path, HeadlessUI(path, rows=10, cols=70) as ui:
        # Named in the settings, it is the theme from the start.
        assert value(ui.client, "(ed.options.theme, ed.faces.theme)") == ("mine", "mine")
        assert ui.model.faces[0] == {"fg": "#ddeeff", "bg": "#001122"}
        ui.keys("M-x")
        ui.type("theme.select")
        ui.keys("<return>")
        assert sorted(ui.candidates()) == ["dark", "light", "mine"]
        ui.keys("C-g")
        # Saved with a change, it is read again and the colours change at once.
        ui.open(file)
        ui.eval("_b = ed.buffer; _at = _b.text.index('#001122'); "
                "_b.delete(_at, _at + 7); _b.insert(_at, '#221100'); _b.save()")  # fmt: skip
        said(ui, "Theme mine read again")
        assert ui.model.faces[0] == {"fg": "#ddeeff", "bg": "#221100"}
        # Saved with a mistake, the colours stay, and what is wrong is said.
        ui.eval("_at = _b.text.index('#ff8800'); _b.insert(_at + 1, 'zz'); _b.save()")
        said(ui, "is not a colour")
        assert "mine.toml" in ui.message
        assert ui.model.faces[0] == {"fg": "#ddeeff", "bg": "#221100"}
        assert value(ui.client, "ed.faces.theme") == "mine"
        # Put right, it is taken up again.
        ui.eval("_b.delete(_at + 1, _at + 3); _at = _b.text.index('#ddeeff'); "
                "_b.delete(_at, _at + 7); _b.insert(_at, '#ffffff'); _b.save()")  # fmt: skip
        said(ui, "Theme mine read again")
        assert ui.model.faces[0] == {"fg": "#ffffff", "bg": "#221100"}
        # A new file saved there is a theme that can be chosen.
        other = config / "themes" / "other.toml"
        ui.eval(f"_o = ed.buffers.visit({str(other)!r}); _o.insert(0, {MINE!r}); _o.save()")
        said(ui, "Theme other read again")
        ui.eval("ed.options.theme = 'other'")
        assert value(ui.client, "ed.faces.theme") == "other"
        ui.client.notify("ui.detach")


def test_a_theme_named_in_the_settings_and_defined_by_init_is_shown(tmp_path: Path) -> None:
    config = tmp_path / "config"
    config.mkdir()
    (config / "init.py").write_text(
        "from neomacs.display.faces import define_theme\n"
        "define_theme('late', {'default': {'fg': '#010203', 'bg': '#fdfeff'}}, base='light')\n"
    )
    (tmp_path / "meta").mkdir()
    (tmp_path / "meta" / "settings.toml").write_text('[options]\ntheme = "late"\n')
    env = {"NEOMACS_CONFIG_DIR": str(config), "NEOMACS_META_DIR": str(tmp_path / "meta")}
    with running_engine(env=env) as path, HeadlessUI(path, rows=6, cols=40) as ui:
        assert value(ui.client, "(ed.options.theme, ed.faces.theme)") == ("late", "late")
        assert ui.model.faces[0] == {"fg": "#010203", "bg": "#fdfeff"}
        assert "no theme" not in ui.message
        ui.client.notify("ui.detach")
    (tmp_path / "meta" / "settings.toml").write_text('[options]\ntheme = "never"\n')
    with running_engine(env=env) as path, HeadlessUI(path, rows=6, cols=40) as ui:
        ui.idle()
        assert ui.message == "There is no theme called never"  # said to whoever attaches
        assert value(ui.client, "ed.faces.theme") == "dark"
        ui.client.notify("ui.detach")
