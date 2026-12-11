---
pattern: 1
title: Longest common subsequence
summary: How much do two texts have in common, in the same order, when the shared characters need not be side by side?
editions: ["0.5"]
codes: [U5001]
---

# Longest common subsequence

Dynamic programming over two rows of a table, with every write proven inside its row.

## The problem

A tool that compares two versions of a file, or two strands of DNA, wants to know how much they share: the most characters that appear in both, in the same order, with gaps allowed. "kitten" and "sitting" share four, "ittn". Trying every subsequence takes exponential time. Dynamic programming fills a table instead: the entry for the first `i` characters of one text and the first `j` of the other comes from three entries next to it. Its classic bugs are the off-by-one indexes between the table, which has an extra row and column, and the texts, which do not.

## How it works

A longest common subsequence is the longest sequence of characters that two texts hold in the same order, with gaps allowed in both. Dynamic programming finds its length by filling a table: the entry for the first characters of each text comes from the entry on its diagonal when the last two characters match, and from the larger of the entries above and to the left when they do not. Each row reads only the row before it, so two rows are enough when only the length is wanted. Reach for it to measure how much two sequences share, in order, as a diff or a comparison of strands of DNA does. When the question is how many characters must change to turn one text into the other, an edit distance is the better measure, and a diff of long files usually compares whole lines, with a faster method than a full table.

The function keeps two rows, `previous` and `current`, of one entry more than the length of `b`:

```mermaid
flowchart TD
    accTitle: The loop of common, which fills one row per character of a from the row before it, and returns the last entry of the last row
    start["previous: zeros, one more than the length of b"] --> outer{"another character x of a?"}
    outer -- yes --> fresh["current: zeros, one more than the length of b"]
    fresh --> inner{"another j, from 1 up to the length of b?"}
    inner -- yes --> same{"character j - 1 of b equals x?"}
    same -- yes --> diag["current at j: previous at j - 1, plus 1"]
    same -- no --> best["current at j: the larger of previous at j and current at j - 1"]
    diag --> inner
    best --> inner
    inner -- no --> swap["previous becomes current"]
    swap --> outer
    outer -- no --> answer["result: previous at the length of b"]
```

The textbook version keeps the whole table, which can also give the subsequence itself; this one keeps two rows and gives only the length.

For texts of n and m characters, `a` and `b`, the function takes O(n·m) time: the inner loop takes one turn per pair of characters, each turn a few `at` reads and one `set`, all O(1), and each new row is made in O(m). It takes O(n + m) space: the characters of both texts, and two rows of m + 1 entries. Passing the shorter text as `b` keeps the rows at O(min(n, m)). The subsequence itself, not only its length, needs either the whole table, O(n·m) space, or a Hirschberg pass, which splits the first text at its middle, finds where the best subsequence crosses it from two rows run in both directions, and recurses on the two halves, in O(n·m) time and linear space.

## Una's form

The table is kept as two lists, the previous row and the current one, each one longer than the second text. A row is built at that length, with `map` and `append`, whose contracts give the verifier its length, and then changes only through `set`, which keeps the length:

```una include="program/src/compare.una#common"
--- The length of the longest common subsequence of `a` and `b`: the most characters that
--- both texts hold in the same order, not always side by side.
pub common(a: Text, b: Text) -> Int
=
  const xs = a.chars()
  const ys = b.chars()
  var previous: List[Int] = ys.map(each: fn(y) -> 0).append(item: 0)
  for x in xs
    var current: List[Int] = ys.map(each: fn(y) -> 0).append(item: 0)
    for j in 1..ys.len
      const diagonal = previous.at(index: j - 1).or_else(default: 0)
      const above = previous.at(index: j).or_else(default: 0)
      const left = current.at(index: j - 1).or_else(default: 0)
      if ys.at(index: j - 1) == Some(x)
        edit current.set(index: j, item: diagonal + 1)
      else
        edit current.set(index: j, item: max(above, b: left))
    previous = current
  previous.at(index: ys.len).or_else(default: 0)
```

Each `set` has a precondition, an index inside the list. The inner loop's variable carries the fact `1 <= j <= ys.len`, and the row's length is `ys.len + 1`, so the verifier proves every write. Reads use `at`, which gives `None` outside the list and never fails. [Loops](/learn/loops/), [collections](/learn/collections/) and [contracts](/learn/contracts/) teach the parts.

## The program

