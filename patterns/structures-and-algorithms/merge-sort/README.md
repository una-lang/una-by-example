---
pattern: 1
title: Merge sort
summary: A list must come out in order, with no element lost or added on the way.
editions: ["0.5"]
codes: [U5001]
---

# Merge sort

Split, sort each half, merge, and a proof that the result is as long as the input.

## The problem

A queue of jobs has one time each, and a report wants them shortest first. The sort must be fast on a long list, keep every job, and invent none. A merge sort splits the list in two, sorts each half, and merges the two sorted halves by taking the smaller front element each time. Its classic bug is in the merge: when one half runs out, the rest of the other half must still be copied, and a merge that forgets it drops jobs without a word.

## How it works

A merge sort splits a list into two halves, sorts each half the same way, and merges the two sorted halves by taking the smaller front element each time. A list of one element, or none, is already sorted, and the recursion stops there. It takes time in O(n log n) on every input, and when equal elements are taken from the left half first, it keeps them in the order they came in, so it is stable. Reach for it when the order of equal elements matters or when the worst case must stay fast. For an everyday list, the prelude's `sort` already does this, and a [binary search tree](/patterns/structures-and-algorithms/binary-search-tree/) fits better when elements keep arriving and must stay in order between them.

The run of this entry splits its list of seven job times down to single elements, then merges them back:

```mermaid
flowchart TD
    accTitle: The run's list 42, 7, 19, 7, 3, 88, 25 split at the middle down to single elements, then merged pair by pair into 3, 7, 7, 19, 25, 42, 88
    all["42, 7, 19, 7, 3, 88, 25"]
    all -- split --> a["42, 7, 19"]
    all -- split --> b["7, 3, 88, 25"]
    a -- split --> a1["42"]
    a -- split --> a2["7, 19"]
    a2 -- split --> a21["7"]
    a2 -- split --> a22["19"]
    b -- split --> b1["7, 3"]
    b -- split --> b2["88, 25"]
    b1 -- split --> b11["7"]
    b1 -- split --> b12["3"]
    b2 -- split --> b21["88"]
    b2 -- split --> b22["25"]
    a21 -- merge --> m1["7, 19"]
    a22 -- merge --> m1
    a1 -- merge --> m2["7, 19, 42"]
    m1 -- merge --> m2
    b11 -- merge --> m3["3, 7"]
    b12 -- merge --> m3
    b21 -- merge --> m4["25, 88"]
    b22 -- merge --> m4
    m3 -- merge --> m5["3, 7, 25, 88"]
    m4 -- merge --> m5
    m2 -- merge --> sorted["3, 7, 7, 19, 25, 42, 88"]
    m5 -- merge --> sorted
```

Most versions merge in a loop over a buffer the size of the list; this one recurses once per element taken and builds a new list with `append`, which keeps the length of the result provable at every step.

For n elements, the sort takes O(n log n) time: the splits are log2 n levels deep, and at each level the merges and copies take n elements in all, each with one `at` and one `append`, O(1) and amortized O(1). It takes O(n) space for the lists. The calls cost more: `merge` calls itself once per element it takes, so a merge of n elements is n calls deep. The run's call depth, 10,000 by default, is reached at about that many elements: a list of 12,000 stops with U6003. A merge written as a `for` loop would keep the depth at log2 n.

## Una's form

Each step is a recursive function whose header says how long its result is. The merge carries the count of what it has merged so far in its `requires` clause, and promises the length of the whole:

```una include="program/src/sorting.una#merge"
--- `xs` and `ys`, each sorted, merged into one sorted list. `acc` holds what is merged so far:
--- the first `at_x` elements of `xs` and the first `at_y` of `ys`.
merge(xs: List[Int], ys: List[Int], at_x: Int, at_y: Int, acc: List[Int]) -> List[Int]
  requires 0 <= at_x and at_x <= xs.len and 0 <= at_y and at_y <= ys.len and acc.len == at_x + at_y
  ensures result.len == xs.len + ys.len
=
  when xs.at(index: at_x)
    is None ->
      when ys.at(index: at_y)
        is None -> acc
        is Some(next_y) -> merge(xs, ys, at_x, at_y: at_y + 1, acc: acc.append(item: next_y))
    is Some(next_x) ->
      when ys.at(index: at_y)
        is None -> merge(xs, ys, at_x: at_x + 1, at_y, acc: acc.append(item: next_x))
        is Some(next_y) ->
          if next_x <= next_y
            merge(xs, ys, at_x: at_x + 1, at_y, acc: acc.append(item: next_x))
          else
            merge(xs, ys, at_x, at_y: at_y + 1, acc: acc.append(item: next_y))
```

