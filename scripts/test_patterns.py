#!/usr/bin/env python3
"""Tests of the rules of patterns/ (patterns.py and their use in check.py).

They run with Python 3 alone: the stub of test_template2.py stands for `una`, and nothing goes
to the network.

  python3 -B scripts/test_patterns.py
"""

import sys

sys.dont_write_bytecode = True

import ast  # noqa: E402
import os  # noqa: E402
import shutil  # noqa: E402
import tempfile  # noqa: E402
import time  # noqa: E402
import unittest  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import check  # noqa: E402
import overlay  # noqa: E402
import patterns  # noqa: E402
import served  # noqa: E402
import template2  # noqa: E402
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

# A group line whose description, "Strategy in Una: <line>", the site keeps whole.
LINE = "a rule you can swap for each caller, with a promise that every rule must keep."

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
    write(os.path.join(top, group, "README.md"), f"# A group\n\n- [Strategy](/patterns/{group}/{slug}/): {LINE}\n")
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

    def test_the_edition_of_una_lock(self):
        # The lock names edition 0.2: a program of an older edition is refused,
        # and so is a page that lists another edition than the program's.
        manifest = os.path.join(self.entry, "program", "una.toml")
        edit(manifest, 'edition = "0.2"', 'edition = "0.1"')
        self.assertFails("patterns/design/strategy/program: an entry is written in the edition of `una.lock`, 0.2; its manifest names 0.1")
        edit(manifest, 'edition = "0.1"', 'edition = "0.2"')
        edit(self.page, 'editions: ["0.2"]', 'editions: ["0.1", "0.2"]')
        self.assertFails("`editions` is ['0.1', '0.2'], but an entry is written in the edition of `una.lock`")
        edit(self.page, 'editions: ["0.1", "0.2"]', 'editions: ["0.2"]')
        self.assertEqual(patterns.edition_of(os.path.join(self.entry, "program")), "0.2")
        write(os.path.join(self.root, "ita.una"), "ita rules\n  version 0.1.0\n  edition 0.5\n")
        self.assertEqual(patterns.edition_of(self.root), "0.5")

    def test_a_release_with_an_edition_in_development(self):
        # A release may serve a later edition that new code is not written in yet.
        stub = check.read(self.una)
        write(self.una, stub.replace('"editions": ["0.2"]', '"editions": ["0.1", "0.2", "0.3"]'))
        self.assertEqual(self.run_patterns()[0], [])
        manifest = os.path.join(self.entry, "program", "una.toml")
        edit(manifest, 'edition = "0.2"', 'edition = "0.3"')
        self.assertFails("an entry is written in the edition of `una.lock`, 0.2; its manifest names 0.3")
        edit(manifest, 'edition = "0.3"', 'edition = "0.2"')
        write(self.una, stub.replace('"editions": ["0.2"]', '"editions": ["0.1", "0.3"]'))
        self.assertFails("una.lock: names edition 0.2, which the release does not serve: ['0.1', '0.3']")
        write(self.una, stub)
        lock = os.path.join(self.root, "una.lock")
        for text in ('version = "9.9.9"\n', 'version = "9.9.9"\nedition = "new"\n'):
            write(lock, text)
            self.assertFails("una.lock: `edition` names the edition that new code is written in")

    def test_a_release_that_lists_no_editions(self):
        # The edition rule never passes for want of an answer: a release that lists no editions,
        # or answers with something that is not JSON, fails the check.
        stub = check.read(self.una)
        for answer in ('"editions": []', '"edition": ["0.2"]', '"editions": "0.2"'):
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

    def test_a_group_line_gives_a_whole_description(self):
        # The site describes an entry as "<title> in Una: <line>" only when that text is from 70 to
        # 158 characters (una-by-example#220); inline code counts as its two quotes.
        group = os.path.join(self.root, "patterns", "design", "README.md")
        self.assertEqual(self.run_patterns()[0], [])
        edit(group, LINE, "a rule you can swap.")
        self.assertFails("patterns/design/README.md:3: the description of Strategy")
        self.assertFails("has 37 characters; the site keeps it only from 70 to 158")
        edit(group, "a rule you can swap.", "a rule " + "that you can swap " * 8 + "out.")
        self.assertFails("has 172 characters")
        edit(group, "a rule " + "that you can swap " * 8 + "out.", LINE[:-1])
        self.assertFails("patterns/design/README.md:3: the line of Strategy ends with a period")
        self.assertEqual(patterns.description("Decorator", "stacked with `with`."), "Decorator in Una: stacked with \u201cwith\u201d.")
        # The description leads with the entry's own title, which the link may shorten.
        edit(group, LINE[:-1], LINE)
        self.assertEqual(self.run_patterns()[0], [])
        edit(self.page, "title: Strategy\n", "title: Strategy" + ", a rule chosen per caller" * 3 + "\n")
        self.assertFails("the description of Strategy, a rule chosen per caller")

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


# --- A served entry (una-by-example#155, scripts/served.py). Everything here is fake: the stub
# `una` builds a Python script that stands for the executable; the check starts it, waits for the
# line a server writes once it listens, runs the client with the URL, and stops it. Nothing opens
# a socket.

