#!/usr/bin/env python3
"""The one entry form of patterns/ whose program serves (una-by-example#155, PATTERNS.md): a
program with a `serve` section and exactly one `serve` grant on the loopback address, called over
HTTP by a client in Python.

A served program never exits by itself, so `una run .` and `expected/output.txt` cannot say what
it does. Instead, on one fresh copy of the package:

1. the manifest is held to `check.ita_manifest` with `served`: one `serve` section, `module
   <name>` only, and one grant `serve "http://127.0.0.1:<port>"`, a port from 1024 to 65535, with
   only the limit lines of ITA_SERVE_LIMIT; no other network grant, no `entry`;
2. it checks clean at tier 1 and is in canonical form, as every program of an entry;
3. `una build .` exits with 0 and prints `expected/commands/build.txt` (its first line
   `$ una build .`), and writes the executable `target/una/<name>`, `<name>` the head of ita.una;
4. the check itself starts the server: `target/una/<name>` with no argument, a fixed argv, so
   it runs with the grants of its ita.una and nothing else (an executable takes `--grant` flags,
   which only the check could pass, and passes none); the environment of `check.una_env`; no
   standard input; in a process group and session of its own; from the fresh copy. It must write
   `serving on 127.0.0.1:<port> (granted by the package)` on stderr (spec/31 §6 rule 14), and
   no other `serving on` line until the client ends. The executable is then removed from the
   copy, so that file cannot be started again;
5. the client runs as `<python> -I -S client.py http://127.0.0.1:<port>`, `<python>` the resolved
   absolute path of the interpreter that runs the check, in a fresh temporary directory of its
   own outside the scratch tree, which holds only client.py and whose path is not derived from
   the copy's. Its environment is `PATH` empty, `HOME` and `TMPDIR` that directory, `LANG=C.UTF-8`,
   `NO_COLOR=1` and `no_proxy=*`; nothing in `-I -S` needs `PATH`. No standard input, a process
   group of its own. It gets the URL only. It must end with exit code 0, print
   `expected/client.txt` on stdout, byte for byte, and leave no process of its group running;
6. then the check sends SIGTERM to the server, which must end with exit code 0 within
   STOP_SECONDS, and SIGKILLs both process groups, whatever happened before.

Steps 4 and 5 share one hard limit, CLIENT_SECONDS, from the start of the server to the end of
the client; past it both groups are killed and the check fails. The server's own output is not
compared beyond its `serving on` line: it is not shown on the page, and the reply bytes the client
prints are. The client cannot find the copy or `una` through the paths the check gives it, but it
remains uncontained host code: it runs with the user's authority, could build or start another
server by other means, and is reviewed as scripts/ are. A process that leaves its group or its
session (`setsid`, a double fork) is not tracked.

`-S` is stricter than the page's `python3 -I`: a client that imports anything outside the
standard library fails here.

Called by template2.check_packages; standard library only. POSIX only (process groups).
"""

import sys

sys.dont_write_bytecode = True

import os  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import signal  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402

import check as base  # noqa: E402

CLIENT = "client.py"
CLIENT_OUTPUT = "expected/client.txt"
BUILD = "build.txt"
BUILD_LINE = "$ una build ."
# The files a served program holds beyond those of every package (template2.PACKAGE_FILE).
FILES = (CLIENT, CLIENT_OUTPUT)
# The hard time limit from the start of the server to the end of the client.
CLIENT_SECONDS = 60
# How long the server has to end after SIGTERM before both groups are killed.
STOP_SECONDS = 5
# How long the check waits for the pipes to close once a group is killed.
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


def port_of(copy):
    """The port of the one serve grant of the ita.una at `copy`, as `check.ita_manifest` with
    `served` has accepted it, or None."""
    try:
        lines = base.ita_lines(base.read(os.path.join(copy, "ita.una")))
    except (OSError, ValueError, UnicodeDecodeError):
        return None
    ports = [base.serve_port(words) for _, depth, words in lines if depth == 2]
    ports = [p for p in ports if p is not None]
    return ports[0] if len(ports) == 1 else None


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


class Drain:
    """Reads a pipe to its end in a thread of its own, so that a process never blocks on a full
    pipe, and keeps what it read."""

    def __init__(self, stream):
        self.data = bytearray()
        self.lock = threading.Lock()
        self.thread = threading.Thread(target=self.read, args=(stream,), daemon=True)
        self.thread.start()

    def read(self, stream):
        while True:
            chunk = stream.read1(4096) if hasattr(stream, "read1") else stream.read(4096)
            if not chunk:
                break
            with self.lock:
                self.data += chunk

    def lines(self):
        with self.lock:
            return bytes(self.data).split(b"\n")[:-1]

    def text(self, limit=300):
        with self.lock:
            return bytes(self.data[:limit]).decode(errors="replace")


