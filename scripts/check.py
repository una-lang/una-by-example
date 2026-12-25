#!/usr/bin/env python3
"""Checks every example of Una by Example against a `una` binary.

A chapter whose README.md has `template: 2` in its front matter is one page, checked by the
rules of template 2 (scripts/template2.py, TEMPLATE.md): its parts in order, the subsections
inside its sections (template2.structure), its packages under
steps/, day-to-day/, mistakes/ and exercises/ checked as in step 2 below, with their rendered
diagnostics, every fenced block an include whose text is the included file's, the exercises'
examples failing on start/ and passing on the answer, and links to the site's own pages. A
chapter is on template 1 only when its README.md has no front matter and no code, and it has
page directories and no template 2 directory; anything else that is not exactly template 2
fails. For each page directory `NN-chapter/MM-page/` of a template 1 chapter:

1. Its README.md has the front matter (`learn`, `title`, `editions`, `codes`) and the parts of
   the template in order, no hidden code (template2.hidden_code: a `$$` line, indented code, a
   fence in a quote or a list, invisible or control characters), its `learn` number matches its path, and its `codes` are the codes its
   outcomes show.
2. A fresh copy of the package (`una.toml`, `verification.lock`, `src/`, or from edition 0.4
   `ita.una`, `ita.lock`, `src/` and the path dependencies under `deps/`) has the outcome in
   `expected/`: either it checks clean at tier 1 in canonical form and `una run` prints
   `expected/output.txt` byte for byte, or `una check` reports exactly the lines of
   `expected/diagnostics.txt`, each `error <code> at <file>:<line>:<col>: <message>`, followed
   by `  counterexample: <name> = <value>, ...` when the diagnostic has one.
   Each `expected/commands/*.txt` is a further command, `$ una <args>` on its first line, and
   what it prints on stdout in the package, byte for byte.
3. Each `try/N` holds files that replace the package's, and its own `expected/`, checked in the
   same way on a fresh copy. The page's "Try it" list has one item per `try/N`.

4. Each translation `translations/<locale>/NN-chapter[/MM-page]/README.md`, for a locale of
   LOCALES, translates an English README of the same path. Its front matter keeps the English
   page's `learn`, `editions` and `codes`, gives the translated `title`, and adds `source`, the
   SHA-256 of the English README it translates, and `status`, `draft` or `approved`. It has the
   English README's headings, the same number of them, with as many numbered items under each;
   its code (inline spans and fenced blocks, comments included) and its links (link targets,
   reference definitions and every URL, autolinks and bare ones included) are the English
   README's, the same multiset; and so are its HTML tags outside code. An `approved` translation whose `source` is not the
   English README's digest fails: it was approved for a text that has changed. A `draft` one
   is reported as out of date, and the website shows the English page for both.

5. Each entry `patterns/<group>/<slug>/` (scripts/patterns.py, PATTERNS.md) has a page with
   `pattern: 1` and its seven parts, a `program/` package that checks clean, runs and passes its
   examples, and `refused/N` overlays that `una check` refuses as their expected/ says, all
   checked as in step 2; every fenced block of the page is an include. The one exception is a
   served entry (scripts/served.py): its program has one `serve` section and one serve grant on
   127.0.0.1, and instead of `una run .` it is built with `una build .`, started by the check with
   no argument, and called by its `client.py`, which gets only the URL, under a hard time limit
   that kills both process groups. A driven entry (a `drive` section, no `run entry`) runs as
   `una run . --virtual-time --stop-after-iterations 5` under a hard time limit that kills its
   process group; a program that grants `http` is never run, and shows `una check` and `una test .`.

With UNA_NEUTRALITY_PATTERN set in the environment, an extended regular expression (grep -E),
no tracked text file, English or translated, may match it; the pattern is never stored or
printed. The una release gate runs its own check, with the same dialect. With `--require-neutrality`, as the una
release gate runs it, an unset or empty pattern is a failure; without it, the check is skipped
and the report says so.

`una` always runs with a minimal environment (`una_env`: PATH, a HOME and TMPDIR of its own, a
fixed locale, no colors, nothing else), on a package with exactly one manifest, a una.toml that
stays within MANIFEST_TABLES and GRANT or an ita.una that stays within ITA_SECTIONS and
ITA_GRANT (`ita_manifest`), with the commands of COMMAND only. No symbolic link in a page or
package is copied or followed; each is a failure, and so is a tracked one anywhere. una.toml is
read with tomllib, or on a Python before 3.11 with the stricter `plain_toml`.

Then every commit's author and committer must be GitHub noreply addresses, and with
`--archives DIR`, every archive of `scripts/archive.py` must unpack to its page's or chapter's
files, each package byte for byte the copy the check runs, and pass step 2 as unpacked.

Usage:
  check.py --una PATH [--una-version-from-binary] [--archives DIR] [--require-neutrality]
  check.py --fill
  check.py --self-test

`--fill` rewrites the body of every include block of the template 2 pages, English and
translated, and of the entries of patterns/, from the packages, and needs no `una`.

`una.lock` names the release the examples are checked against, and the edition that the entries
of patterns/ are written in; `--una-version-from-binary`
checks against the given binary's version instead, as the una release gate does for a release
candidate. Standard library only. Exit code 0 on PASS, 1 on any failure, 2 on a usage error.
"""

import sys

# The scripts import each other; nothing they run writes bytecode into the repository.
sys.dont_write_bytecode = True

import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import signal  # noqa: E402
import subprocess  # noqa: E402
import tarfile  # noqa: E402
import tempfile  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CHAPTER = re.compile(r"^(\d\d)-[a-z0-9]+(?:-[a-z0-9]+)*$")
PAGE = CHAPTER
PACKAGE_FILES = ("README.md", "una.toml", "verification.lock", "ita.una", "ita.lock")
# The manifest of a package and its lock: una.toml and verification.lock in editions 0.1 to
# 0.3, ita.una and ita.lock from edition 0.4 (spec/30 §2), whose path dependencies are packages
# under deps/ (spec/30 §12). A package has exactly one manifest.
MANIFESTS = {"una.toml": "verification.lock", "ita.una": "ita.lock"}
PARTS = ["## The program", "## What you should see", "## Try it", "## See also"]
OPTIONAL_PARTS = ["## Notes"]
DIAGNOSTIC = re.compile(r"^error (U\d{4}) at ([^:]+):(\d+):(\d+): (.+)$")
COUNTEREXAMPLE = re.compile(r"^  counterexample: .+$")
LOCALES = ("pt-br", "es")
STATUSES = ("draft", "approved")
FENCE = re.compile(r"^```[^\n]*\n.*?^```$", re.MULTILINE | re.DOTALL)
SPAN = re.compile(r"`[^`\n]+`")
LINK = re.compile(r"\]\(([^)\s]+)\)")
URL = re.compile(r"https?://[^\s)>\]]+")
REFERENCE = re.compile(r"^ {0,3}\[[^\]]+\]:\s*(\S+)", re.MULTILINE)
TAG = re.compile(r"<[A-Za-z/][^>\n]*>?")
CAPTION = re.compile(r'\scaption=("[^"]*"|\S+)')
NOREPLY = re.compile(r"^(\d+\+)?[A-Za-z0-9-]+@users\.noreply\.github\.com$")


class Failures:
    """The failures found, each with where it is."""

    def __init__(self):
        self.items = []

    def add(self, where, what):
        self.items.append(f"{where}: {what}")


def chapters(root):
    """The chapter directories, in order."""
    return sorted(
        name
        for name in os.listdir(root)
        if CHAPTER.match(name) and os.path.isdir(os.path.join(root, name))
    )


def pages(root):
    """The page directories, as (chapter, page), in order."""
    out = []
    for chapter in chapters(root):
        for page in sorted(os.listdir(os.path.join(root, chapter))):
            if PAGE.match(page) and os.path.isdir(os.path.join(root, chapter, page)):
                out.append((chapter, page))
    return out


# A list whose first item is quoted holds quoted items only, each without a quote, and they may
# hold commas: `["checked, and the escape budget", "Maps"]`. The site reads lists the same way.
QUOTED_LIST = re.compile(r'^"[^"]*"(?:\s*,\s*"[^"]*")*$')


def front_matter(text):
    """The front matter of `text` as a dict of strings and lists, and the rest of the text.
    A list is `[a, b]`, or, when its first item is quoted, quoted items only (QUOTED_LIST);
    a quoted list that is not that does not parse."""
    if not text.startswith("---\n"):
        return None, text
    end = text.find("\n---\n", 4)
    if end < 0:
        return None, text
    fields = {}
    for line in text[4:end].splitlines():
        key, sep, value = line.partition(":")
        if not sep:
            return None, text
        value = value.strip()
        if value.startswith("[") and value.endswith("]"):
            inner = value[1:-1].strip()
            if inner.startswith('"'):
                if not QUOTED_LIST.match(inner):
                    return None, text
                items = re.findall(r'"([^"]*)"', inner)
            else:
                items = [v.strip().strip('"') for v in inner.split(",") if v.strip()]
            fields[key.strip()] = items
        else:
            fields[key.strip()] = value.strip('"')
    return fields, text[end + 5 :]


def package_files(directory):
    """The files of the package in `directory`, relative to it, in order: the README, the
    manifest, the lock, every file under `src/`, then every file under `deps/`, the path
    dependencies of edition 0.4. A symbolic link is never followed: a linked `src/`, `deps/` or
    directory under them is not entered (`symlinks` reports it)."""
    out = [name for name in PACKAGE_FILES if os.path.isfile(os.path.join(directory, name))]
    for top in ("src", "deps"):
        tree = os.path.join(directory, top)
        if os.path.islink(tree):
            continue
        for base, dirs, files in os.walk(tree):
            dirs.sort()
            for name in sorted(files):
                out.append(os.path.relpath(os.path.join(base, name), directory))
    return out


def manifest_name(directory):
    """The manifest of the package in `directory`, `una.toml` or `ita.una`, as (name, None), or
    (None, why) when it has both or neither."""
    found = [name for name in MANIFESTS if os.path.isfile(os.path.join(directory, name))]
    if len(found) == 1:
        return found[0], None
    which = "both una.toml and ita.una" if found else "neither una.toml nor ita.una"
    return None, (f"{which}; a package has exactly one manifest: una.toml (with verification.lock) "
                  "in editions 0.1 to 0.3, or ita.una (with ita.lock) from edition 0.4")


