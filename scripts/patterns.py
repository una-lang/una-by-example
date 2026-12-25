#!/usr/bin/env python3
"""The rules of `patterns/` (PATTERNS.md): entries that each show how Una solves one known
problem, a data structure, an algorithm or a design pattern, with a program that is checked.

An entry is `patterns/<group>/<slug>/`: a README.md with `pattern: 1` in its front matter and
the seven parts of PARTS in order (the second, HOW, holding one checked `mermaid` diagram, see
`diagrams`), the package `program/`, written in the edition that
`una.lock` names, which checks clean, runs and passes its tests, and the overlays `refused/1`,
`refused/2`, ... over it, each a change `una check` refuses with the diagnostic in its expected/. A package holds what a chapter's package holds
and is checked in the same way (template2.package_rules, template2.check_packages), and every
fenced block of the page is an include of a package's file (template2.check_blocks).

One exception (una-by-example#155): a program whose ita.una has a `serve` section is served. It
may hold one loopback serve grant (check.ITA_SERVE_GRANT), `client.py` and
`expected/client.txt`, and instead of `expected/output.txt` it is built, started by the check and
called by its client with the URL only (scripts/served.py). No two served entries share a port. Its overlays are checked as any other's.

A program whose ita.una has a `drive` section is driven (una-by-example#161): it holds one `drive`
section and no `run entry` (check.ITA_DRIVE_LINE), and runs as `una run . --virtual-time
--stop-after-iterations 5` under a hard time limit, its output compared with expected/output.txt.
A program that grants `http` (una-by-example#172, check.ITA_HTTP_GRANT) is never run: its
expected/ holds an empty diagnostics.txt and a `$ una test .` command instead of output.txt.

`patterns/README.md` and each `patterns/<group>/README.md` are index pages: prose and links
only, and a group's page links every entry of the group.

Called by check.py; standard library only.
"""

import sys

sys.dont_write_bytecode = True

import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402

import check as base  # noqa: E402
import served  # noqa: E402
import template2  # noqa: E402

DIRECTORY = "patterns"
GROUPS = ("structures-and-algorithms", "design", "distributed")
FORMAT = "1"
FRONT_MATTER = ("pattern", "title", "summary", "editions", "codes")
SUMMARY_MAX = 160
PARTS = ["## The problem", "## How it works", "## Una's form", "## The program", "## What is proven, tested and assumed",
         "## What it replaces elsewhere", "## Limits"]
# The part that says what the pattern is and when to use it, with its diagram (una-by-example#115):
# right after `## The problem`, in every entry.
HOW = PARTS[1]
# A diagram is one fenced `mermaid` block in that part, written by hand. It opens with one of
# these kinds, and holds no directive (`%%{...}%%`), no link or callback (`click`, `href`,
# `call`), no `;` (a statement separator in every kind) or `#` (an entity code), its second line `accTitle: ...` (the picture's text alternative), no HTML (`<`, `>` outside an arrow) and no style of its own: the site draws every
# diagram in its own colors, from a picture rendered ahead (website, scripts/diagrams.mjs).
DIAGRAM_KINDS = ("flowchart LR", "flowchart TD", "sequenceDiagram", "stateDiagram-v2", "classDiagram")
DIAGRAM_REFUSED = re.compile(r";|#|%%\{|^\s*(?:click|call|style|classDef|linkStyle|class)\b|\bhref\b|https?:|<(?![-.=|]|>)|(?<![-.=>|ox])>(?!>)")
DIAGRAM_LINES = 40
ENTRIES = {"README.md", "program", "refused"}
PROGRAM = "program"
REFUSED = "refused"
# The edition a manifest names: una.toml up to edition 0.3, ita.una from edition 0.4.
EDITION = re.compile(r'^(?:edition = "([0-9]+\.[0-9]+)"|  edition ([0-9]+\.[0-9]+))$', re.M)
# A program serves when its ita.una opens a `serve` section; its grant is then held to
# check.ITA_SERVE_GRANT, and the program to scripts/served.py.
SERVE_SECTION = re.compile(r"^serve[ \t]*(--.*)?$", re.M)
SERVE_GRANT_LINE = re.compile(r'^ +serve +"http://127\.0\.0\.1:([0-9]+)"', re.M)
# A program is driven when its ita.una opens a `drive` section; its manifest is then held to
# check.ITA_DRIVE_LINE, and its run to check.DRIVE_RUN.
DRIVE_SECTION = re.compile(r"^drive[ \t]*(--.*)?$", re.M)
# The command that stands for the run of a program that grants `http`.
TEST_COMMAND = "$ una test ."


