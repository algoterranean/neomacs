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
lines = []
for line in range(1, buffer.line_count + 1):
    start, end = buffer.line_start(line), buffer.line_end(line)
    # Where two faces are given to one piece of text the later pattern's wins,
    # which is how the view resolves them too.
    best = {}
    for a, b, face, priority in highlighter(buffer, start, end):
        if a < b and (a, b) not in best or best[(a, b)][0] < priority:
            best[(a, b)] = (priority, face)
    lines.append([[buffer[a:b], face] for (a, b), (_, face) in sorted(best.items())])
print(json.dumps({"tree": tree is not None, "from_tree": highlighter.from_tree, "lines": lines}))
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


def tree_faces(mode: str, grammar: str, text: str) -> list[list[tuple[str, str]]]:
    if not loads(grammar):
        pytest.skip(f"the tree-sitter grammar for {grammar} does not load here")
    done = subprocess.run(
        [sys.executable, "-c", SCRIPT, mode], input=text, text=True, capture_output=True,
        env={**os.environ, "PYTHON_GIL": "0"}, check=False,
    )  # fmt: skip
    assert done.returncode == 0, done.stderr[-2000:]
    result = json.loads(done.stdout.strip().splitlines()[-1])
    assert result["tree"] is True and result["from_tree"] > 0  # it was the tree that answered
    return [[(piece, face) for piece, face in line] for line in result["lines"]]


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
    # Inside a template, what is computed is code again.
    assert ("${n + count(1)}", "default") in lines[2]
    assert ("count", "function") in lines[2] and ("1", "number") in lines[2]


def test_shell_from_a_parse_tree() -> None:
    lines = tree_faces(
        "shell",
        "bash",
        'name="$1" # first\ngreet() { echo "hi ${name}"; }\nif [ $# -eq 0 ]; then exit 1; fi\n'
        "cat <<EOF\nbody of $name, with a # that is no comment\nEOF\n",
    )
    assert lines[0] == [
        ("name", "type"),
        ('"$1"', "string"),
        ("$1", "constant"),
        ("# first", "comment"),
    ]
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
        ("body of $name, with a # that is no comment", "string"), ("$name", "constant"),
    ]  # fmt: skip
    assert lines[5] == [("EOF", "string")]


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
    for name in ("typescript", "cpp", "objc"):
        assert modes.lookup(name).grammar is None, name
    # And each grammar named has its highlights written.
    from neomacs.syntax.tree import QUERIES

    for mode in modes.modes.values():
        if mode.grammar:
            assert (QUERIES / mode.grammar / "highlights.scm").is_file(), mode.grammar
