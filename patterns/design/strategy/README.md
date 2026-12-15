---
pattern: 1
title: Strategy
summary: One piece of code needs a decision made for it, and the way to decide changes from one caller to the next.
editions: ["0.5"]
codes: [U5001]
---

# Strategy

A rule you can swap, and a contract that every rule is proven to keep (design by contract): no rule gives a negative price, and the customer never pays less than the parcel's value.

## The problem

A shop adds the price of delivery to the value of a parcel. How delivery is priced is not one rule: a flat price today, a price by weight for another carrier, free above some value during a campaign. The code that makes the total should not change each time a rule is added, and it should not have to trust that a new rule behaves.

## How it works

Strategy puts one decision behind a single interface, so the code that needs the decision does not know which rule makes it. The caller picks the rule, and the same code runs under any of them. Reach for it when the rule changes from one caller, customer or season to the next, and new rules keep arriving. A rule that never changes needs no interface, and a pure calculation can be passed as a function value. When the rule changes with the state of one thing over time, rather than with the caller, [State](/patterns/design/state/) fits better.

In this entry, `main` asks for a total three times, each time with another handler answering `cost`:

```mermaid
sequenceDiagram
    accTitle: main calls total three times, each with another Shipping handler installed, and free_above prices a parcel above its limit at 0 without asking the rule installed as otherwise
    participant M as main
    participant S as seasonal_total
    participant T as total
    participant F as flat
    participant W as by_weight
    participant A as free_above
    M->>T: total(parcel) with @shipping = flat(price: 900)
    T->>F: cost(parcel)
    F-->>T: 900
    T-->>M: 5400
    M->>T: total(parcel) with @shipping = by_weight(light: 600, heavy: 1400)
    T->>W: cost(parcel)
    W-->>T: 1400, the parcel weighs more than light_up_to, 1000 g
    T-->>M: 5900
    M->>S: seasonal_total(parcel) with @otherwise = flat(price: 900)
    S->>T: total(parcel) with @shipping = free_above(limit: seasonal_free_from)
    T->>A: cost(parcel)
    A-->>T: 0, the value 4500 is at least seasonal_free_from, 4000
    T-->>S: 4500
    S-->>M: 4500
```

Most strategies are objects stored in a field of the code that uses them; here a rule is installed for one call with `with`, and is never a value.

## Una's form

The rule is a capability, and each way of pricing is a handler of it. The function that needs the rule says so in its header with `uses`, and the caller chooses the rule at the call with `with`.

```una include="program/src/checkout.una#Shipping"
--- The rule that prices a delivery. Each way of shipping is one handler of it.
pub capability Shipping
  op cost(parcel: Parcel) -> Int
    ensures result >= 0
```

What makes this Una's own is the last line: the capability's operation carries an `ensures` clause. Every handler is proven against it when the package is checked, and every caller may rely on it. So a rule can be swapped, and no rule can break the promise. [Capabilities](/learn/capabilities/) and [contracts](/learn/contracts/) are the two chapters behind this page.

## The program

```una title="program/src/checkout.una" verified="check, run, test" include="program/src/checkout.una"
module checkout

--- A parcel ready to ship. Weight in grams, value in cents.
pub kind Parcel
  weight: Nat
  value: Nat

--- The rule that prices a delivery. Each way of shipping is one handler of it.
pub capability Shipping
  op cost(parcel: Parcel) -> Int
    ensures result >= 0

--- What the customer pays: the parcel's value and its delivery, by whichever rule is in force.
pub total(parcel: Parcel) -> Int
  ensures result >= parcel.value
  uses @shipping: Shipping[cost]
=
  const delivery = @shipping.cost(parcel)
  parcel.value + delivery

--- One price for any parcel.
handler flat(price: Nat) for Shipping
  op cost(parcel) = price

--- The heaviest parcel, in grams, that ships at the light price: one kilogram.
const light_up_to: Nat = 1000

--- One price up to `light_up_to` grams, another above it.
handler by_weight(light: Nat, heavy: Nat) for Shipping
  op cost(parcel) =
    if parcel.weight <= light_up_to
      light
    else
      heavy

--- Free above a value, and another rule below it.
handler free_above(limit: Nat) for Shipping
  uses @otherwise: Shipping[cost]
  op cost(parcel) =
    if parcel.value >= limit
      0
    else
      @otherwise.cost(parcel)

--- The value, in cents, from which this season's offer ships for free: 40.00.
const seasonal_free_from: Nat = 4000

--- This season's offer: free from `seasonal_free_from`, and below it whatever rule the caller has
--- in force.
pub seasonal_total(parcel: Parcel) -> Int
  ensures result >= parcel.value
  uses @otherwise: Shipping[cost]
=
  const paid = total(parcel) with @shipping = free_above(limit: seasonal_free_from)
  paid

pub main() -> Unit
  uses @console: Console[print]
=
  const parcel = Parcel(weight: 2300, value: 4500)
  const flat_rate = total(parcel) with @shipping = flat(price: 900)
  @console.print("flat: {flat_rate} cents")
  const weighed = total(parcel) with @shipping = by_weight(light: 600, heavy: 1400)
  @console.print("by weight: {weighed} cents")
  const seasonal = seasonal_total(parcel) with @otherwise = flat(price: 900)
  @console.print("free from {seasonal_free_from} cents: {seasonal} cents")

test "a flat price is added to the value"
  given @shipping = flat(price: 900)
  do total(Parcel(weight: 2300, value: 4500))
  expect result == 5400

test "a parcel above a kilogram pays the heavy price"
  given @shipping = by_weight(light: 600, heavy: 1400)
  do total(Parcel(weight: 2300, value: 4500))
  expect result == 5900

test "below the limit, the other rule prices the delivery"
  given @otherwise = flat(price: 900)
  do seasonal_total(Parcel(weight: 2300, value: 2000))
  expect result == 2900
```

