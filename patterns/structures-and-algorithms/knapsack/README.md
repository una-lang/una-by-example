---
pattern: 1
title: 0/1 knapsack
summary: Which parcels should one van carry, when each earns a fee, each weighs something, and the van holds only so much?
editions: ["0.5"]
codes: [U5001]
---

# 0/1 knapsack

Dynamic programming over one row of a table, filled from the largest room down, with every read and write proven inside the row and the weight of the load proven within the van's capacity.

## The problem

A courier has one van for the morning run. It holds 1000 kilograms. Eight parcels are waiting, 1460 kilograms in all, and each earns a fee on delivery. The van cannot take them all, and a parcel goes whole or not at all. Which ones earn the most together? Taking the best fee per kilogram first is the obvious rule, and it is wrong: here it loads 730 kilograms for 134500 cents and leaves 270 kilograms empty, while the best load earns 151500. Trying every subset is exact, and doubles its work with each parcel.

## How it works

The 0/1 knapsack is filled by dynamic programming over the room left in the van. A row holds, for each whole number of kilograms of room from 0 up to the capacity, the most value that fits in that room with the parcels seen so far. A parcel of weight w and value v updates the entry for room r to the larger of the entry as it stands, the best load without the parcel, and v plus the entry for r - w, the best load with it. One row is enough when it is filled from the largest room down: the entry for r - w that the update reads is then still the one from before this parcel, so no entry counts the parcel twice. Filled upwards, the same loop reads entries that already hold the parcel and solves the unbounded knapsack, where each parcel may go in any number of times. The test "a parcel is loaded at most once" fails if the loop runs upwards.

The row gives only the best value. To say which parcels make it, each parcel also keeps a row of flags, one per room: whether its update won there. A walk back from the last parcel, with the whole capacity as room, takes a parcel when its flag for the room left is set, and then has that much less room.

Reach for it when the items are whole, their weights are whole numbers of a small unit, and the capacity is modest. When items can be split, the best value per kilogram first is optimal and costs only a sort. When weights are large or fine-grained, the row grows with them, and a branch and bound search or a solver of integer programs is the usual choice.

The program fills the row once per parcel, then walks back:

```mermaid
flowchart TD
    accTitle: The loops of fill, which update one row per parcel from the largest room down, and the walk back of recover, which picks the parcels whose flags are set
    start["best: one zero per room, 0 to the capacity"] --> outer{"another parcel?"}
    outer -- yes --> flags["rooms: one false flag per room"]
    flags --> inner{"another room, from the capacity down to the parcel's weight?"}
    inner -- yes --> compare{"best at room minus weight, plus the value, above best at room?"}
    compare -- yes --> write["best at room: that sum, and the flag of room set"]
    compare -- no --> inner
    write --> inner
    inner -- no --> keep["rooms added to taken"]
    keep --> outer
    outer -- no --> walk{"walking back: another parcel, last to first?"}
    walk -- yes --> took{"its flag for the room left set, and it fits?"}
    took -- yes --> pick["chosen, and the room left drops by its weight"]
    took -- no --> walk
    pick --> walk
    walk -- no --> done["the chosen parcels, their weight and value"]
```

For n parcels and a capacity of W kilograms, `fill` takes O(n·W) time: each parcel makes its row of W + 1 flags, and runs one turn per room from W down to its weight, each turn two reads and at most two writes, all O(1). The row of values takes O(W) space. Recovery keeps the n rows of flags, so the table takes O(n·W) space in all, and the walk back takes O(n) time. This is pseudo-polynomial: polynomial in W, the number the capacity is, not in the length of its digits. The same van measured in grams makes the work a thousand times larger, and the knapsack problem in general is NP-hard. Timed with `una run` at doubling sizes, the run grows with n·W: about 0.3, 0.6, 1.3, 2.7 and 5.4 seconds of processor time for 100 parcels and a capacity of 1000, 2000, 4000, 8000 and 16000 kilograms.

## Una's form

The weights and values carry their units, and their bounds. A parcel weighs at least a kilogram, and a fee is never negative:

```una include="program/src/van.una#Kilogram..Parcel"
--- Weight, in whole kilograms.
measure Kilogram

--- Money, in cents.
measure Cent

--- The weight of a parcel: at least one kilogram.
pub kind Mass = Int of Kilogram where it >= 1

--- An amount of money that is never negative.
pub kind Worth = Int of Cent where it >= 0

--- A parcel offered for the van: what it is, what it weighs, and what delivering it earns.
pub kind Parcel
  label: Text
  weight: Mass
  value: Worth
```

The row is an `Array[Worth]`, a fixed-length array built at its length by `array_filled`. `get` and `set` on it have a precondition, an index inside the array, and its elements keep their refinement, so every entry the program writes must be proven at least 0. The flags of each parcel are an `Array[Bool]` of the same length. The inner loop walks `step` from 0 to `last - weight`, and the room is `last - step`, the descending order the algorithm needs from a range that counts up:

```una include="program/src/van.una#fill"
--- The 0/1 knapsack table of `parcels` for a van of `capacity`: one row, filled once per parcel
--- from the largest room down, so that no entry counts a parcel twice.
pub fill(parcels: List[Parcel], capacity: Int of Kilogram) -> Table
  requires capacity >= 0
  ensures result.best.len == capacity.magnitude() + 1
=
  const last = capacity.magnitude()
  const nothing: Worth = 0
  var best: Array[Worth] = array_filled(length: last + 1, value: nothing)
  var taken: List[Array[Bool]] = []
  for parcel in parcels
    const weight = parcel.weight.magnitude()
    var rooms = array_filled(length: last + 1, value: false)
    for step in 0..last - weight
      const room = last - step
      const loaded: Worth = best.get(index: room - weight) + parcel.value
      if loaded > best.get(index: room)
        edit best.set(index: room, item: loaded)
        edit rooms.set(index: room, item: true)
    taken = taken.append(item: rooms)
  Table(best, taken)
```

The loop's variable carries `0 <= step <= last - weight`, so the verifier proves `weight <= room <= last`: the read at `room - weight` and the read and write at `room` are inside the row, and so is the write to `rooms`. `loaded` is declared `Worth`, so the sum of an entry and a fee is proven at least 0 before it goes in. The units do not reach the indexes: `magnitude()` gives the number of kilograms as a plain `Int` where the program counts rooms.

The walk back is a recursive function. Its contract is the invariant of the walk: the weight it reports is at most the room it starts with, and the value it reports is at most the value of all the parcels it passes. The contract speaks of those two numbers, not of the list: that they are the sums of the parcels in `chosen` follows from the code, where the branch that takes a parcel adds it to both, and a test adds the list up again. `chosen` is an `edit` parameter, a list the walk adds to for its caller:

```una include="program/src/van.una#recover"
--- Walks back from parcel `index` to the first with `room` kilograms left, and adds to `chosen`,
--- in the order offered, each parcel the table took for the room left at its turn.
recover(parcels: List[Parcel], taken: List[Array[Bool]], index: Int, room: Int of Kilogram,
  edit chosen: List[Parcel]
) -> Load
  requires room >= 0
  ensures 0 <= result.weight and result.weight <= room and result.value <= result.offered
=
  when parcels.at(index)
    is None -> Load(weight: 0, value: 0, offered: 0)
    is Some(parcel) ->
      const took = when taken.at(index)
        is Some(rooms) -> rooms.at(index: room.magnitude()) == Some(true)
        is None -> false
      if took and parcel.weight <= room
        const rest = recover(parcels, taken, index: index - 1, room: room - parcel.weight,
          edit chosen
        )
        chosen = chosen.append(item: parcel)
        Load(weight: rest.weight + parcel.weight, value: rest.value + parcel.value,
          offered: rest.offered + parcel.value
        )
      else
        const rest = recover(parcels, taken, index: index - 1, room, edit chosen)
        Load(weight: rest.weight, value: rest.value, offered: rest.offered + parcel.value)
```

