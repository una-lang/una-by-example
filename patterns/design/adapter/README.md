---
pattern: 1
title: Adapter
summary: Code is written against one interface, a provider offers another, and the gap between them must be bridged without changing either side.
editions: ["0.5"]
codes: [U5001]
---

# Adapter

A handler of the capability the code needs, that uses the capability the provider offers, and is proven against the contracts of both (design by contract).

## The problem

A shop prices delivery by weight in grams. A new carrier prices by whole pounds, from one pound up, and refuses a request for zero pounds. The shop's checkout should not learn about pounds, and the carrier's rates cannot be changed. Something must sit in between: turn grams into pounds, round the right way, never ask for zero, and still give the checkout a price it can rely on.

## How it works

An adapter sits between code written against one interface and a provider that offers another. It translates each call: the arguments into the provider's terms, and the answer back into the caller's. Reach for it when neither side can change, such as a third party's service and code that should not learn its units. When the caller needs one simple front over several services, a [Facade](/patterns/design/facade/) fits better, and when the interface stays the same and only a step is added, a [Decorator](/patterns/design/decorator/) does.

In this entry's program, `main` prices one order for each of five weights, and each delivery price goes through the adapter to the carrier's table:

```mermaid
sequenceDiagram
    accTitle: total asks the shop's Shipping capability for the cost of a weight in grams, and the by_carrier handler turns the grams into whole pounds, never fewer than one, and asks the carrier's table for its rate
    participant M as main
    participant P as priced
    participant T as total
    participant B as by_carrier
    participant K as carrier_table
    loop each of the five weights, 0, 300, 454, 455 and 2000 grams
        M->>P: priced(1000, grams), with carrier_table as the carrier
        P->>T: total(value, grams), with by_carrier as the shipping
        T->>B: cost(grams)
        Note over B: billed_pounds(grams), rounded up and never below 1
        B->>K: rate(billed_pounds(grams))
        K-->>B: 500 + (n - 1) * 200 cents for rate(n)
        B-->>T: that rate, the delivery in cents
        T-->>P: value + delivery
        P-->>M: the total, which main prints
    end
```

A usual adapter holds the provider in a field; here `by_carrier` holds nothing, and the carrier is whichever handler of `CarrierRates` is in force, installed by `main`.

## Una's form

Each side is a capability with its own contract. The shop's says a price is never negative. The carrier's says what it needs, at least one pound, and what it gives, at least 1.00:

```una include="program/src/shipping.una#Shipping..CarrierRates"
--- What the shop's code needs: the price, in cents, of sending a parcel of so many grams.
pub capability Shipping
  op cost(grams: Nat) -> Int
    ensures result >= 0

--- What a carrier offers: a price, in cents, by whole pounds, from one pound up.
pub capability CarrierRates
  op rate(pounds: Nat) -> Int
    requires pounds >= 1
    ensures result >= 100
```

The adapter is a handler of the shop's capability that uses the carrier's. The translation is a function of its own, and its `ensures` state the rounding: enough pounds to hold the weight, one fewer would not, and never fewer than one:

```una include="program/src/shipping.una#grams_per_pound..billed_pounds"
--- The grams in one pound, rounded as the carrier rounds them.
const grams_per_pound: Nat = 454

--- The whole pounds a parcel of `grams` is billed for: enough pounds to hold its weight and no
--- more, and never fewer than one.
pub billed_pounds(grams: Nat) -> Nat
  ensures result >= 1
  ensures grams_per_pound * result >= grams
  ensures result == 1 or grams_per_pound * (result - 1) < grams
=
  max((grams + grams_per_pound - 1) / grams_per_pound, b: 1)
```

```una include="program/src/shipping.una#by_carrier"
--- The shop's capability, over the carrier's: grams become the pounds they are billed for.
handler by_carrier() for Shipping
  uses @carrier: CarrierRates[rate]
  op cost(grams) = @carrier.rate(billed_pounds(grams))
```

What makes the form Una's own is that the adapter is checked against both contracts. Every call it makes to the carrier must meet the carrier's `requires`, and every price it gives back must meet the shop's `ensures`. The verifier proves both from the carrier's promise alone, without reading the carrier's table. [Capabilities](/learn/capabilities/) and [contracts](/learn/contracts/) are the chapters behind this page; the [Decorator](/patterns/design/decorator/) page shows a handler that uses the same capability it provides.

## The program

