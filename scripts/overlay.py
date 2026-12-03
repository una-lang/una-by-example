#!/usr/bin/env python3
"""The intended change of an overlay (una-by-example#124).

An overlay (a mistake, an exercise, a refused example: a directory with `base.txt`) holds full
copies of the files it changes, so a reader sees code. Beside them, `change.diff` records what the
overlay changes in its base: a unified diff, file by file, of the copies against the base
package's files. The check requires each copy to be exactly its base file with `change.diff`
applied, strictly: every hunk at the line it names, with no fuzz and no offset. So a copy that
was not updated when its base changed (it still holds the base's old text) fails, and a base
change next to the edit makes the diff fail to apply; a base change elsewhere is carried over by
`refresh`.

  python3 -B scripts/overlay.py record DIR...    write DIR/change.diff from the copies, deliberately
  python3 -B scripts/overlay.py refresh DIR...   rewrite the copies from the base and change.diff
  python3 -B scripts/overlay.py check DIR...     report what the check reports, and change nothing

DIR is an overlay, or a directory under which every overlay is taken. `record` is deterministic:
files in path order, `a/` and `b/` prefixes, no timestamps, three lines of context, and a new
file diffed against /dev/null.

Standard library only.
"""

import sys

sys.dont_write_bytecode = True

import difflib  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402

DIFF = "change.diff"
BASE = "base.txt"
CONTEXT = 3
HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@$")
# A path a diff may name: relative, `/`-separated, no empty, `.` or `..` segment, no backslash.
SAFE_SEGMENT = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]*$")


class DiffError(Exception):
    pass


def safe_path(path):
    """`path` when it names a file below an overlay's root, or DiffError."""
    if not path or path.startswith("/") or "\\" in path or not all(SAFE_SEGMENT.match(seg) for seg in path.split("/")):
        raise DiffError(f"the diff names {path!r}, which is not a path below the overlay (no absolute path, `.`, `..`, empty segment or backslash)")
    return path


def lines_of(text, name="a file"):
    """The lines of `text`, which ends with a newline (or is empty), without their newlines."""
    if text and not text.endswith("\n"):
        raise DiffError(f"{name} does not end with a newline; an overlay's files and their bases end with one")
    return text.split("\n")[:-1] if text else []


def changed_files(overlay_dir):
    """The overlay's own source files, relative to it, in path order: not base.txt, change.diff
    or expected/. A symbolic link anywhere in the overlay, its root included, is refused, as
    the check refuses one in a package."""
    if os.path.islink(overlay_dir):
        raise DiffError("the overlay is a symbolic link")
    out = []
    for root, dirs, files in os.walk(overlay_dir):
        dirs.sort()
        for name in dirs + files:
            if os.path.islink(os.path.join(root, name)):
                rel = os.path.relpath(os.path.join(root, name), overlay_dir).replace(os.sep, "/")
                raise DiffError(f"{rel} is a symbolic link; an overlay holds plain files")
        for name in sorted(files):
            rel = os.path.relpath(os.path.join(root, name), overlay_dir).replace(os.sep, "/")
            if rel in (BASE, DIFF) or rel.startswith("expected/"):
                continue
            out.append(rel)
    return out


def read(path):
    try:
        with open(path, encoding="utf-8", newline="") as handle:
            return handle.read()
    except UnicodeDecodeError as e:
        raise DiffError(f"{os.path.basename(path)} is not UTF-8 text ({e.reason} at byte {e.start})") from None


def base_dir_of(overlay_dir):
    """The directory of the overlay's base: the package that base.txt names, found from the
    nearest directory above the overlay that holds it, and no higher than the repository's root.
    The base is a package, never another overlay."""
    ref = safe_path(read(os.path.join(overlay_dir, BASE)).strip())
    home = os.path.dirname(os.path.abspath(overlay_dir))
    while True:
        candidate = os.path.join(home, *ref.split("/"))
        if os.path.isdir(candidate):
            if os.path.realpath(candidate) != os.path.join(os.path.realpath(home), *ref.split("/")):
                raise DiffError(f"base.txt names {ref!r}, which is reached through a symbolic link")
            if os.path.isfile(os.path.join(candidate, BASE)):
                raise DiffError(f"base.txt names {ref!r}, an overlay; an overlay's base is a package")
            return candidate
        parent = os.path.dirname(home)
        if parent == home or os.path.exists(os.path.join(home, ".git")):
            raise DiffError(f"base.txt names {ref!r}, which is no directory of the repository above the overlay")
        home = parent


