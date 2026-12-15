---
pattern: 1
title: Template method
summary: The order of the steps is fixed and belongs to one place, while what some of the steps do differs from case to case.
editions: ["0.5"]
codes: [U5001]
---

# Template method

A fixed sequence that owns its result, and steps that each keep a promise.

## The problem

Every payslip is made the same way: work out the gross pay, work out what is withheld from it, pay the rest. How the gross is worked out differs between an employee on a salary and a contractor, and so does what is withheld. The sequence should be written once, and a new kind of contract should not be able to change it, or to make a payslip that pays less than nothing.

## How it works

Template method writes the order of the steps once, and leaves some of the steps to be filled in for each case. The fixed part decides when each step runs and what is done with its answer; the parts that vary only answer. Reach for it when every case follows the same sequence and only a few steps differ, and the sequence must not drift from case to case. When the whole procedure differs from one case to the next, and there is no shared sequence to protect, swap the whole rule with [Strategy](/patterns/design/strategy/) instead.

In this entry, `payslip` is the sequence, and the handler installed as `@rules` answers its two steps:

```mermaid
sequenceDiagram
    accTitle: payslip asks the installed PayRules handler for the gross pay, then for what is withheld from it, and works out the net pay itself
    participant C as main
    participant P as payslip
    participant H as salaried or contractor
    C->>P: payslip(hours) with @rules = a handler
    P->>H: gross(hours)
    H-->>P: gross, at least 0
    P->>H: withheld(gross)
    H-->>P: withheld, from 0 to gross
    Note over P: net = gross - withheld
    P-->>C: Payslip(gross, withheld, net)
```

The usual form is a base class whose method calls steps that subclasses override; here the steps are the operations of a capability, and a handler gives them without seeing the sequence.

## Una's form

The sequence is one function. The steps that differ are the operations of one capability, each with a contract, and a kind of contract is a handler that gives all of them.

```una include="program/src/payroll.una#PayRules..payslip"
--- The two steps that differ from one kind of contract to another. The order they run in, and
--- what is done with their answers, belongs to `payslip`.
pub capability PayRules
  op gross(hours: Nat) -> Int
    ensures result >= 0
  op withheld(gross: Nat) -> Int
    ensures 0 <= result and result <= gross

--- The month's payslip: the gross pay, then what is withheld from it, then what is left.
pub payslip(hours: Nat) -> Payslip
  ensures result.net >= 0
  ensures result.net + result.withheld == result.gross
  uses @rules: PayRules[gross, withheld]
=
  const gross = @rules.gross(hours)
  const withheld = @rules.withheld(gross)
  Payslip(gross: gross, withheld: withheld, net: gross - withheld)
```

`payslip` promises that the net pay is not negative and that the three amounts add up. It proves both from the promises of the two steps, without knowing a single handler. A handler is proven against the same promises on its own. The two proofs meet at the capability, so any handler that is accepted works under the sequence. [Capabilities](/learn/capabilities/) and [contracts](/learn/contracts/) are the chapters behind this page.

## The program

