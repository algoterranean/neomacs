"""Highlighting from a parse tree (ALG-6): the languages whose grammars load
on this Python, each against a sample that shows what a parse tree knows and
the table does not.

Loading the parser in a free-threaded Python turns the GIL on unless it is
started with `PYTHON_GIL=0`, so each sample is highlighted in a process of
its own that is.  A grammar that is not installed, or does not load, skips
its test: the table highlights that language either way (`test_languages`).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from functools import cache
from typing import Any

import pytest

SCRIPT = """
import json, sys
import neomacs.editor
from neomacs import modes
from neomacs.text.buffer import Buffer

mode, text = sys.argv[1], sys.stdin.read()
buffer = Buffer("sample", text)
buffer.options.tree_sitter = "always"
buffer.set_mode(modes.lookup(mode))
tree = buffer.syntax.tree
highlighter = buffer.locals["_highlighter"]
lines, kinds = [], []
for line in range(1, buffer.line_count + 1):
    start, end = buffer.line_start(line), buffer.line_end(line)
    # For each character the face of the capture that wins there, which is
    # the later pattern's: this is how the view resolves them.
    top = [(None, "")] * (end - start)
    for a, b, face, priority in highlighter(buffer, start, end):
        for at in range(a - start, b - start):
            if top[at][0] is None or top[at][0] < priority:
                top[at] = (priority, face)
    runs, at = [], 0
    while at < len(top):
        face = top[at][1]
        stop = at
        while stop < len(top) and top[stop][1] == face:
            stop += 1
        if face and face != "default":
            runs.append([buffer[start + at : start + stop], face])
        at = stop
    lines.append(runs)
    # c for code, s for a string, m for a comment: what a command is told.
    kinds.append("".join({"code": "c", "string": "s", "comment": "m"}[buffer.syntax.kind_at(p)] for p in range(start, end)))
print(json.dumps({"tree": tree is not None, "from_tree": highlighter.from_tree, "lines": lines, "kinds": kinds}))
"""


@cache
def loads(grammar: str) -> bool:
    """Whether the parser and GRAMMAR can be loaded in a process started for
    it: from a library the editor built (in `$NEOMACS_GRAMMARS_DIR`, or the
    data directory), or from the grammar's Python package."""
    probe = (
        "import tree_sitter\n"
        "from neomacs.syntax import tree\n"
        f"tree_sitter.Parser(tree_sitter.Language(tree._language_handle({grammar!r})))\n"
    )
    done = subprocess.run(
        [sys.executable, "-c", probe], env={**os.environ, "PYTHON_GIL": "0"},
        capture_output=True, check=False,
    )  # fmt: skip
    return done.returncode == 0


def run(mode: str, grammar: str, text: str) -> dict[str, Any]:
    if not loads(grammar):
        pytest.skip(f"the tree-sitter grammar for {grammar} does not load here")
    done = subprocess.run(
        [sys.executable, "-c", SCRIPT, mode], input=text, text=True, capture_output=True,
        env={**os.environ, "PYTHON_GIL": "0"}, check=False,
    )  # fmt: skip
    assert done.returncode == 0, done.stderr[-2000:]
    result = json.loads(done.stdout.strip().splitlines()[-1])
    assert result["tree"] is True and result["from_tree"] > 0  # it was the tree that answered
    return result


def tree_faces(mode: str, grammar: str, text: str) -> list[list[tuple[str, str]]]:
    """For each line: the runs of text that have a face, as the view shows them."""
    return [[(piece, face) for piece, face in line] for line in run(mode, grammar, text)["lines"]]


def tree_kinds(mode: str, grammar: str, text: str) -> list[str]:
    """For each line, a letter for each character: c code, s string, m comment."""
    return run(mode, grammar, text)["kinds"]


