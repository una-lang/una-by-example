---
pattern: 1
title: Scatter-gather
summary: One answer needs the replies of several remote services, asked side by side, and a slow or failed one must not hold up the rest.
editions: ["0.5"]
codes: [U2023, U5001]
---

# Scatter-gather

One task per service with `together for`, a deadline inside each task, and replies gathered as the tasks' values, never through shared state.

## The problem

A shop buys desk lamps from several suppliers, and each supplier has a remote service that quotes a price. To choose, the shop asks all of them and takes the cheapest. Asking one after another adds up their delays, so the shop asks them side by side. One supplier is often down, and another is sometimes slow; the shop wants a reply from each that answers in time, and a verdict from what came, without waiting longer than a set time for the slowest. Gathering the replies is where such code often goes wrong: several workers write to one list or one counter at once.

## How it works

Scatter-gather sends one request to several services at once and combines their replies into one answer. Since the requests run side by side, the whole takes about as long as the slowest reply that is waited for, not the sum of all. Each reply has its own deadline, so a slow or failed service costs its own reply and nothing else. Reach for it when several independent sources each hold part of the answer, or each give a candidate to choose from, as quotes do. When the first reply is enough, [Hedged requests](/patterns/distributed/hedged-requests/) is the simpler form, and when a majority must agree, see [Quorum](/patterns/distributed/quorum/).

The gather of this entry starts one task per supplier, and each task gives an offer, with a price or with none:

```mermaid
flowchart LR
    accTitle: gather starts one task per supplier, each asks for a price within 200 ms and gives an offer, and the offers come back as one list in the order of the suppliers, from which the cheapest is chosen
    G["gather: together for, one task per supplier"] --> N["task: ask north, within 200 ms"]
    G --> S["task: ask south, within 200 ms"]
    G --> E["task: ask east, within 200 ms"]
    N -->|offer| L["List of offers, one per supplier, in the order asked"]
    S -->|offer| L
    E -->|offer| L
    L --> C["cheapest: the lowest price among the offers that have one"]
    C --> V["Summary: supplier and price, or no offer"]
```

An offer has no price when its supplier failed or did not answer within 200 ms. The gather waits for every task to end; many scatter-gathers stop once they have enough replies, which this one does not.

## Una's form

`together for` runs its body once per element, each as a task, and gives the list of the tasks' values, in the order of the elements ([Concurrency](/learn/concurrency/)). A task cannot change a binding declared outside it, so the only way a reply comes back is as the task's value:

```una include="program/src/suppliers.una#gather"
--- Asks every supplier side by side, and gathers one offer per supplier.
pub gather(suppliers: List[Text], sku: Text) -> List[Offer]
  ensures result.len == suppliers.len
  uses @quotes: Quotes[price]
=
  const offers = together for supplier in suppliers
    ask(supplier, sku: sku)
  offers
```

Each task bounds its own wait with `within`, and keeps a failure or a time-out as a value with `attempt`, so one slow supplier costs at most 200 ms and one failed supplier costs its offer and nothing else ([Results and failures](/learn/failure/)):

```una include="program/src/suppliers.una#answer_within..ask"
--- How long one supplier may take to answer, after which its offer has no price.
const answer_within: Delay = 200 * millisecond

--- Asks one supplier, and waits for it at most `answer_within`.
ask(supplier: Text, sku: Text) -> Offer
  uses @quotes: Quotes[price]
=
  const answer = attempt @quotes.price(supplier, sku: sku) within answer_within
  when answer
    is Ok(cents) -> Offer(supplier: supplier, cents: Some(cents))
    is Err(failure) -> Offer(supplier: supplier, cents: None)
```

The offers that came are then reduced to the cheapest. A price that has come is a `Quote`, a record with its supplier, so choosing between two is a function whose contracts say it gives one of the two, at a price no higher than either; a supplier with no price is skipped, not given a made-up one:

