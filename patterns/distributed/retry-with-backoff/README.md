---
pattern: 1
title: Retry with backoff
summary: A remote service fails now and then, and a second try a little later often works, but tries must stop and must not pile up on a service that is down.
editions: ["0.5"]
codes: [U3001, U5001]
---

# Retry with backoff

A loop that owns its count of tries, a wait that is a capability, and a schedule of waits with a proven ceiling.

## The problem

A shop asks a remote inventory service how many units of a product are on the shelf. Most days the service answers. Some days it is restarting, or busy, and a request fails with "unavailable"; a second try a moment later works. Other failures will never pass: a request the service refuses is refused again. So the shop wants to try again, but only after a failure that may pass, only a few times, and with a wait that grows after each failure, so that a service that is down is not flooded by every client at once. Someone reading the code should be able to tell which functions may wait, how long a wait can be, and how many tries there are.

## How it works

Retry with backoff answers a failure that may pass by trying the same request again after a wait, and makes each wait longer than the one before. The growing wait gives a busy or restarting service time to recover, and a cap on the number of tries makes the caller give up in a known number of steps. Reach for it when failures are brief and the request may safely be sent twice, such as a read. When a service stays down for a while, a [Circuit breaker](/patterns/distributed/circuit-breaker/) stops the calls instead of spacing them out. When a request changes something, a retry needs a receiver that recognizes a repeat ([Idempotent receiver](/patterns/distributed/idempotent-receiver/)).

The loop of this entry decides after each try whether to stop, give up, or wait and try again:

```mermaid
flowchart TD
    accTitle: Each try asks the service for the units. An answer is returned, Rejected fails at once, Unavailable waits and tries again until the fourth try, where it fails
    A["Try number round, from 1 to 4"] --> B{"What did the service give?"}
    B -->|units| C["Return the units"]
    B -->|Rejected| D["Fail with Rejected, no more tries"]
    B -->|Unavailable| E{"Is this try 4?"}
    E -->|yes| F["Fail with Unavailable"]
    E -->|no| G["Wait backoff of round: 100 ms, doubled each try, at most 800 ms"]
    G --> H["Next try, round plus 1"]
    H --> A
```

Common clients add a random part, jitter, to each wait; this schedule is fixed, and with four tries its waits are 100, 200 and 400 ms, so the cap of 800 ms is never reached.

## Una's form

Three things of Una carry the form. The service is a capability whose operation says how it can fail, with `fails` ([Results and failures](/learn/failure/)). The wait is a capability too, so a public function that may wait says so in its header with `uses`, and a test installs a wait that takes no time ([Capabilities](/learn/capabilities/), [Testing](/learn/testing/)):

```una include="program/src/stock.una#Pause"
--- Waiting between two tries.
pub capability Pause
  op wait(delay: Delay) -> Unit
```

The schedule of waits is the usual formula, written as its recurrence: the first wait, `first_wait`, is 100 ms, and each later one is twice the one before, capped at `longest_wait`, 800 ms. Each number is named once, and its contract states the floor and the ceiling with those names, where elsewhere they live in a comment or a setting ([Contracts](/learn/contracts/)). The verifier proves both for every `round`, with the recursive call assumed to keep them: doubling a value of at least 100 ms keeps it at least 100 ms, and `min` keeps it under the cap. That the recursion ends is not checked; it does, since `round` goes down by one to 1.

```una include="program/src/stock.una#first_wait..backoff"
--- The wait after the first failed try.
pub const first_wait: Delay = 100 * millisecond

--- The longest wait between two tries.
pub const longest_wait: Delay = 800 * millisecond

--- The tries `stock_of` makes before it gives up.
pub const max_tries: Int = 4

--- The wait after try `round` failed: `first_wait`, doubled each time, never above `longest_wait`.
pub backoff(round: Int) -> Delay
  requires round >= 1
  ensures result >= first_wait
  ensures result <= longest_wait
=
  if round == 1
    first_wait
  else
    min(2 * backoff(round - 1), b: longest_wait)
```

The loop is a recursive function that owns the number of its try. A handler in Una keeps no state between calls, so the count cannot live in the service's client: it is a parameter, and each try passes the next one on. Its `requires` clauses bound it: the first try is 1 and no try is past `last`. A failure is a value of the kind `FetchError`. `attempt` keeps it, and a `when` with one arm per variant chooses: `Rejected` stops at once, `Unavailable` waits and tries again, until the last try. A `when` must cover every variant, so a new variant of `FetchError` is refused until the loop says whether it retries.

