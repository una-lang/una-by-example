---
pattern: 1
title: Saga
summary: An order takes several remote steps with no transaction across them, and when a late step fails the earlier ones must be undone.
editions: ["0.5"]
codes: [U2001, U3002, U3007]
---

# Saga

Each remote step is an operation that may fail, each undo is an operation that may not, a stack of undos, filled as the steps go through, decides the order in which they are unwound, and the type of a plan puts the one step that cannot be undone last.

## The problem

Placing an order in a shop takes three remote services: the warehouse holds the units, the payment service charges the card, and the carrier picks the parcel up. No transaction spans the three. When the carrier cannot take the parcel, the card has already been charged and the units are held, so the shop must refund the charge and release the hold, in that order, the latest step first. Undoing must not itself fail halfway, and someone reading the code should be able to tell, for each step, how it is undone.

## How it works

A saga runs a change that spans several services as a series of local steps, each with an undo, called a compensation. When a step fails, the saga runs the compensations of the steps already done, the latest first, so the services end as if the change had not begun. Nothing is locked across the services, and other work may see the steps in between. Reach for it when no transaction spans the services and each step can be undone by another request, such as a refund for a charge. When the services must agree before anything is visible, and can wait for each other, [Two-phase commit](/patterns/distributed/two-phase-commit/) is the stricter choice.

The saga of this entry runs a list of steps in turn. Each step that goes through pushes its undo onto a stack, and a step that fails pops the stack until it is empty:

```mermaid
flowchart TD
    accTitle: place runs each step of the plan that can be undone, pushing its undo, then the pivot, Ship, and a refused step or a refused shipment pops every undo, the latest first, until the stack is empty
    S["Next step of the plan: Reserve, then Charge"] --> P{"perform the step"}
    P -->|"it goes through"| U["Push Release(hold) or Refund(receipt) onto the stack"]
    U --> S
    S -->|"no step left"| V{"The pivot: ship"}
    V -->|"the carrier takes it"| T["The order is shipped, and nothing is undone"]
    P -->|"the step is refused"| W{"Is the stack empty?"}
    V -->|"no carrier"| W
    W -->|"no"| C["Pop the latest undo and run it: refund, or release"]
    C --> W
    W -->|"yes"| R["Report why the order stopped, and each undo done"]
```

Many sagas write their progress to a durable log, so that a coordinator can finish the undo after a crash; this one keeps its progress in one call's stack.

## Una's form

Each service is a capability ([Capabilities](/learn/capabilities/)). A step that may fail declares it with `fails`; the step that undoes it declares no failure ([Results and failures](/learn/failure/)):

```una include="program/src/checkout.una#Payments"
--- The remote payment service: charges an order, and refunds a charge.
pub capability Payments
  op charge(key: Text, cents: Int) -> Int
    fails StepError
  op refund(receipt: Int) -> Unit
```

The steps and their undos are data: a step is a variant of a kind, and so is the undo it leaves, with the hold or the receipt it needs ([Kinds](/learn/kinds/)). Shipping cannot be undone: once the carrier has the parcel, the order is done. It is the saga's pivot, and it has a kind of its own, so a plan holds a list of steps that can be undone and then the pivot, and a plan that ships before it charges cannot be written. The amounts are refined, so an order of no units or of a negative price is refused where it is written:

```una include="program/src/checkout.una#Cents..standard"
--- An amount of money, in cents, never below zero.
pub kind Cents = Int where it >= 0

--- A number of units of a product, at least one.
pub kind Units = Int where it >= 1

--- An order of `units` of `sku`, for `cents`.
pub kind Order
  key: Text
  sku: Text
  units: Units
  cents: Cents

--- A remote step that can be undone, and so may come anywhere before the pivot.
pub kind Step = Reserve | Charge

--- The step that cannot be undone: once the carrier has the parcel, the order is done. It is the
--- saga's pivot, and a plan has it last.
pub kind Pivot = | Ship

--- The plan of an order: the steps that can be undone, in the order they run, then the pivot.
pub kind Plan
  steps: List[Step]
  pivot: Pivot

--- What undoes a step that went through: the hold to release, or the charge to refund.
pub kind Undo = Release(hold: Int) | Refund(receipt: Int)

--- The plan of every order: hold the units, charge the card, then ship.
pub standard() -> Plan = Plan(steps: [Reserve, Charge], pivot: Ship)
```

