---
pattern: 1
title: Factory method
summary: A fixed procedure has to create something along the way, and what exactly it creates is decided by whoever runs the procedure.
editions: ["0.5"]
codes: [U5001]
---

# Factory method

The step that creates is an operation of a capability, and the procedure calls it: each handler makes the value its own way, and every handler is proven to keep the contract the procedure relies on (design by contract).

## The problem

A shop bills its orders the same way every time: add up the lines, then make the invoice. Making the invoice is the part that changes. A customer in the same country pays tax at the standard rate; a business in another country of the customs union accounts for the tax itself; a customer overseas buys without tax. The billing code should not change for each case, and whatever way the invoice is made, its total must be the net amount plus the tax, to the cent.

## How it works

A factory method lets a fixed procedure create a value at one step without deciding how it is made: the step is left open, and whoever runs the procedure fills it in. The procedure stays the same for every caller, and only the making of the value changes. Reach for it when one procedure must make one kind of value in several ways, and the procedure relies on a promise about what it gets back. When there is only one way to make the value, a plain function call is enough. When several related values must be made the same way, [Abstract factory](/patterns/design/abstract-factory/) groups them.

The program bills the same order three times, each time with a different handler of `Invoicing` in force:

```mermaid
sequenceDiagram
    accTitle: main calls bill three times on the same order, with the domestic, reverse_charge and export handlers in turn. bill adds up the lines to 27694 cents and calls issue, and the handler in force makes the invoice
    participant M as main
    participant B as bill
    participant D as domestic
    participant R as reverse_charge
    participant E as export
    M->>B: bill(order) with @invoicing = domestic()
    Note over B: net = 24900 + 1995 + 799 = 27694
    B->>D: issue(27694)
    D-->>B: Invoice, tax 5816, gross 33510
    B-->>M: the Invoice, which main names home
    M->>B: bill(order) with @invoicing = reverse_charge()
    B->>R: issue(27694)
    R-->>B: Invoice, tax 0, gross 27694
    B-->>M: the Invoice, which main names abroad
    M->>B: bill(order) with @invoicing = export()
    B->>E: issue(27694)
    E-->>B: Invoice, tax 0, gross 27694
    B-->>M: the Invoice, which main names overseas
```

The textbook form overrides a creation method in a subclass of the procedure's class; here the procedure is one function, and the caller picks the way of making the invoice for each call with `with`.

## Una's form

This is the form of the [Strategy](/patterns/design/strategy/) page, with one difference: the operation returns a whole value, the invoice, and its promise is about the fields of that value. The step is a capability:

```una include="program/src/invoices.una#Invoicing"
--- The one step of billing that differs from one customer to the next: making the invoice for
--- a net amount. Every way of making it keeps the same promise.
pub capability Invoicing
  op issue(net: Nat) -> Invoice
    ensures result.net == net and result.tax <= net and result.gross == result.net + result.tax
```

The procedure names the capability in its header and calls it where the invoice is made. It does not know which handler is in force:

```una include="program/src/invoices.una#bill"
--- Bills an order: adds up its lines, and has the invoice made by the handler in force.
pub bill(lines: List[Line]) -> Invoice
  uses @invoicing: Invoicing[issue]
=
  var net: Nat = 0
  for line in lines
    net = net + line.cents
  @invoicing.issue(net)
```

Una has no subclasses to override a creation method, and no constructors to hide behind it. A handler stands where a subclass would, and the caller picks one with `with`. [Capabilities](/learn/capabilities/) and [contracts](/learn/contracts/) are the chapters behind this page.

## The program

