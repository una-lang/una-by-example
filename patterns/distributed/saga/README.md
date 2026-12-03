---
pattern: 1
title: Saga
summary: An order takes several remote steps with no transaction across them, and when a late step fails the earlier ones must be undone.
editions: ["0.5"]
codes: [U3002, U3007]
---

# Saga

Each remote step is an operation that may fail, each undo is an operation that may not, and the header lists both.

## The problem

Placing an order in a shop takes three remote services: the warehouse holds the units, the payment service charges the card, and the carrier picks the parcel up. No transaction spans the three. When the carrier cannot take the parcel, the card has already been charged and the units are held, so the shop must refund the charge and release the hold, in that order, the latest step first. Undoing must not itself fail halfway, and someone reading the code should be able to tell, for each step, how it is undone.

## How it works

A saga runs a change that spans several services as a series of local steps, each with an undo, called a compensation. When a step fails, the saga runs the compensations of the steps already done, the latest first, so the services end as if the change had not begun. Nothing is locked across the services, and other work may see the steps in between. Reach for it when no transaction spans the services and each step can be undone by another request, such as a refund for a charge. When the services must agree before anything is visible, and can wait for each other, [Two-phase commit](/patterns/distributed/two-phase-commit/) is the stricter choice.

The saga of this entry is one function that calls the three services in turn, and each refused step undoes the ones before it:

```mermaid
sequenceDiagram
    accTitle: place reserves the units, charges the card and ships, and a refused step undoes the steps before it, the refund before the release
    participant P as place
    participant W as Warehouse
    participant M as Payments
    participant C as Carrier
    P->>W: reserve(sku, units)
    alt refused
        W-->>P: Refused
        Note over P: no stock, nothing to undo
    else held
        W-->>P: hold
        P->>M: charge(key, cents)
        alt refused
            M-->>P: Refused
            P->>W: release(hold)
        else charged
            M-->>P: receipt
            P->>C: ship(key)
            alt refused
                C-->>P: Refused
                P->>M: refund(receipt)
                P->>W: release(hold)
            else shipped
                C-->>P: tracking number
            end
        end
    end
```

Many sagas write their progress to a durable log, so that a coordinator can finish the undo after a crash; this one keeps its progress in the frames of one call.

## Una's form

Each service is a capability ([Capabilities](/learn/capabilities/)). A step that may fail declares it with `fails`; the step that undoes it declares no failure ([Results and failures](/learn/failure/)):

```una include="program/src/checkout.una#Payments"
--- The remote payment service: charges an order, and refunds a charge.
pub capability Payments
  op charge(key: Text, cents: Int) -> Int
    fails StepError
  op refund(receipt: Int) -> Unit
```

The saga is one function. Each step is kept as a value with `attempt`, and each `Err` arm undoes the steps above it, the latest first. The header names every operation the saga may perform, the undoing ones included:

```una include="program/src/checkout.una#place"
--- Places an order in three remote steps. When a step fails, the steps already done are
--- undone, the latest first. Undoing cannot fail: its operations declare no failure.
pub place(order: Order) -> Text
  uses @warehouse: Warehouse[reserve, release]
  uses @payments: Payments[charge, refund]
  uses @carrier: Carrier[ship]
=
  const reserved = attempt @warehouse.reserve(order.sku, units: order.units)
  when reserved
    is Err(failure) -> "{order.key}: no stock; nothing to undo"
    is Ok(hold) ->
      const charged = attempt @payments.charge(order.key, cents: order.cents)
      when charged
        is Err(failure) ->
          @warehouse.release(hold)
          "{order.key}: payment refused; released the stock"
        is Ok(receipt) ->
          const shipped = attempt @carrier.ship(order.key)
          when shipped
            is Err(failure) ->
              @payments.refund(receipt)
              @warehouse.release(hold)
              "{order.key}: no carrier; refunded, then released the stock"
            is Ok(tracking) -> "{order.key}: shipped as {tracking}"
```

What makes the form Una's own is that undoing is held to the same rules as doing. An operation that can fail is handled where it is called, so an undo that could fail would have to say what happens then, at the very line that calls it. An undo that the header does not grant cannot be performed. And no failure escapes `place` unseen: it has no `fails` clause, so every way an order ends is one of its texts.

