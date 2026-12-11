---
pattern: 1
title: Mediator
summary: Many parts compete for one shared thing, and letting each talk to all the others turns every new part into changes everywhere.
editions: ["0.5"]
codes: [U3004, U5001]
---

# Mediator

The parts send requests as data, and one function owns the shared state and the only channel back, with a contract for the rule it applies.

## The problem

One runway serves landings and takeoffs. If each aircraft had to agree with every other aircraft on who goes when, a new aircraft in the sky would mean a new conversation with all of them, and two aircraft could agree on the same minute. Airports solve it with a tower. Each aircraft talks only to the tower: it says what it wants and when it can be ready, and the tower answers with a minute. The tower's rule is simple and must hold for every answer: nobody goes before they can, nobody goes before the runway is free, and after each movement the runway stays busy for a few minutes.

## How it works

A mediator stands between parts that share or compete for one thing, so that each part talks only to it and none talks to the others. The rule for the shared thing lives in one place, and a new part adds no new conversations. Reach for it when many parts must take turns at one resource, such as a runway, a lock or a set of linked fields on a form. When parts only need to hear that something happened, and give no answer, [Observer](/patterns/design/observer/) is lighter. When two or three parts talk rarely, direct calls are simpler than a go-between.

In this entry the aircraft only build requests, and `sequence` applies the rule and answers on the radio:

```mermaid
sequenceDiagram
    accTitle: main builds five requests as data and hands them to sequence, which for each request asks schedule for a slot, clears the flight on the radio and keeps the runway the slot leaves, then answers the runway after the last movement
    participant M as main
    participant Q as sequence, the tower
    participant S as schedule
    participant R as Radio, handled by spoken
    Note over M: landing and takeoff build five Requests, data with no uses
    M->>Q: sequence(calls, opening: runway free at minute 480)
    loop each request, in the order they called
        Q->>S: schedule(runway, request)
        S-->>Q: Slot at the later of earliest and runway.free, then the runway busy 3 minutes after a landing or 2 after a takeoff
        Q->>R: clear(flight, movement, minute)
        Note over Q: runway = slot.after
    end
    Note over R: cleared at minutes 487, 490, 492, 495 and 499
    Q-->>M: the runway, free at minute 502
```

In the usual form the parts hold a reference to the mediator and call it, and it calls them back; here the aircraft call nothing, and only the tower's header names the radio.

## Una's form

The parts are data. A request is a record, and an aircraft's public functions build one and declare no `uses`, so they can say nothing on the radio and call nobody:

```una include="program/src/tower.una#landing..takeoff"
--- An aircraft's call to land. A call is data: aircraft know nothing of each other, and cannot
--- speak on the radio.
pub landing(flight: Text, at: Int) -> Request = Request(flight, movement: Landing, earliest: at)

--- An aircraft's call to take off, data as well.
pub takeoff(flight: Text, at: Int) -> Request = Request(flight, movement: Takeoff, earliest: at)
```

The mediator is a function that owns the two things the parts must not touch. The runway is a value it threads from one request to the next, held in a `var`. The radio is a capability its header names ([Capabilities](/learn/capabilities/)). Its rule for one request is a separate function, whose contract states the three promises ([Contracts](/learn/contracts/)):

```una include="program/src/tower.una#schedule"
--- The tower's rule for one request: the aircraft goes at its earliest minute, or when the
--- runway is free if that is later, and the runway is then busy for the movement's time.
pub schedule(runway: Runway, request: Request) -> Slot
  ensures result.minute >= request.earliest
  ensures result.minute >= runway.free
  ensures result.after.free >= result.minute + takeoff_gap
=
  const minute = max(request.earliest, b: runway.free)
  Slot(minute, after: Runway(free: minute + occupancy(request.movement)))
```

What makes the form Una's own is that the separation between the parts is a rule of the checker, not a convention. A public function that declares no `uses` is pure and cannot reach the radio, so a request cannot become a message to the other aircraft. And the shared state cannot hide in the tower's handler: a handler in Una holds no state between calls, so the runway is a value that `sequence` owns and passes along.

## The program