`perform` runs one step and passes its failure on, and `conclude` does the same for the pivot; `compensate` runs one undo, and its header declares no failure. `unwind` pops the stack until it is empty, in a `for until` loop whose measure, the stack's length, the verifier proves falls at each turn ([Loops](/learn/loops/), [Collections](/learn/collections/)):

```una include="program/src/checkout.una#perform..unwind"
--- Runs one step of `order`, and gives what undoes it.
pub perform(step: Step, order: Order) -> Undo
  uses @warehouse: Warehouse[reserve]
  uses @payments: Payments[charge]
  fails StepError
=
  when step
    is Reserve ->
      const hold = @warehouse.reserve(order.sku, units: order.units)
        if error pass
      Release(hold)
    is Charge ->
      const receipt = @payments.charge(order.key, cents: order.cents)
        if error pass
      Refund(receipt)

--- Runs the pivot of `order`, and says how the order ended.
pub conclude(pivot: Pivot, order: Order) -> Text
  uses @carrier: Carrier[ship]
  fails StepError
=
  when pivot
    is Ship ->
      const tracking = @carrier.ship(order.key)
        if error pass
      "{order.key}: shipped as {tracking}"

--- Why an order stopped at its pivot.
pub missed(pivot: Pivot) -> Text
=
  when pivot
    is Ship -> "no carrier"

--- Undoes one step, and says what it did.
pub compensate(undo: Undo) -> Text
  uses @warehouse: Warehouse[release]
  uses @payments: Payments[refund]
=
  when undo
    is Release(hold) ->
      @warehouse.release(hold)
      "released hold {hold}"
    is Refund(receipt) ->
      @payments.refund(receipt)
      "refunded receipt {receipt}"

--- Runs the undo of every step on `pending`, the latest pushed first, until none is left, and
--- gives what each did, in that order. Undoing cannot fail: its operations declare no failure.
pub unwind(edit pending: Stack[Undo]) -> List[Text]
  ensures pending.len == 0
  uses @warehouse: Warehouse[release]
  uses @payments: Payments[refund]
=
  var done: List[Text] = []
  for until pending.len == 0 decreases pending.len
    const top = edit pending.pop()
    when top
      is Some(undo) ->
        const said = compensate(undo)
        done = done.append(item: said)
      is None -> unit
  done
```

The saga is one function. It runs the plan's steps, keeps each outcome as a value with `attempt`, pushes each undo, and on the first failure stops and unwinds. Once every step has gone through, it runs the plan's pivot with `conclude`; a refused shipment unwinds every step. The header names every operation the saga may perform, the undoing ones included:

```una include="program/src/checkout.una#abandon..place"
--- Unwinds `pending`, and reports why `order` stopped and what was undone.
pub abandon(order: Order, why: Text, edit pending: Stack[Undo]) -> Text
  uses @warehouse: Warehouse[release]
  uses @payments: Payments[refund]
=
  const undone = unwind(edit pending)
  var said = "{order.key}: {why}"
  for line in undone
    said = "{said}; {line}"
  if undone.len == 0 then "{said}; nothing to undo" else said

--- Places `order` by `plan`: each step that goes through pushes its undo, and when one fails,
--- the undos on the stack run, the latest first. The pivot runs only once every step before it
--- went through; if it fails, every step is undone.
pub place(order: Order, plan: Plan) -> Text
  uses @warehouse: Warehouse[reserve, release]
  uses @payments: Payments[charge, refund]
  uses @carrier: Carrier[ship]
=
  var pending: Stack[Undo] = empty_stack()
  var failed: Option[Step] = None
  for step in plan.steps
    const outcome = attempt perform(step, order: order)
    when outcome
      is Err(failure) ->
        failed = Some(step)
        stop
      is Ok(undo) ->
        edit pending.push(item: undo)
  when failed
    is Some(step) ->
      const said = abandon(order, why: reason(step), edit pending)
      said
    is None ->
      const finished = attempt conclude(plan.pivot, order: order)
      when finished
        is Ok(said) -> said
        is Err(failure) ->
          const said = abandon(order, why: missed(plan.pivot), edit pending)
          said
```

What makes the form Una's own is that undoing is held to the same rules as doing. An operation that can fail is handled where it is called, so an undo that could fail would have to say what happens then, at the very line that calls it. An undo that the header does not grant cannot be performed. And no failure escapes `place` unseen: it has no `fails` clause, so every way an order ends is one of its texts.

## The program