def copy_package(directory, to, overlay=None):
    """Copies the package in `directory` to `to`, then the files of `overlay` over it. A
    symbolic link is never copied or followed; `symlinks` reports it as a failure."""
    for name in package_files(directory):
        if name == "README.md" or os.path.islink(os.path.join(directory, name)):
            continue
        os.makedirs(os.path.dirname(os.path.join(to, name)) or to, exist_ok=True)
        shutil.copyfile(os.path.join(directory, name), os.path.join(to, name), follow_symlinks=False)
    if overlay:
        for base, dirs, files in os.walk(overlay):
            dirs[:] = sorted(d for d in dirs if not (base == overlay and d == "expected"))
            for name in sorted(files):
                source = os.path.join(base, name)
                if os.path.islink(source):
                    continue
                target = os.path.join(to, os.path.relpath(source, overlay))
                os.makedirs(os.path.dirname(target), exist_ok=True)
                shutil.copyfile(source, target, follow_symlinks=False)


def symlinks(directory, where, failures):
    """Every symbolic link under `directory`, file or directory, is a failure: una-by-example
    holds none, and the website refuses them too."""
    if os.path.islink(directory):
        failures.add(where, "a symbolic link; una-by-example holds none")
        return
    for base, dirs, files in os.walk(directory):
        dirs.sort()
        for name in sorted(dirs + files):
            if os.path.islink(os.path.join(base, name)):
                relative = os.path.relpath(os.path.join(base, name), directory).replace(os.sep, "/")
                failures.add(f"{where}/{relative}", "a symbolic link; una-by-example holds none")


# The home directory `una` runs with: a directory of its own, never the user's.
HOME = None


def una_home():
    global HOME
    if HOME is None:
        import atexit

        HOME = tempfile.mkdtemp(prefix="una-by-example-home-")
        atexit.register(shutil.rmtree, HOME, True)
    return HOME


def una_env():
    """The environment of one `una` run: PATH (to find Z3 and a C toolchain), a fresh HOME and
    TMPDIR of its own, which no other run sees, a fixed locale and no colors. Nothing else of
    the caller's environment reaches it, UNA_NEUTRALITY_PATTERN and every other variable
    included."""
    home = tempfile.mkdtemp(prefix="home-", dir=una_home())
    return {"PATH": os.environ.get("PATH", os.defpath), "HOME": home, "TMPDIR": home,
            "LANG": "C.UTF-8", "NO_COLOR": "1"}


def run(una, args, cwd):
    """Runs `una` with `args` in `cwd`, in the environment of `una_env`."""
    return subprocess.run(
        [una, *args], cwd=cwd, capture_output=True, stdin=subprocess.DEVNULL, env=una_env(), check=False
    )


def run_bounded(una, args, cwd, seconds):
    """As `run`, in a process group of its own, under a hard limit of `seconds`: past it the whole
    group (`una` and the solver children it started) is killed, and the result is None."""
    process = subprocess.Popen([una, *args], cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               stdin=subprocess.DEVNULL, env=una_env(), start_new_session=True)
    try:
        stdout, stderr = process.communicate(timeout=seconds)
    except subprocess.TimeoutExpired:
        # The leader is not reaped yet, so its group id is still this run's.
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
        process.communicate()
        return None
    return subprocess.CompletedProcess(process.args, process.returncode, stdout, stderr)


# What a package's una.toml may hold: these tables, and in [run] only `entry` and `grants`,
# with these grants. No env, no network, no files outside the package's src/.
MANIFEST_TABLES = {"package", "run", "escape_budget", "labels", "trusted", "boundaries", "contracts"}
PACKAGE_KEYS = {"name", "version", "edition", "profile"}
RUN_KEYS = {"entry", "grants", "max_memory"}
GRANT = re.compile(r"^(console|clock|files:src(/[A-Za-z0-9_-]+)*:(read|write|read,write))$")
# The commands an `expected/commands/*.txt` may run, all in the package and nowhere else. `ita
# lock`, with or without `--check`, writes or checks the ita.lock of an edition 0.4 package
# (spec/30 §4 rule 4), `.` by default; it never widens a ceiling, which takes
# `--accept-authority`. `migrate`, with or without `--dry-run`, moves a package of una.toml to
# ita.una and ita.lock of edition 0.4 (spec/30 §8), in the fresh copy the command runs in.
COMMAND = re.compile(
    r"^(--json )?(check|test|run|build|report|obligations) \.$|^fmt --check \.$|^fix --dry-run \.$"
    r"|^(--json )?explain U\d{4}$|^(--json )?(trace|contract) [A-Za-z0-9_.]+$"
    r"|^(--json )?ita lock( --check)?( \.)?$"
    r"|^(--json )?migrate( --dry-run)?( \.)?$"
)

# What a package's ita.una may hold (spec/30 §2), as its una.toml may hold MANIFEST_TABLES: a
# head with `version`, `edition` and `profile app|systems` only (a `version` may also be a bare
# number, which una refuses with U7008, so a page can show that mistake), then these sections.
# `needs` holds path dependencies under deps/ only, each with `as`, `may` and `accept name`; `run`
# holds `entry`, `max_memory` (ITA_MEMORY) and `grants`, with the grants of ITA_GRANT and no limit
# lines, or an `http` grant of ITA_HTTP_GRANT with the limit lines of ITA_LIMIT (`ita_manifest`). A
# package with an `http` grant is never run (`http_granted`). The other sections are una's to
# check. The ita.una of a dependency under deps/ holds its head only.
ITA_SECTIONS = ("needs", "labels", "trusted", "escapes", "boundaries", "contracts", "run")
ITA_NAME = r"[a-z][a-z0-9_]*"
ITA_VERSION = r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(\.(0|[1-9][0-9]*))?(-[0-9A-Za-z]+(\.[0-9A-Za-z]+)*)?"
ITA_HEAD = re.compile(rf"^ita {ITA_NAME}(/{ITA_NAME})?$")
ITA_HEAD_LINE = re.compile(rf"^(version ({ITA_VERSION}|[0-9]+)|edition {ITA_VERSION}|profile (app|systems))$")
# The memory budget of `run max_memory` and `[run] max_memory`, in MiB (spec/30 §2 rule 5,
# spec/13 §7, ADR 0109 rule 4).
MEMORY_MIB = (1, 4096)
ITA_MEMORY = re.compile(r"^max_memory (?P<mib>[1-9][0-9]{0,3})$")
PROFILES = ("app", "systems")
# An `http` grant (spec/24 §2, spec/30 §2): an origin on a host under a top-level domain reserved
# for examples by RFC 2606 (`.example`, `.invalid`, `.test`), which never resolves, and at least
# one method, none twice. Under it, only the limit lines of spec/27 §9 rule 1: a rate, `at once`
# and `waiting`, each kind at most once, each count from 1 to 2^31 - 1. The check never runs a
# package with such a grant: it is shown with `una check` and `una test` only, where the test
# installs a handler of `Http` (spec/08 §2 rule 1: a test never uses a host capability).
ITA_HTTP_GRANT = re.compile(
    r'^http "https?://([a-z0-9]([a-z0-9-]*[a-z0-9])?\.)+(example|invalid|test)(:[1-9][0-9]{0,4})?"'
    r" (?P<methods>(get|post|put|delete)(, (get|post|put|delete))*)$"
)
ITA_LIMIT = re.compile(
    r"^(at most (?P<rate>[1-9][0-9]{0,9}) per (second|minute|hour)"
    r"|at most (?P<once>[1-9][0-9]{0,9}) at once"
    r"|waiting at most (?P<waiting>[1-9][0-9]{0,9}))$"
)
LIMIT_COUNT = (1, 2 ** 31 - 1)
# A driven program (spec/26 §2, spec/30 §2 rule 5), for the program of an entry of patterns/ and
# the overlays over it, and nowhere else: one `drive` section with `module <name>`, `ticks` and an
# optional `budget`, each in milliseconds from 1 to 86,400,000, beside no `run entry`. It runs as
# `una run . --virtual-time --stop-after-iterations DRIVE_ITERATIONS`, which ends and prints the
# same on every run, under the hard limit DRIVE_SECONDS that kills its process group.
ITA_DRIVE_LINE = re.compile(rf"^(?P<key>module|ticks|budget) (?P<value>{ITA_NAME}(\.{ITA_NAME})*|0|[1-9][0-9]{{0,8}})$")
DRIVE_MS = (1, 86_400_000)
DRIVE_ITERATIONS = 5
DRIVE_SECONDS = 60
DRIVE_RUN = ["run", ".", "--virtual-time", "--stop-after-iterations", str(DRIVE_ITERATIONS)]
ITA_NEED = re.compile(rf'^{ITA_NAME}( as {ITA_NAME})? from path "deps/(?P<dir>{ITA_NAME})"$')
ITA_CAP = rf"({ITA_NAME}\.)*[A-Z][A-Za-z0-9]*\[{ITA_NAME}(, {ITA_NAME})*\]"
ITA_NEED_LINE = re.compile(rf"^(may {ITA_CAP}(, {ITA_CAP})*|accept name)$")
ITA_RUN_LINE = re.compile(rf"^(entry {ITA_NAME}(\.{ITA_NAME})*|grants)$")
ITA_GRANT = re.compile(r'^(console|clock|files "src(/[A-Za-z0-9_-]+)*/?" (read|write|read, write))$')
# The one exception, for the program of an entry of patterns/ that serves (una-by-example#155,
# scripts/served.py) and the overlays over it, and nowhere else: one `serve` section, `module
# <name>` only, beside no `entry`, and exactly one serve grant, plain HTTP on the loopback address
# 127.0.0.1 and a port from 1024 to 65535, with only the limit lines of ITA_SERVE_LIMIT (spec/31
# §2 rule 3; no `hosts`, `certificate`, `key` or `tls12`). Every other address, `0.0.0.0`, `[::]`,
# `[::1]` and a host name included, and every other network grant, is refused as before.
ITA_SERVE_GRANT = re.compile(r'^serve "http://127\.0\.0\.1:(?P<port>[1-9][0-9]{3,4})"$')
SERVE_PORTS = (1024, 65535)
ITA_SERVE_LIMIT = re.compile(
    r"^(at most [1-9][0-9]* (at once|per (second|minute|hour))"
    r"|(waiting|connections|requests|headers) at most (0|[1-9][0-9]*)"
    r"|peer (at most [1-9][0-9]*|none)"
    r"|(line|header|body) at most (0|[1-9][0-9]*) KiB"
    r"|(buffers|replies|delivered) at most [1-9][0-9]* MiB"
    r"|(peer_buffers|peer_replies) (at most [1-9][0-9]* MiB|none)"
    r"|(idle|read|write|answer) within [1-9][0-9]* (second|seconds))$"
)
ITA_SERVE_LINE = re.compile(rf"^module {ITA_NAME}$")


TOML_KEY = re.compile(r'[A-Za-z0-9_-]+|"[^"\\\n]*"')
TOML_STRING = re.compile(r'"([^"\\\n]*)"')


