---
pattern: 1
title: Timeout
summary: A call to a remote service may never answer, and the caller must stop waiting at a known time and say what it does then.
editions: ["0.5"]
codes: [U2028, U3008]
---

# Timeout

A deadline written in milliseconds that the checker counts, a time-out that is a failure like any other, and a test that waits nine hundred milliseconds in no time at all.

## The problem

A checkout page shows a price in the customer's currency, and asks a remote exchange-rate service for the rate. Most of the time the service answers in a few milliseconds. Sometimes it hangs: the connection is open, and nothing comes back. A page that waits for it hangs too. The shop wants every call to the service to stop at a known time, and the page to say "no price" rather than spin. It wants the time limit to be clearly a duration, not a bare number someone may read as seconds, and it wants the case "too late" to be handled wherever the call is made, not discovered in production.

## How it works

A timeout bounds how long a caller waits for an answer. When the time is up, the caller stops waiting and treats the call as failed, with a failure of its own, distinct from the service saying no. It keeps one hung service from hanging every caller behind it. Reach for it on every call that crosses a network, with a deadline chosen from how long the answer is worth waiting for. A timeout does not undo what the service may already have done, and a call that fails often for long stretches wants a [Circuit breaker](/patterns/distributed/circuit-breaker/) in front of it as well.

The call of this entry has three ends: an answer in time, a refusal, and no answer before the deadline:

```mermaid
sequenceDiagram
    accTitle: shown asks price, which asks the rate service with a deadline of 250 ms, and the page shows the price, or no price with Unavailable or TimedOut
    participant S as shown
    participant P as price
    participant R as Rates service
    S->>P: price(amount, currency)
    P->>R: rate(currency), within 250 ms
    alt answer before 250 ms
        R-->>P: cents
        P-->>S: amount times cents
        Note over S: shows the price in cents
    else service refuses
        R-->>P: Unavailable
        P-->>S: Unavailable, passed on
        Note over S: no price, Unavailable
    else no answer before 250 ms
        Note over P: within stops waiting, the failure is TimedOut
        P-->>S: TimedOut, passed on
        Note over S: no price, TimedOut
    end
```

An answer at exactly 250 ms counts as late. Many clients fall back to a cached or default value after a timeout; this page shows no price instead.

## Una's form

`within` puts a deadline on one statement ([Concurrency](/learn/concurrency/)). The deadline is an `Int of Millisecond`, a number with a unit of measure from `std.time`, so a bare `250` is refused. The deadline of this page is named once, `quote_deadline`, with that type. A `within` can always fail, so the line under it says what happens then, as for any call that can fail ([Results and failures](/learn/failure/)):

```una include="program/src/rates.una#quote_deadline..price"
--- How long a checkout waits for a rate before it shows no price.
pub const quote_deadline: Delay = 250 * millisecond

--- The price of `amount` units of `currency`, if the service answers within `quote_deadline`.
pub price(amount: Int, currency: Text) -> Int
  requires amount >= 0
  uses @rates: Rates[rate]
  fails QuoteError
=
  const cents = @rates.rate(currency) within quote_deadline
    if error pass
  amount * cents
```

`if error pass` passes a time-out on as the function's own `TimedOut`, so the kind of failures names it next to the failures of the service:

```una include="program/src/rates.una#QuoteError"
--- How a quote can fail: the service said no, or it did not answer in time.
pub kind QuoteError = Unavailable | TimedOut
```

What makes the form Una's own is that the time-out is not an exception thrown from a timer, and not a special value. It is a variant of a declared kind, it appears in the header through `fails QuoteError`, and every caller of `price` must say what it does with it. That holds for the stand-ins on this page; over the host's `Http` the time-out is `internal`, and what that changes is in Limits. The rule that an answer at the deadline is late is part of the language, so a test can state it.

## The program

