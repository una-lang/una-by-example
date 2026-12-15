---
pattern: 1
title: Rate limiter
summary: A remote service allows only a few calls per second, and a client must hold back the rest instead of being cut off.
editions: ["0.5"]
codes: [U4003, U5001]
---

# Rate limiter

A token bucket that the sending loop owns as a value, with a refinement type that keeps its count from 0 to its burst on every path, beside the limiter of Una's standard library, which the runtime keeps for you.

## The problem

A shop sends notices to its customers through a remote notification service. The service allows a burst of three calls, then one call every half second, and answers anything faster with an error, or blocks the shop's key for a while. In the morning the shop has five notices ready at once. It wants to send what the service allows and hold back the rest, rather than make a call the service would refuse. The count of calls left must never go below zero, or above the burst, whatever the times at which notices arrive.

## How it works

A token bucket limits how fast a client calls a service. The bucket holds up to a set number of tokens, the burst, and gains one token back for each period that passes. A call takes a token and goes out, and a call that finds the bucket empty is held back. The client stays inside the service's allowance on its own, instead of learning it from errors or a blocked key. Reach for it when the limit is known and one sender owns the calls; when the limit is the capacity of a consumer inside the system, slowing the producer down from the consumer's side fits better ([Backpressure](/patterns/distributed/backpressure/)).

The sending loop of this entry starts with a full bucket of 3 at 0 ms, and takes each notice in order of time:

```mermaid
flowchart TD
    accTitle: For each notice, the loop holds it back if it is older than the bucket's count, otherwise refills one token per whole 500 ms up to 3, and sends the notice with a token if one is left or holds it back
    B[a full bucket, 3 tokens, counted at 0 ms] --> N[next notice, ready at its time]
    N --> O{time before the bucket's count}
    O -->|yes| H[held back, not sent]
    O -->|no| R[add one token per whole 500 ms since the count, at most 3]
    R --> T{at least 1 token}
    T -->|yes| S[take a token, notify the customer]
    T -->|no| H
    S --> N
    H --> N
    N -->|no notice left| E[the count of notices sent]
```

A notice held back here is dropped, so customer-4 and customer-5 are never sent, where a real sender keeps a held notice in a queue and sends it once a token comes back.

## Una's form

The bucket is a kind of its own, and its count of tokens has a refinement type: a value from 0 to `burst`, 3 ([Kinds](/learn/kinds/), [Contracts](/learn/contracts/)). The burst and the period are module constants, so the refinement, the refill and the tests read the same numbers. Every place that builds a bucket is an obligation that the count is in range:

```una include="program/src/notices.una#burst..Bucket"
--- The most calls the bucket lets through at once.
const burst: Int = 3

--- The time after which one token comes back.
const period: Delay = 500 * millisecond

--- What the bucket holds: from none to `burst`.
pub kind Tokens = Int where it >= 0 and it <= burst

--- A token bucket: the tokens left, and the time up to which refills are counted.
--- One token comes back every `period`, up to `burst`.
pub kind Bucket
  tokens: Tokens
  counted: Moment
```

A handler in Una keeps no state between calls, so the bucket cannot hide inside the client of the service ([Capabilities](/learn/capabilities/)). The loop that sends owns it, a `var`, and passes it with `edit` to the function that takes a token ([Memory](/learn/memory/)). The time is a value too: a `Moment`, and the period a `Delay`, the module's own kinds, each an `Int of Millisecond` of at least zero; only the unit, `Millisecond`, comes from `std.time` ([Loops](/learn/loops/#a-time-limit-for-each-turn-for-ever-within)):

```una include="program/src/notices.una#admit"
--- Takes a token at time `now`, if one is left. Holds back the call otherwise.
pub admit(now: Moment, edit bucket: Bucket) -> Bool
  requires now >= bucket.counted
  ensures bucket.counted <= now
  ensures result implies bucket.tokens < burst
=
  const ready = refill(bucket, now: now)
  if ready.tokens >= 1
    bucket = Bucket(tokens: ready.tokens - 1, counted: ready.counted)
    true
  else
    bucket = ready
    false
```

What makes the form Una's own is that the bucket's rules are types and contracts, held on every path: no subtraction can take the count below zero, no refill can push it past the burst, and the verifier finds the path that would.