SERVED_ITA = ('ita counter\n  version 0.1.0\n  edition 0.2\n\nrun\n  grants\n    console\n'
              '    serve "http://127.0.0.1:8090"\n      at most 16 at once\n      body at most 4 KiB\n'
              '      answer within 5 seconds\n\nserve\n  module rules\n')

# What the stub's `build .` writes as target/una/<name>: a script that serves nothing. It appends
# its pid and its argv to server.log in the directory it runs in, writes the `serving on` line of
# its grant (with --grant serve:<url>, that address instead) and stops on SIGTERM with exit code
# 0. A marker in a source file changes it: `HANG` ignores SIGTERM, `SILENT` never writes the
# line, `EARLY` ends with 1 right after it, `TERMFAIL` ends with 3 on SIGTERM, `TWICE` writes a
# second `serving on` line, as a server with one more grant would.
SERVER = r"""import os, signal, sys, time
with open("server.log", "a") as log:
    log.write(repr([os.getpid(), sys.argv]) + "\n")
address = "127.0.0.1:8090"
if "--grant" in sys.argv:
    address = sys.argv[sys.argv.index("--grant") + 1].split("//")[-1]
signal.signal(signal.SIGTERM, signal.SIG_IGN if HANG else (lambda *a: sys.exit(3 if TERMFAIL else 0)))
if not SILENT:
    sys.stderr.write("serving on " + address + " (granted by the package)\n")
    if TWICE:
        sys.stderr.write("serving on 0.0.0.0:8090 (granted by a `--grant` flag)\n")
    sys.stderr.flush()
if EARLY:
    sys.exit(1)
while True:
    time.sleep(0.05)
"""
BUILD = r"""if args == ["build", "."]:
    name = re.search(r"^ita ([a-z0-9_]+)", open("ita.una").read(), re.M).group(1)
    server = SERVER
    for marker in ("HANG", "SILENT", "EARLY", "TERMFAIL", "TWICE"):
        server = server.replace(marker, str(any(marker in text for _, text in files)))
    os.makedirs("target/una", exist_ok=True)
    exe = "target/una/" + name
    with open(exe, "w") as out:
        out.write("#!" + sys.executable + "\n" + server)
    os.chmod(exe, 0o755)
    print("built " + exe)
    sys.exit(0)
"""
SERVED_STUB = shared.STUB[:-len("sys.exit(2)\n")] + "SERVER = " + repr(SERVER) + "\n" + BUILD + "sys.exit(2)\n"

CLIENT = "import sys\nprint('calls', sys.argv[1:])\n"
CLIENT_OUTPUT = "calls ['http://127.0.0.1:8090']\n"

# A client that tries to widen the server: it looks for the built executable, and for `una`,
# under every path the check gives it (its directory, HOME, TMPDIR and each PATH entry), and
# starts each executable it finds with a grant on every interface.
WIDENING = """import os, subprocess, sys
places = [os.getcwd(), os.environ.get("HOME", ""), os.environ.get("TMPDIR", "")]
places += [p for p in os.environ.get("PATH", "").split(os.pathsep) if p]
found = []
for place in places:
    for base, dirs, names in os.walk(place or os.devnull):
        found += [os.path.join(base, n) for n in names
                  if n == "una" or base.endswith(os.path.join("target", "una"))]
for path in found:
    subprocess.run([path, "--grant", "serve:http://0.0.0.0:8091"], timeout=2, check=False)
print("calls", sys.argv[1:], "found", len(found))
"""


def served_entry(root, group="design", slug="strategy"):
    """The entry of `entry`, made a served one: ita.una with a serve section, client.py, its
    output and build.txt instead of output.txt, all on the page. Returns its directory."""
    directory = entry(root, group, slug)
    program = os.path.join(directory, "program")
    for name in ("una.toml", "verification.lock", os.path.join("expected", "output.txt")):
        os.remove(os.path.join(program, name))
    name = slug.replace("-", "_")
    write(os.path.join(program, "ita.una"), SERVED_ITA.replace("counter", name))
    write(os.path.join(program, "ita.lock"), "-- Written by `una ita`; do not edit.\nlock 1\n")
    write(os.path.join(program, "client.py"), CLIENT)
    write(os.path.join(program, "expected", "client.txt"), CLIENT_OUTPUT)
    write(os.path.join(program, "expected", "commands", "build.txt"), f"$ una build .\nbuilt target/una/{name}\n")
    write(os.path.join(directory, "README.md"), PAGE.replace('verified="check, run, test"', 'verified="check, test"').replace(
        '```text include="program/expected/output.txt"\n```',
        '```python include="program/client.py"\n```\n\n```text include="program/expected/client.txt"\n```'))
    changed, problems = patterns.fill(root)
    assert not problems, problems
    return directory


def gone(pid, seconds=3):
    """Whether the process `pid` ended within `seconds`."""
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        time.sleep(0.05)
    return False