```una title="program/src/rates.una" verified="check, run, test" include="program/src/rates.una"
module rates

import std.testing (elapse)
import std.time (Millisecond, millisecond)

--- How a quote can fail: the service said no, or it did not answer in time.
pub kind QuoteError = Unavailable | TimedOut

--- A wait, in milliseconds, of at least zero.
pub kind Delay = Int of Millisecond where it >= 0

--- The remote exchange-rate service: the price of one unit of `currency`, in cents.
pub capability Rates
  op rate(currency: Text) -> Int
    ensures result >= 1
    fails QuoteError

--- How long a checkout waits for a rate before it shows no price.
pub const quote_deadline: Delay = 250 * millisecond

--- The price of `amount` units of `currency`, if the service answers within `quote_deadline`.
pub price(amount: Int, currency: Text) -> Int
  requires amount >= 0
  uses @rates: Rates[rate]
  fails QuoteError
=
  const cents = @rates.rate(currency) within quote_deadline
    if error pass
  amount * cents

--- What a checkout page shows: the price, or why there is none.
pub shown(amount: Int, currency: Text) -> Text
  requires amount >= 0
  uses @rates: Rates[rate]
=
  const found = attempt price(amount, currency: currency)
  when found
    is Ok(cents) -> "{amount} {currency}: {cents} cents"
    is Err(failure) -> "{amount} {currency}: no price, {failure}"

--- A stand-in for the service that answers at once.
pub handler instant(cents: Int) for Rates
  op rate(currency) =
    if cents >= 1
      cents
    else
      fail Unavailable

--- A stand-in for the service that is down.
pub handler down() for Rates
  op rate(currency) = fail Unavailable

--- A stand-in for the service that takes `delay` to answer, on the test's virtual clock.
pub handler slow(delay: Delay, cents: Int) for Rates
  op rate(currency) =
    elapse(delay)
    if cents >= 1
      cents
    else
      fail Unavailable

--- Two quotes: one from a service that answers, one from a service that is down.
pub main() -> Unit
  uses @console: Console[print]
=
  const euros = shown(3, currency: "EUR") with @rates = instant(cents: 108)
  @console.print(euros)
  const yen = shown(500, currency: "JPY") with @rates = down()
  @console.print(yen)

test "an answer after 100 ms is in time"
  given @rates = slow(delay: 100 * millisecond, cents: 108)
  do shown(3, currency: "EUR")
  expect result == "3 EUR: 324 cents"

test "an answer after 900 ms is cut at 250 ms"
  given @rates = slow(delay: 900 * millisecond, cents: 108)
  do shown(3, currency: "EUR")
  expect result == "3 EUR: no price, TimedOut"

test "an answer at exactly 250 ms is late"
  given @rates = slow(delay: 250 * millisecond, cents: 108)
  do shown(3, currency: "EUR")
  expect result == "3 EUR: no price, TimedOut"
```

`una run .` prints:

```text include="program/expected/output.txt"
3 EUR: 324 cents
500 JPY: no price, Unavailable
```

Three things to read in it:

- The service is a capability, and the stand-ins are handlers written in Una. `main` installs one that answers at once and one that is down, so the run is the same every time and takes no real time. The real network is not on this page.
- The handler `slow` waits with `elapse` of `std.testing`, which moves the test's virtual clock. Under it a deadline passes only through the program's own waits, so the test of a 900 ms answer is exact and instant. `elapse` may be used only in a handler that tests install with `given`; `main` cannot install `slow`.
- `shown` keeps the failure as a value with `attempt`, and prints its variant. The page tells the customer whether the service said no or did not answer in time.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test rates "an answer after 100 ms is in time" ... ok
test rates "an answer after 900 ms is cut at 250 ms" ... ok
test rates "an answer at exactly 250 ms is late" ... ok

3 tests: 3 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| The deadline is a duration in milliseconds, of at least 1 | proven | Its type, `Int of Millisecond`, and the `refinement` obligation the checker puts on every deadline. |
| A time-out is handled at the call that can time out | proven | A rule of the checker: a `within` without an `if error` clause or `attempt` is refused. |
| A time-out reaches a caller of `price` only as `TimedOut` of `QuoteError` | proven | `if error pass` after `within` is accepted only when the function's kind has `TimedOut` without fields. |
| Every rate the service gives is at least 1 cent | proven | The `ensures` of the operation `rate`, against each handler. |
| An answer after 100 ms is used; one after 900 ms, or at exactly 250 ms, is not | tested | Three tests, on the virtual clock, for the delays they name. |
| A request cut at its deadline may still have reached the service | assumed | A fact of networks: what was sent stays sent. Una's runtime marks such a request as an effect in doubt; see Limits. |
| The real service answers in time on most days | assumed | A fact about the service. The page has no real client. |

A deadline without its unit is refused. Here `quote_deadline` is a bare `250`, with no unit:

```diff include="program..refused/1:src/rates.una"
--- a/src/rates.una
+++ b/src/rates.una
@@ -16,7 +16,7 @@
     fails QuoteError
 
 --- How long a checkout waits for a rate before it shows no price.
-pub const quote_deadline: Delay = 250 * millisecond
+pub const quote_deadline: Int = 250
 
 --- The price of `amount` units of `currency`, if the service answers within `quote_deadline`.
 pub price(amount: Int, currency: Text) -> Int
```

`una check .` answers with [U2028](/docs/errors/U2028/):

```text include="refused/1/expected/rendered.txt"
[U2028] Error: the deadline of `within` is an `Int of Millisecond` from `std.time`, found `Int`
    ╭─[ src/rates.una:27:46 ]
    │
 27 │   const cents = @rates.rate(currency) within quote_deadline
    │                                              ───────┬──────
    │                                                     ╰──────── the deadline of `within` is an `Int of Millisecond` from `std.time`, found `Int`
    │
    │ Help: repair 1: write the deadline in milliseconds, as `100 * millisecond` with `import std.time (millisecond)`
    │
    │ Note: run `una explain U2028` for an explanation
────╯
```

A time-out cannot slip into a kind of failures that has no word for it. Here `QuoteError` loses its `TimedOut`, and `price` still passes its failures on:

```diff include="program..refused/2:src/rates.una"
--- a/src/rates.una
+++ b/src/rates.una
@@ -3,8 +3,8 @@
 import std.testing (elapse)
 import std.time (Millisecond, millisecond)
 
---- How a quote can fail: the service said no, or it did not answer in time.
-pub kind QuoteError = Unavailable | TimedOut
+--- How a quote can fail: the service said no.
+pub kind QuoteError = | Unavailable
 
 --- A wait, in milliseconds, of at least zero.
 pub kind Delay = Int of Millisecond where it >= 0
```

`una check .` answers with [U3008](/docs/errors/U3008/), and names the two ways out:

```text include="refused/2/expected/rendered.txt"
[U3008] Error: `if error pass` after `within` passes its time-out as `TimedOut` of `QuoteError`, which has no variant `TimedOut` without fields; add one to `QuoteError`, or handle the failure with `if error use` or `if error fail`
    ╭─[ src/rates.una:28:5 ]
    │
 28 │     if error pass
    │     ──────┬──────
    │           ╰──────── `if error pass` after `within` passes its time-out as `TimedOut` of `QuoteError`, which has no variant `TimedOut` without fields; add one to `QuoteError`, or handle the failure with `if error use` or `if error fail`
    │
    │ Note: run `una explain U3008` for an explanation
────╯
```

## What it replaces elsewhere

Elsewhere a time-out is often an option of an HTTP client, set in seconds or milliseconds by the name of a field, and a call that passes it throws an exception of a timer type, or returns an error value the caller may ignore. Another common form is a context or a cancellation token passed down every call, with a deadline inside it, which each function must remember to look at.

In Una the deadline belongs to the statement it bounds, its unit is checked, and its expiry is a variant of a declared kind, handled where the call is made. A deadline also cancels the work below it at its next check point, so no function needs to look at a token. A test sets the time with handlers instead of with a fake clock passed through the code.

## Limits

- The deadline bounds how long the caller waits, not what the service does. A request cut at its deadline may have reached the service and been done there. A call that changes something, and may be cut, needs a receiver that recognizes a repeat. See [Idempotent receiver](/patterns/distributed/idempotent-receiver/).
- In edition 0.5, only operations of `Http` and `acquire` of `std.limit` are interrupted while they wait. Other work inside a `within`, such as a long computation in a handler, stops at its next check point, and an operation in progress completes first.
- Whether a `within` timed out depends on timing. The checker gives each `within` a timing label, joined from the data that can change how long the work takes, `secret` data included, and from what runs beside it: in a program whose started tasks or races make `Http` requests, every `within` is at least `internal`. A time-out above `public` cannot change what a `public` line prints, and `if error pass` or `if error fail` on it is refused.
- Over the host's `Http`, a response and every failure, a time-out included, are labeled `internal`. A client over `Http` takes another form than `price`: `if error pass` and `if error fail` on an `internal` failure are refused, so a real client handles the time-out with `if error use` or `attempt` under an `internal` result, and printing what came back needs a policy. `Rates` here is declared without labels, so a handler over `Http` cannot serve it as written, and this page does not show that client.
- The verifier proves the shape of the handling, not that 250 ms is the right deadline. That is a choice about the service, which only measurement informs.
