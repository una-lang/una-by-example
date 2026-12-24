---
pattern: 1
title: Typestate
summary: Something moves through stages, an action is allowed in some stages only, and calling it in the wrong one must be impossible, not just checked.
editions: ["0.5"]
codes: [U2001, U2017, U5001]
---

# Typestate

The stage of an order is part of its type, `Order[Draft]` or `Order[Paid]`, and each step is a function from one of those types to the next, so a step taken in the wrong stage does not compile.

## The problem

An order in a shop is filled, paid for, and then either shipped or refunded. Items can be added only while it is being filled. Only an order that holds an item can be paid for. Only a paid order can be shipped, and only a paid order that has not shipped can be refunded. Each stage also knows different things: a paid order has a receipt, a shipped one a tracking code. A mistake here costs money. Ship an order nobody paid for, or ship one and refund it too, and the shop loses the goods, the money, or both. A check that runs when the order is processed finds such a mistake only on the day an order takes that path.

## How it works

A typestate makes each stage a type of its own, and each action a function that accepts the stage it is allowed in and returns the next one. A program that calls an action in the wrong stage is not wrong at run time: it is refused before it runs, because the types do not match. Reach for it when the order of the steps is fixed and known where the code is written, and calling a step out of order is a bug, not an input to handle. When the stage depends on data that arrives while the program runs, such as orders read from a queue, or when one function must take an order in any stage and decide what to do, the stages are the variants of one sum kind, as in [State](/patterns/design/state/).

The five functions of this entry's program move an order through four types:

```mermaid
stateDiagram-v2
    accTitle: open makes an Order of Draft, add_item returns another draft with one more item, pay turns a draft with an item into an Order of Paid, and a paid order is either shipped or refunded
    direction LR
    [*] --> Draft: open, no items and 0 cents
    Draft --> Draft: add_item, one more item at its price
    Draft --> Paid: pay, when the draft holds an item
    Paid --> Shipped: ship, same total and receipt
    Paid --> Refunded: refund, the whole total back
```

There is no arrow out of `Shipped` or `Refunded`, so no function takes an order in those stages to another one. Each step also takes the binding it is given: the name that held the order before the step cannot be used again, so the same `paid` cannot be handed to `ship` and then to `refund`. A copy of the order made before the step is another binding, and it can; the last part of the page says what that leaves open.

## Una's form

Each stage is a record kind with the fields known in it, and nothing else. The stage kinds are private to the module, written `kind` without `pub`: another module can use an `Order[Paid]` that `pay` returns, but it cannot write a `Paid` of its own. A refined kind keeps amounts at zero or more and codes non-empty. The order itself is a generic kind: `Order[S]` has a number and a state of type `S`, and `Order[Draft]` and `Order[Paid]` are two different types.

```una include="program/src/orders.una#Cents..Order"
--- An amount of money in cents, never below zero.
pub kind Cents = Int where it >= 0

--- An order number. The shop counts from 1.
pub kind OrderId = Int where it > 0

--- A receipt or a tracking code. An empty one identifies nothing.
pub kind Label = Text where it.len > 0

--- An order the customer is still filling.
kind Draft
  items: Nat
  total: Cents

--- An order the customer paid for, waiting for the warehouse.
kind Paid
  items: Nat
  total: Cents
  receipt: Label

--- An order handed to the carrier.
kind Shipped
  total: Cents
  receipt: Label
  tracking: Label

--- An order paid for, then refunded before it left the warehouse.
kind Refunded
  refund: Cents
  receipt: Label

--- An order in the state `S`. The state is part of the type: `Order[Draft]` and `Order[Paid]`
--- are two types, and a function names the one it accepts.
pub kind Order[S]
  id: OrderId
  state: S
```

A step is a function whose header carries the rule. Its parameter's type says which stage it accepts, its return type which stage comes next, `requires` what else must hold before it, and each `ensures` ties the new order to the old one. The parameter is passed with `take`, so the caller's binding ends at the call: the caller cannot hand the same name to a second step.

```una include="program/src/orders.una#pay"
--- Pays for a draft that holds at least one item. The amount paid is the draft's total.
pub pay(take order: Order[Draft], receipt: Label) -> Order[Paid]
  requires order.state.items > 0
  ensures result.id == order.id
  ensures result.state.items == order.state.items
  ensures result.state.total == order.state.total
  ensures result.state.receipt == receipt
=
  Order(id: order.id,
    state: Paid(items: order.state.items, total: order.state.total, receipt: receipt)
  )
```

Code that is the same in every stage is written once, as a generic function:

```una include="program/src/orders.una#heading"
--- How an order is named, whatever its state: one function for every `Order[S]`.
pub heading[S](order: Order[S]) -> Text = "order {order.id}"
```