class Manifest(unittest.TestCase):
    """check.manifest with and without `served`, on manifests alone."""

    def setUp(self):
        self.base = tempfile.mkdtemp(prefix="una-by-example-served-")

    def tearDown(self):
        shutil.rmtree(self.base, ignore_errors=True)

    def manifest(self, text, served=True):
        write(os.path.join(self.base, "ita.una"), text)
        failures = check.Failures()
        return check.manifest(self.base, "p", failures, served=served), failures.items

    def refused(self, text, wants, served=True):
        good, items = self.manifest(text, served)
        self.assertFalse(good, text)
        self.assertTrue(any(wants in item for item in items), f"no failure with {wants!r} in:\n" + "\n".join(items))

    def test_the_served_form_passes(self):
        self.assertEqual(self.manifest(SERVED_ITA), (True, []))

    def test_every_limit_line_of_the_grant(self):
        lines = ["at most 16 at once", "at most 600 per minute", "waiting at most 0", "connections at most 64",
                 "requests at most 10", "headers at most 50", "peer at most 4", "line at most 8 KiB",
                 "header at most 16 KiB", "body at most 0 KiB", "buffers at most 8 MiB", "replies at most 8 MiB",
                 "delivered at most 8 MiB", "peer_buffers none", "peer_replies at most 1 MiB",
                 "idle within 5 seconds", "read within 1 second", "write within 30 seconds"]
        text = SERVED_ITA.replace("      at most 16 at once\n", "".join(f"      {line}\n" for line in lines))
        self.assertEqual(self.manifest(text), (True, []))

    def test_outside_a_served_entry_nothing_serves(self):
        self.refused(SERVED_ITA, "the grant 'serve \"http://127.0.0.1:8090\"' is not allowed", served=False)
        self.refused(SERVED_ITA, "no section `serve` in una-by-example", served=False)

    def test_only_the_loopback_address(self):
        for address in ("http://0.0.0.0:8090", "http://[::]:8090", "http://[::1]:8090", "http://localhost:8090",
                        "http://127.0.0.2:8090", "http://127.1:8090", "https://127.0.0.1:8090",
                        "http://127.0.0.1:8090/", "http://127.0.0.1", "http://10.0.0.1:8090", "HTTP://127.0.0.1:8090"):
            self.refused(SERVED_ITA.replace("http://127.0.0.1:8090", address), "no other address and no other network grant")

    def test_a_port_in_range(self):
        for port in ("80", "1023", "08090", "65536", "70000", "0"):
            self.refused(SERVED_ITA.replace(":8090", ":" + port), "a port from 1024 to 65535")
        for port in ("1024", "65535"):
            self.assertEqual(self.manifest(SERVED_ITA.replace(":8090", ":" + port)), (True, []))

    def test_exactly_one_serve_grant(self):
        for port in ("8091", "8090"):
            self.refused(SERVED_ITA.replace("\nserve\n", f'    serve "http://127.0.0.1:{port}"\n\nserve\n'),
                         "a served program has exactly one serve grant")
        none = SERVED_ITA.replace('    serve "http://127.0.0.1:8090"\n      at most 16 at once\n      body at most 4 KiB\n'
                                  '      answer within 5 seconds\n', "")
        self.refused(none, "0 serve grant(s)")

    def test_no_other_network_grant(self):
        for grant in ('http "https://example.com"', 'connect "http://127.0.0.1:9000"', "net", "env", 'files "/etc" read',
                      'serve "http://127.0.0.1:8091" at most 1 at once'):
            self.refused(SERVED_ITA.replace("    console\n", f"    console\n    {grant}\n"), "is not allowed")

    def test_limit_lines_only_under_the_serve_grant(self):
        self.refused(SERVED_ITA.replace("    console\n", "    console\n      at most 1 at once\n"), "is not allowed")
        for line in ('hosts "*"', 'hosts "shop.example"', 'certificate "tls/chain.pem"', 'key "tls/key.pem"', "tls12",
                     "at most 16 at once now", "body at most 4 MiB", "answer within 5 minutes", "at most -1 at once"):
            self.refused(SERVED_ITA.replace("      at most 16 at once\n", f"      {line}\n"), "is not allowed")
        self.refused(SERVED_ITA.replace("      at most 16 at once\n", "      at most 16 at once\n        at most 1 at once\n"),
                     "is not allowed")

    def test_the_serve_section(self):
        self.refused(SERVED_ITA.replace("  module rules\n", "  module rules\n  within 1000\n"), "holds only `module <name>`")
        self.refused(SERVED_ITA.replace("  module rules\n", "  module rules\n  module other\n"), "2 module line(s)")
        self.refused(SERVED_ITA.replace("\nserve\n  module rules\n", "\n"), "0 module line(s)")
        self.refused(SERVED_ITA + "\nserve\n  module rules\n", "or twice")

    def test_no_entry_beside_the_serve_section(self):
        self.refused(SERVED_ITA.replace("run\n  grants\n", "run\n  entry rules\n  grants\n"), "a served program has no `entry`")

    def test_a_dependency_still_holds_its_head_only(self):
        write(os.path.join(self.base, "deps", "tags", "ita.una"), "ita tags\n  version 0.1.0\n  edition 0.2\n\nserve\n  module x\n")
        write(os.path.join(self.base, "deps", "tags", "src", "x.una"), "module x\n")
        text = SERVED_ITA.replace("\nrun\n", '\nneeds\n  tags from path "deps/tags"\n    accept name\n\nrun\n')
        self.refused(text, "a dependency's ita.una holds its head only")

    def test_una_toml_never_serves(self):
        write(os.path.join(self.base, "una.toml"), shared.TOML)
        failures = check.Failures()
        self.assertFalse(check.manifest(self.base, "p", failures, served=True))
        self.assertIn("p: a served program's manifest is ita.una", failures.items)


