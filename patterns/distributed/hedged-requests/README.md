---
pattern: 1
title: Hedged requests
summary: A few requests are much slower than the rest; a second request to another replica, sent after a short delay, cuts that tail at a bounded extra cost.
editions: ["0.5"]
codes: [U5001]
---

# Hedged requests

A race of two tasks with `first of`, a hedge delay computed from the latencies seen so far, and a budget whose type keeps the hedges to a tenth of the requests.

## The problem

A shop's product page asks a catalog service for each product's price. The catalog runs on two replicas that hold the same prices. Nearly every answer comes in 10 to 40 ms, but now and then a replica stalls, on a pause of its runtime, a busy disk or a lost packet, and an answer takes half a second, or never comes. A page that waits for its slowest price is as slow as that stall. Asking both replicas every time would cut the tail, and double the load. The usual way between the two: ask one replica, and if it has not answered by the time almost every answer has come, ask the other too, and take whichever answers first. Someone reading the code should be able to tell how long the client waits before the second request, and how much extra load the second requests can add.

## How it works

A hedged request asks one replica, and if no answer has come after a short delay, asks a second replica the same thing and takes whichever answers first. The delay is set near a high percentile of the usual latencies, so only the slowest few requests send a second copy. It cuts the tail of the latencies, the rare stalls, for a small extra load that a budget keeps bounded. Reach for it on reads served by several replicas that hold the same data, when the slowest answers set the pace of a page. A request that changes something may be applied twice when it is hedged, so it needs a receiver that recognizes a repeat ([Idempotent receiver](/patterns/distributed/idempotent-receiver/)), and a service that is slow because it is overloaded only gets slower from more requests.

A lookup of this entry hedges only when the budget has room for one more hedge, and then races the two replicas with `first of`:

```mermaid
sequenceDiagram
    accTitle: A lookup with room in the budget asks the primary at once and the backup after the hedge delay of 44 ms, taking the first price, while a lookup without room asks only the primary
    participant L as lookup
    participant P as Primary replica
    participant B as Backup replica
    Note over L: hedge delay, the 95th percentile of 20 recent latencies, kept from 1 to 150 ms, here 44 ms
    alt the budget has room, at most 1 hedge per 10 requests
        par first of
            L->>P: price(sku) within 300 ms
            P-->>L: a price, or a failure that leaves the race to the backup
        and
            Note over L: the hedge task waits 44 ms
            L->>B: price(sku) within 256 ms, the 300 ms deadline minus 44 ms
            B-->>L: a price, or a failure
        end
        Note over L,B: the first price wins and the other task is canceled
    else no room
        L->>P: price(sku) within 300 ms
        P-->>L: a price, or a failure
    end
    Note over L: the request is counted, the hedge too when one was armed, and a failure becomes None
```

The budget counts a hedge when it is armed, even when the primary answers before the delay and the backup is never asked; many clients count only the hedges they send.

## Una's form

The race is `first of`: two branches run as tasks, the first to return wins, and the other is canceled ([Concurrency](/learn/concurrency/)). The two replicas are the variants of a kind, `Primary` and `Backup`, so a request cannot name a third. A branch that fails leaves the race to the other one, so a replica that is down costs nothing but its own try. The second branch waits before it asks:

```una include="program/src/prices.una#hedged"
--- The price of `sku` from the replica that answers first: the primary, asked at once, or
--- the backup, asked `delay` later. A replica that fails leaves the race to the other.
pub hedged(sku: Text, delay: Delay) -> Int
  requires delay <= latest_hedge
  uses @catalog: Catalog[price]
  uses @pause: Pause[wait]
  fails LookupError
=
  first of
    ask(Primary, sku: sku, limit: deadline)
      if error pass
    hedge(sku, delay: delay)
      if error pass
```

Each request has a deadline, with `within`, as on the page [Timeout](/patterns/distributed/timeout/). The hedge asks the backup for what is left of it, `deadline - delay`, and its `requires` keeps the delay at most half the deadline, so the verifier proves that the backup always gets at least 150 ms, and that no `within` is given less than 1 ms.