What makes the form Una's own is that every part of the policy is in the public header of `stock_of`: it names `@pause`, since it may wait, and `@inventory`, since it calls the network; the failures it may still give are `fails FetchError`; and the longest wait is an `ensures` the verifier proves. The private helper `try_from` declares its `uses` too, but it need not: a private function's `uses` are inferred, and its waiting then shows in the header of the public function that calls it.

## The program

```una title="program/src/stock.una" verified="check, run, test" include="program/src/stock.una"
module stock

import std.testing (elapse)
import std.time (Millisecond, millisecond)

--- How a call to the inventory service can fail. `Unavailable` may pass; `Rejected` will not.
pub kind FetchError = Unavailable | Rejected

--- A wait, in milliseconds, of at least zero.
pub kind Delay = Int of Millisecond where it >= 0

--- The remote inventory service. Each request carries the number of its try.
pub capability Inventory
  op units(sku: Text, round: Int) -> Int
    ensures result >= 0
    fails FetchError

--- Waiting between two tries.
pub capability Pause
  op wait(delay: Delay) -> Unit

--- The wait after the first failed try.
pub const first_wait: Delay = 100 * millisecond

--- The longest wait between two tries.
pub const longest_wait: Delay = 800 * millisecond

--- The tries `stock_of` makes before it gives up.
pub const max_tries: Int = 4

--- The wait after try `round` failed: `first_wait`, doubled each time, never above `longest_wait`.
pub backoff(round: Int) -> Delay
  requires round >= 1
  ensures result >= first_wait
  ensures result <= longest_wait
=
  if round == 1
    first_wait
  else
    min(2 * backoff(round - 1), b: longest_wait)

--- The units of `sku`, from try `round` to try `last`, waiting after each failure that may pass.
try_from(sku: Text, round: Int, last: Int) -> Int
  requires round >= 1
  requires round <= last
  ensures result >= 0
  uses @inventory: Inventory[units]
  uses @pause: Pause[wait]
  fails FetchError
=
  const outcome = attempt @inventory.units(sku, round: round)
  when outcome
    is Ok(units) -> units
    is Err(failure) ->
      when failure
        is Rejected -> fail Rejected
        is Unavailable ->
          if round == last
            fail Unavailable
          else
            @pause.wait(backoff(round))
            const units = try_from(sku, round: round + 1, last: last)
              if error pass
            units

--- The units of `sku` on the shelf, in at most `max_tries` tries.
pub stock_of(sku: Text) -> Int
  ensures result >= 0
  uses @inventory: Inventory[units]
  uses @pause: Pause[wait]
  fails FetchError
=
  const units = try_from(sku, round: 1, last: max_tries)
    if error pass
  units

--- A stand-in for the service: down for the first `tries` tries, then up with 12 units.
pub handler down_for(tries: Int) for Inventory
  op units(sku, round) =
    if round <= tries
      fail Unavailable
    else
      12

--- A stand-in for the service: it refuses the request, however often it is sent.
pub handler refusing() for Inventory
  op units(sku, round) = fail Rejected

--- A pause that says how long it would wait.
pub handler told() for Pause
  uses @console: Console[print]
  op wait(delay) = @console.print("  wait {delay} ms")

--- A pause on the test's virtual clock.
pub handler virtual() for Pause
  op wait(delay) = elapse(delay)

--- What a stock report shows for `sku`.
pub report(sku: Text) -> Text
  uses @inventory: Inventory[units]
  uses @pause: Pause[wait]
=
  const found = attempt stock_of(sku)
  when found
    is Ok(units) -> "{sku}: {units} units"
    is Err(failure) -> "{sku}: gave up, {failure}"

--- The units of `sku`, or none when the service rejects the request, the tries give up, or
--- they take `budget` or longer.
pub stock_within(sku: Text, budget: Delay) -> Option[Int]
  requires budget >= 1 * millisecond
  uses @inventory: Inventory[units]
  uses @pause: Pause[wait]
=
  const found = attempt stock_of(sku) within budget
  when found
    is Ok(units) -> Some(units)
    is Err(failure) -> None

--- Four days of the stock report, each against another state of the service.
pub main() -> Unit
  uses @console: Console[print]
=
  const lamp = report("LAMP-01") with @inventory = down_for(tries: 0), @pause = told()
  @console.print(lamp)
  const desk = report("DESK-02") with @inventory = down_for(tries: 2), @pause = told()
  @console.print(desk)
  const rug = report("RUG-07") with @inventory = down_for(tries: 9), @pause = told()
  @console.print(rug)
  const chair = report("CHAIR-09") with @inventory = refusing(), @pause = told()
  @console.print(chair)

test "a service down twice answers on the third try"
  given @inventory = down_for(tries: 2)
  given @pause = virtual()
  do stock_of("DESK-02")
  expect result == 12

test "three failures wait 700 ms, so a budget of 701 ms is enough"
  given @inventory = down_for(tries: 3)
  given @pause = virtual()
  do stock_within("DESK-02", budget: 701 * millisecond)
  expect result == Some(12)

test "a budget of 700 ms is not"
  given @inventory = down_for(tries: 3)
  given @pause = virtual()
  do stock_within("DESK-02", budget: 700 * millisecond)
  expect result == None
```