Una also has a limiter of its own, `limiter` in the standard module `std.limit`, which the program uses beside its bucket. The runtime keeps its bucket, so there is no Una source to verify, and it is a handler of the capability `Limit`, installed with `with` or a test's `given` like any other ([Capabilities](/learn/capabilities/)). `limiter(at_most: burst, per: burst * period, waiting: 10)` holds a burst of 3 and gives one token back every 500 ms, the service's allowance again. A call of `@limit.acquire()` takes a token at once when one is left and no call is waiting. Otherwise it waits in the limiter's queue, first come first served, on the run's clock. When `waiting` calls already wait, it fails at once with `RateLimited`, the one variant of `Limited`. With `waiting: 0`, a call that finds no token fails at once.

Whether a call got a token depends on timing: how fast the code before it ran, and what other tasks sharing the limiter did. So Una labels that outcome `internal`, an information-flow label ([Information flow](/learn/information-flow/)). Code that branches on it runs under an `internal` condition, and may only perform operations that accept `internal`. That is why the service has a second capability here, whose operation says so, and why the count that comes back is an `internal Int`:

```una include="program/src/notices.una#Notifier..send_limited"
--- The same service, for a sender that the runtime's limiter holds back. Whether a call goes
--- out depends on timing, which is `internal` data, so the operation accepts `internal`.
pub capability Notifier
  op notify(customer: Text) -> Unit
    accepts internal

--- A stand-in for the service that does nothing.
pub handler silent() for Notifier
  op notify(customer) = unit

--- Sends each notice once `@limit` gives a token, and gives how many went out. A notice that
--- finds the limiter's queue full is held back. The count depends on timing, so it is `internal`.
pub send_limited(notices: List[Notice]) -> internal Int
  uses @notifier: Notifier[notify]
  uses @limit: Limit[acquire]
=
  var sent: internal Int = 0
  for notice in notices
    const turn = attempt @limit.acquire()
    when turn
      is Ok(value) ->
        @notifier.notify(notice.customer)
        sent = sent + 1
      is Err(reason) -> unit
  sent
```

The console accepts only `public` data, so neither the count nor a stand-in that prints each call can reach it: the first is refused where `main` would print it, the second in the handler, as the third refused change below shows. A program that uses `std.limit` learns how many calls went out through operations that accept `internal`, not through its console. `RateLimited` is a value the program must handle, not an exception that ends it: `attempt` turns it into a `Result`, and the `when` holds the notice back.

## The program