The `requires` clause is the merge's invariant: `at_x` elements of `xs` and `at_y` of `ys` are in `acc`. The verifier checks it at every recursive call, and checks the `ensures` clause where the merge stops. It knows from the contract of `at` that `None` means the index has reached the end, so it can prove that both halves are used up when the merge returns `acc`. [Contracts](/learn/contracts/) teaches the clauses, and [collections](/learn/collections/) teaches `at` and `append`.

## The program

```una title="program/src/sorting.una" verified="check, run, test" include="program/src/sorting.una"
module sorting

--- The elements of `xs` from `low` up to `high`, `high` left out, added after `acc`.
copy_range(xs: List[Int], low: Int, high: Int, acc: List[Int]) -> List[Int]
  requires 0 <= low and low <= high and high <= xs.len
  ensures result.len == acc.len + high - low
=
  when xs.at(index: low)
    is Some(item) ->
      if low < high
        copy_range(xs, low: low + 1, high, acc: acc.append(item))
      else
        acc
    is None -> acc

--- `xs` and `ys`, each sorted, merged into one sorted list. `acc` holds what is merged so far:
--- the first `at_x` elements of `xs` and the first `at_y` of `ys`.
merge(xs: List[Int], ys: List[Int], at_x: Int, at_y: Int, acc: List[Int]) -> List[Int]
  requires 0 <= at_x and at_x <= xs.len and 0 <= at_y and at_y <= ys.len and acc.len == at_x + at_y
  ensures result.len == xs.len + ys.len
=
  when xs.at(index: at_x)
    is None ->
      when ys.at(index: at_y)
        is None -> acc
        is Some(next_y) -> merge(xs, ys, at_x, at_y: at_y + 1, acc: acc.append(item: next_y))
    is Some(next_x) ->
      when ys.at(index: at_y)
        is None -> merge(xs, ys, at_x: at_x + 1, at_y, acc: acc.append(item: next_x))
        is Some(next_y) ->
          if next_x <= next_y
            merge(xs, ys, at_x: at_x + 1, at_y, acc: acc.append(item: next_x))
          else
            merge(xs, ys, at_x, at_y: at_y + 1, acc: acc.append(item: next_y))

--- The elements of `xs` from `low` up to `high`, sorted.
sort_range(xs: List[Int], low: Int, high: Int) -> List[Int]
  requires 0 <= low and low <= high and high <= xs.len
  ensures result.len == high - low
=
  if high - low <= 1
    copy_range(xs, low, high, acc: [])
  else
    const middle = low + (high - low) / 2
    const left = sort_range(xs, low, high: middle)
    const right = sort_range(xs, low: middle, high)
    merge(left, ys: right, at_x: 0, at_y: 0, acc: [])

--- `xs`, sorted ascending, by merge sort.
pub merge_sort(xs: List[Int]) -> List[Int]
  ensures result.len == xs.len
=
  sort_range(xs, low: 0, high: xs.len)

pub main() -> Unit
  uses @console: Console[print]
=
  const times = [42, 7, 19, 7, 3, 88, 25]
  const sorted = merge_sort(times)
  @console.print("before: {times}")
  @console.print("after: {sorted}")

test "a list in reverse order comes out ascending"
  do merge_sort([5, 4, 3, 2, 1])
  expect result == [1, 2, 3, 4, 5]

test "equal elements are all kept"
  do merge_sort([2, 1, 2, 1])
  expect result == [1, 1, 2, 2]

test "the empty list stays empty"
  do merge_sort([])
  expect result == []

test "the result is the prelude's sort"
  do merge_sort([42, 7, 19, 7, 3, 88, 25])
  expect result == sort([42, 7, 19, 7, 3, 88, 25])
```

`una run .` prints:

```text include="program/expected/output.txt"
before: [42, 7, 19, 7, 3, 88, 25]
after: [3, 7, 7, 19, 25, 42, 88]
```

Three things to read in it:

- The list is never cut. `sort_range` works on a range of positions, `low` up to `high`, and `copy_range` copies a range of one element or none. Every range is checked against the list's length.
- `sort_range` proves its length from the lengths its parts promise: two halves of `middle - low` and `high - middle` elements, merged into one of `high - low`.
- The last test compares the result with the prelude's `sort`, which is stable and ascending. A test can say "sorted" where a contract cannot.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test sorting "a list in reverse order comes out ascending" ... ok
test sorting "equal elements are all kept" ... ok
test sorting "the empty list stays empty" ... ok
test sorting "the result is the prelude's sort" ... ok

4 tests: 4 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| The result is exactly as long as the input | proven | The `ensures` of `merge_sort`, from those of `sort_range`, `merge` and `copy_range`. |
| Every range the sort works on lies inside the list | proven | The `requires` of `copy_range` and `sort_range`, at every call. `copy_range` and `merge` also read the place just past a range's end, through `at`, which answers `None` past the end of the list; `copy_range` keeps the value it reads there only when it lies inside the range. |
| The merge uses up both halves | proven | The `ensures` of `merge` at the arm that returns `acc`. |
| The result is ascending | tested | Four tests, for the lists they name, one against the prelude's `sort`. |
| The result holds the same elements as the input | tested | The same tests. A length proof rules out a lost element only together with this. |
| The sort takes O(n log n) time and O(n) space for its lists | by construction | log2 n levels of splitting, each taking n elements with O(1) reads and amortized O(1) appends, as the standard library states. No test measures time. |
| `merge` recurses once per element, n calls deep at the top | by construction | Each call takes one element and calls itself on the rest. |
| The sort ends | not checked | Every recursive call works on a smaller range, but the verifier does not check that a recursion ends. |

Make the merge stop as soon as the first half runs out, the classic bug, and the package is refused:

```diff include="program..refused/1:src/sorting.una"
--- a/src/sorting.una
+++ b/src/sorting.una
@@ -20,10 +20,7 @@
   ensures result.len == xs.len + ys.len
 =
   when xs.at(index: at_x)
-    is None ->
-      when ys.at(index: at_y)
-        is None -> acc
-        is Some(next_y) -> merge(xs, ys, at_x, at_y: at_y + 1, acc: acc.append(item: next_y))
+    is None -> acc
     is Some(next_x) ->
       when ys.at(index: at_y)
         is None -> merge(xs, ys, at_x: at_x + 1, at_y, acc: acc.append(item: next_x))
```

`una check .` answers with [U5001](/docs/errors/U5001/), and its counterexample is the case the bug forgets: an empty first half and a second half of one element.

```text include="refused/1/expected/rendered.txt"
[U5001] Error: postcondition of `merge` is refuted
    ╭─[ src/sorting.una:23:16 ]
    │
 20 │   ensures result.len == xs.len + ys.len
    │           ──────────────┬──────────────
    │                         ╰──────────────── ensures clause
    │
 23 │     is None -> acc
    │                ─┬─
    │                 ╰─── postcondition of `merge` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `result.len == xs.len + ys.len` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-c5412d1d7e27 (postcondition) is refuted: result.len == xs.len + ys.len
    │
    │ Note 2: counterexample: acc = List#6, acc.len = 0, at_x = 0, at_y = 0, result = List#6, result.len = 0, xs = List#7, xs.len = 0, ys = List#8, ys.len = 1
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

A merge sort elsewhere is the same algorithm, usually written over slices or with a buffer, and tested on a few lists. Its invariants are comments in the merge loop. Here the invariant is a `requires` clause, and the one quantity a contract can state about a list, its length, is proven at every step. The lost-element bug becomes an error of `una check` with an example of the halves that trigger it.

For a real program, the prelude's `sort` is the answer: it is stable and ascending, and promises the same length. This page shows how that promise is kept, not a faster sort.

## Limits

- Order is not stated. A contract can speak of a list's length, not of its elements, so "the result is ascending" and "the result is a permutation of the input" are tests, not proofs.
- The length proof alone does not rule out a duplicated element that replaces a lost one. The tests cover that, for the lists they name.
- Termination is not proven: the verifier checks no measure for a recursion.
- No contract speaks of time. The O(n log n) of a merge sort follows from its shape, and the program is written to be read, not to be the fastest sort.
- `merge` is as deep as the list is long, so a list of more than about 10,000 elements exceeds the run's default call depth. The program is for reading; the prelude's `sort` has no such limit.