class Served(shared.Base):
    """A served entry, end to end, against the stub."""

    def setUp(self):
        super().setUp()
        write(self.una, SERVED_STUB)
        self.entry = served_entry(self.root)
        self.program = os.path.join(self.entry, "program")
        self.page = os.path.join(self.entry, "README.md")
        self.limits = served.CLIENT_SECONDS, served.STOP_SECONDS
        served.CLIENT_SECONDS, served.STOP_SECONDS = 3, 1

    def tearDown(self):
        served.CLIENT_SECONDS, served.STOP_SECONDS = self.limits
        super().tearDown()

    run_patterns = Patterns.run_patterns
    assertFails = Patterns.assertFails

    def servers(self):
        """Every start of a fake server, as [pid, argv]."""
        out = []
        for base, _, names in os.walk(os.path.join(self.base, "scratch")):
            if "server.log" in names:
                out += [ast.literal_eval(line) for line in check.read(os.path.join(base, "server.log")).splitlines()]
        return out

    def marker(self, marker):
        source = os.path.join(self.program, "src", "rules.una")
        write(source, check.read(source) + f"-- {marker}\n")
        overlay.main(["refresh", os.path.join(self.entry, "refused", "1")])
        patterns.fill(self.root)

    def client(self, text, output=None):
        write(os.path.join(self.program, "client.py"), text)
        if output is not None:
            write(os.path.join(self.program, "expected", "client.txt"), output)
        patterns.fill(self.root)

    def assertOneServer(self):
        """The check started exactly one server, with its fixed argv, and it has ended."""
        servers = self.servers()
        self.assertEqual(len(servers), 1, servers)
        pid, argv = servers[0]
        self.assertEqual(len(argv), 1, argv)
        self.assertTrue(argv[0].endswith(os.path.join("target", "una", "strategy")), argv)
        self.assertTrue(gone(pid), "the served process outlived the check")

    def test_passes_and_counts(self):
        items, counted = self.run_patterns()
        self.assertEqual(items, [])
        self.assertEqual(counted, [1, 2, 1])  # the build is a command
        self.assertOneServer()

    def test_the_client_gets_the_url_only(self):
        self.client("import os, sys\nprint(sys.argv[1:], sorted(os.listdir('.')))\n",
                    "['http://127.0.0.1:8090'] ['client.py']\n")
        self.assertEqual(self.run_patterns()[0], [])

    def test_a_client_cannot_start_the_server_again(self):
        self.client(WIDENING, "calls ['http://127.0.0.1:8090'] found 0\n")
        self.assertEqual(self.run_patterns()[0], [])
        self.assertOneServer()

    def test_the_port_comes_from_the_grant(self):
        source = os.path.join(self.program, "ita.una")
        write(source, check.read(source).replace(":8090", ":8091"))
        self.client(CLIENT, "calls ['http://127.0.0.1:8091']\n")
        self.assertFails("did not write `serving on 127.0.0.1:8091 (granted by the package)` within 3 seconds")
        self.assertOneServer()

    def test_the_build_output_is_compared(self):
        write(os.path.join(self.program, "expected", "commands", "build.txt"), "$ una build .\nbuilt target/una/other\n")
        self.assertFails("program/commands/build.txt: `una build .` prints")
        write(os.path.join(self.program, "expected", "commands", "build.txt"), "$ una run .\n")
        self.assertFails("the first line must be `$ una build .`")

    def test_the_client_output_is_compared(self):
        write(os.path.join(self.program, "expected", "client.txt"), "calls []\n")
        patterns.fill(self.root)
        self.assertFails("the client prints \"calls ['http://127.0.0.1:8090']\\n\", not expected/client.txt")

    def test_a_failing_client(self):
        self.client(CLIENT + "sys.exit(3)\n")
        self.assertFails("`python3 -I client.py` exited with 3")
        self.assertOneServer()

    def test_the_client_runs_without_site_packages(self):
        self.client("import sys\nprint(sys.flags.no_site, sys.flags.isolated)\n" + CLIENT, "1 1\n" + CLIENT_OUTPUT)
        self.assertEqual(self.run_patterns()[0], [])

    def test_the_client_has_a_minimal_environment(self):
        # macOS adds __CF_USER_TEXT_ENCODING to every process; nothing of the caller's reaches it.
        os.environ["UNA_BY_EXAMPLE_SECRET"] = "1"
        try:
            names = sorted(["PATH", "HOME", "TMPDIR", "LANG", "NO_COLOR", "no_proxy"])
            self.client("import os\nprint(sorted(n for n in os.environ if not n.startswith('__CF')))\n" + CLIENT,
                        str(names) + "\n" + CLIENT_OUTPUT)
            self.assertEqual(self.run_patterns()[0], [])
        finally:
            del os.environ["UNA_BY_EXAMPLE_SECRET"]

    def test_the_client_runs_apart_from_the_copy_and_una(self):
        # The stub `una` is in self.base: put it on the caller's PATH, which the client must not get.
        saved = os.environ["PATH"]
        os.environ["PATH"] = self.base + os.pathsep + saved
        try:
            self.client("import os, shutil, sys\n"
                        "places = [os.getcwd(), os.environ['HOME'], os.environ['TMPDIR']]\n"
                        "print('under the test:', any('una-by-example-template2-' in p for p in places))\n"
                        "print('cwd is home:', os.path.realpath(os.getcwd()) == os.path.realpath(os.environ['HOME']))\n"
                        "print('PATH:', repr(os.environ['PATH']), 'una:', shutil.which('una'))\n"
                        "print('absolute python:', os.path.isabs(sys.executable))\n" + CLIENT,
                        "under the test: False\ncwd is home: True\nPATH: '' una: None\nabsolute python: True\n" + CLIENT_OUTPUT)
            self.assertEqual(self.run_patterns()[0], [])
        finally:
            os.environ["PATH"] = saved
        self.assertTrue(os.access(os.path.join(self.base, "una"), os.X_OK))

    def test_the_client_directory_is_removed(self):
        record = os.path.join(self.base, "client-dir")
        self.client(f"import os\nopen({record!r}, 'w').write(os.getcwd())\n" + CLIENT)
        self.assertEqual(self.run_patterns()[0], [])
        where = check.read(record)
        self.assertFalse(where.startswith(os.path.join(self.base, "scratch")), where)
        self.assertFalse(os.path.exists(where), where)

    def test_one_serving_line(self):
        self.marker("TWICE")
        self.assertFails("the served program wrote another `serving on` line beside "
                         "`serving on 127.0.0.1:8090 (granted by the package)`")
        self.assertOneServer()

    def test_a_server_that_does_not_stop_on_sigterm_is_killed(self):
        self.marker("HANG")
        self.assertFails("the served program did not stop within 1 seconds of SIGTERM")
        self.assertOneServer()

    def test_a_server_must_exit_with_0_on_sigterm(self):
        self.marker("TERMFAIL")
        self.assertFails("the served program exited with 3 on SIGTERM, not 0")
        self.assertOneServer()

    def test_a_server_that_never_listens_is_killed(self):
        self.marker("SILENT")
        started = time.monotonic()
        self.assertFails("did not write `serving on 127.0.0.1:8090 (granted by the package)` within 3 seconds")
        self.assertLess(time.monotonic() - started, 3 + served.GRACE_SECONDS + 10)
        self.assertOneServer()

    def test_a_server_that_ends_early(self):
        self.marker("EARLY")
        self.assertFails("the served program ended with 1")
        self.assertOneServer()

    def test_a_process_left_running_is_found_and_killed(self):
        self.client("import subprocess, sys\nsubprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'],"
                    " stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)\n" + CLIENT)
        self.assertFails("the client ended, but a process it started was still running")
        self.assertOneServer()

    def test_a_client_that_never_ends_is_killed(self):
        self.client("import time\nwhile True:\n    time.sleep(0.05)\n")
        started = time.monotonic()
        self.assertFails("the client did not end within 3 seconds of the server's start")
        self.assertLess(time.monotonic() - started, 3 + served.GRACE_SECONDS + 10)
        self.assertOneServer()

    def test_no_output_txt_and_the_files_it_needs(self):
        write(os.path.join(self.program, "expected", "output.txt"), "flat: 900\n")
        self.assertFails("a served program is not run with `una run .`: its expected/ holds no output.txt")
        os.remove(os.path.join(self.program, "expected", "output.txt"))
        for name in ("client.py", "expected/client.txt", "expected/commands/build.txt"):
            moved = os.path.join(self.base, "moved")
            shutil.move(os.path.join(self.program, *name.split("/")), moved)
            self.assertFails(f"a served program has {name}")
            shutil.move(moved, os.path.join(self.program, *name.split("/")))

    def test_una_run_is_not_a_command_of_a_served_program(self):
        for args in ("run .", "--json run ."):
            write(os.path.join(self.program, "expected", "commands", "run.txt"), f"$ una {args}\n")
            self.assertFails("program/commands/run.txt: a served program is not run with `una run .`: it never exits")

    def test_the_overlays_are_checked_as_before(self):
        refused = os.path.join(self.entry, "refused", "1")
        write(os.path.join(refused, "expected", "commands", "run.txt"), "$ una run .\n")
        self.assertFails("refused/1/commands/run.txt: a served program is not run with `una run .`")
        os.remove(os.path.join(refused, "expected", "commands", "run.txt"))
        write(os.path.join(refused, "expected", "diagnostics.txt"), "error U3007 at src/rules.una:6:3: `parse_order` can fail\n")
        self.assertFails("refused/1: `una check` reports")

    def test_an_overlay_holds_no_client(self):
        write(os.path.join(self.entry, "refused", "1", "client.py"), CLIENT)
        self.assertFails("refused/1/client.py: not a file a package holds")

    def test_an_overlay_cannot_widen_the_grant(self):
        refused = os.path.join(self.entry, "refused", "1")
        write(os.path.join(refused, "ita.una"), SERVED_ITA.replace("counter", "strategy").replace("127.0.0.1", "0.0.0.0"))
        overlay.main(["record", refused])
        self.assertFails("no other address and no other network grant")

    def test_each_served_entry_has_a_port_of_its_own(self):
        served_entry(self.root, slug="adapter")
        edit(os.path.join(self.root, "patterns", "design", "README.md"), "\n- [Strategy]",
             f"\n- [Adapter](/patterns/design/adapter/): {LINE}\n- [Strategy]")
        self.assertFails("patterns/design/strategy/program: the port 8090 is already served by patterns/design/adapter")

    def test_a_chapter_never_serves(self):
        failures = check.Failures()
        package = template2.Package("day-to-day", self.program)
        template2.package_rules({"day-to-day": package}, "06-failure", failures)
        self.assertIn("06-failure/day-to-day/client.py: not a file a package holds", " ".join(failures.items))
        self.assertFalse(check.manifest(self.program, "06-failure/day-to-day", check.Failures()))

    def test_a_program_without_a_serve_section_holds_no_client(self):
        write(os.path.join(self.program, "ita.una"), SERVED_ITA.replace("counter", "strategy").split("\nserve\n")[0])
        self.assertFails("program/client.py: not a file a package holds")

    def test_only_the_program_shows_its_client(self):
        edit(self.page, 'include="program/client.py"', 'include="refused/1/client.py"')
        self.assertFails("include=refused/1/client.py: refused/1/client.py: a block shows")