What makes the form Una's own is that three tools stack on one header. The type checker refuses a step in the wrong stage, `take` refuses a second use of a binding a step has taken, and the verifier proves that each step keeps the order's number and carries its money forward. [Kinds](/learn/kinds/) teaches record and generic kinds, [contracts](/learn/contracts/) refined kinds, `requires` and `ensures`, and [memory](/learn/memory/) `take`.

## The program

```una title="program/src/orders.una" verified="check, run, test" include="program/src/orders.una"
module orders

--- An amount of money in cents, never below zero.
pub kind Cents = Int where it >= 0

--- An order number. The shop counts from 1.
pub kind OrderId = Int where it > 0

--- A receipt or a tracking code. An empty one identifies nothing.
pub kind Label = Text where it.len > 0

--- An order the customer is still filling.
kind Draft
  items: Nat
  total: Cents

--- An order the customer paid for, waiting for the warehouse.
kind Paid
  items: Nat
  total: Cents
  receipt: Label

--- An order handed to the carrier.
kind Shipped
  total: Cents
  receipt: Label
  tracking: Label

--- An order paid for, then refunded before it left the warehouse.
kind Refunded
  refund: Cents
  receipt: Label

--- An order in the state `S`. The state is part of the type: `Order[Draft]` and `Order[Paid]`
--- are two types, and a function names the one it accepts.
pub kind Order[S]
  id: OrderId
  state: S

--- A new order, with nothing in it.
pub open(id: OrderId) -> Order[Draft]
  ensures result.id == id
  ensures result.state.items == 0 and result.state.total == 0
=
  Order(id: id, state: Draft(items: 0, total: 0))

--- The draft with one more item, at its price.
pub add_item(take order: Order[Draft], price: Cents) -> Order[Draft]
  ensures result.id == order.id
  ensures result.state.items == order.state.items + 1
  ensures result.state.total == order.state.total + price
=
  const total = order.state.total + price
  Order(id: order.id, state: Draft(items: order.state.items + 1, total: total))

--- Pays for a draft that holds at least one item. The amount paid is the draft's total.
pub pay(take order: Order[Draft], receipt: Label) -> Order[Paid]
  requires order.state.items > 0
  ensures result.id == order.id
  ensures result.state.items == order.state.items
  ensures result.state.total == order.state.total
  ensures result.state.receipt == receipt
=
  Order(id: order.id,
    state: Paid(items: order.state.items, total: order.state.total, receipt: receipt)
  )

--- Hands a paid order to the carrier. Only a paid order can be shipped.
pub ship(take order: Order[Paid], tracking: Label) -> Order[Shipped]
  ensures result.id == order.id
  ensures result.state.total == order.state.total
  ensures result.state.receipt == order.state.receipt
  ensures result.state.tracking == tracking
=
  Order(id: order.id,
    state: Shipped(total: order.state.total, receipt: order.state.receipt, tracking: tracking)
  )

--- Gives the money back for a paid order that has not shipped: all of it.
pub refund(take order: Order[Paid]) -> Order[Refunded]
  ensures result.id == order.id
  ensures result.state.refund == order.state.total
  ensures result.state.receipt == order.state.receipt
=
  Order(id: order.id, state: Refunded(refund: order.state.total, receipt: order.state.receipt))

--- How an order is named, whatever its state: one function for every `Order[S]`.
pub heading[S](order: Order[S]) -> Text = "order {order.id}"

--- A shipped order, for a person to read.
pub shipped_line(order: Order[Shipped]) -> Text = "{heading(order)}: shipped, {order.state.total} cents paid with {order.state.receipt}, tracking {order.state.tracking}"

--- A refunded order, for a person to read.
pub refunded_line(order: Order[Refunded]) -> Text = "{heading(order)}: refunded, {order.state.refund} cents back on {order.state.receipt}"

--- Order 1: two items, paid, then shipped.
pub delivered() -> Order[Shipped]
=
  const draft = open(1)
  const one = add_item(take draft, price: 2500)
  const two = add_item(take one, price: 1999)
  const paid = pay(take two, receipt: "rcpt-0042")
  ship(take paid, tracking: "1Z-999-AA")

--- Order 2: one item, paid, then refunded before it shipped.
pub cancelled() -> Order[Refunded]
=
  const draft = open(2)
  const one = add_item(take draft, price: 4500)
  const paid = pay(take one, receipt: "rcpt-0043")
  refund(take paid)

pub main() -> Unit
  uses @console: Console[print]
=
  @console.print(shipped_line(delivered()))
  @console.print(refunded_line(cancelled()))

test "a shipped order keeps the total that was paid"
  do delivered()
  expect result.state.total == 4499

test "a refund gives back everything that was paid"
  do cancelled()
  expect result.state.refund == 4500

test "a new order is named by its number"
  do heading(open(3))
  expect result == "order 3"
```

