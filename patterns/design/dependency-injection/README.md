---
pattern: 1
title: Dependency injection
summary: A module needs services, such as a logger or a payment provider, and should neither choose them nor build them.
editions: ["0.5"]
codes: [U2002, U3001, U5001]
---

# Dependency injection

No classes and no constructors: a function names the services it needs in its header, as capabilities, and the program chooses them where it starts.

## The problem

A shop takes orders. Placing an order writes to a log and charges a payment provider. The code that places the order should not decide where the log goes or which provider takes the money: when the shop runs, the log goes to the console; in a test, it goes nowhere and the provider is a sandbox. Several modules write to the log, and they should all agree on what a logger is. Someone reading the code should be able to tell which parts can log and which can move money, without reading every body.

## How it works

Dependency injection takes the choice of a service out of the code that uses it. The code names what it needs, such as a logger or a payment provider, and the code that starts the program decides which one it gets. Reach for it when the same code must run with different services, a console in production and a quiet logger in a test, and readers should see what each part depends on. A plain value that changes from call to call needs none of this: pass it as an argument. When one shared, fixed thing is all that is needed, such as settings, see [Singleton](/patterns/design/singleton/).

In this entry, `main` chooses the logger, `day` chooses the payment provider, and `place` names both and chooses neither:

```mermaid
flowchart TD
    accTitle: main installs a logger around each call of day, day installs the sandbox gateway around each call of place, the sandbox pays or declines, and place and the sandbox log through whichever logger main chose
    M[main] -->|"with @log = to_console(prefix)"| D[day]
    M -->|"then with @log = silent()"| D
    D -->|"with @gateway = sandbox(limit), once per order"| P["place(item, cents)"]
    P -->|"pay(cents)"| G["sandbox, the installed Gateway"]
    G -->|"a Receipt, or fails Declined above the limit"| P
    P -->|"info: order, then charged when paid"| L["the installed Log: to_console or silent"]
    G -->|"info: paid or declined"| L
    L -->|"print, to_console only"| C[Console]
```

There is no container or constructor: each choice is a `with` written where the service is chosen, and the logger reaches `sandbox` because the handler's own `uses @log` becomes a need of `day`, which `main` meets.

## Una's form

Una has no classes, so there is no constructor to take the services and no field to keep them in. A service is a capability, declared once, in a module of its own, and imported by every module that uses it:

```una include="program/src/logging.una#Log"
--- What any module needs from a logger. Declared once, imported where it is used.
pub capability Log
  op info(line: Text) -> Unit
```

A function that needs a service says so in its header with `uses`. It names the capability, never a provider:

```una include="program/src/orders.una#place"
--- Places an order and charges for it. It names the two services it needs, and neither provider.
pub place(item: Text, cents: Nat) -> Receipt
  ensures result.cents == cents
  uses @log: Log[info]
  uses @gateway: Gateway[pay]
  fails PaymentError
=
  @log.info("order: {item}")
  const receipt = @gateway.pay(cents)
    if error pass
  @log.info("charged: {receipt.reference}")
  receipt
```

The provider is a handler, and the caller chooses it with `with`. Below that `with`, the service passes downward by name, through every call and across modules: no function hands it on. A public function that uses it declares it; a private one has its `uses` worked out from its body, and passes them to the public function that calls it. [Capabilities](/learn/capabilities/) is the chapter behind this page, and [contracts](/learn/contracts/) the one behind `ensures`.

What makes the form Una's own is that a dependency cannot hide. The services a public function may use are its `uses` clauses, a public function that logs without one is refused, a private helper's logging shows in the header of the public function that calls it, and the contract of a service binds every provider of it, the stand-in of a test included.

## The program

The logger, with two providers:

```una title="program/src/logging.una" verified="check" include="program/src/logging.una"
module logging

--- What any module needs from a logger. Declared once, imported where it is used.
pub capability Log
  op info(line: Text) -> Unit

--- A logger that prints each line after a prefix.
pub handler to_console(prefix: Text) for Log
  uses @console: Console[print]
  op info(line) = @console.print("{prefix} {line}")

--- A logger that keeps nothing: for tests, and for code that should be quiet.
pub handler silent() for Log
  op info(line) = unit
```

The payment provider. A payment gives a receipt or fails with `Declined`. The sandbox logs too, so it is a provider that has a dependency of its own:

```una title="program/src/payments.una" verified="check" include="program/src/payments.una"
module payments

import logging (Log)

--- Why a payment was not taken.
pub kind PaymentError = | Declined

--- What a provider gives back for a payment it took: its reference, and the amount taken.
pub kind Receipt
  reference: Text
  cents: Nat

--- What the shop needs from a payment provider.
pub capability Gateway
  op pay(cents: Nat) -> Receipt
    ensures result.cents == cents
    fails PaymentError

--- A provider for trying the shop out: it moves no money, and declines a payment above `limit`
--- cents, as a card with that much credit left would.
pub handler sandbox(limit: Nat) for Gateway
  uses @log: Log[info]
  op pay(cents) =
    if cents > limit
      @log.info("sandbox: declined {cents} cents, above the limit of {limit}")
      fail Declined
    else
      @log.info("sandbox: paid {cents} cents")
      Receipt(reference: "SBX-{cents}", cents: cents)
```