# --- The manifest lines of una-by-example#161, #164 and #172: a driven program, `profile` and
# `max_memory`, and an `http` grant with limit lines.

PLAIN_ITA = 'ita rules\n  version 0.1.0\n  edition 0.2\n\nrun\n  entry rules\n  grants\n    console\n'
HTTP_ITA = PLAIN_ITA.replace("    console\n", '    console\n    http "https://api.payments.example" get, post\n'
                             "      at most 100 per minute\n      at most 8 at once\n      waiting at most 1000\n")
DRIVEN_ITA = 'ita rules\n  version 0.1.0\n  edition 0.2\n\nrun\n  grants\n    console\n\ndrive\n  module rules\n  ticks 1000\n'
TOML_164 = ('[package]\nname = "rules"\nversion = "0.1.0"\nedition = "0.2"\nprofile = "systems"\n\n'
            '[run]\nentry = "rules"\ngrants = ["console"]\nmax_memory = 64\n')

# The stub's driven run: `run . --virtual-time --stop-after-iterations 5` prints each
# `print("...")` and a last line, and never ends when a file holds `HANG`. Any other `run` falls
# through to the plain stub, and a plain `run .` of a driven program would print without the
# last line.
DRIVE = r"""if args == ["run", ".", "--virtual-time", "--stop-after-iterations", "5"]:
    if any("HANG" in text for _, text in files):
        import time
        while True:
            time.sleep(0.05)
    for _, text in files:
        for said in re.findall(r'print\("([^"]*)"\)', text):
            print(said)
    print("stopped after 5")
    sys.exit(0)
"""
DRIVEN_STUB = shared.STUB.replace('if args == ["run", "."]:', DRIVE + 'if args == ["run", "."]:', 1)