`una run .` prints one line for each order: the first is filled with two items, paid and shipped; the second is paid and refunded:

```text include="program/expected/output.txt"
order 1: shipped, 4499 cents paid with rcpt-0042, tracking 1Z-999-AA
order 2: refunded, 4500 cents back on rcpt-0043
```

Three things to read in it:

- Each stage of `delivered` is a new `const` with a new type: `draft`, `one` and `two` are `Order[Draft]`, `paid` is `Order[Paid]`. No binding changes, and each is used once, by the step after it.
- `shipped_line` reads `tracking` and `refunded_line` reads `refund`. A function that takes an `Order[Paid]` has no tracking code to read, so a line that printed one for a paid order would not compile.
- `pay` has a `requires`. The type says the order is a draft; the `requires` says the draft holds an item, a fact about a value that no type of this program states. The verifier proves it at both calls, from the `ensures` of `open` and `add_item`.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test orders "a shipped order keeps the total that was paid" ... ok
test orders "a refund gives back everything that was paid" ... ok
test orders "a new order is named by its number" ... ok

3 tests: 3 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| Items are added to a draft only, and only a paid order is shipped or refunded | proven | A rule of the checker: each step's parameter has one stage's type. A paid order written as a literal is the fourth limit below. |
| A binding a step has taken is not used again | proven | A rule of the checker: `take` ends the binding at the call. |
| One order takes one step from each stage: a paid order is never both shipped and refunded | not checked | A copy made before the step takes a second one: the first limit below. |
| `pay` never returns a paid order with no item | proven | The `requires` of `pay`, at each call. A paid order written as a literal in the module is not held to it. |
| Each step keeps the order's number, and the total paid is the total of the items | proven | The `ensures` of `open`, `add_item` and `pay`. |
| A shipped order keeps its total and receipt, and a refund is the whole total | proven | The `ensures` of `ship` and `refund`. |
| Amounts are never below zero, order numbers start at 1, and no code is empty | proven | The refined kinds, at each place a value enters one. |
| A stage holds only what is known in it | by construction | Each stage is its own record; a `Paid` has no `tracking` to read. |
| The two orders of the program end as printed | tested | Three tests, for the orders they name. |
| A receipt stands for a real payment, and a tracking code for a real parcel | assumed | The program takes them as given; a payment service and a carrier would establish them. |

Ship an order without paying for it:

```diff include="program..refused/1:src/orders.una"
--- a/src/orders.una
+++ b/src/orders.una
@@ -99,8 +99,7 @@
   const draft = open(1)
   const one = add_item(take draft, price: 2500)
   const two = add_item(take one, price: 1999)
-  const paid = pay(take two, receipt: "rcpt-0042")
-  ship(take paid, tracking: "1Z-999-AA")
+  ship(take two, tracking: "1Z-999-AA")
 
 --- Order 2: one item, paid, then refunded before it shipped.
 pub cancelled() -> Order[Refunded]
```

`una check .` answers with [U2001](/docs/errors/U2001/): `ship` wants an `Order[Paid]`, and `two` is an `Order[Draft]`. No test had to take this path for the mistake to be found.

```text include="refused/1/expected/rendered.txt"
[U2001] Error: argument `order` of `ship` must be `Order[Paid]`, found `Order[Draft]`
     ╭─[ src/orders.una:102:13 ]
     │
 102 │   ship(take two, tracking: "1Z-999-AA")
     │             ─┬─
     │              ╰─── argument `order` of `ship` must be `Order[Paid]`, found `Order[Draft]`
     │
     │ Note: run `una explain U2001` for an explanation
─────╯
```

Ship a paid order, then refund the same order:

```diff include="program..refused/2:src/orders.una"
--- a/src/orders.una
+++ b/src/orders.una
@@ -108,6 +108,7 @@
   const draft = open(2)
   const one = add_item(take draft, price: 4500)
   const paid = pay(take one, receipt: "rcpt-0043")
+  const sent = ship(take paid, tracking: "1Z-999-AB")
   refund(take paid)
 
 pub main() -> Unit
```

Both calls have the right types: `paid` is an `Order[Paid]`, and both `ship` and `refund` accept one. `una check .` answers with [U2017](/docs/errors/U2017/), because `ship` took the binding `paid`. That is exactly what this refusal shows: the same name cannot reach two steps. It does not show that the order cannot; a copy, `const copy = paid`, made before `ship`, is the first limit below.

