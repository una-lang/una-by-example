---
pattern: 1
title: Backpressure
summary: A producer is faster than the service it feeds; the queue between them must stay bounded, and the producer must be told to slow down.
editions: ["0.5"]
codes: [U5001]
---

# Backpressure

A bounded queue whose refinement type keeps its length at or below its capacity, an offer that answers "slow down" instead of dropping a reading, and a producer that halves its rate when it hears it.

## The problem

A sensor gateway reads a meter and uploads the readings to a remote service over a link that is sometimes slow. Between the two sits a buffer. When the link stalls, the gateway keeps reading, and the buffer grows. An unbounded buffer grows until the gateway runs out of memory. A bounded one that drops the oldest reading to make room loses data without saying so. The gateway wants a buffer of 4 readings that never grows past 4 and never drops one. When it is full, it tells the sensor to slow down. The sensor keeps the reading, offers it again later, and halves its rate until the link catches up.

## How it works

Backpressure is a signal that travels against the flow of data: a consumer that cannot keep up tells the producer to slow down, instead of letting the work pile up between them. The buffer between the two has a fixed size, and when it is full the producer waits, holds its data, or lowers its rate. The pace of the whole chain then follows its slowest part, and memory stays bounded. Reach for it when the producer can slow down or keep its data for a while, such as a sensor, a batch job or a stage of a pipeline. When the producer cannot slow down, because its work comes from users or from the world, the system has to refuse or shed the excess instead, as a [rate limiter](/patterns/distributed/rate-limiter/) does.

One tick of this entry's gateway, in which the sensor offers readings, the uplink drains the buffer, and the sensor sets its next rate:

```mermaid
flowchart TD
    accTitle: One tick of the gateway: the sensor offers readings up to its rate until the buffer of 4 is full, the uplink sends what it has room for, and the next rate grows by one or halves
    S["The tick starts: the sensor may offer up to its rate, and no more than the readings it has left"] --> M{"Readings left to offer in this tick?"}
    M -->|yes| F{"Fewer than 4 readings in the buffer?"}
    F -->|"yes, Accepted"| P["The reading joins the back of the buffer"]
    P --> M
    F -->|"no, SlowDown"| K["The sensor keeps the reading and offers no more in this tick"]
    M -->|no| U["The uplink takes readings from the front of the buffer, as many as it has room for in this tick, and sends them"]
    K --> U
    U --> Q{"Was the sensor told to slow down in this tick?"}
    Q -->|yes| H["Next rate: half, rounded down, and at least 1"]
    Q -->|no| G["Next rate: one more, and at most 8"]
```

Here one loop runs the sensor and the uplink in turn, and the signal is the answer to each offer; in many systems the producer and the consumer run side by side, and the producer blocks on a full buffer or waits for the consumer to grant it credit.

## Una's form