```una title="program/src/payroll.una" verified="check, run, test" include="program/src/payroll.una"
module payroll

--- What one person is paid for a month, in cents.
pub kind Payslip
  gross: Int
  withheld: Int
  net: Int

--- The two steps that differ from one kind of contract to another. The order they run in, and
--- what is done with their answers, belongs to `payslip`.
pub capability PayRules
  op gross(hours: Nat) -> Int
    ensures result >= 0
  op withheld(gross: Nat) -> Int
    ensures 0 <= result and result <= gross

--- The month's payslip: the gross pay, then what is withheld from it, then what is left.
pub payslip(hours: Nat) -> Payslip
  ensures result.net >= 0
  ensures result.net + result.withheld == result.gross
  uses @rules: PayRules[gross, withheld]
=
  const gross = @rules.gross(hours)
  const withheld = @rules.withheld(gross)
  Payslip(gross: gross, withheld: withheld, net: gross - withheld)

--- A fixed salary, with a fixed amount withheld above an allowance.
handler salaried(salary: Nat, allowance: Nat, levy: Nat) for PayRules
  op gross(hours) = salary
  op withheld(gross) = min(max(gross - allowance, b: 0), b: levy)

--- The hours of a month that a contractor's fixed sum pays for.
const contract_hours: Nat = 160

--- A fixed month up to `contract_hours` and a flat overtime sum on top above that, with nothing
--- withheld: a contractor pays their own taxes.
handler contractor(month: Nat, overtime: Nat) for PayRules
  op gross(hours) = if hours <= contract_hours then month else month + overtime
  op withheld(gross) = 0

--- One line of the payroll.
pub line(slip: Payslip) -> Text = "gross {slip.gross} cents, withheld {slip.withheld} cents, net {slip.net} cents"

pub main() -> Unit
  uses @console: Console[print]
=
  const chief = payslip(168) with @rules = salaried(salary: 320000, allowance: 100000, levy: 45000)
  @console.print("chief, salaried: {line(chief)}")
  const clerk = payslip(168) with @rules = salaried(salary: 120000, allowance: 100000, levy: 45000)
  @console.print("clerk, salaried: {line(clerk)}")
  const consultant = payslip(172) with @rules = contractor(month: 400000, overtime: 30000)
  @console.print("consultant, contractor: {line(consultant)}")

test "a salary above the allowance has the levy withheld"
  given @rules = salaried(salary: 320000, allowance: 100000, levy: 45000)
  do payslip(168)
  expect result.net == 275000

test "a salary just above the allowance loses no more than the part above it"
  given @rules = salaried(salary: 120000, allowance: 100000, levy: 45000)
  do payslip(168)
  expect result.withheld == 20000

test "a salary at the allowance has nothing withheld"
  given @rules = salaried(salary: 100000, allowance: 100000, levy: 45000)
  do payslip(168)
  expect result.withheld == 0

test "a salary below the allowance has nothing withheld"
  given @rules = salaried(salary: 80000, allowance: 100000, levy: 45000)
  do payslip(168)
  expect result.withheld == 0

test "a contractor above 160 hours is paid the overtime"
  given @rules = contractor(month: 400000, overtime: 30000)
  do payslip(172)
  expect result.net == 430000
```

`una run .` prints:

```text include="program/expected/output.txt"
chief, salaried: gross 320000 cents, withheld 45000 cents, net 275000 cents
clerk, salaried: gross 120000 cents, withheld 20000 cents, net 100000 cents
consultant, contractor: gross 430000 cents, withheld 0 cents, net 430000 cents
```

Three things to read in it:

- A handler cannot reach into `payslip`. There is no method to override and no call to a parent to forget: a handler gives the steps and nothing else.
- `salaried` withholds a fixed levy, but never more than the part of the pay above the allowance: `min(max(gross - allowance, b: 0), b: levy)`. The cap at the part above the allowance is there because of the contract: without it, the handler is refused.
- A step can be trivial. `contractor` withholds 0, which keeps `0 <= result and result <= gross` for every gross.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test payroll "a salary above the allowance has the levy withheld" ... ok
test payroll "a salary just above the allowance loses no more than the part above it" ... ok
test payroll "a salary at the allowance has nothing withheld" ... ok
test payroll "a salary below the allowance has nothing withheld" ... ok
test payroll "a contractor above 160 hours is paid the overtime" ... ok

5 tests: 5 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| No payslip has a negative net pay | proven | `ensures result.net >= 0` of `payslip`, for every handler and every number of hours. |
| Net pay and what is withheld add up to the gross | proven | The second `ensures` of `payslip`. |
| Each kind of contract withholds between 0 and the gross | proven | Each handler's `withheld` against the operation's `ensures`. |
| The steps run in the order gross, withheld, net | by construction | It is the body of `payslip`, and no handler can change it. |
| The sample payslips are the ones shown, and a salary at or below the allowance has nothing withheld | tested | Five tests. |
| The amounts in a handler are the ones the contract of employment says | assumed | They are parameters; nothing here checks them against a document. |

