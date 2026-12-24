---
pattern: 1
title: Flyweight
summary: Many items repeat a few large values, and storing a copy in each item costs more memory than the items are worth.
editions: ["0.5"]
codes: [U5001]
---

# Flyweight

Each distinct value is kept once in a table, and each item holds its index, which the function that hands it out promises is in the table.

## The problem

A spreadsheet holds a column of a thousand orders, and each row names the region it was sold in. There are five regions, and the longest name has 22 characters. Stored in every cell, the names take thirteen kilobytes for a few dozen bytes of information. Spreadsheet files solve this with a table of shared strings: each distinct text once, and in each cell only its position in the table. The code that fills the table must never hand out a position the table does not have, and must not add a text it already holds.

## How it works

Flyweight keeps a value that many items repeat in one place, and lets each item hold a small reference to it instead of a copy. It pays when the values are large, few and repeated often, as region names, styles or fonts are in a document or a sheet. The reference must always lead to a value the table holds, and a value already in the table must not be added twice. When most values are distinct, or are as small as the reference that would replace them, the table costs more than it saves, and plain copies are simpler.

The program fills its table one cell at a time, and `intern` either finds the text or adds it at the end:

```mermaid
flowchart TD
    accTitle: store asks intern for the position of each of the 1000 sampled regions. intern answers the position the map already holds, or appends the text, records its position in the map and answers it. The column ends with 5 texts and 1000 cells
    S["store(values) starts with an empty pool and no cells"] --> E{"Is there a value left?"}
    E -->|"no"| C["Column(strings: pool, cells): 5 texts, 1000 cells"]
    E -->|"yes"| G["intern(edit pool, text: value) looks the text up in pool.index: Some(at) or None"]
    G --> K{"Some(at), with at at least 0 and less than pool.texts.len?"}
    K -->|"yes, a text seen before"| R1["Answer at"]
    K -->|"no: None, or a position outside the list"| N["id = pool.texts.len"]
    N --> A["Append the text to pool.texts, and set pool.index at the text to id"]
    A --> R2["Answer id"]
    R1 --> P["Append the answer to cells"]
    R2 --> P
    P --> E
```

The common form is a factory that hands out the same shared object to many references; this one hands out positions in a list, since a Una value has no identity to share.

## Una's form

Una has no objects with identity, so there is no instance to share and no factory that hands out the same reference twice. Values are immutable, and whether the backend shares the memory of two equal values is not something a program can see. What a program can do is what the file format does: keep the distinct values in a list, and an index from each value to its position.

```una include="program/src/sheet.una#SharedStrings"
--- Every distinct text of a sheet, once, and where each one is in the list.
pub kind SharedStrings
  texts: List[Text]
  index: Map[Text, Int]
```

The function that hands out positions carries the promise in its header. It takes the table as an [`edit` parameter](/learn/memory/), so it can add to it, and says what is true afterwards:

```una include="program/src/sheet.una#intern"
--- The index of `text` in the pool, adding it at the end the first time it is seen.
intern(edit pool: SharedStrings, text: Text) -> Int
  ensures 0 <= result and result < pool.texts.len
  ensures pool.texts.len <= old(pool).texts.len + 1
=
  const found = pool.index.get(key: text)
  const known = when found
    is Some(at) -> if 0 <= at and at < pool.texts.len then Some(at) else None
    is None -> None
  when known
    is Some(at) -> at
    is None ->
      const id = pool.texts.len
      pool.texts = pool.texts.append(item: text)
      edit pool.index.set(key: text, value: id)
      id
```

The verifier proves both clauses for every call. The first says the position is in the list as it is after the call. The second says the list grows by at most one, and `old(pool)` is the table as the call found it. [Contracts](/learn/contracts/), [collections](/learn/collections/) and [memory](/learn/memory/) are the chapters behind this page.

## The program