```una title="program/src/compare.una" verified="check, run, test" include="program/src/compare.una"
module compare

--- The length of the longest common subsequence of `a` and `b`: the most characters that
--- both texts hold in the same order, not always side by side.
pub common(a: Text, b: Text) -> Int
=
  const xs = a.chars()
  const ys = b.chars()
  var previous: List[Int] = ys.map(each: fn(y) -> 0).append(item: 0)
  for x in xs
    var current: List[Int] = ys.map(each: fn(y) -> 0).append(item: 0)
    for j in 1..ys.len
      const diagonal = previous.at(index: j - 1).or_else(default: 0)
      const above = previous.at(index: j).or_else(default: 0)
      const left = current.at(index: j - 1).or_else(default: 0)
      if ys.at(index: j - 1) == Some(x)
        edit current.set(index: j, item: diagonal + 1)
      else
        edit current.set(index: j, item: max(above, b: left))
    previous = current
  previous.at(index: ys.len).or_else(default: 0)

pub main() -> Unit
  uses @console: Console[print]
=
  const one = common("kitten", b: "sitting")
  @console.print("kitten, sitting: {one}")
  const two = common("ACCGGTCGAGTGCGCGGAAGCCGGCCGAA", b: "GTCGTTCGGAATGCCGTTGCTCTGTAAA")
  @console.print("two strands of DNA: {two}")

test "a text shares all of itself"
  do common("abc", b: "abc")
  expect result == 3

test "no character in common"
  do common("abc", b: "xyz")
  expect result == 0

test "the common characters need not be side by side"
  do common("abcde", b: "ace")
  expect result == 3

test "an empty text shares nothing"
  do common("", b: "abc")
  expect result == 0
```

`una run .` prints:

```text include="program/expected/output.txt"
kitten, sitting: 4
two strands of DNA: 20
```

Three things to read in it:

- Two rows, not a table of `(a.len + 1) * (b.len + 1)` entries. The memory is two rows over the second text, the one before and the one being filled, and the index of an entry is `j`, not `i * width + j`.
- `previous = current` hands the finished row over. The next turn builds a fresh `current`, so a row of one turn never leaks into the next.
- The texts are walked as lists of characters with `chars()`, so a character outside ASCII counts as one, as `.len` counts it.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test compare "a text shares all of itself" ... ok
test compare "no character in common" ... ok
test compare "the common characters need not be side by side" ... ok
test compare "an empty text shares nothing" ... ok

4 tests: 4 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| Every write to a row is inside the row | proven | The precondition of `set`, at both calls. |
| The computation ends | by construction | Both loops walk a list or a range fixed before they start. |
| The result is the length of a longest common subsequence | tested | The run and four tests, for the texts they name. |
| The result is at least 0 and at most the shorter length | not checked | It follows from the recurrence, but no contract states it. |
| The function takes O(n·m) time and O(n + m) space | by construction | One inner turn per pair of characters, with O(1) list reads and writes as the standard library states. No test measures time. |

Shift the write one place to the right, the off-by-one between table and text, and the package is refused:

```diff include="program..refused/1:src/compare.una"
--- a/src/compare.una
+++ b/src/compare.una
@@ -14,7 +14,7 @@
       const above = previous.at(index: j).or_else(default: 0)
       const left = current.at(index: j - 1).or_else(default: 0)
       if ys.at(index: j - 1) == Some(x)
-        edit current.set(index: j, item: diagonal + 1)
+        edit current.set(index: j + 1, item: diagonal + 1)
       else
         edit current.set(index: j, item: max(above, b: left))
     previous = current
```

`una check .` answers with [U5001](/docs/errors/U5001/), and a counterexample of two texts of one character each, where `j + 1` is 2 in a row of length 2:

```text include="refused/1/expected/rendered.txt"
[U5001] Error: precondition `0 <= (j + 1) and (j + 1) < current.len` of this call is refuted
    ╭─[ src/compare.una:17:9 ]
    │
 17 │         edit current.set(index: j + 1, item: diagonal + 1)
    │         ─────────────────────────┬────────────────────────
    │                                  ╰────────────────────────── precondition `0 <= (j + 1) and (j + 1) < current.len` of this call is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `0 <= (j + 1) and (j + 1) < current.len` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, 0 <= (j + 1) and (j + 1) < current.len) else fail <Variant>`
    │
    │ Note 1: obligation ob-46e3cbe9ef1e (precondition) is refuted: 0 <= (j + 1) and (j + 1) < current.len
    │
    │ Note 2: counterexample: a = Text#0, a.len = 1, b = Text#1, b.len = 1, current = List#1, current.len = 2, diagonal = -1, j = 1, previous = List#2, previous.len = 2, x = Text#1, xs = List#0, xs.len = 1, ys = List#1, ys.len = 1
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

The algorithm is the same everywhere: a table, or two rows of it, and two nested loops. An index one past the end is an exception or a write into memory next to the row. Here each write is proven inside its row before the program runs, and a mistake comes back with the two texts that trigger it.

## Limits

- The value is not proven. The contracts can speak of a row's length, not of its entries, so the result is tested, not stated.
- A full table in one list would be written at `i * width + j`. That is a product of two values, of which the solver knows only the sign, not the size: the write's precondition is answered with [U5002](/docs/errors/U5002/), "could not be proven", and a `requires` that names such a product is outside the language of contracts. Two rows avoid the product.
- The rows are `List[Int]`. A first version declared them `List[Nat]`, entries at least 0, and returned a `Nat`. `una check` refused it: the rows that `map` builds have plain `Int` entries, and the result read back from a row after the loop could not be proven at least 0.
- The program gives the length, not the subsequence. Rebuilding it needs the whole table, or a second pass.