```una title="program/src/notices.una" verified="check, run, test" include="program/src/notices.una"
module notices

import std.limit (Limit, limiter)
import std.time (Millisecond, millisecond)

--- A time, in milliseconds from the start of the run.
pub kind Moment = Int of Millisecond where it >= 0

--- A length of time, in milliseconds, of at least zero.
pub kind Delay = Int of Millisecond where it >= 0

--- The most calls the bucket lets through at once.
const burst: Int = 3

--- The time after which one token comes back.
const period: Delay = 500 * millisecond

--- What the bucket holds: from none to `burst`.
pub kind Tokens = Int where it >= 0 and it <= burst

--- A token bucket: the tokens left, and the time up to which refills are counted.
--- One token comes back every `period`, up to `burst`.
pub kind Bucket
  tokens: Tokens
  counted: Moment

--- A full bucket at time `now`.
pub full(now: Moment) -> Bucket = Bucket(tokens: burst, counted: now)

--- The bucket at time `now`, with the tokens earned since it was last counted.
refill(bucket: Bucket, now: Moment) -> Bucket
  requires now >= bucket.counted
  ensures result.counted <= now
  ensures result.tokens >= bucket.tokens
=
  const earned = (now - bucket.counted) / period
  const tokens = min(bucket.tokens + earned, b: burst)
  Bucket(tokens: tokens, counted: bucket.counted + earned * period)

--- Takes a token at time `now`, if one is left. Holds back the call otherwise.
pub admit(now: Moment, edit bucket: Bucket) -> Bool
  requires now >= bucket.counted
  ensures bucket.counted <= now
  ensures result implies bucket.tokens < burst
=
  const ready = refill(bucket, now: now)
  if ready.tokens >= 1
    bucket = Bucket(tokens: ready.tokens - 1, counted: ready.counted)
    true
  else
    bucket = ready
    false

--- The remote notification service, which allows a few calls per second.
pub capability Api
  op notify(customer: Text) -> Unit

--- A notice to send, and the time it is ready.
pub kind Notice
  customer: Text
  at: Moment

--- Sends the notices, each only with a token, and gives how many went out. They come in
--- order of time; one older than the bucket's count is held back too.
pub send_all(notices: List[Notice]) -> Int
  uses @api: Api[notify]
=
  var bucket = full(0)
  var sent = 0
  for notice in notices
    if notice.at >= bucket.counted
      const admitted = admit(notice.at, edit bucket)
      if admitted
        @api.notify(notice.customer)
        sent = sent + 1
  sent

--- A burst of five notices at once, then two later ones.
pub morning() -> List[Notice] = [Notice(customer: "customer-1", at: 0 * millisecond),
  Notice(customer: "customer-2", at: 0 * millisecond),
  Notice(customer: "customer-3", at: 10 * millisecond),
  Notice(customer: "customer-4", at: 20 * millisecond),
  Notice(customer: "customer-5", at: 30 * millisecond),
  Notice(customer: "customer-6", at: 600 * millisecond),
  Notice(customer: "customer-7", at: 1700 * millisecond)
]

--- A stand-in for the service that prints each call.
pub handler printing() for Api
  uses @console: Console[print]
  op notify(customer) = @console.print("notify {customer}")

--- A stand-in for the service that does nothing.
pub handler quiet() for Api
  op notify(customer) = unit

--- The same service, for a sender that the runtime's limiter holds back. Whether a call goes
--- out depends on timing, which is `internal` data, so the operation accepts `internal`.
pub capability Notifier
  op notify(customer: Text) -> Unit
    accepts internal

--- A stand-in for the service that does nothing.
pub handler silent() for Notifier
  op notify(customer) = unit

--- Sends each notice once `@limit` gives a token, and gives how many went out. A notice that
--- finds the limiter's queue full is held back. The count depends on timing, so it is `internal`.
pub send_limited(notices: List[Notice]) -> internal Int
  uses @notifier: Notifier[notify]
  uses @limit: Limit[acquire]
=
  var sent: internal Int = 0
  for notice in notices
    const turn = attempt @limit.acquire()
    when turn
      is Ok(value) ->
        @notifier.notify(notice.customer)
        sent = sent + 1
      is Err(reason) -> unit
  sent

--- Sends the morning's notices, and says how many went out.
pub main() -> Unit
  uses @console: Console[print]
=
  const notices = morning()
  const sent = send_all(notices) with @api = printing()
  @console.print("{sent} of {notices.len} sent")

test "a burst passes 3, and refills let more through later"
  given @api = quiet()
  do send_all(morning())
  expect result == 5

test "notices one period apart all pass"
  given @api = quiet()
  do send_all([Notice(customer: "customer-1", at: 0 * millisecond),
      Notice(customer: "customer-2", at: period), Notice(customer: "customer-3", at: 2 * period),
      Notice(customer: "customer-4", at: 3 * period)
    ])
  expect result == 4

test "with a queue, the limiter makes every notice wait its turn"
  given @notifier = silent()
  given @limit = limiter(at_most: burst, per: burst * period, waiting: 10)
  do send_limited(morning())
  expect result == 7

test "with no queue, a notice that finds no token is held back"
  given @notifier = silent()
  given @limit = limiter(at_most: burst, per: burst * period, waiting: 0)
  do send_limited(morning())
  expect result == 3
```

`una run .` prints:

```text include="program/expected/output.txt"
notify customer-1
notify customer-2
notify customer-3
notify customer-6
notify customer-7
5 of 7 sent
```

Four things to read in it:

- Five notices are ready between 0 and 30 ms. The first three go out, the burst; customer-4 and customer-5 are held back. At 600 ms one token has come back, and customer-6's notice goes. By 1700 ms two more have come back, and customer-7's goes.
- The times are values from a fixed schedule, so the run is the same every time. A real sender would read them from the `Clock` capability.
- The service is a capability whose stand-ins are handlers written in Una. The real service, and whether its allowance is the one written here, are assumed.
- `main` sends through the hand-written bucket only, because the outcome of the limiter cannot be printed. Its two tests show it: with a queue, every notice waits for its token and all 7 go out; with `waiting: 0`, the burst of 3 goes out and the other 4 find no token and are held back. A test runs on a virtual clock, so the waits take no real time.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test notices "a burst passes 3, and refills let more through later" ... ok
test notices "notices one period apart all pass" ... ok
test notices "with a queue, the limiter makes every notice wait its turn" ... ok
test notices "with no queue, a notice that finds no token is held back" ... ok

