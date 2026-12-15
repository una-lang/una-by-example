# Patterns

`patterns/` holds entries that each take one known problem and show the form its solution takes in Una: a data structure, an algorithm, a design pattern. An entry is not a translation of the pattern from another language. It starts from the problem the pattern solves and uses what Una has for it, and it says what the checker and the verifier then guarantee. Every block of code, output and diagnostic on its page comes from a package that `scripts/check.py` checks against the pinned `una`, as on a chapter of template 2 (`TEMPLATE.md`).

## Files

```text
patterns/
  README.md                 the index: what the collection is, and a link to each group
  <group>/
    README.md               the group's index: a link to each entry, with one line about it
    <slug>/
      README.md             the entry's page, in English
      program/              the entry's program, a whole package with tests
        ita.una  ita.lock  src/  deps/<name>/  expected/
      refused/1/            a change `una check` refuses: an overlay over program/, with
      refused/2/ ...        expected/diagnostics.txt and expected/rendered.txt
```

The groups are `structures-and-algorithms`, `design` and `distributed`. A group's directory exists once it has an entry. `<slug>` is the entry's name in lower case, words joined by hyphens: `template-method`.

A package holds the files a package of a template 2 chapter holds, and nothing else. `program/` is whole: its `expected/output.txt` is what `una run .` prints, byte for byte, and `expected/commands/test.txt` shows `una test .`. A served program and a driven program are run otherwise, and a program that grants `http` is not run; see "A served entry", "A driven entry" and "An entry that grants `http`" below. A `refused/N` is an overlay: `base.txt` holds the one line `program`, and beside it are only the files that differ, as full copies a reader can read, and `change.diff`, the change they make: a unified diff of the copies against `program/`, as `python3 -B scripts/overlay.py record refused/N` writes it, as in every overlay of a chapter (TEMPLATE.md). Each copy must be its `program/` file with `change.diff` applied exactly, so a copy cannot drift from the program. After a change to `program/`, `overlay.py refresh` rewrites the copies from the diffs, and reports a diff that no longer applies, whose intent must be looked at again.

## The page

The front matter has exactly these fields:

```text
---
pattern: 1
title: Strategy
summary: One piece of code needs a decision made for it, and the way to decide changes from one caller to the next.
editions: ["0.5"]
codes: [U5001]
---
```

- `pattern` is the version of this format, `1`.
- `title` is the entry's name, and the page's `# ` line.
- `summary` is the problem in one sentence of at most 160 characters. It stands under the title in a list of entries.
- `editions` lists the one edition the program is written in: the newest edition the release of `una.lock` serves.
- `codes` lists the diagnostic codes the entry's packages show, and no others.

After the title line and a lead of one or two sentences, the page has seven parts, in this order and with these names:

1. `## The problem`: the situation, in the terms of someone who has it. No Una yet, and no pattern vocabulary beyond the title.
2. `## How it works`: what the pattern is, in general terms, when to reach for it and when not, and one diagram of how it works in this entry's program.
3. `## Una's form`: which constructs of Una carry the solution, and what makes the form Una's own. It shows the few declarations that matter, and links the chapters of Learn that teach them.
4. `## The program`: the whole program, what it prints, the points worth reading in it, and its tests passing.
5. `## What is proven, tested and assumed`: a table of the entry's claims, each with its status and how it is established. Then each `refused/N`: the change as a diff, and what `una check` answers.
6. `## What it replaces elsewhere`: how the problem is usually solved in other languages, and what differs. It names no language to disparage it.
7. `## Limits`: where the form stops, what it costs, and what the verifier does not establish.

A status in the table is one of `proven` (a discharged obligation, or a rule of the checker), `tested` (a test, for the inputs it names), `assumed` (a fact about the world outside the program) or `by construction` (it follows from the shape of the code, and no tool states it). A claim nothing establishes is listed as `not checked`. They are never merged into one "verified".

## Blocks and links

The one exception to the rule below is the diagram of `## How it works`: one ```` ```mermaid ```` block, written by hand, which GitHub draws on the page and the site draws from a picture rendered ahead of time. It opens with `flowchart LR`, `flowchart TD`, `sequenceDiagram`, `stateDiagram-v2` or `classDiagram`; its second line is `accTitle: <what it shows>`, the text a reader without the picture gets; it has at most 40 lines; and it holds no `;` (which ends a statement in every kind of diagram), no `#` (which starts an entity code), no directive (`%%{`), link or callback (`click`, `href`, `call`), style (`style`, `classDef`, `linkStyle`) or HTML. It shows what the entry's program does, not the pattern in general: a state, a message or an arrow the program does not have is not drawn.

