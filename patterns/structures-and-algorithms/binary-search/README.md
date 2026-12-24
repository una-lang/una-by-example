---
pattern: 1
title: Binary search
summary: A long sorted list must answer "where is this value?" quickly, and an answer must never point outside the list.
editions: ["0.5"]
codes: [U5001]
---

# Binary search

Halve the range at each step, with a promise about every index the search touches.

## The problem

A price list holds thousands of prices, sorted from low to high. A till asks where one price stands, many times a second. Reading the list from the start is too slow, so the search looks at the middle, keeps the half that can hold the price, and repeats. The method is old and short, and it is famous for its mistakes: a range that ends one past the list, a middle that is computed wrong, a half that never shrinks.

## How it works

Binary search finds a value in a sorted list by looking at the middle of a range, keeping the half that can hold the value, and repeating until the value is found or the range is empty. Each step halves the range, so a list of a million items needs about twenty looks. Reach for it when a list is sorted once and searched many times. When keys are added as often as they are looked up, a sorted list is slow to change, and a tree keeps the order instead ([Binary search tree](/patterns/structures-and-algorithms/binary-search-tree/)). When only membership matters, the `Set` of `std.collections` answers it with no code of its own.

The search of this entry is a recursion, and each call either stops or calls itself on a smaller range:

```mermaid
flowchart TD
    accTitle: position starts find on the whole list. Each call returns -1 when its range is empty, else reads the middle element and returns its index, or calls find again on the part to the right or to the left of it
    P["position(xs, target) calls find with low 0, high xs.len - 1"] --> A["find(xs, target, low, high)"]
    A --> B{"Is low more than high?"}
    B -->|"yes, the range is empty"| N["Return -1"]
    B -->|no| M["middle = low + (high - low) / 2"]
    M --> R{"xs.at(index: middle)"}
    R -->|"None: proven never to happen"| N2["outside(middle), which no call can reach"]
    R -->|"Some(value)"| V{"How does value compare with target?"}
    V -->|equal| F["Return middle"]
    V -->|"less than target"| L["Call find with low = middle + 1"]
    V -->|"more than target"| H["Call find with high = middle - 1"]
    L --> A
    H --> A
```

The textbook form is often a loop that moves `low` and `high`; this one is a recursion, so its bounds are a `requires` that the verifier proves at every call instead of a loop invariant.

For a list of n elements, the search takes O(log n) time: each call halves the range, and does one `at` and at most two comparisons, each O(1). It is at most log2 n + 1 calls deep, so it takes O(log n) space for the calls and nothing else.

## Una's form

The search is a recursive function over a range of the list, `low` to `high`, and its header says which ranges it accepts and which answers it gives. The answer is a position, or -1 when the target is not there. -1 is never a position, and it keeps the whole answer in one integer that a contract can bound: `ensures -1 <= result and result < xs.len` proves that every position returned is inside the list. A contract can ask whether an `Option` is `Some`, and a refined type such as `Option[Nat]` bounds the number inside it by a constant, but nothing can bound that number by another value such as `xs.len`. So an `Option` would lose that proof:

```una include="program/src/search.una#find"
--- Where `target` stands in `xs[low..high]`, or -1. `xs` is sorted ascending.
find(xs: List[Int], target: Int, low: Int, high: Int) -> Int
  requires 0 <= low and high < xs.len
  ensures -1 <= result and result < xs.len
=
  if low > high
    -1
  else
    const middle = low + (high - low) / 2
    when xs.at(index: middle)
      is Some(value) ->
        if value == target
          middle
        else if value < target
          find(xs, target, low: middle + 1, high: high)
        else
          find(xs, target, low: low, high: middle - 1)
      is None -> outside(place: middle)
```

The `requires` clause is the invariant that other languages keep in a comment: the range never starts below 0 and never ends past the last element. The verifier checks it at every call, the two recursive calls included, and checks the `ensures` clause on every path that returns. So no answer of the search points outside the list. [Contracts](/learn/contracts/) teaches `requires` and `ensures`, and [collections](/learn/collections/) teaches lists and `at`.

## The program

```una title="program/src/search.una" verified="check, run, test" include="program/src/search.una"
module search

--- What a read outside the list would answer. `requires false` holds at no call, so the verifier
--- must prove that no call reaches it: a read whose index can fall outside the list is refused.
outside(place: Int) -> Int
  requires false
  ensures result == -1
=
  -1

--- Where `target` stands in `xs[low..high]`, or -1. `xs` is sorted ascending.
find(xs: List[Int], target: Int, low: Int, high: Int) -> Int
  requires 0 <= low and high < xs.len
  ensures -1 <= result and result < xs.len
=
  if low > high
    -1
  else
    const middle = low + (high - low) / 2
    when xs.at(index: middle)
      is Some(value) ->
        if value == target
          middle
        else if value < target
          find(xs, target, low: middle + 1, high: high)
        else
          find(xs, target, low: low, high: middle - 1)
      is None -> outside(place: middle)

--- Where `target` stands in `xs`, sorted ascending, or -1 when it is not there.
pub position(xs: List[Int], target: Int) -> Int
  ensures -1 <= result and result < xs.len
=
  find(xs, target, low: 0, high: xs.len - 1)

pub main() -> Unit
  uses @console: Console[print]
=
  const prices = [120, 250, 399, 400, 875, 1200]
  for target in [400, 120, 1200, 500]
    const found = position(prices, target)
    @console.print("{target} is at {found}")

test "the first price is found"
  do position([120, 250, 399], target: 120)
  expect result == 0

test "a price that is not there gives -1"
  do position([120, 250, 399], target: 300)
  expect result == -1

test "an empty list gives -1"
  do position([], target: 7)
  expect result == -1

test "the last price is found"
  do position([120, 250, 399], target: 399)
  expect result == 2

test "a price below the first gives -1"
  do position([120, 250, 399], target: 99)
  expect result == -1
```