def client_env(directory):
    """The client's environment: no PATH, so neither `una` nor anything else is found by name;
    HOME and TMPDIR its own directory, which reveals nothing of the copy; urllib skips any proxy
    the host sets (this confines nothing)."""
    return {"PATH": "", "HOME": directory, "TMPDIR": directory, "LANG": "C.UTF-8", "NO_COLOR": "1", "no_proxy": "*"}


def serve_and_call(copy, executable, port, client_dir, seconds=None):
    """Starts the server at `copy`/`executable` with a fixed argv, waits for its `serving on`
    line, removes the executable, runs the client in `client_dir` with the URL, then stops the
    server: SIGTERM, then SIGKILL to both groups. Returns (client exit code or None, client
    stdout, client stderr, problems), `problems` empty when everything ended as it should."""
    seconds = CLIENT_SECONDS if seconds is None else seconds
    problems = []
    if not sys.executable:
        return None, b"", b"", ["no Python interpreter to run the client with"]
    deadline = time.monotonic() + seconds
    path = os.path.join(copy, *executable.split("/"))
    server = subprocess.Popen(
        [path], cwd=copy, env=base.una_env(), stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True,
    )
    server_out, server_err = Drain(server.stdout), Drain(server.stderr)
    ready = f"serving on 127.0.0.1:{port} (granted by the package)".encode()
    code, out, err = None, b"", b""

    def one_serving_line():
        lines = [line for line in server_err.lines() if line.startswith(b"serving on")]
        if lines.count(ready) > 1 or any(line != ready for line in lines):
            problems.append("the served program wrote another `serving on` line beside "
                            f"`{ready.decode()}`: {[line.decode(errors='replace') for line in lines]}")
            return False
        return True

    try:
        while ready not in server_err.lines():
            if server.poll() is not None:
                problems.append(f"the served program ended with {server.returncode} before it served: {server_err.text()!r}")
                return code, out, err, problems
            if time.monotonic() >= deadline:
                problems.append(f"the served program did not write `{ready.decode()}` within {seconds} seconds; "
                                "its process group was killed")
                return code, out, err, problems
            time.sleep(0.02)
        if not one_serving_line():
            return code, out, err, problems
        # The process keeps its image; that file cannot be started again.
        os.remove(path)
        client = subprocess.Popen(
            [os.path.realpath(sys.executable), "-I", "-S", CLIENT, f"http://127.0.0.1:{port}"], cwd=client_dir,
            env=client_env(client_dir),
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True,
        )
        try:
            out, err = client.communicate(timeout=max(0.0, deadline - time.monotonic()))
            code = client.returncode
        except subprocess.TimeoutExpired:
            problems.append(f"the client did not end within {seconds} seconds of the server's start; "
                            "both process groups were killed")
            stop(client.pid)
            try:
                out, err = client.communicate(timeout=GRACE_SECONDS)
            except subprocess.TimeoutExpired:
                client.kill()
                for stream in (client.stdout, client.stderr):
                    stream.close()
                client.wait()
                problems.append("a process outside the client's group still held its output")
        if not problems:
            until = time.monotonic() + 1
            while alive(client.pid) and time.monotonic() < until:
                time.sleep(0.05)
            if alive(client.pid):
                problems.append("the client ended, but a process it started was still running; its process group was killed")
        stop(client.pid)
        one_serving_line()
        if server.poll() is not None:
            problems.append(f"the served program ended with {server.returncode} before the check stopped it")
            return code, out, err, problems
        try:
            os.killpg(server.pid, signal.SIGTERM)
        except (ProcessLookupError, PermissionError):
            pass
        try:
            server.wait(timeout=STOP_SECONDS)
        except subprocess.TimeoutExpired:
            problems.append(f"the served program did not stop within {STOP_SECONDS} seconds of SIGTERM; "
                            "its process group was killed")
        else:
            if server.returncode != 0:
                problems.append(f"the served program exited with {server.returncode} on SIGTERM, not 0")
        return code, out, err, problems
    finally:
        stop(server.pid)
        server.wait()
        for drain in (server_out, server_err):
            drain.thread.join(GRACE_SECONDS)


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
    port = port_of(copy)
    if port is None:
        failures.add(where, "a served program's ita.una names one port, in its one serve grant")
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
    # The client runs beside nothing but itself, in a directory whose path says nothing of the copy.
    client_dir = tempfile.mkdtemp(prefix="una-by-example-client-")
    try:
        shutil.copyfile(client, os.path.join(client_dir, CLIENT), follow_symlinks=False)
        code, out, err, problems = serve_and_call(copy, executable, port, client_dir)
    finally:
        shutil.rmtree(client_dir, ignore_errors=True)
    for problem in problems:
        failures.add(where, problem)
    if code is not None and code != 0:
        failures.add(where, f"`python3 -I {CLIENT}` exited with {code}: {err.decode(errors='replace')[:300]}")
    with open(wanted, "rb") as handle:
        if out != handle.read():
            failures.add(f"{where}/{CLIENT_OUTPUT}", f"the client prints {out.decode(errors='replace')!r}, not {CLIENT_OUTPUT}")
    return set()
