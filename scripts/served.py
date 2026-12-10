#!/usr/bin/env python3
"""The one entry form of patterns/ whose program serves (una-by-example#155, PATTERNS.md): a
program with a `serve` section and exactly one `serve` grant on the loopback address, with a
client in Python that starts the built executable, calls it, and stops it.

A served program never exits by itself, so `una run .` and `expected/output.txt` cannot say what
it does. Instead, on one fresh copy of the package:

1. the manifest is held to `check.ita_manifest` with `served`: one `serve` section, `module
   <name>` only, and one grant `serve "http://127.0.0.1:<port>"`, a port from 1024 to 65535, with
   only the limit lines of ITA_SERVE_LIMIT; no other network grant, no `entry`;
2. it checks clean at tier 1 and is in canonical form, as every program of an entry;
3. `una build .` exits with 0 and prints `expected/commands/build.txt` (its first line
   `$ una build .`), byte for byte, and writes the executable `target/una/<name>`, `<name>` the
   head of ita.una;
4. `client.py` is copied beside it and run as `python3 -I -S client.py target/una/<name>`, with
   the environment of `check.una_env` and `no_proxy=*`, no standard input, in a process group of
   its own. It must end within CLIENT_SECONDS with exit code 0, print `expected/client.txt` on
   stdout, byte for byte, and leave no process of its group running. When the time runs out,
   the whole group, the client and the served executable it started, is killed with SIGKILL,
   and that is a failure; the group is killed after every run, whatever its outcome.

`-S` is stricter than the page's `python3 -I`: a client that imports anything outside the
standard library fails here. The client's own code is not verified; what it prints is compared.

Called by template2.check_packages; standard library only. POSIX only (process groups).
"""

import sys

sys.dont_write_bytecode = True

import os  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import signal  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402

import check as base  # noqa: E402

CLIENT = "client.py"
CLIENT_OUTPUT = "expected/client.txt"
BUILD = "build.txt"
BUILD_LINE = "$ una build ."
# The files a served program holds beyond those of every package (template2.PACKAGE_FILE).
FILES = (CLIENT, CLIENT_OUTPUT)
# The hard time limit of one client run, start to end, the served executable's stop included.
CLIENT_SECONDS = 60
# How long the check waits for the pipes to close once the group is killed.
GRACE_SECONDS = 5
HEAD = re.compile(rf"^ita ({base.ITA_NAME})\s*$", re.M)


def executable_of(copy):
    """`target/una/<name>`, the executable `una build .` writes for the package at `copy`, or None
    when the head of its ita.una names no plain package (a scoped name is not a served entry's)."""
    try:
        found = HEAD.search(base.read(os.path.join(copy, "ita.una")))
    except (OSError, UnicodeDecodeError):
        return None
    return f"target/una/{found.group(1)}" if found else None


