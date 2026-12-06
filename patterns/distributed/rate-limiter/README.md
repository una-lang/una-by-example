---
pattern: 1
title: Rate limiter
summary: A remote service allows only a few calls per second, and a client must hold back the rest instead of being cut off.
editions: ["0.5"]
codes: [U5001]
---

# Rate limiter

A token bucket that the sending loop owns as a value, with a refinement type that keeps its count from 0 to its burst on every path.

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

The bucket is a kind of its own, and its count of tokens has a refinement type: a value from 0 to 3 ([Kinds](/learn/kinds/), [Contracts](/learn/contracts/)). Every place that builds a bucket is an obligation that the count is in range:

```una include="program/src/notices.una#Tokens..Bucket"
--- What the bucket holds: from none to a burst of 3.
pub kind Tokens = Int where it >= 0 and it <= 3

--- A token bucket: the tokens left, and the time, in ms, up to which refills are counted.
--- One token comes back every 500 ms, up to 3.
pub kind Bucket
  tokens: Tokens
  counted: Int
```

A handler in Una keeps no state between calls, so the bucket cannot hide inside the client of the service ([Capabilities](/learn/capabilities/)). The loop that sends owns it, a `var`, and passes it with `edit` to the function that takes a token ([Memory](/learn/memory/)). The time is a value too, in milliseconds:

```una include="program/src/notices.una#admit"
--- Takes a token at time `now`, if one is left. Holds back the call otherwise.
pub admit(now: Int, edit bucket: Bucket) -> Bool
  requires now >= bucket.counted
  ensures bucket.counted <= now
  ensures result implies bucket.tokens < 3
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

## The program

```una title="program/src/notices.una" verified="check, run, test" include="program/src/notices.una"
module notices

--- What the bucket holds: from none to a burst of 3.
pub kind Tokens = Int where it >= 0 and it <= 3

--- A token bucket: the tokens left, and the time, in ms, up to which refills are counted.
--- One token comes back every 500 ms, up to 3.
pub kind Bucket
  tokens: Tokens
  counted: Int

--- A full bucket at time `now`.
pub full(now: Int) -> Bucket = Bucket(tokens: 3, counted: now)

--- The bucket at time `now`, with the tokens earned since it was last counted.
refill(bucket: Bucket, now: Int) -> Bucket
  requires now >= bucket.counted
  ensures result.counted <= now
  ensures result.tokens >= bucket.tokens
=
  const earned = (now - bucket.counted) / 500
  const tokens = if bucket.tokens + earned > 3 then 3 else bucket.tokens + earned
  Bucket(tokens: tokens, counted: bucket.counted + earned * 500)

--- Takes a token at time `now`, if one is left. Holds back the call otherwise.
pub admit(now: Int, edit bucket: Bucket) -> Bool
  requires now >= bucket.counted
  ensures bucket.counted <= now
  ensures result implies bucket.tokens < 3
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

--- A notice to send, and the time it is ready, in ms.
pub kind Notice
  customer: Text
  at: Int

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
pub morning() -> List[Notice] = [Notice(customer: "customer-1", at: 0),
  Notice(customer: "customer-2", at: 0), Notice(customer: "customer-3", at: 10),
  Notice(customer: "customer-4", at: 20), Notice(customer: "customer-5", at: 30),
  Notice(customer: "customer-6", at: 600), Notice(customer: "customer-7", at: 1700)
]

--- A stand-in for the service that prints each call.
pub handler printing() for Api
  uses @console: Console[print]
  op notify(customer) = @console.print("notify {customer}")

--- A stand-in for the service that does nothing.
pub handler quiet() for Api
  op notify(customer) = unit

--- Sends the morning's notices, and says how many went out.
pub main() -> Unit
  uses @console: Console[print]
=
  const sent = send_all(morning()) with @api = printing()
  @console.print("{sent} of 7 sent")

test "a burst passes 3, and refills let more through later"
  given @api = quiet()
  do send_all(morning())
  expect result == 5

test "notices 500 ms apart all pass"
  given @api = quiet()
  do send_all([Notice(customer: "a", at: 0), Notice(customer: "b", at: 500),
      Notice(customer: "c", at: 1000), Notice(customer: "d", at: 1500)
    ])
  expect result == 4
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

Three things to read in it:

- Five notices are ready between 0 and 30 ms. The first three go out, the burst; customer-4 and customer-5 are held back. At 600 ms one token has come back, and customer-6's notice goes. By 1700 ms two more have come back, and customer-7's goes.
- The times are values from a fixed schedule, so the run is the same every time. A real sender would read them from the `Clock` capability.
- The service is a capability whose stand-ins are handlers written in Una. The real service, and whether its allowance is the one written here, are assumed.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test notices "a burst passes 3, and refills let more through later" ... ok
test notices "notices 500 ms apart all pass" ... ok

