---
pattern: 1
title: State
summary: Something moves through stages, each stage allows different actions, and a stage must not be forgotten when another is added.
editions: ["0.5"]
codes: [U2007, U5001]
---

# State

The stages are the variants of one kind, each with only the data it has, and one total `when` says what each action does in each stage.

## The problem

An order in a shop starts as a cart, is paid, is shipped, or is cancelled. What the customer may do depends on the stage. Items can be added only to a cart. A paid order can be cancelled with the money back. A shipped order can no longer be cancelled. Each stage also knows different things: a cart knows how many items it holds, a paid order knows what was paid, a cancelled one knows what was refunded. When someone adds a new stage, such as a returned order, every place that decides by stage must learn about it, and nothing should let one be missed.

## How it works

The State pattern models something that moves through stages, where what an action does depends on the current stage. Each stage holds only what is known in it, and the rules say which action moves it to which stage. Reach for it when there are several stages and several actions, and the rules differ from one stage to the next. With two stages and one action, a flag and an `if` say the same thing more simply, and when an earlier stage must be brought back for an undo, a [Memento](/patterns/design/memento/) is the piece to add.

`step` and its helper `in_cart` move an order between the four stages of this entry's program:

```mermaid
stateDiagram-v2
    accTitle: step moves an order from Cart to Paid, Shipped or Cancelled, and a shipped or cancelled order stays as it is whatever the action
    direction LR
    [*] --> Cart: main starts with an empty cart
    Cart --> Cart: Add, one more item
    Cart --> Cart: Pay with no items, or Ship, unchanged
    Cart --> Paid: Pay, when the cart holds items
    Cart --> Cancelled: Cancel, refund 0
    Paid --> Shipped: Ship, keeps the cents
    Paid --> Cancelled: Cancel, refund the cents
    Paid --> Paid: Add or Pay, unchanged by the else arm
    Shipped --> Shipped: any action, unchanged
    Cancelled --> Cancelled: any action, unchanged
```

Many state machines refuse an action that does not fit the stage; this one returns the order as it was, so the late `Cancel` of the run prints the shipped order a second time.

## Una's form

The stages are a sum kind. Each variant carries the fields that exist in that stage, and no others, so a cart has no amount paid and a cancelled order has no item count. The actions are a second sum kind.

```una include="program/src/orders.una#Order..Action"
--- Where an order is. Each state carries what is known in it, and nothing else.
pub kind Order = Cart(items: Nat) | Paid(cents: Nat) | Shipped(cents: Nat) | Cancelled(refund: Nat)

--- What a customer or the warehouse asks of an order.
pub kind Action = Add | Pay(cents: Nat) | Ship | Cancel
```

The behavior is one function that takes a stage and an action and returns the next stage. It decides with `when`, and a `when` over a sum kind with no `else` must name every variant: the checker refuses one that misses a stage. What matters about the machine is stated as `ensures` clauses, and the verifier proves them for every stage and every action.

```una include="program/src/orders.una#step"
--- The order after an action. An action that does not fit the state changes nothing.
pub step(order: Order, action: Action) -> Order
  ensures not (order is Shipped) or result == order
  ensures not (order is Cancelled) or result == order
=
  when order
    is Cart(items) -> in_cart(items, action)
    is Paid(cents) ->
      when action
        is Ship -> Shipped(cents)
        is Cancel -> Cancelled(refund: cents)
        else -> order
    is Shipped -> order
    is Cancelled -> order
```

What makes the form Una's own is that the stages are not objects that each hold part of the logic. They are values, compared with `==`, printed, and tested like any other value, and the two rules that matter, "a shipped order never changes" and "a cancelled order never changes", are proven, not documented. [Kinds](/learn/kinds/), [choices](/learn/choices/) and [contracts](/learn/contracts/) are the chapters behind this page.

## The program