def serves(directory):
    """Whether the package in `directory` is a served program: its ita.una, a plain file, opens a
    `serve` section."""
    path = os.path.join(directory, "ita.una")
    if not plain_file(path):
        return False
    try:
        return bool(SERVE_SECTION.search(base.read(path)))
    except (OSError, UnicodeDecodeError):
        return False


def drives(directory):
    """Whether the package in `directory` is a driven program: its ita.una, a plain file, opens a
    `drive` section."""
    path = os.path.join(directory, "ita.una")
    if not plain_file(path):
        return False
    try:
        return bool(DRIVE_SECTION.search(base.read(path)))
    except (OSError, UnicodeDecodeError):
        return False


def served_ports(directory):
    """The loopback ports the grants of the served program in `directory` name."""
    try:
        return [int(p) for p in SERVE_GRANT_LINE.findall(base.read(os.path.join(directory, "ita.una")))]
    except (OSError, UnicodeDecodeError, ValueError):
        return []


def route(*parts):
    """The site's route of a group or an entry, as a page links it."""
    return "/" + "/".join((DIRECTORY, *parts)) + "/"


def plain_file(path):
    return os.path.isfile(path) and not os.path.islink(path)


def edition_of(directory):
    """The edition the manifest of a package names, or None."""
    for name in ("ita.una", "una.toml"):
        path = os.path.join(directory, name)
        if plain_file(path):
            found = EDITION.search(base.read(path))
            return (found.group(1) or found.group(2)) if found else None
    return None


def edition_to_write(una_path, root, failures):
    """The edition of new code, as `una.lock` names it, or None with a failure: the lock names none,
    or the release does not serve it. A release may serve a later edition that is still in
    development, and its list does not tell the two apart (una-by-example#293)."""
    wanted = base.lock_value(root, "edition")
    if wanted is None or not re.fullmatch(r"\d+\.\d+", wanted):
        failures.add("una.lock", "`edition` names the edition that new code is written in, such as \"0.5\"")
        return None
    try:
        listed = json.loads(base.run(una_path, ["--json", "--version"], root).stdout)["editions"]
    except (ValueError, KeyError, TypeError):
        listed = None
    if not isinstance(listed, list) or not listed:
        failures.add(DIRECTORY, "`una --json --version` lists no editions, so the edition of the entries cannot be checked")
        return None
    if wanted not in listed:
        failures.add("una.lock", f"names edition {wanted}, which the release does not serve: {listed}")
        return None
    return wanted


def groups(root):
    """The group directories that exist, in the order of GROUPS."""
    return [g for g in GROUPS if os.path.isdir(os.path.join(root, DIRECTORY, g))]


def entries(root):
    """The entries, as (group, slug), in order."""
    out = []
    for group in groups(root):
        directory = os.path.join(root, DIRECTORY, group)
        for name in sorted(os.listdir(directory)):
            if template2.SLUG.match(name) and os.path.isdir(os.path.join(directory, name)):
                out.append((group, name))
    return out


