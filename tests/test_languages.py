"""The language modes (ALG-5): each is chosen for its files, and gives the
things of its language their faces.  A sample of each, with what matters most
in it looked at; not a test of every word of every language."""

from __future__ import annotations

import pytest
from langkit import faces, mode_of

from neomacs import modes

# -- web ---------------------------------------------------------------------------------


def test_javascript() -> None:
    code = (
        "// a comment\n"
        "import { thing } from './mod.js';\n"
        "export class Widget extends Base {\n"
        "  async render(count = 2) { return `<b>${count}\n"
        "  lines</b>`; }\n"
        "}\n"
        "const total = compute(MAX, null) /* note */;\n"
        "function greet(name) { if (name === undefined) throw new Error('none'); }\n"
    )
    lines = faces("javascript", code)
    assert lines[0] == [("// a comment", "comment")]
    assert lines[1] == [("import", "keyword"), ("from", "keyword"), ("'./mod.js'", "string")]
    assert lines[2][:4] == [
        ("export", "keyword"),
        ("class", "keyword"),
        ("Widget", "type"),
        ("extends", "keyword"),
    ]
    assert ("`<b>${count}", "string") in lines[3] and lines[4][0] == ("  lines</b>`", "string")
    assert ("compute", "function") in lines[6] and ("null", "constant") in lines[6]
    assert ("/* note */", "comment") in lines[6]
    assert lines[7][:2] == [("function", "keyword"), ("greet", "function")]
    assert ("Error", "function") in lines[7]  # called: `new Error(...)`
    assert (
        mode_of("app.mjs") == "javascript" and mode_of("x", "#!/usr/bin/env node") == "javascript"
    )


def test_typescript() -> None:
    code = (
        "interface Shape { readonly sides: number; name?: string }\n"
        "export type Id = string | number;\n"
        "@Component\n"
        "abstract class Base<T> implements Shape { private x: T; }\n"
        "enum Colour { Red }\n"
    )
    lines = faces("typescript", code)
    assert lines[0][:2] == [("interface", "keyword"), ("Shape", "type")]
    assert ("readonly", "keyword") in lines[0] and ("number", "type") in lines[0]
    assert lines[1][:3] == [("export", "keyword"), ("type", "keyword"), ("Id", "type")]
    assert lines[2] == [("@Component", "decorator")]
    assert ("abstract", "keyword") in lines[3] and ("implements", "keyword") in lines[3]
    assert lines[4][:2] == [("enum", "keyword"), ("Colour", "type")]
    assert mode_of("a.ts") == mode_of("b.tsx") == "typescript"
    assert modes.lookup("typescript").display() == "TypeScript"


def test_html_and_xml() -> None:
    page = (
        "<!DOCTYPE html>\n"
        '<a href="x.html" class=\'big\'>Don\'t &amp; "do"</a>\n'
        "<!-- a comment\n"
        "  over lines --> <br/>\n"
    )
    lines = faces("html", page)
    assert lines[0] == [("<!DOCTYPE", "decorator")]
    assert lines[1] == [
        ("a", "keyword"), ("href", "type"), ('"x.html"', "string"), ("class", "type"),
        ("'big'", "string"), ("&amp;", "constant"), ("a", "keyword"),
    ]  # fmt: skip
    assert lines[2] == [("<!-- a comment", "comment")]
    assert lines[3] == [("  over lines -->", "comment"), ("br", "keyword")]
    xml = faces("xml", '<?xml version="1.0"?>\n<ns:item id="3"><![CDATA[a < b]]></ns:item>\n')
    assert xml[0][0] == ("<?xml", "decorator") and ('"1.0"', "string") in xml[0]
    assert xml[1][:3] == [("ns:item", "keyword"), ("id", "type"), ('"3"', "string")]
    assert ("<![CDATA[a < b]]>", "string") in xml[1]
    assert mode_of("index.htm") == "html" and mode_of("icon.svg") == mode_of("App.csproj") == "xml"


def test_css_and_scss() -> None:
    sheet = (
        "@media (min-width: 40em) {\n"
        "  .card > a:hover, #main { /* note */\n"
        "    color: #ff00aa !important;\n"
        "    margin-top: 1.5em;\n"
        "    --gap: calc(100% - 4px);\n"
        "    display: none;\n"
        "  }\n"
        "}\n"
    )
    lines = faces("css", sheet)
    assert lines[0][0] == ("@media", "keyword") and ("40em", "number") in lines[0]
    assert lines[1] == [(".card", "function"), ("#main", "function"), ("/* note */", "comment")]
    assert lines[2] == [("color", "type"), ("#ff00aa", "number"), ("!important", "keyword")]
    assert lines[3] == [("margin-top", "type"), ("1.5em", "number")]
    assert lines[4][:2] == [("--gap", "type"), ("calc", "function")]
    assert lines[5] == [("display", "type"), ("none", "constant")]
    scss = faces("scss", "$gap: 4px; // spacing\n.a { margin: $gap; @include big; }\n")
    assert scss[0] == [("$gap", "constant"), ("4px", "number"), ("// spacing", "comment")]
    assert ("$gap", "constant") in scss[1] and ("@include", "keyword") in scss[1]
    assert mode_of("a.css") == "css" and mode_of("a.less") == mode_of("a.scss") == "scss"


# -- data and configuration ----------------------------------------------------------------