The delay is not a number someone picked. It is the 95th percentile of the primary's recent latencies, by the nearest-rank method of [Bridge](/patterns/design/bridge/), kept between 1 ms and half the deadline. Its contract states both bounds, and the verifier proves them for any list of latencies:

```una include="program/src/prices.una#hedge_after"
--- The wait before a hedge: the 95th percentile of the recent latencies, in ms, by nearest
--- rank, kept from 1 ms to the latest hedge. With no latencies yet, the latest hedge.
pub hedge_after(recent: List[Int]) -> Delay
  ensures result >= 1 * millisecond
  ensures result <= latest_hedge
=
  const sorted = recent.sort()
  const rank = (hedge_percentile * sorted.len + 99) / 100
  when sorted.at(index: rank - 1)
    is None -> latest_hedge
    is Some(slow) -> min(max(slow * millisecond, b: 1 * millisecond), b: latest_hedge)
```

The extra load is bounded by a type. A `Spend` counts the requests and the hedges armed, and its refinement says there is at most one hedge for every ten requests ([Kinds](/learn/kinds/), [Contracts](/learn/contracts/)):

```una include="program/src/prices.una#Spend"
--- A tally within the budget: at most one hedge for every ten requests. A refinement multiplies
--- by a literal only, so the 10 is written here; `lookup` checks against `requests_per_hedge`.
pub kind Spend = Tally where 10 * it.hedges <= it.requests
```

The refinement language multiplies only by a literal, so the 10 is written in the refinement itself. `lookup` takes the tally as an `edit` parameter ([Memory](/learn/memory/)), arms a hedge only when one more fits by the named constant `requests_per_hedge`, and counts the request either way. The verifier checks the new tally against the refinement on both paths, so a constant that allowed more hedges than the type would be refused:

```una include="program/src/prices.una#lookup"
--- The price of `sku`, or `None`. The request is hedged when the budget has room for one
--- more hedge, and counted either way.
pub lookup(sku: Text, delay: Delay, edit spend: Spend) -> Option[Int]
  requires delay <= latest_hedge
  ensures spend.requests == old(spend).requests + 1
  ensures spend.hedges <= old(spend).hedges + 1
  uses @catalog: Catalog[price]
  uses @pause: Pause[wait]
=
  const room = requests_per_hedge * (spend.hedges + 1) <= spend.requests + 1
  const found = if room
    attempt hedged(sku, delay: delay)
  else
    attempt ask(Primary, sku: sku, limit: deadline)
  spend = Tally(requests: spend.requests + 1,
    hedges: if room then spend.hedges + 1 else spend.hedges
  )
  when found
    is Ok(cents) -> Some(cents)
    is Err(failure) -> None
```

What makes the form Una's own is that the three numbers of the policy are each tied to something checked. The delay has proven bounds, the budget is a type that no path can leave, and the waiting and the calls to the replicas are capabilities named in every public header that may use them ([Capabilities](/learn/capabilities/)).

## The program