4 tests: 4 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| The count of tokens stays from 0 to `burst` | proven | The refinement of `Tokens`, an obligation at each `Bucket(...)`, in `refill` and in `admit`. |
| A refill never takes tokens away, and never counts time that has not passed | proven | The two `ensures` of `refill`. |
| Admitting a call never takes the count below zero, and an admitted call leaves the bucket short of full | proven | The refinement of `Tokens` at the subtraction, which the guard `ready.tokens >= 1` makes hold, and the `ensures` of `admit`. |
| A call is admitted only when a token is left, and takes one | by construction | The two branches of `admit`; the tests show it. |
| A notice is sent only when admitted | by construction | The `if admitted` around the one call of `@api.notify`. |
| A burst passes 3 and refills let more through; notices one period apart all pass | tested | Two tests, for the schedules they name. |
| A notice goes to the limited service only with a token from `@limit` | by construction | The `Ok` arm of the `when` in `send_limited` around the one call of `@notifier.notify`. |
| The limiter's arguments are in range: `at_most` and `per` at least 1, `waiting` at least 0 | proven | Refinement obligations at each installation of `limiter`. |
| No outcome of the limiter reaches the console | proven | The information-flow rules: `Limited` is labeled `internal`, and the console accepts `public` only (refused change 3). |
| With a queue all 7 notices go out; with `waiting: 0` only the burst of 3 | tested | Two tests, on the virtual clock of a test. |
| The limiter keeps a burst of `at_most` and one token every `per` divided by `at_most`, first come first served | assumed | The runtime's implementation of `std.limit`, which has no Una source. |
| The service's allowance is a burst of 3 and one call per 500 ms | assumed | A fact about the service, written here as constants. |

A bucket that hands out tokens it does not have is refused. Here `admit` loses its guard:

```diff include="program..refused/1:src/notices.una"
--- a/src/notices.una
+++ b/src/notices.una
@@ -44,12 +44,8 @@
   ensures result implies bucket.tokens < burst
 =
   const ready = refill(bucket, now: now)
-  if ready.tokens >= 1
-    bucket = Bucket(tokens: ready.tokens - 1, counted: ready.counted)
-    true
-  else
-    bucket = ready
-    false
+  bucket = Bucket(tokens: ready.tokens - 1, counted: ready.counted)
+  true
 
 --- The remote notification service, which allows a few calls per second.
 pub capability Api
```

`una check .` answers with [U5001](/docs/errors/U5001/): from an empty bucket, the count would go to -1.

```text include="refused/1/expected/rendered.txt"
[U5001] Error: refinement `(ready.tokens - 1) >= 0 and (ready.tokens - 1) <= 3` is refuted
    ╭─[ src/notices.una:47:27 ]
    │
 19 │ pub kind Tokens = Int where it >= 0 and it <= burst
    │                             ───────────┬───────────
    │                                        ╰───────────── where clause
    │
 47 │   bucket = Bucket(tokens: ready.tokens - 1, counted: ready.counted)
    │                           ────────┬───────
    │                                   ╰───────── refinement `(ready.tokens - 1) >= 0 and (ready.tokens - 1) <= 3` is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `(ready.tokens - 1) >= 0 and (ready.tokens - 1) <= 3` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, (ready.tokens - 1) >= 0 and (ready.tokens - 1) <= 3) else fail <Variant>`
    │
    │ Note 1: obligation ob-7884018fc7e1 (refinement) is refuted: (ready.tokens - 1) >= 0 and (ready.tokens - 1) <= 3
    │
    │ Note 2: counterexample: bucket = Bucket#0, bucket.counted = 0, bucket.tokens = 0, now = 0, ready = Bucket#1, ready.counted = 0, ready.tokens = 0
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

A refill without its cap is refused too. Here every token earned is added, however full the bucket already is:

```diff include="program..refused/2:src/notices.una"
--- a/src/notices.una
+++ b/src/notices.una
@@ -34,7 +34,7 @@
   ensures result.tokens >= bucket.tokens
 =
   const earned = (now - bucket.counted) / period
-  const tokens = min(bucket.tokens + earned, b: burst)
+  const tokens = bucket.tokens + earned
   Bucket(tokens: tokens, counted: bucket.counted + earned * period)
 
 --- Takes a token at time `now`, if one is left. Holds back the call otherwise.
```

`una check .` answers with [U5001](/docs/errors/U5001/): a full bucket that earns one more token after 500 ms would hold 4.

