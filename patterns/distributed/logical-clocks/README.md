---
pattern: 1
title: Logical clocks
summary: Replicas without a shared clock must tell which of two events came first, and which happened without knowing of each other.
editions: ["0.5"]
codes: [U5001]
---

# Logical clocks

Lamport times and vector clocks as small values with contracts, a merge proven to have seen all that both sides had, and a compare whose answer, concurrent included, is the happened-before order.

## The problem

Three replicas of a shared shopping list, North, South and East, take edits on their own and send their lists to each other now and then. Their wall clocks drift, so a time of day does not say which edit came first. When two lists meet, a replica must know, for each pair of edits, whether one was made knowing of the other, or whether they were made side by side and conflict. A count that only grows can order every edit after the edits it knew of. Telling a conflict apart from an order takes one count per replica.

## How it works

Logical clocks order events by what each replica has seen, not by the time of day. A Lamport time is one count: every event adds one, and a replica that receives a message moves past the time the message carries. It orders every event after the events it could know of, but two events with different times may still be unrelated. A vector clock keeps one count per replica, so two stamps can also be found concurrent: neither has seen all of the other. Reach for them when replicas take writes on their own and must tell an ordered pair of edits from a conflict; when one server orders every write, a single sequence number is simpler, and a vector clock grows with the number of replicas.

The run of this entry stamps five events at three replicas, with one message from North to South:

```mermaid
sequenceDiagram
    accTitle: North makes two events and sends a message stamped with the second to South, South makes one event and then receives the message, East makes one event and hears from no one, each with its Lamport time and vector clock
    participant N as North
    participant S as South
    participant E as East
    Note over N: milk, time 1, clock [1, 0, 0]
    Note over N: sent, time 2, clock [2, 0, 0]
    Note over S: eggs, time 1, clock [0, 1, 0]
    N->>S: a message, stamped time 2, clock [2, 0, 0]
    Note over S: received, time 3, the larger of 1 and 2 plus 1
    Note over S: clock [2, 2, 0], the larger of each entry, then South counts one more
    Note over E: bread, time 1, clock [0, 0, 1]
    Note over N,E: milk is before received, eggs and bread are concurrent, bread and received are concurrent
```

The replicas here are fixed, one field of the vector each, where many systems keep a map from replica to count that grows as replicas join, and the message carries only its stamp, not the list.

## Una's form

A Lamport time is a count with a refinement type ([Kinds](/learn/kinds/)), and the two rules of the clock are contracts ([Contracts](/learn/contracts/)). A receipt takes the larger of the two times, plus one, so it comes after both:

```una include="program/src/clocks.una#receive"
--- The Lamport time a replica takes when a message stamped `remote` arrives.
pub receive(local: Time, remote: Time) -> Time
  ensures result > local
  ensures result > remote
=
  max(local, b: remote) + 1
```

A vector clock has one count per replica, a kind with one field each, and the replicas are a choice ([Choices](/learn/choices/)). Two `reflect` predicates define the order the clocks keep: `seen(stamp, by: other)` holds when `other` has seen every event that `stamp` has seen, and an event happened before another when the second has seen all of the first and not the reverse. A merge takes the larger count of each entry, and its contracts say it has seen all that both sides had:

```una include="program/src/clocks.una#seen..merge"
--- Whether every event that `stamp` has seen, `by` has seen too.
pub predicate reflect seen(stamp: Vector,
  by: Vector
) -> Bool = stamp.north <= by.north and stamp.south <= by.south and stamp.east <= by.east

--- Whether the event stamped `earlier` happened before the event stamped `later`.
pub predicate reflect precedes(earlier: Vector, later: Vector) -> Bool = seen(earlier,
  by: later
) and not seen(later, by: earlier)

--- The vector clock of the next event at `at`: its own entry counts one more.
pub step(clock: Vector, at: Replica) -> Vector
  ensures precedes(clock, later: result)
=
  when at
    is North -> Vector(north: clock.north + 1, south: clock.south, east: clock.east)
    is South -> Vector(north: clock.north, south: clock.south + 1, east: clock.east)
    is East -> Vector(north: clock.north, south: clock.south, east: clock.east + 1)

--- What a replica has seen once a message arrives: the larger count of each entry.
pub merge(local: Vector, remote: Vector) -> Vector
  ensures seen(local, by: result)
  ensures seen(remote, by: result)
=
  Vector(north: max(local.north, b: remote.north), south: max(local.south, b: remote.south),
    east: max(local.east, b: remote.east)
  )
```

