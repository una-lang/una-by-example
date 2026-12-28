---
pattern: 1
title: Fenwick tree
summary: A shop must answer "what did we take from day 1 to day d?" at any time, while sales and refunds keep changing past days.
editions: ["0.5"]
codes: [U5001]
---

# Fenwick tree

Prefix sums and point updates in O(log n) each, over one list, with every place the loops touch proven inside it.

## The problem

A shop keeps its takings day by day, in cents. The manager asks for the takings from the first day of the period to any day: for a week, for a fortnight, for the days between two dates. Meanwhile the past keeps changing: a refund comes in for a sale made on day 3, or a late card payment is booked on day 9. A running total per day answers a question at once, but a change on day 3 must then rewrite every total after it. Adding up the days for each question keeps changes cheap, but a question about a year reads 365 numbers. The shop needs both operations to be fast.

## How it works

A Fenwick tree, also called a binary indexed tree, keeps one list as long as the period. Place `p`, counted from 1, holds the sum of a run of days that ends at day `p`. The length of that run is the lowest bit of `p` that is 1: place 12 (binary 1100) holds days 9 to 12, place 7 (binary 111) holds day 7 alone, place 8 holds days 1 to 8.

- **The takings to day `d`** add place `d`, then remove its lowest bit and add that place, until nothing is left: days 1 to 7 are place 7, then place 6 (days 5 and 6), then place 4 (days 1 to 4). Each step clears one bit, so at most about log2(n) places are read.
- **A sale or a refund on day `d`** adds the amount to place `d`, then adds the lowest bit of the place to the place, and repeats while the place is inside the period: day 3 goes to places 3, 4 and 8. Each step moves the lowest bit up, so at most about log2(n) places are written.
- **The tree of a whole period** is built in one pass, O(n): each place passes its sum on to the one place above it that also covers it.

Reach for it when a list of numbers changes one element at a time and sums of its prefixes, or of ranges, are asked between the changes. When the numbers never change after they are loaded, a plain list of running totals answers in O(1) and is simpler. When a question needs more than a sum, such as the largest sale in a range, a segment tree is the structure; a Fenwick tree needs an operation that can be undone, like subtraction.

The program of this entry has a fortnight of takings. These are the places its run visits:

```mermaid
flowchart LR
    accTitle: The takings to day 7 read places 7, 6 and 4. The takings to day 14 read places 14, 12 and 8. A refund on day 3 writes places 3, 4 and 8, and stops at 16, which is past day 14
    subgraph query["takings_to: remove the lowest bit"]
        Q7["place 7: day 7"] --> Q6["place 6: days 5 and 6"] --> Q4["place 4: days 1 to 4"] --> Q0["0: done"]
        Q14["place 14: days 13 and 14"] --> Q12["place 12: days 9 to 12"] --> Q8["place 8: days 1 to 8"] --> Q00["0: done"]
    end
    subgraph update["record: add the lowest bit"]
        U3["place 3: day 3"] --> U4["place 4: days 1 to 4"] --> U8["place 8: days 1 to 8"] --> U16["16: past day 14, stop"]
    end
```

## Una's form

The tree is one list of `Int of Cent`, the takings in a unit of their own, kept in a `var` and changed in place. Two small helpers are the only code that reads or writes it, and their headers say which places exist:

```una include="program/src/takings.una#part"
--- What place `place` of the tree holds. Place `p` is kept at index `p - 1` of `sums`.
part(sums: List[Int of Cent], place: Int) -> Int of Cent
  requires 1 <= place and place <= sums.len
=
  when sums.at(index: place - 1)
    is Some(amount) -> amount
    is None -> outside(place)
```

`at` never fails: an index outside the list gives `None`. So that a wrong index cannot hide in that arm, the arm calls `outside`, whose `requires false` no call can meet. Each call to it is an obligation that the verifier discharges only by proving the call unreachable, the usual way to write "this cannot happen, and it is proven":

```una include="program/src/takings.una#outside"
--- A read outside the tree. `requires false` makes every call an obligation that must be
--- unreachable, so the verifier proves that no read of `part` lands outside the list.
outside(place: Int) -> Int of Cent
  requires false
=
  0
```

```una include="program/src/takings.una#add_at"
--- Add `amount` to place `place` of the tree.
add_at(edit sums: List[Int of Cent], place: Int, amount: Int of Cent) -> Unit
  requires 1 <= place and place <= sums.len
  ensures sums.len == old(sums).len
=
  const before = part(sums, place)
  edit sums.set(index: place - 1, item: before + amount)
```

