---
pattern: 1
title: Singleton
summary: Every part of a program must agree on one thing, such as its settings, and should not be handed it through every call.
editions: ["0.5"]
codes: [U3004, U5001]
---

# Singleton

One thing for the whole program, installed where it starts, and named by every function that reads it.

## The problem

A store has one currency and one tax rate. The function that prints a price tag needs them, and so does the one that totals an invoice, and neither should take them as two more arguments on every call. The usual answer is one object that any code can reach. It works until a test needs other settings, or a second store joins the same program, or someone asks which code depends on the tax rate.

## How it works

A singleton gives the whole program one shared instance of something, such as its settings, that any part can read without having it passed along. In Una it is a handler installed with `with` where the program starts: within one `with`, every reader sees the same handler and the same values. A second copy is possible, but only as another `with` in plain sight, as `main` does here for an export order. Reach for it when one thing is fixed for a run and many functions far apart need it. It is a poor fit for state that changes during the run, such as a counter, which is better owned by one function and passed on. When each part needs a service of its own kind rather than one shared value, see [Dependency injection](/patterns/design/dependency-injection/).

In this entry, `main` installs one `Settings` handler around each call of `show`, and the functions below read from it:

```mermaid
flowchart TD
    accTitle: main installs a fixed Settings handler around each call of show, and tag and with_vat read the currency and the rate from it without passing them along
    M[main] -->|"with @settings = fixed(currency: EUR, vat: 23)"| S[show]
    M -->|"then with @settings = fixed(currency: USD, vat: 0)"| S
    S --> W[window]
    W -->|"Desk lamp, then Oak desk"| T["tag(name, cents)"]
    T --> V["with_vat(cents)"]
    T -->|"currency()"| H["the fixed handler main installed"]
    V -->|"vat()"| H
    S -->|"print, one line per tag"| C[Console]
```

A singleton usually lives in a static field that any code can reach; here the instance is whatever handler `main` installed, and `main` installs a second one for the export order.

## Una's form

Una has no global mutable state to put the object in, so the form is different. The settings are a capability. A function that reads them says so in its header, and the program installs one handler at the top, with `with`, for everything below.

```una include="program/src/store.una#Settings..with_vat"
--- The settings of one store: what every part of the program must agree on.
pub capability Settings
  op currency() -> Text
  --- The rate of tax, in basis points: 2300 is 23%.
  op vat() -> Int
    ensures 0 <= result and result <= basis

--- The settings, fixed when the program starts.
handler fixed(currency: Text, vat: Int in 0..10000) for Settings
  op currency() = currency
  op vat() = vat

--- A price with the store's tax added, rounded to the nearest cent.
pub with_vat(cents: Nat) -> Nat
  ensures result >= cents
  uses @settings: Settings[vat]
=
  const rate = @settings.vat()
  cents + (cents * rate + half) / basis
```

A public function with no `uses` is pure, and cannot read the settings at all; a private function's `uses` are worked out from its body and count against its public callers. So the dependency a singleton hides is the one thing every public header shows, down to which setting: `with_vat` reads the rate and not the currency. The value still does not travel through the arguments. [Capabilities](/learn/capabilities/) is the chapter behind this page.

## The program

```una title="program/src/store.una" verified="check, run, test" include="program/src/store.una"
module store

--- Rates are in basis points, hundredths of a percent.
const basis: Nat = 10000

--- Half of `basis`: added before dividing, it rounds half a cent up.
const half: Nat = 5000

--- The settings of one store: what every part of the program must agree on.
pub capability Settings
  op currency() -> Text
  --- The rate of tax, in basis points: 2300 is 23%.
  op vat() -> Int
    ensures 0 <= result and result <= basis

--- The settings, fixed when the program starts.
handler fixed(currency: Text, vat: Int in 0..10000) for Settings
  op currency() = currency
  op vat() = vat

--- A price with the store's tax added, rounded to the nearest cent.
pub with_vat(cents: Nat) -> Nat
  ensures result >= cents
  uses @settings: Settings[vat]
=
  const rate = @settings.vat()
  cents + (cents * rate + half) / basis

--- A price tag in the store's currency.
pub tag(name: Text, cents: Nat) -> Text
  uses @settings: Settings[currency, vat]
=
  const total = with_vat(cents)
  const code = @settings.currency()
  "{name}: {total / 100}.{total mod 100 / 10}{total mod 10} {code}"

--- The tags of the shop window. Pure but for the settings: it cannot print them.
pub window() -> List[Text]
  uses @settings: Settings[currency, vat]
=
  const lamp = tag("Desk lamp", cents: 1990)
  const desk = tag("Oak desk", cents: 24900)
  [lamp, desk]

--- Prints the window, with whichever settings the caller installed.
pub show() -> Unit
  uses @settings: Settings[currency, vat]
  uses @console: Console[print]
=
  const lines = window()
  for line in lines
    @console.print(line)

pub main() -> Unit
  uses @console: Console[print]
=
  show() with @settings = fixed(currency: "EUR", vat: 2300)
  @console.print("-- the same window, for an export order --")
  show() with @settings = fixed(currency: "USD", vat: 0)

test "the tax is added and rounded to the nearest cent"
  given @settings = fixed(currency: "EUR", vat: 2300)
  do with_vat(1990)
  expect result == 2448

test "half a cent of tax rounds up"
  given @settings = fixed(currency: "EUR", vat: 2300)
  do with_vat(50)
  expect result == 62

test "a tag names the currency"
  given @settings = fixed(currency: "EUR", vat: 2300)
  do tag("Desk lamp", cents: 1990)
  expect result == "Desk lamp: 24.48 EUR"

test "other settings need no reset between tests"
  given @settings = fixed(currency: "USD", vat: 0)
  do tag("Desk lamp", cents: 1990)
  expect result == "Desk lamp: 19.90 USD"
```