`compare` gives one of four answers, and its contracts tie each answer to the predicates. `Concurrent` is not a fallback: it is proven to mean that neither stamp has seen all of the other.

```una include="program/src/clocks.una#Order..compare"
--- How two events stand in the happened-before order.
pub kind Order = Before | After | Same | Concurrent

--- How the event stamped `first` stands to the event stamped `second`.
pub compare(first: Vector, second: Vector) -> Order
  ensures (result is Before) == precedes(first, later: second)
  ensures (result is After) == precedes(second, later: first)
  ensures (result is Concurrent) == (not seen(second, by: first) and not seen(first, by: second))
=
  const forward = seen(first, by: second)
  const backward = seen(second, by: first)
  if forward and backward
    Same
  else if forward
    Before
  else if backward
    After
  else
    Concurrent
```

What makes the form Una's own is that the order is a definition the verifier reads, not a comment beside the code. Every stamp an event or a receipt makes is proven to come after the stamps it follows from.

## The program

```una title="program/src/clocks.una" verified="check, run, test" include="program/src/clocks.una"
module clocks

--- A Lamport time: a count of events, from 0.
pub kind Time = Int where it >= 0

--- The Lamport time of the next event at a replica, a send included.
pub tick(local: Time) -> Time
  ensures result > local
=
  local + 1

--- The Lamport time a replica takes when a message stamped `remote` arrives.
pub receive(local: Time, remote: Time) -> Time
  ensures result > local
  ensures result > remote
=
  max(local, b: remote) + 1

--- The three replicas of a shared shopping list.
pub kind Replica = North | South | East

--- A vector clock: for each replica, how many of its events this stamp has seen.
pub kind Vector
  north: Time
  south: Time
  east: Time

--- Whether every event that `stamp` has seen, `by` has seen too.
pub predicate reflect seen(stamp: Vector,
  by: Vector
) -> Bool = stamp.north <= by.north and stamp.south <= by.south and stamp.east <= by.east

--- Whether the event stamped `earlier` happened before the event stamped `later`.
pub predicate reflect precedes(earlier: Vector, later: Vector) -> Bool = seen(earlier,
  by: later
) and not seen(later, by: earlier)

--- The vector clock of the next event at `at`: its own entry counts one more.
pub step(clock: Vector, at: Replica) -> Vector
  ensures precedes(clock, later: result)
=
  when at
    is North -> Vector(north: clock.north + 1, south: clock.south, east: clock.east)
    is South -> Vector(north: clock.north, south: clock.south + 1, east: clock.east)
    is East -> Vector(north: clock.north, south: clock.south, east: clock.east + 1)

--- What a replica has seen once a message arrives: the larger count of each entry.
pub merge(local: Vector, remote: Vector) -> Vector
  ensures seen(local, by: result)
  ensures seen(remote, by: result)
=
  Vector(north: max(local.north, b: remote.north), south: max(local.south, b: remote.south),
    east: max(local.east, b: remote.east)
  )

--- How two events stand in the happened-before order.
pub kind Order = Before | After | Same | Concurrent

--- How the event stamped `first` stands to the event stamped `second`.
pub compare(first: Vector, second: Vector) -> Order
  ensures (result is Before) == precedes(first, later: second)
  ensures (result is After) == precedes(second, later: first)
  ensures (result is Concurrent) == (not seen(second, by: first) and not seen(first, by: second))
=
  const forward = seen(first, by: second)
  const backward = seen(second, by: first)
  if forward and backward
    Same
  else if forward
    Before
  else if backward
    After
  else
    Concurrent

--- An event's two stamps: its Lamport time and its vector clock.
pub kind Stamp
  time: Time
  clock: Vector

--- A replica before its first event.
pub const start: Stamp = Stamp(time: 0, clock: Vector(north: 0, south: 0, east: 0))

--- The stamp of the next event at `at`, after the one stamped `last`.
pub event(last: Stamp, at: Replica) -> Stamp
  ensures result.time > last.time
  ensures precedes(last.clock, later: result.clock)
=
  Stamp(time: tick(last.time), clock: step(last.clock, at: at))

--- The stamp of the event at `at` that receives a message stamped `message`.
pub deliver(last: Stamp, message: Stamp, at: Replica) -> Stamp
  ensures result.time > last.time
  ensures result.time > message.time
  ensures precedes(last.clock, later: result.clock)
  ensures precedes(message.clock, later: result.clock)
=
  Stamp(time: receive(last.time, remote: message.time),
    clock: step(merge(last.clock, remote: message.clock), at: at)
  )

--- One event, for a person to read.
pub show(name: Text, stamp: Stamp) -> Text
=
  const clock = stamp.clock
  "{name}: time {stamp.time}, clock [{clock.north}, {clock.south}, {clock.east}]"

--- North adds milk and sends its list to South. South, which had added eggs, receives it.
--- East adds bread and hears from no one.
pub main() -> Unit
  uses @console: Console[print]
=
  const milk = event(start, at: North)
  const sent = event(milk, at: North)
  const eggs = event(start, at: South)
  const received = deliver(eggs, message: sent, at: South)
  const bread = event(start, at: East)
  @console.print(show("milk", stamp: milk))
  @console.print(show("sent", stamp: sent))
  @console.print(show("eggs", stamp: eggs))
  @console.print(show("received", stamp: received))
  @console.print(show("bread", stamp: bread))
  @console.print("milk, received: {compare(milk.clock, second: received.clock)}")
  @console.print("eggs, bread: {compare(eggs.clock, second: bread.clock)}")
  @console.print("bread, received: {compare(bread.clock, second: received.clock)}")

test "a message's receipt comes after its send"
  do compare(event(start, at: North).clock,
    second: deliver(start, message: event(start, at: North), at: South).clock
  )
  expect result == Before

test "events at two replicas that never talked are concurrent"
  do compare(event(start, at: South).clock, second: event(start, at: East).clock)
  expect result == Concurrent

test "a smaller Lamport time does not mean the event came first"
  do compare(event(start, at: East).clock,
    second: deliver(event(start, at: South), message: event(start, at: North), at: South).clock
  )
  expect result == Concurrent

test "a merge keeps the larger count of each entry"
  do merge(Vector(north: 2, south: 0, east: 5), remote: Vector(north: 1, south: 3, east: 5))
  expect result == Vector(north: 2, south: 3, east: 5)
```