```una include="program/src/suppliers.una#cheaper..cheapest"
--- The cheaper of two quotes; on a tie, `kept`, the one that came first.
pub cheaper(kept: Quote, quote: Quote) -> Quote
  ensures result.cents <= kept.cents and result.cents <= quote.cents
  ensures result == kept or result == quote
=
  if quote.cents < kept.cents then quote else kept

--- The cheapest of the offers that came with a price, or `None` when none did.
pub cheapest(offers: List[Offer]) -> Option[Quote]
=
  var best: Option[Quote] = None
  for offer in offers
    when offer.cents
      is None -> unit
      is Some(cents) ->
        const quote = Quote(supplier: offer.supplier, cents: cents)
        when best
          is None ->
            best = Some(quote)
          is Some(kept) ->
            best = Some(cheaper(kept, quote: quote))
  best
```

What makes the form Una's own is that the gather cannot race. There is no shared list to lock, because a task cannot write one, and the verifier proves that the gather gives exactly one offer per supplier. Every service the tasks call is named in the header with `uses`, and the block ends only once every task has ended, so no task outlives the function that started it.

## The program

```una title="program/src/suppliers.una" verified="check, run, test" include="program/src/suppliers.una"
module suppliers

import std.testing (elapse)
import std.time (Millisecond, millisecond)

--- How a supplier's quote can fail.
pub kind QuoteError = | Unavailable

--- A wait, in milliseconds, of at least zero.
pub kind Delay = Int of Millisecond where it >= 0

--- The suppliers' remote quote services, one request per supplier.
pub capability Quotes
  op price(supplier: Text, sku: Text) -> Int
    ensures result >= 1
    fails QuoteError

--- A price a supplier quotes, in cents: at least 1.
pub kind Price = Int where it >= 1

--- One supplier's answer: its price, or none when it failed or was too slow.
pub kind Offer
  supplier: Text
  cents: Option[Price]

--- A supplier's price, once it has come.
pub kind Quote
  supplier: Text
  cents: Price

--- How long one supplier may take to answer, after which its offer has no price.
const answer_within: Delay = 200 * millisecond

--- Asks one supplier, and waits for it at most `answer_within`.
ask(supplier: Text, sku: Text) -> Offer
  uses @quotes: Quotes[price]
=
  const answer = attempt @quotes.price(supplier, sku: sku) within answer_within
  when answer
    is Ok(cents) -> Offer(supplier: supplier, cents: Some(cents))
    is Err(failure) -> Offer(supplier: supplier, cents: None)

--- Asks every supplier side by side, and gathers one offer per supplier.
pub gather(suppliers: List[Text], sku: Text) -> List[Offer]
  ensures result.len == suppliers.len
  uses @quotes: Quotes[price]
=
  const offers = together for supplier in suppliers
    ask(supplier, sku: sku)
  offers

--- The cheaper of two quotes; on a tie, `kept`, the one that came first.
pub cheaper(kept: Quote, quote: Quote) -> Quote
  ensures result.cents <= kept.cents and result.cents <= quote.cents
  ensures result == kept or result == quote
=
  if quote.cents < kept.cents then quote else kept

--- The cheapest of the offers that came with a price, or `None` when none did.
pub cheapest(offers: List[Offer]) -> Option[Quote]
=
  var best: Option[Quote] = None
  for offer in offers
    when offer.cents
      is None -> unit
      is Some(cents) ->
        const quote = Quote(supplier: offer.supplier, cents: cents)
        when best
          is None ->
            best = Some(quote)
          is Some(kept) ->
            best = Some(cheaper(kept, quote: quote))
  best

--- What a buyer reads: who sells `sku` cheapest, at what price.
pub summary(offers: List[Offer], sku: Text) -> Text
=
  const best = cheapest(offers)
  when best
    is Some(quote) -> "{sku}: {quote.supplier} at {quote.cents} cents"
    is None -> "{sku}: no offer"

--- Asks every supplier for `sku`, and gives the summary.
pub verdict(suppliers: List[Text], sku: Text) -> Text
  uses @quotes: Quotes[price]
=
  const offers = gather(suppliers, sku: sku)
  summary(offers, sku: sku)

--- A stand-in for the suppliers, which quotes the prices of `prices` at once. A supplier
--- with no price there is down.
pub handler catalog(prices: Map[Text, Price]) for Quotes
  op price(supplier, sku) =
    when prices.get(key: supplier)
      is Some(cents) -> cents
      is None -> fail Unavailable

--- The same suppliers on the test's virtual clock, with `slow` taking `delay` to answer.
pub handler slowed(prices: Map[Text, Price], slow: Text, delay: Delay) for Quotes
  op price(supplier, sku) =
    if supplier == slow
      elapse(delay)
    when prices.get(key: supplier)
      is Some(cents) -> cents
      is None -> fail Unavailable

--- What the suppliers ask for a desk lamp today. East is down, so it has no price.
pub lamp_prices() -> Map[Text, Price]
=
  var prices: Map[Text, Price] = empty_map()
  edit prices.set(key: "north", value: 1200)
  edit prices.set(key: "south", value: 1150)
  prices

--- Asks three suppliers for a desk lamp, and prints every offer and the verdict.
pub main() -> Unit
  uses @console: Console[print]
=
  const suppliers = ["north", "south", "east"]
  const offers = gather(suppliers, sku: "LAMP-01") with @quotes = catalog(lamp_prices())
  for offer in offers
    @console.print("{offer.supplier}: {offer.cents}")
  @console.print(summary(offers, sku: "LAMP-01"))

test "the cheapest supplier that answers in time wins"
  given @quotes = slowed(lamp_prices(), slow: "south", delay: 50 * millisecond)
  do verdict(["north", "south", "east"], sku: "LAMP-01")
  expect result == "LAMP-01: south at 1150 cents"

test "a supplier slower than 200 ms is left out"
  given @quotes = slowed(lamp_prices(), slow: "south", delay: 500 * millisecond)
  do verdict(["north", "south", "east"], sku: "LAMP-01")
  expect result == "LAMP-01: north at 1200 cents"

test "no supplier, no offer"
  given @quotes = catalog(lamp_prices())
  do verdict(["east"], sku: "LAMP-01")
  expect result == "LAMP-01: no offer"

test "on a tie, the supplier asked first wins"
  do cheaper(Quote(supplier: "north", cents: 1150), quote: Quote(supplier: "south", cents: 1150))
  expect result.supplier == "north"
```