The loops are `for until` loops with a measure ([Loops](/learn/loops/)), and the step between two places is a kind of its own, an `Int` that is at least 1 ([Kinds](/learn/kinds/)):

```una include="program/src/takings.una#Bit"
--- The step between two places of the tree. It is always a power of two; the type keeps only
--- that it is at least 1, which is what proves that every loop moves on.
pub kind Bit = Int where it >= 1
```

```una include="program/src/takings.una#takings_to"
--- The takings of days 1 to `day`, both included; 0 for day 0. O(log n).
pub takings_to(sums: List[Int of Cent], day: Int) -> Int of Cent
  requires 0 <= day and day <= sums.len
=
  var taken: Nat = 0
  var bit: Bit = 1
  var total: Int of Cent = 0
  for until day - taken < bit decreases day - taken - bit
    const place = day - taken
    if (place / bit) mod 2 == 1
      total = total + part(sums, place: place)
      taken = taken + bit
    bit = bit * 2
  total
```

Three things make the form Una's own:

- **The bounds of every place are a precondition, proven at each call.** The query never states a range for `place` in a comment. The verifier knows `taken` is a `Nat`, so `place` is at most `day`, which the header bounds; and it knows the loop goes on only while `place` is at least `bit`, which is at least 1. Together they prove the `requires` of `part` at every turn ([Contracts](/learn/contracts/)).
- **Each loop proves that it ends.** The verifier keeps nothing of the loop's variables from one turn to the next except the refinements of their types, so the facts the proof needs live in the types: `Bit` is at least 1, `taken` and `added` are `Nat`. The measure `day - taken - bit` is at least 0 where the loop goes on, and it falls by at least `bit` in every turn.
- **Cents are a unit.** `measure Cent` makes the amounts `Int of Cent`, and adding a plain number, such as a place, to one of them is a type error ([Editions](/learn/editions/) shows measures).

The lowest bit is not taken with a bit mask. Bit operations in edition 0.5 exist on the fixed-width types only, and their contracts do not say that the result is at least 1. The loops instead walk the bits from the lowest up, one doubling of `bit` per turn, and test each one with `(place / bit) mod 2 == 1`. Below `bit`, every bit of `place` is already 0, so the first bit that is 1 is the lowest one. That keeps each operation at one turn per bit of n, O(log n), with nothing but arithmetic the verifier reads.

## The program