def entry_packages(entry_dir, where, failures):
    """The packages of an entry, by ref, in order: `program`, then `refused/1`, ...; checks the
    layout and what each holds."""
    found = {}
    base.symlinks(entry_dir, where, failures)
    for name in sorted(os.listdir(entry_dir)):
        if name not in ENTRIES:
            failures.add(f"{where}/{name}", "an entry of patterns/ holds only README.md, program/ and refused/")
    program = os.path.join(entry_dir, PROGRAM)
    if os.path.isdir(program):
        found[PROGRAM] = template2.Package(PROGRAM, program)
    else:
        failures.add(where, "no program/ package")
    refused = os.path.join(entry_dir, REFUSED)
    if os.path.lexists(refused):
        names = sorted(os.listdir(refused), key=lambda n: (len(n), n)) if os.path.isdir(refused) else []
        if not names or names != [str(i) for i in range(1, len(names) + 1)] \
                or not all(os.path.isdir(os.path.join(refused, n)) for n in names):
            failures.add(f"{where}/{REFUSED}", f"must hold the directories 1, 2, ...; found {names}")
        else:
            for name in names:
                found[f"{REFUSED}/{name}"] = template2.Package(f"{REFUSED}/{name}", os.path.join(refused, name))
    program_package = found.get(PROGRAM)
    if program_package is not None and not program_package.overlay and serves(program_package.directory):
        # The one served exception: the program and every overlay over it are held to it.
        program_package.extra = served.FILES
        for package in found.values():
            package.served = True
    elif program_package is not None and not program_package.overlay and drives(program_package.directory):
        # A driven program, and every overlay over it, are held to the drive form.
        for package in found.values():
            package.driven = True
    template2.package_rules(found, where, failures, home="entry")
    for ref, package in found.items():
        here = f"{where}/{ref}"
        if ref == PROGRAM:
            # An overlay here is refused by package_rules: its base would be an overlay.
            if package.served:
                expected = os.path.join(package.directory, "expected")
                for name in (served.CLIENT, served.CLIENT_OUTPUT, f"expected/commands/{served.BUILD}"):
                    if not os.path.isfile(os.path.join(package.directory, *name.split("/"))):
                        failures.add(here, f"a served program has {name}: the client, what it prints, and `una build .`")
                if os.path.lexists(os.path.join(expected, "output.txt")):
                    failures.add(here, "a served program is not run with `una run .`: its expected/ holds no output.txt")
            elif not package.overlay and base.http_granted(package.directory):
                expected = os.path.join(package.directory, "expected")
                listed = os.path.join(expected, "diagnostics.txt")
                commands = os.path.join(expected, "commands")
                shown = [base.read(os.path.join(commands, n)).partition("\n")[0] for n in sorted(os.listdir(commands))
                         if n.endswith(".txt")] if os.path.isdir(commands) else []
                if os.path.lexists(os.path.join(expected, "output.txt")) or not os.path.isfile(listed) \
                        or base.read(listed).strip() or TEST_COMMAND not in shown:
                    failures.add(here, "a program that grants `http` is never run: its expected/ holds an empty diagnostics.txt "
                                 f"and a command `{TEST_COMMAND}`, and no output.txt")
            elif not package.overlay and not os.path.isfile(os.path.join(package.directory, "expected", "output.txt")):
                failures.add(here, "the program checks clean and runs: its expected/ holds output.txt")
            continue
        if not package.overlay or package.reference_only:
            failures.add(here, "a refused change is an overlay over program/ (base.txt) with files of its own")
        for name in ("diagnostics.txt", "rendered.txt"):
            path = os.path.join(package.directory, "expected", name)
            if not os.path.isfile(path) or not base.read(path).strip():
                failures.add(here, f"a refused change has expected/{name}: the diagnostic it shows")
    return found


def classify(root, group, slug, failures):
    """(fields, body) of the entry's page, or None with the failure recorded."""
    where = f"{DIRECTORY}/{group}/{slug}"
    readme = os.path.join(root, DIRECTORY, group, slug, "README.md")
    if os.path.islink(readme):
        failures.add(f"{where}/README.md", "a symbolic link; una-by-example holds none")
        return None
    if not os.path.isfile(readme):
        failures.add(where, "no README.md")
        return None
    if b"\r" in base.read_bytes(readme):
        failures.add(f"{where}/README.md", "carriage returns; the pages use LF line ends")
        return None
    text = base.read(readme)
    fields, body = template2.padded(text)
    if fields is None or fields.get("pattern") != FORMAT:
        failures.add(f"{where}/README.md", f"an entry's page has `pattern: {FORMAT}` in its front matter")
        return None
    return fields, body