`una run .` prints:

```text include="program/expected/output.txt"
north: Some(1200)
south: Some(1150)
east: None
LAMP-01: south at 1150 cents
```

Three things to read in it:

- East is down, so its task gives an offer with no price, and the verdict is made from the two that came.
- The suppliers' services are a capability, and the stand-ins are handlers written in Una that quote from a map of prices, so a supplier missing from the map is one that is down. `catalog(prices)` answers at once; `slowed(prices, slow, delay)` makes one supplier wait on the test's virtual clock with `elapse`, so the test of a supplier slower than 200 ms is exact and instant. The real network is assumed.
- The interpreter runs the tasks of `together for` one after another, in order, which is one schedule the language allows; a built program on the real clock runs them at the same time. The output is the same either way, because each task's value goes to its own place in the list.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test suppliers "the cheapest supplier that answers in time wins" ... ok
test suppliers "a supplier slower than 200 ms is left out" ... ok
test suppliers "no supplier, no offer" ... ok
test suppliers "on a tie, the supplier asked first wins" ... ok

4 tests: 4 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| The gather gives exactly one offer per supplier asked | proven | The `ensures` of `gather`, from the length of the list `together for` gives. |
| No task writes a binding shared with another | proven | A rule of the checker for tasks. |
| Each supplier's wait has a deadline of 200 ms | by construction | The `within` in `ask`, whose deadline, `answer_within`, has the checked type `Int of Millisecond`. That the wait ends at it is the runtime's promise. |
| Every price a supplier quotes is at least 1 cent, in an offer and in a quote as well | proven | The `ensures` of the operation `price`, against each handler, whose prices are a map of `Price`, refined to at least 1; the fields `cents` of `Offer` and `Quote` are `Price` too, an obligation where each is built. |
| Of two quotes, `cheaper` gives one of them, at a price no higher than either | proven | The two `ensures` of `cheaper`. |
| The quote `cheapest` gives is the lowest of all the offers with a price | by construction | `cheapest` keeps the cheaper of the best so far and each new quote; the contracts of `cheaper` hold at each step, and no tool states them of the whole list. |
| On a tie, the supplier asked first wins | tested | A test of `cheaper`. Its contracts allow either quote on a tie. |
| The cheapest supplier that answers in time wins; a supplier slower than 200 ms is left out; no supplier gives no offer | tested | Three tests, on the virtual clock, for the inputs they name. |
| The suppliers are asked at the same time | assumed | The runtime's schedule. The interpreter asks them in turn; a built program on the real clock runs the tasks on several workers. |
| The real services answer in the ways `QuoteError` names | assumed | A fact about the suppliers. The page has no real client. |

