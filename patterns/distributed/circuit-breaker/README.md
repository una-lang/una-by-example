---
pattern: 1
title: Circuit breaker
summary: A remote service is down, and every caller keeps waiting on it; after a few failures the callers should stop calling for a while.
editions: ["0.5"]
codes: [U5001]
---

# Circuit breaker

The breaker's state is a value that the calling loop owns, and the rule "while open, refuse and leave the state alone" is a postcondition the verifier proves; that it never calls the service then follows from the shape of the code.

## The problem

A shop's pages ask a remote inventory service for stock counts. When the service goes down, each request waits, fails, and the next one does the same: pages slow down, and the service, once it restarts, meets a crowd of requests at once. The shop wants a switch in front of the service. After three failures in a row, it opens, and for a second every call fails at once without touching the network. Then it lets calls through again, and counts failures from zero. The switch must never call the service while it is open, and the count of failures must never run past the limit.

## How it works

A circuit breaker sits between a caller and a service that can fail, and keeps a short memory of how the last calls went. While calls succeed it lets them through: it is closed. After a set number of failures in a row it opens, and for a while every call fails at once, without reaching the service, which gets time to recover and the callers stop waiting on it. When the while is over, calls go through again. Reach for it when a remote call can hang or fail for a stretch of time, and a fast failure is better than a slow one; a call that fails at random, once, wants a retry instead ([Retry with backoff](/patterns/distributed/retry-with-backoff/)).

The breaker of this entry has the two states the shop needs, and the count of failures that moves it from one to the other:

```mermaid
stateDiagram-v2
    accTitle: The breaker's two states: closed lets calls through and counts failures in a row, open refuses every call until its time is up
    direction LR
    [*] --> Closed
    Closed --> Closed: answer, count back to 0
    Closed --> Closed: 1st or 2nd failure in a row, count + 1
    Closed --> Open: 3rd failure in a row, open for 1000 ms
    Open --> Open: call before the time is up, refused, service not called
    Open --> Closed: call once the time is up, count at 0
```

Many breakers add a third state, half-open, that lets one trial call through before closing; this one closes at once and lets the count of failures decide again.

## Una's form