```text include="refused/2/expected/rendered.txt"
[U5001] Error: refinement `tokens >= 0 and tokens <= 3` is refuted
    ╭─[ src/notices.una:38:18 ]
    │
 19 │ pub kind Tokens = Int where it >= 0 and it <= burst
    │                             ───────────┬───────────
    │                                        ╰───────────── where clause
    │
 38 │   Bucket(tokens: tokens, counted: bucket.counted + earned * period)
    │                  ───┬──
    │                     ╰──── refinement `tokens >= 0 and tokens <= 3` is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `tokens >= 0 and tokens <= 3` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, tokens >= 0 and tokens <= 3) else fail <Variant>`
    │
    │ Note 1: obligation ob-46de52b383fc (refinement) is refuted: tokens >= 0 and tokens <= 3
    │
    │ Note 2: counterexample: bucket = Bucket#0, bucket.counted = 0, bucket.tokens = 3, earned = 1, now = 500, tokens = 4
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

A stand-in for the limited service that prints each call is refused as well. Here `announcing` serves `Notifier` with the console:

```diff include="program..refused/3:src/notices.una"
--- a/src/notices.una
+++ b/src/notices.una
@@ -104,6 +104,11 @@
 pub handler silent() for Notifier
   op notify(customer) = unit
 
+--- A stand-in for the service that prints each call.
+pub handler announcing() for Notifier
+  uses @console: Console[print]
+  op notify(customer) = @console.print("notify {customer}")
+
 --- Sends each notice once `@limit` gives a token, and gives how many went out. A notice that
 --- finds the limiter's queue full is held back. The count depends on timing, so it is `internal`.
 pub send_limited(notices: List[Notice]) -> internal Int
```

`una check .` answers with [U4003](/docs/errors/U4003/): a caller of `notify` may pass `internal` data, the timing of the limiter, and the console would reveal it.

```text include="refused/3/expected/rendered.txt"
[U4003] Error: `@console.print` accepts `public` data, and it runs in an operation body whose callers may pass `internal` data, which it would reveal
     ╭─[ src/notices.una:110:25 ]
     │
 110 │   op notify(customer) = @console.print("notify {customer}")
     │                         ─────────────────┬─────────────────
     │                                          ╰─────────────────── `@console.print` accepts `public` data, and it runs in an operation body whose callers may pass `internal` data, which it would reveal
     │
     │ Note: run `una explain U4003` for an explanation
─────╯
```

## What it replaces elsewhere

Elsewhere a rate limiter is often an object from a library, shared by the code that calls a service, with its count in a private field updated under a lock, and its bounds in configuration. A test either waits for real time or replaces the clock through a hook.

In Una the bucket is a value with typed bounds, owned by one loop, and the clock is a parameter. Where the bucket is the runtime's, `limiter` from `std.limit`, the capability is passed in like any other, and a test installs it with a virtual clock instead of a hook. What differs most is the label: the checker tracks that whether a call got through is a fact about timing, and keeps it from the console and from any operation that has not said it accepts it.

Choose the bucket written in Una when its rules are part of what you want proven, or its outcome must be printed or stored as `public` data. Choose `limiter` when several tasks share one allowance, or when a call should wait for its token rather than be dropped.

## Limits

- One bucket belongs to one loop, so it limits one sender. Tasks that send side by side cannot share it; they would share one installation of `limiter`, which serves every task inside the `with` that installs it.
- The verifier proves nothing about `limiter`'s bucket itself: the runtime keeps it, and its rate, its queue and its waits are assumed. How long a call waits is timing, outside what the checker models.
- When the service is reached over HTTP, the run can also limit the grant itself: in `ita.una`, an `http` grant takes lines such as `at most 3 per second`, `at most 8 at once` and `waiting at most 1000`, and the runtime enforces them below every handler. A request that finds the grant's queue full fails with `HttpError.RateLimited`. una 0.5.6 checks such a manifest, but this book's check does not yet accept an `http` grant, with or without limit lines, so no package here shows one.
- `limiter` and limits on grants came in edition 0.4. The edition ledger lists no unsettled point for either, but they stay part of a preview edition, and their meaning may still change while it is one.
- A notice that is held back is dropped here. A real sender keeps it and tries again when a token comes back, which is a queue, not shown.
- Notices must come in order of time. One older than the bucket's count is held back, a choice the code makes because the verifier cannot know that a list is sorted.
- The verifier proves the bounds of the count. It does not prove that the allowance written here matches the service's: that is a fact the service's documentation states.