```una title="program/src/checkout.una" verified="check, run, test" include="program/src/checkout.una"
module checkout

import std.collections (Stack, empty_stack)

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

--- An amount of money, in cents, never below zero.
pub kind Cents = Int where it >= 0

--- A number of units of a product, at least one.
pub kind Units = Int where it >= 1

--- An order of `units` of `sku`, for `cents`.
pub kind Order
  key: Text
  sku: Text
  units: Units
  cents: Cents

--- A remote step that can be undone, and so may come anywhere before the pivot.
pub kind Step = Reserve | Charge

--- The step that cannot be undone: once the carrier has the parcel, the order is done. It is the
--- saga's pivot, and a plan has it last.
pub kind Pivot = | Ship

--- The plan of an order: the steps that can be undone, in the order they run, then the pivot.
pub kind Plan
  steps: List[Step]
  pivot: Pivot

--- What undoes a step that went through: the hold to release, or the charge to refund.
pub kind Undo = Release(hold: Int) | Refund(receipt: Int)

--- The plan of every order: hold the units, charge the card, then ship.
pub standard() -> Plan = Plan(steps: [Reserve, Charge], pivot: Ship)

--- Why an order stopped at `step`, as a reader of the shop's log would put it.
pub reason(step: Step) -> Text
=
  when step
    is Reserve -> "no stock"
    is Charge -> "payment refused"

--- Runs one step of `order`, and gives what undoes it.
pub perform(step: Step, order: Order) -> Undo
  uses @warehouse: Warehouse[reserve]
  uses @payments: Payments[charge]
  fails StepError
=
  when step
    is Reserve ->
      const hold = @warehouse.reserve(order.sku, units: order.units)
        if error pass
      Release(hold)
    is Charge ->
      const receipt = @payments.charge(order.key, cents: order.cents)
        if error pass
      Refund(receipt)

--- Runs the pivot of `order`, and says how the order ended.
pub conclude(pivot: Pivot, order: Order) -> Text
  uses @carrier: Carrier[ship]
  fails StepError
=
  when pivot
    is Ship ->
      const tracking = @carrier.ship(order.key)
        if error pass
      "{order.key}: shipped as {tracking}"

--- Why an order stopped at its pivot.
pub missed(pivot: Pivot) -> Text
=
  when pivot
    is Ship -> "no carrier"

--- Undoes one step, and says what it did.
pub compensate(undo: Undo) -> Text
  uses @warehouse: Warehouse[release]
  uses @payments: Payments[refund]
=
  when undo
    is Release(hold) ->
      @warehouse.release(hold)
      "released hold {hold}"
    is Refund(receipt) ->
      @payments.refund(receipt)
      "refunded receipt {receipt}"

--- Runs the undo of every step on `pending`, the latest pushed first, until none is left, and
--- gives what each did, in that order. Undoing cannot fail: its operations declare no failure.
pub unwind(edit pending: Stack[Undo]) -> List[Text]
  ensures pending.len == 0
  uses @warehouse: Warehouse[release]
  uses @payments: Payments[refund]
=
  var done: List[Text] = []
  for until pending.len == 0 decreases pending.len
    const top = edit pending.pop()
    when top
      is Some(undo) ->
        const said = compensate(undo)
        done = done.append(item: said)
      is None -> unit
  done

--- Unwinds `pending`, and reports why `order` stopped and what was undone.
pub abandon(order: Order, why: Text, edit pending: Stack[Undo]) -> Text
  uses @warehouse: Warehouse[release]
  uses @payments: Payments[refund]
=
  const undone = unwind(edit pending)
  var said = "{order.key}: {why}"
  for line in undone
    said = "{said}; {line}"
  if undone.len == 0 then "{said}; nothing to undo" else said

--- Places `order` by `plan`: each step that goes through pushes its undo, and when one fails,
--- the undos on the stack run, the latest first. The pivot runs only once every step before it
--- went through; if it fails, every step is undone.
pub place(order: Order, plan: Plan) -> Text
  uses @warehouse: Warehouse[reserve, release]
  uses @payments: Payments[charge, refund]
  uses @carrier: Carrier[ship]
=
  var pending: Stack[Undo] = empty_stack()
  var failed: Option[Step] = None
  for step in plan.steps
    const outcome = attempt perform(step, order: order)
    when outcome
      is Err(failure) ->
        failed = Some(step)
        stop
      is Ok(undo) ->
        edit pending.push(item: undo)
  when failed
    is Some(step) ->
      const said = abandon(order, why: reason(step), edit pending)
      said
    is None ->
      const finished = attempt conclude(plan.pivot, order: order)
      when finished
        is Ok(said) -> said
        is Err(failure) ->
          const said = abandon(order, why: missed(plan.pivot), edit pending)
          said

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

--- Places one order by `plan`, with services in the states given.
pub run_order(order: Order, plan: Plan, stocked: Bool, approves: Bool, up: Bool) -> Text
  uses @log: Log[line]
=
  const said = place(order,
    plan: plan
  ) with @warehouse = warehouse(stocked: stocked), @payments = payments(approves: approves), @carrier = carrier(up: up)
  said

--- Three orders: one that goes through, one whose payment is refused, one with no carrier.
pub main() -> Unit
  uses @console: Console[print]
=
  const lamp = Order(key: "order-17", sku: "LAMP-01", units: 2, cents: 3980)
  const first = run_order(lamp, plan: standard(), stocked: true, approves: true,
    up: true
  ) with @log = printed()
  @console.print(first)
  const desk = Order(key: "order-18", sku: "DESK-02", units: 1, cents: 15900)
  const second = run_order(desk, plan: standard(), stocked: true, approves: false,
    up: true
  ) with @log = printed()
  @console.print(second)
  const rug = Order(key: "order-19", sku: "RUG-07", units: 1, cents: 8900)
  const third = run_order(rug, plan: standard(), stocked: true, approves: true,
    up: false
  ) with @log = printed()
  @console.print(third)

--- A lamp order for the tests, under `key`.
pub lamp(key: Text) -> Order = Order(key: key, sku: "LAMP-01", units: 1, cents: 1990)

test "an order whose steps all succeed is shipped"
  given @log = silent()
  do run_order(lamp("o-1"), plan: standard(), stocked: true, approves: true, up: true)
  expect result == "o-1: shipped as TRK-o-1"

test "no stock fails first, with nothing to undo"
  given @log = silent()
  do run_order(lamp("o-2"), plan: standard(), stocked: false, approves: true, up: true)
  expect result == "o-2: no stock; nothing to undo"

test "no carrier undoes the charge, then the hold"
  given @log = silent()
  do run_order(lamp("o-3"), plan: standard(), stocked: true, approves: true, up: false)
  expect result == "o-3: no carrier; refunded receipt 41; released hold 7"

test "a plan with no charge has only the hold to undo"
  given @log = silent()
  do run_order(lamp("o-4"), plan: Plan(steps: [Reserve], pivot: Ship), stocked: true,
    approves: true, up: false
  )
  expect result == "o-4: no carrier; released hold 7"

test "no carrier performs the refund and the release"
  given @log = silent()
  given @warehouse = warehouse(stocked: true)
  given @payments = payments(approves: true)
  given @carrier = carrier(up: false)
  do place(lamp("o-5"), plan: standard())
  expect result == "o-5: no carrier; refunded receipt 41; released hold 7"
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
order-18: payment refused; released hold 7
  warehouse: hold 7 for 1 x RUG-07
  payments: charged 8900 cents for order-19, receipt 41
  payments: refunded receipt 41
  warehouse: released hold 7
order-19: no carrier; refunded receipt 41; released hold 7
```