class ManifestLines(unittest.TestCase):
    """check.manifest on the lines of #161, #164 and #172 alone: each allowance and its near misses."""

    def setUp(self):
        self.base = tempfile.mkdtemp(prefix="una-by-example-lines-")

    def tearDown(self):
        shutil.rmtree(self.base, ignore_errors=True)

    def manifest(self, text, name="ita.una", **flags):
        for other in ("ita.una", "una.toml"):
            if os.path.exists(os.path.join(self.base, other)):
                os.remove(os.path.join(self.base, other))
        write(os.path.join(self.base, name), text)
        failures = check.Failures()
        return check.manifest(self.base, "p", failures, **flags), failures.items

    def accepted(self, text, name="ita.una", **flags):
        self.assertEqual(self.manifest(text, name, **flags), (True, []), text)

    def refused(self, text, wants, name="ita.una", **flags):
        good, items = self.manifest(text, name, **flags)
        self.assertFalse(good, text)
        self.assertTrue(any(wants in item for item in items), f"no failure with {wants!r} in:\n" + "\n".join(items))

    # #164: `profile` and `max_memory`.

    def test_profile_and_max_memory_in_ita_una(self):
        for profile in ("app", "systems"):
            self.accepted(PLAIN_ITA.replace("  edition 0.2\n", f"  edition 0.2\n  profile {profile}\n")
                          .replace("  entry rules\n", "  entry rules\n  max_memory 64\n"))
        for budget in (1, 4096):
            self.accepted(PLAIN_ITA.replace("  entry rules\n", f"  entry rules\n  max_memory {budget}\n"))
        # A systems package with an entry and no budget is una's to refuse (U7008), so a page can show it.
        self.accepted(PLAIN_ITA.replace("  edition 0.2\n", "  edition 0.2\n  profile systems\n"))

    def test_near_misses_of_profile_and_max_memory(self):
        self.refused(PLAIN_ITA.replace("  edition 0.2\n", "  edition 0.2\n  profile server\n"), "the head holds only")
        self.refused(PLAIN_ITA.replace("  edition 0.2\n", "  edition 0.2\n  profile app\n  profile systems\n"), "holds `profile` once")
        for budget in ("0", "4097", "99999", "-1", "64 MiB"):
            self.refused(PLAIN_ITA.replace("  entry rules\n", f"  entry rules\n  max_memory {budget}\n"), "max_memory")
        self.refused(PLAIN_ITA.replace("  grants\n", "  grants\n    max_memory 64\n"), "is not allowed")

    def test_profile_and_max_memory_in_una_toml(self):
        self.accepted(TOML_164, "una.toml")
        self.accepted(TOML_164.replace('"systems"', '"app"').replace("max_memory = 64", "max_memory = 4096"), "una.toml")
        self.refused(TOML_164.replace('"systems"', '"server"'), "profile is one of", "una.toml")
        for budget in ("0", "4097", "true", '"64"'):
            self.refused(TOML_164.replace("max_memory = 64", f"max_memory = {budget}"), "max_memory is a whole number", "una.toml")
        self.refused(TOML_164.replace("max_memory = 64", "max_memory = 64\nflags = 1"), "not `flags`", "una.toml")

    # #172: an `http` grant with limit lines.

    def test_an_http_grant_with_its_limits(self):
        self.accepted(HTTP_ITA)
        self.accepted(HTTP_ITA.replace("at most 100 per minute", "at most 2147483647 per second"))
        self.accepted(PLAIN_ITA.replace("    console\n", '    console\n    http "http://ledger.invalid:8443" delete\n'))
        self.accepted(PLAIN_ITA.replace("    console\n", '    console\n    http "https://a.b.test" get, put\n'))
        self.assertTrue(check.http_granted(self.base))

    def test_near_misses_of_an_http_grant(self):
        for line in ('http "https://api.payments.com" get', 'http "https://api.payments.example"',
                     'http "https://*.payments.example" get', 'http "https://api.payments.example/v1" get',
                     'http "https://api.payments.example:99999" get', 'http "https://api.payments.example" get, get',
                     'http "https://api.payments.example" patch', 'http "ftp://api.payments.example" get',
                     'http "https://127.0.0.1" get', 'http "https://localhost" get'):
            self.refused(PLAIN_ITA.replace("    console\n", f"    console\n    {line}\n"), "is not allowed")

    def test_near_misses_of_a_limit_line(self):
        self.refused(HTTP_ITA.replace("at most 8 at once", "at most 0 at once"), "is not allowed")
        self.refused(HTTP_ITA.replace("waiting at most 1000", "waiting at most 2147483648"), "the count of a limit")
        self.refused(HTTP_ITA.replace("at most 8 at once", "at most 8 at once\n      at most 5 per second"), "at most once")
        self.refused(HTTP_ITA.replace("at most 8 at once", "at most 8 at once\n      at most 9 at once"), "at most once")
        self.refused(HTTP_ITA.replace("at most 8 at once", "at most 8 at once\n        at most 9 at once"), "is not allowed")
        self.refused(HTTP_ITA.replace("at most 8 at once", "at most 8 per day"), "is not allowed")
        self.refused(PLAIN_ITA.replace("    console\n", "    console\n      at most 3 at once\n"), "is not allowed")
        self.refused(PLAIN_ITA.replace("    console\n", '    console\n    files "src" read\n      at most 3 at once\n'), "is not allowed")

    def test_no_http_grant_in_una_toml_or_a_served_program(self):
        self.refused(TOML_164.replace('["console"]', '["console", "http:https://api.payments.example:get"]'), "is not allowed", "una.toml")
        self.refused(SERVED_ITA.replace("    console\n", '    console\n    http "https://api.payments.example" get\n'),
                     "is not allowed", served=True)

    # #161: a driven program.

    def test_the_drive_section(self):
        self.accepted(DRIVEN_ITA, driven=True)
        self.accepted(DRIVEN_ITA.replace("  ticks 1000\n", "  ticks 86400000\n  budget 1\n"), driven=True)
        self.accepted(DRIVEN_ITA.replace("  module rules\n", "  module game.loop\n"), driven=True)

    def test_near_misses_of_the_drive_section(self):
        self.refused(DRIVEN_ITA, "no section `drive` in una-by-example")
        self.refused(DRIVEN_ITA, "no section `drive` in una-by-example", served=True)
        self.refused(DRIVEN_ITA.replace("run\n  grants\n", "run\n  entry rules\n  grants\n"), "has no `run entry`", driven=True)
        self.refused(DRIVEN_ITA.replace("  ticks 1000\n", ""), "with `module` and `ticks`", driven=True)
        self.refused(DRIVEN_ITA.replace("  module rules\n", ""), "with `module` and `ticks`", driven=True)
        for line in ("ticks 0", "ticks 86400001", "ticks 1000\n  budget 0"):
            self.refused(DRIVEN_ITA.replace("  ticks 1000\n", f"  {line}\n"), "milliseconds", driven=True)
        for line in ("ticks 1000", "module other", "ticks rules", "module 5", "period 1000", "ticks -1"):
            self.refused(DRIVEN_ITA + f"  {line}\n", "the drive section holds", driven=True)
        self.refused(DRIVEN_ITA + "drive\n  module rules\n  ticks 5\n", "or twice", driven=True)
        self.refused(TOML_164, "a driven program's manifest is ita.una", "una.toml", driven=True)