def test_javascript_from_a_parse_tree() -> None:
    lines = tree_faces(
        "javascript",
        "javascript",
        "const half = (x) => x / 2; // a division\n"
        "const re = /ab+c/g.test(s); // a regular expression, not two divisions\n"
        "class Box extends Base { render(n) { return `a ${n + count(1)} b`; } }\n",
    )
    assert lines[0] == [
        ("const", "keyword"), ("half", "function"), ("2", "number"), ("// a division", "comment"),
    ]  # fmt: skip
    # What the table cannot know: this is one literal.
    assert ("/ab+c/g", "string") in lines[1] and ("test", "function") in lines[1]
    assert lines[2][:5] == [
        ("class", "keyword"), ("Box", "type"), ("extends", "keyword"), ("Base", "type"),
        ("render", "function"),
    ]  # fmt: skip
    # Inside a template, what is computed is code again: the string's face
    # stops at `${`, and what is in there has the faces it would have anywhere.
    assert lines[2][5:] == [
        ("return", "keyword"), ("`a ", "string"), ("count", "function"), ("1", "number"),
        (" b`", "string"),
    ]  # fmt: skip


def test_shell_from_a_parse_tree() -> None:
    lines = tree_faces(
        "shell",
        "bash",
        'name="$1" # first\ngreet() { echo "hi ${name}"; }\nif [ $# -eq 0 ]; then exit 1; fi\n'
        "cat <<EOF\nbody of $name, with a # that is no comment\nEOF\n",
    )
    assert lines[0] == [
        ("name", "type"), ('"', "string"), ("$1", "constant"), ('"', "string"), ("# first", "comment"),
    ]  # fmt: skip
    assert (
        lines[1][:2] == [("greet", "function"), ("echo", "function")]
        and ("${name}", "constant") in lines[1]
    )
    assert (
        lines[2][:2] == [("if", "keyword"), ("$#", "constant")] and ("exit", "function") in lines[2]
    )
    # What the table cannot know: the lines of a here-document are its text.
    assert lines[3] == [("cat", "function"), ("EOF", "string")]
    assert lines[4] == [
        ("body of ", "string"), ("$name", "constant"), (", with a # that is no comment", "string"),
    ]  # fmt: skip
    assert lines[5] == [("EOF", "string")]


def test_code_inside_a_string_has_its_own_faces() -> None:
    """What is computed inside a string is put back in the default face, over
    the string's and under the faces of what is in it."""
    shell = tree_faces("shell", "bash", 'echo "now $(date +%s) ok"\n')[0]
    assert shell == [
        ("echo", "function"),
        ('"now ', "string"),
        ("date", "function"),
        (' ok"', "string"),
    ]
    js = tree_faces("javascript", "javascript", "x = `${a ? f(2) : 'no'}`;\n")[0]
    assert js == [
        ("`", "string"),
        ("f", "function"),
        ("2", "number"),
        ("'no'", "string"),
        ("`", "string"),
    ]


def test_a_parse_tree_says_what_is_a_string_and_what_is_a_comment() -> None:
    """Commands ask this (a quote typed inside a string is one quote, not a
    pair), and each grammar names its strings its own way."""

    def kinds(mode: str, grammar: str, text: str, **pieces: str) -> dict[str, str]:
        """The kinds of the characters of each of PIECES of TEXT, which are in it once."""
        line = tree_kinds(mode, grammar, text + "\n")[0]
        return {
            name: line[text.index(piece) : text.index(piece) + len(piece)]
            for name, piece in pieces.items()
        }

    go = kinds(
        "go",
        "go",
        'a := `raw "q"` + "s" // c',
        raw='`raw "q"`',
        plain='"s"',
        note="// c",
        code="a :=",
    )
    assert go == {"raw": "s" * 9, "plain": "sss", "note": "mmmm", "code": "cccc"}
    js = kinds(
        "javascript", "javascript", "x = `a ${b} c` + /re/ + 'q'; /* n */",
        head="`a ", inner="${b}", tail=" c`", regex="/re/", quoted="'q'", note="/* n */",
    )  # fmt: skip
    assert js == {
        "head": "sss", "inner": "cccc", "tail": "sss", "regex": "ssss", "quoted": "sss", "note": "m" * 7,
    }  # fmt: skip
    shell = kinds(
        "shell",
        "bash",
        "echo 'raw' \"a $(ls) b\" # n",
        raw="'raw'",
        head='"a ',
        inner="$(ls)",
        note="# n",
    )
    assert shell == {"raw": "sssss", "head": "sss", "inner": "ccccc", "note": "mmm"}
    c = kinds(
        "c",
        "c",
        "char *s = \"a\"; char q = 'b'; // n",
        string='"a"',
        char="'b'",
        note="// n",
        code="char *s",
    )
    assert c == {"string": "sss", "char": "sss", "note": "mmmm", "code": "c" * 7}


