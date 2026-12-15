---
pattern: 1
title: Ring buffer
summary: A gateway must hold the readings it cannot send while its uplink is down, in memory set aside in advance, and send them in order.
editions: ["0.5"]
codes: [U5001]
---

# Ring buffer

A fixed number of cells used over and over, with the slot of the oldest reading and the count kept in range by refinement types, and every read proven inside the cells.

## The problem

A gateway in a cold store reads a temperature probe and sends each reading upstream. When the uplink drops, the readings must wait in the gateway, and the gateway has a fixed amount of memory for them, set aside when it starts: it must not grow while the link is down. When the link comes back, the readings go out oldest first. If the outage outlasts the memory, the gateway must do something it decided in advance: refuse the newest readings, or drop the oldest ones to keep the newest.

## How it works

A ring buffer is a list of a fixed number of cells and a window over it: the slot of the oldest reading, `head`, and how many readings there are, `count`. The window runs from `head` around the end of the list and back to the start.

- **Push** writes into the slot `count` places after `head`, taken modulo the number of cells, and adds one to `count`. When `count` is already the number of cells, the ring is full: it refuses the reading, or first drops the oldest.
- **Pop** reads the cell at `head`, moves `head` one slot on, modulo the number of cells, and takes one from `count`.

Each is a fixed number of steps, and no cell is added after the cells exist. The cost of the wrap is one `mod`. Reach for a ring when the bound is part of the requirement: a buffer between a producer and a consumer that must not grow, a log that keeps the last n lines, audio and network buffers. When the bound is only a guess, a queue that grows, such as `Queue` from `std.collections`, is simpler; the [backpressure](/patterns/distributed/backpressure/) entry uses one with a refined length.

The run of this entry's program, during an outage of six readings into a ring of four:

```mermaid
flowchart LR
    accTitle: A ring of four slots after the first send, with head at slot 3. Readings 4 to 7 go into slots 3, 0, 1 and 2, wrapping past the end of the list, and readings 8 and 9 find the ring full and are refused. The send then reads slots 3, 0, 1 and 2, oldest first
    H["head: slot 3, count 0"] --> P4["push r4 into slot 3"]
    P4 --> P5["push r5 into slot 0, past the end"]
    P5 --> P6["push r6 into slot 1"]
    P6 --> P7["push r7 into slot 2, count 4"]
    P7 --> F{"count == capacity"}
    F -->|"push r8, r9"| R["refused, the ring as it was"]
    F -->|"uplink up"| S["pop from slot 3, 0, 1, 2: r4 to r7"]
```

The first send left `head` at slot 3, so the outage starts there and wraps at once.

## Una's form

A ring is two values: the cells, a `List[Reading]`, and the window, a record of two fields. Each has a refined kind ([contracts](/learn/contracts/)):

```una include="program/src/gateway.una#Slot..Window"
--- A slot of the ring: an index into its cells.
pub kind Slot = Int where 0 <= it and it < capacity

--- How many readings the ring holds now.
pub kind Fill = Int where 0 <= it and it <= capacity

--- One reading of a sensor: which sensor, and its value in tenths of a degree.
pub kind Reading
  sensor: Text
  tenths: Int

--- The cells of a ring: exactly `capacity` of them, so every slot is a cell.
pub kind Cells = List[Reading] where it.len == capacity

--- Which cells hold readings: the `count` cells from `head`, the oldest, on, around the end of
--- the list.
pub kind Window
  head: Slot
  count: Fill
```

A refinement is an obligation wherever a value of the kind is made. Every `Window(...)`, every result of `slot_after` and every `set` on the cells must be proven to stay in range, on every path, before the program compiles. A `var` of a refined kind keeps its refinement through a loop, so `main` and the tests loop over `cells` and `window` with no fact to restate.

The wrap is one function, and its result type is the proof that the slot exists:

```una include="program/src/gateway.una#slot_after"
--- The slot `steps` after `slot`, around the ring.
slot_after(slot: Slot, steps: Fill) -> Slot = (slot + steps) mod capacity
```

The operations take the window by `edit`, which passes a value in and gives the changed value back ([memory](/learn/memory/)). Their contracts state what each does to the count, and `pop` requires a reading to take:

```una include="program/src/gateway.una#push..pop:header"
--- Puts `reading` after the newest and answers `true`. A full ring answers `false` and is left
--- as it was.
pub push(edit cells: Cells, edit window: Window, reading: Reading) -> Bool
  ensures result == (old(window).count < capacity)
  ensures result implies window.count == old(window).count + 1
  ensures not result implies window.count == old(window).count
  ensures not result implies cells == old(cells)
  ensures window.head == old(window).head
=
  if window.count == capacity
    false
  else
    edit cells.set(index: slot_after(window.head, steps: window.count), item: reading)
    window = Window(head: window.head, count: window.count + 1)
    true

--- Takes the oldest reading out of a ring that holds one.
pub pop(cells: Cells, edit window: Window) -> Reading
  requires window.count > 0
  ensures window.count == old(window).count - 1
```

A read of a list gives an `Option`, since an index may be outside it. In `pop`, the `None` arm calls `outside`, a function that `requires false`, so the verifier must prove that the arm is never taken: `head` is a `Slot` and the cells are `capacity` long. The same idiom guards the reads of [Dijkstra's shortest paths](/patterns/structures-and-algorithms/dijkstra/).

What makes the form Una's own is where the bound lives. The capacity is not checked by the code that pushes; it is in the types of the cells, the slot and the count. A push that forgets the full ring, or a wrap that forgets the `mod`, is not a bug that a test may or may not reach: the program is refused.

## The program

```una title="program/src/gateway.una" verified="check, run, test" include="program/src/gateway.una"
module gateway

--- How many readings the ring holds: the memory the gateway sets aside for an outage.
const capacity: Int = 4

--- A slot of the ring: an index into its cells.
pub kind Slot = Int where 0 <= it and it < capacity

--- How many readings the ring holds now.
pub kind Fill = Int where 0 <= it and it <= capacity

--- One reading of a sensor: which sensor, and its value in tenths of a degree.
pub kind Reading
  sensor: Text
  tenths: Int

--- The cells of a ring: exactly `capacity` of them, so every slot is a cell.
pub kind Cells = List[Reading] where it.len == capacity

--- Which cells hold readings: the `count` cells from `head`, the oldest, on, around the end of
--- the list.
pub kind Window
  head: Slot
  count: Fill

--- The slot `steps` after `slot`, around the ring.
slot_after(slot: Slot, steps: Fill) -> Slot = (slot + steps) mod capacity

--- Never called: the verifier proves every call of it unreachable.
outside(slot: Int) -> Reading
  requires false
=
  Reading(sensor: "none", tenths: slot)

--- The cells of an empty ring. They hold a placeholder that no read returns: a read takes only
--- the cells of the window.
pub blank_cells() -> Cells
=
  const blank = Reading(sensor: "none", tenths: 0)
  [blank, blank, blank, blank]

--- The window of an empty ring.
pub empty_window() -> Window = Window(head: 0, count: 0)

--- Puts `reading` after the newest and answers `true`. A full ring answers `false` and is left
--- as it was.
pub push(edit cells: Cells, edit window: Window, reading: Reading) -> Bool
  ensures result == (old(window).count < capacity)
  ensures result implies window.count == old(window).count + 1
  ensures not result implies window.count == old(window).count
  ensures not result implies cells == old(cells)
  ensures window.head == old(window).head
=
  if window.count == capacity
    false
  else
    edit cells.set(index: slot_after(window.head, steps: window.count), item: reading)
    window = Window(head: window.head, count: window.count + 1)
    true

--- Takes the oldest reading out of a ring that holds one.
pub pop(cells: Cells, edit window: Window) -> Reading
  requires window.count > 0
  ensures window.count == old(window).count - 1
=
  const oldest = when cells.at(index: window.head)
    is Some(reading) -> reading
    is None -> outside(window.head)
  window = Window(head: slot_after(window.head, steps: 1), count: window.count - 1)
  oldest

--- Puts `reading` after the newest; a full ring first drops its oldest reading, so the ring
--- keeps the newest `capacity` readings.
pub push_over(edit cells: Cells, edit window: Window, reading: Reading) -> Unit
  ensures old(window).count < capacity implies window.count == old(window).count + 1
  ensures old(window).count == capacity implies window.count == capacity
=
  if window.count == capacity
    const dropped = pop(cells, edit window)
    unit
  const kept = push(edit cells, edit window, reading)
  unit

--- Takes every reading out, oldest first.
pub take_all(cells: Cells, edit window: Window) -> List[Reading]
  ensures window.count == 0
=
  var out: List[Reading] = []
  for until window.count == 0 decreases window.count
    const oldest = pop(cells, edit window)
    out = out.append(item: oldest)
  out

--- Reading `n` of the probe in the cold room: 4.0 degrees, then a tenth more each time.
probe(n: Int) -> Reading = Reading(sensor: "cold-room-{n}", tenths: 40 + n)

--- Records reading `n` with `push`, and says when a full ring refuses it.
record(edit cells: Cells, edit window: Window, n: Int) -> Unit
  uses @console: Console[print]
=
  const kept = push(edit cells, edit window, reading: probe(n))
  if not kept
    @console.print("  full: {probe(n).sensor} refused")

--- Sends every reading in the ring upstream, oldest first.
send(cells: Cells, edit window: Window) -> Unit
  ensures window.count == 0
  uses @console: Console[print]
=
  const readings = take_all(cells, edit window)
  for reading in readings
    @console.print("  sent {reading.sensor}: {reading.tenths / 10}.{reading.tenths mod 10} C")

pub main() -> Unit
  uses @console: Console[print]
=
  var cells: Cells = blank_cells()
  var window: Window = empty_window()
  @console.print("uplink up: readings 1 to 3, then a send")
  for n in 1..3
    record(edit cells, edit window, n)
  send(cells, edit window)
  @console.print("uplink down: readings 4 to 9, into a ring of {capacity}")
  for n in 4..9
    record(edit cells, edit window, n)
  @console.print("uplink up: send")
  send(cells, edit window)
  @console.print("the same outage, keeping the newest")
  for n in 4..9
    push_over(edit cells, edit window, reading: probe(n))
  send(cells, edit window)

--- The values a ring gives back after `rounds` rounds of three pushes and two pops, then a
--- drain.
churn(rounds: Nat) -> List[Int]
=
  var cells: Cells = blank_cells()
  var window: Window = empty_window()
  var out: List[Int] = []
  var next = 0
  for round in 1..rounds
    for k in 1..3
      next = next + 1
      const kept = push(edit cells, edit window, reading: Reading(sensor: "t", tenths: next))
      unit
    for k in 1..2
      if window.count > 0
        const oldest = pop(cells, edit window)
        out = out.append(item: oldest.tenths)
  const rest = take_all(cells, edit window)
  for reading in rest
    out = out.append(item: reading.tenths)
  out

--- The values `churn` must give, counted without a ring: every value that went in and was not
--- refused, in the order it went in.
expected_churn(rounds: Nat) -> List[Int]
=
  var out: List[Int] = []
  var held = 0
  var next = 0
  for round in 1..rounds
    for k in 1..3
      next = next + 1
      if held < capacity
        out = out.append(item: next)
        held = held + 1
    held = if held >= 2 then held - 2 else 0
  out

--- The sensors of the readings a ring gives back after six pushes.
after_six_pushes() -> List[Text]
=
  var cells: Cells = blank_cells()
  var window: Window = empty_window()
  for n in 1..6
    const kept = push(edit cells, edit window, reading: probe(n))
    unit
  const readings = take_all(cells, edit window)
  readings.map(each: fn(reading) -> reading.sensor)

--- The sensors of the readings a ring gives back after `push_over` of readings 1 to `last`.
newest(last: Int) -> List[Text]
=
  var cells: Cells = blank_cells()
  var window: Window = empty_window()
  for n in 1..last
    push_over(edit cells, edit window, reading: probe(n))
  const readings = take_all(cells, edit window)
  readings.map(each: fn(reading) -> reading.sensor)

--- How many readings an empty ring gives back.
sent_from_empty() -> Int
=
  var window: Window = empty_window()
  const readings = take_all(blank_cells(), edit window)
  readings.len

test "a full ring refuses a push and keeps what it holds"
  do after_six_pushes()
  expect result == ["cold-room-1", "cold-room-2", "cold-room-3", "cold-room-4"]

test "readings come back in the order they went in, through many wraps"
  do churn(rounds: 50)
  expect result == expected_churn(rounds: 50)

test "keeping the newest drops the oldest"
  do newest(last: 6)
  expect result == ["cold-room-3", "cold-room-4", "cold-room-5", "cold-room-6"]

test "an empty ring gives nothing back"
  do sent_from_empty()
  expect result == 0
```

`una run .` prints the morning: three readings sent at once, an outage of six readings with the ring refusing the last two, and the same outage again with `push_over`, which keeps the newest four:

```text include="program/expected/output.txt"
uplink up: readings 1 to 3, then a send
  sent cold-room-1: 4.1 C
  sent cold-room-2: 4.2 C
  sent cold-room-3: 4.3 C
uplink down: readings 4 to 9, into a ring of 4
  full: cold-room-8 refused
  full: cold-room-9 refused
uplink up: send
  sent cold-room-4: 4.4 C
  sent cold-room-5: 4.5 C
  sent cold-room-6: 4.6 C
  sent cold-room-7: 4.7 C
the same outage, keeping the newest
  sent cold-room-6: 4.6 C
  sent cold-room-7: 4.7 C
  sent cold-room-8: 4.8 C
  sent cold-room-9: 4.9 C
```

Points worth reading in it:

- `push` refuses a full ring by its result, `false`, and `record` reports it. `push_over` makes the other choice: it pops the oldest first. The two policies are two functions, and the caller picks one.
- `pop` takes the cells as a plain parameter, not by `edit`: it reads a cell and moves the window, and the cell it read stays as it was until a push writes over it.
- The cells and the window are two values, not one record. una#3065 reports that in una 0.5.5 appending to a list held in a record field copies the whole list, while a separate `var` list grows linearly. This page keeps the cells out of a record so that it does not depend on that. Whether each `set` here updates the cells in place was not measured.
- `churn` runs 50 rounds of three pushes and two pops, so the window wraps many times and, from the third round on, the ring fills and refuses a push every round, and `expected_churn` computes, by counting alone, which values must come back and in what order.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test gateway "a full ring refuses a push and keeps what it holds" ... ok
test gateway "readings come back in the order they went in, through many wraps" ... ok
test gateway "keeping the newest drops the oldest" ... ok
test gateway "an empty ring gives nothing back" ... ok

4 tests: 4 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| Every slot is inside the cells, after any number of wraps | proven | The refinement of `Slot`, an obligation at the result of `slot_after`. |
| The count stays from 0 to the capacity | proven | The refinement of `Fill`, an obligation at each `Window(...)`, in `empty_window`, `push` and `pop`. |
| The cells stay exactly `capacity` long | proven | The refinement of `Cells`, an obligation at `blank_cells` and after each `set`. |
| A read of the oldest reading finds a cell | proven | The `None` arm calls `outside`, whose `requires false` the verifier proves unreachable. |
| A push into a full ring is refused and changes neither the cells nor the window; any other push adds one to the count | proven | The `ensures` of `push`. |
| A pop takes one reading, and only from a ring that holds one | proven | The `requires` and `ensures` of `pop`. |
| `push_over` keeps the count at the capacity once the ring is full | proven | The `ensures` of `push_over`, from those of `push` and `pop`. |
| The loops of `take_all` and `main` end | proven | The `decreases` measure of `take_all`; every other loop walks a range. |
| Readings come out in the order they went in, through wraps | tested | The `churn` test, 50 rounds, against `expected_churn`; the run. |
| `push_over` keeps exactly the newest readings | tested | The test of six readings into four cells; the run. |
| A push and a pop take a fixed number of steps | by construction | Each does one `set` or `at`, one `mod` and one `Window(...)`, and no loop. |
| A push writes its cell in place, without copying the cells | not checked | Not measured here. The [LRU cache](/patterns/structures-and-algorithms/lru-cache/) measured one `set` per turn of a loop as done in place, in its own program. |
| The ring never gains a cell after it is made | by construction | No operation appends to the cells; `set` replaces a cell. |
| The probe's readings are what the probe measured | assumed | The program makes them; a real gateway reads a device. |

Write the wrap by hand, with `>` where `>=` belongs, and the slot after the last one is not a slot:

```diff include="program..refused/1:src/gateway.una"
--- a/src/gateway.una
+++ b/src/gateway.una
@@ -24,7 +24,13 @@
   count: Fill
 
 --- The slot `steps` after `slot`, around the ring.
-slot_after(slot: Slot, steps: Fill) -> Slot = (slot + steps) mod capacity
+slot_after(slot: Slot, steps: Fill) -> Slot
+=
+  const ahead = slot + steps
+  if ahead > capacity
+    ahead - capacity
+  else
+    ahead
 
 --- Never called: the verifier proves every call of it unreachable.
 outside(slot: Int) -> Reading
```

```text include="refused/1/expected/rendered.txt"
[U5001] Error: refinement `0 <= result and result < 4` is refuted
    ╭─[ src/gateway.una:33:5 ]
    │
  7 │ pub kind Slot = Int where 0 <= it and it < capacity
    │                           ────────────┬────────────
    │                                       ╰────────────── where clause
    │
 33 │     ahead
    │     ──┬──
    │       ╰──── refinement `0 <= result and result < 4` is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `0 <= result and result < 4` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, 0 <= result and result < 4) else fail <Variant>`
    │
    │ Note 1: obligation ob-7e46dcdf7663 (refinement) is refuted: 0 <= result and result < 4
    │
    │ Note 2: counterexample: result = 4, slot = 0, steps = 4
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

Leave out the test for a full ring, and the count of a full ring would pass the capacity:

```diff include="program..refused/2:src/gateway.una"
--- a/src/gateway.una
+++ b/src/gateway.una
@@ -51,12 +51,9 @@
   ensures not result implies cells == old(cells)
   ensures window.head == old(window).head
 =
-  if window.count == capacity
-    false
-  else
-    edit cells.set(index: slot_after(window.head, steps: window.count), item: reading)
-    window = Window(head: window.head, count: window.count + 1)
-    true
+  edit cells.set(index: slot_after(window.head, steps: window.count), item: reading)
+  window = Window(head: window.head, count: window.count + 1)
+  true
 
 --- Takes the oldest reading out of a ring that holds one.
 pub pop(cells: Cells, edit window: Window) -> Reading
```

```text include="refused/2/expected/rendered.txt"
[U5001] Error: refinement `0 <= (window.count + 1) and (window.count + 1) <= 4` is refuted
    ╭─[ src/gateway.una:55:45 ]
    │
 10 │ pub kind Fill = Int where 0 <= it and it <= capacity
    │                           ─────────────┬────────────
    │                                        ╰────────────── where clause
    │
 55 │   window = Window(head: window.head, count: window.count + 1)
    │                                             ────────┬───────
    │                                                     ╰───────── refinement `0 <= (window.count + 1) and (window.count + 1) <= 4` is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `0 <= (window.count + 1) and (window.count + 1) <= 4` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, 0 <= (window.count + 1) and (window.count + 1) <= 4) else fail <Variant>`
    │
    │ Note 1: obligation ob-1973fa1d07f5 (refinement) is refuted: 0 <= (window.count + 1) and (window.count + 1) <= 4
    │
    │ Note 2: counterexample: cells = List#1, cells.len = 4, window = Window#0, window.count = 4, window.head = 0
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

Drop `requires window.count > 0` from `pop`, and a pop of an empty ring would leave a count of -1:

```diff include="program..refused/3:src/gateway.una"
--- a/src/gateway.una
+++ b/src/gateway.una
@@ -60,7 +60,6 @@
 
 --- Takes the oldest reading out of a ring that holds one.
 pub pop(cells: Cells, edit window: Window) -> Reading
-  requires window.count > 0
   ensures window.count == old(window).count - 1
 =
   const oldest = when cells.at(index: window.head)
```

```text include="refused/3/expected/rendered.txt"
[U5001] Error: refinement `0 <= (window.count - 1) and (window.count - 1) <= 4` is refuted
    ╭─[ src/gateway.una:68:67 ]
    │
 10 │ pub kind Fill = Int where 0 <= it and it <= capacity
    │                           ─────────────┬────────────
    │                                        ╰────────────── where clause
    │
 68 │   window = Window(head: slot_after(window.head, steps: 1), count: window.count - 1)
    │                                                                   ────────┬───────
    │                                                                           ╰───────── refinement `0 <= (window.count - 1) and (window.count - 1) <= 4` is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `0 <= (window.count - 1) and (window.count - 1) <= 4` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, 0 <= (window.count - 1) and (window.count - 1) <= 4) else fail <Variant>`
    │
    │ Note 1: obligation ob-6ed388f6453d (refinement) is refuted: 0 <= (window.count - 1) and (window.count - 1) <= 4
    │
    │ Note 2: counterexample: cells = List#0, cells.len = 4, oldest = Reading#0, window = Window#0, window.count = 0, window.head = 0
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

The three mistakes are the classic ones of a ring buffer: the off-by-one in the wrap, the overwrite of a full ring that was meant to refuse, and the read of an empty one. Each is refused at the line that makes the bad value, with the values that show it.

## What it replaces elsewhere

A ring buffer is a few lines in any language, and its bugs are a few characters long: `head + count` without the modulo, `>` for `>=` in the full test, a pop that trusts its caller. They are usually caught by tests of the edges, if the tests reach them, and in some languages a write past the end corrupts the memory next to the buffer instead of failing. Libraries often keep the indices unbounded and mask them with a power-of-two capacity, which trades the `mod` for a requirement on the size. Here the bounds are types, so each of those mistakes is a refused program with a counterexample, and the read of an empty ring is a precondition every caller must establish.

## Limits

- **One capacity.** `capacity` is a module constant, because the refinements name it. A program that needs rings of several sizes writes a module per size, or passes the capacity and states it in each contract, as the binary heap does with `count <= slots.len`.
- **Order is tested, not proven.** The contracts speak of the slot and the count, not of the readings in the cells: they cannot say that the reading a pop returns is the oldest one pushed. The `churn` test and the run show the order.
- **Two values that travel together.** The cells and the window are separate, so a function that works on a ring takes both. Una checks that each stays in range, not that the window belongs to those cells.
- **The placeholder.** The cells of an empty ring hold a `Reading` named `none`, since every cell of a list holds a value. No read returns it, because every read is inside the window; that is by construction, not proven.
- **Refuse or overwrite only.** A ring that blocks the producer until there is room needs tasks and a way to wait, which this entry does not show.
- **Small here.** The ring holds four readings so that the run fits on a page. The proofs do not depend on the number: with a `capacity` of 1 or more and a `blank_cells` of that length, they are the same.