def check_page(root, group, slug, fields, body, packages, una_path, codes, failures, scratch, wanted=None):
    """The page of an entry."""
    where = f"{DIRECTORY}/{group}/{slug}/README.md"
    entry_dir = os.path.join(root, DIRECTORY, group, slug)
    for key in fields:
        if key not in FRONT_MATTER:
            failures.add(where, f"the front matter has no field `{key}`; the fields are {list(FRONT_MATTER)}")
    for key in FRONT_MATTER:
        if key not in fields:
            failures.add(where, f"the front matter has no `{key}`")
    title = fields.get("title", "")
    if not isinstance(title, str) or not title.strip():
        failures.add(where, "`title` is the entry's name")
    summary = fields.get("summary", "")
    if not isinstance(summary, str) or not summary.strip() or len(summary) > SUMMARY_MAX:
        failures.add(where, f"`summary` is one sentence of at most {SUMMARY_MAX} characters: the problem the entry solves")
    editions = fields.get("editions", [])
    if not isinstance(editions, list) or not editions:
        failures.add(where, "`editions` lists the editions, such as [\"0.5\"]")
    elif wanted is not None and editions != [wanted]:
        failures.add(where, f"`editions` is {editions}, but an entry is written in the edition of `una.lock`: [\"{wanted}\"]")
    shown = fields.get("codes", [])
    if not isinstance(shown, list) or sorted(shown) != sorted(codes):
        failures.add(where, f"`codes` is {shown}, but the outcomes show {sorted(codes)}")
    lines = [line for line in body.split("\n") if line.strip()]
    if not lines or lines[0] != f"# {title}":
        failures.add(where, f"the title line must be `# {title}`")
    _, inside = template2.fences(body)
    headings = [line for n, line in enumerate(body.split("\n")) if n not in inside and re.match(r"^#{1,2} ", line)]
    if headings[1:] != PARTS or len([h for h in headings if h.startswith("# ")]) != 1:
        failures.add(where, f"the parts must be {PARTS}, in order, under one `# ` title; found {headings}")
    body = diagrams(body, where, failures)
    template2.markup(body, where, failures)
    blocks = template2.check_blocks(body, packages, entry_dir, where, failures, una_path, scratch)
    template2.links(body, where, failures)
    used = {r for _, f in blocks for r in template2.refs_of(f)}
    for ref in packages:
        if ref not in used:
            failures.add(where, f"nothing on the page includes {ref}/")


def diagrams(body, where, failures):
    """Checks the `mermaid` blocks of a page: exactly one, inside `## How it works`, as
    DIAGRAM_KINDS and DIAGRAM_REFUSED say. Returns the page with each such block's lines blank,
    so the include rules of the other blocks apply to the rest, at the same line numbers."""
    lines = body.split("\n")
    blocks, _ = template2.fences(body)
    found = [b for b in blocks if b.info.strip() == "mermaid"]
    part = None
    starts = {}
    for n, line in enumerate(lines):
        if line.startswith("## "):
            part = line
        starts[n + 1] = part
    if len(found) != 1:
        failures.add(where, f"a page has one diagram, a ```mermaid block in `{HOW}`; it has {len(found)}")
    for block in found:
        at = f"{where}:{block.line}"
        if starts.get(block.line) != HOW:
            failures.add(at, f"a ```mermaid block stands in `{HOW}`")
        if block.indent or not block.closed:
            failures.add(at, "a ```mermaid block starts at column 0 and is closed")
        rows = [r for r in block.body.split("\n") if r.strip()]
        if not rows or rows[0].strip() not in DIAGRAM_KINDS:
            failures.add(at, f"a diagram opens with one of {list(DIAGRAM_KINDS)}")
        if len(rows) < 2 or not re.match(r"^ *accTitle: \S", rows[1]):
            failures.add(at, "a diagram's second line is `accTitle: <what it shows>`, the text a reader without the picture gets")
        if len(rows) > DIAGRAM_LINES:
            failures.add(at, f"a diagram has at most {DIAGRAM_LINES} lines; {len(rows)} here")
        for row in rows:
            if DIAGRAM_REFUSED.search(row):
                failures.add(at, f"a diagram holds no directive, link, callback, HTML or style: {row.strip()!r}")
        end = block.line + block.body.count("\n") + 1
        for n in range(block.line - 1, min(end, len(lines))):
            lines[n] = ""
    return "\n".join(lines)