```una title="program/src/tower.una" verified="check, run, test" include="program/src/tower.una"
module tower

--- What an aircraft wants from the runway.
pub kind Movement = Landing | Takeoff

--- An aircraft's request: its flight, what it wants, and the first minute of the day it can
--- be on the runway.
pub kind Request
  flight: Text
  movement: Movement
  earliest: Int

--- The runway, as the tower sees it: the first minute it is free.
pub kind Runway
  free: Int

--- A movement the tower has cleared, and the runway after it.
pub kind Slot
  minute: Int
  after: Runway

--- What the tower says on the radio. Only the tower names it.
pub capability Radio
  op clear(flight: Text, movement: Movement, minute: Int) -> Unit

--- Minutes the runway stays busy after a landing, and after a takeoff.
const landing_gap: Nat = 3

const takeoff_gap: Nat = 2

--- How long a movement keeps the runway busy.
pub occupancy(movement: Movement) -> Nat
  ensures result >= takeoff_gap
=
  when movement
    is Landing -> landing_gap
    is Takeoff -> takeoff_gap

--- The tower's rule for one request: the aircraft goes at its earliest minute, or when the
--- runway is free if that is later, and the runway is then busy for the movement's time.
pub schedule(runway: Runway, request: Request) -> Slot
  ensures result.minute >= request.earliest
  ensures result.minute >= runway.free
  ensures result.after.free >= result.minute + takeoff_gap
=
  const minute = max(request.earliest, b: runway.free)
  Slot(minute, after: Runway(free: minute + occupancy(request.movement)))

--- An aircraft's call to land. A call is data: aircraft know nothing of each other, and cannot
--- speak on the radio.
pub landing(flight: Text, at: Int) -> Request = Request(flight, movement: Landing, earliest: at)

--- An aircraft's call to take off, data as well.
pub takeoff(flight: Text, at: Int) -> Request = Request(flight, movement: Takeoff, earliest: at)

--- The tower: it takes the requests in the order they called, clears each one on the radio,
--- and answers the runway after the last movement.
pub sequence(requests: List[Request], opening: Runway) -> Runway
  uses @radio: Radio[clear]
=
  var runway = opening
  for request in requests
    const slot = schedule(runway, request)
    @radio.clear(request.flight, movement: request.movement, minute: slot.minute)
    runway = slot.after
  runway

--- A minute of the day as h:mm.
pub clock(minute: Int) -> Text
=
  const hours = minute / 60
  const rest = minute - 60 * hours
  if rest < 10 then "{hours}:0{rest}" else "{hours}:{rest}"

--- The radio, printed.
pub handler spoken() for Radio
  uses @console: Console[print]
  op clear(flight, movement, minute) =
    const what = when movement
      is Landing -> "to land"
      is Takeoff -> "for takeoff"
    @console.print("{flight}, cleared {what} at {clock(minute)}")

pub main() -> Unit
  uses @console: Console[print]
=
  const calls = [landing("flight 201", at: 487), takeoff("flight 55", at: 487),
    landing("flight 318", at: 488), takeoff("flight 77", at: 494), landing("flight 940", at: 499)
  ]
  const after = sequence(calls, opening: Runway(free: 480)) with @radio = spoken()
  @console.print("runway free at {clock(after.free)}")

--- A radio that says nothing: for tests.
handler silent() for Radio
  op clear(flight, movement, minute) = unit

test "a request on a free runway goes at its earliest minute"
  do schedule(Runway(free: 400), request: landing("flight 201", at: 487)).minute
  expect result == 487

test "a request behind another waits for the runway"
  do schedule(Runway(free: 490), request: takeoff("flight 55", at: 487)).minute
  expect result == 490

test "three landings at one minute end nine minutes later"
  given @radio = silent()
  do sequence([landing("flight 12", at: 600), landing("flight 34", at: 600),
      landing("flight 56", at: 600)
    ], opening: Runway(free: 0)).free
  expect result == 609

test "a minute of the day reads as a clock"
  do clock(487)
  expect result == "8:07"
```

`una run .` sequences five requests that arrive within a few minutes of each other on a runway free from 8:00:

```text include="program/expected/output.txt"
flight 201, cleared to land at 8:07
flight 55, cleared for takeoff at 8:10
flight 318, cleared to land at 8:12
flight 77, cleared for takeoff at 8:15
flight 940, cleared to land at 8:19
runway free at 8:22
```

Three things to read in it:

- Flight 55 is ready at 8:07, but flight 201 lands then, so it waits for the runway to be free at 8:10. Flight 318, ready at 8:08, goes after flight 55's takeoff, at 8:12.
- `occupancy` is a table by `when`: a landing keeps the runway 3 minutes, a takeoff 2. Its contract gives the smaller as a floor, which `schedule` uses for its third promise.
- The tower takes requests in the order they called. A tower that sorted them by readiness would be a different rule, in the same place.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test tower "a request on a free runway goes at its earliest minute" ... ok
test tower "a request behind another waits for the runway" ... ok
test tower "three landings at one minute end nine minutes later" ... ok
test tower "a minute of the day reads as a clock" ... ok

4 tests: 4 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| No aircraft is cleared before the minute it asked for | proven | `ensures result.minute >= request.earliest` of `schedule`. |
| No aircraft is cleared before the runway is free | proven | `ensures result.minute >= runway.free` of `schedule`. |
| After a movement, the runway stays busy for at least 2 minutes | proven | `ensures result.after.free >= result.minute + takeoff_gap`, from the contract of `occupancy`. |
| Two movements are never cleared for the same minute | by construction | `sequence` passes each `after` on as the next runway, so the next minute is at least 2 later by the two promises above. No single obligation states it across the list. |
| `landing` and `takeoff` cannot speak on the radio | proven | A rule of the checker: they are public and declare no `uses`, so they are pure. A private function's `uses` are inferred, so the rule covers the public functions only. |
| The minutes are the expected ones for the requests the tests name | tested | Four tests. |
| The aircraft are where they say they are | assumed | A request's minute is what the aircraft reports. |

