---
learn: "1"
title: Hello, Una
editions: ["0.5"]
codes: [U0001, U0003, U0101, U1001, U1002, U1008, U2001, U2004, U3003, U3004, U7008]
time: 50
builds: The store's morning notices, printed on the console, with a test for each notice
prerequisites: []
template: 2
nav: ["Your first program", "Modules", "The main function", "Writing a function", "Printing and uses", "Day-to-day: morning notices", "Testing it", "Common mistakes", "Exercises", "Recap and reference"]
---

# 1 Hello, Una

This chapter is your first Una program. It assumes you have written code in another language and have never seen Una; every Una term is explained where it first appears. Start with [Get started](/docs/get-started/) if you have not installed Una: in five minutes it shows `una check` refuting a contract. You write a program that prints "Hello, world", then learn the parts of every Una program: modules, `main`, functions and printing. You end with a store's morning notices, checked, run and tested, and with what to hand an AI agent and what to review.

## What you'll build

:::build
The morning notices of a store: the lines its console prints when the store opens, with the hours, the shipping cutoff, the offer of the day and the café. The program prints:

```text include="day-to-day/expected/output.txt"
Harbor Street store
12 Harbor Street, by the ferry
Good morning
------------------------------
Hours
Open today from 9:00 to 18:00
------------------------------
Shipping
Orders placed before 17:00 ship today
------------------------------
Offer
Today's special: desk lamps
------------------------------
Café
The café opens at 10:00
------------------------------
Questions? Ask at the help desk by the main door
```

You will learn to:

- set up a package from an empty directory, and run `una check` and `una run` in it;
- read what a module is, and what its first line says;
- write the `main` function, where a program starts;
- write functions of your own, with parameters and a result, and call them;
- print on the console, and say in a function's header that it prints.
:::

## Why it works this way

A program grows. The first version prints one line; a year later it has hundreds of lines, written by several people. Two things make such a program hard to change. The first is not knowing where anything is: the same sentence typed in five places, so that a change misses one. The second is not knowing what a piece of code does to the world outside the program: whether it only computes, or also prints, writes files or sends messages.

Una answers both from the first program on. Code lives in modules, files with a name, and the work is split into functions, each with a name, its inputs and its result, so that each thing is written once. The first lines of a public function, its header, also say what it may do outside the program. A public function that prints says so, and Una refuses one that prints without saying it. You can read such a header and know what the function may do, without reading its body.

> [!KEY]
> In Una, a public function's first lines say what it takes, what it gives back, and what it may do outside the program, such as printing.

## 1.1 Your first program: hello world

### What a program is

A **program** is a list of instructions for a computer, such as "write this line on the screen". Think of a recipe: it names what it needs, then gives the steps in order, and anyone who follows it gets the same dish. A computer follows a program the same way, one step after another, exactly as written.

You write a program as text, in a file, in a **programming language**: a small language with strict rules, so that each line has one meaning. That text is the **source code**, or just the code. This book teaches the language Una.

A few more words come up on every page:

- **Running** a program means having the computer follow its instructions.
- The **console** is the window of text where you type commands and where a program writes its lines. [Section 1.5](#s1-5) covers it.
- `una` is the tool that reads Una code. It **checks** the code, which means it looks for mistakes without running it, and it **runs** the code when the check passes.

### What you need: a terminal and `una`

Una runs on macOS, on Macs with Apple silicon: since una 0.5.7, that is the one system a release ships for. On Linux, on 64-bit ARM and x86-64 computers whose system has glibc 2.28 or later (not systems built on musl, such as Alpine), and on Windows in WSL 2, the Windows Subsystem for Linux, with Ubuntu 24.04, the latest release is una 0.5.6, and the [install steps](/docs/get-started/#1-install) say how to install it. It does not have the fixes made since, security fixes included. Linux returns in the near future with a newer release that brings them. Una 0.5.6 reads edition `0.5`, the edition of this book, but the book is checked with the newer release, so with una 0.5.6 what you see, a version line, a report or the result of a check, can differ from what is shown here. Una does not run on Windows natively.

You work with `una` in a **terminal**: the program that shows the console on your screen. To open one:

- on macOS, open the Terminal app, in Applications > Utilities, or find it by typing "Terminal" in Spotlight, which [[Cmd]]+[[Space]] opens;
- on Linux, where una 0.5.6 runs, open the Terminal app from your applications menu; on many systems [[Ctrl]]+[[Alt]]+[[T]] opens one.

In the terminal you type a **command**, a line that names a program and what it should do, and press [[Enter]]; the program runs and prints its answer under the command.

Next, install `una`. Built into it is Z3, a program that `una` asks to prove facts about your code: to show, before the program runs, that a rule of the code holds in every case. The programs of this chapter need no proof, but from [chapter 2](/learn/numbers/) on, `una check` proves facts with Z3. There is no separate Z3 to install. The [install steps](/docs/get-started/#1-install) install `una` and say how to set up your terminal so that typing `una` runs it from any directory.

### Checking the install: `una --version`

To see that the install worked, type `una --version` and press [[Enter]]. It prints the version of `una`, the **editions** it supports, which are the versions of the Una language it can read ([Making the package](#making-the-package) says more), and the version of Z3 built into it. The packages of this chapter are written in edition `0.5`, so the line `editions:` must list `0.5`.

If `una --version` answers with this line instead, followed by a short note on how to use `una`, the `una` that ran is a release older than 0.3, which did not know `--version` yet:

`error: unexpected argument '--version' found`

Run the installer again, as the [install steps](/docs/get-started/#1-install) say, to get the current release; on Linux and in WSL 2, run it with `UNA_VERSION=0.5.6`, the latest release there. Do the same when `una --version` works but its `editions:` line does not list `0.5`.

#### When an old `una` comes first

When you type `una`, the terminal looks for a program of that name in a list of directories, in order, and runs the first one it finds. That list is your **PATH**. The installer puts `una` in `~/.una/bin`, where `~` stands for your home directory, but it does not change your PATH for you: when that directory is not on it, the installer prints the line to add. So if `una --version` still gives the old answer, or the terminal says it cannot find `una`, put `~/.una/bin` at the front of your PATH, once:

1. Open your shell's **profile** in your text editor: a file of settings that a terminal reads each time it starts. On macOS it is `~/.zshrc`; on most Linux systems it is `~/.bashrc`. If the file does not exist yet, create it. Its name starts with a dot, which hides it: in the open dialog of macOS, [[Cmd]]+[[Shift]]+[[.]] shows hidden files.
2. Add this line at the end of the file, and save it: `export PATH="$HOME/.una/bin:$PATH"`. It puts `~/.una/bin` in front of the directories already on your PATH.
3. Close the terminal and open a new one, so that it reads the profile again.
4. Type `which -a una`. It prints the path of every copy of `una` the terminal can find, the one it runs first at the top. The top line must end in `.una/bin/una`. Then type `una --version` again.

An old copy may still be listed under the new one. It does no harm there, since the terminal runs the first copy it finds. If you no longer need it, you can remove it, gently: if your profile has an older line that adds the old copy's directory to PATH, delete that line; then delete the old copy's folder, if it is one you made yourself, such as an unpacked download. Leave a copy that another tool installed, such as a package manager, to that tool, which can remove it.

### Hello, world: the whole program

This is a whole Una program. It prints one line, `Hello, world`, the line that first programs have printed in many languages for decades:

```una include="steps/01-hello/src/hello.una" title="src/hello.una" verified="check, run"
module hello

--- Greets the world.
pub main() -> Unit
  uses @console: Console[print]
=
  @console.print("Hello, world")
```

Each line is explained in this chapter, and you can read most of it already:

- `module hello` names this file of code. [Section 1.2](#s1-2) covers modules.
- `--- Greets the world.` is a note for people, which the computer does not run.
- `pub main() -> Unit` and the lines under it are the function `main`, where the program starts. [Section 1.3](#s1-3) covers `main`.
- `uses @console: Console[print]` says that this function may print on the console. [Section 1.5](#s1-5) covers printing, and [chapter 12](/learn/capabilities/) covers what `uses` can say in full.
- `@console.print("Hello, world")` prints the text between the double quotes.

To run it, you put it in a package, then ask `una` to check and run it.

### Making the package

Una keeps a program's files together in a **package**: a **directory** (a folder) with a manifest, `ita.una`, a lock file, `ita.lock`, and the code under a directory named `src/`. Every program in this chapter is a package, so it is worth making the first one by hand.

A new terminal starts in your **home directory**: the directory that holds your own files and directories, such as `Documents`. The terminal is always "in" one directory, and commands work there. Two commands move you around:

- `mkdir hello` makes a directory named `hello` in the directory you are in;
- `cd hello` moves the terminal into `hello`, so that the next commands work there.

Make the directory `hello` in your home directory, move into it, and make `src` inside it:

```sh
mkdir hello
cd hello
mkdir src
```

A **path** names a file or a directory by the directories that lead to it, separated by `/`: `hello/src` is the directory `src` inside `hello`, and `src/hello.una` is the file `hello.una` inside `src`. A path without a leading `/` starts from the directory you are in.

The **manifest** is a short file of settings that `una` reads before it reads any code. You write it with a **text editor**: a program that saves exactly the characters you type, with no fonts or formatting. Any code editor works. On macOS, TextEdit works too, once you choose Format > Make Plain Text before you type, and turn off Edit > Substitutions > Smart Quotes: otherwise TextEdit turns each `"` you type into a curly quote, `“` or `”`, which Una does not read as a quote, and `una check` reports U0001 at it. On Linux, the text editor that comes with your system works. Create a new file, write these lines, and save it in the `hello` directory with the name `ita.una` exactly. If the editor offers to add `.txt` to the name, refuse it: `ita.una.txt` is a different file, and `una` does not read it.

```una include="steps/01-hello/ita.una" title="ita.una"
ita hello
  version 0.1.0
  edition 0.5

run
  entry hello
  grants
    console
```

The manifest is written in Una's own layout: words, and lines indented by two spaces. It holds no code, only settings, and every line has one of a few fixed forms. An error in `ita.una`, such as a line of another form or an `entry` that names a module the package does not have, is U7008, at its line. It has two parts:

- The **head**, `ita hello`, names the package. The two lines indented under it give its version, `0.1.0`, written as it is with no quotes, and its **edition**: the version of the Una language its code is written in. An edition fixes the language a package sees, so that the package keeps its meaning when `una` gets newer.
- The section `run` says how `una run` starts the program. `entry` names the module that holds `main`, and `grants` lists, one per line indented under it, what the program may use outside itself when it runs: here, the console. [Section 1.5](#s1-5) explains grants.

The line `edition 0.5` names the edition for new code, which is a **preview**: a later release of `una` may still change it, until one makes it stable. Editions are the subject of [chapter 19](/learn/editions/).

The second file, `ita.lock`, pins the prover: it tells `una` which version of Z3 to use and how much work a proof may take, so that a check that passes on your computer passes on another with the same release of `una`. You do not write it yourself. In the `hello` directory, run:

```sh
una ita lock
```

`una ita lock` reads `ita.una`, writes `ita.lock` next to it, and prints `wrote ita.lock`. The lock it writes is:

```una include="steps/01-hello/ita.lock" title="ita.lock"
-- Written by `una ita`; do not edit.
lock 1

solver
  encoding "una-smt-1"
  name "z3"
  version "5.1.0"
  logic "QF_UFLIA"
  steps 5000000
  seed 0
```

You do not need to understand its lines yet, and you never edit them: its first line says so. Without the lock, `una check .` stops at once with U7009, and its message, "the package has no ita.lock; run `una ita lock`", names its own repair. [Chapter 11](/learn/packages/#s11-3) explains both files in full.

Last, save the program itself as `src/hello.una`: the file `hello.una` in the directory `src`.

### Checking and running it

In the `hello` directory, check the package, then run it:

```sh
una check .
una run .
```

The `.` names the current directory, the package's. `una check .` prints nothing when the package is right. `una run .` checks again, then runs `main`, and the console shows what it prints:

```text include="steps/01-hello/expected/output.txt"
Hello, world
```

That is your first program. Every program in this chapter is made the same way: a directory with `ita.una`, `ita.lock` and a module under `src/`, then `una check .` and `una run .` in that directory.

### If `una check` finds a mistake

A mistake in a program is normal: everyone makes them while writing code. Una finds as many as it can before the program runs. Here is the program with one letter left out of `print`:

```diff include="steps/01-hello..steps/02-typo:src/hello.una"
--- a/src/hello.una
+++ b/src/hello.una
@@ -4,4 +4,4 @@
 pub main() -> Unit
   uses @console: Console[print]
 =
-  @console.print("Hello, world")
+  @console.prnt("Hello, world")
```

`una check .` reports a **diagnostic**, a report of one problem:

```text include="steps/02-typo/expected/rendered.txt"
[U1001] Error: capability `Console` has no operation `prnt`
   ╭─[ src/hello.una:7:12 ]
   │
 7 │   @console.prnt("Hello, world")
   │            ──┬─
   │              ╰─── capability `Console` has no operation `prnt`
   │
   │ Help: repair 1: write `print`; edit src/hello.una:7:12..7:16 to "print"
   │
   │ Note: run `una explain U1001` for an explanation
───╯
1 of 1 diagnostics have an edit that `una fix` applies (`una fix --dry-run` lists them)
```

Read it in three steps:

1. **The first line says what is wrong.** `U1001` is the diagnostic's **code**, the name of this kind of problem, and the message says that the console has no **operation**, no action, named `prnt`.
2. **The box shows where.** `src/hello.una:7:12` is the file, the line 7 and the column 12, the 12th character of the line. The line is shown under it, and the marks point at the word.
3. **`Help` suggests a repair.** Here: write `print`. The last line says that `una fix .`, a command that makes such repairs for you, can make this one.

`una run .` checks first, so it refuses to run a program with a mistake like this one, and prints the same diagnostic. Fix the word, and `una check .` prints nothing again. [Section 18.2](/learn/tools/#s18-2) reads diagnostics in depth.

### How a package is laid out

The pieces fit together by name, and `una` checks each link:

- The directory holds `ita.una`, `ita.lock` and `src/`.
- Each file `src/<name>.una` holds the module `<name>`, and its first line says `module <name>`.
- `entry` in `ita.una` names one of those modules, and that module has `pub main() -> Unit`.
- `una check .` reads every file of the package; `una run .` checks, then runs `main`.

The package's name in `ita.una`, `hello`, need not match its directory's name, though here it does.

### Check yourself: a first program

You change the doc comment and the text to print, so that `main` reads:

```una include="steps/03-hello-una/src/hello.una#main" title="src/hello.una"
--- Greets the language you are learning.
pub main() -> Unit
  uses @console: Console[print]
=
  @console.print("Hello, Una")
```

What does `una run .` print now? And what does `una check .` print?

:::answer Show the answer
```text include="steps/03-hello-una/expected/output.txt"
Hello, Una
```

`una run .` prints the new text, exactly as it stands between the double quotes. `una check .` prints nothing, since the package is still right. The doc comment changed too, but it is a note for people: it prints nothing.
:::

## 1.2 Modules

### What a module is

A **module** is one file of Una code, with a name. Think of the chapters of a binder of store procedures: each chapter has a title on its first page, and holds the procedures on one subject. A module's first line is its title, and what follows are its **declarations**: each one gives a name to something, such as a function, a named list of steps. In this chapter, every declaration is a function.

A small program is one module. A larger one is several, each on one subject, such as prices or shipping; [chapter 11](/learn/packages/) shows how modules use each other.

### Why code lives in named modules

A program of one file without names would work, for a while. But a reader looking for the opening hours of the store would have to read all of it, and two people changing it at once would change the same file. Modules give each subject its own file, and their names let `una` find a module from its file, and a file from its module. That is why the name of the file and the first line of the module must agree: `una` checks that they do.

### How to write a module

A module is a file `src/<name>.una` in the package. Here is the module `opening`, in the file `src/opening.una`:

:::steps
```una include="steps/04-opening/src/opening.una" title="src/opening.una" verified="check, run"
module opening

-- The notices of the store's front door.

--- Prints when the store opens.
pub main() -> Unit
  uses @console: Console[print]
=
  -- One line, for the sign on the door.
  @console.print("The store opens at 9:00")

--- Prints when the store closes.
pub closing() -> Unit
  uses @console: Console[print]
=
  @console.print("The store closes at 18:00")
```

1. **`module opening`.** The module line: the keyword `module` and the module's name. A **keyword** is a word with a fixed meaning in the language. The name must be the file's name without `.una`, written in small letters, digits and `_`, starting with a letter.
2. **`-- The notices of the store's front door.`** A **comment**: a note for people, which `una` skips. It starts with `--` and runs to the end of its line.
3. **`--- Prints when the store opens.`** A **doc comment**: three dashes, right above a declaration. It belongs to that declaration and documents it; tools print it with the declaration's header. Every public declaration, one that other modules may use ([section 1.3](#s1-3)), should have one.
4. **`pub main() -> Unit` …** The first declaration, the function `main`.
5. **`-- One line, for the sign on the door.`** A comment may also stand inside a function, on a line of its own.
6. **`pub closing() -> Unit` …** A second declaration, the function `closing`, after a blank line.
:::

Its package is made as in [Making the package](#making-the-package), with `entry opening` in the `run` section of `ita.una`. `una run .` prints:

```text include="steps/04-opening/expected/output.txt"
The store opens at 9:00
```

Only one line: `una run .` runs `main`, and `main` does not call `closing`. A declaration is not a step of the program; it only gives a name to something that a step can use. [Section 1.4](#s1-4) shows how one function calls another.

### Comments, line by line

Una has two kinds of comment, and no other:

- `--` starts a comment for the reader of the code. It may stand on a line of its own, at the top of the module or inside a body.
- `---` starts a doc comment, which documents the declaration right under it.

Una has no comment that spans several lines on its own: a note of several lines repeats `--` or `---` on each. A comment written another way is not a comment, and `una check` reports the line, as [A comment with `//`](#a-comment-with-u0101) shows.

### How a module behaves

`una check .` holds every module to three rules.

#### The module line matches the file

Change the first line of `src/opening.una` to `module door`, and `una check .` reports:

```text include="steps/05-module-name/expected/rendered.txt"
[U7008] Error: `run entry` `opening` is not a module of this package
   ╭─[ ita.una:6:9 ]
   │
 6 │   entry opening
   │         ───┬───
   │            ╰───── `run entry` `opening` is not a module of this package
   │
   │ Note: run `una explain U7008` for an explanation
───╯
[U1008] Error: module `door` is in `src/opening.una`, which must hold module `opening`
   ╭─[ src/opening.una:1:8 ]
   │
 1 │ module door
   │        ──┬─
   │          ╰─── module `door` is in `src/opening.una`, which must hold module `opening`
   │
   │ Help: repair 1: declare `module opening`, or move the file to match `door`; edit src/opening.una:1:8..1:12 to "opening"
   │
   │ Note: run `una explain U1008` for an explanation
───╯
1 of 2 diagnostics have an edit that `una fix` applies (`una fix --dry-run` lists them)
```

There are two diagnostics. The first, U7008, is at the manifest: the line `entry opening` of `ita.una` names a module that the package no longer has, since no file holds a module `opening` now. The second, U1008, is the cause. Its message says both names: the module's, `door`, and the one its file asks for, `opening`. The `Help` line offers both repairs: change the name, or move the file. Fix the first line, and both go away.

#### Each name is declared once

Rename `closing` to `main`, so that the module declares `main` twice:

```text include="steps/06-twice/expected/rendered.txt"
[U1002] Error: `main` is defined twice in this module, both times as a function
    ╭─[ src/opening.una:13:5 ]
    │
  6 │ pub main() -> Unit
    │     ──┬─
    │       ╰─── first defined here
    │
 13 │ pub main() -> Unit
    │     ──┬─
    │       ╰─── `main` is defined twice in this module, both times as a function
    │
    │ Note: run `una explain U1002` for an explanation
────╯
```

Two declarations with one name would leave `una run .` unable to tell which `main` to start, so a module gives each name once. The diagnostic points at both: where the name was first given, and where it is given again.

#### The order of declarations does not matter

The declarations of a module may come in any order. `closing` could come before `main`, and the program would print the same line. Most modules put the small pieces first and `main` last, so that a reader meets each piece before the code that uses it.

### When to start a new module

:::decide
**Which to use:**

| You want to… | Use |
| --- | --- |
| Write a small program, as in this chapter | one module, named after what it does |
| Keep code on another subject apart, such as prices | a module of its own ([chapter 11](/learn/packages/)) |
| Leave a note for the reader of the code | a comment, `--` |
| Document what a declaration is for | a doc comment, `---`, right above it |
:::

### Check yourself: modules

The file `src/opening.una` starts with this line instead:

```una include="steps/07-capital/src/opening.una#L1"
module Opening
```

Does `una check .` pass?

:::answer Show the answer
No:

```text include="steps/07-capital/expected/rendered.txt#L1"
[U0101] Error: unexpected `Opening`, expected a module path
```

A module's name is written in small letters, so `Opening`, with a capital letter, is not a name a module line accepts: `una` expected "a module path", a module's name. Write `module opening`, the file's name.
:::

## 1.3 The `main` function

### What `main` is

A program has many functions, and one of them is where a run starts: `main`. Think of the first step of a recipe: you may read the recipe in any order, but you cook it from step one. When you type `una run .`, `una` finds the module that `entry` names in `ita.una`, finds its function `main`, and follows the steps of `main` from the first to the last. When the last step ends, the program ends.

### Why a program has one starting point

A module may declare many functions, in any order, as [section 1.2](#s1-2) shows. Without a fixed starting point, nobody could tell which of them runs first. With `main`, the answer is always the same: `una run .` starts at `main` of the entry module, and everything else runs because `main`, or a function it calls, asks for it.

### How to write `main`

Here is a `main` with three steps:

:::steps
```una include="steps/08-greeting/src/greeting.una" title="src/greeting.una" verified="check, run"
module greeting

--- Greets the first customers of the day.
pub main() -> Unit
  uses @console: Console[print]
=
  @console.print("Good morning")
  @console.print("The store is open")
  @console.print("Today's special: desk lamps")
```

1. **`pub`.** Makes `main` **public**: reachable from outside its module, which is how `una run .` reaches it. [Chapter 6](/learn/functions/#s6-3) covers `pub` in full.
2. **`main`.** The name, exactly `main`.
3. **`()`.** The parameters, the inputs of the function. `main` takes none, so the parentheses are empty.
4. **`-> Unit`.** What the function gives back when it ends. `Unit` means nothing useful: `main` runs for what it does, not for a value.
5. **`uses @console: Console[print]`.** What the function may do outside the program: print. [Section 1.5](#s1-5) explains the line.
6. **`=`, then the body.** The **body** is the list of steps, each on its own line and indented by two spaces under `=`. The first lines, from `pub` to the `uses` line, are the function's **header**.
:::

The package's `ita.una` names the module `greeting` as its entry:

```una include="steps/08-greeting/ita.una" title="ita.una"
ita greeting
  version 0.1.0
  edition 0.5

run
  entry greeting
  grants
    console
```

`una run .` prints:

```text include="steps/08-greeting/expected/output.txt"
Good morning
The store is open
Today's special: desk lamps
```

### How `main` behaves

- **The steps run in order.** Each step runs to its end before the next one starts, from the top of the body to the bottom.
- **The program ends with `main`.** When the last step of `main` ends, the program ends.
- **`main` is found by its header.** `una run .` looks in the entry module for exactly `pub main() -> Unit`. A module without one may still check clean, since it may be meant for other modules to use, but `una run .` refuses to start it, and says that the module has no `pub main() -> Unit` to run. The same happens when `main` lacks `pub`.
- **The entry names the module.** The line `entry greeting` names the module `greeting`, the file `src/greeting.una`. A package has one entry, and so one `main` that `una run .` starts.

### When the program grows

`main` is where a run starts, not where all the work must be. As a program grows, its steps move into functions of their own, and `main` calls them in order, so that it reads like a table of contents: first the greeting, then the hours, then the offers. [Section 1.4](#s1-4) shows how to write such functions.

### Check yourself: `main`

The sign on a store's front door is printed by this program:

```una include="steps/09-door-sign/src/sign.una#main" title="src/sign.una"
--- Prints the sign for the front door, with an empty line between its two parts.
pub main() -> Unit
  uses @console: Console[print]
=
  @console.print("Welcome")
  @console.print("")
  @console.print("Open from 9:00 to 18:00")
  @console.print("Closed on public holidays")
```

What does `una run .` print?

:::answer Show the answer
```text include="steps/09-door-sign/expected/output.txt"
Welcome

Open from 9:00 to 18:00
Closed on public holidays
```

Four lines, in the order of the four steps. The second step prints an empty text, `""`, which is a line with nothing on it.
:::

## 1.4 Writing a function

### What a function is

A **function** is a named piece of a program. It may take inputs, it does its work, and it may give back a value when it is done. Think of a price lookup at a till: you give it a SKU, the code of a product, and it gives back the price. You need only its name, what to give it, and what it gives back; you do not need to know how it finds the price.

A function's inputs are its **parameters**, and what it gives back is its **result**. Using a function is a **call**: you write its name and, in parentheses, the values it should work with, its **arguments**. The code that makes the call is the **caller**, and the call stands for the result.

A **value** is one piece of data a program works with, such as the text `"Good morning"`. Every value has a **type**, the kind of value it is: a text in double quotes has the type `Text`. [Chapter 2](/learn/numbers/#s2-1) covers values and types in full, and [chapter 3](/learn/text-and-conditions/#s3-1) covers text.

### Why programs use functions

Here is a board by the entrance of a store, with the hours at the top and again at the bottom:

```una include="steps/10-repeated/src/board.una#main" title="src/board.una" verified="check, run"
--- Prints the board by the entrance: the hours at the top and again at the bottom.
pub main() -> Unit
  uses @console: Console[print]
=
  @console.print("Open today from 9:00 to 18:00")
  @console.print("Fresh stock: desk lamps and wool rugs")
  @console.print("The café opens at 10:00")
  @console.print("Open today from 9:00 to 18:00")
```

It works, but the hours are written twice. When the store changes its hours, you must change two lines, and a missed one prints two different hours on the same board. A function that gives back the hours writes them once:

```una include="steps/11-function/src/board.una" title="src/board.una" verified="check, run"
module board

--- When the store is open today.
pub opening_hours() -> Text = "Open today from 9:00 to 18:00"

--- Prints the board by the entrance: the hours at the top and again at the bottom.
pub main() -> Unit
  uses @console: Console[print]
=
  @console.print(opening_hours())
  @console.print("Fresh stock: desk lamps and wool rugs")
  @console.print("The café opens at 10:00")
  @console.print(opening_hours())
```

Both versions print the same board:

```text include="steps/11-function/expected/output.txt"
Open today from 9:00 to 18:00
Fresh stock: desk lamps and wool rugs
The café opens at 10:00
Open today from 9:00 to 18:00
```

Now the hours live in one place, under one name, `opening_hours`. A change there changes every line that uses it, and the name tells the reader what the text is.

### How to write a function

A function is a header and a body. The function `opening_hours` takes no parameters and gives back a text:

:::steps
```una include="steps/11-function/src/board.una#opening_hours" title="src/board.una"
--- When the store is open today.
pub opening_hours() -> Text = "Open today from 9:00 to 18:00"
```

1. **`pub`.** Public, as for `main`: other modules may call it. Leave it out, and only its own module can.
2. **`opening_hours`.** The name: small letters, digits and `_`, starting with a letter, with no `__` and no `_` at the end. A good name says what the result is.
3. **`()`.** The parameters, in parentheses. `()` means none.
4. **`-> Text`.** The type of the result: this function gives back a text.
5. **`= "Open today from 9:00 to 18:00"`.** The body: the value the function gives back.
:::

A call writes the name and the parentheses: `opening_hours()` stands for the text `"Open today from 9:00 to 18:00"`. The parentheses are needed even when there are no arguments. In `main`, `@console.print(opening_hours())` first calls `opening_hours`, then prints the text the call gives back.

### The forms of a function

The module `notices` has one function of each form, and a `main` that calls them:

```una include="steps/12-function-forms/src/notices.una" title="src/notices.una" verified="check, run"
module notices

--- When the store is open today: a function with no parameters, in the short form.
pub opening_hours() -> Text = "Open today from 9:00 to 18:00"

-- A private function: no `pub`, so only this module can call it.
cafe_hours() -> Text = "The café opens at 10:00"

--- Prints a heading and the notice under it: a function with two parameters, in the long
--- form, since its body has two steps.
pub section(heading: Text, notice: Text) -> Unit
  uses @console: Console[print]
=
  @console.print(heading)
  @console.print(notice)

--- Calls each function.
pub main() -> Unit
  uses @console: Console[print]
=
  section("Hours", notice: opening_hours())
  section("Café", notice: cafe_hours())
```

`una run .` prints:

```text include="steps/12-function-forms/expected/output.txt"
Hours
Open today from 9:00 to 18:00
Café
The café opens at 10:00
```

#### The short form: a body of one line

`opening_hours` has a body of one line, written on the header's line after `=`. This is the **short form**. Una asks for it whenever a function has no `uses` line and its body is one line: `una fmt .`, which lays code out the way Una expects, writes such a function this way.

#### Parameters, and labels at the call

`section(heading: Text, notice: Text)` takes two parameters, separated by a comma. Each is a name, `:` and a type. Inside the body, `heading` and `notice` stand for the arguments of the call.

A call with more than one argument names every argument after the first, with its parameter's name and `:`. The call `section("Hours", notice: opening_hours())` passes `"Hours"` as `heading`, since the first argument goes without its name, and the result of `opening_hours()` as `notice`. The name, the **label**, makes the call read the same a year from now, without a look at the header. One shorthand exists: an argument that is a name equal to its parameter's, such as `notice` for the parameter `notice`, counts as labeled ([section 6.1](/learn/functions/#s6-1)).

#### The long form: a body of several steps

`section` has a body of two steps, so it is written in the **long form**: the header, `=` alone on its line, then the body, indented two spaces. The steps run in order, as in `main`. A function with a `uses` line is always written in the long form.

#### A function that gives back nothing: `Unit`

`section` is called for what it does, printing two lines, not for a value, so its result type is `Unit`, as `main`'s is. A call of it stands on its own line in a body, as a step: `section("Café", notice: cafe_hours())`.

#### Public and private

`cafe_hours` has no `pub`, so it is **private**: only the module `notices` can call it. Keep a function private until another module needs it. Here a plain `--` comment says what it is; a doc comment would do too, but it matters most on a public function, whose readers see its header and not its body.

### How a call behaves

- **The arguments are worked out first.** In `section("Hours", notice: opening_hours())`, the call `opening_hours()` runs first, and its text becomes `notice`. Then the body of `section` runs.
- **The caller waits.** While `section` runs, `main` waits. When the body of `section` ends, `main` goes on with its next step.
- **A call gives back the type its header says.** `opening_hours()` is always a `Text`. Una checks the body against the header: change the body of `cafe_hours` to the number `10`, a value of type `Int`, the type of whole numbers ([chapter 2](/learn/numbers/)), and `una check .` reports:

```text include="steps/15-wrong-result/expected/rendered.txt#L1"
[U2001] Error: `cafe_hours` returns `Text`, found `Int`
```

- **Every parameter gets an argument.** Leave out the notice, `section(opening_hours())`, and the call is short of an argument:

```text include="steps/14-missing-argument/expected/rendered.txt#L1"
[U2001] Error: `section` is missing argument `notice`
```

- **The second argument carries its label.** Leave out `notice:`, as in `section("Hours", opening_hours())`, and `una check .` reports:

```text include="steps/13-missing-label/expected/rendered.txt"
[U2004] Error: argument 2 of `section` needs a label; only the first argument may go without one
    ╭─[ src/notices.una:21:20 ]
    │
 21 │   section("Hours", opening_hours())
    │                    ───────┬───────
    │                           ╰───────── argument 2 of `section` needs a label; only the first argument may go without one
    │
    │ Help: repair 1: label it `notice`; `section` takes `(heading: Text, notice: Text)`; `heading` and `notice` are both `Text`, so check which one this argument is; edit src/notices.una:21:20..21:35 to "notice: opening_hours()"
    │
    │ Note: run `una explain U2004` for an explanation
────╯
1 of 1 diagnostics have an edit that `una fix` applies (`una fix --dry-run` lists them)
```

The message says which argument needs a label, the second, and the `Help` line gives the exact repair: label it `notice`. It also shows the parameters of `section`, and since `heading` and `notice` are both `Text`, it asks you to check which one the argument is: the checker cannot tell a heading from a notice by their type.

### When to write a function

:::decide
**Which to use:**

| You want to… | Use |
| --- | --- |
| Use the same text in several places | a function that gives it back, such as `opening_hours()` |
| Give a few steps a name, and run them from several places | a function with a body of several steps, such as `section` |
| Keep a helper to its own module | a function without `pub` |
| Start the program | `pub main() -> Unit` in the entry module |
:::

### Check yourself: functions

The help desk of a store prints this:

```una include="steps/16-order-of-calls/src/desk.una" title="src/desk.una"
module desk

--- Where customers can ask a question.
pub help_desk() -> Text = "Ask at the help desk by the main door"

--- Prints a heading and the notice under it.
pub section(heading: Text, notice: Text) -> Unit
  uses @console: Console[print]
=
  @console.print(heading)
  @console.print(notice)

--- Prints two sections, with a line of its own between them.
pub main() -> Unit
  uses @console: Console[print]
=
  section("Questions", notice: help_desk())
  @console.print("Thank you for shopping with us")
  section("Lost something?", notice: help_desk())
```

What does `una run .` print?

:::answer Show the answer
```text include="steps/16-order-of-calls/expected/output.txt"
Questions
Ask at the help desk by the main door
Thank you for shopping with us
Lost something?
Ask at the help desk by the main door
```

`main` has three steps, run in order. The first and the last call `section`, which prints its heading and then its notice, the text `help_desk()` gives back. The step between them prints its own line. The same text appears twice, written once.
:::

## 1.5 Printing: the console, `print` and `uses`

### What the console is

The **console** is the channel of text between a program and the person who runs it. In a terminal, it is the window itself: what the program prints appears there, line after line, under the command that started it. Printing is the simplest way a program shows its results.

In Una the console is a **capability**: something outside the program that a function may use, with a set of **operations**, the actions it offers. The console's capability is `Console`, and its operation `print` writes one line of text. A function that may print says so in its header, with a `uses` line. This section shows that line in its simplest form; [chapter 12](/learn/capabilities/#s12-1) covers capabilities in full.

### Why a function says that it prints

Printing changes the world outside the program: a line appears on someone's screen. A function that only gives back a text changes nothing; you may call it as often as you like. Una keeps the two apart, in the header, where a reader looks first. A public function that prints says so with a `uses` line, and Una refuses a public function that prints without one. So a public function's header without `uses` promises that the function does nothing outside the program. A private function may leave its `uses` line out, and Una then works it out from the body ([section 6.3](/learn/functions/#s6-3)); this book always writes it, so that every header says what its function does.

### How to write `uses`

A `uses` line goes under the header, indented two spaces, before `=`. Here it is on two functions:

:::steps
```una include="steps/17-printing/src/signs.una" title="src/signs.una" verified="check, run"
module signs

--- Prints a line of dashes, to separate the parts of a sign.
pub rule() -> Unit
  uses @console: Console[print]
=
  @console.print("--------------------")

--- Prints the sign of the café, between two rules.
pub main() -> Unit
  uses @console: Console[print]
=
  rule()
  @console.print("The café opens at 10:00")
  rule()
```

1. **`uses`.** The keyword that starts the line.
2. **`@console`.** The name the body uses for the console. A name that starts with `@` always stands for a capability.
3. **`: Console`.** The capability: the console.
4. **`[print]`.** The operations the function may use, in brackets: here only `print`.
5. **`@console.print("The café opens at 10:00")`.** A call of the operation: the capability's name, a dot, the operation, and its argument in parentheses. The argument is the text to print.
6. **`rule()`.** `main` calls `rule`, which prints. A function that calls a function that prints also prints, so `main` has its own `uses` line too.
:::

A `uses` line is the code asking for the console. The run gets it when the package's manifest allows it: the line `console` under `grants` in the `run` section of `ita.una`, which every package of this chapter has. [Chapter 12](/learn/capabilities/#s12-2) covers grants, and the other ways a run gets the console.

`una run .` prints:

```text include="steps/17-printing/expected/output.txt"
--------------------
The café opens at 10:00
--------------------
```

### How printing behaves

- **One line per call.** Each call of `print` writes one line, and ends it, so the next call starts a new line.
- **In the order the steps run.** The lines appear in the order of the calls, as `main` and the functions it calls run them.
- **Exactly the text.** `print` writes the text as it is, spaces and every character included, such as `é`. `print("")` writes an empty line.
- **Only text.** `print` takes one value, a text. [Chapter 2](/learn/numbers/#s2-1) shows how to print a number.
- **No `uses`, no printing.** A public function that prints must have a `uses` line. Take it away from `rule`, and `una check .` reports:

```text include="steps/18-no-uses/expected/rendered.txt#L1-L6"
[U3004] Error: `@console` is used here, but this code declares no `uses`, so it is pure
   ╭─[ src/signs.una:4:22 ]
   │
 4 │ pub rule() -> Unit = @console.print("--------------------")
   │                      ────┬───
   │                          ╰───── `@console` is used here, but this code declares no `uses`, so it is pure
```

The function is **pure**: without `uses`, it may do nothing outside the program. The marks point at `@console`, the use that the header does not allow.

### When to print, and when to give back a text

:::decide
**Which to use:**

| You want to… | Use |
| --- | --- |
| Make a text the program shows | a function without `uses` that gives back a `Text` |
| Show a line to the person running the program | `@console.print(...)` in a function with `uses @console: Console[print]` |
| Print the same few lines from several places | a function with `uses` and a `Unit` result, such as `rule` |
| Let the run print | `console` under `grants` in `ita.una` |
:::

A function that gives back a text can be tested on its own, as [Testing it](#s1-7) shows, so the work of a program goes into such functions, and a few functions with `uses`, `main` first, print what they give back.

### Check yourself: printing

In this version, the public function `frame` calls `rule` twice. Does `una check .` pass?

```una include="steps/19-caller-no-uses/src/signs.una#frame" title="src/signs.una"
--- Prints a rule, twice.
pub frame() -> Unit
=
  rule()
  rule()
```

:::answer Show the answer
No:

```text include="steps/19-caller-no-uses/expected/rendered.txt#L1-L6"
[U3003] Error: `rule` uses `@console: Console[print]`, but this code declares no `uses`, so its effects would exceed its header
    ╭─[ src/signs.una:12:3 ]
    │
 12 │   rule()
    │   ───┬──
    │      ╰──── `rule` uses `@console: Console[print]`, but this code declares no `uses`, so its effects would exceed its header
```

There are two diagnostics, the same one for each call of `rule`; the first is shown. `rule` prints, so a call of it prints too. `frame` is public and has no `uses` line, so it may not print, and each call of `rule` in its body is `U3003`. The repair: give `frame` the line that `rule` has, `uses @console: Console[print]`, under its header. Then `frame` may print, and so must every function that calls it.
:::

## 1.6 Day-to-day: morning notices

### What the program must do

Every morning, when a store opens, a screen by the entrance shows the notices of the day, and the staff read them before the doors open. The notices are:

- the store's name, its address and a greeting;
- one part for each subject: the hours, the shipping cutoff, the offer of the day and the café, each a heading with its notice under it;
- where customers can ask a question, at the end.

A line of dashes separates the parts, so that a reader finds each one at a glance. The texts change often: the offer every day, the hours with the seasons. So each text should be written once, in a place with a name, and the code that prints should not need to change when a text does.

The program is one module, `morning`, in a package whose `ita.una` names it as the entry and grants the console:

```una include="day-to-day/ita.una" title="day-to-day/ita.una"
ita morning
  version 0.1.0
  edition 0.5

run
  entry morning
  grants
    console
```

### The notices, one function each

Each notice is a function that gives back its text:

```una include="day-to-day/src/morning.una#store_name..help_desk" title="day-to-day/src/morning.una" caption="the notices" verified="check"
--- The name of the store, the first line of the notices.
pub store_name() -> Text = "Harbor Street store"

--- Where the store is, under its name.
pub store_address() -> Text = "12 Harbor Street, by the ferry"

--- The greeting under the name.
pub greeting() -> Text = "Good morning"

--- When the store is open today.
pub opening_hours() -> Text = "Open today from 9:00 to 18:00"

--- Until when an order placed today ships today.
pub shipping_cutoff() -> Text = "Orders placed before 17:00 ship today"

--- Today's offer.
pub special() -> Text = "Today's special: desk lamps"

--- When the café inside the store opens.
pub cafe_hours() -> Text = "The café opens at 10:00"

--- Where customers can ask a question.
pub help_desk() -> Text = "Questions? Ask at the help desk by the main door"
```

Each has a doc comment that says what the text is for, a name that says what it holds, and the result type `Text`. None of them has a `uses` line: each only gives back a text, and prints nothing, so each is written in the short form, on one line.

This is the part of the program that changes from day to day. When the café changes its hours, one line changes, the body of `cafe_hours`, and every place that prints the café's hours prints the new ones. Since these functions print nothing, each one can also be tested on its own, as [Testing it](#s1-7) shows.

### Printing a part: `rule` and `section`

Two private functions print. `rule` prints the line of dashes, and `section` prints a heading, its notice and a rule:

```una include="day-to-day/src/morning.una#rule..section" title="day-to-day/src/morning.una" caption="the functions that print"
--- Prints a line of dashes, which separates the parts of the notices.
rule() -> Unit
  uses @console: Console[print]
=
  @console.print("------------------------------")

--- Prints a heading and the notice under it, then a rule.
section(heading: Text, notice: Text) -> Unit
  uses @console: Console[print]
=
  @console.print(heading)
  @console.print(notice)
  rule()
```

Both print: `section` prints two lines itself, and a third through `rule`. Both are private, so Una would accept them without a `uses` line and work it out from their bodies, but this book writes the line on every function that prints, so that its header says so. A function that calls `rule` prints too, so `section` holds the console as well. Both are written in the long form, as every function with a `uses` line is, and both give back `Unit`, since they are called for the lines they print.

Both are private, with no `pub`: only this module uses them. `section` takes two parameters, the heading and the notice, so every part of the notices is printed the same way. To change the look of every part, such as a rule of stars in place of dashes, you change one function.

### `main`

`main` prints the name, the address and the greeting, a rule, then one `section` for each subject, and the help desk last:

```una include="day-to-day/src/morning.una#main" title="day-to-day/src/morning.una" verified="check, run"
--- Prints the morning notices.
pub main() -> Unit
  uses @console: Console[print]
=
  @console.print(store_name())
  @console.print(store_address())
  @console.print(greeting())
  rule()
  section("Hours", notice: opening_hours())
  section("Shipping", notice: shipping_cutoff())
  section("Offer", notice: special())
  section("Café", notice: cafe_hours())
  @console.print(help_desk())
```

Its steps run in order, from the top. The first three print texts that functions give back; `rule()` prints the first line of dashes; each `section` prints one part. Each call of `section` labels its second argument, `notice:`, and the argument is a call: `opening_hours()` runs first, and its text becomes the notice.

`main` reads like the notices themselves: a reader sees the order of the parts without reading how a part is printed, and adds a part with one line. The texts live in the notice functions, the layout in `rule` and `section`, and the order in `main`: each kind of change has one place.

### Running it

In the `day-to-day` directory:

```sh
una check .
una run .
```

`una check .` prints nothing, and `una run .` prints the notices:

```text include="day-to-day/expected/output.txt"
Harbor Street store
12 Harbor Street, by the ferry
Good morning
------------------------------
Hours
Open today from 9:00 to 18:00
------------------------------
Shipping
Orders placed before 17:00 ship today
------------------------------
Offer
Today's special: desk lamps
------------------------------
Café
The café opens at 10:00
------------------------------
Questions? Ask at the help desk by the main door
```

### The whole program

The whole file, to read in one piece or to copy:

```una include="day-to-day/src/morning.una" title="day-to-day/src/morning.una" caption="the whole program" verified="check, run, test"
module morning

-- The notices that the console of the store prints each morning, when the store opens.

--- The name of the store, the first line of the notices.
pub store_name() -> Text = "Harbor Street store"

--- Where the store is, under its name.
pub store_address() -> Text = "12 Harbor Street, by the ferry"

--- The greeting under the name.
pub greeting() -> Text = "Good morning"

--- When the store is open today.
pub opening_hours() -> Text = "Open today from 9:00 to 18:00"

--- Until when an order placed today ships today.
pub shipping_cutoff() -> Text = "Orders placed before 17:00 ship today"

--- Today's offer.
pub special() -> Text = "Today's special: desk lamps"

--- When the café inside the store opens.
pub cafe_hours() -> Text = "The café opens at 10:00"

--- Where customers can ask a question.
pub help_desk() -> Text = "Questions? Ask at the help desk by the main door"

--- Prints a line of dashes, which separates the parts of the notices.
rule() -> Unit
  uses @console: Console[print]
=
  @console.print("------------------------------")

--- Prints a heading and the notice under it, then a rule.
section(heading: Text, notice: Text) -> Unit
  uses @console: Console[print]
=
  @console.print(heading)
  @console.print(notice)
  rule()

--- Prints the morning notices.
pub main() -> Unit
  uses @console: Console[print]
=
  @console.print(store_name())
  @console.print(store_address())
  @console.print(greeting())
  rule()
  section("Hours", notice: opening_hours())
  section("Shipping", notice: shipping_cutoff())
  section("Offer", notice: special())
  section("Café", notice: cafe_hours())
  @console.print(help_desk())

test "the notices start with the store's name"
  do store_name()
  expect result == "Harbor Street store"

test "the address gives the street"
  do store_address()
  expect result == "12 Harbor Street, by the ferry"

test "the greeting is for the morning"
  do greeting()
  expect result == "Good morning"

test "the hours give the opening and the closing time"
  do opening_hours()
  expect result == "Open today from 9:00 to 18:00"

test "the cutoff names the hour"
  do shipping_cutoff()
  expect result == "Orders placed before 17:00 ship today"

test "the offer names what is on sale"
  do special()
  expect result == "Today's special: desk lamps"

test "the café keeps its own hours"
  do cafe_hours()
  expect result == "The café opens at 10:00"

test "the help desk says where to go"
  do help_desk()
  expect result == "Questions? Ask at the help desk by the main door"
```

## 1.7 Testing it

### What a test is

A **test** is a check that lives next to the code: it calls a function and says what the call must give back. `una test .` runs every test of the package and reports each one. The morning notices have one test per notice:

```una include="day-to-day/src/morning.una#L57-L63" title="day-to-day/src/morning.una" caption="the first two tests"
test "the notices start with the store's name"
  do store_name()
  expect result == "Harbor Street store"

test "the address gives the street"
  do store_address()
  expect result == "12 Harbor Street, by the ferry"
```

Each test has three lines:

1. **`test "…"`.** The keyword `test` and a sentence that says what the test shows. It names the test in the report.
2. **`do greeting()`.** The call to make, indented two spaces.
3. **`expect result == "Good morning"`.** What must hold afterwards: `result` stands for what the call gave back, and `==` means "is equal to".

This is the simplest form of a test. [Chapter 14](/learn/testing/#s14-1) covers tests in full.

### One test per notice

Every function that gives back a text has a test that states the exact text. A test of the whole text catches a change of one character, such as a missing space, which is easy to miss when you read the output.

### Running the tests

In the `day-to-day` directory, `una test .` checks the package first, then runs the tests:

```text include="day-to-day/expected/commands/test.txt#L2-L11"
test morning "the notices start with the store's name" ... ok
test morning "the address gives the street" ... ok
test morning "the greeting is for the morning" ... ok
test morning "the hours give the opening and the closing time" ... ok
test morning "the cutoff names the hour" ... ok
test morning "the offer names what is on sale" ... ok
test morning "the café keeps its own hours" ... ok
test morning "the help desk says where to go" ... ok

8 tests: 8 passed, 0 failed
```

Each test takes one line of the report, and the last line counts them: `8 tests: 8 passed, 0 failed`. When a test fails, its line says `FAILED`, with the line of the `expect` and the value `result` had; the exercises of [Exercises](#s1-9) start from such a report.

### What the tests leave out: the printing functions

The tests do not call `main`, `section` or `rule`. These functions print, and a test of a function that prints needs a stand-in for the console, which [chapter 14](/learn/testing/#s14-3) shows. The printing functions here only print what the tested functions give back, so the tests pin the text of each notice: a changed hour or a missing space fails one. They do not check the order of the notices, their headings, or the lines of dashes between them; only the printed output shows those.

## 1.8 Common mistakes

Each mistake is a small change to `day-to-day/src/morning.una`, followed by what `una check .` reports. Read each diagnostic as [If `una check` finds a mistake](#if-una-check-finds-a-mistake) shows: the message, then the place, then the help.

### Single quotes (U0001)

:::mistake
Write a text between single quotes:

```diff include="day-to-day..mistakes/1:src/morning.una" context="1"
--- a/src/morning.una
+++ b/src/morning.una
@@ -50,3 +50,3 @@
   rule()
-  section("Hours", notice: opening_hours())
+  section('Hours', notice: opening_hours())
   section("Shipping", notice: shipping_cutoff())
```

```text include="mistakes/1/expected/rendered.txt#L1-L9"
[U0001] Error: invalid character `'`; text literals use double quotes
    ╭─[ src/morning.una:51:11 ]
    │
 51 │   section('Hours', notice: opening_hours())
    │           ┬
    │           ╰── invalid character `'`; text literals use double quotes
    │
    │ Note: run `una explain U0001` for an explanation
────╯
```

*Why:* a text in Una is written between double quotes, `"`. A single quote, `'`, is not a character the language uses outside a text, so the check reports it, once for each quote: the two diagnostics point at columns 11 and 17 of the same line. Curly quotes, `“` and `”`, which some editors type in place of `"`, give the same code.

*Fix:* write `"Hours"`, with the straight double quote of your keyboard. See [U0001](/docs/errors/U0001/).
:::

### A comment with `//` (U0101)

:::mistake
Start a comment with `//`, as some other languages do:

```diff include="day-to-day..mistakes/2:src/morning.una" context="1"
--- a/src/morning.una
+++ b/src/morning.una
@@ -2,3 +2,3 @@
 
--- The notices that the console of the store prints each morning, when the store opens.
+// The notices that the console of the store prints each morning, when the store opens.
 
```

```text include="mistakes/2/expected/rendered.txt#L1"
[U0101] Error: unexpected `/`, expected a declaration
```

*Why:* in Una a comment starts with `--`. `//` is not a comment, so the check reads the line as code. Outside a function, a module holds only declarations, such as functions, so the check expected a declaration and found `/` instead. The marks point at the first `/`, in column 1.

*Fix:* write `--` at the start of the comment. See [U0101](/docs/errors/U0101/).
:::

### A public function that prints without `uses` (U3004)

:::mistake
Make `rule` public and write it on one line, without its `uses` line:

```diff include="day-to-day..mistakes/3:src/morning.una" context="1"
--- a/src/morning.una
+++ b/src/morning.una
@@ -29,6 +29,3 @@
 --- Prints a line of dashes, which separates the parts of the notices.
-rule() -> Unit
-  uses @console: Console[print]
-=
-  @console.print("------------------------------")
+pub rule() -> Unit = @console.print("------------------------------")
 
```

```text include="mistakes/3/expected/rendered.txt#L1-L6"
[U3004] Error: `@console` is used here, but this code declares no `uses`, so it is pure
    ╭─[ src/morning.una:30:22 ]
    │
 30 │ pub rule() -> Unit = @console.print("------------------------------")
    │                      ────┬───
    │                          ╰───── `@console` is used here, but this code declares no `uses`, so it is pure
```

*Why:* a public function without a `uses` line is **pure**: it may do nothing outside the program. Printing is something outside the program, so the marks point at `@console`, the use the header does not allow. The private `rule` of the program could leave the line out, but a public one cannot.

*Fix:* give the header its `uses` line back, `uses @console: Console[print]`, with `=` and the body on lines of their own, or keep `rule` private. See [U3004](/docs/errors/U3004/).
:::

### A module named unlike its file (U1008)

:::mistake
Rename the module, but not its file:

```diff include="day-to-day..mistakes/4:src/morning.una" context="1"
--- a/src/morning.una
+++ b/src/morning.una
@@ -1,2 +1,2 @@
-module morning
+module notices
 
```

```text include="mistakes/4/expected/rendered.txt#L1-L10"
[U7008] Error: `run entry` `morning` is not a module of this package
   ╭─[ ita.una:6:9 ]
   │
 6 │   entry morning
   │         ───┬───
   │            ╰───── `run entry` `morning` is not a module of this package
   │
   │ Note: run `una explain U7008` for an explanation
───╯
[U1008] Error: module `notices` is in `src/morning.una`, which must hold module `morning`
```

*Why:* the file `src/morning.una` must hold the module `morning`: `una` finds a module from its file, and a file from its module, so the two names must agree. The check reports the mismatch as U1008, at the module line. U7008 comes first, at the manifest: `entry morning` in `ita.una` names the module `morning`, which the package no longer has.

*Fix:* write `module morning`. To rename the module, rename the file and the `entry` in `ita.una` with it. See [U1008](/docs/errors/U1008/).
:::

### Indenting by four spaces (U0003)

:::mistake
Indent a step of a body by four spaces:

```diff include="day-to-day..mistakes/5:src/morning.una" context="1"
--- a/src/morning.una
+++ b/src/morning.una
@@ -38,3 +38,3 @@
 =
-  @console.print(heading)
+    @console.print(heading)
   @console.print(notice)
```

```text include="mistakes/5/expected/rendered.txt#L1-L10"
[U0003] Error: inconsistent indentation of 4 spaces; expected 0 or 2
    ╭─[ src/morning.una:39:1 ]
    │
 39 │     @console.print(heading)
    │ ──┬─
    │   ╰─── inconsistent indentation of 4 spaces; expected 0 or 2
    │
    │ Help 1: repair 1: indent with 2 spaces; edit src/morning.una:39:1..39:5 to "  "
    │
    │ Help 2: repair 2: remove the indentation; edit src/morning.una:39:1..39:5 to ""
```

*Why:* Una indents by two spaces, always: a body's steps by two, and nothing deeper in this chapter. A line indented by four belongs to no level the check knows, so it reports the line and offers two repairs, since it cannot tell which level you meant.

*Fix:* indent by two spaces, as the first repair says. Many code editors insert four spaces for the [[Tab]] key; set yours to two. See [U0003](/docs/errors/U0003/).
:::

### A second argument without its label (U2004)

:::mistake
Leave out the label of `section`'s second argument:

```diff include="day-to-day..mistakes/6:src/morning.una" context="1"
--- a/src/morning.una
+++ b/src/morning.una
@@ -50,3 +50,3 @@
   rule()
-  section("Hours", notice: opening_hours())
+  section("Hours", opening_hours())
   section("Shipping", notice: shipping_cutoff())
```

```text include="mistakes/6/expected/rendered.txt#L1"
[U2004] Error: argument 2 of `section` needs a label; only the first argument may go without one
```

*Why:* every argument after the first carries its parameter's name, so that a call says what each value is. Here the second argument, `opening_hours()`, is a call, not the name `notice`, so it is not labeled. The message names the argument by its place, 2, and the function, `section`.

*Fix:* write `notice: opening_hours()`, as the `Help` line of the diagnostic says, or let `una fix .` make that edit. See [U2004](/docs/errors/U2004/).
:::

## 1.9 Exercises

The exercises come with the chapter's download, `01-hello.tar.gz`, which holds every package of this chapter, each ready to check and run. Each exercise starts from `exercises/N/start`: the day-to-day program with the exercise's test added, and, when the exercise asks for a new function, a **stub** of it: its header with a body that gives back a **placeholder**, the empty text `""`. `una test .` fails there until the exercise is done. Work in this order:

1. Read the test: it says what the function must give back.
2. Change the code.
3. Run `una check .`, and fix what it reports.
4. Run `una test .` until every test passes, then `una run .` to see the notices.

### Exercise 1: the help desk moves

::::exercise
The help desk moves next to the café. The test of `help_desk` has already been changed to the new text:

```una include="exercises/1/start/src/morning.una#L85-L87" title="exercises/1/start/src/morning.una"
test "the help desk says where to go"
  do help_desk()
  expect result == "Questions? Ask at the help desk by the café"
```

Change `help_desk` so that the test passes.

:::hint
*Hint:* only the text in the body of `help_desk` changes. Copy the new text from the test, so that not one character differs.
:::

Check your answer with `una test .`. On the start package it reports:

```text include="exercises/1/start/expected/commands/test.txt#L9-L13"
test morning "the help desk says where to go" ... FAILED
  src/morning.una:87: expect result == "Questions? Ask at the help desk by the café"
  it is false, with `result` = `"Questions? Ask at the help desk by the main door"`

8 tests: 7 passed, 1 failed
```

:::answer Answer (*check, run, test*; `exercises/1/answer`).
Give `help_desk` the new text:

```diff include="exercises/1/start..exercises/1/answer:src/morning.una" context="1" title="src/morning.una"
--- a/src/morning.una
+++ b/src/morning.una
@@ -26,3 +26,3 @@
 --- Where customers can ask a question.
-pub help_desk() -> Text = "Questions? Ask at the help desk by the main door"
+pub help_desk() -> Text = "Questions? Ask at the help desk by the café"
 
```

The test states the new text, the function gives it back, and `main` prints it without a change of its own.
:::
::::

### Exercise 2: a notice for returns

::::exercise
Add a part for returns. Write `returns_policy()`, which gives back `Returns are free within 30 days`, and print it in `main` under the heading `Returns`, after the café. The start package ends with:

```una include="exercises/2/start/src/morning.una#L89-L94" title="exercises/2/start/src/morning.una"
--- How long customers have to bring an item back.
pub returns_policy() -> Text = ""

test "returns are free for 30 days"
  do returns_policy()
  expect result == "Returns are free within 30 days"
```

:::hint
*Hint:* the body of `returns_policy` is its text, as for the other notices. In `main`, add one call of `section`, written as the one for the café is.
:::

Check your answer with `una test .`, then `una run .` for the new part.

:::answer Answer (*check, run, test*; `exercises/2/answer`).
Give `returns_policy` its text, and print it in `main`:

```diff include="exercises/2/start..exercises/2/answer:src/morning.una" context="1" title="src/morning.una"
--- a/src/morning.una
+++ b/src/morning.una
@@ -54,2 +54,3 @@
   section("Café", notice: cafe_hours())
+  section("Returns", notice: returns_policy())
   @console.print(help_desk())
@@ -89,3 +90,3 @@
 --- How long customers have to bring an item back.
-pub returns_policy() -> Text = ""
+pub returns_policy() -> Text = "Returns are free within 30 days"
 
```

The new part prints its heading, its notice and a rule, like every other part, since `section` does the printing.
:::
::::

### Exercise 3: Sunday hours that follow the week

::::exercise
On Sundays the store keeps the hours of every other day. Write `sunday_hours()` so that it always gives back what `opening_hours()` gives back, even after the hours change, and print it in `main` under the heading `Sundays`, after the hours. The start package ends with:

```una include="exercises/3/start/src/morning.una#L89-L94" title="exercises/3/start/src/morning.una"
--- When the store is open on Sundays: the same hours as every other day.
pub sunday_hours() -> Text = ""

test "Sundays keep the hours of every other day"
  do sunday_hours()
  expect result == opening_hours()
```

:::hint
*Hint:* the test compares with `opening_hours()`, not with a text. Copying the text into `sunday_hours` passes it today, but not after the hours change. A call stands for the value it gives back, so a function's body may be a call of another function that gives back the same type.
:::

Check your answer with `una test .`, then `una run .`.

:::answer Answer (*check, run, test*; `exercises/3/answer`).
Make the body of `sunday_hours` a call of `opening_hours`, and print it in `main`:

```diff include="exercises/3/start..exercises/3/answer:src/morning.una" context="1" title="src/morning.una"
--- a/src/morning.una
+++ b/src/morning.una
@@ -51,2 +51,3 @@
   section("Hours", notice: opening_hours())
+  section("Sundays", notice: sunday_hours())
   section("Shipping", notice: shipping_cutoff())
@@ -89,3 +90,3 @@
 --- When the store is open on Sundays: the same hours as every other day.
-pub sunday_hours() -> Text = ""
+pub sunday_hours() -> Text = opening_hours()
 
```

The hours are still written once, in `opening_hours`. When they change, the Sunday line changes with them.
:::
::::

## 1.10 Recap and reference

### With your agent

:::agents
The loop for this chapter: `una --json check .`, then `una fix .` for the repairs it applies, then `una test .`. U0003, U1001 (when it can name the operation meant), U1008 and U2004 carry exact edits, which `una fix` applies. U0001, U0101 and U2001 depend on intent: the agent reads the message and writes the change.

A rule to paste into the agent's instructions: *a package is `ita.una` (edition `0.5`), `ita.lock` and `src/<module>.una` with a matching `module` line; a function that prints declares `uses @console: Console[print]`; never add a `uses` line or a grant without asking.*

Not for the agent to decide alone: the repairs of U3003 and U3004 add a `uses` line, which lets the function, and every function that calls it, print. `una fix` never applies them. U3003's repair has an edit, so `una fix` lists it as skipped, once for each call of `rule`, and says why; U3004's has none, so nothing is listed:

```text include="steps/19-caller-no-uses/expected/commands/fix.txt"
$ una fix --dry-run .
skipped src/signs.una:10:20 U3003 declare `uses @console: Console[print]` in the header: widens authority
skipped src/signs.una:10:20 U3003 declare `uses @console: Console[print]` in the header: widens authority
```

What you review: every new or changed `uses` line in a header, and the `grants` of `run` in `ita.una`. `una report .` lists what each function may do:

```text include="day-to-day/expected/commands/report.txt#L8-L11"
authority:
  morning.main (pub): @console: Console[print]
  morning.rule (private): @console: Console[print]
  morning.section (private): @console: Console[print]
```

The work is done when `una check .` and `una test .` pass with no header widened that you did not approve. U3003, as the agent reads it in `una --json check .`:

```json include="steps/19-caller-no-uses/expected/commands/json.txt#L2"
{"schema":"una.diagnostics/1","diagnostics":[{"schema":"una.diagnostic/1","code":"U3003","severity":"error","domain":"authority","message":"`rule` uses `@console: Console[print]`, but this code declares no `uses`, so its effects would exceed its header","primary":{"file":"src/signs.una","start":{"line":12,"col":3},"end":{"line":12,"col":9}},"related":[],"repairs":[{"rank":1,"escape_cost":0,"widens":{"kind":"authority","cost":"the function then holds this authority, and every caller must hold it too: check that the operation belongs to this function's job"},"description":"declare `uses @console: Console[print]` in the header","edit":{"file":"src/signs.una","start":{"line":10,"col":20},"end":{"line":10,"col":20},"replacement":"\n  uses @console: Console[print]"}}],"explain":"una explain U3003"},{"schema":"una.diagnostic/1","code":"U3003","severity":"error","domain":"authority","message":"`rule` uses `@console: Console[print]`, but this code declares no `uses`, so its effects would exceed its header","primary":{"file":"src/signs.una","start":{"line":13,"col":3},"end":{"line":13,"col":9}},"related":[],"repairs":[{"rank":1,"escape_cost":0,"widens":{"kind":"authority","cost":"the function then holds this authority, and every caller must hold it too: check that the operation belongs to this function's job"},"description":"declare `uses @console: Console[print]` in the header","edit":{"file":"src/signs.una","start":{"line":10,"col":20},"end":{"line":10,"col":20},"replacement":"\n  uses @console: Console[print]"}}],"explain":"una explain U3003"}],"fixable":0}
```
:::

### Recap

:::recap
- A package is `ita.una`, `ita.lock` and modules under `src/`; `una ita lock` writes the lock, `una check .` checks, and `una run .` runs.
- The file `src/morning.una` holds the module `morning`, and its first line says `module morning`.
- A run starts at `pub main() -> Unit` of the `entry` module, and runs its steps in order.
- A function is a header, `=`, and a body: one line in the short form, several steps in the long form.
- Every argument after the first carries its label, or is a name equal to its parameter's: `section("Hours", notice: opening_hours())`.
- A public function that prints says so, `uses @console: Console[print]`, and so does every public function that calls it; the run grants `console` in `ita.una`.
- Comments start with `--`; doc comments, `---`, document the declaration under them.
- A test calls a function and states its result: `do greeting()`, then `expect result == "Good morning"`.
:::

### Reference

:::reference
- Start: [install](/docs/get-started/#1-install), [get started](/docs/get-started/)
- Construct pages: [source files, comments and literals](/docs/language/lexical-structure/), [functions](/docs/language/functions/), [`uses`](/docs/language/capabilities/uses/), [host capabilities and grants](/docs/language/capabilities/host/), [`test`](/docs/language/examples/test/)
- Configuration: [`ita.una`](/docs/configure/ita/manifest/), [`ita.lock`](/docs/configure/ita/lock/), [`una ita lock`](/docs/configure/ita/commands/), [editions](/docs/configure/package/edition/)
- Commands: [`una check`](/docs/cli/check/), [`una run`](/docs/cli/run/), [`una test`](/docs/cli/test/), [`una fmt`](/docs/cli/fmt/), [`una fix`](/docs/cli/fix/), [`una explain`](/docs/cli/explain/)
- Standard library: [the host capabilities](/docs/std/) (`Console`, `print`)
- Diagnostics: [U0001](/docs/errors/U0001/), [U0003](/docs/errors/U0003/), [U0101](/docs/errors/U0101/), [U1001](/docs/errors/U1001/), [U1002](/docs/errors/U1002/), [U1008](/docs/errors/U1008/), [U2001](/docs/errors/U2001/), [U2004](/docs/errors/U2004/), [U3003](/docs/errors/U3003/), [U3004](/docs/errors/U3004/), [U7008](/docs/errors/U7008/), [U7009](/docs/errors/U7009/)
- Specification: [lexical structure](/docs/spec/01-lexical-structure/), [functions and contracts](/docs/spec/04-functions-and-contracts/), [capabilities and effects](/docs/spec/05-capabilities-and-effects/), [requirements and examples](/docs/spec/08-requirements-and-examples/), [diagnostics and the command line](/docs/spec/13-diagnostics-and-abi/)
:::