```una title="program/src/takings.una" verified="check, run, test" include="program/src/takings.una"
module takings

--- The smallest coin of the till: every amount here is a whole number of cents.
measure Cent

--- The step between two places of the tree. It is always a power of two; the type keeps only
--- that it is at least 1, which is what proves that every loop moves on.
pub kind Bit = Int where it >= 1

--- The lowest bit of `place` that is 1: the largest power of two that divides it.
low_bit(place: Int) -> Bit
  requires place >= 1
=
  var bit: Bit = 1
  for until bit * 2 > place decreases place - bit
    if (place / bit) mod 2 == 1
      stop
    bit = bit * 2
  bit

--- What place `place` of the tree holds. Place `p` is kept at index `p - 1` of `sums`.
part(sums: List[Int of Cent], place: Int) -> Int of Cent
  requires 1 <= place and place <= sums.len
=
  when sums.at(index: place - 1)
    is Some(amount) -> amount
    is None -> outside(place)

--- A read outside the tree. `requires false` makes every call an obligation that must be
--- unreachable, so the verifier proves that no read of `part` lands outside the list.
outside(place: Int) -> Int of Cent
  requires false
=
  0

--- Add `amount` to place `place` of the tree.
add_at(edit sums: List[Int of Cent], place: Int, amount: Int of Cent) -> Unit
  requires 1 <= place and place <= sums.len
  ensures sums.len == old(sums).len
=
  const before = part(sums, place)
  edit sums.set(index: place - 1, item: before + amount)

--- The tree of a period whose day `d` took `daily[d - 1]`, built in one pass: O(n).
pub tree_of(daily: List[Int of Cent]) -> List[Int of Cent]
  ensures result.len == daily.len
=
  var sums = daily
  for place in 1..sums.len
    const parent = place + low_bit(place)
    if parent <= sums.len
      const carried = part(sums, place)
      add_at(edit sums, place: parent, amount: carried)
  sums

--- Record `amount` on day `day`: a sale, or a refund when it is negative. O(log n).
pub record(edit sums: List[Int of Cent], day: Int, amount: Int of Cent) -> Unit
  requires 1 <= day and day <= sums.len
  ensures sums.len == old(sums).len
=
  var added: Nat = 0
  var bit: Bit = 1
  for until bit > sums.len decreases sums.len - bit
    const place = day + added
    if place > sums.len
      stop
    if (place / bit) mod 2 == 1
      add_at(edit sums, place: place, amount: amount)
      added = added + bit
    bit = bit * 2

--- The takings of days 1 to `day`, both included; 0 for day 0. O(log n).
pub takings_to(sums: List[Int of Cent], day: Int) -> Int of Cent
  requires 0 <= day and day <= sums.len
=
  var taken: Nat = 0
  var bit: Bit = 1
  var total: Int of Cent = 0
  for until day - taken < bit decreases day - taken - bit
    const place = day - taken
    if (place / bit) mod 2 == 1
      total = total + part(sums, place: place)
      taken = taken + bit
    bit = bit * 2
  total

--- The takings of days `first` to `last`, both included. O(log n).
pub takings_between(sums: List[Int of Cent], first: Int, last: Int) -> Int of Cent
  requires 1 <= first and first <= last and last <= sums.len
=
  takings_to(sums, day: last) - takings_to(sums, day: first - 1)

pub main() -> Unit
  uses @console: Console[print]
=
  const december: List[Int of Cent] = [41250, 38900, 52075, 47310, 61980, 88420, 93150, 39870,
    42515, 50260, 46895, 64330, 91275, 97640
  ]
  var sums = tree_of(december)
  @console.print("days 1 to 7: {takings_to(sums, day: 7)} cents")
  @console.print("days 8 to 14: {takings_between(sums, first: 8, last: 14)} cents")
  @console.print("days 1 to 14: {takings_to(sums, day: 14)} cents")
  record(edit sums, day: 3, amount: -12500)
  @console.print("after a refund of 12500 cents on day 3:")
  @console.print("days 1 to 7: {takings_to(sums, day: 7)} cents")
  @console.print("days 3 to 3: {takings_between(sums, first: 3, last: 3)} cents")

--- The takings of days 1 to `day`, added one day at a time: the slow sum the tree replaces.
naive_to(daily: List[Int of Cent], day: Int) -> Int of Cent
=
  var total: Int of Cent = 0
  for index in 0..<day
    when daily.at(index: index)
      is Some(amount) ->
        total = total + amount
      is None -> unit
  total

--- Whether the tree of `daily` gives the naive takings for every day, from 0 to the last.
agrees_everywhere(daily: List[Int of Cent]) -> Bool
=
  const sums = tree_of(daily)
  var agrees = true
  for day in 0..daily.len
    if takings_to(sums, day: day) != naive_to(daily, day: day)
      agrees = false
  agrees

--- The tree of `daily` after `amount` is recorded on day `day`.
after_record(daily: List[Int of Cent], day: Int, amount: Int of Cent) -> List[Int of Cent]
  requires 1 <= day and day <= daily.len
  ensures result.len == daily.len
=
  var sums = tree_of(daily)
  record(edit sums, day: day, amount: amount)
  sums

test "every prefix of a fortnight matches the naive sum"
  do agrees_everywhere([41250, 38900, 52075, 47310, 61980, 88420, 93150, 39870, 42515, 50260, 46895,
      64330, 91275, 97640
    ])
  expect result

test "every prefix of an odd-length period matches the naive sum"
  do agrees_everywhere([500, -200, 0, 1250, 75, 3000, 410, 9, 660, 1200, 35])
  expect result

test "no day before day 1 took anything"
  do takings_to(tree_of([41250, 38900]), day: 0)
  expect result == 0

test "a refund lowers every total that holds its day, and no other"
  do after_record([1000, 2000, 3000, 4000, 5000, 6000, 7000, 8000], day: 5, amount: -500)
  expect takings_to(result, day: 4) == 10000
  expect takings_to(result, day: 5) == 14500
  expect takings_to(result, day: 8) == 35500

test "a sale on the last day reaches only the last total"
  do after_record([1000, 2000, 3000], day: 3, amount: 250)
  expect takings_to(result, day: 2) == 3000
  expect takings_to(result, day: 3) == 6250

test "the takings of an empty period are 0"
  do takings_to(tree_of([]), day: 0)
  expect result == 0
```

`una run .` prints:

```text include="program/expected/output.txt"
days 1 to 7: 423085 cents
days 8 to 14: 432785 cents
days 1 to 14: 855870 cents
after a refund of 12500 cents on day 3:
days 1 to 7: 410585 cents
days 3 to 3: 39575 cents
```

Points worth reading in it:

- Place `p` is kept at index `p - 1`, so the list is as long as the period and holds no unused slot. `part` and `add_at` are the only code that turns a place into an index.
- `part` reads with `at`, which gives an `Option`. The `None` arm calls `outside`, whose `requires false` makes the verifier prove that the arm cannot be reached: with `1 <= place and place <= sums.len`, the index `place - 1` is inside the list, and `at` gives `Some`.
- In `record`, the loop runs until `bit` is past the length of the list, and stops early once `place` is past the last day. The stop is the textbook loop's own condition; the `until` gives the measure its bound.
- `tree_of` builds the tree in O(n): it copies the takings, then adds each place to its parent, `place + low_bit(place)`, when the parent is a day of the period. `low_bit` costs one turn per 0 at the end of `place`, which is less than two turns per place on average.
- Each loop turn writes the list at most once. Up to una 0.5.7, two writes of one list in one turn copied the list and made the loop O(n^2) (una#3026); una 0.6.0 does both in place.
- `naive_to`, `agrees_everywhere` and `after_record` exist for the tests: the first is the slow sum that the tree replaces.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test takings "every prefix of a fortnight matches the naive sum" ... ok
test takings "every prefix of an odd-length period matches the naive sum" ... ok
test takings "no day before day 1 took anything" ... ok
test takings "a refund lowers every total that holds its day, and no other" ... ok
test takings "a sale on the last day reaches only the last total" ... ok
test takings "the takings of an empty period are 0" ... ok

6 tests: 6 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| Every place the build, the update and the query read or write is a day of the period, 1 to n | proven | The `requires` of `part` and `add_at`, at every call. |
| Every index into the list is inside it | proven | For writes, the precondition of `set` in `add_at`. For reads, the `requires false` of `outside`, called in the `None` arm of `part`: the contract of `at` and the `requires` of `part` prove that arm unreachable. |
| The step `bit` is never 0 | proven | The kind `Bit`, at its first value and at every doubling. It is also what proves that `(place / bit)` never divides by 0. |
| The query, the update and `low_bit` end | proven | Each is a `for until` with a measure: `day - taken - bit`, `sums.len - bit` and `place - bit`. |
| The build ends | by construction | A `for` over a range fixed before it starts. |
| The build and an update keep the length of the tree | proven | The `ensures` of `tree_of`, `add_at` and `record`. |
| Amounts are never mixed with plain numbers | proven | `measure Cent`: a rule of the checker. |
| `bit` is a power of two, and the place a loop visits has no bit below `bit` that is 1 | by construction | `bit` starts at 1 and only doubles. No contract states it: a power of two is not in the language of contracts. |
| Every answer equals the plain sum of the days | tested | The run and six tests, two of them over every prefix of a period. Outside the package, a model in Python checked 6,187 answers of random sales, refunds and questions, on periods of 1, 2, 37, 64, 365 and 1,000 days. |
| Each update and each question costs O(log n), and the build O(n) | not checked | It follows from one doubling of `bit` per turn. Measured, not proven: see Limits. |

Keep place `p` at index `p`, forgetting that places count from 1 and indexes from 0, and the package is refused:

```diff include="program..refused/1:src/takings.una"
--- a/src/takings.una
+++ b/src/takings.una
@@ -39,7 +39,7 @@
   ensures sums.len == old(sums).len
 =
   const before = part(sums, place)
-  edit sums.set(index: place - 1, item: before + amount)
+  edit sums.set(index: place, item: before + amount)
 
 --- The tree of a period whose day `d` took `daily[d - 1]`, built in one pass: O(n).
 pub tree_of(daily: List[Int of Cent]) -> List[Int of Cent]
```

`una check .` answers with [U5001](/docs/errors/U5001/) and a counterexample: a period of one day, whose place 1 would be written at index 1, one past the end.

```text include="refused/1/expected/rendered.txt"
[U5001] Error: precondition `0 <= place and place < sums.len` of this call is refuted
    ╭─[ src/takings.una:42:3 ]
    │
 42 │   edit sums.set(index: place, item: before + amount)
    │   ─────────────────────────┬────────────────────────
    │                            ╰────────────────────────── precondition `0 <= place and place < sums.len` of this call is refuted
    │
    │ Help 1: repair 1: add `requires 0 <= place and place < sums.len` to the enclosing function; its callers then prove it
    │
    │ Help 2: repair 2: add a guard (`if` or a `when` arm) that handles the values where `0 <= place and place < sums.len` does not hold
    │
    │ Help 3: repair 3 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, 0 <= place and place < sums.len) else fail <Variant>`
    │
    │ Note 1: obligation ob-ab40cdd15e00 (precondition) is refuted: 0 <= place and place < sums.len
    │
    │ Note 2: counterexample: amount = 0, before = 0, place = 1, sums = List#0, sums.len = 1
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

Leave out the test that the parent is still a day of the period, and the build is refused:

```diff include="program..refused/2:src/takings.una"
--- a/src/takings.una
+++ b/src/takings.una
@@ -48,9 +48,8 @@
   var sums = daily
   for place in 1..sums.len
     const parent = place + low_bit(place)
-    if parent <= sums.len
-      const carried = part(sums, place)
-      add_at(edit sums, place: parent, amount: carried)
+    const carried = part(sums, place)
+    add_at(edit sums, place: parent, amount: carried)
   sums
 
 --- Record `amount` on day `day`: a sale, or a refund when it is negative. O(log n).
```

The counterexample is again a period of one day: place 1 passes its sum to place 2, which does not exist.

```text include="refused/2/expected/rendered.txt"
[U5001] Error: precondition `1 <= parent and parent <= sums.len` of this call is refuted
    ╭─[ src/takings.una:52:5 ]
    │
 38 │   requires 1 <= place and place <= sums.len
    │            ────────────────┬───────────────
    │                            ╰───────────────── requires clause
    │
 52 │     add_at(edit sums, place: parent, amount: carried)
    │     ────────────────────────┬────────────────────────
    │                             ╰────────────────────────── precondition `1 <= parent and parent <= sums.len` of this call is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `1 <= parent and parent <= sums.len` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, 1 <= parent and parent <= sums.len) else fail <Variant>`
    │
    │ Note 1: obligation ob-9a397c49c1b5 (precondition) is refuted: 1 <= parent and parent <= sums.len
    │
    │ Note 2: counterexample: daily = List#0, parent = 2, place = 1, sums = List#0, sums.len = 1
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

Make the same mistake on the read side, `at(index: place)` in `part`, and the package is refused too. `at` would give `None` for the last day, and the call to `outside` in that arm is then reachable:

```diff include="program..refused/3:src/takings.una"
--- a/src/takings.una
+++ b/src/takings.una
@@ -22,7 +22,7 @@
 part(sums: List[Int of Cent], place: Int) -> Int of Cent
   requires 1 <= place and place <= sums.len
 =
-  when sums.at(index: place - 1)
+  when sums.at(index: place)
     is Some(amount) -> amount
     is None -> outside(place)
 
```

```text include="refused/3/expected/rendered.txt"
[U5001] Error: precondition `false` of this call is refuted
    ╭─[ src/takings.una:27:16 ]
    │
 27 │     is None -> outside(place)
    │                ───────┬──────
    │                       ╰──────── precondition `false` of this call is refuted
    │
 32 │   requires false
    │            ──┬──
    │              ╰──── requires clause
    │
    │ Note 1: obligation ob-5ce619ff3470 (precondition) is refuted: false
    │
    │ Note 2: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

The textbook Fenwick tree is a few lines over an array of n + 1 numbers, with `i & -i` for the lowest bit and the loops `while i <= n` and `while i > 0`. The array starts at index 1 to make the bit arithmetic work, and that convention lives in a comment. A mix of the two conventions, or a loop that runs one place too far, shows up at run time as a wrong total or a read outside the array, for the inputs that reach it.

In Una the convention is in two headers, and a call that breaks it is an error of `una check`, with the period that breaks it. The loops carry a measure, so a loop that would not end, for example because the step could be 0, is refused as well. The cost is a few more lines: a bit test by division in place of a mask, and a kind for the step.

## Limits

- The verifier proves where the loops go, not what they add up. That every answer is the sum of its days is tested, on the inputs the tests and the model name, not proven: contracts can speak of a list's length, not of the sum of its elements.
- The cost is stated and measured, not proven. With una 0.5.5 on one machine, 40,000 random operations took 1.65 s on a period of 1,024 days, 1.84 s at 4,096, 2.13 s at 16,384 and 2.38 s at 65,536: each fourfold period adds about the same time, as O(log n) predicts. Making up the takings and building the tree took 0.03, 0.06, 0.16, 0.58 and 2.22 s for 1,024, 4,096, 16,384, 65,536 and 262,144 days, close to four times as long for each fourfold period: O(n). Timing runs are not part of the check.
- A refund larger than the day's takings makes a total negative, and nothing stops it: an amount is any `Int of Cent`. A shop that must refuse such a refund checks it before `record`.
- The period is fixed when the tree is built. Adding a day means building a new tree, O(n); a shop that keeps a year opens one tree per year.
- Only sums, or another operation that can be undone, fit. The largest sale of a range needs a segment tree.