A handler in Una keeps no state between calls, so a breaker cannot be a hidden object that wraps the client ([Capabilities](/learn/capabilities/)). Its state is a value of a kind of its own, and the count of failures has a refinement type that states its limit. The limit and the pause are named once, and the type, the body and the contracts read those names. Points in time are a `Moment` and the pause a `Delay`, both an `Int of Millisecond` from `std.time`, so neither can be mixed up with a count ([Kinds](/learn/kinds/), [Contracts](/learn/contracts/), `std.time` in [Loops](/learn/loops/#a-time-limit-for-each-turn-for-ever-within)):

```una include="program/src/breaker.una#trip_after..Breaker"
--- The failures in a row that open the breaker.
pub const trip_after: Nat = 3

--- How long an open breaker refuses every call.
pub const cool_down: Delay = 1000 * millisecond

--- The failures in a row since the last answer, below the `trip_after` that open the breaker.
pub kind Count = Int where it >= 0 and it < trip_after

--- The breaker's state: failures in a row, and the time before which it refuses every call.
pub kind Breaker
  failures: Count
  open_until: Moment
```

One call through the breaker is a function that takes the state as an `edit` parameter and says, in two `ensures`, what happens while it is open: the result is `Refused` and the state is left as it was. Since the only call of the service is in the other branch, a refused call never reaches the network ([Memory](/learn/memory/)):

```una include="program/src/breaker.una#call"
--- One call at time `now`, through the breaker. While it is open, the service is not called.
--- When the failures in a row reach `trip_after`, it opens for `cool_down`.
pub call(sku: Text, now: Moment, edit breaker: Breaker) -> Outcome
  ensures now < old(breaker).open_until implies result is Refused
  ensures now < old(breaker).open_until implies breaker == old(breaker)
  uses @inventory: Inventory[units]
=
  if now < breaker.open_until
    Refused
  else
    const found = attempt @inventory.units(sku, sent: now)
    when found
      is Ok(units) ->
        breaker = Breaker(failures: 0, open_until: breaker.open_until)
        Answered(units)
      is Err(failure) ->
        breaker = if breaker.failures + 1 == trip_after
          Breaker(failures: 0, open_until: now + cool_down)
        else
          Breaker(failures: breaker.failures + 1, open_until: breaker.open_until)
        Failed
```

What makes the form Una's own is that the breaker's promises about its state are checked, not documented. The refinement on `Count` is an obligation at every place a count is built, and the two `ensures` hold on every path of `call`, for any state and any time. They speak of the result and the state, not of the operation: that an open breaker does not call the service rests on the code, where the only call is in the other branch.

## The program

```una title="program/src/breaker.una" verified="check, run, test" include="program/src/breaker.una"
module breaker

import std.time (Millisecond, millisecond)

--- A time of the day, in milliseconds from its start.
pub kind Moment = Int of Millisecond where it >= 0

--- A length of time, in milliseconds, of at least zero.
pub kind Delay = Int of Millisecond where it >= 0

--- How a call to the inventory service can fail.
pub kind FetchError = | Unavailable

--- The remote inventory service. Each request carries the time it was sent.
pub capability Inventory
  op units(sku: Text, sent: Moment) -> Int
    fails FetchError

--- The failures in a row that open the breaker.
pub const trip_after: Nat = 3

--- How long an open breaker refuses every call.
pub const cool_down: Delay = 1000 * millisecond

--- The failures in a row since the last answer, below the `trip_after` that open the breaker.
pub kind Count = Int where it >= 0 and it < trip_after

--- The breaker's state: failures in a row, and the time before which it refuses every call.
pub kind Breaker
  failures: Count
  open_until: Moment

--- What one call came to.
pub kind Outcome = Answered(units: Int) | Failed | Refused

--- A breaker that lets calls through.
pub closed() -> Breaker = Breaker(failures: 0, open_until: 0 * millisecond)

--- One call at time `now`, through the breaker. While it is open, the service is not called.
--- When the failures in a row reach `trip_after`, it opens for `cool_down`.
pub call(sku: Text, now: Moment, edit breaker: Breaker) -> Outcome
  ensures now < old(breaker).open_until implies result is Refused
  ensures now < old(breaker).open_until implies breaker == old(breaker)
  uses @inventory: Inventory[units]
=
  if now < breaker.open_until
    Refused
  else
    const found = attempt @inventory.units(sku, sent: now)
    when found
      is Ok(units) ->
        breaker = Breaker(failures: 0, open_until: breaker.open_until)
        Answered(units)
      is Err(failure) ->
        breaker = if breaker.failures + 1 == trip_after
          Breaker(failures: 0, open_until: now + cool_down)
        else
          Breaker(failures: breaker.failures + 1, open_until: breaker.open_until)
        Failed

--- One letter per call: A answered, F failed, R refused without a call.
pub letter(outcome: Outcome) -> Text
=
  when outcome
    is Answered(units) -> "A"
    is Failed -> "F"
    is Refused -> "R"

--- The calls of a day, one every 200 ms from 0 to 2000, as letters.
pub day() -> Text
  uses @inventory: Inventory[units]
=
  var breaker = closed()
  var letters = ""
  for step in 0..10
    const outcome = call("LAMP-01", now: step * 200 * millisecond, edit breaker)
    letters = "{letters}{letter(outcome)}"
  letters

--- A stand-in for the service: down from `starts` up to `ends`, and up with 12 units outside.
pub handler down_between(starts: Moment, ends: Moment) for Inventory
  op units(sku, sent) =
    if sent >= starts and sent < ends
      fail Unavailable
    else
      12

--- A day against a service that is down from 200 ms to 1500 ms.
pub main() -> Unit
  uses @console: Console[print]
=
  var breaker = closed()
  for step in 0..10
    const now = step * 200 * millisecond
    const outcome = call("LAMP-01", now: now,
      edit breaker
    ) with @inventory = down_between(starts: 200 * millisecond, ends: 1500 * millisecond)
    const shown = when outcome
      is Answered(units) -> "{units} units"
      is Failed -> if breaker.open_until > now then "failed, so it opens until {breaker.open_until}" else "failed, {breaker.failures} in a row"
      is Refused -> "refused at once, open until {breaker.open_until}"
    @console.print("{now} ms: {shown}")

test "the breaker opens on the third failure, refuses until it cools, then lets a call through"
  given @inventory = down_between(starts: 200 * millisecond, ends: 1500 * millisecond)
  do day()
  expect result == "AFFFRRRRAAA"

test "a service that never fails never trips it"
  given @inventory = down_between(starts: 0 * millisecond, ends: 0 * millisecond)
  do day()
  expect result == "AAAAAAAAAAA"
```

`una run .` prints:

```text include="program/expected/output.txt"
0 ms: 12 units
200 ms: failed, 1 in a row
400 ms: failed, 2 in a row
600 ms: failed, so it opens until 1600
800 ms: refused at once, open until 1600
1000 ms: refused at once, open until 1600
1200 ms: refused at once, open until 1600
1400 ms: refused at once, open until 1600
1600 ms: 12 units
1800 ms: 12 units
2000 ms: 12 units
```

Three things to read in it:

- The service is down from 200 ms to 1500 ms. The breaker opens on the third failure, at 600 ms, refuses the calls at 800 to 1400 ms without calling the service, and lets the call at 1600 ms through, which answers.
- The time of each call is a value, `now`, from a fixed schedule, so the run is the same every time. A real program would read it from the `Clock` capability. The stand-in service is a handler written in Una that is down for a window of time; it learns the time from the request, since a handler keeps no state and holds no clock of its own here. The real network is assumed.
- `main` and `day` each own their breaker, a `var`. Two loops never share one by accident: a breaker is passed, by name, to the call that may change it.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test breaker "the breaker opens on the third failure, refuses until it cools, then lets a call through" ... ok
test breaker "a service that never fails never trips it" ... ok

2 tests: 2 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| While the breaker is open, a call is refused and the state does not change | proven | The two `ensures` of `call`, on every path of its body. |
| While the breaker is open, the service is not called | by construction | The only operation on `@inventory` is in the branch where `now` is past `open_until`; together with the first `ensures`, a refused call is the other branch. |
| The count of failures in a row stays below `trip_after`, from 0 to 2 | proven | The refinement of `Count`, an obligation at each `Breaker(...)` built in `call`. |
| The third failure in a row, `trip_after`, opens the breaker for `cool_down`, 1000 ms | by construction | The arm for a failure; the tests show it. |
| A day against a service down from 200 to 1500 ms gives `AFFFRRRRAAA`; a service that never fails never trips the breaker | tested | Two tests, for the schedules they name. |
| The real service fails in a way a short pause helps | assumed | A fact about the service. The page has no real client. |

A breaker that forgets to look at its own state is refused. Here `call` calls the service whatever the state:

```diff include="program..refused/1:src/breaker.una"
--- a/src/breaker.una
+++ b/src/breaker.una
@@ -43,20 +43,17 @@
   ensures now < old(breaker).open_until implies breaker == old(breaker)
   uses @inventory: Inventory[units]
 =
-  if now < breaker.open_until
-    Refused
-  else
-    const found = attempt @inventory.units(sku, sent: now)
-    when found
-      is Ok(units) ->
-        breaker = Breaker(failures: 0, open_until: breaker.open_until)
-        Answered(units)
-      is Err(failure) ->
-        breaker = if breaker.failures + 1 == trip_after
-          Breaker(failures: 0, open_until: now + cool_down)
-        else
-          Breaker(failures: breaker.failures + 1, open_until: breaker.open_until)
-        Failed
+  const found = attempt @inventory.units(sku, sent: now)
+  when found
+    is Ok(units) ->
+      breaker = Breaker(failures: 0, open_until: breaker.open_until)
+      Answered(units)
+    is Err(failure) ->
+      breaker = if breaker.failures + 1 == trip_after
+        Breaker(failures: 0, open_until: now + cool_down)
+      else
+        Breaker(failures: breaker.failures + 1, open_until: breaker.open_until)
+      Failed
 
 --- One letter per call: A answered, F failed, R refused without a call.
 pub letter(outcome: Outcome) -> Text
```

`una check .` answers with [U5001](/docs/errors/U5001/), once for each arm that can be reached while the breaker is open, with a time before `open_until` in the counterexample. The first of the two:

```text include="refused/1/expected/rendered.txt#L1-L19"
[U5001] Error: postcondition of `call` is refuted
    ╭─[ src/breaker.una:56:7 ]
    │
 42 │   ensures now < old(breaker).open_until implies result is Refused
    │           ───────────────────────────┬───────────────────────────
    │                                      ╰───────────────────────────── ensures clause
    │
 56 │       Failed
    │       ───┬──
    │          ╰──── postcondition of `call` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `now < old(breaker).open_until implies result is Refused` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-2f987a3d9bb7 (postcondition) is refuted: now < old(breaker).open_until implies result is Refused
    │
    │ Note 2: counterexample: breaker = Breaker#0, breaker.failures = 0, breaker.open_until = 1001, found.failure = Unknown#0, now = 0
    │
```

A breaker whose count runs past its limit is refused too. Here it opens one failure after `trip_after` instead of on it, so the count would reach 3:

```diff include="program..refused/2:src/breaker.una"
--- a/src/breaker.una
+++ b/src/breaker.una
@@ -52,7 +52,7 @@
         breaker = Breaker(failures: 0, open_until: breaker.open_until)
         Answered(units)
       is Err(failure) ->
-        breaker = if breaker.failures + 1 == trip_after
+        breaker = if breaker.failures == trip_after
           Breaker(failures: 0, open_until: now + cool_down)
         else
           Breaker(failures: breaker.failures + 1, open_until: breaker.open_until)
```

`una check .` answers with [U5001](/docs/errors/U5001/), at the count that breaks the refinement of `Count`:

```text include="refused/2/expected/rendered.txt"
[U5001] Error: refinement `(breaker.failures + 1) >= 0 and (breaker.failures + 1) < 3` is refuted
    ╭─[ src/breaker.una:58:29 ]
    │
 26 │ pub kind Count = Int where it >= 0 and it < trip_after
    │                            ─────────────┬─────────────
    │                                         ╰─────────────── where clause
    │
 58 │           Breaker(failures: breaker.failures + 1, open_until: breaker.open_until)
    │                             ──────────┬─────────
    │                                       ╰─────────── refinement `(breaker.failures + 1) >= 0 and (breaker.failures + 1) < 3` is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `(breaker.failures + 1) >= 0 and (breaker.failures + 1) < 3` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, (breaker.failures + 1) >= 0 and (breaker.failures + 1) < 3) else fail <Variant>`
    │
    │ Note 1: obligation ob-755345758047 (refinement) is refuted: (breaker.failures + 1) >= 0 and (breaker.failures + 1) < 3
    │
    │ Note 2: counterexample: breaker = Breaker#0, breaker.failures = 2, breaker.open_until = 0, failure = Unavailable, found = Err, found.failure = Unknown#0, now = 0
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

Elsewhere a circuit breaker is usually an object from a resilience library, wrapped around a client, with its state in private fields and its thresholds in configuration. It is shared by every caller of the client, and a test reaches its state through the library's own hooks, or waits for real time to pass.

In Una the same state machine is a kind and a function. The state is a value that its owner passes with `edit`, so who may change it is in the code. The thresholds are in types and contracts, and the verifier holds every path to them. A test runs a whole day of calls in no time, from a schedule of times.

## Limits

- One breaker belongs to one loop. Tasks that call the service side by side cannot share it, since a task cannot change a binding declared outside it; each task, or a loop that serves them, owns its own.
- After the pause, this breaker counts failures from zero. A common variant lets one trial call through and opens again at once if it fails; that is one more variant of the state, not shown here.
- The time is a parameter. Reading it from `Clock` inside a program with tasks or deadlines gives it a timing label, which the checker then follows into everything the breaker decides.
- Over the host's `Http`, a response and every failure are labeled `internal`. A real client's operation would return `internal` values, and the outcome of a call, decided by them, would be `internal` too: printing it needs a policy. `Inventory` here is declared without labels, so a handler over `Http` cannot serve it as written, and this page does not show that client.
- The verifier proves what `call` does with the state, not that it skips the operation while open: a body that also called the service in that branch would keep both `ensures`. It does not prove that three failures and one second are the right numbers for a service: that is measurement.