Let the tower clear each request at the minute it asked for, whatever the runway:

```diff include="program..refused/1:src/tower.una"
--- a/src/tower.una
+++ b/src/tower.una
@@ -43,7 +43,7 @@
   ensures result.minute >= runway.free
   ensures result.after.free >= result.minute + takeoff_gap
 =
-  const minute = max(request.earliest, b: runway.free)
+  const minute = request.earliest
   Slot(minute, after: Runway(free: minute + occupancy(request.movement)))
 
 --- An aircraft's call to land. A call is data: aircraft know nothing of each other, and cannot
```

`una check .` answers with [U5001](/docs/errors/U5001/). The counterexample is the solver's model, not a run: a request for minute 0 on a runway free from minute 1.

```text include="refused/1/expected/rendered.txt"
[U5001] Error: postcondition of `schedule` is refuted
    ╭─[ src/tower.una:47:3 ]
    │
 43 │   ensures result.minute >= runway.free
    │           ──────────────┬─────────────
    │                         ╰─────────────── ensures clause
    │
 47 │   Slot(minute, after: Runway(free: minute + occupancy(request.movement)))
    │   ───────────────────────────────────┬───────────────────────────────────
    │                                      ╰───────────────────────────────────── postcondition of `schedule` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `result.minute >= runway.free` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-b61ecbe6f2a7 (postcondition) is refuted: result.minute >= runway.free
    │
    │ Note 2: counterexample: request = Request#0, request.earliest = 0, request.movement = Landing, result = Slot#0, result.minute = 0, runway = Runway#0, runway.free = 1
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

Let an aircraft announce its own takeoff to the others, around the tower:

```diff include="program..refused/2:src/tower.una"
--- a/src/tower.una
+++ b/src/tower.una
@@ -50,8 +50,11 @@
 --- speak on the radio.
 pub landing(flight: Text, at: Int) -> Request = Request(flight, movement: Landing, earliest: at)
 
---- An aircraft's call to take off, data as well.
-pub takeoff(flight: Text, at: Int) -> Request = Request(flight, movement: Takeoff, earliest: at)
+--- An aircraft's call to take off, which also tells the others on the radio when it means to go.
+pub takeoff(flight: Text, at: Int) -> Request
+=
+  @radio.clear(flight, movement: Takeoff, minute: at)
+  Request(flight, movement: Takeoff, earliest: at)
 
 --- The tower: it takes the requests in the order they called, clears each one on the radio,
 --- and answers the runway after the last movement.
```

`una check .` answers with [U3004](/docs/errors/U3004/): the function is pure, and the radio is not in it. Its repair would add the radio to the header of `takeoff`, and it says that this widens authority:

```text include="refused/2/expected/rendered.txt"
[U3004] Error: `@radio` is used here, but this code declares no `uses`, so it is pure
    ╭─[ src/tower.una:56:3 ]
    │
 56 │   @radio.clear(flight, movement: Takeoff, minute: at)
    │   ───┬──
    │      ╰──── `@radio` is used here, but this code declares no `uses`, so it is pure
    │
    │ Help: repair 1 (widens authority: the function then holds this authority, and every caller must hold it too: check that the operation belongs to this function's job): declare `uses @radio: ...` in the header, with the capability and the operations used
    │
    │ Note: run `una explain U3004` for an explanation
────╯
```

## What it replaces elsewhere

The Mediator pattern is usually an object that holds references to its colleagues, and colleagues that hold a reference to the mediator and call it when something happens. The mediator keeps the shared state in its fields and calls the colleagues back. Nothing but discipline stops a colleague from keeping a reference to another and calling it directly.

In Una there are no references to keep. The colleagues are data, the mediator is a function, the shared state is a value it threads, and the channel back is a capability that only the mediator's header names. The discipline is what the checker enforces.

## Limits

- The tower handles one batch of requests. A tower that runs all day, taking requests as they come, needs the runway value kept by whoever calls it, since a handler holds no state; [Command](/patterns/design/command/) shows requests queued as values.
- The promise across the whole sequence is by construction: each step is proven, and the loop that chains them is read, not verified.
- The rule is first come, first served. It does not reorder requests to reduce waiting, and nothing here bounds how long an aircraft waits.
- The aircraft are told by `Radio`, and `spoken` prints. A real radio link would be a Una handler that uses a capability of the host, whose delivery is assumed. The host capability for the network today is `Http`.
- Purity is promised for public functions. A private helper of the aircraft's code has its `uses` inferred, so it could reach the radio wherever the radio is in scope. What keeps the aircraft off the air is that their public functions declare no `uses`.
