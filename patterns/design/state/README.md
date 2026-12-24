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

An order in a shop starts as a cart, is paid, is shipped, or is cancelled. What the customer may do depends on the stage. Items can be added only to a cart. A paid order can be cancelled with the money back. A shipped order can no longer be cancelled. Each stage also knows different things: a cart knows how many items it holds and what they cost, a paid order knows what was paid, a cancelled one knows what was refunded. A payment must be the cart's total, and an action that does not fit the stage must be refused with a reason, not dropped. When someone adds a new stage, such as a returned order, every place that decides by stage must learn about it, and nothing should let one be missed.

## How it works

The State pattern models something that moves through stages, where what an action does depends on the current stage. Each stage holds only what is known in it, and the rules say which action moves it to which stage. Reach for it when there are several stages and several actions, and the rules differ from one stage to the next. With two stages and one action, a flag and an `if` say the same thing more simply, and when an earlier stage must be brought back for an undo, a [Memento](/patterns/design/memento/) is the piece to add.

`step` and its helper `in_cart` move an order between the four stages of this entry's program:

```mermaid
stateDiagram-v2
    accTitle: step moves an order from Cart to Paid, Shipped or Cancelled, refuses an action that does not fit the stage, and a shipped or cancelled order refuses every action
    direction LR
    [*] --> Cart: main starts with an empty cart
    Cart --> Cart: Add, one more item and its price
    Cart --> Paid: Pay, of exactly the cart's total, when it holds items
    Cart --> Cancelled: Cancel, refund 0
    Paid --> Shipped: Ship, keeps the cents
    Paid --> Cancelled: Cancel, refund the cents
    Shipped --> [*]: closed, every action refused
    Cancelled --> [*]: closed, every action refused
```

An arrow the diagram does not draw is a refusal: `step` fails with a `Refusal` that says why, such as a payment of the wrong amount, shipping a cart that is not paid, or any action on a closed order. The order stays as it was.

## Una's form

The stages are a sum kind. Each variant carries the fields that exist in that stage, and no others, so a cart has no amount paid and a cancelled order has no item count. The actions are a second sum kind, and the reasons to refuse one a third.

```una include="program/src/orders.una#Basket..Refusal"
--- What a cart holds: how many items, and what they cost together.
pub kind Basket
  items: Nat
  cents: Nat

--- Where an order is. Each state carries what is known in it, and nothing else.
pub kind Order = Cart(basket: Basket) | Paid(cents: Nat) | Shipped(cents: Nat) | Cancelled(refund: Nat)

--- What a customer or the warehouse asks of an order.
pub kind Action = Add(cents: Nat) | Pay(cents: Nat) | Ship | Cancel

--- Why an action does not fit the state the order is in.
pub kind Refusal = EmptyCart | WrongAmount(due: Nat, offered: Nat) | NotPaid | AlreadyPaid | Closed
```

The behavior is one function that takes a stage and an action and returns the next stage, or fails with the reason it refuses. It decides with `when`, and a `when` over a sum kind with no `else` must name every variant: the checker refuses one that misses a stage. What matters about the machine is stated as `ensures` clauses, and the verifier proves them for every stage and every action.

```una include="program/src/orders.una#step"
--- The order after an action, or why the action does not fit. A shipped or cancelled order is
--- closed, and refuses every action.
pub step(order: Order, action: Action) -> Order
  ensures not (order is Shipped) and not (order is Cancelled)
  ensures result is Shipped implies order is Paid
  fails Refusal
=
  when order
    is Cart(basket) ->
      in_cart(basket, action)
        if error pass
    is Paid(cents) ->
      when action
        is Ship -> Shipped(cents)
        is Cancel -> Cancelled(refund: cents)
        else -> fail AlreadyPaid
    is Shipped -> fail Closed
    is Cancelled -> fail Closed
```

What makes the form Una's own is that the stages are not objects that each hold part of the logic. They are values, compared with `==`, printed, and tested like any other value, and the two rules that matter, "a shipped or cancelled order accepts no action" and "an order is shipped only after it was paid", are proven, not documented. [Kinds](/learn/kinds/), [choices](/learn/choices/) and [contracts](/learn/contracts/) are the chapters behind this page.

## The program