[Loops](/learn/loops/), [collections](/learn/collections/), [contracts](/learn/contracts/), [`edit` parameters](/learn/memory/#s16-2) and [units of measure](/learn/editions/#s19-3) teach the parts.

## The program

```una title="program/src/van.una" verified="check, run, test" include="program/src/van.una"
module van

--- Weight, in whole kilograms.
measure Kilogram

--- Money, in cents.
measure Cent

--- The weight of a parcel: at least one kilogram.
pub kind Mass = Int of Kilogram where it >= 1

--- An amount of money that is never negative.
pub kind Worth = Int of Cent where it >= 0

--- A parcel offered for the van: what it is, what it weighs, and what delivering it earns.
pub kind Parcel
  label: Text
  weight: Mass
  value: Worth

--- The table once every parcel is in. Entry `room` of `best` is the most value that fits in
--- `room` kilograms, from 0 up to the capacity. `taken` holds one row of flags per parcel, in the
--- order offered: whether the best load of each room, among the parcels up to that one, holds it.
pub kind Table
  best: Array[Worth]
  taken: List[Array[Bool]]

--- The 0/1 knapsack table of `parcels` for a van of `capacity`: one row, filled once per parcel
--- from the largest room down, so that no entry counts a parcel twice.
pub fill(parcels: List[Parcel], capacity: Int of Kilogram) -> Table
  requires capacity >= 0
  ensures result.best.len == capacity.magnitude() + 1
=
  const last = capacity.magnitude()
  const nothing: Worth = 0
  var best: Array[Worth] = array_filled(length: last + 1, value: nothing)
  var taken: List[Array[Bool]] = []
  for parcel in parcels
    const weight = parcel.weight.magnitude()
    var rooms = array_filled(length: last + 1, value: false)
    for step in 0..last - weight
      const room = last - step
      const loaded: Worth = best.get(index: room - weight) + parcel.value
      if loaded > best.get(index: room)
        edit best.set(index: room, item: loaded)
        edit rooms.set(index: room, item: true)
    taken = taken.append(item: rooms)
  Table(best, taken)

--- What a walk back through the table loads: the weight and value of the parcels it chooses,
--- and the value of every parcel it passes, chosen or not.
pub kind Load
  weight: Int of Kilogram
  value: Int of Cent
  offered: Int of Cent

--- Walks back from parcel `index` to the first with `room` kilograms left, and adds to `chosen`,
--- in the order offered, each parcel the table took for the room left at its turn.
recover(parcels: List[Parcel], taken: List[Array[Bool]], index: Int, room: Int of Kilogram,
  edit chosen: List[Parcel]
) -> Load
  requires room >= 0
  ensures 0 <= result.weight and result.weight <= room and result.value <= result.offered
=
  when parcels.at(index)
    is None -> Load(weight: 0, value: 0, offered: 0)
    is Some(parcel) ->
      const took = when taken.at(index)
        is Some(rooms) -> rooms.at(index: room.magnitude()) == Some(true)
        is None -> false
      if took and parcel.weight <= room
        const rest = recover(parcels, taken, index: index - 1, room: room - parcel.weight,
          edit chosen
        )
        chosen = chosen.append(item: parcel)
        Load(weight: rest.weight + parcel.weight, value: rest.value + parcel.value,
          offered: rest.offered + parcel.value
        )
      else
        const rest = recover(parcels, taken, index: index - 1, room, edit chosen)
        Load(weight: rest.weight, value: rest.value, offered: rest.offered + parcel.value)

--- The parcels to load, in the order offered, and what they weigh and earn.
pub kind Plan
  chosen: List[Parcel]
  load: Load

--- The parcels of `parcels` that earn the most together and fit in a van of `capacity`.
pub pack(parcels: List[Parcel], capacity: Int of Kilogram) -> Plan
  requires capacity >= 0
  ensures result.load.weight <= capacity and result.load.value <= result.load.offered
=
  const filled = fill(parcels, capacity)
  var chosen: List[Parcel] = []
  const load = recover(parcels, taken: filled.taken, index: parcels.len - 1, room: capacity,
    edit chosen
  )
  Plan(chosen, load)

--- The total weight of `parcels`, added up again from the list.
weight_of(parcels: List[Parcel]) -> Int of Kilogram
=
  var total: Int of Kilogram = 0
  for parcel in parcels
    total = total + parcel.weight
  total

--- The total value of `parcels`, added up again from the list.
value_of(parcels: List[Parcel]) -> Int of Cent
=
  var total: Int of Cent = 0
  for parcel in parcels
    total = total + parcel.value
  total

--- The parcels offered for one van, one morning.
offered() -> List[Parcel] = [Parcel(label: "pallet of tiles", weight: 420, value: 38000),
  Parcel(label: "washing machine", weight: 75, value: 12500),
  Parcel(label: "sofa", weight: 95, value: 21000),
  Parcel(label: "fridge", weight: 80, value: 15500), Parcel(label: "desk", weight: 60, value: 9000),
  Parcel(label: "boxes of books", weight: 310, value: 26000),
  Parcel(label: "piano", weight: 280, value: 52000),
  Parcel(label: "boiler", weight: 140, value: 24500)
]

pub main() -> Unit
  uses @console: Console[print]
=
  const capacity: Int of Kilogram = 1000
  const plan = pack(offered(), capacity)
  for parcel in plan.chosen
    @console.print("{parcel.label}: {parcel.weight} kg, {parcel.value} cents")
  @console.print("load: {plan.load.weight} of {capacity} kg, {plan.load.value} of {plan.load.offered} cents")

test "a parcel is loaded at most once"
  do fill([Parcel(label: "crate", weight: 2, value: 300)], capacity: 4)
  expect result.best.at(index: 4) == Some(300)

test "the load is worth the table's answer"
  do pack(offered(), capacity: 1000)
  expect Some(result.load.value) == fill(offered(), capacity: 1000).best.at(index: 1000)

test "the load's weight and value are those of the chosen parcels"
  do pack(offered(), capacity: 1000)
  expect result.load.weight == 980
  expect result.load.weight == weight_of(result.chosen)
  expect result.load.value == value_of(result.chosen)

test "the best value per kilogram first is not the best load"
  do pack([Parcel(label: "tools", weight: 10, value: 6000),
      Parcel(label: "tires", weight: 20, value: 10000),
      Parcel(label: "engine", weight: 30, value: 12000)
    ], capacity: 50)
  expect result.chosen.map(each: fn(parcel) -> parcel.label) == ["tires", "engine"]

test "a parcel heavier than the van stays behind"
  do pack([Parcel(label: "boat", weight: 1200, value: 90000)], capacity: 1000)
  expect result.chosen == [] and result.load.offered == 90000

test "an empty van takes nothing"
  do pack([Parcel(label: "desk", weight: 60, value: 9000)], capacity: 0)
  expect result.load.value == 0
```

`una run .` prints:

```text include="program/expected/output.txt"
washing machine: 75 kg, 12500 cents
sofa: 95 kg, 21000 cents
fridge: 80 kg, 15500 cents
boxes of books: 310 kg, 26000 cents
piano: 280 kg, 52000 cents
boiler: 140 kg, 24500 cents
load: 980 of 1000 kg, 151500 of 198500 cents
```

Three things to read in it:

- `fill` keeps one row of values, written in place. The rows of flags are kept only because the walk back needs them; a program that wants only the best value drops `taken` and needs O(W) space.
- The walk back checks `parcel.weight <= room` as well as the flag. In a correct table the flag is set only where the parcel fits, so the check never turns a parcel away. The verifier cannot see that, since it knows nothing about the flags' values; the check is what lets it prove that the reported weight fits.
- When `taken` has no row for a parcel, `took` is `false`. That arm is never reached, since `fill` adds one row per parcel, and if it were, it would leave the parcel out, never overload the van.
- `recover` adds a parcel to `chosen` after the call for the parcels before it returns, so the list comes out in the order the parcels were offered, though the walk goes from the last to the first.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test van "a parcel is loaded at most once" ... ok
test van "the load is worth the table's answer" ... ok
test van "the load's weight and value are those of the chosen parcels" ... ok
test van "the best value per kilogram first is not the best load" ... ok
test van "a parcel heavier than the van stays behind" ... ok
test van "an empty van takes nothing" ... ok

6 tests: 6 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| The row has one entry per kilogram of room, 0 to the capacity | proven | The `ensures` of `fill`, from the contract of `array_filled` and of `set`, which keeps the length. |
| Every `get` and `set` of the row, and every `set` of the flags, is inside its array | proven | The preconditions of `get` and `set`, at each call. The walk back reads the flags with `at`, which gives `None` outside and never fails. |
| Every entry of the row is at least 0 | proven | The element type `Worth`, at each write. |
| The weight the walk reports is at most the van's capacity | proven | The `ensures` of `recover` and of `pack`, by induction over the walk. |
| The weight and value reported are the sums of the parcels in `chosen` | by construction | The branch that takes a parcel appends it and adds its weight and value; the test "the load's weight and value are those of the chosen parcels" adds the list up again. |
| The value the walk reports is at most the value of all the parcels | proven | The same `ensures`: `value <= offered`. |
| `offered` is the sum of the values of all the parcels | by construction | Each step of the walk adds its parcel's value, chosen or not. |
| The value of the load is the best value that fits | tested | The run, six tests, and, outside the entry, an exhaustive search on 500 random sets of parcels run for its review. |
| The value of the load is the table's answer | tested | The test "the load is worth the table's answer". |
| No parcel is loaded twice | tested | The test "a parcel is loaded at most once" fails when the inner loop runs upwards. |
| The computation ends | by construction | Both loops walk a list or a range fixed before they start, and the walk back lowers `index` by one at each call. |
| O(n·W) time and O(n·W) space | by construction | One inner turn per parcel and room, with O(1) array reads and writes. Timed at doubling sizes, not measured by a test. |

Drop the check that the parcel fits from the walk back, trusting the flags alone, and the package is refused:

```diff include="program..refused/1:src/van.una"
--- a/src/van.una
+++ b/src/van.una
@@ -68,7 +68,7 @@
       const took = when taken.at(index)
         is Some(rooms) -> rooms.at(index: room.magnitude()) == Some(true)
         is None -> false
-      if took and parcel.weight <= room
+      if took
         const rest = recover(parcels, taken, index: index - 1, room: room - parcel.weight,
           edit chosen
         )
@@ -97,22 +97,6 @@
   )
   Plan(chosen, load)
 
---- The total weight of `parcels`, added up again from the list.
-weight_of(parcels: List[Parcel]) -> Int of Kilogram
-=
-  var total: Int of Kilogram = 0
-  for parcel in parcels
-    total = total + parcel.weight
-  total
-
---- The total value of `parcels`, added up again from the list.
-value_of(parcels: List[Parcel]) -> Int of Cent
-=
-  var total: Int of Cent = 0
-  for parcel in parcels
-    total = total + parcel.value
-  total
-
 --- The parcels offered for one van, one morning.
 offered() -> List[Parcel] = [Parcel(label: "pallet of tiles", weight: 420, value: 38000),
   Parcel(label: "washing machine", weight: 75, value: 12500),
@@ -126,11 +110,10 @@
 pub main() -> Unit
   uses @console: Console[print]
 =
-  const capacity: Int of Kilogram = 1000
-  const plan = pack(offered(), capacity)
+  const plan = pack(offered(), capacity: 1000)
   for parcel in plan.chosen
     @console.print("{parcel.label}: {parcel.weight} kg, {parcel.value} cents")
-  @console.print("load: {plan.load.weight} of {capacity} kg, {plan.load.value} of {plan.load.offered} cents")
+  @console.print("load: {plan.load.weight} of 1000 kg, {plan.load.value} of {plan.load.offered} cents")
 
 test "a parcel is loaded at most once"
   do fill([Parcel(label: "crate", weight: 2, value: 300)], capacity: 4)
@@ -139,12 +122,6 @@
 test "the load is worth the table's answer"
   do pack(offered(), capacity: 1000)
   expect Some(result.load.value) == fill(offered(), capacity: 1000).best.at(index: 1000)
-
-test "the load's weight and value are those of the chosen parcels"
-  do pack(offered(), capacity: 1000)
-  expect result.load.weight == 980
-  expect result.load.weight == weight_of(result.chosen)
-  expect result.load.value == value_of(result.chosen)
 
 test "the best value per kilogram first is not the best load"
   do pack([Parcel(label: "tools", weight: 10, value: 6000),
```

`una check .` answers with [U5001](/docs/errors/U5001/). The precondition of the recursive call, a room of at least 0, is refuted: the verifier knows the flag is set, not what it means, and finds a parcel of 1 kilogram with no room left:

```text include="refused/1/expected/rendered.txt"
[U5001] Error: precondition `(room - parcel.weight) >= 0` of this call is refuted
    ╭─[ src/van.una:72:22 ]
    │
 62 │       requires room >= 0
    │                ────┬────
    │                    ╰────── requires clause
    │
 72 │ ╭─▶         const rest = recover(parcels, taken, index: index - 1, room: room - parcel.weight,
    ┆ ┆
 74 │ ├─▶         )
    │ │
    │ ╰─────────────── precondition `(room - parcel.weight) >= 0` of this call is refuted
    │
    │     Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `(room - parcel.weight) >= 0` does not hold
    │
    │     Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, (room - parcel.weight) >= 0) else fail <Variant>`
    │
    │     Note 1: obligation ob-27c3d4790a96 (precondition) is refuted: (room - parcel.weight) >= 0
    │
    │     Note 2: counterexample: index = 1, parcel = Parcel#0, parcel.weight = 1, parcels = List#0, parcels.len = 2, room = 0, rooms.len = 1, taken = List#0, taken.len = 2, took = true
    │
    │     Note 3: run `una explain U5001` for an explanation
────╯
```

Let the inner loop run one room further down, to a room below the parcel's weight:

```diff include="program..refused/2:src/van.una"
--- a/src/van.una
+++ b/src/van.una
@@ -38,7 +38,7 @@
   for parcel in parcels
     const weight = parcel.weight.magnitude()
     var rooms = array_filled(length: last + 1, value: false)
-    for step in 0..last - weight
+    for step in 0..last - weight + 1
       const room = last - step
       const loaded: Worth = best.get(index: room - weight) + parcel.value
       if loaded > best.get(index: room)
@@ -97,22 +97,6 @@
   )
   Plan(chosen, load)
 