:::steps
```una title="program/src/invoices.una" verified="check, run, test" include="program/src/invoices.una"
module invoices

--- Rates are in basis points, hundredths of a percent.
const basis: Nat = 10000

--- Half of `basis`: added before dividing, it rounds half a cent up.
const half: Nat = 5000

--- The standard rate of tax where the shop is, 21%.
const standard_rate: Nat = 2100

--- One line of an order: what was bought, and what it costs in cents.
pub kind Line
  item: Text
  cents: Nat

--- An invoice: the amount before tax, the tax, what the customer pays, and why the tax is
--- what it is.
pub kind Invoice
  net: Nat
  tax: Nat
  gross: Nat
  basis_of_tax: Text

--- The one step of billing that differs from one customer to the next: making the invoice for
--- a net amount. Every way of making it keeps the same promise.
pub capability Invoicing
  op issue(net: Nat) -> Invoice
    ensures result.net == net and result.tax <= net and result.gross == result.net + result.tax

--- Bills an order: adds up its lines, and has the invoice made by the handler in force.
pub bill(lines: List[Line]) -> Invoice
  uses @invoicing: Invoicing[issue]
=
  var net: Nat = 0
  for line in lines
    net = net + line.cents
  @invoicing.issue(net)

--- A customer in the same country: tax at the standard rate, rounded to the nearest cent.
handler domestic() for Invoicing
  op issue(net) =
    const tax = (net * standard_rate + half) / basis
    Invoice(net, tax, gross: net + tax, basis_of_tax: "{standard_rate / 100}% standard rate")

--- A business in another country of the same customs union: it accounts for the tax itself.
handler reverse_charge() for Invoicing
  op issue(net) = Invoice(net, tax: 0, gross: net, basis_of_tax: "reverse charge")

--- A customer outside the customs union: goods leave the country without tax.
handler export() for Invoicing
  op issue(net) = Invoice(net, tax: 0, gross: net, basis_of_tax: "zero-rated export")

--- An invoice in one line, in euros and cents.
pub show(invoice: Invoice) -> Text = "net {euros(invoice.net)}, tax {euros(invoice.tax)} ({invoice.basis_of_tax}), total {euros(invoice.gross)}"

--- Cents written as euros, with two digits after the point.
euros(cents: Nat) -> Text
=
  const rest = cents mod 100
  if rest < 10 then "{cents / 100}.0{rest}" else "{cents / 100}.{rest}"

pub main() -> Unit
  uses @console: Console[print]
=
  const order = [Line(item: "desk", cents: 24900), Line(item: "lamp", cents: 1995),
    Line(item: "cable", cents: 799)
  ]
  const home = bill(order) with @invoicing = domestic()
  const abroad = bill(order) with @invoicing = reverse_charge()
  const overseas = bill(order) with @invoicing = export()
  @console.print("domestic: {show(home)}")
  @console.print("business abroad: {show(abroad)}")
  @console.print("overseas: {show(overseas)}")

test "tax at 21% rounds half a cent up"
  given @invoicing = domestic()
  do bill([Line(item: "pen", cents: 50)]).tax
  expect result == 11

test "an order with no lines costs nothing"
  given @invoicing = domestic()
  do bill([]).gross
  expect result == 0

test "a reverse charge bills the net amount"
  given @invoicing = reverse_charge()
  do bill([Line(item: "desk", cents: 24900)]).gross
  expect result == 24900
```

