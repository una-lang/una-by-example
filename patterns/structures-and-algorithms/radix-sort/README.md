---
pattern: 1
title: LSD radix sort
summary: A parcel depot must put each morning's parcels in postal-code order for its sorting belt, in time linear in the number of parcels.
editions: ["0.5"]
codes: [U5001, U5002]
---

# LSD radix sort

Parcels ordered by postal code in five stable passes, one per digit, with each digit a refined kind, every read and write of the ten buckets proven inside them, and the length of the list proven kept by every pass.

## The problem

A parcel depot unloads its trucks in the morning in whatever order the parcels come off, and sends them down a sorting belt whose chutes are arranged by postal code. The belt needs the parcels in postal-code order, and parcels with the same code in the order they came off, since the order of unloading is the order of the scan records. A morning is tens of thousands of parcels, and the keys are short and fixed: five digits.

## How it works

A least-significant-digit radix sort orders the list one digit at a time, starting from the units digit. Each pass is a counting sort on that one digit:

1. **Count** how many parcels have each digit, 0 to 9.
2. **Start positions**: the parcels with digit `d` start after all those with a smaller digit, so the start of `d` is the sum of the counts below it.
3. **Place** each parcel, in the order of the list, at the next free position of its digit.

Step 3 keeps parcels with the same digit in the order they came in: the pass is stable. So after the pass on the tens digit, the parcels are in order on the tens digit, and those with the same tens digit are still in order on the units digit. After five passes they are in order on the whole code.

Each pass is O(n + 10), so the sort is O(5 × (n + 10)), linear in n, with no comparison of two keys at all. Reach for it when the keys are short, fixed-width and numeric: postal codes, dates, fixed-length ids. When keys are long, of any width, or compared by a rule rather than by digits, a comparison sort such as `sort` is simpler and fast enough.

```mermaid
flowchart LR
    accTitle: The parcels go through five passes, on the units, tens, hundreds, thousands and ten-thousands digits. Each pass counts the parcels per digit, turns the counts into start positions, and places each parcel at the next start of its digit
    U["unloaded order"] --> P0["pass on the units digit"]
    P0 --> P1["pass on the tens digit"]
    P1 --> P2["pass on the hundreds digit"]
    P2 --> P3["pass on the thousands digit"]
    P3 --> P4["pass on the ten-thousands digit"]
    P4 --> B["belt order"]
```

## Una's form

The digit is a refined kind, and so are the two lists of ten that a pass keeps ([contracts](/learn/contracts/)):

```una include="program/src/depot.una#Digit..Buckets"
--- One decimal digit: the index of a bucket.
pub kind Digit = Int where 0 <= it and it < 10

--- A power of ten that a key is divided by to bring a digit to the end.
pub kind Scale = Int where it >= 1

--- A five-digit postal code.
pub kind Postal = Int where 0 <= it and it < 100000

--- One count, or one start position, per digit: exactly ten.
pub kind Buckets = List[Int] where it.len == 10
```

A digit is computed with `mod 10`, and the result type makes that an obligation: the function is refused unless every result is from 0 to 9. The power of ten it divides by is a `Scale`, at least 1, so the division is proven as well:

```una include="program/src/depot.una#digit"
--- Digit `place` of a postal code, counted from the last: place 0 is the units.
digit(postal: Postal, place: Int) -> Digit
=
  var scale: Scale = 1
  for step in 1..place
    scale = scale * 10
  (postal / scale) mod 10
```