---- The total weight of `parcels`, added up again from the list.
-weight_of(parcels: List[Parcel]) -> Int of Kilogram
-=
-  var total: Int of Kilogram = 0
-  for parcel in parcels
-    total = total + parcel.weight
-  total
-
---- The total value of `parcels`, added up again from the list.
-value_of(parcels: List[Parcel]) -> Int of Cent
-=
-  var total: Int of Cent = 0
-  for parcel in parcels
-    total = total + parcel.value
-  total
-
 --- The parcels offered for one van, one morning.
 offered() -> List[Parcel] = [Parcel(label: "pallet of tiles", weight: 420, value: 38000),
   Parcel(label: "washing machine", weight: 75, value: 12500),
@@ -126,11 +110,10 @@
 pub main() -> Unit
   uses @console: Console[print]
 =
-  const capacity: Int of Kilogram = 1000
-  const plan = pack(offered(), capacity)
+  const plan = pack(offered(), capacity: 1000)
   for parcel in plan.chosen
     @console.print("{parcel.label}: {parcel.weight} kg, {parcel.value} cents")
-  @console.print("load: {plan.load.weight} of {capacity} kg, {plan.load.value} of {plan.load.offered} cents")
+  @console.print("load: {plan.load.weight} of 1000 kg, {plan.load.value} of {plan.load.offered} cents")
 
 test "a parcel is loaded at most once"
   do fill([Parcel(label: "crate", weight: 2, value: 300)], capacity: 4)
@@ -139,12 +122,6 @@
 test "the load is worth the table's answer"
   do pack(offered(), capacity: 1000)
   expect Some(result.load.value) == fill(offered(), capacity: 1000).best.at(index: 1000)
-
-test "the load's weight and value are those of the chosen parcels"
-  do pack(offered(), capacity: 1000)
-  expect result.load.weight == 980
-  expect result.load.weight == weight_of(result.chosen)
-  expect result.load.value == value_of(result.chosen)
 
 test "the best value per kilogram first is not the best load"
   do pack([Parcel(label: "tools", weight: 10, value: 6000),
```

The read below the start of the row is refuted, with a van of capacity 0 and a parcel of 1 kilogram:

```text include="refused/2/expected/rendered.txt"
[U5001] Error: precondition `0 <= (room - weight) and (room - weight) < best.len` of this call is refuted
    ╭─[ src/van.una:43:29 ]
    │
 43 │       const loaded: Worth = best.get(index: room - weight) + parcel.value
    │                             ───────────────┬──────────────
    │                                            ╰──────────────── precondition `0 <= (room - weight) and (room - weight) < best.len` of this call is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `0 <= (room - weight) and (room - weight) < best.len` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, 0 <= (room - weight) and (room - weight) < best.len) else fail <Variant>`
    │
    │ Note 1: obligation ob-c70e0f8730b8 (precondition) is refuted: 0 <= (room - weight) and (room - weight) < best.len
    │
    │ Note 2: counterexample: best = Array#0, best.len = 1, capacity = 0, last = 0, nothing = 0, parcel = Parcel#0, parcel.weight = 1, parcels = List#0, parcels.len = 1, room = 0, rooms = Array#0, rooms.len = 1, step = 0, taken = List#0, taken.len = 0, weight = 1
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

Let a parcel's value be any number of cents, as a parcel that costs money to carry would have:

```diff include="program..refused/3:src/van.una"
--- a/src/van.una
+++ b/src/van.una
@@ -16,7 +16,7 @@
 pub kind Parcel
   label: Text
   weight: Mass
-  value: Worth
+  value: Int of Cent
 
 --- The table once every parcel is in. Entry `room` of `best` is the most value that fits in
 --- `room` kilograms, from 0 up to the capacity. `taken` holds one row of flags per parcel, in the
@@ -97,22 +97,6 @@
   )
   Plan(chosen, load)
 
---- The total weight of `parcels`, added up again from the list.
-weight_of(parcels: List[Parcel]) -> Int of Kilogram
-=
-  var total: Int of Kilogram = 0
-  for parcel in parcels
-    total = total + parcel.weight
-  total
-
---- The total value of `parcels`, added up again from the list.
-value_of(parcels: List[Parcel]) -> Int of Cent
-=
-  var total: Int of Cent = 0
-  for parcel in parcels
-    total = total + parcel.value
-  total
-
 --- The parcels offered for one van, one morning.
 offered() -> List[Parcel] = [Parcel(label: "pallet of tiles", weight: 420, value: 38000),
   Parcel(label: "washing machine", weight: 75, value: 12500),
@@ -126,11 +110,10 @@
 pub main() -> Unit
   uses @console: Console[print]
 =
-  const capacity: Int of Kilogram = 1000
-  const plan = pack(offered(), capacity)
+  const plan = pack(offered(), capacity: 1000)
   for parcel in plan.chosen
     @console.print("{parcel.label}: {parcel.weight} kg, {parcel.value} cents")
-  @console.print("load: {plan.load.weight} of {capacity} kg, {plan.load.value} of {plan.load.offered} cents")
+  @console.print("load: {plan.load.weight} of 1000 kg, {plan.load.value} of {plan.load.offered} cents")
 
 test "a parcel is loaded at most once"
   do fill([Parcel(label: "crate", weight: 2, value: 300)], capacity: 4)
@@ -139,12 +122,6 @@
 test "the load is worth the table's answer"
   do pack(offered(), capacity: 1000)
   expect Some(result.load.value) == fill(offered(), capacity: 1000).best.at(index: 1000)
-
-test "the load's weight and value are those of the chosen parcels"
-  do pack(offered(), capacity: 1000)
-  expect result.load.weight == 980
-  expect result.load.weight == weight_of(result.chosen)
-  expect result.load.value == value_of(result.chosen)
 
 test "the best value per kilogram first is not the best load"
   do pack([Parcel(label: "tools", weight: 10, value: 6000),
```

Two claims fall. An entry of the row could become negative, and so could the value of the load, which then exceeds no bound:

```text include="refused/3/expected/rendered.txt"
[U5001] Error: refinement `(best.get(index: room - weight) + parcel.value) >= 0` is refuted
    ╭─[ src/van.una:43:29 ]
    │
 13 │ pub kind Worth = Int of Cent where it >= 0
    │                                    ───┬───
    │                                       ╰───── where clause
    │
 43 │       const loaded: Worth = best.get(index: room - weight) + parcel.value
    │                             ──────────────────────┬──────────────────────
    │                                                   ╰──────────────────────── refinement `(best.get(index: room - weight) + parcel.value) >= 0` is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `(best.get(index: room - weight) + parcel.value) >= 0` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, (best.get(index: room - weight) + parcel.value) >= 0) else fail <Variant>`
    │
    │ Note 1: obligation ob-41ab4d0b332f (refinement) is refuted: (best.get(index: room - weight) + parcel.value) >= 0
    │
    │ Note 2: counterexample: best = Array#0, best.len = 2, capacity = 1, last = 1, loaded = -1, nothing = 0, parcel = Parcel#0, parcel.value = -1, parcel.weight = 1, parcels = List#0, parcels.len = 1, room = 1, rooms = Array#0, rooms.len = 2, step = 0, taken = List#0, taken.len = 0, weight = 1
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
[U5001] Error: postcondition of `recover` is refuted
    ╭─[ src/van.una:81:9 ]
    │
 63 │   ensures 0 <= result.weight and result.weight <= room and result.value <= result.offered
    │           ───────────────────────────────────────┬───────────────────────────────────────
    │                                                  ╰───────────────────────────────────────── ensures clause
    │
 81 │         Load(weight: rest.weight, value: rest.value, offered: rest.offered + parcel.value)
    │         ─────────────────────────────────────────┬────────────────────────────────────────
    │                                                  ╰────────────────────────────────────────── postcondition of `recover` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `0 <= result.weight and result.weight <= room and result.value <= result.offered` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-9c86fbfa1b15 (postcondition) is refuted: 0 <= result.weight and result.weight <= room and result.value <= result.offered
    │
    │ Note 2: counterexample: chosen = List#3, chosen.len = 2, index = 0, parcel.value = -3, parcel.weight = 3, parcels = List#2, parcels.len = 1, rest.offered = 4, rest.value = 4, rest.weight = 1, room = 1, rooms.len = 0, taken = List#0, taken.len = 0
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

The algorithm is the same everywhere: one row or a full table, and two nested loops. The upward loop that turns the 0/1 knapsack into the unbounded one is a classic bug, and so is the read at `room - weight` below the start of the row. Here the read below the row is refused before the program runs, with the van and parcel that trigger it, and the direction of the loop is pinned by a test. The weights and fees are kilograms and cents in their types, so a weight cannot be added to a fee, and a fee cannot be negative.

## Limits

- The best value is not proven. The contracts can speak of the length of the row and of each entry's bounds, not of how one entry relates to another, and 0.5.5 has no loop invariants. Optimality is tested, here and by the exhaustive check.
- The value of the row's last entry is not proven to be at most the value of all the parcels. The bound is proven for the load the walk back builds, and the test shows the two agree.
- The flags are an `Array[Bool]` per parcel, a word per flag in una 0.5.5. A `BitSet` would take a bit per flag, 64 times less, but the verifier forgets its size inside a loop that adds to it, so the precondition of `add` could not be proven (U5002); an `Array` keeps its length through `set`.
- The walk back recurses once per parcel. `una run` stops a call deeper than 10000 by default (`--max-depth`), so a run with more parcels than that needs a larger limit.
- Space for recovery is O(n·W). A divide-and-conquer recovery, which splits the parcels in half and finds the room the best load gives each half from two rows, recovers the load in O(n·W) time and O(W) space, at the cost of a second pass and a longer program.
- A weight is a whole number of kilograms. Finer weights round, or multiply W and the work with them.