Three things to read in it:

- Order 17 goes through every step: a hold, a charge, then the carrier's tracking number. Nothing is undone, and the stack is simply dropped.
- Order 18's payment is refused. Only the hold was pushed, so only the hold is released.
- Order 19 has no carrier. The stack holds the release under the refund, so the refund runs first, then the release: the latest step is undone first, because it was pushed last.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test checkout "an order whose steps all succeed is shipped" ... ok
test checkout "no stock fails first, with nothing to undo" ... ok
test checkout "no carrier undoes the charge, then the hold" ... ok
test checkout "a plan with no charge has only the hold to undo" ... ok
test checkout "no carrier performs the refund and the release" ... ok

5 tests: 5 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| Every failure of a step is handled in `place` | proven | A rule of the checker: each operation that can fail is handled where it is called, here with `if error pass` in `perform` and `attempt` in `place`. `place` declares no `fails`, so no failure leaves it. |
| Undoing a step cannot fail | proven | `release` and `refund` declare no failure, so neither can `compensate` or `unwind`, and a handler of an operation without `fails` cannot fail. |
| Unwinding ends | proven | The measure of the `for until` in `unwind`, which the verifier proves falls at each turn. Its `ensures`, that the stack is then empty, restates the loop's exit condition. |
| A plan cannot list the step that cannot be undone, shipping, among the steps that can | proven | A rule of the checker: `Ship` is a `Pivot`, not a `Step` (refused/3). |
| `place` runs the pivot after every step of the plan has gone through, and never otherwise | by construction | `place` reads `plan.pivot` only after the loop over `plan.steps`, and only when no step failed. A contract does not state when an operation is performed, so the checker accepts either order: review the body. |
| An order has at least one unit and a price of at least 0 cents | proven | The refinements of `Units` and `Cents`, obligations wherever an `Order` is built. |
| `place` performs only the operations its header lists, the undoing ones included | proven | The `uses` clauses, with the operations each grants. |
| A failed step, or a refused shipment, undoes every step before it, latest first, and none after it | by construction | Every step of a plan has an undo, and each that went through pushed it, the loop stops at the failure, and a `Stack` gives back its last push first (`spec/28`). No contract states the order of the undos, in this program, where no deadline or cancellation stops `place` midway; see Limits. |
| Order 19 is refunded, then released | tested | Read in the output of `una run .`, which the check compares byte for byte, and in a test of what `place` returns. |
| Each outcome is reported: shipped, no stock, payment refused, no carrier | tested | Tests and the output, for the states they name. A plan with one step before the pivot undoes only its one hold. |
| With no carrier, the refund and the release are performed | tested | A test with `expect performed`, which reads the operations the test's handlers served. It does not check their order or count; the text `place` returns does. |
| A refund and a release done by a real service take effect | assumed | A fact about the services. "Cannot fail" is a promise of the handler; a real client over a network has to keep it, for instance by queueing the undo until it is done. |

