#!/usr/bin/env python3
"""Tests of an overlay's change.diff (overlay.py, una-by-example#124), with Python 3 alone.

  python3 -B scripts/test_overlay.py
"""

import sys

sys.dont_write_bytecode = True

import os  # noqa: E402
import shutil  # noqa: E402
import tempfile  # noqa: E402
import unittest  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import check  # noqa: E402
import overlay  # noqa: E402
import template2  # noqa: E402

BASE = "".join(f"line {n}\n" for n in range(1, 21)).replace("line 5\n", "-- a note\n")


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)


class Overlay(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.base = os.path.join(self.root, "program")
        self.over = os.path.join(self.root, "refused", "1")
        write(os.path.join(self.base, "src", "a.una"), BASE)
        write(os.path.join(self.base, "src", "b.una"), "b 1\nb 2\n")
        write(os.path.join(self.over, "base.txt"), "program\n")
        # The intended change: line 5, an Una comment, removed, and line 12 changed.
        write(os.path.join(self.over, "src", "a.una"), BASE.replace("-- a note\n", "").replace("line 12\n", "line twelve\n"))
        overlay.main(["record", self.over])

    def tearDown(self):
        shutil.rmtree(self.root)

    def problems(self):
        return overlay.problems(self.over, self.base)

    def diff(self):
        return overlay.read(os.path.join(self.over, overlay.DIFF))

    def test_recorded_change_passes_and_record_is_idempotent(self):
        self.assertEqual(self.problems(), [])
        first = self.diff()
        self.assertIn("\n--- a note\n", first)  # a removed Una comment is a body line, not a header
        overlay.main(["record", self.over])
        self.assertEqual(self.diff(), first)
        self.assertTrue(first.startswith("--- a/src/a.una\n+++ b/src/a.una\n@@ "))

    def test_stale_copy_fails(self):
        # The base is fixed far from the edit, the copy is not: the copy is stale.
        write(os.path.join(self.base, "src", "a.una"), BASE.replace("line 18\n", "line eighteen\n"))
        self.assertTrue(any("a stale copy" in p for p in self.problems()), self.problems())
        overlay.main(["refresh", self.over])
        self.assertEqual(self.problems(), [])
        self.assertIn("line eighteen\n", overlay.read(os.path.join(self.over, "src", "a.una")))

    def test_base_change_next_to_the_edit_does_not_apply(self):
        write(os.path.join(self.base, "src", "a.una"), BASE.replace("line 11\n", "line eleven\n"))
        self.assertTrue(any("does not apply" in p for p in self.problems()), self.problems())
        self.assertEqual(overlay.main(["refresh", self.over]), 1)

    def test_offset_hunk_is_refused(self):
        # One line added above the edit: a fuzzy patch tool would apply it one line lower.
        write(os.path.join(self.base, "src", "a.una"), "line 0\n" + BASE)
        self.assertTrue(any("does not apply" in p for p in self.problems()), self.problems())

    def test_no_op_hunk_is_refused(self):
        # A hunk of context alone changes nothing; it is refused even though it would apply.
        text = self.diff() + "--- a/src/b.una\n+++ b/src/b.una\n@@ -1,2 +1,2 @@\n b 1\n b 2\n"
        write(os.path.join(self.over, overlay.DIFF), text)
        self.assertTrue(any("changes nothing" in p for p in self.problems()), self.problems())

    def test_a_changed_file_missing_from_the_diff(self):
        write(os.path.join(self.over, "src", "b.una"), "b 1\nb two\n")
        self.assertIn("src/b.una is not in change.diff", self.problems())

    def test_the_diff_names_a_file_the_overlay_does_not_hold(self):
        write(os.path.join(self.over, "src", "b.una"), "b 1\nb two\n")
        overlay.main(["record", self.over])
        os.remove(os.path.join(self.over, "src", "b.una"))
        self.assertIn("change.diff names src/b.una, which the overlay does not hold", self.problems())

    def test_no_diff(self):
        os.remove(os.path.join(self.over, overlay.DIFF))
        self.assertTrue(self.problems()[0].startswith("no change.diff"))

    def test_a_diff_that_applies_but_is_not_in_the_recorded_form(self):
        # The same change with one line of context instead of three: it applies, and the copy
        # matches, but it is not what `record` writes, so a hand edit cannot pass for a record.
        import difflib
        old = overlay.lines_of(BASE)
        new = overlay.lines_of(overlay.read(os.path.join(self.over, "src", "a.una")))
        text = "".join(line + "\n" for line in difflib.unified_diff(old, new, "a/src/a.una", "b/src/a.una", n=1, lineterm=""))
        write(os.path.join(self.over, overlay.DIFF), text)
        self.assertEqual(self.problems(), ["change.diff is not in the form `overlay.py record` writes"])

    def test_new_file_against_dev_null(self):
        write(os.path.join(self.over, "src", "c.una"), "c 1\n")
        overlay.main(["record", self.over])
        self.assertIn("--- /dev/null\n+++ b/src/c.una\n@@ -0,0 +1 @@\n+c 1\n", self.diff())
        self.assertEqual(self.problems(), [])

    def test_a_path_outside_the_overlay_is_refused_and_never_written(self):
        victim = os.path.join(self.base, "src", "PWN.una")
        for path in ("../../program/src/PWN.una", "/tmp/PWN.una", "src/./a.una", "src//a.una", "src\\a.una", "../../../PWN.una"):
            text = self.diff() + f"--- /dev/null\n+++ b/{path}\n@@ -0,0 +1 @@\n+pwned\n"
            write(os.path.join(self.over, overlay.DIFF), text)
            self.assertTrue(any("not a path below the overlay" in p for p in self.problems()), (path, self.problems()))
            self.assertEqual(overlay.main(["refresh", self.over]), 1, path)
            self.assertFalse(os.path.exists(victim), path)
            self.assertFalse(os.path.exists(os.path.join(self.root, "..", "PWN.una")), path)

    def test_refresh_writes_only_the_overlay_s_own_files(self):
        # A well-formed path the overlay does not hold: refresh writes nothing at all.
        text = self.diff() + "--- a/src/b.una\n+++ b/src/b.una\n@@ -1,2 +1,2 @@\n b 1\n-b 2\n+b two\n"
        write(os.path.join(self.over, overlay.DIFF), text)
        before = overlay.read(os.path.join(self.over, "src", "a.una"))
        self.assertEqual(overlay.main(["refresh", self.over]), 1)
        self.assertFalse(os.path.exists(os.path.join(self.over, "src", "b.una")))
        self.assertEqual(overlay.read(os.path.join(self.over, "src", "a.una")), before)

    def test_a_diff_that_is_not_utf8_is_reported(self):
        with open(os.path.join(self.over, overlay.DIFF), "wb") as handle:
            handle.write(b"--- a/src/a.una\n\xff\xfe\n")
        self.assertTrue(any("is not UTF-8 text" in p for p in self.problems()), self.problems())
        self.assertEqual(overlay.main(["check", self.over]), 1)

    def test_a_file_without_a_final_newline_is_reported(self):
        write(os.path.join(self.over, "src", "a.una"), "no newline")
        self.assertTrue(any("does not end with a newline" in p for p in self.problems()), self.problems())
        self.assertEqual(overlay.main(["record", self.over]), 1)

    def test_a_new_empty_file_gets_a_section(self):
        write(os.path.join(self.over, "src", "empty.una"), "")
        overlay.main(["record", self.over])
        self.assertIn("--- /dev/null\n+++ b/src/empty.una\n", self.diff())
        self.assertEqual(self.problems(), [])

    def test_base_txt_stops_at_the_repository_and_refuses_an_overlay(self):
        os.makedirs(os.path.join(self.root, ".git"))
        write(os.path.join(self.over, "base.txt"), "nowhere\n")
        with self.assertRaises(overlay.DiffError):
            overlay.base_dir_of(self.over)
        second = os.path.join(self.root, "refused", "2")
        write(os.path.join(second, "base.txt"), "refused/1\n")
        with self.assertRaisesRegex(overlay.DiffError, "an overlay's base is a package"):
            overlay.base_dir_of(second)

    def test_refresh_writes_nothing_when_any_target_is_refused(self):
        # A stale copy that refresh would rewrite, and a link beside it: nothing is written.
        write(os.path.join(self.base, "src", "a.una"), BASE.replace("line 18\n", "line eighteen\n"))
        outside = os.path.join(self.root, "outside.una")
        write(outside, "outside\n")
        os.symlink(outside, os.path.join(self.over, "src", "z.una"))
        before = overlay.read(os.path.join(self.over, "src", "a.una"))
        self.assertEqual(overlay.main(["refresh", self.over]), 1)
        self.assertEqual(overlay.read(os.path.join(self.over, "src", "a.una")), before)
        self.assertEqual(overlay.read(outside), "outside\n")

    def test_a_copy_that_is_not_utf8_is_reported_against_the_overlay(self):
        with open(os.path.join(self.over, "src", "a.una"), "wb") as handle:
            handle.write(b"\xff\xfe\n")
        self.assertTrue(any(p.startswith("src/a.una: ") and "not UTF-8" in p for p in self.problems()), self.problems())

    def test_links_are_refused(self):
        # A linked src/ would check as empty; a linked overlay root would be written through.
        real_src = os.path.join(self.root, "elsewhere")
        shutil.move(os.path.join(self.over, "src"), real_src)
        os.symlink(real_src, os.path.join(self.over, "src"))
        self.assertTrue(any("symbolic link" in p for p in self.problems()), self.problems())
        os.remove(os.path.join(self.over, "src"))
        shutil.move(real_src, os.path.join(self.over, "src"))
        linked = os.path.join(self.root, "refused", "9")
        os.symlink(self.over, linked)
        self.assertEqual(overlay.main(["refresh", linked]), 1)
        self.assertTrue(any("symbolic link" in p for p in overlay.problems(linked, self.base)))

    def test_a_base_reached_through_a_link_is_refused(self):
        os.makedirs(os.path.join(self.root, ".git"))
        os.symlink(self.base, os.path.join(self.root, "linked"))
        write(os.path.join(self.over, "base.txt"), "linked\n")
        with self.assertRaisesRegex(overlay.DiffError, "symbolic link"):
            overlay.base_dir_of(self.over)

    def test_an_overlay_on_an_overlay_is_refused(self):
        found = {"program": template2.Package("program", self.base), "refused/1": template2.Package("refused/1", self.over)}
        second = os.path.join(self.root, "refused", "2")
        write(os.path.join(second, "base.txt"), "refused/1\n")
        write(os.path.join(second, "src", "a.una"), BASE)
        found["refused/2"] = template2.Package("refused/2", second)
        failures = check.Failures()
        template2.package_rules(found, "x", failures, home="entry")
        self.assertTrue(any("not another overlay" in item for item in failures.items), failures.items)


if __name__ == "__main__":
    unittest.main()