`una run .` prints:

```text include="program/expected/output.txt"
Desk lamp: 24.48 EUR
Oak desk: 306.27 EUR
-- the same window, for an export order --
Desk lamp: 19.90 USD
Oak desk: 249.00 USD
```

Three things to read in it:

- `main` installs the settings once for each call of `show`. `show`, `window`, `tag` and `with_vat` pass nothing along; each declares what it reads.
- The second call of `show` runs the same code under other settings. "One for the whole program" is a decision of `main`, not a property of `Settings`.
- The tests install the settings they need with `given`. There is no shared instance to reset between them.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test store "the tax is added and rounded to the nearest cent" ... ok
test store "half a cent of tax rounds up" ... ok
test store "a tag names the currency" ... ok
test store "other settings need no reset between tests" ... ok

4 tests: 4 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| A public function reads the settings only if its header says so, directly or through the functions it calls, and only the ones it names | proven | The `uses` clauses, checked against each body and each call. |
| The tax rate is between 0 and 10000 basis points, 0% to 100%, whichever handler is installed | proven | The `ensures` of `vat`, against each handler. |
| A price with tax is never below the price without it | proven | The `ensures` of `with_vat`, from the signs of the price and the rate. |
| The tax is rounded to the nearest cent, half a cent up | tested | Two tests, for the prices they name. |
| The same settings reach every function under one `with` | by construction | A handler is installed for the whole call, and nothing below can replace it without a `with` of its own. |
| The tags are the ones shown, under both settings | tested | Two tests, and the run. |
| The currency code is a real one | assumed | It is a `Text`; nothing here checks it. |

Read the settings from a public function that does not declare them, and the package is refused:

```diff include="program..refused/1:src/store.una"
--- a/src/store.una
+++ b/src/store.una
@@ -21,7 +21,6 @@
 --- A price with the store's tax added, rounded to the nearest cent.
 pub with_vat(cents: Nat) -> Nat
   ensures result >= cents
-  uses @settings: Settings[vat]
 =
   const rate = @settings.vat()
   cents + (cents * rate + half) / basis
```

```text include="refused/1/expected/rendered.txt"
[U3004] Error: `@settings` is used here, but this code declares no `uses`, so it is pure
    ╭─[ src/store.una:25:16 ]
    │
 25 │   const rate = @settings.vat()
    │                ────┬────
    │                    ╰────── `@settings` is used here, but this code declares no `uses`, so it is pure
    │
    │ Help: repair 1 (widens authority: the function then holds this authority, and every caller must hold it too: check that the operation belongs to this function's job): declare `uses @settings: ...` in the header, with the capability and the operations used
    │
    │ Note: run `una explain U3004` for an explanation
────╯
```

The answer is [U3004](/docs/errors/U3004/). Let the handler take any number as the rate, and it no longer keeps the promise of `vat`, which is [U5001](/docs/errors/U5001/):

```diff include="program..refused/2:src/store.una"
--- a/src/store.una
+++ b/src/store.una
@@ -14,7 +14,7 @@
     ensures 0 <= result and result <= basis
 
 --- The settings, fixed when the program starts.
-handler fixed(currency: Text, vat: Int in 0..10000) for Settings
+handler fixed(currency: Text, vat: Int) for Settings
   op currency() = currency
   op vat() = vat
 
```

```text include="refused/2/expected/diagnostics.txt"
error U5001 at src/store.una:19:14: postcondition of `vat` is refuted
  counterexample: result = 10001, vat = 10001
```

## What it replaces elsewhere

In a language with classes, a singleton is a class with a private constructor and a static method that returns its one instance. Any code can call that method, so nothing in a function's signature says it depends on the instance. Tests share it, and each must put it back as it found it.

In Una the instance is whatever handler the caller installed, and the signature says who depends on it. A test installs its own. The cost is the `uses` line on every function between `main` and the reader, and that line is also the answer to "what breaks if the tax rate changes".

## Limits

- A handler holds no state between calls. This form fits what is fixed for a run: settings, a price list, a catalog. A counter or a cache that changes is a value some function owns and passes with `edit`, or a service of the host behind a capability.
- Nothing makes the instance the only one. A function may install other settings for a call of its own, as `main` does twice. Where that must not happen, keep the handlers private to the module that starts the program: a function cannot install a handler it cannot name.
- The `uses` line is repeated at every level. It can be narrowed on the way down and never left out.
- The rate is multiplied by a price in `with_vat`. Of a product of two unknowns the solver knows the sign, when both are at least 0, and that is enough for `result >= cents`. Nothing about the size of the tax is promised, so the rounding is tested, not proven.