The buffer is a `Queue` from `std.collections` with a refinement on its length ([Collections](/learn/collections/the-collections-module/#s10-6), [Contracts](/learn/contracts/)). Every place that changes a buffer is an obligation that it still holds at most `capacity` readings:

```una include="program/src/telemetry.una#capacity..Buffer"
--- The readings the buffer holds at most.
const capacity: Nat = 4

--- The buffer between the sensor and the uplink, the oldest first: never more than `capacity`.
pub kind Buffer = Queue[Int] where it.len <= capacity
```

An offer changes the buffer through an `edit` parameter ([Memory](/learn/memory/)), and its answer is a choice of two variants, not a flag ([Choices](/learn/choices/)). Its three `ensures` say what an answer means. `Accepted` means the reading is in the buffer, one more than before. `SlowDown` means the buffer was full, and nothing in it changed, so no reading was dropped to make room:

:::steps
```una include="program/src/telemetry.una#Offered..offer"
--- What the buffer answers an offer: the reading is taken, or the sensor must slow down and
--- keep the reading.
pub kind Offered = Accepted | SlowDown

--- Offers one reading. A full buffer answers `SlowDown` and is left as it was: it never drops a
--- reading to make room, and never grows past `capacity`.
pub offer(edit buffer: Buffer, reading: Int) -> Offered
  ensures result is Accepted implies buffer.len == old(buffer).len + 1
  ensures result is SlowDown implies buffer == old(buffer)
  ensures result is SlowDown implies old(buffer).len == capacity
=
  if buffer.len < capacity
    edit buffer.push(item: reading)
    Accepted
  else
    SlowDown
```

1. **`old(buffer)`.** `buffer` is an `edit` parameter: `offer` changes the caller's buffer. In an `ensures`, `buffer` is the buffer after the call and `old(buffer)` the buffer before it ([the value before the call](/learn/contracts/postconditions-ensures-and-counterexamples/#the-value-before-the-call-old)). An accepted reading makes it one longer.
2. **`buffer == old(buffer)`.** A refusal leaves the buffer exactly as it was, and the next line says a refusal happens only when the buffer was full.
:::

The sensor's answer to `SlowDown` is a formula: one more reading per tick after a tick the buffer took everything, half as many after a tick it pushed back. Halving is a division by a constant, which the verifier reasons about, so the rate's bounds and the halving are proven, not tested:

```una include="program/src/telemetry.una#ceiling..adapted"
--- The most readings the sensor offers in one tick.
const ceiling: Nat = 8

--- How many readings the sensor offers per tick: from 1 to `ceiling`.
pub kind Rate = Int where it >= 1 and it <= ceiling

--- The rate for the next tick: one more after a tick the buffer took everything, half after a
--- tick it pushed back, and never below one.
pub adapted(rate: Rate, pushed_back: Bool) -> Rate
  ensures pushed_back implies result <= rate and (2 * result <= rate or result == 1)
  ensures not pushed_back implies result >= rate
=
  if pushed_back then max(rate / 2, b: 1) else min(rate + 1, b: ceiling)
```

What makes the form Una's own is that "bounded" and "never drops" are contracts on the offer, held on every path. The verifier finds the path that would push a fifth reading, or make room by dropping one.

## The program

```una title="program/src/telemetry.una" verified="check, run, test" include="program/src/telemetry.una"
module telemetry

import std.collections (Queue, empty_queue)

--- The readings the buffer holds at most.
const capacity: Nat = 4

--- The buffer between the sensor and the uplink, the oldest first: never more than `capacity`.
pub kind Buffer = Queue[Int] where it.len <= capacity

--- What the buffer answers an offer: the reading is taken, or the sensor must slow down and
--- keep the reading.
pub kind Offered = Accepted | SlowDown

--- Offers one reading. A full buffer answers `SlowDown` and is left as it was: it never drops a
--- reading to make room, and never grows past `capacity`.
pub offer(edit buffer: Buffer, reading: Int) -> Offered
  ensures result is Accepted implies buffer.len == old(buffer).len + 1
  ensures result is SlowDown implies buffer == old(buffer)
  ensures result is SlowDown implies old(buffer).len == capacity
=
  if buffer.len < capacity
    edit buffer.push(item: reading)
    Accepted
  else
    SlowDown

--- The most readings the sensor offers in one tick.
const ceiling: Nat = 8

--- How many readings the sensor offers per tick: from 1 to `ceiling`.
pub kind Rate = Int where it >= 1 and it <= ceiling

--- The rate for the next tick: one more after a tick the buffer took everything, half after a
--- tick it pushed back, and never below one.
pub adapted(rate: Rate, pushed_back: Bool) -> Rate
  ensures pushed_back implies result <= rate and (2 * result <= rate or result == 1)
  ensures not pushed_back implies result >= rate
=
  if pushed_back then max(rate / 2, b: 1) else min(rate + 1, b: ceiling)

--- The uplink that sends the buffer's readings on. How many it takes in a tick is its own
--- business: the network decides it.
pub capability Uplink
  op room(tick: Int) -> Int
    ensures result >= 0
  op send(reading: Int) -> Unit

--- One tick of the run: what the sensor offered and got taken, whether it was told to slow
--- down, what the uplink sent, what is left in the buffer, and the rate for the next tick.
pub kind Tick
  at: Int
  offered: Int
  accepted: Int
  slowed: Bool
  sent: Int
  queued: Int
  rate: Rate

--- A whole run: its ticks, the readings delivered in the order the uplink sent them, what is
--- left in the buffer, and what the sensor still holds.
pub kind Upload
  ticks: List[Tick]
  delivered: List[Int]
  queued: Int
  held: Int

--- Runs the sensor and the uplink for `ticks` ticks, with `total` readings numbered from 0.
--- In each tick the sensor offers up to its rate, then the uplink drains what it has room for.
--- A reading moves on only when the buffer takes it, so a reading told to slow down is offered
--- again in a later tick.
pub upload(total: Nat, ticks: Nat) -> Upload
  uses @uplink: Uplink[room, send]
=
  var buffer: Buffer = empty_queue()
  var rate: Rate = 1
  var next = 0
  var log: List[Tick] = []
  var delivered: List[Int] = []
  for tick in 0..<ticks
    const offered = min(rate, b: total - next)
    var accepted = 0
    var slowed = false
    for turn in 0..<offered
      if not slowed
        const answer = offer(edit buffer, reading: next)
        when answer
          is Accepted ->
            next = next + 1
            accepted = accepted + 1
          is SlowDown ->
            slowed = true
    const room = @uplink.room(tick)
    var sent = 0
    for slot in 0..<room
      const taken = edit buffer.pop()
      when taken
        is Some(reading) ->
          @uplink.send(reading)
          delivered = delivered.append(item: reading)
          sent = sent + 1
        is None -> unit
    rate = adapted(rate, pushed_back: slowed)
    log = log.append(item: Tick(at: tick, offered, accepted, slowed, sent, queued: buffer.len,
        rate
      ))
  Upload(ticks: log, delivered, queued: buffer.len, held: total - next)

--- Whether the readings are 0, 1, 2 and on, each once and in order.
pub in_order(readings: List[Int]) -> Bool
=
  var expected = 0
  var ordered = true
  for reading in readings
    ordered = ordered and reading == expected
    expected = expected + 1
  ordered

--- The tick, in one line.
pub line(tick: Tick) -> Text
=
  const pushed = if tick.slowed then ", told to slow down" else ""
  "tick {tick.at}: offers {tick.offered}, {tick.accepted} taken{pushed}; {tick.sent} sent; {tick.queued} of {capacity} queued; next rate {tick.rate}"

--- Where every reading ended up.
pub summary(run: Upload) -> Text
=
  const order = if in_order(run.delivered) then "in order" else "out of order"
  "{run.delivered.len} delivered, {order}; {run.queued} queued; {run.held} held by the sensor"

--- A stand-in for the uplink: it sends `per_tick` readings a tick, and none from tick `starts`
--- up to tick `ends`, when the network stalls.
pub handler stalls_between(per_tick: Nat, starts: Int, ends: Int) for Uplink
  op room(tick) = if tick >= starts and tick < ends then 0 else per_tick
  op send(reading) = unit

--- Uploads 24 readings over an uplink that stalls for three ticks, and prints every tick.
pub main() -> Unit
  uses @console: Console[print]
=
  const run = upload(24, ticks: 13) with @uplink = stalls_between(per_tick: 3, starts: 3, ends: 6)
  for tick in run.ticks
    @console.print(line(tick))
  @console.print(summary(run))

test "a stalled uplink slows the sensor, and every reading arrives once, in order"
  given @uplink = stalls_between(per_tick: 3, starts: 3, ends: 6)
  do summary(upload(24, ticks: 13))
  expect result == "24 delivered, in order; 0 queued; 0 held by the sensor"

test "an uplink that never sends fills the buffer, and the sensor keeps the rest"
  given @uplink = stalls_between(per_tick: 3, starts: 0, ends: 13)
  do summary(upload(24, ticks: 13))
  expect result == "0 delivered, in order; 4 queued; 20 held by the sensor"

test "the rate halves on push-back, never below one, and grows by one otherwise"
  do [adapted(8, pushed_back: true), adapted(5, pushed_back: true), adapted(1, pushed_back: true),
    adapted(3, pushed_back: false), adapted(8, pushed_back: false)
  ]
  expect result == [4, 2, 1, 4, 8]
```

`una run .` prints:

```text include="program/expected/output.txt"
tick 0: offers 1, 1 taken; 1 sent; 0 of 4 queued; next rate 2
tick 1: offers 2, 2 taken; 2 sent; 0 of 4 queued; next rate 3
tick 2: offers 3, 3 taken; 3 sent; 0 of 4 queued; next rate 4
tick 3: offers 4, 4 taken; 0 sent; 4 of 4 queued; next rate 5
tick 4: offers 5, 0 taken, told to slow down; 0 sent; 4 of 4 queued; next rate 2
tick 5: offers 2, 0 taken, told to slow down; 0 sent; 4 of 4 queued; next rate 1
tick 6: offers 1, 0 taken, told to slow down; 3 sent; 1 of 4 queued; next rate 1
tick 7: offers 1, 1 taken; 2 sent; 0 of 4 queued; next rate 2
tick 8: offers 2, 2 taken; 2 sent; 0 of 4 queued; next rate 3
tick 9: offers 3, 3 taken; 3 sent; 0 of 4 queued; next rate 4
tick 10: offers 4, 4 taken; 3 sent; 1 of 4 queued; next rate 5
tick 11: offers 4, 3 taken, told to slow down; 3 sent; 1 of 4 queued; next rate 2
tick 12: offers 1, 1 taken; 2 sent; 0 of 4 queued; next rate 3
24 delivered, in order; 0 queued; 0 held by the sensor
```

Four things to read in it:

- The uplink stalls from tick 3 to tick 5. The buffer fills at tick 3, and from tick 4 the sensor is told to slow down: its rate goes from 5 to 2, then to 1. At tick 6 the link sends again, and the rate climbs back by one a tick.
- At tick 11 the rate has grown to 5, and the sensor offers its last 4 readings while the buffer has room for 3. It is told to slow down once more, and keeps the fourth for tick 12. A rate that only grew would hit the buffer's size again and again; the halving keeps it near what the link can take.
- The buffer `var` is declared `Buffer`, so the loop keeps its bound from one tick to the next: the verifier forgets what a loop did to a variable, but not the refinement of its declared type.
- Every reading arrives, once and in order: 24 delivered, none left in the buffer, none with the sensor. The link is a capability whose stand-in is a handler written in Una that sends 3 readings a tick, and none while it stalls. The real link, and how fast it is, are assumed.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test telemetry "a stalled uplink slows the sensor, and every reading arrives once, in order" ... ok
test telemetry "an uplink that never sends fills the buffer, and the sensor keeps the rest" ... ok
test telemetry "the rate halves on push-back, never below one, and grows by one otherwise" ... ok

3 tests: 3 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| The buffer never holds more than 4 readings | proven | The refinement of `Buffer`, an obligation at each `push` and `pop` of a buffer. |
| An accepted reading is in the buffer, one more than before | proven | The first `ensures` of `offer`. |
| A push-back drops nothing, and happens only when the buffer is full | proven | The second and third `ensures` of `offer`. |
| The rate stays from 1 to 8, halves on push-back, and does not fall otherwise | proven | The refinement of `Rate` at the result of `adapted`, and its two `ensures`. |
| A reading told to slow down is offered again later, not lost | by construction | `next` moves on only in the arm for `Accepted`. |
| Every reading is either delivered, in the buffer, or with the sensor | tested | Two tests: a stall of three ticks delivers all 24 in order, and a link that never sends leaves 4 in the buffer and 20 with the sensor. |
| The rate halves, never below one, and grows by one | tested | One test, for the rates it names, beside the proof. |
| The link sends 3 readings a tick, and stalls when the network does | assumed | A fact about the link. The page has no real one. |

A buffer that never says no is refused. Here `offer` takes every reading:

```diff include="program..refused/1:src/telemetry.una"
--- a/src/telemetry.una
+++ b/src/telemetry.una
@@ -19,11 +19,8 @@
   ensures result is SlowDown implies buffer == old(buffer)
   ensures result is SlowDown implies old(buffer).len == capacity
 =
-  if buffer.len < capacity
-    edit buffer.push(item: reading)
-    Accepted
-  else
-    SlowDown
+  edit buffer.push(item: reading)
+  Accepted
 
 --- The most readings the sensor offers in one tick.
 const ceiling: Nat = 8
```

`una check .` answers with [U5001](/docs/errors/U5001/): a full buffer of 4 would grow to 5.

```text include="refused/1/expected/rendered.txt"
[U5001] Error: refinement `(edit buffer.push(item: reading)).len <= 4` is refuted
    ╭─[ src/telemetry.una:22:3 ]
    │
  9 │ pub kind Buffer = Queue[Int] where it.len <= capacity
    │                                    ─────────┬────────
    │                                             ╰────────── where clause
    │
 22 │   edit buffer.push(item: reading)
    │   ───────────────┬───────────────
    │                  ╰───────────────── refinement `(edit buffer.push(item: reading)).len <= 4` is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `(edit buffer.push(item: reading)).len <= 4` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, (edit buffer.push(item: reading)).len <= 4) else fail <Variant>`
    │
    │ Note 1: obligation ob-d87701599dd2 (refinement) is refuted: (edit buffer.push(item: reading)).len <= 4
    │
    │ Note 2: counterexample: buffer = Queue#0, buffer (assigned) = Queue#1, buffer.len = 5, reading = 3
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

A buffer that drops its oldest reading to make room, and says it accepted the new one, is refused too. This is the silent loss the pattern exists to prevent:

```diff include="program..refused/2:src/telemetry.una"
--- a/src/telemetry.una
+++ b/src/telemetry.una
@@ -19,11 +19,11 @@
   ensures result is SlowDown implies buffer == old(buffer)
   ensures result is SlowDown implies old(buffer).len == capacity
 =
-  if buffer.len < capacity
-    edit buffer.push(item: reading)
-    Accepted
-  else
-    SlowDown
+  if buffer.len == capacity
+    const oldest = edit buffer.pop()
+    unit
+  edit buffer.push(item: reading)
+  Accepted
 
 --- The most readings the sensor offers in one tick.
 const ceiling: Nat = 8
```

`una check .` answers with [U5001](/docs/errors/U5001/): from a full buffer, an accepted reading leaves the length at 4, not 5, so one reading went missing.

```text include="refused/2/expected/rendered.txt"
[U5001] Error: postcondition of `offer` is refuted
    ╭─[ src/telemetry.una:26:3 ]
    │
 18 │   ensures result is Accepted implies buffer.len == old(buffer).len + 1
    │           ──────────────────────────────┬─────────────────────────────
    │                                         ╰─────────────────────────────── ensures clause
    │
 26 │   Accepted
    │   ────┬───
    │       ╰───── postcondition of `offer` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `result is Accepted implies buffer.len == old(buffer).len + 1` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-a5679fbd60de (postcondition) is refuted: result is Accepted implies buffer.len == old(buffer).len + 1
    │
    │ Note 2: counterexample: buffer = Queue#0, buffer.len = 4, reading = 5
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

Elsewhere backpressure often lives in a stream library, or in a blocking queue whose `put` waits until there is room. The bound is a number in a constructor, and whether a full queue blocks, throws or drops the oldest element is a choice of method or of configuration, which the type of the queue does not show. A dropped element is found in a log, or not at all.

In Una the bound is in the buffer's type, and the meaning of each answer is a postcondition. A producer reads the answer with `when`, which must handle both variants, so a push-back is never mistaken for success. Waiting, the other answer to a full queue, has its own forms in Una: a request over the limits of an `http` grant waits in the runtime's queue, and `acquire` of `std.limit` waits for a token, both with a bounded number of waiters ([Concurrency](/learn/concurrency/)). The [rate limiter](/patterns/distributed/rate-limiter/) bounds calls per second at the sender; this page bounds what waits between a producer and a consumer.

## Limits

- One loop owns the buffer, and runs the sensor and the uplink in turn. Tasks cannot share it, since a task cannot change a binding declared outside it; a producer and a consumer in tasks of their own would pass readings as values, as in [scatter-gather](/patterns/distributed/scatter-gather/), and the bound would move to how many tasks run at once.
- The proofs speak of one offer, and of one tick's rate. That every reading is delivered once and in order over a whole run is tested, for the runs the tests name, not proven: no loop invariant states it.
- The sensor halves its rate on push-back and adds one otherwise. That this keeps the buffer from filling often, for a given link, is a property of the link's speed, not of the code.
- The buffer holds readings in memory. A gateway that must keep them across a restart needs storage, and a bound on that too.
- The verifier proves the bound and the meaning of each answer. It does not prove that 4 readings and a rate of 8 are the right sizes for a link: that is measurement.