1. **`Invoice(net, tax, …`.** A constructor of two or more fields labels every field, the first one too, so a bare name there is short for the field of that name: `net`, the parameter of `issue`, is `net: net`, and `tax`, the local just computed, is `tax: tax` ([Building a value](/learn/kinds/records/#building-a-value)). `gross` and `basis_of_tax` have no such name, and are written with their labels.
:::

`una run .` bills the same order three ways:

```text include="program/expected/output.txt"
domestic: net 276.94, tax 58.16 (21% standard rate), total 335.10
business abroad: net 276.94, tax 0.00 (reverse charge), total 276.94
overseas: net 276.94, tax 0.00 (zero-rated export), total 276.94
```

Two things to read in it:

- The tax is computed in basis points with a named rate, and rounded half up by adding half the divisor before dividing: 27694 cents at 21% is 5815.74, which rounds to 5816.
- `bill` is written once. A fourth way of invoicing, such as a reduced rate for books, is one more handler, and it is proven against the same promise when the package is checked.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test invoices "tax at 21% rounds half a cent up" ... ok
test invoices "an order with no lines costs nothing" ... ok
test invoices "a reverse charge bills the net amount" ... ok

3 tests: 3 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| Every invoice, however it is made, totals its net amount plus its tax, keeps the net amount it was given, and taxes at most 100% | proven | The `ensures` of `issue`, against each handler. |
| `bill` can make an invoice and do nothing else | proven | Its header declares `Invoicing[issue]` and nothing else. |
| Tax at the standard rate rounds half a cent up | tested | One test, for the amount it names. |
| The rates and the treatment of each kind of customer are those of the law | assumed | They are written in the handlers; no tool checks them against a tax code. |

A handler that truncates the tax while it rounds the total:

```diff include="program..refused/1:src/invoices.una"
--- a/src/invoices.una
+++ b/src/invoices.una
@@ -8,6 +8,9 @@
 
 --- The standard rate of tax where the shop is, 21%.
 const standard_rate: Nat = 2100
+
+--- The net amount and its tax at the standard rate, 121%.
+const with_tax: Nat = 12100
 
 --- One line of an order: what was bought, and what it costs in cents.
 pub kind Line
@@ -40,8 +43,9 @@
 --- A customer in the same country: tax at the standard rate, rounded to the nearest cent.
 handler domestic() for Invoicing
   op issue(net) =
-    const tax = (net * standard_rate + half) / basis
-    Invoice(net, tax, gross: net + tax, basis_of_tax: "{standard_rate / 100}% standard rate")
+    const tax = net * standard_rate / basis
+    const gross = (net * with_tax + half) / basis
+    Invoice(net, tax, gross, basis_of_tax: "{standard_rate / 100}% standard rate")
 
 --- A business in another country of the same customs union: it accounts for the tax itself.
 handler reverse_charge() for Invoicing
```

`una check .` answers with [U5001](/docs/errors/U5001/). The counterexample is a net amount of 3 cents: the tax of 0.63 cents truncates to 0, the total of 3.63 rounds to 4, and the invoice no longer adds up. The values are the solver's, not those of a run:

```text include="refused/1/expected/rendered.txt"
[U5001] Error: postcondition of `issue` is refuted
    ╭─[ src/invoices.una:48:5 ]
    │
 32 │     ensures result.net == net and result.tax <= net and result.gross == result.net + result.tax
    │             ─────────────────────────────────────────┬─────────────────────────────────────────
    │                                                      ╰─────────────────────────────────────────── ensures clause
    │
 48 │     Invoice(net, tax, gross, basis_of_tax: "{standard_rate / 100}% standard rate")
    │     ───────────────────────────────────────┬──────────────────────────────────────
    │                                            ╰──────────────────────────────────────── postcondition of `issue` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `result.net == net and result.tax <= net and result.gross == result.net + result.tax` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-69c60fd48aa1 (postcondition) is refuted: result.net == net and result.tax <= net and result.gross == result.net + result.tax
    │
    │ Note 2: counterexample: net = 3, result = Invoice#0, result.gross = 4, result.net = 3, result.tax = 0
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

In a language with classes, Factory Method is an abstract method of a creator class that returns a product, and subclasses override it; the creator's other methods call it without knowing which subclass they run in. Functional code passes a function that makes the product.

In Una the creator's other methods are functions that declare the capability, and the override is a handler. What the product must satisfy, often a comment on the abstract method, is an `ensures` that every handler is proven against.

## Limits

- A handler is chosen per call, with `with`, not per object. A creator that keeps its way of creating for later cannot be written; the caller installs it again each time.
- The promise covers the fields it names. That the right rate is applied to the right customer is not stated, and so not checked.
- `bill` adds up the lines in a loop, and the verifier keeps only that the running total is a `Nat`. That the net amount is the sum of the lines is shown by the tests, not proven.