`una run .` prints:

```text include="program/expected/output.txt"
milk: time 1, clock [1, 0, 0]
sent: time 2, clock [2, 0, 0]
eggs: time 1, clock [0, 1, 0]
received: time 3, clock [2, 2, 0]
bread: time 1, clock [0, 0, 1]
milk, received: Before
eggs, bread: Concurrent
bread, received: Concurrent
```

Three things to read in it:

- North adds milk at time 1 and sends its list at time 2. South, which added eggs at time 1, receives it and takes time 3, past both. Its vector, [2, 2, 0], has seen both of North's events and both of its own.
- Eggs and bread were added by replicas that had not heard from each other, and the vectors say so: [0, 1, 0] and [0, 0, 1], neither having seen the other's event.
- Bread has Lamport time 1 and the receipt time 3, yet they are concurrent. A Lamport time is consistent with the order, never smaller for a later event, but it cannot detect a conflict. The vectors can.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test clocks "a message's receipt comes after its send" ... ok
test clocks "events at two replicas that never talked are concurrent" ... ok
test clocks "a smaller Lamport time does not mean the event came first" ... ok
test clocks "a merge keeps the larger count of each entry" ... ok

4 tests: 4 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| A Lamport time never goes below 0 | proven | The refinement of `Time`, an obligation at each result. |
| A local event, a send included, has a later Lamport time than the event before it | proven | The `ensures` of `tick` and of `event`. |
| A receipt has a later Lamport time than both the receiver's last event and the message | proven | The `ensures` of `receive` and of `deliver`. |
| A merge has seen all that both clocks it merges had | proven | The `ensures` of `merge`, from the contract of `max` on each entry. |
| A local event and a receipt happen after the receiver's last event, and a receipt after its message, in the vector order | proven | The `ensures` of `step`, `event` and `deliver`. |
| `compare` gives `Before`, `After` or `Concurrent` exactly when the predicates say so | proven | The three `ensures` of `compare`; `Same` is what is left, each stamp having seen all of the other. |
| If one event happened before another, through any chain of events and messages, its stamps are smaller | by construction | Each event and receipt is proven to follow the stamps it is made from; a chain of them follows by the order being transitive, which no tool states here. |
| A receipt follows its send; replicas that never talked are concurrent, even when a Lamport time says otherwise | tested | Three tests, and the output, which the check compares byte for byte. |
| A merge keeps the larger count of each entry | tested | One test, for the clocks it names. |
| Every replica stamps its events with its own entry, and only with its own | assumed | A fact about deployment: each replica must know which one it is. |
| A message carries the stamp of its send unchanged | assumed | A fact about the network, which a real system checks with a digest or a signature. |