2 tests: 2 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| The count of tokens stays from 0 to 3 | proven | The refinement of `Tokens`, an obligation at each `Bucket(...)`, in `refill` and in `admit`. |
| A refill never takes tokens away, and never counts time that has not passed | proven | The two `ensures` of `refill`. |
| Admitting a call never takes the count below zero, and an admitted call leaves the bucket short of full | proven | The refinement of `Tokens` at the subtraction, which the guard `ready.tokens >= 1` makes hold, and the `ensures` of `admit`. |
| A call is admitted only when a token is left, and takes one | by construction | The two branches of `admit`; the tests show it. |
| A notice is sent only when admitted | by construction | The `if admitted` around the one call of `@api.notify`. |
| A burst passes 3 and refills let more through; notices 500 ms apart all pass | tested | Two tests, for the schedules they name. |
| The service's allowance is a burst of 3 and one call per 500 ms | assumed | A fact about the service, written here as constants. |

A bucket that hands out tokens it does not have is refused. Here `admit` loses its guard:

```diff include="program..refused/1:src/notices.una"
--- a/src/notices.una
+++ b/src/notices.una
@@ -29,12 +29,8 @@
   ensures result implies bucket.tokens < 3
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
    ╭─[ src/notices.una:32:27 ]
    │
  4 │ pub kind Tokens = Int where it >= 0 and it <= 3
    │                             ─────────┬─────────
    │                                      ╰─────────── where clause
    │
 32 │   bucket = Bucket(tokens: ready.tokens - 1, counted: ready.counted)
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

A refill without its cap is refused too. Here a long quiet spell adds every token earned:

```diff include="program..refused/2:src/notices.una"
--- a/src/notices.una
+++ b/src/notices.una
@@ -19,7 +19,7 @@
   ensures result.tokens >= bucket.tokens
 =
   const earned = (now - bucket.counted) / 500
-  const tokens = if bucket.tokens + earned > 3 then 3 else bucket.tokens + earned
+  const tokens = bucket.tokens + earned
   Bucket(tokens: tokens, counted: bucket.counted + earned * 500)
 
 --- Takes a token at time `now`, if one is left. Holds back the call otherwise.
```

`una check .` answers with [U5001](/docs/errors/U5001/): after 2000 ms an empty bucket would hold 4 tokens.

```text include="refused/2/expected/rendered.txt"
[U5001] Error: refinement `tokens >= 0 and tokens <= 3` is refuted
    ╭─[ src/notices.una:23:18 ]
    │
  4 │ pub kind Tokens = Int where it >= 0 and it <= 3
    │                             ─────────┬─────────
    │                                      ╰─────────── where clause
    │
 23 │   Bucket(tokens: tokens, counted: bucket.counted + earned * 500)
    │                  ───┬──
    │                     ╰──── refinement `tokens >= 0 and tokens <= 3` is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `tokens >= 0 and tokens <= 3` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, tokens >= 0 and tokens <= 3) else fail <Variant>`
    │
    │ Note 1: obligation ob-46de52b383fc (refinement) is refuted: tokens >= 0 and tokens <= 3
    │
    │ Note 2: counterexample: bucket = Bucket#0, bucket.counted = 0, bucket.tokens = 0, earned = 4, now = 2000, tokens = 4
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

Elsewhere a rate limiter is often an object from a library, shared by the code that calls a service, with its count in a private field updated under a lock, and its bounds in configuration. A test either waits for real time or replaces the clock through a hook.

In Una the bucket is a value with typed bounds, owned by one loop, and the clock is a parameter. Una also has a limiter in its standard library, `std.limit`, which the runtime provides: a capability whose `acquire` waits on the run's clock, real or virtual, and can bound requests made by many tasks. Whether a call got a token there depends on timing, so its outcome is labeled `internal`, and code that branches on it cannot print to the console. This page writes the bucket in Una to show its rules as proven types.

## Limits

- One bucket belongs to one loop, so it limits one sender. Tasks that send side by side cannot share it; they would share an instance of `std.limit`, or limits on an `http` grant, which the runtime enforces below every handler.
- A notice that is held back is dropped here. A real sender keeps it and tries again when a token comes back, which is a queue, not shown.
- Notices must come in order of time. One older than the bucket's count is held back, a choice the code makes because the verifier cannot know that a list is sorted.
- The verifier proves the bounds of the count. It does not prove that the allowance written here matches the service's: that is a fact the service's documentation states.
