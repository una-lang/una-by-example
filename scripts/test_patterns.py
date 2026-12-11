#!/usr/bin/env python3
"""Tests of the rules of patterns/ (patterns.py and their use in check.py).

They run with Python 3 alone: the stub of test_template2.py stands for `una`, and nothing goes
to the network.

  python3 -B scripts/test_patterns.py
"""

import sys

sys.dont_write_bytecode = True

import os  # noqa: E402
import shutil  # noqa: E402
import unittest  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import check  # noqa: E402
import overlay  # noqa: E402
import patterns  # noqa: E402
import test_template2 as shared  # noqa: E402
from test_template2 import edit, write  # noqa: E402

RULES = """module rules

--- The rule that prices a delivery.
pub capability Shipping
  op cost(grams: Int) -> Int

pub main() -> Unit
  uses @console: Console[print]
=
  @console.print("flat: 900")
"""

PAGE = """---
pattern: 1
title: Strategy
summary: One piece of code needs a decision made for it.
editions: ["0.2"]
codes: [U3007]
---

# Strategy

A lead.

## The problem

A shop prices a delivery.

## How it works

A rule chosen per call.

```mermaid
flowchart LR
    accTitle: A caller picks a rule
    A[caller] -->|weight| B[rule]
    B --> C[cost]
```

## Una's form

```una include="program/src/rules.una#Shipping"
```

## The program

```una title="program/src/rules.una" verified="check, run, test" include="program/src/rules.una"
```

```text include="program/expected/output.txt"
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| A price | proven | A contract. |

```diff include="program..refused/1:src/rules.una"
```

```text include="refused/1/expected/rendered.txt"
```

## What it replaces elsewhere

An interface. See [U3007](/docs/errors/U3007/).

## Limits

- A rule is not a value.
"""


def entry(root, group="design", slug="strategy"):
    """An entry of patterns/ with its index pages, its includes filled. Returns its directory."""
    top = os.path.join(root, "patterns")
    directory = os.path.join(top, group, slug)
    shared.package(os.path.join(directory, "program"), "rules.una", RULES, "flat: 900\n")
    refused = os.path.join(directory, "refused", "1")
    write(os.path.join(refused, "base.txt"), "program\n")
    lines = RULES.split("\n")
    lines[4] = "  BAD"
    write(os.path.join(refused, "src", "rules.una"), "\n".join(lines))
    overlay.main(["record", refused])
    write(os.path.join(refused, "expected", "diagnostics.txt"), "error U3007 at src/rules.una:5:3: `parse_order` can fail\n")
    write(os.path.join(refused, "expected", "rendered.txt"),
          "[U3007] Error: `parse_order` can fail\n    ╭─[ src/rules.una:5:3 ]\n 5 │  BAD\n    │ Note: in src/rules.una\n────╯\n")
    write(os.path.join(directory, "README.md"), PAGE)
    write(os.path.join(top, "README.md"), f"# Patterns\n\n- [A group](/patterns/{group}/): entries.\n")
    write(os.path.join(top, group, "README.md"), f"# A group\n\n- [Strategy](/patterns/{group}/{slug}/): a rule.\n")
    changed, problems = patterns.fill(root)
    assert not problems, problems
    return directory


