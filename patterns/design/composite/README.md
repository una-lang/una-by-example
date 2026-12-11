---
pattern: 1
title: Composite
summary: A tree mixes single items and groups of items, and code should ask the same question of either without caring which one it holds.
editions: ["0.5"]
codes: [U5001]
---

# Composite

A file and a directory are two variants of one kind, and one recursive function answers for both, with a promise that holds at every depth.

## The problem

A tool shows how much disk space a project takes, as `du` does. A project is a tree: a directory holds files and other directories, to any depth. The question is the same for a single file and for a whole directory: how many bytes does it hold, and how much space does it take on the disk? The disk hands out space in blocks, so the second answer is never smaller than the first, and the tool should be able to rely on that for any tree it is given.

## How it works

A composite builds a tree in which a group holds items and other groups, and lets code ask the same question of a single item and of a whole group. The answer for a group is made from the answers of what it holds, to any depth. Reach for it when the data is a part-whole tree and most questions about it add up over the parts. When the data is flat, a list and a loop are enough. When many different questions are asked of the same tree, [Visitor](/patterns/design/visitor/) keeps each question in one place.

The program builds one project tree, and `usage` answers for each node, a directory by adding up its entries and its own block:

```mermaid
flowchart TD
    accTitle: The project tree the program builds, with what each node holds and the space it takes. A file takes its bytes rounded up to blocks of 4096, and a directory takes its own block and what its entries take
    P["project/: 50360 bytes, 76K on the disk"]
    S["src/: 19160 bytes, 28K"]
    D["docs/: 30000 bytes, 40K"]
    RM["File README.md: 1200 bytes, 4096 allocated"]
    P --> S
    P --> D
    P --> RM
    S --> M["File main.una: 5210 bytes, 8192 allocated"]
    S --> PA["File parse.una: 13950 bytes, 16384 allocated"]
    D --> G["File guide.md: 30000 bytes, 32768 allocated"]
    D --> DR["drafts/: 0 bytes, 4K, its own block only"]
```

The textbook form gives leaves and groups a shared interface implemented by two classes; here they are two variants of one kind, and one function decides by `when` which one it holds.

## Una's form

The tree is a sum kind with two variants. A directory holds a list of the same kind, so a directory can hold files and directories alike:

```una include="program/src/disk.una#Node"
--- A file, or a directory that holds any number of files and directories.
pub kind Node = File(name: Text, bytes: Nat) | Dir(name: Text, entries: List[Node])
```

Una has no base class for leaves and groups to share, and needs none: one function decides by `when` which variant it holds. For a file it rounds the bytes up to whole blocks. For a directory it takes the directory's own block, then asks each entry the same question, whatever the entry is.

What makes the form Una's own is the promise about the answer. It is a refinement of the kind of the answer, not a comment:

```una include="program/src/disk.una#Footprint..Usage"
--- What a tree holds, and the space it takes on the disk.
pub kind Footprint
  bytes: Nat
  allocated: Nat

--- A footprint whose space on the disk is at least what it holds.
pub kind Usage = Footprint where it.allocated >= it.bytes
```

Every value of `Usage` must satisfy its `where` clause, so the verifier checks it wherever one is made: in the file arm, and at every step of the loop that adds up a directory. Since the loop's running total is declared `Usage`, the clause is also what the loop keeps from one entry to the next. [Kinds](/learn/kinds/), [choices](/learn/choices/), [loops](/learn/loops/) and [contracts](/learn/contracts/) are the chapters behind this page. The [Visitor](/patterns/design/visitor/) page shows the same kind of tree with a fixed number of branches per node; here a node has any number.

## The program