def test_go_from_a_parse_tree() -> None:
    lines = tree_faces(
        "go",
        "go",
        "package main\nfunc (s *Shop) Sum(xs []int) int { return len(xs) + s.total() } // sum\n"
        "var path = `C:\\dir\\`\ntype Shop struct{ n int }\n",
    )
    assert lines[0] == [("package", "keyword"), ("main", "type")]
    assert lines[1][:3] == [("func", "keyword"), ("Shop", "type"), ("Sum", "function")]
    assert ("len", "function") in lines[1] and ("total", "function") in lines[1]
    assert lines[1][-1] == ("// sum", "comment")
    assert lines[2] == [("var", "keyword"), ("`C:\\dir\\`", "string")]
    assert lines[3][:3] == [("type", "keyword"), ("Shop", "type"), ("struct", "keyword")]


def test_c_from_a_parse_tree() -> None:
    lines = tree_faces(
        "c",
        "c",
        "#include <stdio.h>\n#define MAX 10\n"
        "static size_t count(const char *s) { /* how many */ return strlen(s) + MAX; }\n",
    )
    assert lines[0] == [("#include", "decorator"), ("<stdio.h>", "string")]
    assert lines[1] == [
        ("#define", "decorator"),
        ("MAX", "constant"),
    ]  # (the value is the macro's text)
    assert lines[2][:4] == [
        ("static", "keyword"), ("size_t", "type"), ("count", "function"), ("const", "keyword"),
    ]  # fmt: skip
    assert ("/* how many */", "comment") in lines[2] and ("strlen", "function") in lines[2]


def test_a_language_that_extends_one_with_a_grammar_does_not_borrow_it() -> None:
    import neomacs.editor  # noqa: F401  (the modes are registered by it)
    from neomacs import modes

    named = {name: modes.lookup(name).grammar for name in ("javascript", "shell", "go", "c")}
    assert named == {"javascript": "javascript", "shell": "bash", "go": "go", "c": "c"}
    for name in ("cpp", "objc", "go-mod", "scss"):
        assert modes.lookup(name).grammar is None, name
    # `go.mod` is not Go: it keeps its own words, whether or not Go has a tree.
    from langkit import faces, mode_of

    assert mode_of("go.mod") == mode_of("go.work") == "go-mod" and mode_of("main.go") == "go"
    assert faces(
        "go-mod", "module example.com/x\nrequire golang.org/x/text v0.3.0 // indirect\n"
    ) == [
        [("module", "keyword")],
        [("require", "keyword"), ("// indirect", "comment")],
        [],
    ]
    # And each grammar named has its highlights written.
    from neomacs.syntax.tree import QUERIES

    for mode in modes.modes.values():
        if mode.grammar:
            assert (QUERIES / mode.grammar / "highlights.scm").is_file(), mode.grammar


# -- grammars the editor builds for itself (doc/GRAMMARS.md) ----------------------------------
#
# These are skipped unless the grammar has been built: `grammars.install`, or
# `python -m neomacs.syntax.grammars install NAME`, with `NEOMACS_GRAMMARS_DIR`
# naming where if it is not the data directory.


def test_json_from_a_parse_tree() -> None:
    result = run("json", "json", '{"name": "x\\ny", "n": [1.5, true, null]} // c\n')
    assert [tuple(run) for run in result["lines"][0]] == [
        ('"name"', "type"), ('"x', "string"), ("\\n", "constant"), ('y"', "string"), ('"n"', "type"),
        ("1.5", "number"), ("true", "constant"), ("null", "constant"), ("// c", "comment"),
    ]  # fmt: skip
    assert result["kinds"][0] == "c" + "s" * 6 + "cc" + "s" * 6 + "cc" + "sss" + "c" * 21 + "mmmm"