## The program

```una title="program/src/checkout.una" verified="check, run, test" include="program/src/checkout.una"
module checkout

--- Why a step of an order failed.
pub kind StepError = | Refused

--- The remote warehouse: holds units of a product, and lets a hold go.
pub capability Warehouse
  op reserve(sku: Text, units: Int) -> Int
    fails StepError
  op release(hold: Int) -> Unit

--- The remote payment service: charges an order, and refunds a charge.
pub capability Payments
  op charge(key: Text, cents: Int) -> Int
    fails StepError
  op refund(receipt: Int) -> Unit

--- The remote carrier: ships an order, and gives its tracking number.
pub capability Carrier
  op ship(key: Text) -> Text
    fails StepError

--- Where the stand-ins say what the remote services did.
pub capability Log
  op line(text: Text) -> Unit

--- An order of `units` of `sku`, for `cents`.
pub kind Order
  key: Text
  sku: Text
  units: Int
  cents: Int

--- Places an order in three remote steps. When a step fails, the steps already done are
--- undone, the latest first. Undoing cannot fail: its operations declare no failure.
pub place(order: Order) -> Text
  uses @warehouse: Warehouse[reserve, release]
  uses @payments: Payments[charge, refund]
  uses @carrier: Carrier[ship]
=
  const reserved = attempt @warehouse.reserve(order.sku, units: order.units)
  when reserved
    is Err(failure) -> "{order.key}: no stock; nothing to undo"
    is Ok(hold) ->
      const charged = attempt @payments.charge(order.key, cents: order.cents)
      when charged
        is Err(failure) ->
          @warehouse.release(hold)
          "{order.key}: payment refused; released the stock"
        is Ok(receipt) ->
          const shipped = attempt @carrier.ship(order.key)
          when shipped
            is Err(failure) ->
              @payments.refund(receipt)
              @warehouse.release(hold)
              "{order.key}: no carrier; refunded, then released the stock"
            is Ok(tracking) -> "{order.key}: shipped as {tracking}"

--- A stand-in for the warehouse, with or without stock.
pub handler warehouse(stocked: Bool) for Warehouse
  uses @log: Log[line]
  op reserve(sku, units) =
    if stocked
      @log.line("  warehouse: hold 7 for {units} x {sku}")
      7
    else
      fail Refused
  op release(hold) = @log.line("  warehouse: released hold {hold}")

--- A stand-in for the payment service, that approves or refuses.
pub handler payments(approves: Bool) for Payments
  uses @log: Log[line]
  op charge(key, cents) =
    if approves
      @log.line("  payments: charged {cents} cents for {key}, receipt 41")
      41
    else
      fail Refused
  op refund(receipt) = @log.line("  payments: refunded receipt {receipt}")

--- A stand-in for the carrier, up or down.
pub handler carrier(up: Bool) for Carrier
  uses @log: Log[line]
  op ship(key) =
    if up
      @log.line("  carrier: picked up {key}")
      "TRK-{key}"
    else
      fail Refused

--- A log that prints.
pub handler printed() for Log
  uses @console: Console[print]
  op line(text) = @console.print(text)

--- A log that keeps nothing.
pub handler silent() for Log
  op line(text) = unit

--- Places one order with services in the states given.
pub run_order(order: Order, stocked: Bool, approves: Bool, up: Bool) -> Text
  uses @log: Log[line]
=
  const said = place(order) with @warehouse = warehouse(stocked: stocked), @payments = payments(approves: approves), @carrier = carrier(up: up)
  said

--- Three orders: one that goes through, one whose payment is refused, one with no carrier.
pub main() -> Unit
  uses @console: Console[print]
=
  const lamp = Order(key: "order-17", sku: "LAMP-01", units: 2, cents: 3980)
  const first = run_order(lamp, stocked: true, approves: true, up: true) with @log = printed()
  @console.print(first)
  const desk = Order(key: "order-18", sku: "DESK-02", units: 1, cents: 15900)
  const second = run_order(desk, stocked: true, approves: false, up: true) with @log = printed()
  @console.print(second)
  const rug = Order(key: "order-19", sku: "RUG-07", units: 1, cents: 8900)
  const third = run_order(rug, stocked: true, approves: true, up: false) with @log = printed()
  @console.print(third)

test "an order whose steps all succeed is shipped"
  given @log = silent()
  do run_order(Order(key: "o-1", sku: "LAMP-01", units: 1, cents: 1990), stocked: true,
    approves: true, up: true
  )
  expect result == "o-1: shipped as TRK-o-1"

test "no stock fails first, with nothing to undo"
  given @log = silent()
  do run_order(Order(key: "o-2", sku: "LAMP-01", units: 1, cents: 1990), stocked: false,
    approves: true, up: true
  )
  expect result == "o-2: no stock; nothing to undo"

test "no carrier undoes the charge, then the hold"
  given @log = silent()
  do run_order(Order(key: "o-3", sku: "LAMP-01", units: 1, cents: 1990), stocked: true,
    approves: true, up: false
  )
  expect result == "o-3: no carrier; refunded, then released the stock"

test "no carrier performs the refund and the release"
  given @log = silent()
  given @warehouse = warehouse(stocked: true)
  given @payments = payments(approves: true)
  given @carrier = carrier(up: false)
  do place(Order(key: "o-4", sku: "LAMP-01", units: 1, cents: 1990))
  expect result == "o-4: no carrier; refunded, then released the stock"
  expect performed @payments.refund
  expect performed @warehouse.release
```