```una title="program/src/disk.una" verified="check, run, test" include="program/src/disk.una"
module disk

--- The disk hands out space in blocks of this many bytes, and a directory's own list of
--- entries takes one block.
const block: Nat = 4096

--- Space is shown in units of this many bytes, as `du -k` shows it.
const kib: Nat = 1024

--- A file, or a directory that holds any number of files and directories.
pub kind Node = File(name: Text, bytes: Nat) | Dir(name: Text, entries: List[Node])

--- What a tree holds, and the space it takes on the disk.
pub kind Footprint
  bytes: Nat
  allocated: Nat

--- A footprint whose space on the disk is at least what it holds.
pub kind Usage = Footprint where it.allocated >= it.bytes

--- The bytes rounded up to whole blocks.
whole_blocks(bytes: Nat) -> Nat
  ensures result >= bytes and result < bytes + block
=
  (bytes + block - 1) / block * block

--- What a file or a whole directory holds, and the space it takes. A file takes whole
--- blocks; a directory takes its own block and what its entries take. Prints a line for each
--- directory on the way, deepest first, as `du` does.
pub usage(node: Node, path: Text) -> Usage
  uses @console: Console[print]
=
  when node
    is File(bytes) -> Footprint(bytes, allocated: whole_blocks(bytes))
    is Dir(name, entries) ->
      const here = "{path}{name}/"
      var total: Usage = Footprint(bytes: 0, allocated: block)
      for entry in entries
        const part = usage(entry, path: here)
        total = Footprint(bytes: total.bytes + part.bytes,
          allocated: total.allocated + part.allocated
        )
      @console.print("{total.allocated / kib}K\t{total.bytes}\t{here}")
      total

pub main() -> Unit
  uses @console: Console[print]
=
  const src = Dir(name: "src",
    entries: [File(name: "main.una", bytes: 5210), File(name: "parse.una", bytes: 13950)]
  )
  const docs = Dir(name: "docs",
    entries: [File(name: "guide.md", bytes: 30000), Dir(name: "drafts", entries: [])]
  )
  const project = Dir(name: "project", entries: [src, docs, File(name: "README.md", bytes: 1200)])
  const total = usage(project, path: "")
  @console.print("total: {total.bytes} bytes, {total.allocated} on the disk")

--- A console that prints nothing: for tests.
handler quiet() for Console
  op print(line) = unit

test "a one-byte file takes a whole block"
  given @console = quiet()
  do usage(File(name: "notes.txt", bytes: 1), path: "").allocated
  expect result == 4096

test "a file of exactly one block takes one block"
  given @console = quiet()
  do usage(File(name: "page.bin", bytes: 4096), path: "").allocated
  expect result == 4096

test "an empty directory takes its own block"
  given @console = quiet()
  do usage(Dir(name: "drafts", entries: []), path: "").allocated
  expect result == 4096

test "a directory adds up what it holds, at every depth"
  given @console = quiet()
  do usage(Dir(name: "site",
      entries: [File(name: "index.html", bytes: 10),
        Dir(name: "images", entries: [File(name: "logo.png", bytes: 5000)])
      ]
    ), path: "").allocated
  expect result == 20480
```

`una run .` prints a line for each directory, deepest first, with the space it takes, the bytes it holds and its path, then the totals:

```text include="program/expected/output.txt"
28K	19160	project/src/
4K	0	project/docs/drafts/
40K	30000	project/docs/
76K	50360	project/
total: 50360 bytes, 77824 on the disk
```

Three things to read in it:

- `usage` has one arm per variant, and the `Dir` arm calls `usage` on each entry without knowing whether it is a file or a directory. A new kind of entry would be a new variant, and the checker would point at the `when` that does not handle it.
- `whole_blocks` rounds up by a formula, `(bytes + block - 1) / block * block`, and promises that the result is at least `bytes` and less than one block more. The proof of `Usage` in the file arm rests on that promise alone.
- The directory `drafts` holds nothing and still takes one block, the block of its own list of entries.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test disk "a one-byte file takes a whole block" ... ok
test disk "a file of exactly one block takes one block" ... ok
test disk "an empty directory takes its own block" ... ok
test disk "a directory adds up what it holds, at every depth" ... ok

4 tests: 4 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| Rounding up to whole blocks never gives less than the bytes, nor a whole block more | proven | The `ensures` of `whole_blocks`. |
| Every file and every directory, at any depth, takes at least as much space as it holds | proven | The `where` clause of `Usage`, at the file arm, at the start of each directory and at each step of its loop, with the recursive call assumed to keep it. |
| `usage` handles both kinds of entry | proven | A rule of the checker: a `when` over a sum kind with no `else` names every variant. |
| `usage` may print and do nothing else | proven | Its header declares `Console[print]` and nothing else. |
| The walk ends | not checked | Termination is not checked. It does end: each call is on an entry of the directory, and a value of a kind is a finite tree. |
| The sizes are the expected ones for the trees the tests name | tested | Four tests. |
| The sizes match a real disk | assumed | The block of 4096 bytes and the block per directory are a common layout, not a fact this program reads from a disk. |

Round down instead of up, and the promise of `whole_blocks` is broken:

```diff include="program..refused/1:src/disk.una"
--- a/src/disk.una
+++ b/src/disk.una
@@ -22,7 +22,7 @@
 whole_blocks(bytes: Nat) -> Nat
   ensures result >= bytes and result < bytes + block
 =
-  (bytes + block - 1) / block * block
+  bytes / block * block
 
 --- What a file or a whole directory holds, and the space it takes. A file takes whole
 --- blocks; a directory takes its own block and what its entries take. Prints a line for each
```