def test_toml_from_a_parse_tree() -> None:
    lines = tree_faces(
        "toml",
        "toml",
        '[tool.ruff] # c\nname = "x # y"\n[[bin]]\nwhen = 2026-11-28T10:00:00Z\na.b = true\n',
    )
    assert lines[:5] == [
        [("tool.ruff", "keyword"), ("# c", "comment")],
        [("name", "type"), ('"x # y"', "string")],
        [("bin", "keyword")],
        [("when", "type"), ("2026-11-28T10:00:00Z", "number")],  # one date, not three numbers
        [("a.b", "type"), ("true", "constant")],
    ]


def test_yaml_from_a_parse_tree() -> None:
    text = "---\nname: neo # c\non: [push, 3]\njobs:\n  - run: &d ubuntu\n    \"q k\": 'v # w'\n    again: *d\n"
    result = run("yaml", "yaml", text)
    assert [[tuple(run) for run in line] for line in result["lines"][:7]] == [
        [("---", "keyword")],
        [("name", "type"), ("# c", "comment")],
        [("on", "type"), ("3", "number")],
        [("jobs", "type")],
        [("run", "type"), ("&d", "decorator")],
        [('"q k"', "type"), ("'v # w'", "string")],
        [("again", "type"), ("*d", "decorator")],
    ]
    # Plain text is not a string to a command; text in quotes is.
    assert result["kinds"][1] == "c" * 10 + "mmm"
    assert result["kinds"][5] == "cccc" + "sssss" + "cc" + "s" * 7


def test_css_from_a_parse_tree() -> None:
    lines = tree_faces(
        "css", "css",
        '@media (min-width: 40em) {\n  .card > a:hover, #main { /* c */\n    color: #ff00aa !important;\n'
        '    background: url("x.png") none;\n  }\n}\n',
    )  # fmt: skip
    assert lines[:4] == [
        [("@media", "keyword"), ("40em", "number")],
        [
            (".card", "function"),
            ("a", "keyword"),
            ("hover", "decorator"),
            ("#main", "function"),
            ("/* c */", "comment"),
        ],
        [("color", "type"), ("#ff00aa", "number"), ("!important", "keyword")],
        [("background", "type"), ("url", "function"), ('"x.png"', "string"), ("none", "constant")],
    ]


def test_html_from_a_parse_tree() -> None:
    result = run(
        "html",
        "html",
        '<!DOCTYPE html>\n<a href="x.html" class=\'big\' hidden>Don\'t &amp; "do"</a>\n<!-- c -->\n',
    )
    lines = [[tuple(run) for run in line] for line in result["lines"]]
    assert lines[0] == [("<!DOCTYPE html>", "decorator")]
    # What the table cannot know: a quote in the text of an element opens nothing.
    assert lines[1] == [
        ("a", "keyword"), ("href", "type"), ('"x.html"', "string"), ("class", "type"), ("'big'", "string"),
        ("hidden", "type"), ("&amp;", "constant"), ("a", "keyword"),
    ]  # fmt: skip
    assert lines[2] == [("<!-- c -->", "comment")]
    assert set(result["kinds"][1][result["kinds"][1].index("sc", 20) + 1 :]) == {"c"}


def test_rust_from_a_parse_tree() -> None:
    lines = tree_faces(
        "rust", "rust",
        "#[derive(Debug)]\npub fn area<'a>(s: &'a Shape) -> f64 { println!(\"{}\", 'x'); s.len() } // c\n"
        'let r = r#"a "q" b"#; /* x /* y */ z */\n',
    )  # fmt: skip
    assert lines[0] == [("#[derive(Debug)]", "decorator")]
    # A lifetime and a character, told apart; a macro; a method.
    assert lines[1] == [
        ("pub", "keyword"), ("fn", "keyword"), ("area", "function"), ("'a", "decorator"), ("'a", "decorator"),
        ("Shape", "type"), ("f64", "type"), ("println!", "function"), ('"{}"', "string"), ("'x'", "string"),
        ("len", "function"), ("// c", "comment"),
    ]  # fmt: skip
    # A raw string with quotes in it, and a comment inside a comment.
    assert lines[2] == [
        ("let", "keyword"),
        ('r#"a "q" b"#', "string"),
        ("/* x /* y */ z */", "comment"),
    ]


