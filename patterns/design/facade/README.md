---
pattern: 1
title: Facade
summary: Several services must be used together in the right order, and callers should need one call, not the recipe.
editions: ["0.5"]
codes: [U3002]
---

# Facade

One function in front of three services, with a header whose capabilities list everything it may touch.

## The problem

Placing an order takes a warehouse, a payment provider and a mail service, in that order, with one rule that is easy to get wrong: when the card is refused, the units go back to the shelf. Every screen and every job that places an order should make one call. A facade usually pays for that with a blind spot: whoever calls it can no longer tell what it does behind the wall.

## How it works

A facade puts one call in front of several services that must be used together, in a set order. Callers make that one call, and the order, the error handling and the undo live in one place. Reach for it when many callers repeat the same recipe over the same services, and a mistake in the recipe is costly. When callers need the services in different orders, or one at a time, a facade hides too much: let them use the services directly. When the trouble is one service with the wrong interface, not several to combine, see [Adapter](/patterns/design/adapter/).

In this entry, `place` is the facade, and the three services are the handlers installed for `@stock`, `@payments` and `@mailer`:

```mermaid
sequenceDiagram
    accTitle: place holds the units, charges the card and writes to the customer, gives the units back when the card is refused, and keeps the order when the mail is not sent
    participant A as main
    participant P as place
    participant S as Stock
    participant M as Payments
    participant L as Mailer
    A->>P: place(order) with @stock, @payments, @mailer
    P->>S: reserve(sku, units)
    alt refused
        S-->>P: Refused
        P-->>A: fails OutOfStock(sku)
    else held
        S-->>P: unit
        P->>M: charge(card, cents), in charge_or_release
        alt refused
            M-->>P: Refused
            P->>S: release(sku, units)
            P-->>A: fails CardRefused
        else charged
            M-->>P: payment
            P->>L: send(email, body)
            L-->>P: unit, or Refused
            P-->>A: Receipt(payment, cents, notified)
        end
    end
```

A facade usually hides which services it touches; the header of `place` lists them, down to the operations: `restock` and `refund` exist on the services, and `place` cannot call them.

## Una's form

The facade is a function, `place`, in a module of its own. Each service is a capability, and the function's header names the ones it needs and, in brackets, the operations of each it may call.

```una include="program/src/shop/orders.una#place"
--- Places an order: holds the units, charges the card, and writes to the customer. A card that
--- is refused gives the units back; a mail that is not sent does not undo the order.
pub place(order: Order) -> Receipt
  ensures result.cents == order.cents
  uses @stock: Stock[reserve, release]
  uses @payments: Payments[charge]
  uses @mailer: Mailer[send]
  fails OrderError
=
  @stock.reserve(order.sku, units: order.units)
    if error fail OutOfStock(sku: order.sku)
  const payment = charge_or_release(order)
    if error pass
  const body = "Order of {order.units} x {order.sku} confirmed."
  const sent = attempt @mailer.send(order.email, body: body)
  Receipt(payment: payment, cents: order.cents, notified: sent is Ok)
```

That header is the facade's whole reach. `Stock` has three operations and `place` holds two of them; `Payments` can pay money back and `place` cannot ask it to. The checker holds the body to the header, and every function `place` calls to its own. So the caller gets one call, and loses nothing: the wall is there, and what crosses it is written on it. [Capabilities](/learn/capabilities/) and [packages](/learn/packages/) are the chapters behind this page.

## The program

The services, each with a stand-in handler for this run and for the tests:

```una title="program/src/shop/services.una" verified="check" include="program/src/shop/services.una"
module shop.services

--- How a service can fail.
pub kind ServiceError = | Refused

--- The warehouse: it holds units for an order, gives them back, and takes deliveries.
pub capability Stock
  op reserve(sku: Text, units: Nat) -> Unit
    fails ServiceError
  op release(sku: Text, units: Nat) -> Unit
  op restock(sku: Text, units: Nat) -> Unit

--- The payment provider: it charges a card and pays money back.
pub capability Payments
  op charge(card: Text, cents: Nat) -> Text
    fails ServiceError
  op refund(payment: Text) -> Unit

--- The mail service.
pub capability Mailer
  op send(to: Text, body: Text) -> Unit
    fails ServiceError

--- A warehouse that has `units` of everything.
pub handler shelves(units: Nat) for Stock
  op reserve(sku, wanted) = if wanted > units then fail Refused else unit
  op release(sku, given_back) = unit
  op restock(sku, delivered) = unit

--- A provider that accepts every card but the one named.
pub handler provider(blocked: Text) for Payments
  op charge(card, cents) = if card == blocked then fail Refused else "PAY-{cents}"
  op refund(payment) = unit

--- A mail service that accepts every message and delivers none.
pub handler outbox() for Mailer
  op send(to, body) = unit

--- A mail service that never answers.
pub handler mail_down() for Mailer
  op send(to, body) = fail Refused
```