Every other fenced block is an include of a file of the entry's packages, written and filled as on a template 2 page:

````text
```una include="program/src/checkout.una#Shipping"
```una include="program/src/checkout.una#quote:header"
```una title="program/src/checkout.una" verified="check, run, test" include="program/src/checkout.una"
```text include="program/expected/output.txt"
```diff include="program..refused/1:src/checkout.una"
```text include="refused/1/expected/rendered.txt"
````

`python3 -B scripts/check.py --fill` writes the included text into the blocks. To show a function's contract without its body, include its header (`#quote:header`), not a line range: a range keeps its numbers when the source moves, and `--fill` would then show other lines. The page shows something of `program/` and of every `refused/N`. Raw HTML, indented code, relative links and links into the repositories are refused, as on a chapter. A link to another entry is the site's route, `/patterns/<group>/<slug>/`; a link to a chapter is `/learn/<name>/`, and to a diagnostic `/docs/errors/U5001/`.

## What the check does

For each entry, `scripts/check.py` checks that:

- the entry holds only `README.md`, `program/` and `refused/`, with no symbolic link;
- `program/` checks clean at tier 1, is in canonical form, prints `expected/output.txt` when run, and passes `una test .`; a served program is built, started by the check and called by its client instead of run (see "A served entry"), a driven program runs on virtual time until it is stopped (see "A driven entry"), and a program that grants `http` is not run (see "An entry that grants `http`");
- each `refused/N` is reported by `una check` exactly as its `expected/diagnostics.txt` says, and rendered as its `expected/rendered.txt`;
- each `refused/N` copy is its `program/` file with `change.diff` applied, hunk by hunk at the lines it names, with no fuzz, and `change.diff` is in the form `overlay.py record` writes;
- the page has `pattern: 1`, the fields above and no others, its title line, the seven parts in order, and `codes` equal to the codes its packages show;
- the page has one diagram, in `## How it works`, and it follows the rules above;
- every block is an include whose body is the included text, and every package is shown;
- each entry's line on its group's page gives a description, `<title> in Una: <line>`, of 70 to 158 characters that ends with a period.

The two index pages hold prose and links only, and a group's page links every entry of the group.

A group's page lists each entry on one line, `- [<title>](/patterns/<group>/<slug>/): <line>`. The line says what the entry's form is and what Una establishes about it, in the terms of its "What is proven, tested and assumed" part, and never more. The site describes the entry's page with `<title> in Una: <line>`. Here `<title>` is the `title` of the entry's front matter (the link may be shorter), and inline code is shown in two typographic quotes. The site keeps that text only when it is whole. So it is 70 to 158 characters long and ends with a period, and the check holds every line to it.

## A served entry

A pattern whose program is a server called from another language, such as a verified component behind HTTP, cannot be run with `una run .`: a server never exits. Such an entry is served, and it is the one exception to "no network" of `TEMPLATE.md`:

```text
      program/
        ita.una  ita.lock  src/
        client.py           the client, in Python, standard library only
        expected/
          client.txt        what `python3 -I client.py` prints, byte for byte
          commands/
            build.txt       `$ una build .` and what it prints
            test.txt        `$ una test .`, as in every entry
```