```una title="program/src/shipping.una" verified="check, run, test" include="program/src/shipping.una"
module shipping

--- What the shop's code needs: the price, in cents, of sending a parcel of so many grams.
pub capability Shipping
  op cost(grams: Nat) -> Int
    ensures result >= 0

--- What a carrier offers: a price, in cents, by whole pounds, from one pound up.
pub capability CarrierRates
  op rate(pounds: Nat) -> Int
    requires pounds >= 1
    ensures result >= 100

--- The total of an order: its value and its delivery. It knows only the shop's capability.
pub total(value: Nat, grams: Nat) -> Int
  ensures result >= value
  uses @shipping: Shipping[cost]
=
  const delivery = @shipping.cost(grams)
  value + delivery

--- What the carrier charges for the first pound, in cents: 5.00.
const first_pound_cents: Int = 500

--- What the carrier charges for each pound after the first, in cents: 2.00.
const next_pound_cents: Int = 200

--- The carrier's table: `first_pound_cents` for the first pound, `next_pound_cents` for each one
--- after it.
handler carrier_table() for CarrierRates
  op rate(pounds) = first_pound_cents + (pounds - 1) * next_pound_cents

--- The grams in one pound, rounded as the carrier rounds them.
const grams_per_pound: Nat = 454

--- The whole pounds a parcel of `grams` is billed for: enough pounds to hold its weight and no
--- more, and never fewer than one.
pub billed_pounds(grams: Nat) -> Nat
  ensures result >= 1
  ensures grams_per_pound * result >= grams
  ensures result == 1 or grams_per_pound * (result - 1) < grams
=
  max((grams + grams_per_pound - 1) / grams_per_pound, b: 1)

--- The shop's capability, over the carrier's: grams become the pounds they are billed for.
handler by_carrier() for Shipping
  uses @carrier: CarrierRates[rate]
  op cost(grams) = @carrier.rate(billed_pounds(grams))

--- The shop's prices, through the carrier.
pub priced(value: Nat, grams: Nat) -> Int
  uses @carrier: CarrierRates[rate]
=
  total(value, grams) with @shipping = by_carrier()

pub main() -> Unit
  uses @console: Console[print]
=
  const weights: List[Nat] = [0, 300, 454, 455, 2000]
  for grams in weights
    const paid = priced(1000, grams) with @carrier = carrier_table()
    @console.print("{grams} g: {paid} cents")

test "a parcel of no weight still pays for one pound"
  given @carrier = carrier_table()
  do priced(1000, grams: 0)
  expect result == 1500

test "exactly one pound pays for one"
  given @carrier = carrier_table()
  do priced(1000, grams: 454)
  expect result == 1500

test "one gram over a pound pays for two"
  given @carrier = carrier_table()
  do priced(1000, grams: 455)
  expect result == 1700

test "two kilograms are billed as five pounds"
  do billed_pounds(2000)
  expect result == 5
```

`una run .` prints the total, in cents, of an order worth 1000 cents, for five weights. Up to 454 grams the parcel pays for one pound, and one gram more pays for two:

```text include="program/expected/output.txt"
0 g: 1500 cents
300 g: 1500 cents
454 g: 1500 cents
455 g: 1700 cents
2000 g: 2300 cents
```

Three things to read in it:

- `total` is the shop's code. It names `Shipping` and would not change for another carrier.
- `priced` is where the adapter is installed. It declares `uses @carrier`, because the adapter needs the carrier, and that need travels to whoever installs the carrier: here, `main`.
- `weights` is declared as a `List[Nat]`: a list of plain literals would be a `List[Int]`, and `priced` takes a `Nat`.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test shipping "a parcel of no weight still pays for one pound" ... ok
test shipping "exactly one pound pays for one" ... ok
test shipping "one gram over a pound pays for two" ... ok
test shipping "two kilograms are billed as five pounds" ... ok

4 tests: 4 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| The adapter never asks the carrier for zero pounds | proven | The `requires` of `rate`, at the call in `by_carrier`, from the `ensures` of `billed_pounds`. |
| The adapter never gives the shop a negative price | proven | The `ensures` of `cost`, from the `ensures` of `rate`. |
| The carrier's table keeps the carrier's promise | proven | The `ensures` of `rate`, against `carrier_table`. |
| Grams are turned into pounds, rounded up: enough to hold the weight, and no more | proven | The `ensures` of `billed_pounds`. |
| The prices of 0, 454, 455 and 2000 g are the ones shown | tested | Four tests and the run, for the weights they name. |
| `grams` holds grams and `pounds` holds pounds | not checked | Both are `Nat`. The types do not tell the two units apart. |
| A real carrier's rates are the ones it charges | not checked | `carrier_table` stands in for it here. A real carrier would be a handler written in Una over a service of the host: the `ensures` of `rate` would still be proven against that handler, and only what the outside service answers would be assumed. This page has none. |