def plain_toml(text):
    """A strict reading of the TOML a una-by-example manifest uses, for a Python without
    tomllib (before 3.11): `[table]` headers, and `key = value` lines whose value is a string
    without escapes, an integer, true or false, or a one-line array of such strings; comments
    and blank lines. Only spaces and tabs separate tokens; a control character other than the
    tab (a carriage return and DEL included) anywhere, and a character outside ASCII anywhere
    but inside a string or a comment, raise ValueError, and so does anything else outside
    that subset, so the manifest fails: the reading is never looser than tomllib's."""
    bad = re.search(r"[\x00-\x08\x0a-\x1f\x7f]", text.replace("\n", " "))
    if bad:
        raise ValueError(f"the control character U+{ord(bad.group(0)):04X}")
    document, table = {}, None
    for number, raw in enumerate(text.split("\n"), start=1):
        line = raw.strip(" \t")
        code = re.sub(r'"[^"\\\n]*"', '""', line).split("#", 1)[0]
        if not code.isascii():
            raise ValueError(f"line {number}: a character outside ASCII outside a string or a comment")
        if not line or line.startswith("#"):
            continue
        header = re.fullmatch(r"\[([A-Za-z0-9_-]+)\]", line)
        if header:
            if header.group(1) in document:
                raise ValueError(f"line {number}: [{header.group(1)}] twice")
            table = document[header.group(1)] = {}
            continue
        key = TOML_KEY.match(line)
        if not key or table is None:
            raise ValueError(f"line {number}: not a key in a table")
        rest = line[key.end():].lstrip(" \t")
        if not rest.startswith("="):
            raise ValueError(f"line {number}: no `=` after the key")
        rest = rest[1:].strip(" \t")
        name = key.group(0)[1:-1] if key.group(0).startswith('"') else key.group(0)
        if rest.startswith("["):
            items, rest = [], rest[1:].strip(" \t")
            while not rest.startswith("]"):
                found = TOML_STRING.match(rest)
                if not found:
                    raise ValueError(f"line {number}: an array holds strings only")
                items.append(found.group(1))
                rest = rest[found.end():].strip(" \t")
                if rest.startswith(","):
                    rest = rest[1:].strip(" \t")
                elif not rest.startswith("]"):
                    raise ValueError(f"line {number}: an array's items are separated by commas")
            value, rest = items, rest[1:].strip(" \t")
        elif TOML_STRING.match(rest):
            found = TOML_STRING.match(rest)
            value, rest = found.group(1), rest[found.end():].strip(" \t")
        else:
            found = re.match(r"(-?(?:0|[1-9][0-9]*)|true|false)\b", rest)
            if not found:
                raise ValueError(f"line {number}: a value is a string, a whole number, true, false or an array of strings")
            value = int(found.group(1)) if found.group(1) not in ("true", "false") else found.group(1) == "true"
            rest = rest[found.end():].strip(" \t")
        if rest and not rest.startswith("#"):
            raise ValueError(f"line {number}: text after the value")
        if name in table:
            raise ValueError(f"line {number}: `{name}` twice")
        table[name] = value
    return document