The facade. `charge_or_release` has no `pub`, so no other module can call it:

```una title="program/src/shop/orders.una" verified="check" include="program/src/shop/orders.una"
module shop.orders

import shop.services (Mailer, Payments, Stock)

--- What a customer asks for.
pub kind Order
  sku: Text
  units: Nat
  cents: Nat
  card: Text
  email: Text

--- What the customer gets back.
pub kind Receipt
  payment: Text
  cents: Nat
  notified: Bool

--- Why an order was not placed.
pub kind OrderError = OutOfStock(sku: Text) | CardRefused

--- Places an order: holds the units, charges the card, and writes to the customer. A card that
--- is refused gives the units back; a mail that is not sent does not undo the order.
pub place(order: Order) -> Receipt
  ensures result.cents == order.cents
  uses @stock: Stock[reserve, release]
  uses @payments: Payments[charge]
  uses @mailer: Mailer[send]
  fails OrderError
=
  @stock.reserve(order.sku, units: order.units)
    if error fail OutOfStock(sku: order.sku)
  const payment = charge_or_release(order)
    if error pass
  const body = "Order of {order.units} x {order.sku} confirmed."
  const sent = attempt @mailer.send(order.email, body: body)
  Receipt(payment: payment, cents: order.cents, notified: sent is Ok)

--- Charges the card, and gives the units back when the card is refused.
charge_or_release(order: Order) -> Text
  uses @stock: Stock[release]
  uses @payments: Payments[charge]
  fails OrderError
=
  const outcome = attempt @payments.charge(order.card, cents: order.cents)
  when outcome
    is Ok(payment) -> payment
    is Err(problem) ->
      @stock.release(order.sku, units: order.units)
      fail CardRefused
```

The program and its tests:

```una title="program/src/shop/app.una" verified="check, run, test" include="program/src/shop/app.una"
module shop.app

import shop.orders (Order, OrderError, Receipt, place)
import shop.services (mail_down, outbox, provider, shelves)

--- One line about an order, for the shop's log.
pub log_line(order: Order, outcome: Result[Receipt, OrderError]) -> Text
=
  when outcome
    is Ok(receipt) -> "placed   {order.units} x {order.sku}, {receipt.payment}, notified: {receipt.notified}"
    is Err(problem) ->
      when problem
        is OutOfStock(sku) -> "refused  {order.units} x {sku}: out of stock"
        is CardRefused -> "refused  {order.units} x {order.sku}: the card was refused"

--- The order every case below places: two desk lamps.
pub lamps() -> Order = Order(sku: "LAMP-01", units: 2, cents: 3980, card: "4111",
  email: "buyer@example.invalid"
)

pub main() -> Unit
  uses @console: Console[print]
=
  const lamp = lamps()
  const first = attempt place(lamp) with @stock = shelves(units: 5), @payments = provider(blocked: "0000"), @mailer = outbox()
  @console.print(log_line(lamp, outcome: first))
  const second = attempt place(lamp) with @stock = shelves(units: 5), @payments = provider(blocked: "0000"), @mailer = mail_down()
  @console.print(log_line(lamp, outcome: second))
  const third = attempt place(lamp) with @stock = shelves(units: 1), @payments = provider(blocked: "0000"), @mailer = outbox()
  @console.print(log_line(lamp, outcome: third))
  const fourth = attempt place(lamp) with @stock = shelves(units: 5), @payments = provider(blocked: "4111"), @mailer = outbox()
  @console.print(log_line(lamp, outcome: fourth))

test "an order in stock with a good card is placed"
  given @stock = shelves(units: 5)
  given @payments = provider(blocked: "0000")
  given @mailer = outbox()
  do place(lamps())
  expect result.payment == "PAY-3980"
  expect result.notified

test "a mail that is not sent does not undo the order"
  given @stock = shelves(units: 5)
  given @payments = provider(blocked: "0000")
  given @mailer = mail_down()
  do place(lamps())
  expect not result.notified

test "more units than the shelves hold is OutOfStock"
  given @stock = shelves(units: 1)
  given @payments = provider(blocked: "0000")
  given @mailer = outbox()
  do place(lamps())
  expect fails OutOfStock

test "a refused card is CardRefused"
  given @stock = shelves(units: 5)
  given @payments = provider(blocked: "4111")
  given @mailer = outbox()
  do place(lamps())
  expect fails CardRefused

test "a refused card calls release"
  given @stock = shelves(units: 5)
  given @payments = provider(blocked: "4111")
  given @mailer = outbox()
  do place(lamps())
  expect fails CardRefused
  expect performed @stock.release
```