def test_typescript_from_a_parse_tree() -> None:
    result = run(
        "typescript", "typescript",
        "interface Shape { readonly sides: number; name?: string }\n"
        "abstract class Base<T> implements Shape { go(): void { f(`a ${g(1)}`); } }\n"
        "const h = (x: number) => <any>x / 2;\n",
    )  # fmt: skip
    lines = [[tuple(run) for run in line] for line in result["lines"]]
    assert lines[0] == [
        ("interface", "keyword"), ("Shape", "type"), ("readonly", "keyword"), ("number", "type"), ("string", "type"),
    ]  # fmt: skip
    assert lines[1] == [
        ("abstract", "keyword"), ("class", "keyword"), ("Base", "type"), ("T", "type"), ("implements", "keyword"),
        ("Shape", "type"), ("go", "function"), ("void", "type"), ("f", "function"), ("`a ", "string"),
        ("g", "function"), ("1", "number"), ("`", "string"),
    ]  # fmt: skip
    # A cast, and a division after it: no element, no regex.
    assert lines[2] == [
        ("const", "keyword"),
        ("h", "function"),
        ("number", "type"),
        ("any", "type"),
        ("2", "number"),
    ]
    assert set(result["kinds"][0]) == {"c"}  # the type called `string` is not a string


def test_tsx_from_a_parse_tree() -> None:
    lines = tree_faces(
        "tsx", "tsx", 'const App = (p: Props) => <div className="a">{p.n} <Item id={1} /></div>;\n'
    )
    assert lines[0] == [
        ("const", "keyword"), ("App", "function"), ("Props", "type"), ("div", "keyword"), ("className", "type"),
        ('"a"', "string"), ("Item", "keyword"), ("id", "type"), ("1", "number"), ("div", "keyword"),
    ]  # fmt: skip


def test_python_from_a_grammar_built_here() -> None:
    lines = tree_faces("python", "python", 'def f(x):\n    return f"a {x + 1}"  # c\n')
    assert lines[1] == [
        ("return", "keyword"), ('f"a ', "string"), ("1", "number"), ('"', "string"), ("# c", "comment"),
    ]  # fmt: skip


# -- one language inside another ------------------------------------------------------------------


def needs(*grammars: str) -> None:
    for grammar in grammars:
        if not loads(grammar):
            pytest.skip(f"the tree-sitter grammar for {grammar} does not load here")


def test_markdown_from_three_kinds_of_parse_tree() -> None:
    """Its blocks from one grammar, what is in a paragraph from another, and
    what is in a fence from the grammar of the language the fence names."""
    needs("markdown_inline", "python")
    lines = tree_faces(
        "markdown", "markdown",
        "# Title *x* and `c`\n"
        "Some **bold**, [a link](http://x.y), \\* and <b>t</b>\n"
        "\n"
        "- item *one*\n"
        "- [ ] task\n"
        "\n"
        "> quoted `q`\n"
        "\n"
        "```python\n"
        'def f(): return "s" # c\n'
        "```\n"
        "\n"
        "```nosuch\n"
        "def f(): pass\n"
        "```\n",
    )  # fmt: skip
    # A heading keeps its face around what is marked in it.
    assert lines[0] == [
        ("# Title ", "keyword"),
        ("*x*", "italic"),
        (" and ", "keyword"),
        ("`c`", "string"),
    ]
    assert lines[1] == [
        ("**bold**", "bold"), ("a link", "function"), ("http://x.y", "string"), ("\\*", "constant"),
        ("<b>", "keyword"), ("</b>", "keyword"),
    ]  # fmt: skip
    assert lines[3] == [("- ", "keyword"), ("*one*", "italic")]
    assert lines[4] == [("- ", "keyword"), ("[ ]", "constant")]
    assert lines[6] == [("> quoted ", "comment"), ("`q`", "string")]
    # Code in a fence, as the language it is: not one string.
    assert lines[8] == [("```", "string"), ("python", "type")]
    assert lines[9] == [
        ("def", "keyword"), ("f", "function"), ("return", "keyword"), ('"s"', "string"), ("# c", "comment"),
    ]  # fmt: skip
    assert lines[10] == [("```", "string")]
    # A fence that names nothing known is shown as it is.
    assert lines[13] == [("def f(): pass", "string")]