Drop the floor of one pound, with the promise of it, and a parcel of no weight asks the carrier for zero pounds:

```diff include="program..refused/1:src/shipping.una"
--- a/src/shipping.una
+++ b/src/shipping.una
@@ -36,11 +36,10 @@
 --- The whole pounds a parcel of `grams` is billed for: enough pounds to hold its weight and no
 --- more, and never fewer than one.
 pub billed_pounds(grams: Nat) -> Nat
-  ensures result >= 1
   ensures grams_per_pound * result >= grams
   ensures result == 1 or grams_per_pound * (result - 1) < grams
 =
-  max((grams + grams_per_pound - 1) / grams_per_pound, b: 1)
+  (grams + grams_per_pound - 1) / grams_per_pound
 
 --- The shop's capability, over the carrier's: grams become the pounds they are billed for.
 handler by_carrier() for Shipping
```

`una check .` answers with [U5001](/docs/errors/U5001/): the precondition of the carrier's operation is refuted at the call in `by_carrier`, for a parcel of 0 grams.

```text include="refused/1/expected/rendered.txt"
[U5001] Error: precondition `billed_pounds(grams) >= 1` of this call is refuted
    ╭─[ src/shipping.una:47:20 ]
    │
 11 │     requires pounds >= 1
    │              ─────┬─────
    │                   ╰─────── requires clause
    │
 47 │   op cost(grams) = @carrier.rate(billed_pounds(grams))
    │                    ─────────────────┬─────────────────
    │                                     ╰─────────────────── precondition `billed_pounds(grams) >= 1` of this call is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `billed_pounds(grams) >= 1` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, billed_pounds(grams) >= 1) else fail <Variant>`
    │
    │ Note 1: obligation ob-5198c412806f (precondition) is refuted: billed_pounds(grams) >= 1
    │
    │ Note 2: counterexample: grams = 0
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

Write a second adapter that takes the shop's part of the cost off the carrier's price:

```diff include="program..refused/2:src/shipping.una"
--- a/src/shipping.una
+++ b/src/shipping.una
@@ -47,6 +47,14 @@
   uses @carrier: CarrierRates[rate]
   op cost(grams) = @carrier.rate(billed_pounds(grams))
 
+--- A flat price: any parcel at the carrier's price for one pound, less the 1.50 the shop pays
+--- toward each delivery.
+handler flat_discounted() for Shipping
+  uses @carrier: CarrierRates[rate]
+  op cost(grams) =
+    const full = @carrier.rate(1)
+    full - 150
+
 --- The shop's prices, through the carrier.
 pub priced(value: Nat, grams: Nat) -> Int
   uses @carrier: CarrierRates[rate]
```

`una check .` answers with [U5001](/docs/errors/U5001/) again. The verifier does not use the carrier's table, which charges 5.00 for a pound; it uses only the carrier's promise, at least 1.00, and 1.00 less 1.50 is below zero:

```text include="refused/2/expected/diagnostics.txt"
error U5001 at src/shipping.una:56:5: postcondition of `cost` is refuted
  counterexample: grams = 0, result = -50
```

## What it replaces elsewhere

The Adapter pattern is usually a class that implements the interface the code expects, holds an object of the interface the provider offers, and translates each call. Whether the translation respects what each side expects, such as "never zero pounds", is in comments and tests. Where functions are values, an adapter is often a function that wraps another.

In Una the adapter is a handler, the provider is whatever handler of its capability is in force, and nothing is held in a field. Both sides' expectations are contracts, and the adapter is proven against them when the package is checked.

## Limits

- Units are not checked. Grams and pounds are both `Nat`, and an adapter that passed grams as pounds would be accepted, as long as it never passed zero.
- The proof uses the carrier's promise, not its prices. A promise that is too weak, such as "at least 1.00", refuses adapters that would be safe with the real table, as the second refused change shows.
- An adapter is installed with `with` and cannot be stored or returned. Choosing between two carriers from data is a branch with one `with` in each arm.
- A handler holds no state between calls, so an adapter that must remember something across calls, such as a session with the carrier, needs a value its caller owns.