def make_diff(base_dir, overlay_dir, files=None):
    """The change.diff text of the overlay: each of its files against the base's file of the same
    path, or against /dev/null for a file the base does not have."""
    out = []
    for rel in files if files is not None else changed_files(overlay_dir):
        mine = lines_of(read(os.path.join(overlay_dir, *rel.split("/"))), rel)
        theirs_path = os.path.join(base_dir, *rel.split("/"))
        theirs = lines_of(read(theirs_path), f"the base's {rel}") if os.path.isfile(theirs_path) else None
        old = f"a/{rel}" if theirs is not None else "/dev/null"
        if theirs is None and not mine:
            out.extend([f"--- {old}", f"+++ b/{rel}"])  # a new empty file: its headers, and no hunk
            continue
        out.extend(difflib.unified_diff(theirs or [], mine, old, f"b/{rel}", n=CONTEXT, lineterm=""))
    return "".join(line + "\n" for line in out)


def parse(text):
    """The files of a diff: [(path, new_file, [(old_start, old_count, new_start, new_count, lines)])]."""
    files = []
    rows = text.split("\n")
    if rows and rows[-1] == "":
        rows.pop()
    i = 0
    while i < len(rows):
        if not rows[i].startswith("--- "):
            raise DiffError(f"line {i + 1}: expected a `--- ` file header")
        old = rows[i][4:]
        if i + 1 >= len(rows) or not rows[i + 1].startswith("+++ b/"):
            raise DiffError(f"line {i + 2}: expected a `+++ b/` file header")
        path = safe_path(rows[i + 1][6:])
        if old not in (f"a/{path}", "/dev/null"):
            raise DiffError(f"line {i + 1}: `{old}` does not name b/{path}")
        i += 2
        hunks = []
        while i < len(rows) and rows[i].startswith("@@"):
            m = HUNK.match(rows[i])
            if not m:
                raise DiffError(f"line {i + 1}: not a hunk header: {rows[i]!r}")
            a, b, c, d = int(m.group(1)), int(m.group(2) or 1), int(m.group(3)), int(m.group(4) or 1)
            i += 1
            # The body is read by the counts of its header, not by the look of its lines: an Una
            # comment removed (`-- note` as `--- note`) would otherwise read as a file header.
            body, olds, news = [], 0, 0
            while olds < b or news < d:
                if i >= len(rows) or rows[i][:1] not in (" ", "-", "+"):
                    raise DiffError(f"the hunk {m.group(0)} of {path} does not hold the lines it counts")
                kind = rows[i][0]
                olds += kind in " -"
                news += kind in " +"
                body.append(rows[i])
                i += 1
            if olds != b or news != d:
                raise DiffError(f"the hunk {m.group(0)} of {path} does not hold the lines it counts")
            if not any(r[0] in "-+" for r in body):
                raise DiffError(f"the hunk {m.group(0)} of {path} changes nothing")
            hunks.append((a, b, c, d, body))
        if not hunks and old != "/dev/null":
            raise DiffError(f"{path}: a file with no hunk")
        files.append((path, old == "/dev/null", hunks))
    return files


def apply_file(base_lines, hunks, path):
    """`base_lines` with `hunks` applied strictly: each hunk where it says, its context and its
    removed lines equal to the base there."""
    out, at = [], 0  # `at`: the next base line not yet copied, 0-based
    for a, b, c, d, body in hunks:
        start = a - 1 if b else a  # a hunk of no old lines names the line before it
        if start < at:
            raise DiffError(f"{path}: the hunk at line {a} overlaps the one before it")
        if len(out) + (start - at) != (c - 1 if d else c):
            raise DiffError(f"{path}: the hunk at line {a} is not where its new side says")
        out.extend(base_lines[at:start])
        at = start
        for row in body:
            kind, text = row[0], row[1:]
            if kind in " -":
                if at >= len(base_lines) or base_lines[at] != text:
                    raise DiffError(f"{path}: the hunk at line {a} does not apply: line {at + 1} of the base is not {text!r}")
                at += 1
            if kind in " +":
                out.append(text)
    out.extend(base_lines[at:])
    return out


