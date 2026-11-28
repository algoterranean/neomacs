"""The language modes (ALG-5): each is chosen for its files, and gives the
things of its language their faces.  A sample of each, with what matters most
in it looked at; not a test of every word of every language."""

from __future__ import annotations

import pytest
from langkit import face_of, faces, mode_of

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


# -- systems, the JVM, .NET, Apple ---------------------------------------------------------------


def test_c_and_cpp() -> None:
    code = (
        "#include <stdio.h>\n"
        "#define MAX 10\n"
        "struct point { int x; };\n"
        "static size_t count(const char *s) { /* how many */\n"
        "    return strlen(s) + MAX; // done\n"
        "}\n"
    )
    lines = faces("c", code)
    assert lines[0] == [("#include", "decorator"), ("<stdio.h>", "string")]
    assert lines[1] == [("#define", "decorator"), ("MAX", "constant"), ("10", "number")]
    assert lines[2][:3] == [("struct", "keyword"), ("point", "type"), ("int", "type")]
    assert lines[3][:5] == [
        ("static", "keyword"), ("size_t", "type"), ("count", "function"), ("const", "keyword"),
        ("char", "type"),
    ]  # fmt: skip
    assert lines[3][-1] == ("/* how many */", "comment")
    assert lines[4] == [
        ("return", "keyword"),
        ("strlen", "function"),
        ("MAX", "constant"),
        ("// done", "comment"),
    ]
    cpp = faces(
        "cpp", "template <typename T> class Box : public Base { virtual ~Box() = default; };\n"
    )[0]
    assert (
        ("template", "keyword") in cpp and ("typename", "keyword") in cpp and ("Box", "type") in cpp
    )
    assert ("virtual", "keyword") in cpp and ("public", "keyword") in cpp
    assert face_of("cpp", "auto p = nullptr;", "nullptr") == "constant"
    assert mode_of("a.c") == mode_of("a.h") == "c" and mode_of("a.cpp") == mode_of("a.hpp") == "cpp"
    assert modes.lookup("cpp").display() == "C++"


def test_rust_go_and_zig() -> None:
    rust = faces(
        "rust",
        "#[derive(Debug)]\npub fn area<'a>(s: &'a Shape) -> f64 { println!(\"{}\", 'x'); None }\n",
    )
    assert rust[0] == [("#[derive(Debug)]", "decorator")]
    assert rust[1][:3] == [("pub", "keyword"), ("fn", "keyword"), ("area", "function")]
    assert (
        ("'a", "decorator") in rust[1]
        and ("Shape", "type") in rust[1]
        and ("f64", "type") in rust[1]
    )
    assert ("println!", "function") in rust[1] and ("'x'", "string") in rust[1]
    assert ("None", "constant") in rust[1]
    go = faces(
        "go",
        "package main\nfunc Sum(xs []int) (total int) { return len(xs) }\nvar s = `raw\nmore`\n",
    )
    assert go[0] == [("package", "keyword"), ("main", "type")]
    assert go[1][:2] == [("func", "keyword"), ("Sum", "function")]
    assert ("int", "type") in go[1] and ("len", "function") in go[1]
    assert go[2][-1] == ("`raw", "string") and go[3] == [("more`", "string")]
    zig = faces(
        "zig",
        'const std = @import("std"); // top\npub fn main() !void { var x: u8 = undefined; }\n',
    )
    assert zig[0] == [
        ("const", "keyword"),
        ("@import", "function"),
        ('"std"', "string"),
        ("// top", "comment"),
    ]
    assert (
        ("main", "function") in zig[1]
        and ("void", "type") in zig[1]
        and ("undefined", "constant") in zig[1]
    )
    assert (mode_of("a.rs"), mode_of("a.go"), mode_of("go.mod"), mode_of("a.zig")) == (
        "rust",
        "go",
        "go",
        "zig",
    )


def test_assembly() -> None:
    lines = faces("asm", "; entry point\n_start:\n\tmovq $60, %rax  # exit\n\t.globl _start\n")
    assert lines[0] == [("; entry point", "comment")]
    assert lines[1] == [("_start", "function")]
    assert lines[2] == [
        ("movq", "keyword"),
        ("$60", "number"),
        ("%rax", "constant"),
        ("# exit", "comment"),
    ]
    assert lines[3][0] == (".globl", "decorator")
    assert mode_of("boot.s") == mode_of("boot.asm") == "asm"