def test_a_fence_inside_a_quotation_is_read_without_the_quotations_marks() -> None:
    needs("markdown", "javascript")
    lines = tree_faces(
        "markdown", "markdown", "> ```js\n> let x = `a ${f(1)}`; /* c\n> d */\n> ```\n"
    )
    assert lines[1][1:] == [
        ("let", "keyword"), ("`a ", "string"), ("f", "function"), ("1", "number"), ("`", "string"),
        ("/* c", "comment"),
    ]  # fmt: skip
    assert lines[2] == [("> d */", "comment")]  # the comment goes on, over the mark


def test_a_script_and_a_style_sheet_inside_html() -> None:
    needs("html", "javascript", "css")
    lines = tree_faces(
        "html",
        "html",
        "<script>let x = /re/;</script>\n<style>\na { color: red }\n</style>\n<p>let y</p>\n",
    )
    assert lines[0] == [
        ("script", "keyword"),
        ("let", "keyword"),
        ("/re/", "string"),
        ("script", "keyword"),
    ]
    assert lines[2] == [("a", "keyword"), ("color", "type"), ("red", "constant")]
    assert lines[4] == [("p", "keyword"), ("p", "keyword")]  # `let` in a paragraph is a word


EDITING = """
import json
import neomacs.editor
from neomacs import modes
from neomacs.text.buffer import Buffer

buffer = Buffer("sample", "para\\n\\n```js\\nlet a = 1;\\nlet b = 2;\\n// */\\n```\\n\\nafter `x`\\n")
buffer.options.tree_sitter = "always"
buffer.set_mode(modes.lookup("markdown"))
tree, highlighter = buffer.syntax.tree, buffer.locals["_highlighter"]

def faces(line):
    start, end = buffer.line_start(line), buffer.line_end(line)
    top = {}
    for a, b, face, priority in highlighter(buffer, start, end):
        for at in range(a, b):
            if at not in top or top[at][0] < priority:
                top[at] = (priority, face)
    return sorted({face for _, face in top.values()} - {"default"})

seen = []
buffer.invalidate_lines = lambda a, b, real=buffer.invalidate_lines: (seen.append([a, b]), real(a, b))[1]
before = [faces(4), faces(5), faces(9)]
parses = tree.inner_parses
again = [faces(4), faces(5), faces(9)]
kept = tree.inner_parses == parses
buffer.insert(buffer.line_start(4), "/* ")
tree.ensure()
after = [faces(4), faces(5), faces(9)]
# The fence is said to hold another language: its lines, whose text and
# place in the tree are as they were, are to be drawn again.
del seen[:]
buffer.replace(buffer.line_start(3) + 3, buffer.line_end(3), "py")
tree.ensure()
print(json.dumps({"before": before, "kept": kept, "after": after, "seen": seen, "renamed": faces(6)}))
"""


def test_an_edit_inside_a_fence_is_seen_by_the_rest_of_the_fence() -> None:
    needs("markdown", "markdown_inline", "javascript")
    done = subprocess.run(
        [sys.executable, "-c", EDITING], text=True, capture_output=True,
        env={**os.environ, "PYTHON_GIL": "0"}, check=False,
    )  # fmt: skip
    assert done.returncode == 0, done.stderr[-2000:]
    result = json.loads(done.stdout.strip().splitlines()[-1])
    assert result["before"] == [["keyword", "number"], ["keyword", "number"], ["string"]]
    assert result["kept"] is True  # asked again of the same text, nothing is parsed again
    # A comment opened on one line takes the next, whose text did not change...
    assert result["after"] == [["comment"], ["comment"], ["string"]]
    # ...and that line was said to need drawing again.
    assert any(first <= 5 <= last for first, last in result["seen"][:-1] or result["seen"])
    # Its language changed on the line above it: all of it is drawn again, as Python.
    assert any(first <= 4 and last >= 6 for first, last in result["seen"])
    assert result["renamed"] == []  # `// */` is no comment in Python