def check_index(path, where, wanted, failures):
    """An index page: a `# ` title first, prose and links only, and a link to each of `wanted`."""
    if os.path.islink(path):
        failures.add(where, "a symbolic link; una-by-example holds none")
        return
    if not os.path.isfile(path):
        failures.add(where, "missing: the index page")
        return
    if b"\r" in base.read_bytes(path):
        failures.add(where, "carriage returns; the pages use LF line ends")
        return
    text = base.read(path)
    lines = [line for line in text.split("\n") if line.strip()]
    if not lines or not re.match(r"^# \S", lines[0]):
        failures.add(where, "an index page starts with its `# ` title, and has no front matter")
    blocks, _ = template2.fences(text)
    for block in blocks:
        failures.add(f"{where}:{block.line}", "an index page holds no code; the entries hold it")
    template2.markup(text, where, failures)
    template2.links(text, where, failures)
    rest = "\n".join(template2.spans_removed(line, unescape=True) for _, line in template2.prose_lines(text))
    targets = set(template2.LINK.findall(rest))
    for target in wanted:
        if target not in targets:
            failures.add(where, f"no link to {target}")


# The site describes an entry page as "<title> in Una: <line>", the line its group's page lists it
# with, with inline code shown in two typographic quotes (website#232). It keeps that text only
# when it is whole: from 70 characters up to its limit, 160, less two for room (una-by-example#220).
DESCRIPTION_MIN = 70
DESCRIPTION_MAX = 158
GROUP_LINE = re.compile(r"^- \[([^\]]+)\]\((/patterns/[^)]+/)\): (.*)$")


def description(title, line):
    """The site's description of an entry: its title, `in Una:`, and its group line."""
    return f"{title} in Una: " + re.sub(r"`([^`]*)`", "\u201c\\1\u201d", line)


def entry_title(path):
    """The `title` of an entry's front matter, or None."""
    if not os.path.isfile(path) or os.path.islink(path):
        return None
    found = re.search(r"^title: (.+)$", base.read(path), re.M)
    return found.group(1).strip() if found else None


def check_group_lines(text, where, titles, failures):
    """Each entry line of a group's page gives a whole description, its entry's `title`, `in Una:`
    and the line: 70 to 158 characters, ending with a period. `titles` maps a route to its title."""
    for number, line in enumerate(text.split("\n"), 1):
        found = GROUP_LINE.match(line)
        if not found:
            continue
        link, target, said = found.groups()
        title = titles.get(target) or link
        whole = description(title, said)
        if not DESCRIPTION_MIN <= len(whole) <= DESCRIPTION_MAX:
            failures.add(f"{where}:{number}", f"the description of {title}, \"{title} in Una: \" and its line, has "
                         f"{len(whole)} characters; the site keeps it only from {DESCRIPTION_MIN} to {DESCRIPTION_MAX}")
        if not whole.endswith("."):
            failures.add(f"{where}:{number}", f"the line of {title} ends with a period")