Add a kind of contract that withholds a fixed fee from any pay, and it is refused, with the payslip that breaks it:

```diff include="program..refused/1:src/payroll.una"
--- a/src/payroll.una
+++ b/src/payroll.una
@@ -38,6 +38,11 @@
   op gross(hours) = if hours <= contract_hours then month else month + overtime
   op withheld(gross) = 0
 
+--- A fixed fee withheld from every payslip, whatever it holds.
+handler union(salary: Nat, fee: Nat) for PayRules
+  op gross(hours) = salary
+  op withheld(gross) = fee
+
 --- One line of the payroll.
 pub line(slip: Payslip) -> Text = "gross {slip.gross} cents, withheld {slip.withheld} cents, net {slip.net} cents"
 
```

```text include="refused/1/expected/diagnostics.txt"
error U5001 at src/payroll.una:44:24: postcondition of `withheld` is refuted
  counterexample: fee = 1, gross = 0, result = 1, salary = 0
```

The sequence is held to the steps' contracts too. Pass the hours where the gross goes, two numbers of the same type, and `payslip` can no longer prove its own promise:

```diff include="program..refused/2:src/payroll.una"
--- a/src/payroll.una
+++ b/src/payroll.una
@@ -21,7 +21,7 @@
   uses @rules: PayRules[gross, withheld]
 =
   const gross = @rules.gross(hours)
-  const withheld = @rules.withheld(gross)
+  const withheld = @rules.withheld(hours)
   Payslip(gross: gross, withheld: withheld, net: gross - withheld)
 
 --- A fixed salary, with a fixed amount withheld above an allowance.
```

```text include="refused/2/expected/rendered.txt"
[U5001] Error: postcondition of `payslip` is refuted
    ╭─[ src/payroll.una:25:3 ]
    │
 19 │   ensures result.net >= 0
    │           ───────┬───────
    │                  ╰───────── ensures clause
    │
 25 │   Payslip(gross: gross, withheld: withheld, net: gross - withheld)
    │   ────────────────────────────────┬───────────────────────────────
    │                                   ╰───────────────────────────────── postcondition of `payslip` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `result.net >= 0` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-497a2410d56f (postcondition) is refuted: result.net >= 0
    │
    │ Note 2: counterexample: hours = 1, result = Payslip#0, result.net = -1
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

Both answers are [U5001](/docs/errors/U5001/).

## What it replaces elsewhere

In a language with classes, the sequence is a method of a base class, and the steps are abstract methods that each subclass overrides. The base class trusts its subclasses: a step may return anything of the right type, and a subclass may override the sequence itself unless the language has a way to forbid it and the author used it.

Una has no inheritance, so the two halves are separate things. The sequence is an ordinary function, which nothing can override. The steps are a capability, which says what each must guarantee. What a base class documents in a comment, "subclasses must not withhold more than the gross", is here a line the verifier enforces.

This is [Strategy](/patterns/design/strategy/) with more than one operation, and the difference is one of emphasis: there the caller swaps a rule, here the sequence is the point and the rules serve it.

## Limits

- Every handler gives every operation. There is no default step to inherit; a handler that wants another handler's answer declares its own `uses` and asks, as `free_above` does in Strategy.
- The promises must be ones the solver can use. A gross pay of `hours * rate`, two unknowns multiplied, is known only by its sign, and a promise about its size is answered with [U5002](/docs/errors/U5002/). The handlers above use fixed amounts.
- The order of the steps is fixed by the body, and is not a property the verifier states. What it proves is the result: the two `ensures` of `payslip`.