```una title="program/src/prices.una" verified="check, run, test" include="program/src/prices.una"
module prices

import std.testing (elapse)
import std.time (Millisecond, millisecond)

--- How a lookup can fail: the replica said no, or did not answer in time.
pub kind LookupError = Unavailable | TimedOut

--- A wait, in milliseconds, of at least zero.
pub kind Delay = Int of Millisecond where it >= 0

--- How long a page waits for a price, from its first request.
const deadline: Delay = 300 * millisecond

--- The latest a hedge is sent: half the deadline, so the backup has at least as long to
--- answer as the primary had.
const latest_hedge: Delay = deadline / 2

--- A request is hedged once it is slower than this percentile of the recent answers.
const hedge_percentile: Nat = 95

--- At most one hedge for this many requests: the extra load on the replicas stays a tenth.
const requests_per_hedge: Nat = 10

--- The two replicas: the one asked first, and the one a hedge asks.
pub kind Replica = Primary | Backup

--- The catalog service, on two replicas that hold the same prices.
pub capability Catalog
  op price(replica: Replica, sku: Text) -> Int
    ensures result >= 1
    fails LookupError

--- Waiting before a hedge is sent.
pub capability Pause
  op wait(delay: Delay) -> Unit

--- The requests sent so far, and the hedges armed among them.
pub kind Tally
  requests: Nat
  hedges: Nat

--- A tally within the budget: at most one hedge for every ten requests. A refinement multiplies
--- by a literal only, so the 10 is written here; `lookup` checks against `requests_per_hedge`.
pub kind Spend = Tally where 10 * it.hedges <= it.requests

--- The wait before a hedge: the 95th percentile of the recent latencies, in ms, by nearest
--- rank, kept from 1 ms to the latest hedge. With no latencies yet, the latest hedge.
pub hedge_after(recent: List[Int]) -> Delay
  ensures result >= 1 * millisecond
  ensures result <= latest_hedge
=
  const sorted = recent.sort()
  const rank = (hedge_percentile * sorted.len + 99) / 100
  when sorted.at(index: rank - 1)
    is None -> latest_hedge
    is Some(slow) -> min(max(slow * millisecond, b: 1 * millisecond), b: latest_hedge)

--- Asks one replica, and waits for it at most `limit`.
ask(replica: Replica, sku: Text, limit: Delay) -> Int
  requires limit >= 1 * millisecond
  uses @catalog: Catalog[price]
  fails LookupError
=
  const cents = @catalog.price(replica, sku: sku) within limit
    if error pass
  cents

--- The hedge: waits `delay`, then asks the backup for the rest of the deadline.
hedge(sku: Text, delay: Delay) -> Int
  requires delay <= latest_hedge
  uses @catalog: Catalog[price]
  uses @pause: Pause[wait]
  fails LookupError
=
  @pause.wait(delay)
  const cents = ask(Backup, sku: sku, limit: deadline - delay)
    if error pass
  cents

--- The price of `sku` from the replica that answers first: the primary, asked at once, or
--- the backup, asked `delay` later. A replica that fails leaves the race to the other.
pub hedged(sku: Text, delay: Delay) -> Int
  requires delay <= latest_hedge
  uses @catalog: Catalog[price]
  uses @pause: Pause[wait]
  fails LookupError
=
  first of
    ask(Primary, sku: sku, limit: deadline)
      if error pass
    hedge(sku, delay: delay)
      if error pass

--- The price of `sku`, or `None`. The request is hedged when the budget has room for one
--- more hedge, and counted either way.
pub lookup(sku: Text, delay: Delay, edit spend: Spend) -> Option[Int]
  requires delay <= latest_hedge
  ensures spend.requests == old(spend).requests + 1
  ensures spend.hedges <= old(spend).hedges + 1
  uses @catalog: Catalog[price]
  uses @pause: Pause[wait]
=
  const room = requests_per_hedge * (spend.hedges + 1) <= spend.requests + 1
  const found = if room
    attempt hedged(sku, delay: delay)
  else
    attempt ask(Primary, sku: sku, limit: deadline)
  spend = Tally(requests: spend.requests + 1,
    hedges: if room then spend.hedges + 1 else spend.hedges
  )
  when found
    is Ok(cents) -> Some(cents)
    is Err(failure) -> None

--- Looks up `sku` `count` times from an empty tally, and gives the hedges armed.
pub hedges_over(sku: Text, count: Int, delay: Delay) -> Int
  requires delay <= latest_hedge
  uses @catalog: Catalog[price]
  uses @pause: Pause[wait]
=
  var spend: Spend = Tally(requests: 0, hedges: 0)
  for step in 1..count
    const found = lookup(sku, delay: delay, edit spend)
    unit
  spend.hedges

--- The primary's latencies of its last 20 answers, in ms.
pub recent() -> List[Int] = [14, 22, 17, 31, 19, 12, 25, 16, 44, 18, 21, 15, 13, 27, 20, 610, 18,
  23, 16, 41
]

--- The products a page shows, in the order it asks for their prices.
pub page() -> List[Text] = ["LAMP-01", "DESK-02", "CUP-03", "RUG-04", "MAT-05", "VASE-06",
  "BOWL-07", "SOFA-08", "SHELF-09", "CLOCK-10"
]

--- A stand-in for the two replicas: every price is `cents`, and the primary is down for the
--- skus in `down`. Prints what the page does not see.
pub handler replicas(cents: Int, down: List[Text]) for Catalog
  uses @console: Console[print]
  op price(replica, sku) =
    if replica == Primary and down.contains(item: sku)
      @console.print("  {replica} is down")
      fail Unavailable
    else if cents >= 1
      @console.print("  {replica} answers")
      cents
    else
      fail Unavailable

--- A pause that says when the hedge is sent.
pub handler told() for Pause
  uses @console: Console[print]
  op wait(delay) = @console.print("  hedge sent after {delay} ms")

--- A stand-in for the replicas on the test's virtual clock: the primary takes `slow` to
--- answer, the backup `fast`.
pub handler timed(slow: Delay, fast: Delay) for Catalog
  op price(replica, sku) =
    elapse(if replica == Primary then slow else fast)
    1200

--- A pause on the test's virtual clock.
pub handler virtual() for Pause
  op wait(delay) = elapse(delay)

--- Prices a page of ten products while the primary is down for two of them.
pub main() -> Unit
  uses @console: Console[print]
=
  const delay = hedge_after(recent())
  @console.print("hedge after {delay} ms")
  var spend: Spend = Tally(requests: 0, hedges: 0)
  for sku in page()
    const found = lookup(sku, delay: delay, edit spend) with @catalog = replicas(cents: 1200,
      down: ["CUP-03", "CLOCK-10"]
    ), @pause = told()
    const shown = when found
      is Some(cents) -> "{cents} cents"
      is None -> "no price"
    @console.print("{sku}: {shown}")
  @console.print("{spend.requests} requests, {spend.hedges} hedge armed")

test "the hedge waits for the 95th percentile, not for the slowest answer"
  do hedge_after(recent())
  expect result == 44 * millisecond

test "with no latencies yet, the hedge waits as long as it may"
  do hedge_after([])
  expect result == 150 * millisecond

test "a primary that answers within the deadline is taken, and no hedge is sent"
  given @catalog = timed(slow: 30 * millisecond, fast: 20 * millisecond)
  given @pause = virtual()
  do hedged("LAMP-01", delay: 44 * millisecond)
  expect result == 1200
  expect not performed @pause.wait

test "a primary past the deadline loses to the hedge"
  given @catalog = timed(slow: 900 * millisecond, fast: 20 * millisecond)
  given @pause = virtual()
  do hedged("LAMP-01", delay: 44 * millisecond)
  expect result == 1200
  expect performed @pause.wait

test "when both replicas are late, the lookup times out"
  given @catalog = timed(slow: 900 * millisecond, fast: 900 * millisecond)
  given @pause = virtual()
  do hedged("LAMP-01", delay: 44 * millisecond)
  expect fails TimedOut

test "twenty requests arm two hedges"
  given @catalog = timed(slow: 30 * millisecond, fast: 20 * millisecond)
  given @pause = virtual()
  do hedges_over("LAMP-01", count: 20, delay: 44 * millisecond)
  expect result == 2
```