`una check .` answers with [U5001](/docs/errors/U5001/). The counterexample is a file of one byte, which would take no space at all:

```text include="refused/1/expected/rendered.txt"
[U5001] Error: postcondition of `whole_blocks` is refuted
    ╭─[ src/disk.una:25:3 ]
    │
 23 │   ensures result >= bytes and result < bytes + block
    │           ─────────────────────┬────────────────────
    │                                ╰────────────────────── ensures clause
    │
 25 │   bytes / block * block
    │   ──────────┬──────────
    │             ╰──────────── postcondition of `whole_blocks` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `result >= bytes and result < bytes + block` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-41f614d1ac1d (postcondition) is refuted: result >= bytes and result < bytes + block
    │
    │ Note 2: counterexample: bytes = 1, result = 0
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

Count one block for each entry of a directory, as if every file fit in a block, and the promise about the directory is broken:

```diff include="program..refused/2:src/disk.una"
--- a/src/disk.una
+++ b/src/disk.una
@@ -37,9 +37,7 @@
       var total: Usage = Footprint(bytes: 0, allocated: block)
       for entry in entries
         const part = usage(entry, path: here)
-        total = Footprint(bytes: total.bytes + part.bytes,
-          allocated: total.allocated + part.allocated
-        )
+        total = Footprint(bytes: total.bytes + part.bytes, allocated: total.allocated + block)
       @console.print("{total.allocated / kib}K\t{total.bytes}\t{here}")
       total
 
```

`una check .` answers with [U5001](/docs/errors/U5001/), at the step of the loop. In the counterexample, an entry that holds 8193 bytes is counted as one block. The values are the solver's, not those of a run:

```text include="refused/2/expected/rendered.txt"
[U5001] Error: refinement `Footprint(bytes: total.bytes + part.bytes, allocated: total.allocated + block).allocated >= Footprint(bytes: total.bytes + part.bytes, allocated: total.allocated + block).bytes` is refuted
    ╭─[ src/disk.una:40:17 ]
    │
 19 │ pub kind Usage = Footprint where it.allocated >= it.bytes
    │                                  ────────────┬───────────
    │                                              ╰───────────── where clause
    │
 40 │         total = Footprint(bytes: total.bytes + part.bytes, allocated: total.allocated + block)
    │                 ───────────────────────────────────────┬──────────────────────────────────────
    │                                                        ╰──────────────────────────────────────── refinement `Footprint(bytes: total.bytes + part.bytes, allocated: total.allocated + block).allocated >= Footprint(bytes: total.bytes + part.bytes, allocated: total.allocated + block).bytes` is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `Footprint(bytes: total.bytes + part.bytes, allocated: total.allocated + block).allocated >= Footprint(bytes: total.bytes + part.bytes, allocated: total.allocated + block).bytes` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, Footprint(bytes: total.bytes + part.bytes, allocated: total.allocated + block).allocated >= Footprint(bytes: total.bytes + part.bytes, allocated: total.allocated + block).bytes) else fail <Variant>`
    │
    │ Note 1: obligation ob-26bad7d3be69 (refinement) is refuted: Footprint(bytes: total.bytes + part.bytes, allocated: total.allocated + block).allocated >= Footprint(bytes: total.bytes + part.bytes, allocated: total.allocated + block).bytes
    │
    │ Note 2: counterexample: entries = List#0, entries.len = 1, name = Text#0, node = Dir, node.entries = List#0, node.name = Text#0, part = Footprint#0, part.allocated = 8193, part.bytes = 8193, total = Footprint#2, total (assigned) = Footprint#1, total.allocated = 8192, total.bytes = 8193
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

In a language with classes, Composite is an interface for a component, a leaf class and a composite class that both implement it, and a composite that keeps a list of components and forwards each call to them. The interface lets a client treat both alike; the composite's loop is the only place that knows about children.

In Una the interface is the sum kind and the forwarding is the `Dir` arm of one function. The difference is the promise: the rule that a directory takes at least what it holds is a refinement of the answer's kind, checked at every place an answer is built, instead of a property each class is trusted to keep.

## Limits

- The kinds of entry are closed. Code outside the module cannot add a third variant, such as a link; it can add functions over the tree.
- The verifier proves the refinement assuming the recursive call keeps it, and does not prove that the recursion ends.
- The refinement compares the two fields of one answer. A promise about a whole tree, such as "the directory's answer is the sum of its entries' answers", is not stated here: the loop keeps only what the type of its total says, so such a sum is shown by the tests, not proven.
- Printing and adding up happen in one walk, so a caller that wants the sizes without the lines installs a console that prints nothing, as the tests do.