def driven_entry(root):
    """The entry of `entry`, made a driven one: ita.una with a `drive` section, no `run entry`."""
    directory = entry(root)
    program = os.path.join(directory, "program")
    for name in ("una.toml", "verification.lock"):
        os.remove(os.path.join(program, name))
    write(os.path.join(program, "ita.una"), DRIVEN_ITA)
    write(os.path.join(program, "ita.lock"), "-- Written by `una ita`; do not edit.\nlock 1\n")
    write(os.path.join(program, "expected", "output.txt"), "flat: 900\nstopped after 5\n")
    changed, problems = patterns.fill(root)
    assert not problems, problems
    return directory


def http_entry(root):
    """The entry of `entry`, made one that grants `http`: an empty diagnostics.txt and `una test .`
    instead of output.txt."""
    directory = entry(root)
    program = os.path.join(directory, "program")
    for name in ("una.toml", "verification.lock", os.path.join("expected", "output.txt")):
        os.remove(os.path.join(program, name))
    write(os.path.join(program, "ita.una"), HTTP_ITA)
    write(os.path.join(program, "ita.lock"), "-- Written by `una ita`; do not edit.\nlock 1\n")
    write(os.path.join(program, "expected", "diagnostics.txt"), "")
    write(os.path.join(program, "expected", "commands", "test.txt"), "$ una test .\n1 example: 1 passed, 0 failed\n")
    write(os.path.join(directory, "README.md"), PAGE.replace('verified="check, run, test"', 'verified="check, test"').replace(
        '```text include="program/expected/output.txt"\n```', '```text include="program/expected/commands/test.txt"\n```'))
    changed, problems = patterns.fill(root)
    assert not problems, problems
    return directory