An undo that may fail must be handled where it is called. Here `refund` declares a failure:

```diff include="program..refused/1:src/checkout.una"
--- a/src/checkout.una
+++ b/src/checkout.una
@@ -16,6 +16,7 @@
   op charge(key: Text, cents: Int) -> Int
     fails StepError
   op refund(receipt: Int) -> Unit
+    fails StepError
 
 --- The remote carrier: ships an order, and gives its tracking number.
 pub capability Carrier
```

`una check .` answers with [U3007](/docs/errors/U3007/), at the refund in `compensate`:

```text include="refused/1/expected/rendered.txt"
[U3007] Error: `@payments.refund` can fail with `StepError`; handle the failure with an `if error` clause, or wrap the call in `attempt`
     ╭─[ src/checkout.una:111:7 ]
     │
 111 │       @payments.refund(receipt)
     │       ────────────┬────────────
     │                   ╰────────────── `@payments.refund` can fail with `StepError`; handle the failure with an `if error` clause, or wrap the call in `attempt`
     │
     │ Note: run `una explain U3007` for an explanation
─────╯
```

An undo the header does not grant is refused too. Here `place` may charge but not refund:

```diff include="program..refused/2:src/checkout.una"
--- a/src/checkout.una
+++ b/src/checkout.una
@@ -143,7 +143,7 @@
 --- went through; if it fails, every step is undone.
 pub place(order: Order, plan: Plan) -> Text
   uses @warehouse: Warehouse[reserve, release]
-  uses @payments: Payments[charge, refund]
+  uses @payments: Payments[charge]
   uses @carrier: Carrier[ship]
 =
   var pending: Stack[Undo] = empty_stack()
```

`una check .` answers with [U3002](/docs/errors/U3002/), twice, at each call of `abandon`, which needs the refund, and the repair names the authority it would add:

```text include="refused/2/expected/rendered.txt"
[U3002] Error: `abandon` needs `@payments` to permit `refund`, which it does not here
     ╭─[ src/checkout.una:161:20 ]
     │
 161 │       const said = abandon(order, why: reason(step), edit pending)
     │                    ───────────────────────┬───────────────────────
     │                                           ╰───────────────────────── `abandon` needs `@payments` to permit `refund`, which it does not here
     │
     │ Help: repair 1 (widens authority: the function then holds this authority, and every caller must hold it too: check that the operation belongs to this function's job): add `refund` to the `uses` clause of `@payments`; this is an authority change of the public header of `place`, which every caller in every module must then hold; edit src/checkout.una:146:3..146:35 to "uses @payments: Payments[charge, refund]"
     │
     │ Note: run `una explain U3002` for an explanation
─────╯
[U3002] Error: `abandon` needs `@payments` to permit `refund`, which it does not here
     ╭─[ src/checkout.una:168:24 ]
     │
 168 │           const said = abandon(order, why: missed(plan.pivot), edit pending)
     │                        ──────────────────────────┬──────────────────────────
     │                                                  ╰──────────────────────────── `abandon` needs `@payments` to permit `refund`, which it does not here
     │
     │ Help: repair 1 (widens authority: the function then holds this authority, and every caller must hold it too: check that the operation belongs to this function's job): add `refund` to the `uses` clause of `@payments`; this is an authority change of the public header of `place`, which every caller in every module must then hold; edit src/checkout.una:146:3..146:35 to "uses @payments: Payments[charge, refund]"
     │
     │ Note: run `una explain U3002` for an explanation
─────╯
```

A plan that ships before it charges is refused as well. Here the standard plan lists `Ship` between the hold and the charge, where a refused charge would leave a shipped parcel that nothing undoes:

```diff include="program..refused/3:src/checkout.una"
--- a/src/checkout.una
+++ b/src/checkout.una
@@ -55,7 +55,7 @@
 pub kind Undo = Release(hold: Int) | Refund(receipt: Int)
 
 --- The plan of every order: hold the units, charge the card, then ship.
-pub standard() -> Plan = Plan(steps: [Reserve, Charge], pivot: Ship)
+pub standard() -> Plan = Plan(steps: [Reserve, Ship, Charge], pivot: Ship)
 
 --- Why an order stopped at `step`, as a reader of the shop's log would put it.
 pub reason(step: Step) -> Text
```

`una check .` answers with [U2001](/docs/errors/U2001/): the steps of a plan are of the kind `Step`, and `Ship` is a `Pivot`.

```text include="refused/3/expected/rendered.txt"
[U2001] Error: expected `Step`, found `Pivot`
    ╭─[ src/checkout.una:58:48 ]
    │
 58 │ pub standard() -> Plan = Plan(steps: [Reserve, Ship, Charge], pivot: Ship)
    │                                                ──┬─
    │                                                  ╰─── expected `Step`, found `Pivot`
    │
    │ Note: run `una explain U2001` for an explanation
────╯
```

## What it replaces elsewhere

Elsewhere a saga is often a workflow engine's definition, or a list of steps each paired with a compensating action, run by a coordinator that catches exceptions and calls the compensations. Whether a compensation may throw, and what happens then, is a convention of the engine.

In Una the steps and their undos are values of kinds, the coordinator is a function over a list of them, and the operations behind them are plain operations of capabilities. Whether an undo may fail is part of its declaration, every failure is handled at its call, and the header of the saga lists every service it may touch and every operation, undoing included.

## Limits

- The saga runs in one process and keeps its progress in its own stack. If the process stops between two steps, nothing remembers that a charge needs a refund. A saga that must survive a restart writes its progress to a store, a capability not shown here, and resumes from it.
- Declaring that an undo cannot fail moves the burden to its handler. A real refund over a network can fail; a handler that promises it cannot must retry, queue, or alert, and that work is assumed here.
- A deadline or a cancellation around `place` stops it at its next call or operation, an undo included: a saga under a `within`, or in a task that can be canceled, may leave a charge unrefunded. Such a saga records its progress first, so the undo can be done later.
- Over the host's `Http`, a response and every failure are labeled `internal`. A real carrier's tracking number would be `internal`, a failure it decides cannot be raised with a public `fail`, and the texts `place` returns would be `internal` too. The capabilities here are declared without labels, so handlers over `Http` cannot serve them as written, and this page does not show those clients.
- The pivot is one fixed step. A general saga has a third kind of step, after the pivot: steps that can neither be undone nor be allowed to fail, such as a notice to the customer, which it retries until they succeed ([Retry with backoff](/patterns/distributed/retry-with-backoff/)). This plan has none.
- A step and its undo are matched by the variants of `perform` and `compensate`, and a new kind of step needs an arm in each. The checker requires every arm of a `when`, so neither can be forgotten, but nothing ties a step to the right undo.
- The verifier proves that every failure is handled, that undoing cannot fail, that unwinding ends, and that a plan cannot put shipping among its undoable steps. That `place` ships last follows from its body. It does not prove that the undo matches its step, that `refund` gives back what `charge` took: the receipt ties them, and the tests do not see the money.