```una title="program/src/sheet.una" verified="check, run, test" include="program/src/sheet.una"
module sheet

--- A cell that refers to a shared string stores the string's index in this many bytes.
const index_bytes: Nat = 4

--- The constants of the sample generator: those of the example `rand` of the C standard.
const lcg_multiplier: Int = 1103515245

const lcg_increment: Int = 12345

const lcg_modulus: Int = 2147483648

--- Where the sample starts: any value gives a sample, and a fixed one gives the same sample on
--- every run.
const sample_seed: Int = 12345

--- Every distinct text of a sheet, once, and where each one is in the list.
pub kind SharedStrings
  texts: List[Text]
  index: Map[Text, Int]

--- A column of text cells, stored as indexes into the shared strings.
pub kind Column
  strings: SharedStrings
  cells: List[Int]

--- The index of `text` in the pool, adding it at the end the first time it is seen.
intern(edit pool: SharedStrings, text: Text) -> Int
  ensures 0 <= result and result < pool.texts.len
  ensures pool.texts.len <= old(pool).texts.len + 1
=
  const found = pool.index.get(key: text)
  const known = when found
    is Some(at) -> if 0 <= at and at < pool.texts.len then Some(at) else None
    is None -> None
  when known
    is Some(at) -> at
    is None ->
      const id = pool.texts.len
      pool.texts = pool.texts.append(item: text)
      edit pool.index.set(key: text, value: id)
      id

--- The column, with each distinct text stored once.
pub store(values: List[Text]) -> Column
=
  var pool = SharedStrings(texts: [], index: empty_map())
  var cells: List[Int] = []
  for value in values
    const id = intern(edit pool, text: value)
    cells = cells.append(item: id)
  Column(strings: pool, cells)

--- The texts of the column, read back through the shared strings.
pub values(column: Column) -> List[Text] = column.cells.map(each: fn(id) -> column.strings.texts.at(index: id).or_else(default: ""))

--- The bytes the texts take when each cell holds its own copy.
pub inline_bytes(values: List[Text]) -> Int = values.map(each: fn(text) -> text.bytes().len).sum()

--- The bytes the column takes with shared strings: each distinct text once, and an index per cell.
pub shared_bytes(column: Column) -> Int = inline_bytes(column.strings.texts) + column.cells.len * index_bytes

--- The region of each of `rows` orders, drawn by a linear congruential generator so that the
--- same rows come out on every run.
pub sample(regions: List[Text], rows: Nat) -> List[Text]
  requires regions.len > 0
=
  var seed = sample_seed
  var out: List[Text] = []
  for row in 0..<rows
    seed = (seed * lcg_multiplier + lcg_increment) mod lcg_modulus
    const drawn = regions.at(index: seed mod regions.len).or_else(default: "")
    out = out.append(item: drawn)
  out

pub main() -> Unit
  uses @console: Console[print]
=
  const regions = ["North America", "Europe", "Asia Pacific", "Latin America",
    "Middle East and Africa"
  ]
  const orders = sample(regions, rows: 1000)
  const column = store(orders)
  @console.print("shared strings: {column.strings.texts}")
  var first: List[Int] = []
  for cell in column.cells
    first = if first.len < 10 then first.append(item: cell) else first
  @console.print("first cells: {first}")
  @console.print("{orders.len} cells: {inline_bytes(orders)} bytes inline, {shared_bytes(column)} bytes shared")

test "reading the column back gives the texts that were stored"
  do values(store(["Europe", "Asia Pacific", "Europe", "Africa", "Asia Pacific"]))
  expect result == ["Europe", "Asia Pacific", "Europe", "Africa", "Asia Pacific"]

test "a text stored a hundred times is kept once"
  do store(sample(["only"], rows: 100)).strings.texts.len
  expect result == 1

test "each distinct text gets the next index, in the order first seen"
  do store(["Europe", "Asia Pacific", "Europe", "Africa", "Asia Pacific"]).cells
  expect result == [0, 1, 0, 2, 1]

test "a shared column costs each text once and an index per cell"
  do shared_bytes(store(["Europe", "Europe", "Europe"]))
  expect result == 18

test "every sampled row is one of the regions, never the default of a read that missed"
  do sample(["North", "South", "East"], rows: 300).contains(item: "")
  expect result == false
```

`una run .` stores a column of a thousand regions, drawn by a fixed generator, and prints the shared strings, the first cells and what the column costs both ways:

```text include="program/expected/output.txt"
shared strings: ["Europe", "North America", "Middle East and Africa", "Latin America", "Asia Pacific"]
first cells: [0, 1, 2, 3, 3, 2, 4, 3, 1, 4]
1000 cells: 13087 bytes inline, 4066 bytes shared
```

Three things to read in it:

- The first text seen gets position 0, the next new one 1, and so on. A cell that repeats a text gets the position it already has.
- `intern` looks the text up in the map, a `when` on the `Option` it answers, and checks that the position it finds is in the list before it trusts it: a position outside the list counts as not found. No number stands for "not in the map". The map's values are plain numbers to the verifier, and the check is what lets it prove the first clause. The second refusal below takes the check away.
- The cost is a formula, not a measurement: the bytes of each distinct text once, and four bytes of index per cell. 66 bytes of names and 4000 bytes of indexes replace 13087 bytes of copies.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test sheet "reading the column back gives the texts that were stored" ... ok
test sheet "a text stored a hundred times is kept once" ... ok
test sheet "each distinct text gets the next index, in the order first seen" ... ok
test sheet "a shared column costs each text once and an index per cell" ... ok
test sheet "every sampled row is one of the regions, never the default of a read that missed" ... ok