def test_json() -> None:
    lines = faces(
        "json", '{\n  "name": "x: y", "n": [1.5, true, null], // jsonc\n  "url": "http://a/b"\n}\n'
    )
    assert lines[1] == [
        ('"name"', "type"), ('"x: y"', "string"), ('"n"', "type"), ("1.5", "number"),
        ("true", "constant"), ("null", "constant"), ("// jsonc", "comment"),
    ]  # fmt: skip
    assert lines[2] == [('"url"', "type"), ('"http://a/b"', "string")]  # no comment in a string
    assert mode_of("package.json") == mode_of("tsconfig.jsonc") == mode_of(".eslintrc") == "json"


def test_yaml() -> None:
    text = (
        "---\n"
        "name: neomacs  # the name\n"
        "on: [push, pull_request]\n"
        "jobs:\n"
        "  - run-on: &default ubuntu-latest\n"
        "    \"quoted key\": 'it''s'\n"
        "    script: |\n"
        "      echo hi\n"
        "    again: *default\n"
        "    ok: true\n"
    )
    lines = faces("yaml", text)
    assert lines[0] == [("---", "keyword")]
    assert lines[1] == [("name", "type"), ("# the name", "comment")]
    assert lines[2][0] == ("on", "type")
    assert lines[3] == [("jobs", "type")]
    assert lines[4] == [("run-on", "type"), ("&default", "decorator")]
    assert lines[5][0] == ('"quoted key"', "type")
    assert lines[6] == [("script", "type"), ("|", "keyword")]
    assert lines[8] == [("again", "type"), ("*default", "decorator")]
    assert lines[9] == [("ok", "type"), ("true", "constant")]
    assert mode_of("ci.yml") == mode_of("x.yaml") == "yaml"


def test_toml() -> None:
    text = (
        "[tool.ruff]  # a table\n"
        'line-length = 100\nname = "x"\n'
        "[[bin]]\n"
        "when = 2026-11-28T10:00:00Z\n"
        'text = """\nover lines"""\n'
        "on = true\n"
    )
    lines = faces("toml", text)
    assert lines[0] == [("[tool.ruff]", "keyword"), ("# a table", "comment")]
    assert lines[1] == [("line-length", "type"), ("100", "number")]
    assert lines[2] == [("name", "type"), ('"x"', "string")]
    assert lines[3] == [("[[bin]]", "keyword")]
    assert lines[4] == [("when", "type"), ("2026-11-28T10:00:00Z", "number")]
    assert lines[5] == [("text", "type"), ('"""', "string")] and lines[6] == [
        ('over lines"""', "string")
    ]
    assert lines[7] == [("on", "type"), ("true", "constant")]
    assert mode_of("pyproject.toml") == mode_of("uv.lock") == mode_of("Pipfile") == "toml"


def test_ini_editorconfig_and_dotenv() -> None:
    lines = faces("ini", "; a comment\n[core]\n  editor = vim # which\nname: value\nbare = true\n")
    assert lines[0] == [("; a comment", "comment")]
    assert lines[1] == [("[core]", "keyword")]
    assert lines[2] == [("editor", "type"), ("# which", "comment")]
    assert lines[3] == [("name", "type")]
    assert lines[4] == [("bare", "type"), ("true", "constant")]
    config = faces("editorconfig", "root = true\n[*.py]\nindent_style = space\n")
    assert config[1] == [("[*.py]", "keyword")] and config[2] == [
        ("indent_style", "type"),
        ("space", "constant"),
    ]
    env = faces("dotenv", '# secrets\nexport API_KEY="abc"\nHOME_DIR=$HOME/x${USER}\n')
    assert env[0] == [("# secrets", "comment")]
    assert env[1] == [("export", "keyword"), ("API_KEY", "type"), ('"abc"', "string")]
    assert env[2] == [("HOME_DIR", "type"), ("$HOME", "constant"), ("${USER}", "constant")]
    assert mode_of("setup.cfg") == mode_of(".gitconfig") == "ini"
    assert mode_of(".editorconfig") == "editorconfig"
    assert mode_of(".env") == mode_of(".env.local") == mode_of("prod.env") == "dotenv"


def test_csv() -> None:
    lines = faces("csv", 'name,count,"a, quoted ""field"""\nx1,3.5,-2\n')
    assert lines[0] == [('"a, quoted "', "string"), ('"field"', "string"), ('""', "string")]
    assert lines[1] == [("3.5", "number"), ("-2", "number")]
    assert mode_of("data.csv") == mode_of("data.tsv") == "csv"


# -- every mode ------------------------------------------------------------------------------


def _highlighted() -> list[str]:
    """The modes that highlight, and that a user can choose."""
    found: list[str] = []
    for name in sorted(modes.modes):
        mode = modes.lookup(name)
        if mode is not None and mode.highlight and mode.interactive and not mode.minor:
            found.append(name)
    return found


@pytest.mark.parametrize("name", _highlighted())
def test_every_mode_that_highlights_is_sound(name: str) -> None:
    import re

    mode = modes.lookup(name)
    assert mode is not None
    for which in ("rules", "string_rules"):
        for source, _faces in getattr(mode, which):
            re.compile(source)  # a mistake in one would silently lose it
    # Text of no language in particular is highlighted without complaint,
    # whatever it runs into: quotes left open, brackets, marks of every kind.
    awkward = (
        "x = \"open 'and `more\n\t<a b=c> # // -- ; % /* (* {- [[ ]] */\n\\ $v @w #x !y 12ab\n"
    )
    for line in faces(name, awkward):
        for piece, face in line:
            assert piece and face
    # A user can tell it by its name in the status bar, and choose it by a command.
    assert mode.display() and not mode.display().islower()