- The program's `ita.una` has one `serve` section, with `module <name>` only, no `entry`, and exactly one grant `serve "http://127.0.0.1:<port>"`: plain HTTP on the loopback address, a port from 1024 to 65535 that no other entry serves, and only its limit lines (`at most 16 at once`, `body at most 4 KiB`, `answer within 5 seconds` and the other items of the grant, except `hosts`, `certificate`, `key` and `tls12`). Another address, `0.0.0.0`, `[::]`, `[::1]` and `localhost` included, a second serve grant, and any other network grant fail the check. Its other grants are those of every package.
- `expected/output.txt` is replaced by two outputs. On a fresh copy, the check runs `una build .` and compares what it prints with `expected/commands/build.txt`.
- Then the check, not the client, starts the server: `target/una/<name>`, `<name>` the head of `ita.una`, with no argument, so it runs with the grants of `ita.una` and nothing else. It runs with the environment `una` gets, no input, and a process group of its own. It must write `serving on 127.0.0.1:<port> (granted by the package)` on stderr, the port of its grant. It must write no other `serving on` line until the client ends. The check then removes the executable from the copy, so that file cannot be started again.
- The check runs `python3 -I -S client.py http://127.0.0.1:<port>`, the interpreter by its absolute path, in a fresh temporary directory outside the copy that holds only `client.py`, with no input and an environment of its own: an empty `PATH`, `HOME` and `TMPDIR` that directory, `LANG=C.UTF-8`, `NO_COLOR=1` and `no_proxy=*`. The client gets the URL and only makes its calls. It must end with exit code 0, print `expected/client.txt` byte for byte, and leave no process of its group running. `-S` makes a client that imports anything outside the standard library fail.
- After the client, the check sends SIGTERM to the server, which must exit with code 0 within 5 seconds, and then kills both process groups. From the server's start to the client's end the limit is 60 seconds; past it both groups are killed and the check fails. The server's own output is not compared beyond its `serving on` line: the page does not show it, and what the client prints shows the replies.
- `client.py` is host code. The client cannot find the copy or `una` through the paths the check gives it, but it remains uncontained host code: it runs with the user's authority, the check neither verifies nor contains it, and it is reviewed as the scripts under `scripts/` are. A process that leaves its process group or its session (such as with `setsid` or a double fork) is not tracked by the check, and nothing stops it.
- `una run .` is not a command of a served program; `una test .` and the other commands are.
- The page may show `program/client.py` and `program/expected/client.txt`. The overlays `refused/N` are checked as in every entry, and hold no client.

## A driven entry

A pattern whose program the host drives, such as a controller that samples at a fixed rate, has no `main`: its `ita.una` has a `drive` section (`spec/26 §2`), and `una run .` runs until it is stopped. Such an entry is driven:

- The program's `ita.una` has one `drive` section, with `module <name>`, `ticks <ms>` and an optional `budget <ms>`, each once, `ticks` and `budget` from 1 to 86400000 milliseconds, and no `run entry` beside it. Its grants are those of every package. A `drive` section anywhere else, in a chapter included, fails the check, and so does a `drive` section with a missing key, a value out of range or a `run entry`, in the program or in an overlay over it.
- The check runs the program as `una run . --virtual-time --stop-after-iterations 5`: five steps on a clock that starts at 0 and never waits, then `on_stop`, so the run ends and prints the same on every run. `expected/output.txt` is what it prints, byte for byte. A run that has not ended after 60 seconds is killed with its process group, and the check fails.
- `una run .` is not a command of a driven program; `una test .` and the other commands are.

## An entry that grants `http`

A pattern whose program calls a service over HTTP, such as a client whose requests are rate limited, needs an `http` grant, and the check never runs a package that could reach the network. Such a program:

- has an `http` grant of `TEMPLATE.md` ("What `una` may do"), on a host under `.example`, `.invalid` or `.test`, with its limit lines, if any (`spec/27 §9`);
- holds, instead of `expected/output.txt`, an empty `expected/diagnostics.txt`, since it checks clean, and `expected/commands/test.txt`, `$ una test .` and what it prints, since it passes its tests; its tests install a handler of `Http` with `given`;
- has no `una run .` among its commands, and a block of it is `verified="check, test"`, never `run`.

## Not yet

Translations of `patterns/` and its downloads are not defined yet: a file under `translations/<locale>/patterns/` fails the check, and `scripts/archive.py` leaves `patterns/` out.

## Writing an entry

- Write the newest edition: the program's manifest names the newest edition the release of `una.lock` serves, a preview included, and the page's words are that edition's (`const` and `var`, `test`, `ita.una`). The check refuses an older one. When a release adds an edition, each entry moves with `una fix` and `una migrate`, and its prose is read again.
- Start from the problem. If the form in Una is the same as everywhere else, the entry says so in a paragraph and stays short.
- Keep the program small enough to read in one sitting, and real enough to run: it prints something a person can check by eye.
- State a contract wherever the pattern, elsewhere, relies on a comment. Then break it once, in a `refused/N`, and show the counterexample.
- Say what is not proven. A reader trusts the table because the last part of the page is `Limits`.
- Write for someone who knows the pattern and not Una: plain English, short sentences, each term of Una linked to the chapter that teaches it.