`una run .` prints:

```text include="program/expected/output.txt"
LAMP-01: 12 units
  wait 100 ms
  wait 200 ms
DESK-02: 12 units
  wait 100 ms
  wait 200 ms
  wait 400 ms
RUG-07: gave up, Unavailable
CHAIR-09: gave up, Rejected
```

Three things to read in it:

- The stand-ins for the service are handlers written in Una: `down_for(tries: 2)` fails the first two tries and then answers. A handler keeps no state, so it learns which try it serves from the request, which carries the number of its try. A real client over the host's `Http` would change more than the handler; see Limits.
- `main` installs `told()`, a pause that prints the wait it stands for and takes no time, so the output is the same on every run. The tests install `virtual()`, which moves the test's virtual clock with `elapse` of `std.testing`, so a test of a 700 ms schedule takes no real time.
- `stock_within` puts a deadline on the whole retry with `attempt ... within`, and gives an `Option`: the units, or none when the service rejects the request, the retry gives up, or it runs out of time. The `Option` keeps no reason; `stock_of` is the function to call when the reason matters. Three failures wait 100, 200 and 400 ms: with a budget of 701 ms the fourth try answers in time; with 700 ms the retry has used its whole budget, and an answer at the deadline is late.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test stock "a service down twice answers on the third try" ... ok
test stock "three failures wait 700 ms, so a budget of 701 ms is enough" ... ok
test stock "a budget of 700 ms is not" ... ok

3 tests: 3 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| No wait is shorter than 100 ms or longer than 800 ms | proven | The two `ensures` of `backoff`, for every `round` from 1, with the recursive call assumed to keep them: the first wait is 100 ms, and each later one is twice the one before, capped by `min`. |
| `backoff` returns for every `round` from 1 | by construction | `round` goes down by one on each call and stops at 1. Una does not check that a recursion ends. |
| No try is made before the first or after the fourth, `max_tries` | proven | The `requires` of `try_from`, checked at each call: `stock_of` starts at 1 of `max_tries`, and the loop calls itself only while `round < last`. |
| The units reported are never negative | proven | The `ensures` of the operation `units`, which binds every handler, and of `try_from` and `stock_of`. |
| A public function that may wait, or call the service, says so in its header | proven | The `uses` clauses, checked against each body and each call. A private function's `uses` are inferred and count against its public callers. |
| Every variant of `FetchError` is either retried or not, by a decision in the loop | proven | The `when` over the failure must cover every variant; a new variant is refused until it has an arm. |
| A refused request is not tried again | by construction | The arm for `Rejected` fails at once; no tool states it as a claim. |
| A service down twice answers on the third try; a budget of 701 ms is enough for three failures and 700 ms is not | tested | Three tests, on the virtual clock, for the inputs they name. |
| The real network fails in the ways `FetchError` names, and a try after a wait often works | assumed | A fact about the service and the network. The page has no real client. |
| A handler over the host's `Http` can serve `Inventory` as it is declared | not checked | Over `Http`, responses and failures are `internal`; see Limits. |
| Many clients that back off do not all retry at the same moment | not checked | The schedule has no random part; see Limits. |

A schedule with no ceiling is refused. Here `backoff` keeps doubling and drops the cap:

```diff include="program..refused/1:src/stock.una"
--- a/src/stock.una
+++ b/src/stock.una
@@ -37,7 +37,7 @@
   if round == 1
     first_wait
   else
-    min(2 * backoff(round - 1), b: longest_wait)
+    2 * backoff(round - 1)
 
 --- The units of `sku`, from try `round` to try `last`, waiting after each failure that may pass.
 try_from(sku: Text, round: Int, last: Int) -> Int
```

