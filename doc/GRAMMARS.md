# Grammars the editor builds for itself

Status: the builder is written and tested with an archive of the tests' own.
**No pinned grammar has been built with it yet**, and no highlight queries
are written for them: see section 8.

Decided by the user, 2026-11-28 (ALG-6): rather than wait for tree-sitter
grammars' Python packages to work on a free-threaded Python, or do without,
the editor builds grammars itself.

## 1. Why

A tree-sitter grammar is C: a generated `parser.c` and, for some, a
hand-written `scanner.c`. Its Python package is a thin wrapper that returns a
pointer. Of twelve such packages tried on free-threaded CPython 3.15, four
could be loaded (ENGINE 5.9): the rest either leave the scanner out of their
source package or are compiled against a limited API that the free-threaded
headers reject. The C underneath is fine. So the wrapper is done without:
the sources are compiled into a shared library, and the library is loaded
with `ctypes`.

This is how Neovim, Helix and Emacs get their grammars.

## 2. What it does not change

- **The GIL.** The grammar's library is not a Python extension and loading
  it does nothing to the lock. The tree-sitter *binding* still turns the lock
  on when it is imported, so whether a parse tree is used at all is still the
  option `tree_sitter` (ENGINE 5.9): `auto`, `always`, `never`.
- **The table.** A language with no grammar built, or with the parser not
  loaded, is highlighted from its table as before.

## 3. Decisions

| # | Decision | Reason |
|---|---|---|
| G1 | Sources come from each grammar's own repository, as the archive of a tagged release. | PyPI's source packages are often incomplete; the repository is what the grammar's authors publish. |
| G2 | Each grammar is pinned in `neomacs/syntax/grammars.toml` to an address and the SHA-256 of the archive there. An archive with another checksum is refused, and nothing is unpacked or built. | What is compiled is what was looked at when it was pinned, whatever is at the address later. A tag can be moved; a checksum cannot. |
| G3 | Nothing is fetched or built unless the user asks for a grammar by name, and says yes to being shown where it comes from. Never at startup, never on opening a file. | It is the network, a compiler, and somebody else's C loaded into the editor's process. |
| G4 | Only `.c` and `.h` files under the archive's one top-level directory are unpacked, as regular files, and never outside the scratch directory whatever a name in the archive says. | An archive is data from elsewhere. No script in it is run; nothing in it is linked. |
| G5 | The compiler is `$CC`, or `cc`; it is run with a fixed command line and no shell. `parser.c` and `scanner.c` are compiled, with `-shared -fPIC -O2 -std=c11`. | The least that builds every grammar pinned. A scanner in C++ is not supported: none pinned has one. |
| G6 | A library is kept under the data directory at `grammars/<name>/<version>/`, beside a record of the archive's checksum and the library's own. A library whose record does not match what is pinned now, or which is not the file that was built, is not loaded. | A new pin means a new build, and a library changed on disk is not trusted. |
| G7 | A grammar built here is preferred to its Python package. | The package is what was found not to work. |
| G8 | Windows is not supported yet. | There is no `cc` to count on. |

## 4. Trust

Building a grammar runs a C compiler on code from the grammar's repository
and loads the result into the editor. That code can do anything the editor
can. What stands between the user and a bad grammar is: the user asked for
it by name (G3); it is the release that was pinned, to the byte (G2); and
the pin is a line in this repository, changed only by a commit that can be
reviewed. Nothing checks what the C does.

## 5. Using it

- In the editor: `grammars.install` (asks for a name, then shows the
  address and asks again), `grammars.remove`, `grammars.list`.
- From a shell: `python -m neomacs.syntax.grammars list`,
  `... install NAME`, `... remove NAME`.

A grammar is used only where the parser is loaded (section 2), a mode names
it (`grammar = "json"`), and there is a `highlights.scm` for it.

## 6. What is pinned

`neomacs/syntax/grammars.toml`: JSON, TOML, YAML, CSS, HTML, Python, Rust,
TypeScript and TSX, Markdown and its inline grammar. Each at its latest
tagged release on 2026-11-28, with the checksum of the archive fetched that
day.

## 7. Verification

- `tests/test_grammars.py` (7 tests), with an archive the test makes holding
  a few lines of its own C: the manifest's shape; a wrong checksum refused
  with nothing written; what is and is not unpacked (a script, a binary, a
  name that climbs out, an absolute name, another top-level directory, a
  symbolic link); building, the record, and the address the library gives;
  a library not loaded when its pin or its bytes have changed; what cannot
  be built saying why; a failed compile leaving nothing behind.

## 8. Not done

- **No pinned grammar has been built.** The archives were fetched and their
  checksums recorded; compiling and loading them was not done. So it is not
  known that each compiles with G5's flags, loads, and is of an ABI the
  binding takes.
- **No mode names these grammars, and no `highlights.scm` is written for
  them.** A query can only be checked against its grammar loaded, so they
  wait on the above.
- **Fetching is not tested** (the tests give the archive), nor the commands
  in the editor beyond their being defined.
- **One language inside another** (code in a Markdown fence) needs more than
  a grammar: the parse-tree layer has one tree to a buffer.