`una run .` prints:

```text include="program/expected/output.txt"
placed   2 x LAMP-01, PAY-3980, notified: true
placed   2 x LAMP-01, PAY-3980, notified: false
refused  2 x LAMP-01: out of stock
refused  2 x LAMP-01: the card was refused
```

Three things to read in it:

- `main` chooses the three services at the call, with `with`. `place` never learns which ones it got.
- The helper holds less than the facade: `Stock[release]` and `Payments[charge]`. Authority narrows on the way down and never widens.
- A failed mail is turned into a value with `attempt`, and the receipt says whether the customer was told. A refused card is a failure of `place`, named in its `fails`.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test shop.app "an order in stock with a good card is placed" ... ok
test shop.app "a mail that is not sent does not undo the order" ... ok
test shop.app "more units than the shelves hold is OutOfStock" ... ok
test shop.app "a refused card is CardRefused" ... ok
test shop.app "a refused card calls release" ... ok

5 tests: 5 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| `place` reserves and releases stock, charges a card and sends mail, and does nothing else | proven | Its `uses` clauses, checked against its body and against every function it calls. |
| `place` never restocks and never refunds | proven | Those operations are not in its brackets. |
| A receipt carries the amount of its order | proven | `ensures result.cents == order.cents`. |
| Every way `place` can fail is `OutOfStock` or `CardRefused` | proven | Its `fails` clause: an unhandled failure of a service is refused. |
| A refused card calls `release` | tested | A test with `expect performed @stock.release`. |
| The release gives back the units the order held | not checked | `expect performed` sees the operation, not its arguments, and no contract relates `release` to `reserve`. See the limits. |
| The four paths give the log lines shown | tested | Four tests, with stand-in services. |
| The real warehouse, provider and mail service do what their operations say | assumed | The handlers here are stand-ins written in Una. |

Add a refund to the helper, and the package is refused before it runs:

```diff include="program..refused/1:src/shop/orders.una"
--- a/src/shop/orders.una
+++ b/src/shop/orders.una
@@ -47,4 +47,5 @@
     is Ok(payment) -> payment
     is Err(problem) ->
       @stock.release(order.sku, units: order.units)
+      @payments.refund("PAY-{order.cents}")
       fail CardRefused
```

`una check .` answers with [U3002](/docs/errors/U3002/). Its repair says what accepting the change would cost, to this function and to every caller:

```text include="refused/1/expected/rendered.txt"
[U3002] Error: `@payments` permits `charge`, not `refund`
    ╭─[ src/shop/orders.una:50:17 ]
    │
 50 │       @payments.refund("PAY-{order.cents}")
    │                 ───┬──
    │                    ╰──── `@payments` permits `charge`, not `refund`
    │
    │ Help: repair 1 (widens authority: the function then holds this authority, and every caller must hold it too: check that the operation belongs to this function's job): add `refund` to the `uses` clause of `@payments`; edit src/shop/orders.una:42:3..42:35 to "uses @payments: Payments[charge, refund]"
    │
    │ Note: run `una explain U3002` for an explanation
────╯
```

## What it replaces elsewhere

In a language with classes, a facade is an object that holds references to the subsystems and offers a few methods. The subsystems are fields set in a constructor, and the methods may call anything those objects offer. A reader learns what `place()` can do by reading its body, and the bodies of everything it calls.

In Una the services are not fields. They are needs, declared operation by operation, and supplied by the caller. Reviewing a change to the facade starts at the header: a new line or a new name in brackets is a change of authority, and it shows in the diff.

## Limits

- The header says what `place` may do, not what it does. That a refused card calls `release` is tested with `expect performed @stock.release`, which sees the operation, not how many units it gives back. That the units given back are the ones reserved is not proven; proving it needs a contract that relates the operations.
- The caller of a facade still supplies the services, or declares them in its own header. A facade shortens the body of its callers, not their `uses`. A module can be given a ceiling for all of its functions at once with a [boundary](/learn/authority/).
- `Stock[reserve, release]` is as fine as the capability's operations are. A service with one operation that does everything cannot be narrowed.