`una check .` answers with [U5001](/docs/errors/U5001/) and the try that breaks it:

```text include="refused/1/expected/rendered.txt"
[U5001] Error: postcondition of `backoff` is refuted
    ╭─[ src/stock.una:40:5 ]
    │
 35 │   ensures result <= longest_wait
    │           ───────────┬──────────
    │                      ╰──────────── ensures clause
    │
 40 │     2 * backoff(round - 1)
    │     ───────────┬──────────
    │                ╰──────────── postcondition of `backoff` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `result <= longest_wait` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-16df14cbd7aa (postcondition) is refuted: result <= longest_wait
    │
    │ Note 2: counterexample: result = 802, round = 2
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

No run of this change gives 802 ms at round 2: it waits 200 ms there, and passes the cap first at round 5, with 1600 ms. The verifier does not run the recursion. It knows only the contract of the recursive call, `backoff(1) <= longest_wait`, so `2 * 401` is a value it must allow, and the promise is refuted.

A function that waits without saying so is refused too. Here `stock_of` loses the line that names the pause, while the loop it calls still waits:

```diff include="program..refused/2:src/stock.una"
--- a/src/stock.una
+++ b/src/stock.una
@@ -67,7 +67,6 @@
 pub stock_of(sku: Text) -> Int
   ensures result >= 0
   uses @inventory: Inventory[units]
-  uses @pause: Pause[wait]
   fails FetchError
 =
   const units = try_from(sku, round: 1, last: max_tries)
```

`una check .` answers with [U3001](/docs/errors/U3001/), at the call that needs the pause:

```text include="refused/2/expected/rendered.txt"
[U3001] Error: `try_from` needs `@pause: Pause[wait]`, which is not in scope here
    ╭─[ src/stock.una:72:17 ]
    │
 72 │   const units = try_from(sku, round: 1, last: max_tries)
    │                 ────────────────────┬───────────────────
    │                                     ╰───────────────────── `try_from` needs `@pause: Pause[wait]`, which is not in scope here
    │
    │ Help: repair 1 (widens authority: the function then holds this authority, and every caller must hold it too: check that the operation belongs to this function's job): declare `uses @pause: Pause[wait]` in the header; this is an authority change of the public header of `stock_of`, which every caller in every module must then hold; edit src/stock.una:70:3..70:3 to "uses @pause: Pause[wait]\n  "
    │
    │ Note: run `una explain U3001` for an explanation
────╯
```

## What it replaces elsewhere

Elsewhere a retry is often a library wrapper or an annotation around a call: a count of tries, a base wait, a factor and a ceiling, set in configuration, with a list of the exceptions to retry. The wait is a sleep of the thread, so a test either waits for real or replaces the clock through a hook the library offers. Which calls retry, and how long a caller may block, is learned from the configuration and the annotation, not from the function's type.

In Una the same parts are there in plain code. The list of failures to retry is a `when` over a declared kind, with one arm per variant, so a new variant of `FetchError` is a decision the loop must make. The sleep is an operation of a capability, so a public function that may block names it, and a test installs a pause on its virtual clock. The ceiling is a postcondition, proven for every try rather than read from a setting.

## Limits

- Over the host's `Http`, a response and every failure, a time-out included, are labeled `internal`. A real client's operation would return `internal` values, a failure decided by `internal` data cannot be passed on with `if error pass` or `if error fail` as a public failure, and printing what came back needs a policy. `Inventory` here is declared without labels, so a handler over `Http` cannot serve it as written. This page does not show that client.
- The schedule is fixed. Real clients add jitter, a random part of each wait, so that many clients do not retry together. Una has no ambient source of randomness: jitter would be one more capability, with a handler that gives fixed numbers in tests.
- A handler keeps no state, so the count of tries lives in the loop, and the stand-in service learns the try from the request. A service whose failures depend on its own history cannot be written as a handler; it needs a program that owns that history.
- Retrying is safe only when the request may be repeated. Reading a stock count may; charging a card may not, unless the service recognizes a repeat. See [Idempotent receiver](/patterns/distributed/idempotent-receiver/).
- The verifier proves the bounds of each wait and of the count of tries. It does not prove how long the whole retry takes on a real network: that depends on how long each try waits for an answer, which only a deadline such as `within` bounds.