def alive(group):
    """Whether a process of the process group `group` still exists."""
    try:
        os.killpg(group, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def stop(group):
    """Kills every process of the process group `group`; one already gone is no error."""
    try:
        os.killpg(group, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


def client_run(directory, executable, seconds=None):
    """Runs the client in `directory` on `executable`, in a process group of its own, for at most
    `seconds` (CLIENT_SECONDS). Returns (exit code or None, stdout, stderr, why), `why` None when
    it ended in time and left nothing of its group running. The group is always killed after."""
    seconds = CLIENT_SECONDS if seconds is None else seconds
    if not sys.executable:
        return None, b"", b"", "no Python interpreter to run the client with"
    env = base.una_env()
    env["no_proxy"] = "*"  # urllib reads no proxy setting of the host: every call stays on loopback
    process = subprocess.Popen(
        [sys.executable, "-I", "-S", CLIENT, executable], cwd=directory, env=env, stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True,
    )
    group = process.pid  # start_new_session: the client leads a group of its own
    why = None
    try:
        out, err = process.communicate(timeout=seconds)
    except subprocess.TimeoutExpired:
        why = (f"the client run did not end within {seconds} seconds (a served program that does not stop, "
               "or a client that waits); its process group was killed")
        stop(group)
        try:
            out, err = process.communicate(timeout=GRACE_SECONDS)
        except subprocess.TimeoutExpired:
            # Only a process that left the group can still hold the pipes.
            process.kill()
            for stream in (process.stdout, process.stderr):
                stream.close()
            process.wait()
            return None, b"", b"", why + ", and a process outside it still held its output"
    if why is None:
        deadline = time.monotonic() + 1
        while alive(group) and time.monotonic() < deadline:
            time.sleep(0.05)
        if alive(group):
            why = "the client ended, but a process it started was still running; its process group was killed"
    stop(group)
    return process.returncode, out, err, why


def outcome(una, copy, package_dir, expected, where, failures):
    """Checks the served program at `package_dir`, on its fresh copy `copy`, against `expected`,
    as the docstring of this module says. Returns the codes its outcome shows: none."""
    build = os.path.join(expected, "commands", BUILD)
    wanted = os.path.join(package_dir, *CLIENT_OUTPUT.split("/"))
    client = os.path.join(package_dir, CLIENT)
    ready = True
    for name in ("output.txt", "diagnostics.txt"):
        if os.path.lexists(os.path.join(expected, name)):
            failures.add(where, f"a served program is not run with `una run .`: its expected/ holds no {name}, "
                         f"but {CLIENT_OUTPUT} and commands/{BUILD}")
            ready = False
    for path, what in ((build, f"expected/commands/{BUILD}, `{BUILD_LINE}` and what it prints"),
                       (wanted, f"{CLIENT_OUTPUT}, what the client prints"), (client, f"{CLIENT}, the client")):
        if not os.path.isfile(path) or os.path.islink(path):
            failures.add(where, f"a served program has {what}")
            ready = False
    if not ready:
        return set()
    first, _, printed = base.read(build).partition("\n")
    if first != BUILD_LINE:
        failures.add(f"{where}/commands/{BUILD}", f"the first line must be `{BUILD_LINE}`")
        return set()
    if not base.manifest(copy, where, failures, served=True):
        return set()
    lines, result = base.diagnostics_of(una, copy)
    if lines is None:
        failures.add(where, f"`una check` printed no JSON: {result.stderr.decode(errors='replace')[:200]}")
        return set()
    if lines:
        failures.add(where, "expected to check clean, but `una check` reports:\n  " + "\n  ".join(lines))
        return set()
    if base.run(una, ["fmt", "--check", "."], copy).returncode != 0:
        failures.add(where, "not in canonical form (`una fmt --check`)")
    built = base.run(una, ["build", "."], copy)
    if built.returncode != 0:
        failures.add(where, f"`una build .` exited with {built.returncode}: {built.stderr.decode(errors='replace')[:200]}")
        return set()
    if built.stdout.decode(errors="replace") != printed:
        failures.add(f"{where}/commands/{BUILD}", f"`una build .` prints:\n{built.stdout.decode(errors='replace')}")
    executable = executable_of(copy)
    path = os.path.join(copy, *executable.split("/")) if executable else None
    if path is None or os.path.islink(path) or not os.path.isfile(path) or not os.access(path, os.X_OK):
        failures.add(where, f"`una build .` wrote no executable {executable or 'target/una/<name>'}")
        return set()
    shutil.copyfile(client, os.path.join(copy, CLIENT), follow_symlinks=False)
    code, out, err, why = client_run(copy, executable)
    if why is not None:
        failures.add(where, why)
    if code != 0 and why is None:
        failures.add(where, f"`python3 -I {CLIENT}` exited with {code}: {err.decode(errors='replace')[:300]}")
    with open(wanted, "rb") as handle:
        if out != handle.read():
            failures.add(f"{where}/{CLIENT_OUTPUT}", f"the client prints {out.decode(errors='replace')!r}, not {CLIENT_OUTPUT}")
    return set()