The business code, which imports the two capabilities and no provider:

```una title="program/src/orders.una" verified="check" include="program/src/orders.una"
module orders

import logging (Log)
import payments (Gateway, PaymentError, Receipt)

--- Places an order and charges for it. It names the two services it needs, and neither provider.
pub place(item: Text, cents: Nat) -> Receipt
  ensures result.cents == cents
  uses @log: Log[info]
  uses @gateway: Gateway[pay]
  fails PaymentError
=
  @log.info("order: {item}")
  const receipt = @gateway.pay(cents)
    if error pass
  @log.info("charged: {receipt.reference}")
  receipt
```

The place where the providers are chosen:

```una title="program/src/app.una" verified="check, run, test" include="program/src/app.una"
module app

import logging (Log, silent, to_console)
import orders (place)
import payments (PaymentError, Receipt, sandbox)

--- What one order adds to the day's takings: the amount taken, or nothing when it was declined.
taken(outcome: Result[Receipt, PaymentError]) -> Nat
=
  when outcome
    is Ok(receipt) -> receipt.cents
    is Err -> 0

--- A day of the shop. It chooses the payment provider, and the provider logs to the caller's logger.
pub day() -> Nat
  uses @log: Log[info]
=
  const lamp = attempt place("Desk lamp", cents: 1990) with @gateway = sandbox(limit: 20000)
  const desk = attempt place("Oak desk", cents: 24900) with @gateway = sandbox(limit: 20000)
  taken(lamp) + taken(desk)

--- Where the program starts, and the one place that chooses the logger.
pub main() -> Unit
  uses @console: Console[print]
=
  const takings = day() with @log = to_console(prefix: "[shop]")
  @console.print("takings: {takings} cents")
  const quiet = day() with @log = silent()
  @console.print("takings, logged nowhere: {quiet} cents")

test "an order is charged what it costs"
  given @log = silent()
  given @gateway = sandbox(limit: 20000)
  do place("Desk lamp", cents: 1990)
  expect result.cents == 1990
  expect result.reference == "SBX-1990"

test "a payment above the provider's limit is declined"
  given @log = silent()
  given @gateway = sandbox(limit: 20000)
  do place("Oak desk", cents: 24900)
  expect fails Declined

test "a day takes the paid order and not the declined one"
  given @log = silent()
  do day()
  expect result == 1990
```

`una run .` prints:

```text include="program/expected/output.txt"
[shop] order: Desk lamp
[shop] sandbox: paid 1990 cents
[shop] charged: SBX-1990
[shop] order: Oak desk
[shop] sandbox: declined 24900 cents, above the limit of 20000
takings: 1990 cents
takings, logged nowhere: 1990 cents
```

Four things to read in it:

- The desk costs more than the sandbox's limit, so its payment is declined. `place` passes the failure on, and `day` counts only what was taken: 1990 cents of the 26890 asked.
- `main` chooses the logger, and `day` chooses the payment provider. Nothing else in the program names a provider. `orders` and `logging` would not change if the shop moved to another provider.
- The sandbox needs a logger, so it can only be installed where `@log` is already in scope. That is why `day` declares `uses @log` and `main` installs the logger around it: the order in which services are wired is written in the code, and the checker holds it.
- The same `day` runs twice, once logging to the console and once logging nowhere. The tests install their own providers with `given`, and need no mocking library and no container.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test app "an order is charged what it costs" ... ok
test app "a payment above the provider's limit is declined" ... ok
test app "a day takes the paid order and not the declined one" ... ok

3 tests: 3 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| A public function uses a service only if its header names it, directly or through the functions it calls | proven | The `uses` clauses, checked against each body and each call, across modules. A private function's `uses` are inferred, and count against its public callers. |
| A provider is installed only where its own services are in scope | proven | A rule of the checker for `with` and `given`. |
| A receipt from any provider is for exactly the price it was asked to charge | proven | The `ensures` of `pay`, against each handler. |
| A placed order's receipt is for what the order costs, whichever provider is installed | proven | The `ensures` of `place`, from the `ensures` of `pay` alone. |
| A decline cannot be silently ignored | proven | A rule of the checker: `pay` declares `fails PaymentError`, so `place` must pass the failure on or handle it in code a reader can see. |
| A declined payment fails the order; it is never a receipt | tested | The test "a payment above the provider's limit is declined". The contracts state what a receipt holds, not that a decline must fail, so this test is what checks it. |
| One logger reaches every module below one `with` | by construction | A handler is installed for the whole call, and nothing below replaces it without a `with` of its own. |
| The sandbox declines a payment above its limit, and a day counts only the paid order | tested | Three tests, for the inputs they name. |
| A real provider moves the money it reports | not checked | A real provider would be a handler written in Una over a service of the host. What that service does is assumed; this page has none. |