`una run .` prints:

```text include="program/expected/output.txt"
hedge after 44 ms
  Primary answers
LAMP-01: 1200 cents
  Primary answers
DESK-02: 1200 cents
  Primary is down
CUP-03: no price
  Primary answers
RUG-04: 1200 cents
  Primary answers
MAT-05: 1200 cents
  Primary answers
VASE-06: 1200 cents
  Primary answers
BOWL-07: 1200 cents
  Primary answers
SOFA-08: 1200 cents
  Primary answers
SHELF-09: 1200 cents
  Primary is down
  hedge sent after 44 ms
  Backup answers
CLOCK-10: 1200 cents
10 requests, 1 hedge armed
```

Three things to read in it:

- The delay is 44 ms. Of the 20 latencies, 19 are at most 44 ms; the one of 610 ms is the tail the hedge is for, and the percentile does not move with it.
- The primary is down for `CUP-03` and for `CLOCK-10`. The third request has no hedge, since the budget has room for one in ten requests and none is earned yet, so the page shows no price. The tenth request earns one: the hedge is sent, the backup answers, and the page has its price.
- The stand-ins for the replicas and for the pause are handlers written in Una, which print what the page does not see: which replica answers, by the name of its variant. `una run .` runs the branches of `first of` one after another, in order, so the output is the same on every run. The tests install `timed` and `virtual()`, which move the test's virtual clock with `elapse` ([Testing](/learn/testing/)).

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test prices "the hedge waits for the 95th percentile, not for the slowest answer" ... ok
test prices "with no latencies yet, the hedge waits as long as it may" ... ok
test prices "a primary that answers within the deadline is taken, and no hedge is sent" ... ok
test prices "a primary past the deadline loses to the hedge" ... ok
test prices "when both replicas are late, the lookup times out" ... ok
test prices "twenty requests arm two hedges" ... ok