```una title="program/src/orders.una" verified="check, run, test" include="program/src/orders.una"
module orders

--- What a cart holds: how many items, and what they cost together.
pub kind Basket
  items: Nat
  cents: Nat

--- Where an order is. Each state carries what is known in it, and nothing else.
pub kind Order = Cart(basket: Basket) | Paid(cents: Nat) | Shipped(cents: Nat) | Cancelled(refund: Nat)

--- What a customer or the warehouse asks of an order.
pub kind Action = Add(cents: Nat) | Pay(cents: Nat) | Ship | Cancel

--- Why an action does not fit the state the order is in.
pub kind Refusal = EmptyCart | WrongAmount(due: Nat, offered: Nat) | NotPaid | AlreadyPaid | Closed

--- The order after an action, or why the action does not fit. A shipped or cancelled order is
--- closed, and refuses every action.
pub step(order: Order, action: Action) -> Order
  ensures not (order is Shipped) and not (order is Cancelled)
  ensures result is Shipped implies order is Paid
  fails Refusal
=
  when order
    is Cart(basket) ->
      in_cart(basket, action)
        if error pass
    is Paid(cents) ->
      when action
        is Ship -> Shipped(cents)
        is Cancel -> Cancelled(refund: cents)
        else -> fail AlreadyPaid
    is Shipped -> fail Closed
    is Cancelled -> fail Closed

in_cart(basket: Basket, action: Action) -> Order
  ensures not (result is Shipped)
  fails Refusal
=
  when action
    is Add(cents) -> Cart(basket: Basket(items: basket.items + 1, cents: basket.cents + cents))
    is Pay(cents) ->
      if basket.items == 0
        fail EmptyCart
      else if cents != basket.cents
        fail WrongAmount(due: basket.cents, offered: cents)
      else
        Paid(cents)
    is Ship -> fail NotPaid
    is Cancel -> Cancelled(refund: 0)

--- A number of items, in words that agree with it.
counted(items: Nat) -> Text = if items == 1 then "1 item" else "{items} items"

--- An order, for a person to read.
pub describe(order: Order) -> Text
=
  when order
    is Cart(basket) -> "cart: {counted(basket.items)}, {basket.cents} cents"
    is Paid(cents) -> "paid {cents} cents, waiting to ship"
    is Shipped(cents) -> "shipped, {cents} cents paid"
    is Cancelled(refund) -> "cancelled, {refund} cents refunded"

--- Why an action was refused, for a person to read.
pub reason(refusal: Refusal) -> Text
=
  when refusal
    is EmptyCart -> "an empty cart cannot be paid"
    is WrongAmount(due, offered) -> "{offered} cents offered, {due} cents due"
    is NotPaid -> "an order is shipped only once it is paid"
    is AlreadyPaid -> "the order is already paid"
    is Closed -> "the order is closed"

pub main() -> Unit
  uses @console: Console[print]
=
  const day = [Add(cents: 1990), Add(cents: 2510), Pay(cents: 4000), Pay(cents: 4500), Ship, Cancel]
  var order = Cart(basket: Basket(items: 0, cents: 0))
  for action in day
    const next = attempt step(order, action)
    when next
      is Ok(changed) ->
        order = changed
        @console.print(describe(order))
      is Err(refusal) -> @console.print("refused: {reason(refusal)}")

test "an item adds its price to the cart"
  do step(Cart(basket: Basket(items: 1, cents: 1990)), action: Add(cents: 2510))
  expect result == Cart(basket: Basket(items: 2, cents: 4500))

test "an empty cart cannot be paid"
  do step(Cart(basket: Basket(items: 0, cents: 0)), action: Pay(cents: 0))
  expect fails EmptyCart

test "a payment must be the cart's total"
  do step(Cart(basket: Basket(items: 2, cents: 4500)), action: Pay(cents: 4000))
  expect fails WrongAmount

test "a paid order refuses more items"
  do step(Paid(cents: 4500), action: Add(cents: 990))
  expect fails AlreadyPaid

test "a cart that is not paid cannot be shipped"
  do step(Cart(basket: Basket(items: 2, cents: 4500)), action: Ship)
  expect fails NotPaid

test "a paid order can still be cancelled, with the money back"
  do step(Paid(cents: 4500), action: Cancel)
  expect result == Cancelled(refund: 4500)

test "a shipped order is not cancelled"
  do step(Shipped(cents: 4500), action: Cancel)
  expect fails Closed
```

`una run .` prints one line after each action of `main`: two items added, a payment of the wrong amount, which is refused, the right payment, the shipping, and a late request to cancel, which is refused too:

```text include="program/expected/output.txt"
cart: 1 item, 1990 cents
cart: 2 items, 4500 cents
refused: 4000 cents offered, 4500 cents due
paid 4500 cents, waiting to ship
shipped, 4500 cents paid
refused: the order is closed
```

Four things to read in it:

- `step` handles the cart in a private helper, `in_cart`, and the other stages inline. A stage with many actions can have a function of its own, and the `when` in `step` still names every stage.
- `else -> fail AlreadyPaid` in the arm for `Paid` is a choice: every action not named is refused the same way. An `else` also means a new action will not be noticed there; the arms over `Order` have no `else`, so a new stage will be.
- `main` uses `attempt` on each step. A refusal is printed with its reason, and the order the next action sees is the one before the refusal.
- The order is a `var` in `main`, and each step replaces it with a new value. Nothing else holds the order, so nothing else sees it change.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test orders "an item adds its price to the cart" ... ok
test orders "an empty cart cannot be paid" ... ok
test orders "a payment must be the cart's total" ... ok
test orders "a paid order refuses more items" ... ok
test orders "a cart that is not paid cannot be shipped" ... ok
test orders "a paid order can still be cancelled, with the money back" ... ok
test orders "a shipped order is not cancelled" ... ok