```una title="program/src/orders.una" verified="check, run, test" include="program/src/orders.una"
module orders

--- Where an order is. Each state carries what is known in it, and nothing else.
pub kind Order = Cart(items: Nat) | Paid(cents: Nat) | Shipped(cents: Nat) | Cancelled(refund: Nat)

--- What a customer or the warehouse asks of an order.
pub kind Action = Add | Pay(cents: Nat) | Ship | Cancel

--- The order after an action. An action that does not fit the state changes nothing.
pub step(order: Order, action: Action) -> Order
  ensures not (order is Shipped) or result == order
  ensures not (order is Cancelled) or result == order
=
  when order
    is Cart(items) -> in_cart(items, action)
    is Paid(cents) ->
      when action
        is Ship -> Shipped(cents)
        is Cancel -> Cancelled(refund: cents)
        else -> order
    is Shipped -> order
    is Cancelled -> order

in_cart(items: Nat, action: Action) -> Order
=
  when action
    is Add -> Cart(items: items + 1)
    is Pay(cents) -> if items > 0 then Paid(cents) else Cart(items)
    is Ship -> Cart(items)
    is Cancel -> Cancelled(refund: 0)

--- An order, for a person to read.
pub describe(order: Order) -> Text
=
  when order
    is Cart(items) -> "cart: {items} items"
    is Paid(cents) -> "paid {cents}, waiting to ship"
    is Shipped(cents) -> "shipped, {cents} paid"
    is Cancelled(refund) -> "cancelled, {refund} refunded"

pub main() -> Unit
  uses @console: Console[print]
=
  var order = Cart(items: 0)
  for action in [Add, Add, Pay(cents: 4500), Ship, Cancel]
    order = step(order, action)
    @console.print(describe(order))

test "an empty cart cannot be paid"
  do step(Cart(items: 0), action: Pay(cents: 100))
  expect result == Cart(items: 0)

test "a paid order can still be cancelled, with the money back"
  do step(Paid(cents: 4500), action: Cancel)
  expect result == Cancelled(refund: 4500)

test "a shipped order is not cancelled"
  do step(Shipped(cents: 4500), action: Cancel)
  expect result == Shipped(cents: 4500)
```

`una run .` prints one line after each action of `main`: two items added, the payment, the shipping, and a late request to cancel, which changes nothing:

```text include="program/expected/output.txt"
cart: 1 items
cart: 2 items
paid 4500, waiting to ship
shipped, 4500 paid
shipped, 4500 paid
```

Three things to read in it:

- `step` handles the cart in a private helper, `in_cart`, and the other stages inline. A stage with many actions can have a function of its own, and the `when` in `step` still names every stage.
- `else -> order` in the arm for `Paid` is a choice: every action not named leaves a paid order as it is. An `else` also means a new action will not be noticed there; the arms over `Order` have no `else`, so a new stage will be.
- The order is a `var` in `main`, and each step replaces it with a new value. Nothing else holds the order, so nothing else sees it change.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test orders "an empty cart cannot be paid" ... ok
test orders "a paid order can still be cancelled, with the money back" ... ok
test orders "a shipped order is not cancelled" ... ok

3 tests: 3 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| Every stage is handled by `step` and by `describe` | proven | A rule of the checker: a `when` over a sum kind with no `else` names every variant. |
| A shipped order never changes, whatever the action | proven | The first `ensures` of `step`, for every order and every action. |
| A cancelled order never changes | proven | The second `ensures` of `step`. |
| A stage holds only the data that exists in it | by construction | Each variant declares its own fields; a `Cart` has no `cents` to read. |
| An empty cart cannot be paid, and a paid order is refunded in full | tested | Three tests, for the inputs they name. |
| The amount paid is what the customer was charged | assumed | `step` takes the amount as given; a payment service would establish it. |

Add a stage, `Returned`, and forget to teach the functions about it:

```diff include="program..refused/1:src/orders.una"
--- a/src/orders.una
+++ b/src/orders.una
@@ -1,7 +1,7 @@
 module orders
 
 --- Where an order is. Each state carries what is known in it, and nothing else.
-pub kind Order = Cart(items: Nat) | Paid(cents: Nat) | Shipped(cents: Nat) | Cancelled(refund: Nat)
+pub kind Order = Cart(items: Nat) | Paid(cents: Nat) | Shipped(cents: Nat) | Cancelled(refund: Nat) | Returned(refund: Nat)
 
 --- What a customer or the warehouse asks of an order.
 pub kind Action = Add | Pay(cents: Nat) | Ship | Cancel
```

`una check .` answers with [U2007](/docs/errors/U2007/), once for each `when` that misses the new stage:

```text include="refused/1/expected/rendered.txt"
[U2007] Error: `when` does not match variant `Returned` of `Order`
    ╭─[ src/orders.una:14:3 ]
    │
 14 │   when order
    │   ──┬─
    │     ╰─── `when` does not match variant `Returned` of `Order`
    │
    │ Help: repair 1: add an arm for each missing variant, such as `is Returned`, or an `else` arm
    │
    │ Note: run `una explain U2007` for an explanation
────╯
[U2007] Error: `when` does not match variant `Returned` of `Order`
    ╭─[ src/orders.una:35:3 ]
    │
 35 │   when order
    │   ──┬─
    │     ╰─── `when` does not match variant `Returned` of `Order`
    │
    │ Help: repair 1: add an arm for each missing variant, such as `is Returned`, or an `else` arm
    │
    │ Note: run `una explain U2007` for an explanation
────╯
```

Let a shipped order be cancelled, and the first promise of `step` is broken:

```diff include="program..refused/2:src/orders.una"
--- a/src/orders.una
+++ b/src/orders.una
@@ -18,7 +18,7 @@
         is Ship -> Shipped(cents)
         is Cancel -> Cancelled(refund: cents)
         else -> order
-    is Shipped -> order
+    is Shipped(cents) -> if action == Cancel then Cancelled(refund: cents) else order
     is Cancelled -> order
 
 in_cart(items: Nat, action: Action) -> Order
```

`una check .` answers with [U5001](/docs/errors/U5001/) and a counterexample: a shipped order and the action `Cancel`.

```text include="refused/2/expected/rendered.txt"
[U5001] Error: postcondition of `step` is refuted
    ╭─[ src/orders.una:21:51 ]
    │
 11 │   ensures not (order is Shipped) or result == order
    │           ────────────────────┬────────────────────
    │                               ╰────────────────────── ensures clause
    │
 21 │     is Shipped(cents) -> if action == Cancel then Cancelled(refund: cents) else order
    │                                                   ────────────┬───────────
    │                                                               ╰───────────── postcondition of `step` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `not (order is Shipped) or result == order` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-d3284d0372f4 (postcondition) is refuted: not (order is Shipped) or result == order
    │
    │ Note 2: counterexample: action = Cancel, order = Shipped, order.cents = 0, order.items = 0, result = Cancelled
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

The State pattern is often written as an interface with one method per action, a class per stage that implements it, and a context object that holds the current stage in a field and swaps it. Each class holds its part of the logic, and adding a stage means adding a class; whether every class handles every action is left to the interface, and whether a shipped order can be cancelled is left to the code of one class and a test. Where a language has sum types and exhaustive matching, the form is close to this page's, and the difference here is the `ensures` clauses.

In Una the stage is a value of a sum kind, the logic for every stage is in one function, and the context is whoever holds the value. Adding a stage is one line in the kind, and the checker then lists every place that must handle it.

## Limits

- The logic is grouped by action and stage in one function, not spread over one unit per stage. With many stages and many actions the `when` grows; split it with helpers like `in_cart`, as the program does.
- An `else` arm silences the check for what it covers. The arms over `Paid` use one, so a new action would be ignored by a paid order without a word from the checker.
- The `ensures` clauses say what never changes. They do not say that every stage can be reached, or that an order always ends; nothing here checks that.
- The stage is a value, so two copies of an order can go different ways. Keeping one current stage is up to the code that holds it.