A receipt that only takes the larger time is refused. Here `receive` loses its `+ 1`:

```diff include="program..refused/1:src/clocks.una"
--- a/src/clocks.una
+++ b/src/clocks.una
@@ -14,7 +14,7 @@
   ensures result > local
   ensures result > remote
 =
-  max(local, b: remote) + 1
+  max(local, b: remote)
 
 --- The three replicas of a shared shopping list.
 pub kind Replica = North | South | East
```

`una check .` answers with [U5001](/docs/errors/U5001/), once for each `ensures`: with a local time of 1 and a message at 0, the receipt would take time 1, the time of the event before it.

```text include="refused/1/expected/rendered.txt"
[U5001] Error: postcondition of `receive` is refuted
    ╭─[ src/clocks.una:17:3 ]
    │
 14 │   ensures result > local
    │           ───────┬──────
    │                  ╰──────── ensures clause
    │
 17 │   max(local, b: remote)
    │   ──────────┬──────────
    │             ╰──────────── postcondition of `receive` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `result > local` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-9683d7e8a6fe (postcondition) is refuted: result > local
    │
    │ Note 2: counterexample: local = 1, remote = 0, result = 1
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
[U5001] Error: postcondition of `receive` is refuted
    ╭─[ src/clocks.una:17:3 ]
    │
 15 │   ensures result > remote
    │           ───────┬───────
    │                  ╰───────── ensures clause
    │
 17 │   max(local, b: remote)
    │   ──────────┬──────────
    │             ╰──────────── postcondition of `receive` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `result > remote` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-85351bc52812 (postcondition) is refuted: result > remote
    │
    │ Note 2: counterexample: local = 0, remote = 1, result = 1
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

A merge that takes the other side's clock whole is refused too, the mistake of a replica that lets the last message win:

```diff include="program..refused/2:src/clocks.una"
--- a/src/clocks.una
+++ b/src/clocks.una
@@ -49,9 +49,7 @@
   ensures seen(local, by: result)
   ensures seen(remote, by: result)
 =
-  Vector(north: max(local.north, b: remote.north), south: max(local.south, b: remote.south),
-    east: max(local.east, b: remote.east)
-  )
+  remote
 
 --- How two events stand in the happened-before order.
 pub kind Order = Before | After | Same | Concurrent
```

`una check .` answers with [U5001](/docs/errors/U5001/): for some local clock, the result has not seen all the local clock had, so the merge would forget local events. The counterexample names the two vectors without their entries.

```text include="refused/2/expected/rendered.txt"
[U5001] Error: postcondition of `merge` is refuted
    ╭─[ src/clocks.una:52:3 ]
    │
 49 │   ensures seen(local, by: result)
    │           ───────────┬───────────
    │                      ╰───────────── ensures clause
    │
 52 │   remote
    │   ───┬──
    │      ╰──── postcondition of `merge` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `seen(local, by: result)` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-a4e5b451c221 (postcondition) is refuted: seen(local, by: result)
    │
    │ Note 2: counterexample: local = Vector#0, remote = Vector#1, result = Vector#1
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

Elsewhere a vector clock is usually a map from replica names to counts in a library, with its merge and compare as methods, and the order they keep stated in the documentation and in a few tests.

In Una the order is two predicates, and the merge, the compare and each step of a replica carry contracts over them that the verifier proves for every pair of clocks, not only the pairs a test names. The form of the clock itself, counts that only grow and a merge by the larger count, is the same everywhere.

## Limits

- The replicas are fixed: one field each, three here. A clock over a list or a map of replicas lets them come and go, but the verifier has no quantifiers over a list, so its merge and compare would move from proven to tested.
- A vector clock grows with the number of replicas, and every message carries it. Systems with many writers use version vectors per object, or dotted clocks, to keep it small.
- `Concurrent` detects a conflict; it does not resolve it. What the list becomes when milk is added on one side and removed on the other is a choice of the data type, such as a set where adds win, and is not shown.
- The proofs cover each step. That a chain of steps keeps the order is by construction, from transitivity, and that every replica runs these steps on every event is assumed.
- The messages here are values passed in order in one program. A real network delays, repeats and reorders them; the clocks are built for that, since a merge by the larger count gives the same result in any order and for any repeat, a fact of `max` this page does not prove.