7 tests: 7 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| Every stage is handled by `step` and by `describe` | proven | A rule of the checker: a `when` over a sum kind with no `else` names every variant. |
| A shipped or cancelled order refuses every action | proven | The first `ensures` of `step`: it returns only for an order still open, for every order and every action. |
| An order is shipped only after it was paid | proven | The second `ensures` of `step`, with the `ensures` of `in_cart`. |
| A refusal cannot be ignored by the caller | proven | A rule of the checker: `step` declares `fails Refusal`, so `main` cannot use its result without handling the failure. |
| An action that does not fit an open order is refused, never dropped | tested | Two tests: more items on a paid order fail with `AlreadyPaid`, and shipping an unpaid cart fails with `NotPaid`. The checker does not prove that `step` raises the refusal. |
| A stage holds only the data that exists in it | by construction | Each variant declares its own fields; a `Paid` order has no item count to read. |
| An item adds its price, a payment must be the cart's total, an empty cart cannot be paid, and a paid order is refunded in full | tested | Five tests, for the inputs they name. |
| The amount paid is what the customer was charged | assumed | `step` takes the amount as given; a payment service would establish it. |

Add a stage, `Returned`, and forget to teach the functions about it:

```diff include="program..refused/1:src/orders.una"
--- a/src/orders.una
+++ b/src/orders.una
@@ -6,7 +6,7 @@
   cents: Nat
 
 --- Where an order is. Each state carries what is known in it, and nothing else.
-pub kind Order = Cart(basket: Basket) | Paid(cents: Nat) | Shipped(cents: Nat) | Cancelled(refund: Nat)
+pub kind Order = Cart(basket: Basket) | Paid(cents: Nat) | Shipped(cents: Nat) | Cancelled(refund: Nat) | Returned(refund: Nat)
 
 --- What a customer or the warehouse asks of an order.
 pub kind Action = Add(cents: Nat) | Pay(cents: Nat) | Ship | Cancel
```

`una check .` answers with [U2007](/docs/errors/U2007/), once for each `when` that misses the new stage:

```text include="refused/1/expected/rendered.txt"
[U2007] Error: `when` does not match variant `Returned` of `Order`
    ╭─[ src/orders.una:24:3 ]
    │
 24 │   when order
    │   ──┬─
    │     ╰─── `when` does not match variant `Returned` of `Order`
    │
    │ Help: repair 1: add an arm for each missing variant, such as `is Returned`, or an `else` arm
    │
    │ Note: run `una explain U2007` for an explanation
────╯
[U2007] Error: `when` does not match variant `Returned` of `Order`
    ╭─[ src/orders.una:58:3 ]
    │
 58 │   when order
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
@@ -30,7 +30,7 @@
         is Ship -> Shipped(cents)
         is Cancel -> Cancelled(refund: cents)
         else -> fail AlreadyPaid
-    is Shipped -> fail Closed
+    is Shipped(cents) -> if action == Cancel then Cancelled(refund: cents) else fail Closed
     is Cancelled -> fail Closed
 
 in_cart(basket: Basket, action: Action) -> Order
```

`una check .` answers with [U5001](/docs/errors/U5001/) and a counterexample: a shipped order and the action `Cancel`.

```text include="refused/2/expected/rendered.txt"
[U5001] Error: postcondition of `step` is refuted
    ╭─[ src/orders.una:33:51 ]
    │
 20 │   ensures not (order is Shipped) and not (order is Cancelled)
    │           ─────────────────────────┬─────────────────────────
    │                                    ╰─────────────────────────── ensures clause
    │
 33 │     is Shipped(cents) -> if action == Cancel then Cancelled(refund: cents) else fail Closed
    │                                                   ────────────┬───────────
    │                                                               ╰───────────── postcondition of `step` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `not (order is Shipped) and not (order is Cancelled)` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-db39e6921d27 (postcondition) is refuted: not (order is Shipped) and not (order is Cancelled)
    │
    │ Note 2: counterexample: action = Cancel, order = Shipped, order.cents = 0, result = Cancelled
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

The State pattern is often written as an interface with one method per action, a class per stage that implements it, and a context object that holds the current stage in a field and swaps it. Each class holds its part of the logic, and adding a stage means adding a class; whether every class handles every action is left to the interface, and whether a shipped order can be cancelled is left to the code of one class and a test. Where a language has sum types and exhaustive matching, the form is close to this page's, and the difference here is the `ensures` clauses.

In Una the stage is a value of a sum kind, the logic for every stage is in one function, and the context is whoever holds the value. Adding a stage is one line in the kind, and the checker then lists every place that must handle it.

## Limits

- The logic is grouped by action and stage in one function, not spread over one unit per stage. With many stages and many actions the `when` grows; split it with helpers like `in_cart`, as the program does.
- An `else` arm silences the check for what it covers. The arms over `Paid` use one, so a paid order refuses a new action as `AlreadyPaid`; name each action to have the checker ask for it.
- The `ensures` clauses say what never changes. They do not say that every stage can be reached, or that an order always ends; nothing here checks that.
- The stage is a value, so two copies of an order can go different ways. Keeping one current stage is up to the code that holds it.