def test_java_kotlin_and_scala() -> None:
    java = faces(
        "java",
        "@Override\npublic final class Box<T> extends Base {\n  int size() { return MAX + items.size(); }\n}\n",
    )
    assert java[0] == [("@Override", "decorator")]
    assert java[1][:4] == [
        ("public", "keyword"),
        ("final", "keyword"),
        ("class", "keyword"),
        ("Box", "type"),
    ]
    assert java[2] == [
        ("int", "type"), ("size", "function"), ("return", "keyword"), ("MAX", "constant"), ("size", "function"),
    ]  # fmt: skip
    kotlin = faces("kotlin", 'data class P(val x: Int)\nfun show(p: P?) = println("$p") // out\n')
    assert kotlin[0][:3] == [("data", "keyword"), ("class", "keyword"), ("P", "type")]
    assert ("Int", "type") in kotlin[0]
    assert kotlin[1][:2] == [("fun", "keyword"), ("show", "function")] and kotlin[1][-1] == (
        "// out",
        "comment",
    )
    scala = faces("scala", "object Main extends App { def twice(n: Int): Int = n * 2 }\n")[0]
    assert scala[:3] == [("object", "keyword"), ("Main", "type"), ("extends", "keyword")]
    assert ("def", "keyword") in scala and ("twice", "function") in scala
    assert (mode_of("A.java"), mode_of("a.kt"), mode_of("build.sbt")) == ("java", "kotlin", "scala")


def test_csharp_and_fsharp() -> None:
    cs = faces(
        "csharp",
        "#region x\n[Serializable]\npublic record Point(int X) { string Name => nameof(X); }\n",
    )
    assert cs[0] == [("#region", "decorator")] and cs[1] == [("[Serializable]", "decorator")]
    assert cs[2][:3] == [("public", "keyword"), ("record", "keyword"), ("Point", "type")]
    assert (
        ("int", "type") in cs[2] and ("string", "type") in cs[2] and ("nameof", "function") in cs[2]
    )
    fs = faces(
        "fsharp",
        "(* a\n comment *)\nlet rec fact n = if n = 0 then 1 else n * fact (n - 1) // done\n",
    )
    assert fs[0] == [("(* a", "comment")] and fs[1] == [(" comment *)", "comment")]
    assert fs[2][:2] == [("let", "keyword"), ("rec", "keyword")] and fs[2][-1] == (
        "// done",
        "comment",
    )
    assert ("if", "keyword") in fs[2] and ("then", "keyword") in fs[2]
    assert mode_of("A.cs") == "csharp" and mode_of("a.fsx") == "fsharp"
    assert modes.lookup("csharp").display() == "C#" and modes.lookup("fsharp").display() == "F#"


def test_swift_and_objective_c() -> None:
    swift = faces(
        "swift",
        '@MainActor final class Model: ObservableObject {\n  func load(id: Int) async throws -> String { "x" }\n}\n',
    )
    assert swift[0][:4] == [
        ("@MainActor", "decorator"),
        ("final", "keyword"),
        ("class", "keyword"),
        ("Model", "type"),
    ]
    assert swift[1][:2] == [("func", "keyword"), ("load", "function")]
    assert (
        ("Int", "type") in swift[1]
        and ("throws", "keyword") in swift[1]
        and ('"x"', "string") in swift[1]
    )
    objc = faces(
        "objc",
        '#import "A.h"\n@interface Thing : NSObject\n- (void)say { NSLog(@"hi %d", YES); }\n@end\n',
    )
    assert objc[0] == [("#import", "decorator"), ('"A.h"', "string")]
    assert objc[1] == [("@interface", "keyword"), ("Thing", "type"), ("NSObject", "type")]
    assert ("void", "type") in objc[2] and ("NSLog", "function") in objc[2]
    assert ('"hi %d"', "string") in objc[2] and ("YES", "constant") in objc[2]
    assert objc[3] == [("@end", "keyword")]
    assert mode_of("a.swift") == "swift" and mode_of("a.m") == mode_of("a.mm") == "objc"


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