class Patterns(shared.Base):
    def setUp(self):
        super().setUp()
        self.entry = entry(self.root)
        self.page = os.path.join(self.entry, "README.md")

    def run_patterns(self):
        failures = check.Failures()
        scratch = os.path.join(self.base, "scratch")
        shutil.rmtree(scratch, ignore_errors=True)
        os.makedirs(scratch)
        counted = patterns.check_patterns(self.root, self.una, failures, scratch)
        return failures.items, counted

    def assertFails(self, wants):
        items, _ = self.run_patterns()
        self.assertTrue(any(wants in item for item in items), f"no failure with {wants!r} in:\n" + "\n".join(items))

    def test_passes_and_counts(self):
        items, counted = self.run_patterns()
        self.assertEqual(items, [])
        self.assertEqual(counted, [1, 2, 0])

    def test_no_patterns_directory(self):
        shutil.rmtree(os.path.join(self.root, "patterns"))
        self.assertEqual(self.run_patterns(), ([], [0, 0, 0]))

    def test_a_command_is_counted_and_compared(self):
        command = os.path.join(self.entry, "program", "expected", "commands", "test.txt")
        write(command, "$ una test .\n1 example: 1 passed, 0 failed\n")
        self.assertEqual(self.run_patterns(), ([], [1, 2, 1]))
        write(command, "$ una test .\n2 examples: 2 passed, 0 failed\n")
        self.assertFails("`una test .` prints")

    def test_unknown_group_and_stray_files(self):
        write(os.path.join(self.root, "patterns", "classic", "README.md"), "# Classic\n")
        self.assertFails("patterns/classic: patterns/ holds only README.md and the groups")
        shutil.rmtree(os.path.join(self.root, "patterns", "classic"))
        write(os.path.join(self.root, "patterns", "design", "notes.txt"), "x\n")
        self.assertFails("patterns/design/notes.txt: a group holds only")
        os.remove(os.path.join(self.root, "patterns", "design", "notes.txt"))
        write(os.path.join(self.entry, "extra", "x.una"), "x\n")
        self.assertFails("patterns/design/strategy/extra: an entry of patterns/ holds only")

    def test_page_format(self):
        edit(self.page, "pattern: 1\n", "pattern: 2\n")
        self.assertFails("an entry's page has `pattern: 1`")

    def test_no_page(self):
        os.remove(self.page)
        self.assertFails("patterns/design/strategy: no README.md")

    def test_carriage_return(self):
        with open(self.page, "rb") as handle:
            data = handle.read()
        with open(self.page, "wb") as handle:
            handle.write(data.replace(b"A lead.\n", b"A lead.\r\n"))
        self.assertFails("patterns/design/strategy/README.md: carriage returns")
        with open(self.page, "wb") as handle:
            handle.write(data)
        group = os.path.join(self.root, "patterns", "design", "README.md")
        with open(group, "wb") as handle:
            handle.write(b"# A group\r\n\r\n[Strategy](/patterns/design/strategy/)\r\n")
        self.assertFails("patterns/design/README.md: carriage returns")

    def test_front_matter_fields(self):
        edit(self.page, "editions: [\"0.2\"]\n", "editions: [\"0.2\"]\nlearn: \"3\"\n")
        self.assertFails("the front matter has no field `learn`")
        edit(self.page, "learn: \"3\"\n", "")
        edit(self.page, "summary: One piece of code needs a decision made for it.\n", "")
        self.assertFails("the front matter has no `summary`")

    def test_the_newest_edition_of_the_release(self):
        # The stub release serves edition 0.2 only: a program of an older edition is refused,
        # and so is a page that lists another edition than the program's.
        manifest = os.path.join(self.entry, "program", "una.toml")
        edit(manifest, 'edition = "0.2"', 'edition = "0.1"')
        self.assertFails("patterns/design/strategy/program: an entry is written in the newest edition of the release, 0.2; its manifest names 0.1")
        edit(manifest, 'edition = "0.1"', 'edition = "0.2"')
        edit(self.page, 'editions: ["0.2"]', 'editions: ["0.1", "0.2"]')
        self.assertFails("`editions` is ['0.1', '0.2'], but an entry is written in the newest edition of the release")
        edit(self.page, 'editions: ["0.1", "0.2"]', 'editions: ["0.2"]')
        self.assertEqual(patterns.edition_of(os.path.join(self.entry, "program")), "0.2")
        write(os.path.join(self.root, "ita.una"), "ita rules\n  version 0.1.0\n  edition 0.5\n")
        self.assertEqual(patterns.edition_of(self.root), "0.5")

    def test_a_release_that_lists_no_editions(self):
        # The edition rule never passes for want of an answer: a release that lists no editions,
        # or answers with something that is not JSON, fails the check.
        stub = check.read(self.una)
        for answer in ('"editions": []', '"edition": ["0.2"]', '"editions": "0.2"', '"editions": ["new"]'):
            write(self.una, stub.replace('"editions": ["0.2"]', answer))
            self.assertFails("patterns: `una --json --version` lists no editions")
        write(self.una, stub.replace('json.dumps({"schema": "una.version/1", "version": "9.9.9", "editions": ["0.2"], "z3": "5.1.0"})', '"una 9.9.9"'))
        self.assertFails("patterns: `una --json --version` lists no editions")
        write(self.una, stub)

    def test_summary_length(self):
        edit(self.page, "summary: One piece", "summary: " + "long " * 40 + "One piece")
        self.assertFails("`summary` is one sentence of at most 160 characters")

    def test_title_line(self):
        edit(self.page, "# Strategy\n", "# Strategies\n")
        self.assertFails("the title line must be `# Strategy`")

    def test_parts_in_order(self):
        edit(self.page, "## Limits", "## Notes")
        self.assertFails("the parts must be")
        edit(self.page, "## Notes", "## Limits")
        text = check.read(self.page)
        problem = text[text.index("## The problem"):text.index("## Una's form")]
        write(self.page, text.replace(problem, "").replace("## Limits", problem + "## Limits"))
        self.assertFails("the parts must be")

    def with_diagram(self, rows):
        """The page with its diagram's lines replaced by `rows`."""
        text = check.read(self.page)
        old = text[text.index("```mermaid\n"):text.index("```\n\n## Una's form")]
        write(self.page, text.replace(old, "```mermaid\n" + "".join(r + "\n" for r in rows)))

    def test_how_it_works_is_required(self):
        text = check.read(self.page)
        write(self.page, text[:text.index("## How it works")] + text[text.index("## Una's form"):])
        self.assertFails("the parts must be")

    def test_how_it_works_stands_after_the_problem(self):
        text = check.read(self.page)
        how = text[text.index("## How it works"):text.index("## Una's form")]
        write(self.page, text.replace(how, "").replace("## Limits", how + "## Limits"))
        self.assertFails("the parts must be")

    def test_a_diagram_is_required(self):
        text = check.read(self.page)
        write(self.page, text[:text.index("```mermaid")] + text[text.index("```\n\n## Una's form") + 5:])
        self.assertFails("a page has one diagram, a ```mermaid block in `## How it works`; it has 0")

    def test_a_diagram_stands_in_how_it_works(self):
        edit(self.page, "A shop prices a delivery.\n", "A shop prices a delivery.\n\n```mermaid\nflowchart LR\n    accTitle: Two steps\n    A --> B\n```\n")
        self.assertFails("a ```mermaid block stands in `## How it works`")
        self.assertFails("it has 2")

    def test_a_diagram_is_plain(self):
        text = check.read(self.page)
        for row, wants in (("    click A href", "no directive, link, callback, HTML or style"),
                           ("    A[<b>x</b>] --> B", "no directive, link, callback, HTML or style"),
                           ("    style A fill:#f00", "no directive, link, callback, HTML or style"),
                           ("    A --> B: one; two", "no directive, link, callback, HTML or style")):
            self.with_diagram(["flowchart LR", "    accTitle: Two steps", "    A --> B", row])
            self.assertFails(wants)
            write(self.page, text)
        self.with_diagram(["pie", '    "a" : 1'])
        self.assertFails("a diagram opens with one of")

    def test_a_diagram_has_a_title(self):
        self.with_diagram(["flowchart LR", "    A --> B"])
        self.assertFails("a diagram's second line is `accTitle:")

    def test_a_heading_inside_a_block_is_not_a_part(self):
        source = os.path.join(self.entry, "program", "src", "rules.una")
        write(source, check.read(source) + "-- a comment\n## Limits\n")
        patterns.fill(self.root)
        items, _ = self.run_patterns()
        self.assertFalse(any("the parts must be" in item for item in items), items)

    def test_codes_are_the_outcomes(self):
        edit(self.page, "codes: [U3007]", "codes: [U5001]")
        self.assertFails("`codes` is ['U5001'], but the outcomes show ['U3007']")

    def test_every_block_is_an_include(self):
        edit(self.page, "A shop prices a delivery.\n", "A shop prices a delivery.\n\n```una\nlet x = 1\n```\n")
        self.assertFails("that is not an include")

    def test_a_block_is_the_included_text(self):
        edit(self.page, "  op cost(grams: Int) -> Int\n```", "  op cost(grams: Nat) -> Int\n```")
        self.assertFails("the block is not the text of include=program/src/rules.una#Shipping")

    def test_links_and_markup(self):
        edit(self.page, "(/docs/errors/U3007/)", "(../../../05-contracts/README.md)")
        self.assertFails("a relative link")
        edit(self.page, "(../../../05-contracts/README.md)", "(/docs/errors/U3007/)")
        edit(self.page, "An interface.", "An <b>interface</b>.")
        self.assertFails("raw HTML")

    def test_every_package_is_shown(self):
        text = check.read(self.page)
        start = text.index("```diff")
        write(self.page, text[:start] + text[text.index("## What it replaces elsewhere"):])
        self.assertFails("nothing on the page includes refused/1/")

    def test_program_is_needed_and_whole(self):
        shutil.rmtree(os.path.join(self.entry, "program", "expected"))
        self.assertFails("patterns/design/strategy/program: no expected/")
        shutil.rmtree(os.path.join(self.entry, "program"))
        self.assertFails("no program/ package")

    def test_program_runs(self):
        expected = os.path.join(self.entry, "program", "expected")
        os.remove(os.path.join(expected, "output.txt"))
        write(os.path.join(expected, "diagnostics.txt"), "")
        self.assertFails("the program checks clean and runs: its expected/ holds output.txt")

    def test_program_is_not_an_overlay(self):
        write(os.path.join(self.entry, "program", "base.txt"), "program\n")
        self.assertFails("base.txt names 'program', which is not a package of this entry")

    def test_program_output(self):
        write(os.path.join(self.entry, "program", "expected", "output.txt"), "flat: 901\n")
        self.assertFails("not output.txt")

    def test_program_passes_its_tests(self):
        source = os.path.join(self.entry, "program", "src", "rules.una")
        write(source, check.read(source) + "-- FAILTEST\n")
        patterns.fill(self.root)
        self.assertFails("the program passes its tests, but `una test .` exits with 1")

    def test_refused_numbering(self):
        os.rename(os.path.join(self.entry, "refused", "1"), os.path.join(self.entry, "refused", "2"))
        self.assertFails("patterns/design/strategy/refused: must hold the directories 1, 2, ...")

    def test_refused_is_an_overlay_with_a_diagnostic(self):
        refused = os.path.join(self.entry, "refused", "1")
        os.remove(os.path.join(refused, "expected", "rendered.txt"))
        self.assertFails("a refused change has expected/rendered.txt")
        write(os.path.join(refused, "expected", "rendered.txt"), "x\n")
        self.assertFails("is not what `una --color never check .` prints")

    def test_refused_must_be_refused(self):
        refused = os.path.join(self.entry, "refused", "1")
        write(os.path.join(refused, "src", "rules.una"), RULES + "-- changed, and accepted\n")
        self.assertFails("`una check` reports:\n  (nothing)")

    def test_refused_base_is_the_program(self):
        write(os.path.join(self.entry, "refused", "1", "base.txt"), "elsewhere\n")
        self.assertFails("base.txt names 'elsewhere', which is not a package of this entry")

    def test_refused_whole_package_is_not_an_overlay(self):
        refused = os.path.join(self.entry, "refused", "1")
        os.remove(os.path.join(refused, "base.txt"))
        write(os.path.join(refused, "una.toml"), shared.TOML)
        write(os.path.join(refused, "verification.lock"), "lock\n")
        self.assertFails("a refused change is an overlay over program/")

    def test_package_files(self):
        write(os.path.join(self.entry, "program", "notes.md"), "x\n")
        self.assertFails("patterns/design/strategy/program/notes.md: not a file a package holds")

    def test_symbolic_links(self):
        os.symlink(os.path.join(self.entry, "program", "src", "rules.una"), os.path.join(self.entry, "program", "src", "link.una"))
        self.assertFails("a symbolic link; una-by-example holds none")

    def test_index_pages(self):
        group = os.path.join(self.root, "patterns", "design", "README.md")
        write(group, "# A group\n\nNo entries listed.\n")
        self.assertFails("patterns/design/README.md: no link to /patterns/design/strategy/")
        write(group, "# A group\n\n`/patterns/design/strategy/` in code is no link.\n")
        self.assertFails("patterns/design/README.md: no link to /patterns/design/strategy/")
        os.remove(group)
        self.assertFails("patterns/design/README.md: missing: the index page")
        top = os.path.join(self.root, "patterns", "README.md")
        write(top, "---\ntitle: Patterns\n---\n\n[Design](/patterns/design/)\n")
        self.assertFails("patterns/README.md: an index page starts with its `# ` title")
        write(top, "# Patterns\n\n[Design](/patterns/design/)\n\n```una\nx\n```\n")
        self.assertFails("an index page holds no code")
        write(top, "# Patterns\n\n[Structures](/patterns/structures-and-algorithms/)\n")
        self.assertFails("patterns/README.md: no link to /patterns/design/")

    def test_fill(self):
        source = os.path.join(self.entry, "program", "src", "rules.una")
        write(source, check.read(source) + "-- one more line\n")
        # The refused copy is now stale (una-by-example#124); refresh carries the base's change over.
        self.assertFails("a stale copy")
        self.assertEqual(overlay.main(["refresh", os.path.join(self.entry, "refused", "1")]), 0)
        self.assertFails("the block is not the text of include=program/src/rules.una")
        changed, problems = patterns.fill(self.root)
        self.assertEqual((changed, problems), (["patterns/design/strategy/README.md"], []))
        self.assertIn("-- one more line\n```", check.read(self.page))
        self.assertEqual(self.run_patterns()[0], [])
        self.assertEqual(patterns.fill(self.root), ([], []))
        edit(self.page, 'include="program/expected/output.txt"', 'include="program/expected/missing.txt"')
        self.assertIn("patterns/design/strategy/README.md:", patterns.fill(self.root)[1][0])

    def test_a_header_include_follows_its_source_under_fill(self):
        # A line range drifts when its source moves, and `--fill` would rewrite the block with
        # the wrong lines; `#name:header` follows the declaration instead (#215).
        edit(self.page, 'include="program/src/rules.una#Shipping"', 'include="program/src/rules.una#Shipping..main:header"')
        self.assertEqual(patterns.fill(self.root)[1], [])
        shown = ("--- The rule that prices a delivery.\npub capability Shipping\n  op cost(grams: Int) -> Int\n\n"
                 "pub main() -> Unit\n  uses @console: Console[print]\n```")
        self.assertIn(shown, check.read(self.page))
        moved = RULES.replace("module rules\n", "module rules\n-- One line more above.\n", 1)
        write(os.path.join(self.entry, "program", "src", "rules.una"), moved)
        # The refused copy and its diagnostic move with it, a line down.
        refused = os.path.join(self.entry, "refused", "1")
        lines = moved.split("\n")
        lines[5] = "  BAD"
        write(os.path.join(refused, "src", "rules.una"), "\n".join(lines))
        self.assertEqual(overlay.main(["record", refused]), 0)
        for name in ("diagnostics.txt", "rendered.txt"):
            path = os.path.join(refused, "expected", name)
            write(path, check.read(path).replace("rules.una:5:3", "rules.una:6:3").replace(" 5 │", " 6 │"))
        changed, problems = patterns.fill(self.root)
        self.assertEqual(problems, [])
        self.assertIn(shown, check.read(self.page))
        self.assertNotIn('@console.print("flat: 900")\n```\n\n## The program', check.read(self.page))
        self.assertEqual(self.run_patterns()[0], [])

    def test_fill_writes_through_no_link(self):
        real = os.path.join(self.base, "elsewhere.md")
        shutil.move(self.page, real)
        os.symlink(real, self.page)
        before = check.read(real)
        changed, problems = patterns.fill(self.root)
        self.assertEqual(changed, [])
        self.assertIn("a symbolic link, never written through", problems[0])
        self.assertEqual(check.read(real), before)

    def test_the_whole_check_counts_the_entries(self):
        import io
        from contextlib import redirect_stderr, redirect_stdout

        check.git(self.root, "init", "-q")
        check.git(self.root, "add", "-A")
        check.git(self.root, "commit", "-q", "-m", "c", email="1+someone@users.noreply.github.com")
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = check.check(self.root, self.una, True, None)
        self.assertEqual(code, 0, err.getvalue())
        self.assertIn("  patterns: 1 entries, 2 packages, 0 commands\n", out.getvalue())
        edit(self.page, "## Limits", "## Notes")
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = check.check(self.root, self.una, True, None)
        self.assertEqual(code, 1)
        self.assertIn("patterns/design/strategy/README.md: the parts must be", err.getvalue())

    def test_the_whole_check_runs_in_isolated_mode(self):
        # `python3 -I` puts neither the script's directory nor the working directory on the
        # import path: check.py and the scripts it imports must still be found.
        import subprocess

        scripts = os.path.join(self.root, "scripts")
        os.makedirs(scripts)
        here = os.path.dirname(os.path.abspath(__file__))
        for name in sorted(os.listdir(here)):
            if name.endswith(".py"):
                shutil.copy(os.path.join(here, name), scripts)
        check.git(self.root, "init", "-q")
        check.git(self.root, "add", "-A")
        check.git(self.root, "commit", "-q", "-m", "c", email="1+someone@users.noreply.github.com")
        command = [sys.executable, "-I", "-B", os.path.join("scripts", "check.py"),
                   "--una", self.una, "--una-version-from-binary"]
        run = subprocess.run(command, cwd=self.root, capture_output=True, text=True, timeout=600)
        self.assertNotIn("ModuleNotFoundError", run.stderr)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("  patterns: 1 entries, 2 packages, 0 commands\n", run.stdout)
        run = subprocess.run(command[:4], cwd=self.root, capture_output=True, text=True, timeout=600)
        self.assertEqual(run.returncode, 2, run.stderr)


def main():
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Patterns)
    result = unittest.TextTestRunner(verbosity=1, stream=sys.stderr).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