Every read and write of the counts and of the start positions is at a `Digit`, or at the index of a loop over `0..9`, inside a `Buckets` of length ten. A read of a list gives an `Option`; its `None` arm calls `outside`, a function that `requires false`, so the verifier must prove that the arm is never taken. The same idiom guards the reads of [Dijkstra's shortest paths](/patterns/structures-and-algorithms/dijkstra/).

What the verifier cannot see is the values in those lists. A loop keeps the length of a list it only `set`s, and the refinement of its kind, but not what it holds. So the start position that places a parcel is a number the verifier knows nothing about, and the placement checks it where it is used:

```una include="program/src/depot.una#sort_pass"
--- One stable pass: the parcels ordered by digit `place`, those with the same digit kept in the
--- order they came in.
pub sort_pass(parcels: List[Parcel], place: Int) -> List[Parcel]
  ensures result.len == parcels.len
=
  var next: Buckets = starts(counts(parcels, place: place))
  var out: List[Parcel] = parcels
  for parcel in parcels
    const d = digit(parcel.postal, place: place)
    const at = when next.at(index: d)
      is Some(p) -> p
      is None -> outside(d)
    if 0 <= at and at < out.len
      edit out.set(index: at, item: parcel)
    edit next.set(index: d, item: at + 1)
  out
```

Each pass states that it keeps the length, and the sort keeps it through its loop over the five places by calling a helper whose parameter is `edit` and whose `ensures` says the length is unchanged ([memory](/learn/memory/)):

```una include="program/src/depot.una#pass_in_place..by_postal"
--- One pass, in place.
pass_in_place(edit parcels: List[Parcel], place: Int) -> Unit
  ensures parcels.len == old(parcels).len
=
  parcels = sort_pass(parcels, place: place)

--- The parcels ordered by postal code, five passes from the units digit up. Each pass is stable,
--- so after the pass on a digit, the parcels are in order on that digit and every digit below it.
pub by_postal(parcels: List[Parcel]) -> List[Parcel]
  ensures result.len == parcels.len
=
  var now: List[Parcel] = parcels
  for place in 0..4
    pass_in_place(edit now, place: place)
  now
```

What makes the form Una's own is where the bounds live: in the kinds of the digit and of the buckets, so a digit that is not a digit, or a bucket that is not one of the ten, is a refused program, not an index error on some morning's input.

## The program

```una title="program/src/depot.una" verified="check, run, test" include="program/src/depot.una"
module depot

--- One decimal digit: the index of a bucket.
pub kind Digit = Int where 0 <= it and it < 10

--- A power of ten that a key is divided by to bring a digit to the end.
pub kind Scale = Int where it >= 1

--- A five-digit postal code.
pub kind Postal = Int where 0 <= it and it < 100000

--- One count, or one start position, per digit: exactly ten.
pub kind Buckets = List[Int] where it.len == 10

--- A parcel on the sorting belt.
pub kind Parcel
  id: Text
  postal: Postal

--- What a read outside the ten buckets would give. `requires false` holds at no call, so the
--- verifier must prove every arm that calls it unreachable.
outside(index: Int) -> Int
  requires false
=
  index

--- Digit `place` of a postal code, counted from the last: place 0 is the units.
digit(postal: Postal, place: Int) -> Digit
=
  var scale: Scale = 1
  for step in 1..place
    scale = scale * 10
  (postal / scale) mod 10

--- How many parcels have each digit at `place`.
counts(parcels: List[Parcel], place: Int) -> Buckets
=
  var tally: Buckets = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
  for parcel in parcels
    const d = digit(parcel.postal, place: place)
    const now = when tally.at(index: d)
      is Some(c) -> c
      is None -> outside(d)
    edit tally.set(index: d, item: now + 1)
  tally

--- Where the parcels of each digit start in the output: the sum of the counts of the digits below
--- it.
starts(tally: Buckets) -> Buckets
=
  var first: Buckets = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
  var total = 0
  for d in 0..9
    edit first.set(index: d, item: total)
    const c = when tally.at(index: d)
      is Some(c) -> c
      is None -> outside(d)
    total = total + c
  first

--- One stable pass: the parcels ordered by digit `place`, those with the same digit kept in the
--- order they came in.
pub sort_pass(parcels: List[Parcel], place: Int) -> List[Parcel]
  ensures result.len == parcels.len
=
  var next: Buckets = starts(counts(parcels, place: place))
  var out: List[Parcel] = parcels
  for parcel in parcels
    const d = digit(parcel.postal, place: place)
    const at = when next.at(index: d)
      is Some(p) -> p
      is None -> outside(d)
    if 0 <= at and at < out.len
      edit out.set(index: at, item: parcel)
    edit next.set(index: d, item: at + 1)
  out

--- One pass, in place.
pass_in_place(edit parcels: List[Parcel], place: Int) -> Unit
  ensures parcels.len == old(parcels).len
=
  parcels = sort_pass(parcels, place: place)

--- The parcels ordered by postal code, five passes from the units digit up. Each pass is stable,
--- so after the pass on a digit, the parcels are in order on that digit and every digit below it.
pub by_postal(parcels: List[Parcel]) -> List[Parcel]
  ensures result.len == parcels.len
=
  var now: List[Parcel] = parcels
  for place in 0..4
    pass_in_place(edit now, place: place)
  now

--- The parcels that came off the trucks this morning, in the order they were unloaded.
pub morning() -> List[Parcel] = [Parcel(id: "P-101", postal: 30115),
  Parcel(id: "P-102", postal: 10001), Parcel(id: "P-103", postal: 94103),
  Parcel(id: "P-104", postal: 30114), Parcel(id: "P-105", postal: 10001),
  Parcel(id: "P-106", postal: 60601), Parcel(id: "P-107", postal: 30115),
  Parcel(id: "P-108", postal: 2134)
]

--- A postal code as five digits, with its leading zeros.
five_digits(postal: Postal) -> Text
=
  const plain = "{postal}"
  var pad = ""
  for k in 1..5 - plain.len
    pad = "{pad}0"
  "{pad}{plain}"

pub main() -> Unit
  uses @console: Console[print]
=
  const parcels = morning()
  @console.print("unloaded: {parcels.map(each: fn(p) -> p.id)}")
  for p in by_postal(parcels)
    @console.print("  {five_digits(p.postal)}  {p.id}")

--- The next state of a linear congruential generator, with the constants of the C standard's
--- example `rand`.
next_seed(seed: Int) -> Int = (seed * 1103515245 + 12345) mod 2147483648

--- `length` parcels with postal codes drawn from the generator started at `seed`, from a few codes
--- so that many repeat. A parcel's id is its position in the list.
random_parcels(length: Int, seed: Int) -> List[Parcel]
=
  var out: List[Parcel] = []
  var state = seed
  for k in 0..length - 1
    state = next_seed(state)
    const pick = (state / 65536) mod 8
    const codes: List[Postal] = [10001, 10010, 2134, 94103, 30115, 0, 30215, 31115]
    const postal: Postal = codes.at(index: pick)
      if none use 0
    out = out.append(item: Parcel(id: "{k}", postal: postal))
  out

--- The order a stable sort by postal code gives, computed another way: `sort` of the postal code
--- times 1000, plus the position, which ties equal codes by where they came in. It holds for lists
--- shorter than 1000 parcels. The result is the parcels' ids in that order.
reference(parcels: List[Parcel]) -> List[Text]
=
  var keys: List[Int] = []
  var position = 0
  for p in parcels
    keys = keys.append(item: p.postal * 1000 + position)
    position = position + 1
  keys.sort().map(each: fn(k) -> "{k mod 1000}")

--- How many of `rounds` random lists `by_postal` orders exactly as the reference does.
agreements(rounds: Int) -> Int
=
  var agreed = 0
  for round in 1..rounds
    const parcels = random_parcels(length: 1 + round mod 40, seed: round)
    if by_postal(parcels).map(each: fn(p) -> p.id) == reference(parcels)
      agreed = agreed + 1
  agreed

test "the morning's parcels come out by postal code"
  do by_postal(morning()).map(each: fn(p) -> p.postal)
  expect result == [2134, 10001, 10001, 30114, 30115, 30115, 60601, 94103]

test "parcels with the same code keep the order they were unloaded in"
  do by_postal(morning()).map(each: fn(p) -> p.id)
  expect result == ["P-108", "P-102", "P-105", "P-104", "P-101", "P-107", "P-106", "P-103"]

test "two hundred random lists come out as a stable comparison sort orders them"
  do agreements(rounds: 200)
  expect result == 200

test "a pass on one digit orders by that digit only, stably"
  do sort_pass([Parcel(id: "a", postal: 19), Parcel(id: "b", postal: 21),
      Parcel(id: "c", postal: 11)
    ], place: 0).map(each: fn(p) -> p.id)
  expect result == ["b", "c", "a"]

test "no parcels give no parcels"
  do by_postal([])
  expect result == []
```

`una run .` sorts one morning's eight parcels:

```text include="program/expected/output.txt"
unloaded: ["P-101", "P-102", "P-103", "P-104", "P-105", "P-106", "P-107", "P-108"]
  02134  P-108
  10001  P-102
  10001  P-105
  30114  P-104
  30115  P-101
  30115  P-107
  60601  P-106
  94103  P-103
```

Points worth reading in it:

- `out` starts as a copy of the parcels, and the third step of each pass writes every position of it once. A list in Una holds a value in every cell, so there is no empty output to start from.
- Parcels `P-102` and `P-105` share the code `10001`, as do `P-101` and `P-107`. They come out in the order they were unloaded, because every pass is stable.
- The postal code `02134` is the number 2134. The digit function reads it as five digits all the same, and `five_digits` prints its leading zero.
- `reference` computes the order a stable sort gives another way: `sort` of the code times a thousand plus the position, which holds for lists shorter than 1000 parcels. The random test compares the two on 200 lists, from 1 to 40 parcels long, drawn from eight codes so that many repeat, and so that each of the five passes is needed: two codes differ only in the hundreds digit, and two only in the thousands digit.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test depot "the morning's parcels come out by postal code" ... ok
test depot "parcels with the same code keep the order they were unloaded in" ... ok
test depot "two hundred random lists come out as a stable comparison sort orders them" ... ok
test depot "a pass on one digit orders by that digit only, stably" ... ok
test depot "no parcels give no parcels" ... ok

5 tests: 5 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| Every digit is from 0 to 9 | proven | The refinement of `Digit`, an obligation at the result of `digit`; the division by a `Scale`, at least 1. |
| Every read and write of the counts and of the start positions is inside the ten buckets | proven | Reads: the `None` arms call `outside`, whose `requires false` the verifier proves unreachable. Writes: the `requires` of `set`, from `Digit`, or the index of a loop over `0..9`, and `Buckets`. |
| Each pass, and the whole sort, keeps the number of parcels | proven | The `ensures` of `sort_pass`, `pass_in_place` and `by_postal`. |
| Every placement writes inside the output, and the start positions are the prefix sums, so no parcel is skipped | tested | Checked at use: the `if 0 <= at and at < out.len` guard drops a write that would fall outside. That it never drops one is tested: a skipped parcel would leave another in its place, which the tests would see. Not proven: a loop forgets the values of a list (ube#272, una#1623). |
| The result is in postal-code order, and stable | tested | Three tests on the morning's and hand-made lists, and 200 random lists against `reference`. |
| The sort is O(5 × (n + 10)) | by construction | Five passes, each three loops over the parcels or the ten buckets, with `set` O(1) on a list held once (the standard library's costs, ADR 0107). The first write of `out` in a pass copies it, since `parcels` still holds the same list. Not measured here. |
| The postal codes on the parcels are the real ones | assumed | The program holds them; a depot reads its scanner. |

Divide without taking the last digit, and the result is not a digit:

```diff include="program..refused/1:src/depot.una"
--- a/src/depot.una
+++ b/src/depot.una
@@ -30,7 +30,7 @@
   var scale: Scale = 1
   for step in 1..place
     scale = scale * 10
-  (postal / scale) mod 10
+  postal / scale
 
 --- How many parcels have each digit at `place`.
 counts(parcels: List[Parcel], place: Int) -> Buckets
```

```text include="refused/1/expected/rendered.txt"
[U5002] Error: refinement `0 <= result and result < 10` could not be proven (the loop forgets every fact about `scale` but the refinements of its type, so the counterexample sets `scale` freely; guard the use with an `if`, or move the update into a helper with an `edit` parameter whose `ensures` states what the use needs)
    ╭─[ src/depot.una:28:1 ]
    │
  4 │ pub kind Digit = Int where 0 <= it and it < 10
    │                            ─────────┬─────────
    │                                     ╰─────────── where clause
    │
 28 │ digit(postal: Postal, place: Int) -> Digit
    │ ──┬──
    │   ╰──── refinement `0 <= result and result < 10` could not be proven (the loop forgets every fact about `scale` but the refinements of its type, so the counterexample sets `scale` freely; guard the use with an `if`, or move the update into a helper with an `edit` parameter whose `ensures` states what the use needs)
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `0 <= result and result < 10` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, 0 <= result and result < 10) else fail <Variant>`
    │
    │ Note 1: obligation ob-68202964d302 (refinement) is unknown: 0 <= result and result < 10
    │
    │ Note 2: run `una explain U5002` for an explanation
────╯
```

Let the loop over the buckets run to 10, one past the last, and the write and the read of bucket 10 are refused:

```diff include="program..refused/2:src/depot.una"
--- a/src/depot.una
+++ b/src/depot.una
@@ -50,7 +50,7 @@
 =
   var first: Buckets = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
   var total = 0
-  for d in 0..9
+  for d in 0..10
     edit first.set(index: d, item: total)
     const c = when tally.at(index: d)
       is Some(c) -> c
```

```text include="refused/2/expected/rendered.txt"
[U5002] Error: precondition `0 <= d and d < first.len` of this call could not be proven (the loop forgets every fact about the list `first` but the refinements of its type, and its length when the loop only `set`s its elements, so the counterexample sets `first` freely; guard the use with an `if`, or move the update into a helper with an `edit` parameter whose `ensures` states what the use needs)
    ╭─[ src/depot.una:54:5 ]
    │
 54 │     edit first.set(index: d, item: total)
    │     ──────────────────┬──────────────────
    │                       ╰──────────────────── precondition `0 <= d and d < first.len` of this call could not be proven (the loop forgets every fact about the list `first` but the refinements of its type, and its length when the loop only `set`s its elements, so the counterexample sets `first` freely; guard the use with an `if`, or move the update into a helper with an `edit` parameter whose `ensures` states what the use needs)
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `0 <= d and d < first.len` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, 0 <= d and d < first.len) else fail <Variant>`
    │
    │ Note 1: obligation ob-53c6a67113d6 (precondition) is unknown: 0 <= d and d < first.len
    │
    │ Note 2: run `una explain U5002` for an explanation
────╯
[U5002] Error: precondition `false` of this call could not be proven (the loop forgets every fact about the list `first` and `total` but the refinements of their types, and the length of `first` when the loop only `set`s its elements, so the counterexample sets `first` and `total` freely; guard the use with an `if`, or move the update into a helper with an `edit` parameter whose `ensures` states what the use needs)
    ╭─[ src/depot.una:57:18 ]
    │
 23 │   requires false
    │            ──┬──
    │              ╰──── requires clause
    │
 57 │       is None -> outside(d)
    │                  ─────┬────
    │                       ╰────── precondition `false` of this call could not be proven (the loop forgets every fact about the list `first` and `total` but the refinements of their types, and the length of `first` when the loop only `set`s its elements, so the counterexample sets `first` and `total` freely; guard the use with an `if`, or move the update into a helper with an `edit` parameter whose `ensures` states what the use needs)
    │
    │ Note 1: obligation ob-f70c7bf3bc46 (precondition) is unknown: false
    │
    │ Note 2: run `una explain U5002` for an explanation
────╯
```

Drop the check on the start position, and the placement is refused with a counterexample: nothing the verifier knows keeps the position inside the output:

```diff include="program..refused/3:src/depot.una"
--- a/src/depot.una
+++ b/src/depot.una
@@ -70,8 +70,7 @@
     const at = when next.at(index: d)
       is Some(p) -> p
       is None -> outside(d)
-    if 0 <= at and at < out.len
-      edit out.set(index: at, item: parcel)
+    edit out.set(index: at, item: parcel)
     edit next.set(index: d, item: at + 1)
   out
 
```

```text include="refused/3/expected/rendered.txt"
[U5001] Error: precondition `0 <= at and at < out.len` of this call is refuted
    ╭─[ src/depot.una:73:5 ]
    │
 73 │     edit out.set(index: at, item: parcel)
    │     ──────────────────┬──────────────────
    │                       ╰──────────────────── precondition `0 <= at and at < out.len` of this call is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `0 <= at and at < out.len` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, 0 <= at and at < out.len) else fail <Variant>`
    │
    │ Note 1: obligation ob-2f340cb89514 (precondition) is refuted: 0 <= at and at < out.len
    │
    │ Note 2: counterexample: at = -1, d = 0, next = List#1, next.len = 10, out = List#0, out.len = 1, parcel = Parcel#0, parcel.postal = 0, parcels = List#0, parcels.len = 1
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

The first two are refused as obligations the verifier could not prove (U5002), since a loop forgets the facts the verifier would need to build a counterexample; the third is refuted (U5001), with values that break it. Una refuses all three.

## What it replaces elsewhere

A radix sort is a few loops in any language, and its bugs are in the indices: a digit taken without the modulo, a bucket array one short, a start position off by one. A digit out of range or a bucket past the end is usually an exception at run time, or in some languages a write into the memory beside the array. Here the digit and the buckets are kinds, so those are refused programs. The start positions are where this entry stops proving: they are checked where they are used, as code in other languages would check them, and tested.

## Limits

- **The prefix sums are tested, not proven.** That each start position is the number of parcels with a smaller digit, and so inside the output, is checked where it is used and tested, not proven: a loop forgets the values of a list. ube#272 tracks proving it once una#1623 lets a loop keep such a fact.
- **The guard hides a wrong start position.** If a start position were ever outside the output, the guard would skip the parcel, and whatever that position held would stay: the list would keep its length, but a parcel would be missing and another would appear twice. The random test would catch it; the verifier would not.
- **Order is tested.** That the result is sorted and stable is shown by the tests against `reference`, not proven.
- **Five digits, base ten.** The keys here are five decimal digits. Longer keys take more passes, and a larger base, such as 256 on bytes, takes fewer passes and more buckets.
- **A copy per pass.** Each pass builds a new list of parcels, so the sort uses O(n) memory beyond its input. The first `set` of a pass copies `out`, and the rest update it in place, by the standard library's stated costs; this page did not measure it.