6 tests: 6 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| The hedge delay is at least 1 ms and at most half the deadline, for any latencies | proven | The two `ensures` of `hedge_after`. |
| The backup has at least half the deadline to answer, and no `within` gets less than 1 ms | proven | The `requires` of `hedge` and `ask`, checked at each call. |
| At most one hedge is armed for every ten requests | proven | The refinement of `Spend`, checked on both paths of `lookup` and kept by every `var` of that type. |
| Each lookup counts one request, and at most one hedge | proven | The `ensures` of `lookup`. |
| A function that may wait, or ask a replica, says so in its header | proven | The `uses` clauses, checked against each body and each call. |
| The first answer is taken and the other branch is canceled | by construction | What `first of` does at run time ([Concurrency](/learn/concurrency/)); no obligation states it. |
| The delay of a window of 20 latencies is its 95th percentile; with none it is half the deadline; a primary that answers within the deadline sends no hedge; a primary past the deadline loses to the hedge; two late replicas time out; twenty requests arm two hedges | tested | Six tests, on the virtual clock, for the inputs they name. The branches of `first of` run in order there, so the third holds for any primary within the deadline, not only for one faster than the delay. |
| The two replicas give the same answer to the same request | assumed | A fact about the catalog. Taking the first answer is right only when either answer is. |
| A hedge sent after the 95th percentile cuts the tail of real latencies | assumed | A fact about the service: it holds when the slow answers are rare and the replicas do not stall together. |
| Under the real clock the faster replica wins | not checked | The tests run the race in the order of its branches; see Limits. |

A client that hedges every request is refused. Here the room in the budget is no longer checked:

```diff include="program..refused/1:src/prices.una"
--- a/src/prices.una
+++ b/src/prices.una
@@ -101,7 +101,7 @@
   uses @catalog: Catalog[price]
   uses @pause: Pause[wait]
 =
-  const room = requests_per_hedge * (spend.hedges + 1) <= spend.requests + 1
+  const room = true
   const found = if room
     attempt hedged(sku, delay: delay)
   else
```

`una check .` answers with [U5001](/docs/errors/U5001/) and the tally that breaks it: one request and one hedge, which is ten times the budget.

```text include="refused/1/expected/rendered.txt"
[U5001] Error: refinement `10 * Tally(requests: spend.requests + 1, hedges: if room then spend.hedges + 1 else spend.hedges).hedges <= Tally(requests: spend.requests + 1, hedges: if room then spend.hedges + 1 else spend.hedges).requests` is refuted
     ╭─[ src/prices.una:109:11 ]
     │
  45 │     pub kind Spend = Tally where 10 * it.hedges <= it.requests
     │                                  ──────────────┬──────────────
     │                                                ╰──────────────── where clause
     │
 109 │ ╭─▶   spend = Tally(requests: spend.requests + 1,
     ┆ ┆
 111 │ ├─▶   )
     │ │
     │ ╰───────── refinement `10 * Tally(requests: spend.requests + 1, hedges: if room then spend.hedges + 1 else spend.hedges).hedges <= Tally(requests: spend.requests + 1, hedges: if room then spend.hedges + 1 else spend.hedges).requests` is refuted
     │
     │     Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `10 * Tally(requests: spend.requests + 1, hedges: if room then spend.hedges + 1 else spend.hedges).hedges <= Tally(requests: spend.requests + 1, hedges: if room then spend.hedges + 1 else spend.hedges).requests` does not hold
     │
     │     Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, 10 * Tally(requests: spend.requests + 1, hedges: if room then spend.hedges + 1 else spend.hedges).hedges <= Tally(requests: spend.requests + 1, hedges: if room then spend.hedges + 1 else spend.hedges).requests) else fail <Variant>`
     │
     │     Note 1: obligation ob-fe82de6590d7 (refinement) is refuted: 10 * Tally(requests: spend.requests + 1, hedges: if room then spend.hedges + 1 else spend.hedges).hedges <= Tally(requests: spend.requests + 1, hedges: if room then spend.hedges + 1 else spend.hedges).requests
     │
     │     Note 2: counterexample: delay = 0, found = Ok, found.value = 0, room = true, spend = Tally#0, spend (assigned) = Tally#1, spend.hedges = 1, spend.requests = 1
     │
     │     Note 3: run `una explain U5001` for an explanation