def check_patterns(root, una_path, failures, scratch):
    """Every entry of patterns/ and its index pages. Returns (entries, packages, commands)."""
    counted = [0, 0, 0]
    top = os.path.join(root, DIRECTORY)
    if not os.path.lexists(top):
        return counted
    if os.path.islink(top) or not os.path.isdir(top):
        failures.add(DIRECTORY, "a directory, not a link or a file")
        return counted
    for name in sorted(os.listdir(top)):
        if name != "README.md" and name not in GROUPS:
            failures.add(f"{DIRECTORY}/{name}", f"patterns/ holds only README.md and the groups {list(GROUPS)}")
    for group in groups(root):
        directory = os.path.join(top, group)
        if os.path.islink(directory):
            failures.add(f"{DIRECTORY}/{group}", "a symbolic link; una-by-example holds none")
            continue
        for name in sorted(os.listdir(directory)):
            if name != "README.md" and not (template2.SLUG.match(name) and os.path.isdir(os.path.join(directory, name))):
                failures.add(f"{DIRECTORY}/{group}/{name}", "a group holds only README.md and one directory <slug>/ per entry")
    check_index(os.path.join(top, "README.md"), f"{DIRECTORY}/README.md", [route(g) for g in groups(root)], failures)
    found = entries(root)
    # With no edition to hold the entries to, that is a failure, never a rule left out.
    wanted = edition_to_write(una_path, root, failures) if found else None
    for group in groups(root):
        if os.path.islink(os.path.join(top, group)):
            continue
        check_index(os.path.join(top, group, "README.md"), f"{DIRECTORY}/{group}/README.md",
                    [route(g, slug) for g, slug in found if g == group], failures)
        index = os.path.join(top, group, "README.md")
        if os.path.isfile(index) and not os.path.islink(index):
            titles = {route(g, slug): entry_title(os.path.join(top, g, slug, "README.md"))
                      for g, slug in found if g == group}
            check_group_lines(base.read(index), f"{DIRECTORY}/{group}/README.md", titles, failures)
    ports = {}
    for group, slug in found:
        if os.path.islink(os.path.join(top, group)):
            continue
        where = f"{DIRECTORY}/{group}/{slug}"
        entry_dir = os.path.join(top, group, slug)
        if os.path.islink(entry_dir):
            failures.add(where, "a symbolic link; una-by-example holds none")
            continue
        counted[0] += 1
        page = classify(root, group, slug, failures)
        packages = entry_packages(entry_dir, where, failures)
        room = os.path.join(scratch, DIRECTORY, group, slug)
        codes, commands = template2.check_packages(una_path, packages, where, failures, room)
        counted[1] += len(packages)
        counted[2] += commands
        program = packages.get(PROGRAM)
        if program is not None and not program.overlay and wanted is not None and edition_of(program.directory) != wanted:
            failures.add(f"{where}/{PROGRAM}", f"an entry is written in the edition of `una.lock`, {wanted}; "
                         f"its manifest names {edition_of(program.directory)}")
        if program is not None and program.served:
            for port in served_ports(program.directory):
                if port in ports:
                    failures.add(f"{where}/{PROGRAM}", f"the port {port} is already served by {ports[port]}; each served entry has a port of its own")
                ports.setdefault(port, where)
        if program is not None and not program.overlay and (program.runs or program.served or program.networked):
            code = template2.tested(una_path, program, room)
            if code != 0:
                failures.add(f"{where}/{PROGRAM}", f"the program passes its tests, but `una test .` {template2.exits(code)}")
        # An overlay whose base is not a package cannot be copied, so nothing of the page is checked
        # against it; package_rules has reported it.
        broken = any(p.overlay and p.base is None for p in packages.values())
        if page is not None and not broken:
            check_page(root, group, slug, page[0], page[1], packages, una_path, codes, failures, room, wanted)
    return counted


def fill(root):
    """Rewrites the include blocks of every entry's page. Returns the files changed and the
    problems found. A symbolic link is never written through."""
    changed, problems = [], []
    for group, slug in entries(root):
        entry_dir = os.path.join(root, DIRECTORY, group, slug)
        readme = os.path.join(entry_dir, "README.md")
        relative = f"{DIRECTORY}/{group}/{slug}/README.md"
        if not os.path.lexists(readme):
            continue
        if any(os.path.islink(p) for p in (os.path.join(root, DIRECTORY), os.path.join(root, DIRECTORY, group), entry_dir, readme)):
            problems.append(f"{relative}: a symbolic link, never written through")
            continue
        packages = entry_packages(entry_dir, f"{DIRECTORY}/{group}/{slug}", base.Failures())
        text = base.read(readme)
        new, found = template2.fill_text(text, packages, entry_dir)
        problems += [f"{relative}:{line}: {why}" for line, why in found]
        if new != text:
            with open(readme, "w", encoding="utf-8") as handle:
                handle.write(new)
            changed.append(relative)
    return changed, problems