def applied(base_dir, text):
    """{path: text} of every file of the diff, its base file with the diff applied."""
    result = {}
    for path, new_file, hunks in parse(text):
        base_path = os.path.join(base_dir, *path.split("/"))
        if new_file and os.path.exists(base_path):
            raise DiffError(f"{path}: the diff makes it a new file, but the base has it")
        if not new_file and not os.path.isfile(base_path):
            raise DiffError(f"{path}: the base has no such file")
        if path in result:
            raise DiffError(f"{path}: named twice")
        lines = apply_file([] if new_file else lines_of(read(base_path), f"the base's {path}"), hunks, path)
        result[path] = "".join(line + "\n" for line in lines)
    return result


def problems(overlay_dir, base_dir=None):
    """What is wrong with the overlay's change.diff and copies, as text; none when each copy is
    its base file with change.diff applied, change.diff names exactly the files that differ,
    and change.diff is in the form `record` writes."""
    try:
        base_dir = base_dir or base_dir_of(overlay_dir)
        files = changed_files(overlay_dir)
    except DiffError as e:
        return [str(e)]
    if not files:
        return []
    diff_path = os.path.join(overlay_dir, DIFF)
    if not os.path.isfile(diff_path):
        return [f"no {DIFF}: an overlay records its change (python3 -B scripts/overlay.py record)"]
    try:
        text = read(diff_path)
        result = applied(base_dir, text)
    except DiffError as e:
        return [f"{DIFF} does not apply to its base: {e}"]
    out = []
    for rel in files:
        try:
            mine = read(os.path.join(overlay_dir, *rel.split("/")))
        except DiffError as e:
            out.append(f"{rel}: {e}")
            continue
        if mine and not mine.endswith("\n"):
            out.append(f"{rel} does not end with a newline; an overlay's files end with one")
            continue
        if rel not in result:
            out.append(f"{rel} is not in {DIFF}")
        elif result[rel] != read(os.path.join(overlay_dir, *rel.split("/"))):
            out.append(f"{rel} is not its base with {DIFF} applied: a stale copy (python3 -B scripts/overlay.py refresh)")
    for rel in result:
        if rel not in files:
            out.append(f"{DIFF} names {rel}, which the overlay does not hold")
    try:
        if not out and text != make_diff(base_dir, overlay_dir, files):
            out.append(f"{DIFF} is not in the form `overlay.py record` writes")
    except DiffError as e:
        out.append(str(e))
    return out


def own_path(overlay_dir, rel):
    """The path of the overlay's file `rel`, strictly below the overlay's root, or DiffError."""
    root = os.path.realpath(overlay_dir)
    target = os.path.realpath(os.path.join(root, *safe_path(rel).split("/")))
    if not target.startswith(root + os.sep) or os.path.islink(os.path.join(overlay_dir, *rel.split("/"))):
        raise DiffError(f"{rel} is not a file strictly below the overlay")
    return target


def overlays_under(path):
    if os.path.isfile(os.path.join(path, BASE)):
        return [path]
    found = []
    for root, dirs, files in os.walk(path):
        dirs[:] = sorted(d for d in dirs if d not in (".git", ".claude", ".una"))
        if BASE in files:
            found.append(root)
    return found


def main(argv):
    if len(argv) < 2 or argv[0] not in ("record", "refresh", "check"):
        print(__doc__.split("\n\n")[2], file=sys.stderr)
        return 2
    command, failed = argv[0], 0
    for path in argv[1:]:
        for overlay_dir in overlays_under(path):
            try:
                base_dir = base_dir_of(overlay_dir)
                files = changed_files(overlay_dir)
                if command == "record":
                    if files:
                        text = make_diff(base_dir, overlay_dir, files)
                        with open(own_path(overlay_dir, DIFF), "w", encoding="utf-8", newline="") as handle:
                            handle.write(text)
                elif command == "refresh":
                    diff_path = os.path.join(overlay_dir, DIFF)
                    if not os.path.isfile(diff_path):
                        continue
                    result = applied(base_dir, read(diff_path))
                    strays = [rel for rel in result if rel not in files]
                    if strays:
                        raise DiffError(f"{DIFF} names {', '.join(strays)}, which the overlay does not hold; nothing was written")
                    # Every target is resolved and checked before the first write, so a refusal
                    # leaves the overlay as it was.
                    targets = {rel: own_path(overlay_dir, rel) for rel in result}
                    for rel, text in result.items():
                        with open(targets[rel], "w", encoding="utf-8", newline="") as handle:
                            handle.write(text)
                else:
                    for problem in problems(overlay_dir, base_dir):
                        print(f"{overlay_dir}: {problem}", file=sys.stderr)
                        failed += 1
            except DiffError as e:
                print(f"{overlay_dir}: {e}", file=sys.stderr)
                failed += 1
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