def ita_lines(text):
    """The lines of an ita.una, as (number, depth, words): comments, blank lines and the
    indentation removed, every run of spaces as one and a comma followed by one space. Raises
    ValueError for what the lexer of spec/30 §1 refuses or a una-by-example manifest never
    holds: a tab or another control character, a character outside ASCII outside a comment, a
    text with an escape, `{` or `}`, and an indentation that is not two spaces per level."""
    bad = re.search(r"[\x00-\x09\x0b-\x1f\x7f]", text)
    if bad:
        raise ValueError(f"the control character U+{ord(bad.group(0)):04X}")
    out = []
    for number, raw in enumerate(text.split("\n"), start=1):
        code = re.sub(r'"[^"\\\n]*"', lambda m: m.group(0).replace("--", "\0"), raw).split("--", 1)[0].replace("\0", "--")
        if not code.isascii():
            raise ValueError(f"line {number}: a character outside ASCII outside a comment")
        if re.search(r'[\\{}]', code) or code.count('"') % 2:
            raise ValueError(f"line {number}: a text is plain, without an escape, `{{` or `}}`")
        if not code.strip():
            continue
        indent = len(code) - len(code.lstrip(" "))
        if indent % 2:
            raise ValueError(f"line {number}: indentation is two spaces per level")
        words = re.sub(r"\s*,\s*", ", ", " ".join(code.split()))
        out.append((number, indent // 2, words))
    return out


def serve_port(words):
    """The port of a served entry's grant, as `ita_lines` gives its line, or None when the line is
    not one (ITA_SERVE_GRANT, SERVE_PORTS)."""
    found = ITA_SERVE_GRANT.match(words)
    if not found or not SERVE_PORTS[0] <= int(found.group("port")) <= SERVE_PORTS[1]:
        return None
    return int(found.group("port"))


def http_grant(words):
    """Whether a line of `run grants`, as `ita_lines` gives it, is an `http` grant of
    ITA_HTTP_GRANT, with a port, if any, up to 65535 and no method twice."""
    found = ITA_HTTP_GRANT.match(words)
    if not found:
        return False
    port = re.search(r":([0-9]+)\"", words)
    methods = found.group("methods").split(", ")
    return (port is None or int(port.group(1)) <= 65535) and len(set(methods)) == len(methods)


def http_granted(package):
    """Whether the ita.una of the package at `package` grants `http` in `run grants`: such a
    package is never run (`outcome`, `commands`). A manifest that cannot be read counts as one."""
    path = os.path.join(package, "ita.una")
    if not os.path.lexists(path):
        return False
    try:
        lines = ita_lines(read(path))
    except (OSError, ValueError, UnicodeDecodeError):
        return True
    section, grants = None, False
    for _, depth, words in lines:
        if depth == 0:
            section, grants = words, False
        elif section == "run" and depth == 1:
            grants = words == "grants"
        elif section == "run" and depth == 2 and grants and re.match(r"^http\b", words):
            return True
    return False


def ita_manifest(package, where, failures, dependency=False, served=False, driven=False):
    """Whether the ita.una of the copy at `package` is within ITA_SECTIONS and ITA_GRANT, and
    each path dependency it needs is a package `deps/<name>/` whose ita.una holds its head only.
    Every directory under deps/ is such a package, with ita.una and src/. With `served`, a served
    entry of patterns/ (scripts/served.py), it must also hold exactly one `serve` section and one
    loopback serve grant with its limit lines, and no `entry` (ITA_SERVE_GRANT), and no `http`
    grant. With `driven`, a driven entry of patterns/, it must also hold exactly one `drive`
    section with `module` and `ticks`, and no `entry` (ITA_DRIVE_LINE)."""
    name = "ita.una" if not dependency else f"{dependency}/ita.una"
    try:
        lines = ita_lines(read(os.path.join(package, "ita.una")))
    except (OSError, ValueError, UnicodeDecodeError) as error:
        failures.add(where, f"{name} cannot be read: {error}")
        return False
    good, seen, needed, grants = True, set(), [], False
    served = served and not dependency
    driven = driven and not dependency and not served
    serving, serve_grants, modules = False, 0, 0
    # The limit kinds given under the current `http` grant, or None under any other line.
    limits = None
    drive_keys, head_keys, entry_line = set(), set(), None

    def refuse(number, why):
        nonlocal good
        failures.add(where, f"{name}:{number}: {why}")
        good = False

    if not lines or lines[0][1] != 0 or not ITA_HEAD.match(lines[0][2]):
        refuse(lines[0][0] if lines else 1, "an ita.una starts with its head, `ita <name>`")
        return False
    allowed = () if dependency else ITA_SECTIONS + (("serve",) if served else ()) + (("drive",) if driven else ())
    section = "ita"
    for number, depth, words in lines[1:]:
        if depth == 0:
            if words not in allowed or words in seen:
                refuse(number, f"no section `{words}` in una-by-example, or twice; the sections are {list(allowed)}"
                       + (" (a dependency's ita.una holds its head only)" if dependency else ""))
                section = None
                continue
            section, grants, limits = words, False, None
            seen.add(words)
            continue
        if section is None:
            continue
        if section == "ita":
            key = words.split(" ", 1)[0]
            if depth != 1 or not ITA_HEAD_LINE.match(words):
                refuse(number, "the head holds only `version`, `edition` and `profile app|systems`")
            elif key in head_keys:
                refuse(number, f"the head holds `{key}` once")
            else:
                head_keys.add(key)
        elif section == "needs":
            if depth == 1:
                need = ITA_NEED.match(words)
                if not need:
                    refuse(number, 'a need is a path dependency under deps/: `<name> [as <local>] from path "deps/<dir>"`')
                else:
                    needed.append((number, need.group("dir")))
            elif depth != 2 or not ITA_NEED_LINE.match(words):
                refuse(number, "under a need, only `may <Capability>[<ops>]` and `accept name`")
        elif section == "serve":
            if depth != 1 or not ITA_SERVE_LINE.match(words):
                refuse(number, "the serve section holds only `module <name>`")
            else:
                modules += 1
        elif section == "drive":
            line = ITA_DRIVE_LINE.match(words)
            key = line.group("key") if line else None
            if depth != 1 or not line or (key == "module") != (not line.group("value").isdigit()) \
                    or key in drive_keys:
                refuse(number, "the drive section holds `module <name>`, `ticks <ms>` and an optional `budget <ms>`, each once")
            elif key != "module" and not DRIVE_MS[0] <= int(line.group("value")) <= DRIVE_MS[1]:
                refuse(number, f"`{key}` is a number of milliseconds from {DRIVE_MS[0]} to {DRIVE_MS[1]:,}")
            else:
                drive_keys.add(key)
        elif section == "run":
            if depth == 1:
                grants = words == "grants"
                serving, limits = False, None
                memory = ITA_MEMORY.match(words)
                if memory:
                    if not MEMORY_MIB[0] <= int(memory.group("mib")) <= MEMORY_MIB[1]:
                        refuse(number, f"`max_memory` is a number of MiB from {MEMORY_MIB[0]} to {MEMORY_MIB[1]}")
                elif not ITA_RUN_LINE.match(words):
                    refuse(number, "run holds only `entry`, `max_memory <MiB>` and `grants`")
                elif served and words.startswith("entry"):
                    refuse(number, "a served program has no `entry`: its serve section names the module that answers")
                elif words.startswith("entry"):
                    entry_line = number
            elif depth == 2 and grants and ITA_GRANT.match(words):
                serving, limits = False, None
            elif depth == 2 and grants and not served and http_grant(words):
                serving, limits = False, set()
            elif depth == 2 and grants and served and serve_port(words) is not None:
                serving, limits = True, None
                serve_grants += 1
                if serve_grants > 1:
                    refuse(number, "a served program has exactly one serve grant")
            elif depth == 3 and serving and ITA_SERVE_LIMIT.match(words):
                pass
            elif depth == 3 and limits is not None and ITA_LIMIT.match(words):
                found = ITA_LIMIT.match(words)
                kind = next(k for k in ("rate", "once", "waiting") if found.group(k))
                if kind in limits:
                    refuse(number, "a kind of limit is given at most once under a grant; two rates count as one kind")
                elif not LIMIT_COUNT[0] <= int(found.group(kind)) <= LIMIT_COUNT[1]:
                    refuse(number, f"the count of a limit is from {LIMIT_COUNT[0]} to {LIMIT_COUNT[1]}")
                limits.add(kind)
            elif served:
                refuse(number, f"the grant {words!r} is not allowed; a served program has console, clock and files \"src[/dir]\" "
                       "read|write|read, write, and one `serve \"http://127.0.0.1:<port>\"`, a port from 1024 to 65535, "
                       "with its limit lines; no other address and no other network grant")
            else:
                refuse(number, f"the grant {words!r} is not allowed; grants are console, clock, files \"src[/dir]\" read|write|read, write, "
                       "with no limit lines, and http \"<scheme>://<host>.example|.invalid|.test[:<port>]\" <methods>, with only "
                       "the limit lines `at most <n> per second|minute|hour`, `at most <n> at once` and `waiting at most <n>`")
    if driven:
        if drive_keys & {"module", "ticks"} != {"module", "ticks"}:
            refuse(lines[-1][0], "a driven program has one drive section with `module` and `ticks`")
        if entry_line is not None:
            refuse(entry_line, "a driven program has no `run entry`: its drive section names the module the host drives")
    if dependency:
        return good
    if served and (modules != 1 or serve_grants != 1):
        refuse(lines[-1][0], f"a served program has one serve section with one `module` and one serve grant; "
               f"it has {modules} module line(s) and {serve_grants} serve grant(s)")
    for number, directory in needed:
        if not os.path.isfile(os.path.join(package, "deps", directory, "ita.una")):
            refuse(number, f"deps/{directory} is not a package of the page: it has no ita.una")
    deps = os.path.join(package, "deps")
    for entry in sorted(os.listdir(deps)) if os.path.isdir(deps) else []:
        inner = os.path.join(deps, entry)
        if not re.fullmatch(ITA_NAME, entry) or not os.path.isdir(inner) or not os.path.isdir(os.path.join(inner, "src")) \
                or not os.path.isfile(os.path.join(inner, "ita.una")):
            failures.add(where, f"deps/{entry}: deps/ holds path dependencies only, each a directory <name>/ with ita.una and src/")
            good = False
            continue
        good = ita_manifest(inner, where, failures, dependency=f"deps/{entry}") and good
    return good


def manifest(package, where, failures, served=False, driven=False):
    """Whether the copy at `package` has exactly one manifest, and it is allowed: a una.toml
    within MANIFEST_TABLES and GRANT, read with tomllib, or where Python has none, with the
    stricter `plain_toml`; or an ita.una within ITA_SECTIONS and ITA_GRANT (`ita_manifest`). The
    lock and the files of the other edition's layout are refused beside it. With `served`, the
    package belongs to a served entry of patterns/: its manifest is an ita.una that serves. With
    `driven`, the package belongs to a driven entry of patterns/: its manifest is an ita.una with
    a `drive` section."""
    found, why = manifest_name(package)
    if found is None:
        failures.add(where, why)
        return False
    others = [name for name in ("una.toml", "verification.lock", "ita.una", "ita.lock", "deps")
              if os.path.lexists(os.path.join(package, name)) and name not in (found, MANIFESTS[found])
              and not (found == "ita.una" and name == "deps")]
    if others:
        failures.add(where, f"{found} is the manifest, so the package holds no {' or '.join(others)}")
        return False
    if found == "ita.una":
        return ita_manifest(package, where, failures, served=served, driven=driven)
    if served or driven:
        failures.add(where, f"a {'served' if served else 'driven'} program's manifest is ita.una")
        return False
    path = os.path.join(package, "una.toml")
    try:
        with open(path, "rb") as handle:
            data = handle.read()
        try:
            import tomllib

            document = tomllib.loads(data.decode("utf-8"))
        except ImportError:
            document = plain_toml(data.decode("utf-8"))
    except (OSError, ValueError) as error:
        failures.add(where, f"una.toml cannot be read: {error}")
        return False
    good = True
    for table, value in document.items():
        if table not in MANIFEST_TABLES:
            failures.add(where, f"una.toml: no [{table}] in una-by-example; the tables are {sorted(MANIFEST_TABLES)}")
            good = False
        elif not isinstance(value, dict):
            failures.add(where, f"una.toml: `{table}` is a table, [{table}]")
            good = False
    if not good:
        return False
    for key in document.get("package", {}):
        if key not in PACKAGE_KEYS:
            failures.add(where, f"una.toml: [package] holds only {sorted(PACKAGE_KEYS)}, not `{key}`")
            good = False
    if "profile" in document.get("package", {}) and document["package"]["profile"] not in PROFILES:
        failures.add(where, f"una.toml: [package] profile is one of {list(PROFILES)}")
        good = False
    section = document.get("run", {})
    for key in section:
        if key not in RUN_KEYS:
            failures.add(where, f"una.toml: [run] holds only `entry`, `grants` and `max_memory`, not `{key}`")
            good = False
    budget = section.get("max_memory", MEMORY_MIB[0])
    if type(budget) is not int or not MEMORY_MIB[0] <= budget <= MEMORY_MIB[1]:
        failures.add(where, f"una.toml: [run] max_memory is a whole number of MiB from {MEMORY_MIB[0]} to {MEMORY_MIB[1]}")
        good = False
    grants = section.get("grants", [])
    if not isinstance(grants, list):
        failures.add(where, "una.toml: [run] grants is a list of strings")
        return False
    for grant in grants:
        if not isinstance(grant, str) or not GRANT.fullmatch(grant) or ".." in grant:
            failures.add(where, f"una.toml: the grant {grant!r} is not allowed; grants are console, clock and files:src[/dir]:read|write|read,write")
            good = False
    return good


def diagnostics_of(una, package):
    """The lines `una check` reports for `package`, in the form of `expected/diagnostics.txt`."""
    result = run(una, ["--json", "check", "."], package)
    try:
        document = json.loads(result.stdout)
    except ValueError:
        return None, result
    lines = []
    for d in document.get("diagnostics", []):
        start = d["primary"]["start"]
        file = d["primary"]["file"]
        lines.append(f"{d['severity']} {d['code']} at {file}:{start['line']}:{start['col']}: {d['message']}")
        bindings = (d.get("counterexample") or {}).get("bindings") or []
        if bindings:
            shown = ", ".join(f"{b['name']} = {json.dumps(b['value'])}" for b in bindings)
            lines.append(f"  counterexample: {shown}")
    return lines, result


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


# `una report` names the host in several lines (spec/13 §6, spec/16 §1): `native:` gives the
# target, and `solver build:`, `runtime sha256:` and `linker:` differ between the targets of una
# 0.4.0, `aarch64-apple-darwin` and `aarch64-unknown-linux-gnu`. A report is compared as printed,
# like every command, and the book's reports are those of `aarch64-apple-darwin`: on another host
# their check fails.


def has_commands(expected):
    """Whether `expected/commands/` holds a command file."""
    directory = os.path.join(expected, "commands")
    return os.path.isdir(directory) and any(name.endswith(".txt") for name in os.listdir(directory))


def outcome(una, package, expected, where, failures, served=False, driven=False):
    """Checks the package at `package` against the outcome in `expected`; returns its codes. An
    empty diagnostics.txt states that the package checks clean and is not run, which only a
    command file that shows what running it does may stand in for. `served`, `driven`: as
    `manifest`; a driven program runs as DRIVE_RUN, under DRIVE_SECONDS. A package with an `http`
    grant (`http_granted`) is never run: its expected/ holds no output.txt."""
    output = os.path.join(expected, "output.txt")
    listed = os.path.join(expected, "diagnostics.txt")
    if os.path.isfile(output) == os.path.isfile(listed):
        failures.add(where, "expected/ must hold exactly one of output.txt and diagnostics.txt")
        return set()
    if not manifest(package, where, failures, served=served, driven=driven):
        return set()
    if os.path.isfile(output) and http_granted(package):
        failures.add(where, "a package with an `http` grant is never run, so its expected/ holds no output.txt: "
                     "it is shown with `una check` and `una test`, whose tests install a handler of `Http`")
        return set()
    lines, result = diagnostics_of(una, package)
    if lines is None:
        failures.add(where, f"`una check` printed no JSON: {result.stderr.decode(errors='replace')[:200]}")
        return set()
    if os.path.isfile(listed):
        wanted = [line for line in read(listed).splitlines() if line]
        if not wanted and not has_commands(expected):
            failures.add(where, "an empty diagnostics.txt says the package checks clean and is not run; it needs a command in expected/commands/ that shows what running it does, or an output.txt")
        for line in wanted:
            if not DIAGNOSTIC.match(line) and not COUNTEREXAMPLE.match(line):
                failures.add(where, f"diagnostics.txt: not `error <code> at <file>:<line>:<col>: <message>`: {line}")
        if lines != wanted:
            failures.add(where, "`una check` reports:\n  " + "\n  ".join(lines or ["(nothing)"]))
        return {DIAGNOSTIC.match(line).group(1) for line in wanted if DIAGNOSTIC.match(line)}
    if lines:
        failures.add(where, "expected to check clean, but `una check` reports:\n  " + "\n  ".join(lines))
        return set()
    canonical = run(una, ["fmt", "--check", "."], package)
    if canonical.returncode != 0:
        failures.add(where, "not in canonical form (`una fmt --check`)")
    if driven:
        ran = run_bounded(una, DRIVE_RUN, package, DRIVE_SECONDS)
        if ran is None:
            failures.add(where, f"`una {' '.join(DRIVE_RUN)}` did not end within {DRIVE_SECONDS} seconds and was killed")
            return set()
    else:
        ran = run(una, ["run", "."], package)
    if ran.returncode != 0:
        failures.add(where, f"`una run` exited with {ran.returncode}: {ran.stderr.decode(errors='replace')[:200]}")
    with open(output, "rb") as handle:
        printed = handle.read()
    if ran.stdout != printed:
        failures.add(where, f"`una run` prints {ran.stdout!r}, not output.txt")
    return set()


def commands(una, package, expected, where, failures, fresh=None, served=False, skip=(), driven=False):
    """Each `expected/commands/*.txt`: its first line is `$ una <args>`, with args one of
    COMMAND, and the rest is what that command prints on stdout in the package, byte for byte.
    With `fresh`, each command runs in the copy `fresh()` makes, not in `package`. With `served`
    (`manifest`), `run .` is refused: a served program never exits; so it is with `driven`, whose
    run `outcome` stops. `run .` is refused too in a package with an `http` grant, which is never
    run. The names in `skip` are checked elsewhere (scripts/served.py)."""
    directory = os.path.join(expected, "commands")
    if not os.path.isdir(directory):
        return 0
    count = 0
    for name in sorted(os.listdir(directory)):
        if name in skip:
            continue
        text = read(os.path.join(directory, name))
        first, _, printed = text.partition("\n")
        if not first.startswith("$ una "):
            failures.add(f"{where}/commands/{name}", "the first line must be `$ una <args>`")
            continue
        if not COMMAND.fullmatch(first[len("$ una "):]):
            failures.add(f"{where}/commands/{name}", f"`{first[2:]}` is not one of the commands una-by-example runs")
            continue
        runs = re.fullmatch(r"(--json )?run \.", first[len("$ una "):])
        if served and runs:
            failures.add(f"{where}/commands/{name}", "a served program is not run with `una run .`: it never exits; its client run stands for it")
            continue
        if driven and runs:
            failures.add(f"{where}/commands/{name}", "a driven program is not run with `una run .`: it never exits; expected/output.txt shows its stopped run")
            continue
        cwd = fresh() if fresh else package
        if not manifest(cwd, where, Failures(), served=served, driven=driven):
            failures.add(f"{where}/commands/{name}", f"not run: the package's {manifest_name(cwd)[0] or 'manifest'} is not allowed")
            continue
        if runs and http_granted(cwd):
            failures.add(f"{where}/commands/{name}", "a package with an `http` grant is never run: `una run .` would reach the network")
            continue
        args = first[len("$ una "):]
        ran = run(una, args.split(" "), cwd)
        if ran.stdout.decode(errors="replace") != printed:
            failures.add(f"{where}/commands/{name}", f"`{first[2:]}` prints:\n{ran.stdout.decode(errors='replace')}")
        count += 1
    return count


def template(root, chapter, page, readme, tries, codes, failures):
    """Checks the page's README against the template."""
    where = f"{chapter}/{page}/README.md"
    fields, body = front_matter(readme)
    if fields is None:
        failures.add(where, "no front matter")
        return
    for key in ("learn", "title", "editions", "codes"):
        if key not in fields:
            failures.add(where, f"the front matter has no `{key}`")
    number = f"{int(chapter[:2])}.{int(page[:2])}"
    if fields.get("learn") != number:
        failures.add(where, f"`learn` is {fields.get('learn')!r}, but its path says {number!r}")
    first = body.lstrip("\n").split("\n", 1)[0]
    if first != f"# {number} {fields.get('title', '')}":
        failures.add(where, f"the title line must be `# {number} {fields.get('title', '')}`")
    headings = [line for line in body.splitlines() if line.startswith("## ")]
    required = [h for h in headings if h not in OPTIONAL_PARTS]
    if required != PARTS:
        failures.add(where, f"the parts must be {PARTS}, in order, with `## Notes` optional; found {headings}")
    if "## Notes" in headings and headings.index("## Notes") != 2:
        failures.add(where, "`## Notes` goes after `## What you should see`")
    if "## Try it" in body:
        part = body.split("## Try it", 1)[1].split("\n## ", 1)[0]
        items = [line for line in part.splitlines() if re.match(r"^\d+\. ", line)]
        if len(items) != tries:
            failures.add(where, f"`## Try it` lists {len(items)} changes, but there are {tries} `try/N`")
    if sorted(fields.get("codes", [])) != sorted(codes):
        failures.add(where, f"`codes` is {fields.get('codes')}, but the outcomes show {sorted(codes)}")


def check_pages(root, una, failures, scratch):
    """Steps 1 to 3 for every page; returns the number of pages and of changes."""
    counted = [0, 0, 0]
    for chapter, page in pages(root):
        directory = os.path.join(root, chapter, page)
        where = f"{chapter}/{page}"
        counted[0] += 1
        symlinks(directory, where, failures)
        package = os.path.join(scratch, chapter, page, "package")
        copy_package(directory, package)
        codes = outcome(una, package, os.path.join(directory, "expected"), where, failures)
        counted[2] += commands(una, package, os.path.join(directory, "expected"), where, failures)
        try_root = os.path.join(directory, "try")
        tries = sorted(os.listdir(try_root), key=lambda n: (len(n), n)) if os.path.isdir(try_root) else []
        for index, name in enumerate(tries, start=1):
            if name != str(index):
                failures.add(where, f"try/ must hold 1, 2, ...; found {tries}")
                break
            changed = os.path.join(scratch, chapter, page, f"try-{name}")
            copy_package(directory, changed, os.path.join(try_root, name))
            codes |= outcome(una, changed, os.path.join(try_root, name, "expected"), f"{where}/try/{name}", failures)
            counted[2] += commands(una, changed, os.path.join(try_root, name, "expected"), f"{where}/try/{name}", failures)
            counted[1] += 1
        readme = os.path.join(directory, "README.md")
        if not os.path.isfile(readme):
            failures.add(where, "no README.md")
            continue
        template(root, chapter, page, read(readme), len(tries), codes, failures)
        import template2

        # The site renders these as code that no package backs: a `$$` line, indented code, a
        # fence inside a quote or a list, and invisible or control characters.
        for line, why in template2.hidden_code(template2.padded(read(readme))[1]):
            failures.add(f"{where}/README.md:{line}", why)
    for chapter in chapters(root):
        if not os.path.isfile(os.path.join(root, chapter, "README.md")):
            failures.add(chapter, "no README.md (the chapter page)")
    return counted


def skeleton(body):
    """What a translation keeps of a README's `body`: its headings, each with the number of
    numbered items under it; its code and link targets, as a sorted list (fenced blocks whole,
    then outside them: code spans, link targets, reference definitions and every URL); and its
    HTML tags outside code, as a sorted list."""
    parts = []
    for line in body.splitlines():
        if line.startswith("#"):
            parts.append([line.split(" ", 1)[0], 0])
        elif re.match(r"^\d+\. ", line) and parts:
            parts[-1][1] += 1
    # A fence's caption= is prose, which a translation translates; the rest of the fence is kept.
    fences = []
    for fence in FENCE.findall(body):
        opener, newline, rest = fence.partition("\n")
        fences.append(CAPTION.sub(" caption=", opener, count=1) + newline + rest)
    rest = FENCE.sub("", body)
    spans = SPAN.findall(rest)
    kept = sorted(fences + spans + LINK.findall(rest) + REFERENCE.findall(rest) + URL.findall(rest))
    tags = sorted(TAG.findall(SPAN.sub("", rest)))
    return [tuple(p) for p in parts], kept, tags


def check_translations(root, failures):
    """Step 4: every translation against its English README. Returns the number of
    translations, of approved ones, and the drafts whose English README has changed."""
    import hashlib

    counted = [0, 0]
    stale = []
    base = os.path.join(root, "translations")
    if not os.path.isdir(base):
        return counted, stale
    for directory, dirs, files in os.walk(base):
        dirs.sort()
        relative = os.path.relpath(directory, base)
        parts = [] if relative == "." else relative.split(os.sep)
        for name in sorted(files):
            where = "/".join(["translations", *parts, name])
            if name != "README.md" or not 2 <= len(parts) <= 3:
                failures.add(where, "a translation is `translations/<locale>/NN-chapter[/MM-page]/README.md`")
                continue
            locale, *path = parts
            if locale not in LOCALES:
                failures.add(where, f"no locale {locale!r}; the locales are {list(LOCALES)}")
                continue
            english = os.path.join(root, *path, "README.md")
            if not (CHAPTER.match(path[0]) and (len(path) == 1 or PAGE.match(path[1]))) or not os.path.isfile(english):
                failures.add(where, f"translates {'/'.join(path)}/README.md, which does not exist")
                continue
            counted[0] += 1
            text = read(os.path.join(directory, name))
            fields, body = front_matter(text)
            if fields is None:
                failures.add(where, "no front matter")
                continue
            english_text = read(english)
            english_fields, english_body = front_matter(english_text)
            if english_fields is None:
                english_fields, english_body = {}, english_text
            for key in ("learn", "editions", "codes"):
                if fields.get(key) != english_fields.get(key):
                    failures.add(where, f"`{key}` is {fields.get(key)!r}, but the English page's is {english_fields.get(key)!r}")
            if len(path) == 2:
                number = english_fields.get("learn", "")
                first = body.lstrip("\n").split("\n", 1)[0]
                if not fields.get("title") or first != f"# {number} {fields.get('title')}":
                    failures.add(where, f"the title line must be `# {number} <title>`, with the translated `title`")
            status = fields.get("status")
            if status not in STATUSES:
                failures.add(where, f"`status` is {status!r}, not one of {list(STATUSES)}")
            digest = hashlib.sha256(english_text.encode("utf-8")).hexdigest()
            if fields.get("source") != digest:
                if status == "approved":
                    failures.add(where, f"approved for another text: `source` is not the SHA-256 of {'/'.join(path)}/README.md ({digest})")
                else:
                    stale.append(where)
            if status == "approved":
                counted[1] += 1
            import template2

            template2.check_translation(root, path, fields, template2.padded(text)[1], english_fields,
                                        template2.padded(english_text)[1] if english_fields else english_body, where, failures)
            headings, kept, tags = skeleton(body)
            english_headings, english_kept, english_tags = skeleton(english_body)
            if headings != english_headings:
                failures.add(where, f"its headings and numbered items {headings} are not the English page's {english_headings}")
            if kept != english_kept:
                missing = sorted(set(english_kept) - set(kept))
                extra = sorted(set(kept) - set(english_kept))
                failures.add(where, f"its code and links differ from the English page's: missing {missing}, added {extra} (or counts differ)")
            if tags != english_tags:
                failures.add(where, f"its HTML tags {tags} are not the English page's {english_tags}")
    return counted, stale


def neutrality(root, failures):
    """The neutrality check of the published text, when UNA_NEUTRALITY_PATTERN is set: no tracked
    text file, English or translated, a page, a package, an outcome or a change, matches the
    pattern, an extended regular expression read case-insensitively by `grep -E`, the dialect of
    the una release gate's own check. The pattern is read from the environment only, never
    stored or printed, and goes to grep on a pipe, never as an argument; a match reports the file
    only, never the text, and a pattern grep cannot apply fails with a fixed message. Returns
    the number of files checked, or None when the pattern is unset."""
    pattern = os.environ.get("UNA_NEUTRALITY_PATTERN")
    if not pattern:
        return None
    if len(pattern) > 60000:
        # More than a pipe holds at once: the write below would wait for a reader forever.
        failures.add("neutrality", "the pattern is longer than 60,000 characters")
        return 0
    listed = subprocess.run(["git", "ls-files", "-z"], cwd=root, capture_output=True, check=False)
    if listed.returncode != 0:
        failures.add("neutrality", "the tracked files cannot be listed")
        return 0
    files = [name for name in listed.stdout.decode("utf-8", "replace").split("\0") if name]
    if not files:
        return 0
    read_end, write_end = os.pipe()
    os.write(write_end, pattern.encode("utf-8") + b"\n")
    os.close(write_end)
    env = {k: v for k, v in os.environ.items() if k != "UNA_NEUTRALITY_PATTERN"}
    found = subprocess.run(
        ["grep", "-E", "-i", "-I", "-l", "-f", f"/dev/fd/{read_end}", "--", *files],
        cwd=root, capture_output=True, pass_fds=(read_end,), env=env, check=False,
    )
    os.close(read_end)
    if found.returncode == 0:
        for name in found.stdout.decode("utf-8", "replace").splitlines():
            failures.add(name, "matches the neutrality pattern")
    elif found.returncode != 1:
        failures.add("neutrality", "the pattern could not be applied: it is not a valid extended regular expression (grep -E)")
    return len(files)


def commits(root, failures):
    """Step 4: every commit's author and committer are GitHub noreply addresses."""
    result = subprocess.run(
        ["git", "log", "--format=%H %ae %ce"], cwd=root, capture_output=True, text=True, check=False
    )
    if result.returncode != 0:
        failures.add("git", "cannot read the commits")
        return
    for line in result.stdout.splitlines():
        sha, author, committer = line.split(" ")
        if not NOREPLY.match(author):
            failures.add(f"commit {sha}", "the author email is not a GitHub noreply address")
        if not (NOREPLY.match(committer) or committer == "noreply@github.com"):
            failures.add(f"commit {sha}", "the committer email is not a GitHub noreply address")


def tracked_links(root, failures):
    """No tracked file is a symbolic link, anywhere in the repository."""
    result = subprocess.run(["git", "ls-files", "-s", "-z"], cwd=root, capture_output=True, check=False)
    for entry in result.stdout.decode("utf-8", "replace").split("\0"):
        mode, _, rest = entry.partition(" ")
        if mode == "120000":
            failures.add(rest.split("\t", 1)[-1], "a symbolic link; una-by-example holds none")


def tracked(root, failures):
    """No tracked file is Python bytecode: `__pycache__/` or `*.pyc` is a build artifact."""
    result = subprocess.run(["git", "ls-files"], cwd=root, capture_output=True, text=True, check=False)
    for path in result.stdout.splitlines():
        if "__pycache__" in path.split("/") or path.endswith(".pyc"):
            failures.add(path, "Python bytecode is tracked; it is a build artifact")


def safe_members(archive, where, failures):
    """The regular-file members of `archive`; a member that is not a plain relative file or
    directory is a failure."""
    out = []
    for member in archive.getmembers():
        name = member.name
        if name.startswith("/") or ".." in name.split("/") or not (member.isfile() or member.isdir()):
            failures.add(where, f"an unsafe member: {name!r}")
            return None
        if member.uid != 0 or member.gid != 0 or member.uname or member.gname:
            failures.add(where, f"{name}: the owner must be 0:0, with no names")
        if member.isfile():
            out.append(member)
    return out


def unpack(path, where, failures):
    """The regular files of the archive at `path`, {name: bytes}, or None (missing, unsafe)."""
    if not os.path.isfile(path):
        failures.add(where, "missing")
        return None
    with tarfile.open(path, "r:gz") as archive:
        members = safe_members(archive, where, failures)
        if members is None:
            return None
        return {m.name: archive.extractfile(m).read() for m in members}


def tree_bytes(directory, leave_out=()):
    """Every file under `directory`, {relative path: bytes}, but the names in `leave_out`."""
    out = {}
    for base, dirs, files in os.walk(directory):
        dirs.sort()
        for name in sorted(files):
            relative = os.path.relpath(os.path.join(base, name), directory).replace(os.sep, "/")
            if relative not in leave_out:
                out[relative] = read_bytes(os.path.join(base, name))
    return out


def same_as_checked(unpacked, copy, where, failures, leave_out=()):
    """The identity of the two paths: a package as an archive gives it is, byte for byte, the
    copy of it that the check runs."""
    archived, checked = tree_bytes(unpacked, leave_out), tree_bytes(copy)
    if archived != checked:
        differ = sorted(n for n in set(archived) | set(checked) if archived.get(n) != checked.get(n))
        failures.add(where, f"is not the package the check runs: {differ[:5]} differ")


def write_out(found, target):
    for member, data in found.items():
        path = os.path.join(target, member)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as handle:
            handle.write(data)


def archives(root, una, directory, failures, scratch):
    """Step 5: each page's archive and each template 2 chapter's archive unpacks to its files
    and passes step 2, each package against its expected outcome in the repository, and each
    package unpacked is byte for byte the copy of it that the check runs (`same_as_checked`); the
    archive of everything holds exactly the root's files, every chapter's README.md and every
    page's and chapter's files; SHA256SUMS matches."""
    import template2

    for chapter in chapters(root):
        if not template2.is_v2_chapter(root, chapter):
            continue
        where = f"archive {chapter}.tar.gz"
        found = unpack(os.path.join(directory, f"{chapter}.tar.gz"), where, failures)
        if found is None:
            continue
        wanted = {f"{chapter}/{name}": read_bytes(source) for name, source in template2.chapter_files(root, chapter).items()}
        if found != wanted:
            failures.add(where, f"holds {sorted(found)}, not {sorted(wanted)}")
            continue
        unpacked = os.path.join(scratch, "archives", chapter)
        write_out(found, os.path.join(scratch, "archives"))
        packages = template2.chapter_packages(os.path.join(root, chapter), chapter, Failures())
        for ref, package in packages.items():
            if package.overlay and package.base is None:
                continue
            copy = os.path.join(scratch, "identity", chapter, *ref.split("/"))
            template2.materialize(package, copy)
            same_as_checked(os.path.join(unpacked, *ref.split("/")), copy, f"{where} {ref}", failures)
            expected = os.path.join(package.outcome_of().directory, "expected")
            if os.path.isdir(os.path.join(unpacked, *ref.split("/"))) and os.path.isdir(expected):
                outcome(una, os.path.join(unpacked, *ref.split("/")), expected, f"{where} {ref}", failures)
    for chapter, page in pages(root):
        if template2.is_v2_chapter(root, chapter):
            continue
        name = f"{chapter[:2]}-{page}"
        path = os.path.join(directory, f"{name}.tar.gz")
        where = f"archive {name}.tar.gz"
        if not os.path.isfile(path):
            failures.add(where, "missing")
            continue
        source = os.path.join(root, chapter, page)
        with tarfile.open(path, "r:gz") as archive:
            members = safe_members(archive, where, failures)
            if members is None:
                continue
            found = {m.name: archive.extractfile(m).read() for m in members}
        wanted = {f"{name}/{f}": read_bytes(os.path.join(source, f)) for f in package_files(source)}
        if found != wanted:
            failures.add(where, f"holds {sorted(found)}, not {sorted(wanted)}")
            continue
        unpacked = os.path.join(scratch, "archives", name)
        write_out(found, unpacked)
        copy = os.path.join(scratch, "identity", name)
        copy_package(source, copy)
        same_as_checked(os.path.join(unpacked, name), copy, where, failures, leave_out=("README.md",))
        outcome(una, os.path.join(unpacked, name), os.path.join(source, "expected"), where, failures)
    whole = f"una-by-example-{lock_version(root)}"
    path = os.path.join(directory, f"{whole}.tar.gz")
    if not os.path.isfile(path):
        failures.add(f"archive {whole}.tar.gz", "missing")
    else:
        with tarfile.open(path, "r:gz") as archive:
            members = safe_members(archive, f"archive {whole}.tar.gz", failures)
            if members is not None:
                found = {m.name: archive.extractfile(m).read() for m in members}
                wanted = {}
                for name in ("README.md", "LICENSE", "una.lock"):
                    if os.path.isfile(os.path.join(root, name)):
                        wanted[f"{whole}/{name}"] = read_bytes(os.path.join(root, name))
                for chapter in chapters(root):
                    if os.path.isfile(os.path.join(root, chapter, "README.md")):
                        wanted[f"{whole}/{chapter}/README.md"] = read_bytes(os.path.join(root, chapter, "README.md"))
                for chapter, page in pages(root):
                    if template2.is_v2_chapter(root, chapter):
                        continue
                    source = os.path.join(root, chapter, page)
                    for f in package_files(source):
                        wanted[f"{whole}/{chapter}/{page}/{f}"] = read_bytes(os.path.join(source, f))
                for chapter in chapters(root):
                    if template2.is_v2_chapter(root, chapter):
                        for name, source in template2.chapter_files(root, chapter).items():
                            wanted[f"{whole}/{chapter}/{name}"] = read_bytes(source)
                if found != wanted:
                    missing, extra = sorted(set(wanted) - set(found)), sorted(set(found) - set(wanted))
                    changed = sorted(n for n in set(found) & set(wanted) if found[n] != wanted[n])
                    failures.add(f"archive {whole}.tar.gz", f"does not hold exactly the repository's pages and chapters: missing {missing[:5]}, extra {extra[:5]}, changed {changed[:5]}")
    sums = os.path.join(directory, "SHA256SUMS")
    if not os.path.isfile(sums):
        failures.add("SHA256SUMS", "missing")
        return
    import hashlib

    for line in read(sums).splitlines():
        digest, _, name = line.partition("  ")
        target = os.path.join(directory, name)
        if not os.path.isfile(target) or hashlib.sha256(read_bytes(target)).hexdigest() != digest:
            failures.add("SHA256SUMS", f"{name} does not match")


def lock_value(root, name):
    """The value that `una.lock` gives `name` (`version`, `edition`), or None."""
    path = os.path.join(root, "una.lock")
    if not os.path.isfile(path):
        return None
    for line in read(path).splitlines():
        key, sep, value = line.partition("=")
        if sep and key.strip() == name:
            return value.strip().strip('"')
    return None


def lock_version(root):
    return lock_value(root, "version")


def main(argv):
    if argv == ["--self-test"]:
        return self_test()
    if argv == ["--fill"]:
        import template2

        import patterns

        changed, problems = template2.fill(ROOT)
        more = patterns.fill(ROOT)
        changed, problems = changed + more[0], problems + more[1]
        for path in changed:
            print(f"check.py: filled {path}")
        for problem in problems:
            print(f"check.py: {problem}", file=sys.stderr)
        return 1 if problems else 0
    una = None
    from_binary = False
    archive_dir = None
    require_neutrality = False
    args = list(argv)
    while args:
        arg = args.pop(0)
        if arg == "--una" and args:
            una = args.pop(0)
        elif arg == "--una-version-from-binary":
            from_binary = True
        elif arg == "--archives" and args:
            archive_dir = args.pop(0)
        elif arg == "--require-neutrality":
            require_neutrality = True
        else:
            print(__doc__, file=sys.stderr)
            return 2
    if not una:
        print(__doc__, file=sys.stderr)
        return 2
    return check(ROOT, una, from_binary, archive_dir, require_neutrality)


def check(root, una, from_binary, archive_dir, require_neutrality=False):
    failures = Failures()
    global HOME
    scratch = tempfile.mkdtemp(prefix="una-by-example-")
    HOME = os.path.join(scratch, "home")
    os.makedirs(HOME)
    try:
        return checked(root, una, from_binary, archive_dir, require_neutrality, failures, scratch)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
        HOME = None


def checked(root, una, from_binary, archive_dir, require_neutrality, failures, scratch):
    version = run(una, ["--json", "--version"], root)
    try:
        found = json.loads(version.stdout)["version"]
    except (ValueError, KeyError):
        print(f"check.py: FAIL\n  {una}: no version", file=sys.stderr)
        return 1
    wanted = lock_version(root)
    if not from_binary and found != wanted:
        failures.add("una.lock", f"pins una {wanted}, but {una} is {found}")
    counted = check_pages(root, una, failures, scratch)
    tracked_links(root, failures)
    if os.path.isdir(os.path.join(root, "translations")):
        symlinks(os.path.join(root, "translations"), "translations", failures)
    import template2

    warnings = []
    second = template2.check_chapters(root, una, failures, scratch, warnings)
    import patterns

    third = patterns.check_patterns(root, una, failures, scratch)
    translated, stale = check_translations(root, failures)
    neutral = neutrality(root, failures)
    if neutral is None and require_neutrality:
        failures.add("neutrality", "--require-neutrality, but UNA_NEUTRALITY_PATTERN is unset or empty")
    commits(root, failures)
    tracked(root, failures)
    if archive_dir:
        archives(root, una, archive_dir, failures, scratch)
    if failures.items:
        print("check.py: FAIL", file=sys.stderr)
        for item in failures.items:
            print(f"  {item}", file=sys.stderr)
        return 1
    print(
        f"check.py: PASS ({counted[0]} pages, {counted[1]} changes, {counted[2]} commands, "
        f"{translated[0]} translations ({translated[1]} approved), una {found})"
    )
    print(f"  template 2: {second[0]} chapters, {second[1]} packages, {second[2]} commands")
    print(f"  patterns: {third[0]} entries, {third[1]} packages, {third[2]} commands")
    print(f"  neutrality: {'skipped (UNA_NEUTRALITY_PATTERN unset)' if neutral is None else f'PASS ({neutral} files)'}")
    for warning in warnings:
        print(f"  warning: {warning}")
    for where in stale:
        print(f"  out of date, a draft: {where}")
    return 0


# --- Self-test: synthetic pages, a stub `una`, and a git repository with a bad commit.

STUB = r'''#!/usr/bin/env python3
import json, os, sys
args = sys.argv[1:]
if args == ["--json", "--version"]:
    print(json.dumps({"schema": "una.version/1", "version": "9.9.9", "editions": ["0.2"], "z3": "5.1.0"}))
    sys.exit(0)
src = open("src/main.una").read()
if args == ["--json", "check", "."]:
    diagnostics = []
    if "bad" in src:
        start = {"line": 3, "col": 1}
        diagnostics.append({"code": "U1001", "severity": "error", "message": "unknown name `bad`",
                            "primary": {"file": "src/main.una", "start": start, "end": start}})
    if "cex" in src:
        start = {"line": 2, "col": 1}
        diagnostics.append({"code": "U5001", "severity": "error", "message": "refuted",
                            "primary": {"file": "src/main.una", "start": start, "end": start},
                            "counterexample": {"bindings": [{"name": "n", "value": -1}, {"name": "ok", "value": True}]}})
    print(json.dumps({"schema": "una.diagnostics/1", "diagnostics": diagnostics, "fixable": 0}))
    sys.exit(1 if diagnostics else 0)
if args == ["fmt", "--check", "."]:
    sys.exit(0)
if args[:2] == ["ita", "lock"]:
    sys.exit(0 if os.path.isfile("ita.lock") else 1)
if args == ["test", "."]:
    print("1 example passed")
    sys.exit(0)
if args == ["run", "."]:
    sys.stdout.write(src.split("print ", 1)[1] if "print " in src else "")
    sys.exit(0)
if args == ["report", "."]:
    target = src.split("target ", 1)[1].split()[0] if "target " in src else "aarch64-apple-darwin"
    print("package main 0.1.0")
    print(f"native: {target}")
    sys.exit(0)
sys.exit(2)
'''

README = """---
learn: "1.1"
title: A first page
editions: ["0.2"]
codes: [{codes}]
---

# 1.1 A first page

A lead.

## The program

The program.

## What you should see

What it prints.

## Try it

1. Write `bad`.

## See also

- Nothing.
"""


TRANSLATION = """---
learn: "1.1"
title: Uma primeira página
editions: ["0.2"]
codes: [U1001]
source: {source}
status: {status}
---

# 1.1 Uma primeira página

Uma introdução.

## O programa

O programa.

## O que você deve ver

O que ele imprime.

## Experimente

1. Escreva `bad`.

## Veja também

- Nada.
"""


def translate(root, status="approved", source=None, text=None, locale="pt-br", path=("01-hello", "01-first")):
    """Writes a translation of the fixture's page, by default approved for its current text."""
    import hashlib

    english = read(os.path.join(root, "01-hello", "01-first", "README.md"))
    digest = source if source is not None else hashlib.sha256(english.encode("utf-8")).hexdigest()
    text = text if text is not None else TRANSLATION
    write(os.path.join(root, "translations", locale, *path, "README.md"), text.format(source=digest, status=status))


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def fixture(root, readme=None, output="hi\n", try_file="bad\n"):
    """A repository with one chapter and one page."""
    write(os.path.join(root, "una.lock"), 'version = "9.9.9"\nedition = "0.2"\n')
    write(os.path.join(root, "01-hello", "README.md"), "# 1 Hello\n")
    page = os.path.join(root, "01-hello", "01-first")
    write(os.path.join(page, "README.md"), readme if readme is not None else README.format(codes="U1001"))
    write(os.path.join(page, "una.toml"), "[package]\n")
    write(os.path.join(page, "verification.lock"), "lock\n")
    write(os.path.join(page, "src", "main.una"), "module main\nprint hi\n")
    write(os.path.join(page, "expected", "output.txt"), output)
    write(os.path.join(page, "try", "1", "src", "main.una"), try_file)
    write(
        os.path.join(page, "try", "1", "expected", "diagnostics.txt"),
        "error U1001 at src/main.una:3:1: unknown name `bad`\n",
    )
    return page


# An edition 0.4 package: ita.una and ita.lock instead of una.toml and verification.lock.
ITA = "ita main\n  version 0.1.0\n  edition 0.4\n\nrun\n  entry main\n  grants\n    console\n"
ITA_NEEDS = 'needs\n  tags from path "deps/tags"\n    may Console[print]\n    accept name\n\n'
ITA_LOCK = '-- Written by `una ita`; do not edit.\nlock 1\n'


def edition_04(page, needs=False):
    """Moves the fixture's page to edition 0.4, with a path dependency under deps/ when `needs`."""
    os.remove(os.path.join(page, "una.toml"))
    os.remove(os.path.join(page, "verification.lock"))
    head, _, rest = ITA.partition("run\n")
    write(os.path.join(page, "ita.una"), head + (ITA_NEEDS if needs else "") + "run\n" + rest)
    write(os.path.join(page, "ita.lock"), ITA_LOCK)
    if needs:
        write(os.path.join(page, "deps", "tags", "ita.una"), "ita tags\n  version 0.3.0\n  edition 0.4\n")
        write(os.path.join(page, "deps", "tags", "src", "format.una"), "module format\n")


def git(root, *args, email="1+someone@users.noreply.github.com"):
    env = dict(os.environ, GIT_AUTHOR_NAME="x", GIT_COMMITTER_NAME="x",
               GIT_AUTHOR_EMAIL=email, GIT_COMMITTER_EMAIL=email,
               GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull)
    subprocess.run(["git", *args], cwd=root, env=env, capture_output=True, check=True)


def quiet_check(root, una, archive_dir=None, require_neutrality=False):
    """`check` with its report captured: (exit code, report)."""
    saved = sys.stdout, sys.stderr
    from io import StringIO

    sys.stdout = sys.stderr = StringIO()
    try:
        code = check(root, una, False, archive_dir, require_neutrality)
        report = sys.stdout.getvalue()
    finally:
        sys.stdout, sys.stderr = saved
    return code, report


def self_test():
    base = tempfile.mkdtemp(prefix="una-by-example-self-test-")
    failed = []
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import archive as builder
    try:
        una = os.path.join(base, "una")
        write(una, STUB)
        os.chmod(una, 0o755)

        def case(name, expect_pass, mutate=None, wants=None, archive=False, pattern=None, require=False):
            root = os.path.join(base, name)
            page = fixture(root)
            if mutate:
                mutate(root, page)
            git(root, "init", "-q")
            git(root, "add", "-A")
            email = "someone@example.invalid" if name == "a personal email" else "1+someone@users.noreply.github.com"
            git(root, "commit", "-q", "-m", "c", email=email)
            archive_dir = None
            if archive:
                archive_dir = os.path.join(base, name + "-archives")
                builder.build(root, archive_dir, 0)
                if callable(archive):
                    archive(archive_dir)
            saved = os.environ.pop("UNA_NEUTRALITY_PATTERN", None)
            if pattern is not None:
                os.environ["UNA_NEUTRALITY_PATTERN"] = pattern
            try:
                code, report = quiet_check(root, una, archive_dir, require)
            finally:
                os.environ.pop("UNA_NEUTRALITY_PATTERN", None)
                if saved is not None:
                    os.environ["UNA_NEUTRALITY_PATTERN"] = saved
            ok = (code == 0) == expect_pass and (wants is None or wants in report)
            if not ok:
                failed.append(f"{name}: exit {code}\n{report}")

        case("a good page", True)
        case("a good page with archives", True, archive=True)
        case("a wrong output", False, lambda r, p: write(os.path.join(p, "expected", "output.txt"), "bye\n"), "not output.txt")
        case("a wrong diagnostic", False,
             lambda r, p: write(os.path.join(p, "try", "1", "expected", "diagnostics.txt"), "error U1002 at src/main.una:3:1: x\n"),
             "reports")
        def counterexample(r, p, line):
            write(os.path.join(p, "try", "1", "src", "main.una"), "cex\n")
            write(os.path.join(p, "try", "1", "expected", "diagnostics.txt"), "error U5001 at src/main.una:2:1: refuted\n" + line)
            write(os.path.join(p, "README.md"), README.format(codes="U5001"))

        case("a counterexample", True, lambda r, p: counterexample(r, p, "  counterexample: n = -1, ok = true\n"))
        case("a wrong counterexample", False, lambda r, p: counterexample(r, p, "  counterexample: n = 0, ok = true\n"), "reports")
        case("a command", True, lambda r, p: write(os.path.join(p, "expected", "commands", "test.txt"), "$ una test .\n1 example passed\n"))
        case("a wrong command output", False,
             lambda r, p: write(os.path.join(p, "expected", "commands", "test.txt"), "$ una test .\n2 examples passed\n"), "prints")
        report = "$ una report .\npackage main 0.1.0\nnative: aarch64-apple-darwin\n"

        def reported(r, p, target):
            write(os.path.join(p, "expected", "commands", "report.txt"), report)
            if target:
                write(os.path.join(p, "src", "main.una"), f"module main\n-- target {target}\nprint hi\n")
        case("a report on the same host", True, lambda r, p: reported(r, p, None))
        case("a report of another host", False, lambda r, p: reported(r, p, "aarch64-unknown-linux-gnu"), "prints")

        def unrun(r, p, command):
            os.remove(os.path.join(p, "expected", "output.txt"))
            write(os.path.join(p, "expected", "diagnostics.txt"), "")
            if command:
                write(os.path.join(p, "expected", "commands", "test.txt"), "$ una test .\n1 example passed\n")
        case("an empty diagnostics.txt with a command", True, lambda r, p: unrun(r, p, True))
        case("an empty diagnostics.txt alone", False, lambda r, p: unrun(r, p, False), "an empty diagnostics.txt")
        case("both outcomes", False, lambda r, p: write(os.path.join(p, "expected", "diagnostics.txt"), "x\n"), "exactly one")
        case("a missing part", False,
             lambda r, p: write(os.path.join(p, "README.md"), README.format(codes="U1001").replace("## See also", "## Also")),
             "the parts must be")
        case("a wrong number", False,
             lambda r, p: write(os.path.join(p, "README.md"), README.format(codes="U1001").replace('learn: "1.1"', 'learn: "1.2"')),
             "its path says")
        case("wrong codes", False, lambda r, p: write(os.path.join(p, "README.md"), README.format(codes="")), "`codes`")
        case("a missing change", False,
             lambda r, p: write(os.path.join(p, "README.md"), README.format(codes="U1001").replace("1. Write `bad`.", "")),
             "lists 0 changes")
        case("a personal email", False, None, "noreply")
        case("tracked bytecode", False,
             lambda r, p: write(os.path.join(r, "scripts", "__pycache__", "x.cpython-314.pyc"), "x"),
             "bytecode is tracked")
        case("a wrong version", False, lambda r, p: write(os.path.join(r, "una.lock"), 'version = "1.0.0"\n'), "pins una")

        case("a translation", True, lambda r, p: translate(r), "1 translations (1 approved)")
        case("an out-of-date draft", True, lambda r, p: translate(r, "draft", "0" * 64), "out of date, a draft")
        case("an out-of-date approval", False, lambda r, p: translate(r, "approved", "0" * 64), "approved for another text")
        case("no status", False, lambda r, p: translate(r, "done"), "`status`")
        case("a changed code span", False,
             lambda r, p: translate(r, text=TRANSLATION.replace("`bad`", "`ruim`")), "code and links differ")

        def fenced(r, p, comment):
            english = README.format(codes="U1001").replace("The program.", "The program.\n\n```una\n-- a comment\nmain()\n```")
            write(os.path.join(p, "README.md"), english)
            translate(r, text=TRANSLATION.replace("O programa.", "O programa.\n\n```una\n" + comment + "\nmain()\n```"))

        case("a fenced block", True, lambda r, p: fenced(r, p, "-- a comment"))
        case("a translated comment", False, lambda r, p: fenced(r, p, "-- um comentário"), "code and links differ")
        case("a missing item", False,
             lambda r, p: translate(r, text=TRANSLATION.replace("1. Escreva `bad`.", "Escreva `bad`.")), "headings and numbered items")
        case("a changed link", False,
             lambda r, p: translate(r, text=TRANSLATION.replace("- Nada.", "- [Nada](https://example.org/)")), "code and links differ")
        case("other codes", False, lambda r, p: translate(r, text=TRANSLATION.replace("codes: [U1001]", "codes: []")), "`codes`")
        case("a translation of no page", False, lambda r, p: translate(r, path=("01-hello", "02-none")), "does not exist")
        case("an unknown locale", False, lambda r, p: translate(r, locale="fr"), "no locale")
        added = lambda extra: lambda r, p: translate(r, text=TRANSLATION.replace("O programa.", "O programa. " + extra))
        case("a bare URL", False, added("Veja https://example.org/x."), "code and links differ")
        case("an autolink", False, added("<https://example.org/>"), "code and links differ")
        case("a reference definition", False,
             lambda r, p: translate(r, text=TRANSLATION + "\n[x]: https://example.org/\n"), "code and links differ")
        case("an HTML tag", False, added('<img src="x" onerror="alert(1)">'), "HTML tags")
        case("an HTML closing tag", False, added("</details>"), "HTML tags")
        # A synthetic pattern stands for the real one, which is never written down.
        case("a neutral page", True, lambda r, p: translate(r), "neutrality: PASS (", pattern="zebra-canary")
        case("a match in a translation", False,
             lambda r, p: translate(r, text=TRANSLATION.replace("Uma introdução.", "Uma introdução, ZEBRA-CANARY.")),
             "translations/pt-br/01-hello/01-first/README.md: matches the neutrality pattern", pattern="zebra-canary")
        case("a match in a package", False,
             lambda r, p: write(os.path.join(p, "src", "main.una"), "module main\n-- zebra-canary\nprint hi\n"),
             "01-hello/01-first/src/main.una: matches the neutrality pattern", pattern="zebra-canary")
        case("a pattern grep cannot apply", False, None,
             "the pattern could not be applied: it is not a valid extended regular expression", pattern="(zebra-canary")
        case("a required pattern, unset", False, None, "UNA_NEUTRALITY_PATTERN is unset or empty", require=True)
        case("a required pattern, empty", False, None, "UNA_NEUTRALITY_PATTERN is unset or empty", pattern="", require=True)
        case("a required pattern, set", True, None, "neutrality: PASS", pattern="zebra-canary", require=True)
        case("a match in a page", False,
             lambda r, p: write(os.path.join(p, "README.md"), README.format(codes="U1001").replace("A lead.", "A zebra-canary lead.")),
             "matches the neutrality pattern", pattern="zebra-canary")

        # Edition 0.4: ita.una and ita.lock, path dependencies under deps/, and `una ita lock`.
        case("an edition 0.4 page", True, lambda r, p: edition_04(p))
        case("an edition 0.4 page with a path dependency", True, lambda r, p: edition_04(p, needs=True), archive=True)
        case("both manifests", False,
             lambda r, p: write(os.path.join(p, "ita.una"), ITA), "both una.toml and ita.una")
        case("neither manifest", False,
             lambda r, p: os.remove(os.path.join(p, "una.toml")), "neither una.toml nor ita.una")
        case("verification.lock beside ita.una", False,
             lambda r, p: (edition_04(p), write(os.path.join(p, "verification.lock"), "lock\n")),
             "ita.una is the manifest, so the package holds no verification.lock")
        case("a need outside deps/", False,
             lambda r, p: (edition_04(p, needs=True), write(os.path.join(p, "ita.una"), read(os.path.join(p, "ita.una")).replace('"deps/tags"', '"../tags"'))),
             "a need is a path dependency under deps/")
        case("a grant of the environment in ita.una", False,
             lambda r, p: (edition_04(p), write(os.path.join(p, "ita.una"), ITA.replace("    console\n", "    console\n    env\n"))),
             "the grant 'env' is not allowed")
        case("a dependency with needs", False,
             lambda r, p: (edition_04(p, needs=True), write(os.path.join(p, "deps", "tags", "ita.una"), "ita tags\n  version 0.3.0\n  edition 0.4\n\n" + ITA_NEEDS)),
             "a dependency's ita.una holds its head only")
        case("a version that is a bare number", True,
             lambda r, p: (edition_04(p), write(os.path.join(p, "ita.una"), ITA.replace("version 0.1.0", "version 2"))))
        case("a head line of other text", False,
             lambda r, p: (edition_04(p), write(os.path.join(p, "ita.una"), ITA.replace("version 0.1.0", "version two"))),
             "the head holds only `version`, `edition` and `profile app|systems`")
        case("an edition that is a bare number", False,
             lambda r, p: (edition_04(p), write(os.path.join(p, "ita.una"), ITA.replace("edition 0.4", "edition 4"))),
             "the head holds only `version`, `edition` and `profile app|systems`")
        case("an ita lock command", True,
             lambda r, p: (edition_04(p), write(os.path.join(p, "expected", "commands", "lock.txt"), "$ una ita lock --check .\n")))
        case("an ita lock command that widens", False,
             lambda r, p: (edition_04(p), write(os.path.join(p, "expected", "commands", "lock.txt"), "$ una ita lock --accept-authority .\n")),
             "is not one of the commands")

        def tamper(directory):
            path = os.path.join(directory, "01-01-first.tar.gz")
            with tarfile.open(path, "w:gz") as archive:
                info = tarfile.TarInfo("../escape")
                info.size = 0
                archive.addfile(info)

        case("an unsafe archive", False, archive=tamper, wants="unsafe member")

        # Two builds of the archives are the same bytes.
        root = os.path.join(base, "a good page")
        first, second = os.path.join(base, "build-1"), os.path.join(base, "build-2")
        builder.build(root, first, 0)
        builder.build(root, second, 0)
        for name in sorted(os.listdir(first)):
            if read_bytes(os.path.join(first, name)) != read_bytes(os.path.join(second, name)):
                failed.append(f"two builds of {name} differ")
    finally:
        shutil.rmtree(base, ignore_errors=True)
    # The rules of template 2 have their own tests, with their own stub.
    import test_template2

    if test_template2.main() != 0:
        failed.append("template 2: scripts/test_template2.py failed")
    import test_patterns

    if test_patterns.main() != 0:
        failed.append("patterns: scripts/test_patterns.py failed")
    if failed:
        print("check.py: self-test FAIL", file=sys.stderr)
        for item in failed:
            print(f"  {item}", file=sys.stderr)
        return 1
    print("check.py: self-test PASS (57 cases, archives reproducible, and the template 2 and patterns tests)")
    return 0


def read_bytes(path):
    with open(path, "rb") as handle:
        return handle.read()


if __name__ == "__main__":
    # One instance of this module: template2.py imports it as `check`, so run that one. The
    # directory of the scripts goes on the import path first: `python3 -I` leaves it off.
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import check

    sys.exit(check.main(sys.argv[1:]))
