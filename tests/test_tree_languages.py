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
    """Whether the parser and GRAMMAR can be loaded in a process started for it."""
    probe = (
        "import tree_sitter, importlib\n"
        f"module = importlib.import_module('tree_sitter_{grammar}')\n"
        "tree_sitter.Parser(tree_sitter.Language(module.language()))\n"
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
    for name in ("typescript", "cpp", "objc", "go-mod"):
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