─────╯
```

A delay without its ceiling is refused too. Here `hedge_after` keeps the floor and drops the cap:

```diff include="program..refused/2:src/prices.una"
--- a/src/prices.una
+++ b/src/prices.una
@@ -54,7 +54,7 @@
   const rank = (hedge_percentile * sorted.len + 99) / 100
   when sorted.at(index: rank - 1)
     is None -> latest_hedge
-    is Some(slow) -> min(max(slow * millisecond, b: 1 * millisecond), b: latest_hedge)
+    is Some(slow) -> max(slow * millisecond, b: 1 * millisecond)
 
 --- Asks one replica, and waits for it at most `limit`.
 ask(replica: Replica, sku: Text, limit: Delay) -> Int
```

`una check .` answers with [U5001](/docs/errors/U5001/): a recent latency above 150 ms gives a delay past half the deadline, and the backup would have less time than the contract promises.

```text include="refused/2/expected/rendered.txt"
[U5001] Error: postcondition of `hedge_after` is refuted
    ╭─[ src/prices.una:57:22 ]
    │
 51 │   ensures result <= latest_hedge
    │           ───────────┬──────────
    │                      ╰──────────── ensures clause
    │
 57 │     is Some(slow) -> max(slow * millisecond, b: 1 * millisecond)
    │                      ─────────────────────┬─────────────────────
    │                                           ╰─────────────────────── postcondition of `hedge_after` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `result <= latest_hedge` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-b0297ac09d1e (postcondition) is refuted: result <= latest_hedge
    │
    │ Note 2: counterexample: recent = List#0, recent.len = 1, result = 151, sorted.len = 1
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

Elsewhere a hedged request is usually an option of an RPC library or a service mesh: a hedging delay, a number of extra attempts, and a throttle that turns hedging off when too many attempts fail. The delay is often a fixed number in a configuration file, tuned by hand when the latencies move. The race itself is a set of futures or callbacks, with a cancellation that the library sends to the losers.

In Una the race is a construct of the language, the delay is a function of the latencies with proven bounds, and the budget is a type, so a change that lets hedges grow with the requests is refused before it runs. The policy is in the code a reviewer reads, not in a setting beside it.

## Limits

- The interpreter, and an executable under `--virtual-time`, run the branches of `first of` one after another, in their order, and the first that returns wins. So the tests show a hedge only when the primary fails or passes its deadline. Under the real clock the faster replica wins, and a primary slower than the delay loses to a faster backup. The answer is the same either way, since the replicas agree; which replica answered is not.
- A hedge is counted when it is armed, not when it is sent. If the primary answers before the delay, the hedge branch is canceled and sends nothing, but the budget has spent it. The bound on the extra load is therefore safe, and stricter than it needs to be.
- The pause is a capability, as in [Retry with backoff](/patterns/distributed/retry-with-backoff/). A canceled branch stops at its next check point, and an operation in progress completes first, so a pause written as Una code runs to its end even when the primary has already won. Only the operations of `Http` are cut while they wait.
- The latencies are given, not measured. A real client would read `Clock.now` around each answer and keep a window of the last ones; over the host's clock, a reading is labeled with the timing of the code before it.
- Over the host's `Http`, a response and every failure are labeled `internal`, and the race's value carries the timing label of its branches. The page shows no such client; see [Timeout](/patterns/distributed/timeout/).
- Hedging suits requests that may be sent twice, such as reads. A request that changes something needs a receiver that recognizes a repeat; see [Idempotent receiver](/patterns/distributed/idempotent-receiver/). To ask every replica and use every answer, see [Scatter-gather](/patterns/distributed/scatter-gather/).