`una run .` prints:

```text include="program/expected/output.txt"
  warehouse: hold 7 for 2 x LAMP-01
  payments: charged 3980 cents for order-17, receipt 41
  carrier: picked up order-17
order-17: shipped as TRK-order-17
  warehouse: hold 7 for 1 x DESK-02
  warehouse: released hold 7
order-18: payment refused; released the stock
  warehouse: hold 7 for 1 x RUG-07
  payments: charged 8900 cents for order-19, receipt 41
  payments: refunded receipt 41
  warehouse: released hold 7
order-19: no carrier; refunded, then released the stock
```

Three things to read in it:

- Order 19 shows the whole saga: the hold and the charge succeed, the carrier is down, and the log shows the refund, then the release.
- The three services are stand-ins written in Una, each with a switch for the state it is in, and each says what it did through a `Log` capability. `main` installs a log that prints; the tests install one that keeps nothing. The real services, and the network between, are assumed.
- `place` names no stand-in and no log. Real clients would be installed with `with` in the same place, but not as these capabilities are declared; see Limits.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test checkout "an order whose steps all succeed is shipped" ... ok
test checkout "no stock fails first, with nothing to undo" ... ok
test checkout "no carrier undoes the charge, then the hold" ... ok
test checkout "no carrier performs the refund and the release" ... ok

4 tests: 4 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| Every failure of a step is handled in `place` | proven | A rule of the checker: each operation that can fail is handled where it is called, here with `attempt`. `place` declares no `fails`, so no failure leaves it. |
| Undoing a step cannot fail | proven | `release` and `refund` declare no failure, and a handler of an operation without `fails` cannot fail. |
| `place` performs only the operations its header lists, the undoing ones included | proven | The `uses` clauses, with the operations each grants. |
| A failed step undoes every step before it, latest first, and none after it | by construction | The nesting of the `when` arms in `place`, in this program, where no deadline or cancellation stops `place` midway; see Limits. |
| Order 19 is refunded, then released | tested | Read in the output of `una run .`, which the check compares byte for byte. |
| Each outcome is reported: shipped, no stock, no carrier | tested | Three tests, for the states they name. They check what `place` returns. |
| With no carrier, the refund and the release are performed | tested | A test with `expect performed`, which reads the operations the test's handlers served. It does not check their order or count. |
| A refund and a release done by a real service take effect | assumed | A fact about the services. "Cannot fail" is a promise of the handler; a real client over a network has to keep it, for instance by queueing the undo until it is done. |

An undo that may fail must be handled where it is called. Here `refund` declares a failure:

```diff include="program..refused/1:src/checkout.una"
--- a/src/checkout.una
+++ b/src/checkout.una
@@ -14,6 +14,7 @@
   op charge(key: Text, cents: Int) -> Int
     fails StepError
   op refund(receipt: Int) -> Unit
+    fails StepError
 
 --- The remote carrier: ships an order, and gives its tracking number.
 pub capability Carrier
```

`una check .` answers with [U3007](/docs/errors/U3007/), at the refund in the saga:

```text include="refused/1/expected/rendered.txt"
[U3007] Error: `@payments.refund` can fail with `StepError`; handle the failure with an `if error` clause, or wrap the call in `attempt`
    ╭─[ src/checkout.una:55:15 ]
    │
 55 │               @payments.refund(receipt)
    │               ────────────┬────────────
    │                           ╰────────────── `@payments.refund` can fail with `StepError`; handle the failure with an `if error` clause, or wrap the call in `attempt`
    │
    │ Note: run `una explain U3007` for an explanation
────╯
```

An undo the header does not grant is refused too. Here `place` may charge but not refund:

```diff include="program..refused/2:src/checkout.una"
--- a/src/checkout.una
+++ b/src/checkout.una
@@ -35,7 +35,7 @@
 --- undone, the latest first. Undoing cannot fail: its operations declare no failure.
 pub place(order: Order) -> Text
   uses @warehouse: Warehouse[reserve, release]
-  uses @payments: Payments[charge, refund]
+  uses @payments: Payments[charge]
   uses @carrier: Carrier[ship]
 =
   const reserved = attempt @warehouse.reserve(order.sku, units: order.units)
```

`una check .` answers with [U3002](/docs/errors/U3002/), and the repair names the authority it would add:

```text include="refused/2/expected/rendered.txt"
[U3002] Error: `@payments` permits `charge`, not `refund`
    ╭─[ src/checkout.una:54:25 ]
    │
 54 │               @payments.refund(receipt)
    │                         ───┬──
    │                            ╰──── `@payments` permits `charge`, not `refund`
    │
    │ Help: repair 1 (widens authority: the function then holds this authority, and every caller must hold it too: check that the operation belongs to this function's job): add `refund` to the `uses` clause of `@payments`; this is an authority change of the public header of `place`, which every caller in every module must then hold; edit src/checkout.una:38:3..38:35 to "uses @payments: Payments[charge, refund]"
    │
    │ Note: run `una explain U3002` for an explanation
────╯
```

## What it replaces elsewhere

Elsewhere a saga is often a workflow engine's definition, or a list of steps each paired with a compensating action, run by a coordinator that catches exceptions and calls the compensations. Whether a compensation may throw, and what happens then, is a convention of the engine.

In Una the steps and their undoing are plain operations of capabilities, and the coordinator is a function. Whether an undo may fail is part of its declaration, every failure is handled at its call, and the header of the saga lists every service it may touch and every operation, undoing included.

## Limits

- The saga runs in one process and keeps its progress in its own frames. If the process stops between two steps, nothing remembers that a charge needs a refund. A saga that must survive a restart writes its progress to a store, a capability not shown here, and resumes from it.
- Declaring that an undo cannot fail moves the burden to its handler. A real refund over a network can fail; a handler that promises it cannot must retry, queue, or alert, and that work is assumed here.
- A deadline or a cancellation around `place` stops it at its next call or operation, an undo included: a saga under a `within`, or in a task that can be canceled, may leave a charge unrefunded. Such a saga records its progress first, so the undo can be done later.
- Over the host's `Http`, a response and every failure are labeled `internal`. A real carrier's tracking number would be `internal`, a failure it decides cannot be raised with a public `fail`, and the texts `place` returns would be `internal` too. The capabilities here are declared without labels, so handlers over `Http` cannot serve them as written, and this page does not show those clients.
- Nesting grows with the number of steps. A long saga is better written as a list of steps and a loop over it, which this page does not show.
- The verifier proves that every failure is handled and that undoing cannot fail. It does not prove that the undo matches its step, that `refund` gives back what `charge` took: the receipt ties them, and the tests do not see the money.