A dependency that is used but not declared is refused. Here `place` loses the line that names the logger:

```diff include="program..refused/1:src/orders.una"
--- a/src/orders.una
+++ b/src/orders.una
@@ -6,7 +6,6 @@
 --- Places an order and charges for it. It names the two services it needs, and neither provider.
 pub place(item: Text, cents: Nat) -> Receipt
   ensures result.cents == cents
-  uses @log: Log[info]
   uses @gateway: Gateway[pay]
   fails PaymentError
 =
```

`una check .` answers with [U3001](/docs/errors/U3001/), once for each line that logs:

```text include="refused/1/expected/diagnostics.txt"
error U3001 at src/orders.una:12:3: `@log` is not in scope
error U3001 at src/orders.una:15:3: `@log` is not in scope
```

A service cannot be kept for later, as a constructor keeps it in a field. A record with a logger in it is refused, because `Log` is a capability, not a type a field can have:

```diff include="program..refused/2:src/orders.una"
--- a/src/orders.una
+++ b/src/orders.una
@@ -2,6 +2,10 @@
 
 import logging (Log)
 import payments (Gateway, PaymentError, Receipt)
+
+--- The logger an order needs, kept in a record as constructor injection keeps it.
+pub kind OrderDesk
+  log: Log
 
 --- Places an order and charges for it. It names the two services it needs, and neither provider.
 pub place(item: Text, cents: Nat) -> Receipt
```

`una check .` answers with [U2002](/docs/errors/U2002/):

```text include="refused/2/expected/rendered.txt"
[U2002] Error: `Log` is a capability, not a type; capabilities are not values
   ╭─[ src/orders.una:8:8 ]
   │
 8 │   log: Log
   │        ─┬─
   │         ╰─── `Log` is a capability, not a type; capabilities are not values
   │
   │ Note: run `una explain U2002` for an explanation
───╯
```

Keeping the reference itself, `const kept = @log`, is refused as well, with [U3005](/docs/errors/U3005/): a capability reference is never a value.

A provider that breaks the service's contract is refused too, whoever wrote it. This one adds a fee to the price:

```diff include="program..refused/3:src/payments.una"
--- a/src/payments.una
+++ b/src/payments.una
@@ -27,3 +27,7 @@
     else
       @log.info("sandbox: paid {cents} cents")
       Receipt(reference: "SBX-{cents}", cents: cents)
+
+--- A provider that adds its fee to the price.
+pub handler with_fee(fee: Nat) for Gateway
+  op pay(cents) = Receipt(reference: "FEE-{cents}", cents: cents + fee)
```

`una check .` answers with [U5001](/docs/errors/U5001/) and a counterexample:

```text include="refused/3/expected/rendered.txt"
[U5001] Error: postcondition of `pay` is refuted
    ╭─[ src/payments.una:33:19 ]
    │
 16 │     ensures result.cents == cents
    │             ──────────┬──────────
    │                       ╰──────────── ensures clause
    │
 33 │   op pay(cents) = Receipt(reference: "FEE-{cents}", cents: cents + fee)
    │                   ──────────────────────────┬──────────────────────────
    │                                             ╰──────────────────────────── postcondition of `pay` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `result.cents == cents` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-6516af795dfd (postcondition) is refuted: result.cents == cents
    │
    │ Note 2: counterexample: cents = 0, fee = 1, result = Receipt#0, result.cents = 1
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

In a language with classes, a service is an interface, a provider is a class that implements it, and an object receives its providers in its constructor and keeps them in fields. A container, or a hand-written composition root, builds the objects in the right order. A reader learns what an object may do by reading its fields and the bodies of its methods, and a test replaces a provider with a mock built by a library.

In Una the same roles are there, with other names: the interface is a `capability`, the provider is a `handler`, the composition root is the function that installs handlers with `with`, and the mock is a handler installed with `given`. What is gone is the field. A service is not a value, so it is never stored, and the services a function may use are always in its header. The contract that an interface states in a comment is an `ensures` here, and every provider is proven against it.

## Limits

- A provider is not a value. It cannot be kept in a record, returned, or picked from a table at run time. To choose a provider from data, branch at the call: one `with` in each arm.
- There is no automatic wiring. Each `with` is written by hand, and a provider that needs another service is installed inside the `with` that provides it. A large program has a long composition root.
- A handler holds no state between calls. A test cannot ask a stand-in logger which lines it received, so this page tests what `place` returns, not what it logs.
- Every public function between the composition root and the code that logs declares `uses @log`. That is the price of a dependency that cannot hide, and it makes headers longer.