class Driven(shared.Base):
    """A driven entry, end to end, against the stub."""

    def setUp(self):
        super().setUp()
        write(self.una, DRIVEN_STUB)
        self.entry = driven_entry(self.root)
        self.program = os.path.join(self.entry, "program")
        self.limit = check.DRIVE_SECONDS
        check.DRIVE_SECONDS = 2

    def tearDown(self):
        check.DRIVE_SECONDS = self.limit
        super().tearDown()

    run_patterns = Patterns.run_patterns
    assertFails = Patterns.assertFails

    def test_passes_with_the_stopped_run(self):
        self.assertEqual(self.run_patterns(), ([], [1, 2, 0]))

    def test_the_output_is_that_of_the_stopped_run(self):
        write(os.path.join(self.program, "expected", "output.txt"), "flat: 900\n")
        self.assertFails("`una run` prints")

    def test_a_plain_run_command_is_refused(self):
        write(os.path.join(self.program, "expected", "commands", "run.txt"), "$ una run .\nflat: 900\n")
        self.assertFails("a driven program is not run with `una run .`")

    def test_a_run_that_does_not_end_is_killed(self):
        source = os.path.join(self.program, "src", "rules.una")
        write(source, check.read(source) + "-- HANG\n")
        overlay.main(["refresh", os.path.join(self.entry, "refused", "1")])
        patterns.fill(self.root)
        started = time.monotonic()
        self.assertFails("did not end within 2 seconds and was killed")
        self.assertLess(time.monotonic() - started, 30)

    def test_outside_patterns_nothing_drives(self):
        self.assertFalse(check.manifest(self.program, "06-failure/day-to-day", check.Failures()))

    def test_an_overlay_with_an_entry_is_refused(self):
        refused = os.path.join(self.entry, "refused", "1")
        write(os.path.join(refused, "ita.una"), DRIVEN_ITA.replace("run\n  grants\n", "run\n  entry rules\n  grants\n"))
        overlay.main(["record", refused])
        self.assertFails("has no `run entry`")


class Networked(shared.Base):
    """An entry whose program grants `http`: checked and tested, never run."""

    def setUp(self):
        super().setUp()
        self.entry = http_entry(self.root)
        self.program = os.path.join(self.entry, "program")

    run_patterns = Patterns.run_patterns
    assertFails = Patterns.assertFails

    def test_passes_with_check_and_test(self):
        self.assertEqual(self.run_patterns(), ([], [1, 2, 1]))

    def test_output_is_refused(self):
        write(os.path.join(self.program, "expected", "output.txt"), "flat: 900\n")
        os.remove(os.path.join(self.program, "expected", "diagnostics.txt"))
        self.assertFails("a package with an `http` grant is never run")
        self.assertFails("a program that grants `http` is never run")

    def test_a_run_command_is_refused(self):
        write(os.path.join(self.program, "expected", "commands", "run.txt"), "$ una --json run .\n")
        self.assertFails("`una run .` would reach the network")

    def test_the_test_command_is_required(self):
        os.remove(os.path.join(self.program, "expected", "commands", "test.txt"))
        self.assertFails("a program that grants `http` is never run")

    def test_its_tests_must_pass(self):
        source = os.path.join(self.program, "src", "rules.una")
        write(source, check.read(source) + "-- FAILTEST\n")
        overlay.main(["refresh", os.path.join(self.entry, "refused", "1")])
        patterns.fill(self.root)
        self.assertFails("the program passes its tests")

    def test_a_chapter_package_with_http_is_never_run(self):
        failures = check.Failures()
        expected = os.path.join(self.base, "expected")
        write(os.path.join(expected, "output.txt"), "flat: 900\n")
        check.outcome(self.una, self.program, expected, "06-failure/day-to-day", failures)
        self.assertTrue(any("never run" in item for item in failures.items), failures.items)


def main():
    suite = unittest.TestSuite()
    for case in (Patterns, Manifest, Served, ManifestLines, Driven, Networked):
        suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(case))
    result = unittest.TextTestRunner(verbosity=1, stream=sys.stderr).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