`una run .` prints:

```text include="program/expected/output.txt"
400 is at 3
120 is at 0
1200 is at 5
500 is at -1
```

Three things to read in it:

- `xs.at(index: middle)` gives an `Option`: reading a list in Una never fails, and an index outside the list gives `None`. A `None` arm that returned a default would hide a wrong index: an off-by-one read would answer -1, which the `ensures` accepts. So the arm calls `outside`, whose `requires false` holds at no call. The verifier must then prove that the arm is never taken, which it does from the `requires` of `find`: `middle` lies between `low` and `high`, inside the list.
- The middle is `low + (high - low) / 2`. `Int` in Una has no bound, so `(low + high) / 2` would not overflow either; the form is kept because it is the one a reader knows.
- `position` is the only public function. It starts the search on the whole list, `0` to `xs.len - 1`, and an empty list gives the range `0` to `-1`, which is empty.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test search "the first price is found" ... ok
test search "a price that is not there gives -1" ... ok
test search "an empty list gives -1" ... ok
test search "the last price is found" ... ok
test search "a price below the first gives -1" ... ok

5 tests: 5 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| Every range the search visits lies inside the list | proven | The `requires` of `find`, at the first call and at both recursive calls. |
| Every answer is -1 or an index of the list | proven | The `ensures` of `find` and of `position`, on every path. |
| Every read of the list finds an element: the `None` arm is never taken | proven | The `None` arm calls `outside`, whose `requires false` the verifier must prove unreachable at that call. |
| An answer other than -1 holds the target | by construction | The only such answer is `middle` after `value == target`. No contract states it: reading an element is outside the language of contracts. |
| The search finds a value that is in the list | tested | Five tests and the run, for the lists they name, the first and last elements and a target below the first included. It depends on the list being sorted, which nothing checks. |
| The search ends | not checked | The range shrinks by at least one at each call, but the verifier does not check that a recursion ends. |

Start the search one past the end of the list, the classic mistake, and the package is refused:

```diff include="program..refused/1:src/search.una"
--- a/src/search.una
+++ b/src/search.una
@@ -31,7 +31,7 @@
 pub position(xs: List[Int], target: Int) -> Int
   ensures -1 <= result and result < xs.len
 =
-  find(xs, target, low: 0, high: xs.len - 1)
+  find(xs, target, low: 0, high: xs.len)
 
 pub main() -> Unit
   uses @console: Console[print]
```

`una check .` answers with [U5001](/docs/errors/U5001/) and a counterexample, the empty list:

```text include="refused/1/expected/rendered.txt"
[U5001] Error: precondition `0 <= 0 and xs.len < xs.len` of this call is refuted
    ╭─[ src/search.una:34:3 ]
    │
 13 │   requires 0 <= low and high < xs.len
    │            ─────────────┬────────────
    │                         ╰────────────── requires clause
    │
 34 │   find(xs, target, low: 0, high: xs.len)
    │   ───────────────────┬──────────────────
    │                      ╰──────────────────── precondition `0 <= 0 and xs.len < xs.len` of this call is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `0 <= 0 and xs.len < xs.len` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, 0 <= 0 and xs.len < xs.len) else fail <Variant>`
    │
    │ Note 1: obligation ob-e7c111042989 (precondition) is refuted: 0 <= 0 and xs.len < xs.len
    │
    │ Note 2: counterexample: xs = List#0, xs.len = 0
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

Read one past the middle, the off-by-one that a `None` arm returning -1 would hide, and the package is refused too:

```diff include="program..refused/2:src/search.una"
--- a/src/search.una
+++ b/src/search.una
@@ -17,7 +17,7 @@
     -1
   else
     const middle = low + (high - low) / 2
-    when xs.at(index: middle)
+    when xs.at(index: middle + 1)
       is Some(value) ->
         if value == target
           middle
```

`una check .` answers with [U5001](/docs/errors/U5001/): the read can miss, so the call to `outside` can be reached:

```text include="refused/2/expected/rendered.txt"
[U5001] Error: precondition `false` of this call is refuted
    ╭─[ src/search.una:28:18 ]
    │
  6 │   requires false
    │            ──┬──
    │              ╰──── requires clause
    │
 28 │       is None -> outside(place: middle)
    │                  ───────────┬──────────
    │                             ╰──────────── precondition `false` of this call is refuted
    │
    │ Note 1: obligation ob-3bf95a919858 (precondition) is refuted: false
    │
    │ Note 2: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

Most languages have a binary search in their library, and an index past the end shows up at run time: an exception, a wrong answer, or a read of memory that is not the list's. The bounds are a comment, and the tests try a few lists. In Una the bounds are the function's header, and a call that can break them is an error of `una check`, with the list that breaks it.

When a ready-made search is enough, a `Set` from `std.collections` answers `has(item:)` in O(log n) and needs no code at all. This page is for the case where the position matters.

## Limits

- Sortedness is not stated. The contracts can speak of the list's length, not of its elements, so "the list is sorted" and "the answer holds the target" are not in any header. Give the search a sorted list: on one that is not sorted, it can answer -1 for a value that is there, and neither the check nor the run reports it.
- Termination is not proven. Una proves that a loop ends with `for until c decreases m`, but this search is written as a recursion, which keeps its invariant in a header; the verifier checks no measure for a recursion.
- The cost, O(log n) calls, follows from the halving. No contract states a cost.