`una run .` prints:

```text include="program/expected/output.txt"
flat: 5400 cents
by weight: 5900 cents
free from 4000 cents: 4500 cents
```

Three things to read in it:

- `total` never names a rule. Its header says it needs one, and its own promise, `result >= parcel.value`, is proven from the capability's promise alone.
- `free_above` is a rule made of another rule: a handler may declare its own `uses`. That need does not vanish; it becomes a need of whoever installs the handler, which is why `seasonal_total` declares `@otherwise`.
- The tests install a rule with `given`, the same way `main` does with `with`. A test needs no mocking library.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test checkout "a flat price is added to the value" ... ok
test checkout "a parcel above a kilogram pays the heavy price" ... ok
test checkout "below the limit, the other rule prices the delivery" ... ok

3 tests: 3 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| No rule gives a negative price | proven | Each handler's body is proven against `ensures result >= 0`. |
| The customer never pays less than the parcel's value | proven | The `ensures` of `total` and of `seasonal_total`, for every parcel and every rule. |
| `total` can do nothing but ask for a price | proven | Its header declares `Shipping[cost]` and nothing else: no console, no files, no network. |
| The three rules give the prices the shop expects | tested | Three tests, for the inputs they name. |
| A real carrier's price service gives the prices it charges | not checked | A real rule would be a handler written in Una over a service of the host: the `ensures` of `cost` would still be proven against that handler, and only what the outside service answers would be assumed. This page has none. |

Add a rule that breaks the promise, and the package is refused before it runs:

```diff include="program..refused/1:src/checkout.una"
--- a/src/checkout.una
+++ b/src/checkout.una
@@ -79,3 +79,7 @@
   given @otherwise = flat(price: 900)
   do seasonal_total(Parcel(weight: 2300, value: 2000))
   expect result == 2900
+
+--- A voucher that pays the customer to take the parcel.
+handler voucher(amount: Int) for Shipping
+  op cost(parcel) = 0 - amount
```

`una check .` answers with [U5001](/docs/errors/U5001/) and a counterexample:

```text include="refused/1/expected/rendered.txt"
[U5001] Error: postcondition of `cost` is refuted
    ╭─[ src/checkout.una:85:21 ]
    │
 11 │     ensures result >= 0
    │             ─────┬─────
    │                  ╰─────── ensures clause
    │
 85 │   op cost(parcel) = 0 - amount
    │                     ─────┬────
    │                          ╰────── postcondition of `cost` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `result >= 0` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-be93e35a63e1 (postcondition) is refuted: result >= 0
    │
    │ Note 2: counterexample: amount = 1, result = -1
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

In a language with classes, Strategy is an interface, one class per rule, and an object of one of them stored in a field or passed to a constructor. The interface names the method; what the method must guarantee lives in a comment, and in a test for each class. In Una the guarantee is part of the declaration, and adding a rule that breaks it is an error of `una check`, with a counterexample.

A rule that is a pure calculation and needs no promise can also be passed as a function value, of type `fn(Parcel) -> Int`. That is the shorter form; it carries no `ensures`.

## Limits

- A rule is not a value. A handler is installed with `with` or `given` and cannot be stored in a record or returned. To pick a rule from data, branch at the call: one `with` in each arm.
- The solver does not multiply two unknowns. Of a product of two values, such as a price per kilogram, `kilos * per_kilo`, it knows only the sign: a rule that must stay below a bound or above a floor is answered with [U5002](/docs/errors/U5002/), "could not be proven", and an unknown is an error, never a pass. The rule above uses two fixed prices instead.
- Authority travels up. A rule built on another rule, or on a service, makes every installer declare that need. That is the design, and it makes headers longer.