```text include="refused/2/expected/rendered.txt"
[U2017] Error: `paid` was passed by `take`, so it cannot be used afterwards
     ╭─[ src/orders.una:112:15 ]
     │
 111 │   const sent = ship(take paid, tracking: "1Z-999-AB")
     │                          ──┬─
     │                            ╰─── passed by `take` here
 112 │   refund(take paid)
     │               ──┬─
     │                 ╰─── `paid` was passed by `take`, so it cannot be used afterwards
     │
     │ Note: run `una explain U2017` for an explanation
─────╯
```

Add one cent too many to each item:

```diff include="program..refused/3:src/orders.una"
--- a/src/orders.una
+++ b/src/orders.una
@@ -50,7 +50,7 @@
   ensures result.state.items == order.state.items + 1
   ensures result.state.total == order.state.total + price
 =
-  const total = order.state.total + price
+  const total = order.state.total + price + 1
   Order(id: order.id, state: Draft(items: order.state.items + 1, total: total))
 
 --- Pays for a draft that holds at least one item. The amount paid is the draft's total.
```

The types still match, so the type checker has nothing to say. The verifier refutes the third `ensures` of `add_item` with [U5001](/docs/errors/U5001/), and its counterexample is an order whose total is 0 and a price of 0, whose new total is 1:

```text include="refused/3/expected/rendered.txt"
[U5001] Error: postcondition of `add_item` is refuted
    ╭─[ src/orders.una:54:3 ]
    │
 51 │   ensures result.state.total == order.state.total + price
    │           ───────────────────────┬───────────────────────
    │                                  ╰───────────────────────── ensures clause
    │
 54 │   Order(id: order.id, state: Draft(items: order.state.items + 1, total: total))
    │   ──────────────────────────────────────┬──────────────────────────────────────
    │                                         ╰──────────────────────────────────────── postcondition of `add_item` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `result.state.total == order.state.total + price` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-b9a6ef58a96c (postcondition) is refuted: result.state.total == order.state.total + price
    │
    │ Note 2: counterexample: order = Order#0, order.id = 1, order.state = S#0, order.state.total = 0, price = 0, result = Order#1, result.state = S#1, result.state.total = 1
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

The state's values appear in the counterexample as `S#0` and `S#1`.

## What it replaces elsewhere

Where a language has no typestate, an order is one class with a status field, and each method starts by checking the status: `ship` throws when the order is not paid. The rule is right, but it is found at run time, on the order that takes the wrong path, and a test must take that path to find it first. A language with generic types can carry the stage in a type parameter, as this page does, with phantom types or one class per stage. What is usually left open is the old value: after `ship`, the variable that held the paid order still holds it, and nothing stops a second call from it. Languages with linear types, or with move semantics for a value that cannot be copied, close that gap for the value itself.

In Una a value is copied when it is bound again, and `take` ends a binding, not the value: it closes the gap for the name, not for a copy. What Una adds is that the checks sit in the step's header: the stage in the parameter's type, the end of the binding in `take`, and the arithmetic in `ensures`, proven for every input the step accepts.

## Limits

- `take` ends a binding, not a value. Values in Una are copied, so `const copy = paid` before `ship(take paid, ...)` leaves a second paid order that `refund(take copy)` accepts, and the package checks. In code that copies an order, review that only one copy goes on to a step.
- The stage must be known where the code is written. An order whose stage is decided while the program runs, read from a file or a queue, needs a sum kind and a `when`, as in [State](/patterns/design/state/), and the type checker no longer separates the stages for it.
- A type parameter cannot be limited to the four stages. `Order[Int]` is a valid type, and a generic function such as `heading` accepts an order in any stage. A step allowed from two stages, such as a cancel from `Draft` or `Paid`, is two functions, one for each. And a generic step, `skip[S](take order: Order[S], ...) -> Order[Shipped]`, would check and move an order in any stage to `Shipped`.
- The type records the stage, not the path that led to it. Inside the module `orders`, a literal such as `Order(id: 5, state: Paid(items: 0, total: 0, receipt: "x"))` builds a paid order that nobody paid for, so keep such literals in the steps and review the module as the one place that makes stages. If `Paid` were `pub`, any module that imports both could do the same, in this package or another. Making the stage kinds private stops that in other modules, which get [U1004](/docs/errors/U1004/). It does not stop the module itself, and it does not stop another module from writing `Order(id: 9, state: paid.state)`, which puts a real paid state under another number: `Order` is `pub`, and Una makes a declaration `pub` or private, not a field.
- `take` makes every step a statement of its own, bound with `const`: two steps cannot be nested in one expression, and a test's `do` line cannot take a value. The tests call `delivered` and `cancelled`, which run the steps.
- The `ensures` clauses say how each step relates its result to its input. They say nothing about an order that is never shipped or refunded: a draft that is dropped is not a mistake for the checker.