5 tests: 5 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| Every position `intern` hands out is in the table | proven | The first `ensures` of `intern`. |
| Interning a text adds at most one entry to the table | proven | The second `ensures` of `intern`, with `old(pool)`. |
| A text that is already in the table is not added again | tested | Two tests: five texts with repeats, and one text stored a hundred times. |
| Reading the column back gives the texts that were stored | tested | One test, for the column it names. |
| Every row `sample` draws is a region of the list | tested | The seed is never negative, so `seed mod regions.len` is a position of a list that is not empty. The range of a remainder by a value that varies is outside what the verifier proves, so the read keeps a default of `""`, and one test draws 300 rows from three regions and finds no `""` among them. |
| Every cell of a stored column holds a position in its table | not checked | The cells are a `List[Int]`. A refinement of the element type could bound each cell by a number, but not by the length of another list. `values` reads each one with `at`, which answers `None` for a position outside the list. |
| A cell costs four bytes | assumed | It is the size of an index in common spreadsheet files, not the memory of this program. |

Append first and take the length after, and the position is off by one:

```diff include="program..refused/1:src/sheet.una"
--- a/src/sheet.una
+++ b/src/sheet.una
@@ -36,8 +36,8 @@
   when known
     is Some(at) -> at
     is None ->
+      pool.texts = pool.texts.append(item: text)
       const id = pool.texts.len
-      pool.texts = pool.texts.append(item: text)
       edit pool.index.set(key: text, value: id)
       id
 
```

`una check .` answers with [U5001](/docs/errors/U5001/) at the `id` the new path returns. That `id` is the length of the list after the append, one past the position of the text just added. The counterexample's values are the solver's, not those of a run:

```text include="refused/1/expected/rendered.txt"
[U5001] Error: postcondition of `intern` is refuted
    ╭─[ src/sheet.una:42:7 ]
    │
 29 │   ensures 0 <= result and result < pool.texts.len
    │           ───────────────────┬───────────────────
    │                              ╰───────────────────── ensures clause
    │
 42 │       id
    │       ─┬
    │        ╰── postcondition of `intern` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `0 <= result and result < pool.texts.len` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-aa5b3f15f2d2 (postcondition) is refuted: 0 <= result and result < pool.texts.len
    │
    │ Note 2: counterexample: pool = SharedStrings#0, pool.index = Map#0, pool.texts = List#0, pool.texts.len = 0, text = Text#0
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

Trust the map without checking the position it gives:

```diff include="program..refused/2:src/sheet.una"
--- a/src/sheet.una
+++ b/src/sheet.una
@@ -31,7 +31,7 @@
 =
   const found = pool.index.get(key: text)
   const known = when found
-    is Some(at) -> if 0 <= at and at < pool.texts.len then Some(at) else None
+    is Some(at) -> Some(at)
     is None -> None
   when known
     is Some(at) -> at
```

`una check .` answers with [U5001](/docs/errors/U5001/) at the `at` that the found path returns. Nothing ties the numbers in the map to the list, so the verifier cannot rule out a position outside it; its counterexample is a map that holds -1:

```text include="refused/2/expected/rendered.txt"
[U5001] Error: postcondition of `intern` is refuted
    ╭─[ src/sheet.una:37:20 ]
    │
 29 │   ensures 0 <= result and result < pool.texts.len
    │           ───────────────────┬───────────────────
    │                              ╰───────────────────── ensures clause
    │
 37 │     is Some(at) -> at
    │                    ─┬
    │                     ╰── postcondition of `intern` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `0 <= result and result < pool.texts.len` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-aa5b3f15f2d2 (postcondition) is refuted: 0 <= result and result < pool.texts.len
    │
    │ Note 2: counterexample: found.value = -1, known.value = -1, pool = SharedStrings#0, pool.index = Map#2, pool.texts = List#3, text = Text#0
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

In a language with objects, Flyweight is a factory that keeps a pool of shared objects keyed by their intrinsic state, and hands out the same reference each time the same state is asked for. The items hold references; the state that differs per item, such as a position, is passed in when the shared object is used. Memory is saved because the references are equal, and the shared objects must never be changed, which is usually a rule in a comment.

In Una nothing is changed in place except through `var` and `edit`, so the rule about not changing shared state holds by construction. What is not available is the reference: a value has no identity to share. The table and the index stand in for it, and the promise that every index is valid moves from a comment to an `ensures`.

## Limits

- The promise holds when the position is handed out. Once a position is stored in the list of cells, the verifier no longer knows it is in range of the table, so reading a cell goes through `at` and an `Option`.
- The index is a `Map` beside the list, and no contract relates the two. `intern` keeps them in step. The check on the position only rejects an index outside the list; an index that points at another text would pass it, and only the tests show that the column reads back the texts it stored.
- Memory is not measured. The saving is the formula above; whether the backend also shares equal values in memory is its own choice, which no program can observe.
- Looking a text up costs O(log n) in the number of distinct texts, and adding one appends to the list.