Gathering through a shared counter is refused. Here each task counts the suppliers it asked into one `var`:

```diff include="program..refused/1:src/suppliers.una"
--- a/src/suppliers.una
+++ b/src/suppliers.una
@@ -45,7 +45,9 @@
   ensures result.len == suppliers.len
   uses @quotes: Quotes[price]
 =
+  var asked = 0
   const offers = together for supplier in suppliers
+    asked = asked + 1
     ask(supplier, sku: sku)
   offers
 
```

`una check .` answers with [U2023](/docs/errors/U2023/), and names the repair, which is the form above:

```text include="refused/1/expected/rendered.txt"
[U2023] Error: `asked` is declared outside this `together` task, which captures its value and cannot change it, so it cannot be assigned here; return the new value from the task instead
    ╭─[ src/suppliers.una:50:5 ]
    │
 50 │     asked = asked + 1
    │     ──┬──
    │       ╰──── `asked` is declared outside this `together` task, which captures its value and cannot change it, so it cannot be assigned here; return the new value from the task instead
    │
    │ Note: run `una explain U2023` for an explanation
────╯
```

A stand-in that quotes 0 for a supplier it has no price for, instead of failing, breaks the promise every handler of `Quotes` keeps:

```diff include="program..refused/2:src/suppliers.una"
--- a/src/suppliers.una
+++ b/src/suppliers.una
@@ -93,7 +93,7 @@
   op price(supplier, sku) =
     when prices.get(key: supplier)
       is Some(cents) -> cents
-      is None -> fail Unavailable
+      is None -> 0
 
 --- The same suppliers on the test's virtual clock, with `slow` taking `delay` to answer.
 pub handler slowed(prices: Map[Text, Price], slow: Text, delay: Delay) for Quotes
```

`una check .` answers with [U5001](/docs/errors/U5001/): with an empty map of prices, any supplier gets 0.

```text include="refused/2/expected/rendered.txt"
[U5001] Error: postcondition of `price` is refuted
    ╭─[ src/suppliers.una:96:18 ]
    │
 15 │     ensures result >= 1
    │             ─────┬─────
    │                  ╰─────── ensures clause
    │
 96 │       is None -> 0
    │                  ┬
    │                  ╰── postcondition of `price` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `result >= 1` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-3040249ffb6a (postcondition) is refuted: result >= 1
    │
    │ Note 2: counterexample: prices = Map#0, prices.len = 0, result = 0, supplier = Text#0
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

Elsewhere a scatter-gather is often a pool of threads or a set of futures, started in a loop, with a shared collection that each worker adds to under a lock, or a list of futures awaited one by one with a time-out each. Forgetting the lock, or a future that is never awaited and keeps running after the caller returned, are the usual bugs.

In Una the workers are the tasks of one block. They return their replies, so there is no collection to share, and the block waits for all of them, so none outlives it. The time-out of each reply is a `within`, and its failure a value the task turns into an offer with no price.

## Limits

- `together for` waits for every task. A gather that stops as soon as it has enough replies, say the first two of five, needs another form: `first of` gives the first reply only, and a quorum is not shown here.
- Each task's deadline starts when the task does. On the real clock the tasks start together, so the whole gather takes about 200 ms at most; in the interpreter, which runs them in turn, the deadlines add up.
- The verifier proves the shape of the gather and each choice between two quotes, not that the choice over the whole list is the cheapest: that follows from the fold, and the tests.
- No task outlives the block, but a request cut by a deadline may leave its lookup or connection on a pool thread for a moment, and what it sent stays sent.
- Over the host's `Http`, a response and every failure are labeled `internal`. A real supplier's price would be `internal`, the offers and the verdict made from it too, and printing them needs a policy. `Quotes` here is declared without labels, so a handler over `Http` cannot serve it as written, and this page does not show that client.
- In edition 0.5 only operations of `Http` and `acquire` of `std.limit` are interrupted while they wait. A stand-in that computes for long inside a handler stops only at its next check point.
