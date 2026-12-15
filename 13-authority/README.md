---
learn: "13"
title: Limits on authority
editions: ["0.5"]
codes: [U0101, U3002, U3020, U3021, U3023, U5001, U7008]
time: 50
builds: A price sale with a dry run, whose authority is locked in ita.una and whose tag printer has a ceiling
prerequisites: ["11", "12"]
template: 2
nav: ["Conditions on operations", "Boundaries", "Locking a contract", "Day-to-day: a price sale", "Testing it", "Common mistakes", "Exercises", "Recap and reference"]
---

# 13 Limits on authority

[Chapter 12](/learn/capabilities/) showed how a header says what a function may do: print, look a customer up, send a mail. Three questions remain open in a working program. May the function do it on every call, or only in some, such as never in a dry run? Who notices when an edit widens a header? And how much may code that the store did not write, copied into `src/`, ever receive? This chapter answers each one with a rule that `una check` enforces: a condition on an operation, a lock on a header in `ita.una`, and a ceiling for a module. You end with a price sale that rehearses before it changes any price.

## What you'll build

:::build
A price sale for a store. It first runs as a dry run, which prints what it would change and changes nothing, then runs for real: it sets each new price and prints a shelf tag through a tag printer's module that the store copied in. The program prints:

```text include="day-to-day/expected/output.txt"
Dry run: 20 percent off
  LAMP-01 would go from 1990 to 1592
  DESK-02 would go from 24900 to 19920
  RUG-07 would go from 4500 to 3600
The dry run plans 6278 cents off
Sale: 20 percent off
  set LAMP-01 to 1592
  tag: [Desk lamp | 1592 cents]
  set DESK-02 to 19920
  tag: [Oak desk | 19920 cents]
  set RUG-07 to 3600
  tag: [Wool rug | 3600 cents]
The sale took 6278 cents off
```

You will learn to:

- write a condition on an operation, `set_price where not dry_run`, and read the proof the verifier makes of it;
- give a module from outside the store a ceiling, so that every call into it shows what it receives, and grant it less than you hold, `with @x = @y[ops]`;
- lock the `uses` of a public function in `ita.una`, so that an edit of the code alone cannot widen it;
- test a dry run's price with a stand-in price list.
:::

## Why it works this way

A header that lists `PriceList[set_price]` says that the function may set prices. It does not say when. In most programs, a rule such as "a dry run changes nothing" lives in an `if` somewhere in the body, or in a function three calls away. Nothing checks that every path respects it, and a rehearsal that forgets one branch changes real prices.

A second risk is the edit itself. The verifier proves that a body keeps its header, but an edit can change both together: the header loses a line, the body loses its guard, and the package still checks. In a change that touches many files, the missing line is easy to overlook.

A third risk is code the store did not write. A label printer's module, copied into the package, declares its own `uses`. A new version of it can ask for more, the clock today and the files tomorrow, and the store's code passes it what it asks for by name.

Una gives each risk a rule that the checker enforces. A condition puts "never in a dry run" into the header, where the verifier proves it on every path. A lock in `ita.una` keeps a copy of a header, so that widening it needs a change to the manifest, which a reviewer sees. A boundary gives a module a ceiling, and every call into it must grant each capability by hand, with no more authority than that ceiling allows.

> [!KEY]
> A header can say when a function may act, `ita.una` can lock what a header allows, and a module from outside can receive no more authority than its ceiling allows.

## 13.1 Conditions on operations

### What a condition on an operation is

A store gives a new employee a key to the stockroom, with one rule: during a fire drill, nobody takes stock out. The key says what the employee may open; the rule says when. A **condition on an operation** is such a rule, written in the header. `uses @supplier: Supplier[order where not dry_run]` says that the function may place an order, and only on a call where `dry_run` is false.

The verifier, the part of `una` that proves facts about your code before it runs ([chapter 5](/learn/contracts/#s5-1)), then proves the rule: at every place where the order can be placed, it shows that `dry_run` is false there. A function that could place an order during a dry run does not check.

### The edition of this chapter

Every package of this chapter is written in edition `0.5`, the newest edition, which is a preview, and names it in `ita.una` as in [chapter 1](/learn/hello/#making-the-package):

```una include="steps/01-conditions/ita.una" title="steps/01-conditions/ita.una"
ita restock
  version 0.1.0
  edition 0.5

run
  entry restock
  grants
    console
```

Conditions on operations, narrowed rebindings, and the `boundaries` and `contracts` sections of the manifest need edition `0.3` or later, as [chapter 19](/learn/editions/) explains; in an older package they do not check. This chapter adds three things to authority, one per section: conditions on operations, here; boundaries, with a narrower kind of rebinding, `with @x = @y[ops]` ([section 13.2](#s13-2)); and locked contracts ([section 13.3](#s13-3)).

### Why an operation needs a condition

A function often has a mode in which it must not act: a dry run, a preview, a rehearsal. Without a condition, the header of a restock function says only `Supplier[order]`, and the rule "never order in a dry run" lives in the body. A reader must read every branch to know that the rule holds, and so must every reader after the next edit. A condition moves the rule to the header, and the verifier checks the body against it.

Each example of this chapter is a package of its own, as [chapter 2](/learn/numbers/#each-step-is-a-package) explains.

### How to write a condition

After an operation's name, in the brackets of `uses`, write `where` and a condition. The restock step lets `reorder` place an order only when `dry_run` is false:

:::steps
```una include="steps/01-conditions/src/restock.una" title="steps/01-conditions/src/restock.una" verified="check, run"
module restock

--- The supplier's ordering service.
capability Supplier
  op order(sku: Text, units: Int) -> Unit

--- Reorders a SKU that runs low, enough to fill its shelf again. A dry run only says what it
--- would order.
reorder(sku: Text, left: Int, dry_run: Bool) -> Unit
  uses @supplier: Supplier[order where not dry_run]
  uses @console: Console[print]
=
  const reorder_point = 5
  const par_level = 20
  if left >= reorder_point
    unit
  else if dry_run
    @console.print("would order {par_level - left} x {sku}")
  else
    @supplier.order(sku, units: par_level - left)

--- A supplier on a developer's machine: it prints each order instead of placing it.
handler printed() for Supplier
  uses @console: Console[print]
  op order(sku, units) = @console.print("ordered {units} x {sku}")

pub main() -> Unit
  uses @console: Console[print]
=
  reorder("LAMP-01", left: 2, dry_run: true) with @supplier = printed()
  reorder("LAMP-01", left: 2, dry_run: false) with @supplier = printed()
  reorder("DESK-02", left: 9, dry_run: false) with @supplier = printed()
```

1. **`capability Supplier`.** A capability of the package, with one operation, `order` ([chapter 12](/learn/capabilities/#s12-3)).
2. **`uses @supplier: Supplier[order where not dry_run]`.** The operation `order`, then `where`, then the condition `not dry_run`. The condition is a `Bool` over the function's parameters, written in the refinement language of [chapter 5](/learn/contracts/#the-refinement-language), like a `requires` clause.
3. **`const reorder_point = 5` and `const par_level = 20`.** The store's rule, each number named once: a SKU with fewer than `reorder_point` units left is ordered back up to `par_level`, so an order is `par_level - left` units.
4. **`if left >= reorder_point` … `else if dry_run` … `else`.** The body. In the `else` branch, which places the order, the verifier knows that `dry_run` is false, which is the condition.
5. **`handler printed()`.** A supplier for a developer's machine: it prints each order instead of placing it.
:::

`una run .` prints:

```text include="steps/01-conditions/expected/output.txt"
would order 18 x LAMP-01
ordered 18 x LAMP-01
```

The first call is a dry run, so it only prints what it would order. The second places the order: 18 units, which bring the 2 left back to the par level of 20. The third finds enough stock and does nothing.

### Every form of a condition

The step `02-condition-forms` has one function for each form, and a `main` that calls them:

```una include="steps/02-condition-forms/src/supply.una" title="steps/02-condition-forms/src/supply.una" verified="check, run"
module supply

--- The supplier's service. A quote costs nothing; an order buys the units.
capability Supplier
  op quote(sku: Text, units: Int) -> Int
  op order(sku: Text, units: Int) -> Unit

--- One operation with a condition: an order only where `dry_run` is false.
reorder(sku: Text, units: Int, dry_run: Bool) -> Unit
  uses @supplier: Supplier[order where not dry_run]
=
  if not dry_run
    @supplier.order(sku, units)

--- Two operations: `quote` has no condition, and the condition on `order` has two parts.
restock(sku: Text, units: Int, dry_run: Bool) -> Int
  uses @supplier: Supplier[quote, order where not dry_run and units <= 50]
=
  const cost = @supplier.quote(sku, units)
  if not dry_run and units <= 50
    @supplier.order(sku, units)
  cost

--- A call is checked too: `reorder` may order only where `not dry_run` holds, and so may this
--- function, which reorders the same number of units of each SKU in `skus`.
reorder_all(skus: List[Text], units: Int, dry_run: Bool) -> Unit
  uses @supplier: Supplier[order where not dry_run]
=
  for sku in skus
    reorder(sku, units, dry_run)

--- A supplier on a developer's machine: it quotes 250 cents a unit, and prints each order
--- unless it is `quiet`. A handler's `uses` may carry a condition too.
handler printed(quiet: Bool) for Supplier
  uses @console: Console[print where not quiet]
  op quote(sku, units) = units * 250
  op order(sku, units) =
    if not quiet
      @console.print("ordered {units} x {sku}")

pub main() -> Unit
  uses @console: Console[print]
=
  reorder("LAMP-01", units: 20, dry_run: true) with @supplier = printed(quiet: false)
  reorder("LAMP-01", units: 20, dry_run: false) with @supplier = printed(quiet: false)
  const small = restock("DESK-02", units: 5, dry_run: false) with @supplier = printed(quiet: false)
  @console.print("5 desks cost {small}")
  const large = restock("RUG-07", units: 80, dry_run: false) with @supplier = printed(quiet: false)
  @console.print("80 rugs would cost {large}, too many to order at once")
  const low = ["CHAIR-09", "SHELF-04", "STOOL-11"]
  reorder_all(low, units: 10, dry_run: false) with @supplier = printed(quiet: false)
  reorder("CHAIR-09", units: 10, dry_run: false) with @supplier = printed(quiet: true)
```

```text include="steps/02-condition-forms/expected/output.txt"
ordered 20 x LAMP-01
ordered 5 x DESK-02
5 desks cost 1250
80 rugs would cost 20000, too many to order at once
ordered 10 x CHAIR-09
ordered 10 x SHELF-04
ordered 10 x STOOL-11
```

#### One operation with a condition

`reorder` lists one operation, `order`, with the condition `not dry_run`, and guards the order with `if not dry_run`. Its first call, a dry run, prints nothing.

#### Operations with and without a condition

`restock` lists two operations in one pair of brackets, separated by a comma: `quote`, with no condition, and `order`, with one. An operation without `where` may run on every call, so `restock` asks for a quote even in a dry run.

#### A condition of several parts

A condition is any `Bool` of the refinement language over the parameters: `not dry_run and units <= 50` lets `restock` order only outside a dry run, and at most 50 units at once. The rugs ask for 80, so `restock` gives back the quote and orders nothing.

#### A call of a function with a condition

`reorder_all` calls `reorder` once for each SKU of its list, and holds the same condition. A call is checked as an operation is: `reorder` may order where `not dry_run` holds of the arguments it receives, and `reorder_all` passes its own `dry_run`, so the condition of `reorder_all` covers the call, however many times the loop makes it.

#### A condition in a handler's `uses`

A handler's `uses` may carry a condition too, over the handler's own parameters. `printed(quiet: Bool)` may print only where `quiet` is false, and its `order` guards the print. The last call of `main` installs a quiet supplier, so its order prints nothing.

### How a condition is checked

#### At every operation

The verifier proves the condition at every place where the operation can run. Take the dry-run branch out of the restock of [How to write a condition](#how-to-write-a-condition):

```diff include="steps/01-conditions..steps/03-unguarded:src/restock.una" context="1" title="src/restock.una"
--- a/src/restock.una
+++ b/src/restock.una
@@ -16,4 +16,2 @@
     unit
-  else if dry_run
-    @console.print("would order {par_level - left} x {sku}")
   else
```

```text include="steps/03-unguarded/expected/rendered.txt"
[U5001] Error: `@supplier.order` may run where `not dry_run` is not proven
    ╭─[ src/restock.una:18:5 ]
    │
 10 │   uses @supplier: Supplier[order where not dry_run]
    │                                        ─────┬─────
    │                                             ╰─────── condition
    │
 18 │     @supplier.order(sku, units: par_level - left)
    │     ──────────────────────┬──────────────────────
    │                           ╰──────────────────────── `@supplier.order` may run where `not dry_run` is not proven
    │
    │ Help 1: repair 1: guard the operation with `if not dry_run`
    │
    │ Help 2: repair 2: add `requires not dry_run` to the enclosing function; its callers then prove it
    │
    │ Note 1: obligation ob-c36fd10895b1 (effect_condition) is refuted: not dry_run
    │
    │ Note 2: counterexample: dry_run = true, left = 4, par_level = 20, reorder_point = 5
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

Read it as any diagnostic of the verifier:

- The first line names the operation and the condition: `@supplier.order` may run where `not dry_run` is not proven.
- The marks point at two places: the condition in the header, labeled `condition`, and the operation that may break it.
- The counterexample, `dry_run = true, left = 4, par_level = 20, reorder_point = 5`, is a call where it goes wrong: a dry run with 4 units left, fewer than the reorder point. It lists the two constants of the body too, with their values.
- The first repair guards the operation with `if not dry_run`. The second adds `requires not dry_run`, which would forbid dry runs altogether: callers would then have to prove that `dry_run` is false.

#### At every call

A call of a function that may perform the operation is such a place too. The verifier reads the callee's header there: the callee's condition, at the call's arguments, must imply the caller's. A callee without a condition on the operation may perform it on every call, so its call needs a guard. [Check yourself: conditions](#check-yourself-conditions) shows what happens when a callee's header drops its condition.

#### At every handler you install

A handler installed inside the function, as `with @restock = via_supplier()`, counts as a call too. When the handler's own `uses` list the operation, the handler's condition must imply the function's, and the check is charged at the `with`. A handler whose `uses` list `Supplier[order]` with no condition may order on every call, so a function that holds `Supplier[order where not dry_run]` and installs it gets U5001 at the `with`. The diagnostic's first repair writes the condition in the `uses` of the handler; the second guards the `with` with `if not dry_run`.

#### For the whole call

A condition reads the arguments the caller passed, so its value is fixed for the whole call.

#### Never inferred

A private function without `uses` gets its `uses` inferred from its body ([chapter 6](/learn/functions/#s6-3)), and an inferred `uses` has no condition on any operation. A condition exists only where a header writes it.

#### Not a function value

A function can usually be passed to another function as an argument ([chapter 10](/learn/collections/#s10-2)). A function whose `uses` carry a condition cannot: the function that receives it could not prove the condition, so using its name as a value is U3006. A lambda that calls it can be passed, as any lambda can.

### A condition, a guard or a narrower header

:::decide
**Which to use:**

| You want… | Use |
| --- | --- |
| A function that may perform an operation only on some calls, such as never in a dry run | A condition: `op where …` in its `uses` |
| A function that never performs an operation | Leave the operation out of its `uses` |
| To skip an operation on some calls, with no promise to callers | A guard, `if …`, in the body |
| A function that must never be called in some case at all | `requires`, as in [chapter 5](/learn/contracts/#s5-1) |
:::

A guard alone keeps the body right today; a condition makes the rule part of the header, so the next edit of the body is checked against it too.

### Check yourself: conditions

In the step of [Every form of a condition](#every-form-of-a-condition), `reorder` keeps its guard, `if not dry_run`, but its header loses the condition:

```diff include="steps/02-condition-forms..steps/04-header-not-body:src/supply.una" context="1" title="src/supply.una"
--- a/src/supply.una
+++ b/src/supply.una
@@ -7,5 +7,5 @@
 
---- One operation with a condition: an order only where `dry_run` is false.
+--- Orders only where `dry_run` is false, but its header no longer says so.
 reorder(sku: Text, units: Int, dry_run: Bool) -> Unit
-  uses @supplier: Supplier[order where not dry_run]
+  uses @supplier: Supplier[order]
 =
```

`reorder_all` is unchanged. Does the package check?

:::answer Show the answer
No. `una check .` reports one diagnostic, at the call in `reorder_all`:

```text include="steps/04-header-not-body/expected/diagnostics.txt"
error U5001 at src/supply.una:30:5: `@supplier.order` may run where `not dry_run` is not proven
  counterexample: dry_run = true, skus = "List#0", skus.len = 1
```

The verifier checks a call against the callee's header, not its body. The header of `reorder` now lets it order on every call, so at the call in `reorder_all` the condition `not dry_run` is not proven, and `dry_run = true` refutes it, with a list of one SKU. The call stands once in the loop, so it is one diagnostic, whatever the length of the list. The first repair writes the condition back into the `uses` of `reorder`, and since `reorder` is private and in the same module, `una fix .` can make that edit:

```text include="steps/04-header-not-body/expected/rendered.txt#L12"
    │ Help 1: repair 1: write the condition in the `uses` of `reorder`, as `order where ...`: `not dry_run` with each parameter of this function replaced by the parameter of `reorder` it is passed as; `reorder` then proves it where it runs `order`; edit src/supply.una:10:33..10:33 to " where not dry_run"
```
:::

## 13.2 A ceiling for a module: boundaries

### What a boundary is

When a store lets a contractor in to service the label printer, it gives them a badge that opens the stockroom and nothing else. Whatever the contractor brings, the badge decides which doors open.

A **boundary** is such a badge for a module, written in `ita.una`. It marks a module, usually **vendored** code, a supplier's code copied into the package's `src/` ([chapter 11](/learn/packages/#s11-3)), and gives it a **ceiling**, a list of capabilities and operations. The ceiling bounds the authority each call into the module grants it: the bindings the module asks for, with every operation they permit, and each handler installed for the call, with its own `uses` and what it is given when it is installed. A call into the module that would grant more fails the check, and every call into it must grant each capability by hand, with `with`. The ceiling does not bound the operations that a handler implements, as [What counts against the ceiling](#what-counts-against-the-ceiling) shows.

### Why give a module a ceiling

The store copied a label printer's module into `src/vendor/labels.una`. A new version of it arrives, and besides printing, it now reads the clock. Its header says so, but the output does not change:

```diff include="steps/05-boundary..steps/06-unbounded:src/vendor/labels.una" context="0" title="src/vendor/labels.una"
--- a/src/vendor/labels.una
+++ b/src/vendor/labels.una
@@ -3 +3 @@
---- Prints a shelf label for a product, with its price in cents.
+--- Prints a shelf label for a product. This version also reads the clock.
@@ -5,0 +6 @@
+  uses @clock: Clock[now]
@@ -6,0 +8 @@
+  const printed_at = @clock.now()
```

This package has no boundary yet. The store accepts the new version with two small edits of its own: `main` declares that it holds the clock, and `ita.una` grants it. Without the first, `una check` reports U3001 at the call; without the second, `una check` and `una run` report U3012 ([chapter 12](/learn/capabilities/#s12-2)).

```diff include="steps/05-boundary..steps/06-unbounded:ita.una" context="0" title="ita.una"
--- a/ita.una
+++ b/ita.una
@@ -4,5 +3,0 @@
-
--- Code from the label printer's supplier: the most the store may ever grant it.
-boundaries
-  vendor.labels
-    may Console[print]
@@ -13,0 +9 @@
+    clock
```

```una include="steps/06-unbounded/src/store/app.una" title="steps/06-unbounded/src/store/app.una" verified="check, run"
module store.app

import vendor.labels (print_label)

pub main() -> Unit
  uses @console: Console[print]
  uses @clock: Clock[now]
=
  print_label("LAMP-01", cents: 1990)
```

```text include="steps/06-unbounded/expected/output.txt"
[LAMP-01 | 1990 cents]
```

The package checks and runs, and the label looks as before. The call itself did not change: `print_label` takes the clock by name, as any call passes the capabilities its callee needs ([chapter 12](/learn/capabilities/#s12-4)). Nothing at the call says where the clock goes, and once the store's code holds a capability for a job of its own, a later version of the supplier's module can start using it with no change at all in the store's code. With access to files, the same change could read data it was never meant to see. A boundary makes every such grant visible at the call, and turns one beyond the ceiling into an error.

### How to write `boundaries`

:::steps
```una include="steps/05-boundary/ita.una" title="steps/05-boundary/ita.una"
ita store
  version 0.1.0
  edition 0.5

-- Code from the label printer's supplier: the most the store may ever grant it.
boundaries
  vendor.labels
    may Console[print]

run
  entry store.app
  grants
    console
```

1. **`-- Code from the label printer's supplier`.** A comment: in `ita.una`, as in code, a line that starts with `--` is for the reader.
2. **`boundaries`.** The section of boundaries, between the head and `run`.
3. **`vendor.labels`.** One boundary, indented under the section: the module path of a module of the package. It also covers every module below it, by whole parts of the path: `vendor.labels` covers `vendor.labels.fonts`, but not `vendor.labelsmith`.
4. **`may Console[print]`.** The ceiling, indented under the module: one `may` line for each capability the module may receive, with its operations, `Capability[operation, …]`. It names no binding and no condition: a ceiling names capabilities and operations only.
:::

### Printing labels through a boundary

The module itself is ordinary Una. It declares what it uses, as any public function does:

```una include="steps/05-boundary/src/vendor/labels.una" title="steps/05-boundary/src/vendor/labels.una" verified="check"
module vendor.labels

--- Prints a shelf label for a product, with its price in cents.
pub print_label(sku: Text, cents: Int) -> Unit
  uses @console: Console[print]
=
  @console.print("[{sku} | {cents} cents]")
```

The store's code calls it:

```una include="steps/05-boundary/src/store/app.una" title="steps/05-boundary/src/store/app.una" verified="check, run"
module store.app

import vendor.labels (print_label)

pub main() -> Unit
  uses @console: Console[print]
=
  print_label("LAMP-01", cents: 1990) with @console = @console
```

```text include="steps/05-boundary/expected/output.txt"
[LAMP-01 | 1990 cents]
```

A call into the boundary takes nothing by name. The caller grants each capability with `with`, here `with @console = @console`: the label module's `@console` is the app's own `@console`. Elsewhere, this rebinding would be redundant; at a boundary it is the grant, so every call into the module shows exactly what it receives.

### How calls into a boundary are checked

A **call into a boundary** is a call from code outside the boundary to a function or a handler inside it. Code inside the boundary calls its own functions as usual.

#### Everything is granted with `with` (U3020)

Call the label module the usual way, without `with`:

```diff include="steps/05-boundary..steps/07-by-name:src/store/app.una" context="0" title="src/store/app.una"
--- a/src/store/app.una
+++ b/src/store/app.una
@@ -8 +8 @@
-  print_label("LAMP-01", cents: 1990) with @console = @console
+  print_label("LAMP-01", cents: 1990)
```

```text include="steps/07-by-name/expected/rendered.txt"
[U3020] Error: `print_label` is in the boundary `vendor.labels` and needs `@console: Console[print]`, which a call into it grants only with `with`
   ╭─[ src/store/app.una:8:3 ]
   │
 8 │   print_label("LAMP-01", cents: 1990)
   │   ─────────────────┬─────────────────
   │                    ╰─────────────────── `print_label` is in the boundary `vendor.labels` and needs `@console: Console[print]`, which a call into it grants only with `with`
   │
   ├─[ src/vendor/labels.una:5:3 ]
   │
 5 │   uses @console: Console[print]
   │   ──────────────┬──────────────
   │                 ╰──────────────── the boundary's requirement
   │
   │ Help: repair 1: grant `with @console = @console[print]`, narrowed to the operations the callee declares, which lie within the ceiling of `vendor.labels`; edit src/store/app.una:8:38..8:38 to " with @console = @console[print]"
   │
   │ Note: run `una explain U3020` for an explanation
───╯
1 of 1 diagnostics have an edit that `una fix` applies (`una fix --dry-run` lists them)
```

The first mark is the call, and the second is the requirement inside the boundary that the call left to be met by name. The fix is a `with` at the call, as in [Printing labels through a boundary](#printing-labels-through-a-boundary). The repair writes one, and `una fix .` applies it: `with @console = @console[print]`, a grant narrowed to the operations that the callee declares, a form that [Granting less at the call](#granting-less-at-the-call-with-x-yops) explains. Here the app's `@console` permits only `print`, so the narrowed grant and `with @console = @console` hand over the same. When no such grant lies within the ceiling, the repair is a description instead, and `una fix` applies nothing.

#### What a call grants stays within the ceiling (U3021)

Now add the boundary to the package of [Why give a module a ceiling](#why-give-a-module-a-ceiling), with the new version of the module, and grant it the clock with `with`:

```una include="steps/08-over-ceiling/src/store/app.una" title="steps/08-over-ceiling/src/store/app.una"
module store.app

import vendor.labels (print_label)

pub main() -> Unit
  uses @console: Console[print]
  uses @clock: Clock[now]
=
  print_label("LAMP-01", cents: 1990) with @console = @console, @clock = @clock
```

```text include="steps/08-over-ceiling/expected/rendered.txt"
[U3021] Error: the call of `print_label` grants `Clock[now]` to `vendor.labels`, whose ceiling in `ita.una` allows no operation of `Clock`
   ╭─[ src/store/app.una:9:3 ]
   │
 9 │   print_label("LAMP-01", cents: 1990) with @console = @console, @clock = @clock
   │   ─────────────────┬─────────────────
   │                    ╰─────────────────── the call of `print_label` grants `Clock[now]` to `vendor.labels`, whose ceiling in `ita.una` allows no operation of `Clock`
   │
   │ Help: repair 1: no grant keeps both, a handler's included: the callee declares `Clock[now]`, and the ceiling of `vendor.labels` allows no operation of `Clock`; narrow the callee's requirement `@clock` to operations the ceiling allows, which changes the callee, or the consumer decides between this module and its ceiling, which `una fix` never changes
   │
   │ Note: run `una explain U3021` for an explanation
───╯
```

The call grants `Clock[now]`, and the ceiling allows no operation of `Clock`. The help under the message says that no grant fits, a handler's included: the callee declares `Clock[now]`, and the ceiling withholds it, whoever would provide it, so the choice between the new version and the ceiling belongs to the store. To accept the new version, someone must widen the ceiling in `ita.una`, which a reviewer sees, or the store keeps the old version. `una fix .` never makes that choice, since it never edits `ita.una`. A handler for `Clock` with no `uses` of its own, a stand-in clock, would be refused too, as [What counts against the ceiling](#what-counts-against-the-ceiling) explains.

#### What counts against the ceiling

Each binding that the callee's `uses` name counts, with every operation it permits. A binding of the `with` that the callee does not ask for counts for nothing, since the callee can never use it. A handler installed for the call counts three ways: with the operations that the callee's requirement declares, which the handler provides; with its own `uses`; and with what it is given when it is installed, such as a function value that runs on a capability. A handler installed by an earlier caller and passed along by name reaches the call through a binding, which counts as a binding does.

So a handler for `Payments` with no `uses` of its own cannot be granted to a module whose ceiling allows only `Console[print]`: the callee's `uses @payments: Payments[refund]` grants `Payments[refund]`, which the ceiling does not name, and the call is U3021, with the handler named in the message. The ceiling is a complete list: a capability it does not name has no operation, whoever implements it. This holds since una 0.5.6; una 0.5.5 counted a handler only with its own `uses`. A handler that code inside the boundary installs for itself, for calls that stay inside it, is not a grant and does not count: a boundary can still write its own stand-ins. A ceiling bounds what reaches a module: the bindings it asks for, the operations of each handler it is given, and each handler's own `uses` and what the handler is given when it is installed.

A boundary module can never be one of the package's trusted modules, so it can never release labeled data ([chapter 17](/learn/information-flow/)).

#### What a boundary may say (U7008)

Each of these is U7008, at its line in `ita.una`: a module path that is not a module of the package, a module inside another boundary's modules, a malformed ceiling, a capability named twice in one ceiling, an unknown capability or operation, a module that the `trusted` section lists ([chapter 17](/learn/information-flow/)) inside a boundary, and the `entry` of `run` inside a boundary.

### Granting less at the call: `with @x = @y[ops]`

[Chapter 12](/learn/capabilities/#narrowing-a-greeting-that-may-only-look-up) showed one way authority narrows: a callee's header limits what it may use, whatever binding it receives. A ceiling does not stop at the callee's header, though. It counts every operation that the granted binding permits. So at a boundary, the caller must hand over less, and it can say so at the call.

#### What a narrowed rebinding is

When you lend a colleague your key ring for one errand, you can take off every key but the one they need. A **narrowed rebinding** does that with a binding: it hands the callee the caller's binding with only some of its operations. You write `with @x = @y[ops]`: the callee's name `@x`, `=`, the caller's binding `@y`, and in brackets the names of the operations the callee may receive, separated by commas. It is the rebinding `with @x = @y` of chapter 12, with brackets added.

#### Why a boundary needs it

In this step, the price list has two operations, and the label module reads prices to print them:

```una include="steps/09-narrow-wide/src/store/prices.una" title="steps/09-narrow-wide/src/store/prices.una"
module store.prices

--- The store's price list: reading a price, and setting one.
pub capability PriceList
  op price(sku: Text) -> Int
  op set_price(sku: Text, cents: Int) -> Unit
```

```una include="steps/09-narrow-wide/src/vendor/labels.una" title="steps/09-narrow-wide/src/vendor/labels.una"
module vendor.labels

import store.prices (PriceList)

--- Prints a shelf label with the current price of a product, read from the price list.
pub print_price_tag(sku: Text) -> Unit
  uses @prices: PriceList[price]
  uses @console: Console[print]
=
  const cents = @prices.price(sku)
  @console.print("[{sku} | {cents} cents]")
```

```una include="steps/09-narrow-wide/ita.una" title="steps/09-narrow-wide/ita.una"
ita store
  version 0.1.0
  edition 0.5

-- Code from the label printer's supplier: the most the store may ever grant it.
boundaries
  vendor.labels
    may Console[print]
    may PriceList[price]

run
  entry store.app
  grants
    console
```

The ceiling allows `PriceList[price]`. `reprice` holds `PriceList[price, set_price]`, since it sets a price, and grants its whole binding to the label module:

```una include="steps/09-narrow-wide/src/store/app.una#reprice" title="steps/09-narrow-wide/src/store/app.una"
--- Sets a new price, then prints the shelf label with it.
reprice(sku: Text, cents: Int) -> Unit
  uses @prices: PriceList[price, set_price]
  uses @console: Console[print]
=
  @prices.set_price(sku, cents)
  print_price_tag(sku) with @console = @console, @prices = @prices
```

```text include="steps/09-narrow-wide/expected/rendered.txt#L1"
[U3021] Error: the call of `print_price_tag` grants `PriceList[price, set_price]` to `vendor.labels`, whose ceiling in `ita.una` allows `PriceList[price]`
```

The label module asks only for `price`, but the binding it receives permits `set_price` too, so the call would grant more than the ceiling. This time a grant exists that keeps both: the callee declares only `PriceList[price]`, which the ceiling allows. The help under the message names it, as a description that `una fix` does not apply, and the next part writes it.

#### One operation: `@prices[price]`

Narrow the binding at the call, `with @prices = @prices[price]`: the label module's `@prices` is the caller's `@prices`, restricted to `price`.

```diff include="steps/09-narrow-wide..steps/10-narrowed:src/store/app.una" context="0" title="src/store/app.una"
--- a/src/store/app.una
+++ b/src/store/app.una
@@ -18 +18 @@
-  print_price_tag(sku) with @console = @console, @prices = @prices
+  print_price_tag(sku) with @console = @console, @prices = @prices[price]
```

```text include="steps/10-narrowed/expected/output.txt"
set LAMP-01 to 1592
[LAMP-01 | 1592 cents]
```

The call now grants `PriceList[price]`, which is within the ceiling, so the package checks and runs. `reprice` itself still holds both operations: only what it hands over is narrower.

#### Several operations, and calls outside a boundary

This step has no boundary. The price list has three operations, and `review` holds all of them. It hands each helper only the operations named at the call:

:::steps
```una include="steps/18-narrow-forms/src/pricing.una" title="steps/18-narrow-forms/src/pricing.una" verified="check, run"
module pricing

--- The store's price list: reading a price, setting one, and taking a product off the list.
capability PriceList
  op price(sku: Text) -> Int
  op set_price(sku: Text, cents: Int) -> Unit
  op remove(sku: Text) -> Unit

--- Prints the price of a SKU. It only reads.
show_price(sku: Text) -> Unit
  uses @prices: PriceList[price]
  uses @console: Console[print]
=
  const cents = @prices.price(sku)
  @console.print("{sku} costs {cents}")

--- Raises the price of a SKU by `cents`.
raise_price(sku: Text, cents: Int) -> Unit
  uses @prices: PriceList[price, set_price]
=
  const current = @prices.price(sku)
  @prices.set_price(sku, cents: current + cents)

--- A share of a price, from 0 to 100 percent.
kind Percent = Int in 0..100

--- A raise in cents: at least one cent, so a raise never lowers a price.
kind Increase = Int where it >= 1

--- One change of a price review: raise a SKU's price by `cents`, mark it down by `percent`, or
--- drop it from the list.
kind Change = Raise(sku: Text, cents: Increase) | MarkDown(sku: Text,
  percent: Percent
) | Drop(sku: Text)

--- Takes `percent` off a SKU, rounding the discount down, and gives back the new price. A dry run
--- sets no price.
mark_down(sku: Text, percent: Percent, dry_run: Bool) -> Int
  uses @prices: PriceList[price, set_price where not dry_run]
=
  const cents = @prices.price(sku)
  const sale = cents - cents * percent / 100
  if not dry_run
    @prices.set_price(sku, cents: sale)
  sale

--- Applies each change of a review in order. It holds every operation, and hands each helper
--- only the ones named at the call. A dry run changes nothing.
review(changes: List[Change], dry_run: Bool) -> Unit
  uses @prices: PriceList[price, set_price where not dry_run, remove where not dry_run]
  uses @console: Console[print]
=
  for change in changes
    when change
      is Raise(sku, cents) ->
        show_price(sku) with @prices = @prices[price]
        if not dry_run
          raise_price(sku, cents) with @prices = @prices[price, set_price]
      is MarkDown(sku, percent) ->
        const sale = mark_down(sku, percent, dry_run) with @prices = @prices[price, set_price]
        @console.print("{sku} goes to {sale}")
      is Drop(sku) ->
        if not dry_run
          @prices.remove(sku)

--- A price list where every product costs `each` cents, and that prints each change.
handler flat(each: Int) for PriceList
  uses @console: Console[print]
  op price(sku) = each
  op set_price(sku, cents) = @console.print("set {sku} to {cents}")
  op remove(sku) = @console.print("removed {sku}")

pub main() -> Unit
  uses @console: Console[print]
=
  const changes = [Raise(sku: "LAMP-01", cents: 100), MarkDown(sku: "DESK-02", percent: 10),
    Drop(sku: "RUG-07")
  ]
  @console.print("Dry run:")
  review(changes, dry_run: true) with @prices = flat(1990)
  @console.print("Review:")
  review(changes, dry_run: false) with @prices = flat(1990)
```

1. **`kind Change = Raise(…) | MarkDown(…) | Drop(…)`.** A review is a list of changes, applied in order, so two changes of one SKU both apply, the second to the price the first left. `review` walks the list with `for` ([chapter 10](/learn/collections/#s10-1)) and takes each change apart with `when` ([chapter 8](/learn/choices/#s8-2)). A raise is an `Increase`, at least one cent, so a raise can never lower a price. A markdown takes `percent` off, `cents * percent / 100` rounded down; that product of two unknowns is fine in the body, though the verifier could not prove a contract written with it.
2. **`show_price(sku) with @prices = @prices[price]`.** One operation in the brackets: `show_price` receives a binding that may only read.
3. **`if not dry_run`.** `review` may set a price only where `not dry_run` holds, and a binding narrowed from it keeps that condition. `raise_price` has no condition, so its call on the next line needs the guard.
4. **`raise_price(…) with @prices = @prices[price, set_price]`.** Several operations, separated by commas, as in the brackets of `uses`. `raise_price` never receives `remove`.
5. **`mark_down(…) with @prices = @prices[price, set_price]`.** No guard here: the condition of `mark_down`, `not dry_run`, implies the one the binding carries.
:::

`una run .` prints:

```text include="steps/18-narrow-forms/expected/output.txt"
Dry run:
LAMP-01 costs 1990
DESK-02 goes to 1791
Review:
LAMP-01 costs 1990
set LAMP-01 to 2090
set DESK-02 to 1791
DESK-02 goes to 1791
removed RUG-07
```

The list raises the lamp by 100 cents, marks the desk down by 10 percent and drops the rug. The dry run reads two prices and sets none. The review sets two prices and removes a product.

#### How a narrowed rebinding behaves

- **The caller must hold each operation.** The brackets may name only operations that `@y` permits. If `review` held only `PriceList[price]`, `@prices[set_price]` would be U3002: "`@prices` permits `price`, not `set_price`, so a narrowed rebinding of it cannot grant `set_price`".
- **The capability must declare it.** An operation that the capability does not declare, such as `@prices[refund]`, is U1001: "capability `PriceList` has no operation `refund`".
- **The callee gets only the bracketed operations.** A callee that needs another operation of the binding gets U3002 at the call, as for any binding with too few operations, as [Check yourself: narrowing](#check-yourself-narrowing) shows.
- **Names only.** The brackets hold names of operations and nothing else: no `where` and no condition, as [A condition inside the narrowing brackets](#a-condition-inside-the-narrowing-brackets-u0101) shows.
- **Conditions stay.** The narrowed binding runs as the caller's binding, and every condition that binding carries still applies, as the guard around `raise_price` shows.
- **Any call.** A narrowed rebinding is allowed at any call, not only at a boundary.

#### When to narrow outside a boundary

Outside a boundary, the callee's header already limits what it may use, so narrowing proves nothing more about the callee. It pins, at the call, what the callee receives. If a later edit widens the header of `show_price` to `PriceList[price, set_price]`, the call `with @prices = @prices[price]` fails with U3002, instead of quietly handing over the right to set prices. Narrow where a reader of the caller should see at a glance what each helper gets; pass the binding whole where the callee's header is enough.

### A boundary, a lock or neither

:::decide
**Which to use:**

| The code… | Use |
| --- | --- |
| Is yours, and its header is reviewed with it | Nothing more: the header and the verifier suffice |
| Is yours, and a header must not widen without a review of `ita.una` | A lock in `contracts` ([section 13.3](#s13-3)) |
| Comes from a supplier, copied into `src/` | `boundaries`, with the least ceiling it needs |
| Comes from a supplier, and you also want its public functions' headers fixed | Both: a boundary for the module, and locks for its functions |
| Receives a binding that permits more than it should get, at a boundary or where you want the call to show it | A narrowed rebinding at the call, `with @x = @y[ops]` |
:::

### Check yourself: a module below the boundary

The supplier adds a second module, `src/vendor/labels/fonts.una`, and the app calls it as it would call any module, by name:

```una include="steps/11-fonts/src/vendor/labels/fonts.una" title="steps/11-fonts/src/vendor/labels/fonts.una"
module vendor.labels.fonts

--- Prints a shelf label in large letters.
pub print_large(sku: Text) -> Unit
  uses @console: Console[print]
=
  @console.print("** {sku} **")
```

```una include="steps/11-fonts/src/store/app.una" title="steps/11-fonts/src/store/app.una"
module store.app

import vendor.labels (print_label)
import vendor.labels.fonts (print_large)

pub main() -> Unit
  uses @console: Console[print]
=
  print_label("LAMP-01", cents: 1990) with @console = @console
  print_large("LAMP-01")
```

`ita.una` is the one of [How to write `boundaries`](#how-to-write-boundaries), with the boundary `vendor.labels` only. Does the package check?

:::answer Show the answer
It does not:

```text include="steps/11-fonts/expected/rendered.txt#L1"
[U3020] Error: `print_large` is in the boundary `vendor.labels` and needs `@console: Console[print]`, which a call into it grants only with `with`
```

The boundary `vendor.labels` covers every module below it, so `vendor.labels.fonts` is in the boundary too, and a call into it grants its capabilities only with `with`. Write `print_large("LAMP-01") with @console = @console`, or let `una fix .` write the repair, `with @console = @console[print]`, which grants the same here.
:::

### Check yourself: narrowing

In the step of [Several operations, and calls outside a boundary](#several-operations-and-calls-outside-a-boundary), `review` narrows the binding it gives `show_price` to the other operation:

```diff include="steps/18-narrow-forms..steps/19-narrow-too-few:src/pricing.una" context="0" title="src/pricing.una"
--- a/src/pricing.una
+++ b/src/pricing.una
@@ -56 +56 @@
-        show_price(sku) with @prices = @prices[price]
+        show_price(sku) with @prices = @prices[set_price]
```

`review` holds `set_price`, so the brackets are allowed. Does the package check?

:::answer Show the answer
No:

```text include="steps/19-narrow-too-few/expected/diagnostics.txt"
error U3002 at src/pricing.una:56:9: `show_price` needs `@prices` to permit `price`, which it does not here
```

`show_price` reads a price, so its header needs `@prices` to permit `price`. The narrowed binding permits only `set_price`, so the call gives `show_price` too few operations, which is U3002 at the call. Narrow to what the callee's header lists: `@prices[price]`.
:::

## 13.3 Locking a contract: `contracts`

### What a locked contract is

When a store signs an agreement with a courier, each side keeps a copy. If someone later edits the agreement on one side, the copies disagree, and the change is noticed. A **locked contract** is such a copy for one function. The function's header says what it may do; `ita.una` keeps a copy of that, under `contracts`; and the checker fails when the header allows more than the copy.

### Why lock a header

A header is code, and an edit to the code can change it. Here is a sale function whose header and body both lost their condition in the same edit: the header no longer says "never on a dry run", and the body no longer checks `dry_run`.

```diff include="steps/12-locked..steps/13-unlocked:src/store/sale.una" context="1" title="src/store/sale.una"
--- a/src/store/sale.una
+++ b/src/store/sale.una
@@ -11,7 +11,6 @@
 pub apply_sale(sku: Text, cents: Int, percent: Percent, dry_run: Bool) -> Int
-  uses @prices: PriceList[set_price where not dry_run]
+  uses @prices: PriceList[set_price]
 =
   const sale = cents - cents * percent / 100
-  if not dry_run
-    @prices.set_price(sku, cents: sale)
+  @prices.set_price(sku, cents: sale)
   sale
```

This package has no `contracts` section yet: it is the situation a lock prevents. The body keeps its header, so the package checks clean. `una run .` prints:

```text include="steps/13-unlocked/expected/output.txt"
set DESK-02 to 19920
a dry run plans 19920
set LAMP-01 to 1791
the sale applied 1791
```

The first line is a price change during a dry run, which the doc comment still says cannot happen. The verifier proved that the body keeps its header, but the header itself changed, and no rule said it should not. A reviewer must notice that a line of the header disappeared, in a change that may touch many files.

Locking moves the decision out of the code. With the condition copied into `ita.una`, the header can lose it only if the manifest changes too, and a change to `ita.una` is easy to see, and easy to require a review for.

### How to write `contracts`

A lock is a function's name under `contracts`, with its `uses` clauses below it:

:::steps
```una include="steps/12-locked/ita.una" title="steps/12-locked/ita.una"
ita store
  version 0.1.0
  edition 0.5

-- What `store.sale.apply_sale` may do with the price list, and when.
contracts
  store.sale.apply_sale
    @prices: PriceList[set_price where not dry_run]

run
  entry store.app
  grants
    console
```

1. **`contracts`.** The section of locks, after `boundaries` when the package has both, and before `run`.
2. **`store.sale.apply_sale`.** One lock, indented under the section: the **qualified name** of a public function of the package, its module path, a dot, and its name.
3. **`@prices: PriceList[set_price where not dry_run]`.** Indented under the name, one line for each `uses` clause, written as the header writes it, without the word `uses`: the binding, its capability, and in brackets the operations the function may perform, each with its condition when it has one.
:::

#### Several bindings, and operations without a condition

A lock lists every binding the header has, and an operation may be listed with or without a condition. This step locks two functions:

```una include="steps/14-lock-forms/ita.una" title="steps/14-lock-forms/ita.una"
ita store
  version 0.1.0
  edition 0.5

-- Reading a price may only read the price list.
-- A sale may read prices, set them only outside a dry run, and record to the audit log.
contracts
  store.sale.apply_sale
    @prices: PriceList[price, set_price where not dry_run]
    @audit: Audit[record]
  store.sale.show_price
    @prices: PriceList[price]

run
  entry store.app
  grants
    console
```

- `show_price` may only read prices: its lock lists `price` with no condition.
- `apply_sale` has two bindings, so its lock has two lines. `price` has no condition, and `set_price` has one.

The module writes the same clauses in the headers:

```una include="steps/14-lock-forms/src/store/sale.una" title="steps/14-lock-forms/src/store/sale.una" verified="check"
module store.sale

--- The price list of the shop.
pub capability PriceList
  op price(sku: Text) -> Int
  op set_price(sku: Text, cents: Int) -> Unit

--- A discount in whole percent, from 0 to 100.
pub kind Percent = Int in 0..100

--- The log where every price change is recorded.
pub capability Audit
  op record(line: Text) -> Unit

--- The price of a SKU, in cents.
pub show_price(sku: Text) -> Int
  uses @prices: PriceList[price]
=
  @prices.price(sku)

--- Takes `percent` off the price of a SKU, and records the change. A dry run changes no price,
--- and records what the price would become.
pub apply_sale(sku: Text, percent: Percent, dry_run: Bool) -> Int
  uses @prices: PriceList[price, set_price where not dry_run]
  uses @audit: Audit[record]
=
  const cents = @prices.price(sku)
  const sale = cents - cents * percent / 100
  const change = if dry_run then "{sku}: would go from {cents} to {sale}" else "{sku}: {cents} to {sale}"
  if not dry_run
    @prices.set_price(sku, cents: sale)
  @audit.record(change)
  sale
```

```una include="steps/14-lock-forms/src/store/app.una" title="steps/14-lock-forms/src/store/app.una" verified="check, run"
module store.app

import store.sale (Audit, PriceList, apply_sale, show_price)

--- A price list where every SKU costs `each` cents, and that prints each change instead of storing it.
handler flat(each: Int) for PriceList
  uses @console: Console[print]
  op price(sku) = each
  op set_price(sku, cents) = @console.print("set {sku} to {cents}")

--- An audit log that prints each line.
handler printed() for Audit
  uses @console: Console[print]
  op record(line) = @console.print("audit: {line}")

pub main() -> Unit
  uses @console: Console[print]
=
  const shown = show_price("LAMP-01") with @prices = flat(1990)
  @console.print("LAMP-01 costs {shown}")
  const planned = apply_sale("LAMP-01", percent: 10,
    dry_run: true
  ) with @prices = flat(1990), @audit = printed()
  @console.print("a dry run plans {planned}")
```

```text include="steps/14-lock-forms/expected/output.txt"
LAMP-01 costs 1990
audit: LAMP-01: would go from 1990 to 1791
a dry run plans 1791
```

The dry run reads the price and sets none. Its audit line says what the price would become, "would go from 1990 to 1791", so the log never records a change that did not happen.

### A sale that cannot lose its dry run

Back to the sale of [Why lock a header](#why-lock-a-header), with its condition, its guard, and the lock of [How to write `contracts`](#how-to-write-contracts):

```una include="steps/12-locked/src/store/sale.una" title="steps/12-locked/src/store/sale.una" verified="check"
module store.sale

--- The price list of the shop.
pub capability PriceList
  op set_price(sku: Text, cents: Int) -> Unit

--- A discount in whole percent, from 0 to 100.
pub kind Percent = Int in 0..100

--- Takes `percent` off the price of a product. A dry run changes nothing, and says what it would do.
pub apply_sale(sku: Text, cents: Int, percent: Percent, dry_run: Bool) -> Int
  uses @prices: PriceList[set_price where not dry_run]
=
  const sale = cents - cents * percent / 100
  if not dry_run
    @prices.set_price(sku, cents: sale)
  sale
```

```una include="steps/12-locked/src/store/app.una" title="steps/12-locked/src/store/app.una" verified="check, run"
module store.app

import store.sale (PriceList, apply_sale)

--- A price list that prints each change instead of storing it.
handler printed() for PriceList
  uses @console: Console[print]
  op set_price(sku, cents) = @console.print("set {sku} to {cents}")

pub main() -> Unit
  uses @console: Console[print]
=
  const planned = apply_sale("DESK-02", cents: 24900, percent: 20,
    dry_run: true
  ) with @prices = printed()
  @console.print("a dry run plans {planned}")
  const applied = apply_sale("LAMP-01", cents: 1990, percent: 10,
    dry_run: false
  ) with @prices = printed()
  @console.print("the sale applied {applied}")
```

```text include="steps/12-locked/expected/output.txt"
a dry run plans 19920
set LAMP-01 to 1791
the sale applied 1791
```

The dry run of the desk plans its sale price and sets nothing. The real sale of the lamp sets its price. The handler `printed` prints each change instead of storing it, so you see when `set_price` runs.

### How a lock is checked

The body and the lock are checked separately. The verifier proves that the body keeps its header, as [section 13.1](#s13-1) showed. The lock adds one more check: that the header keeps the lock. The header must grant no more than its lock.

#### A header may grant less

A header may grant less than its lock, since that only narrows what the function may do: fewer operations, a stronger condition, or no binding of a capability that the lock names. A binding that the lock does not name at all, or an operation that it does not list, is U3023.

#### An operation the lock does not list (U3023)

Give `show_price` the right to set prices too:

```diff include="steps/14-lock-forms..steps/15-extra-op:src/store/sale.una" context="0" title="src/store/sale.una"
--- a/src/store/sale.una
+++ b/src/store/sale.una
@@ -17 +17 @@
-  uses @prices: PriceList[price]
+  uses @prices: PriceList[price, set_price]
```

```text include="steps/15-extra-op/expected/rendered.txt"
[U3023] Error: the header of `show_price` lets `@prices.set_price` run, which its lock in `ita.una` does not list
    ╭─[ ita.una:12:5 ]
    │
 12 │     @prices: PriceList[price]
    │     ────────────┬────────────
    │                 ╰────────────── the lock
    │
    ├─[ src/store/sale.una:17:34 ]
    │
 17 │   uses @prices: PriceList[price, set_price]
    │                                  ────┬────
    │                                      ╰────── the header of `show_price` lets `@prices.set_price` run, which its lock in `ita.una` does not list
    │
    │ Help: repair 1: list only the operations of the lock in the header's `@prices`
    │
    │ Note: run `una explain U3023` for an explanation
────╯
```

The first mark points at the lock in `ita.una`, and the second at the operation in the header that breaks it. The repair lists only the operations of the lock.

#### Weakening a locked header (U3023)

Now delete the condition from the header of `apply_sale`, and keep the guard:

```diff include="steps/12-locked..steps/16-weakened:src/store/sale.una" context="0" title="src/store/sale.una"
--- a/src/store/sale.una
+++ b/src/store/sale.una
@@ -12 +12 @@
-  uses @prices: PriceList[set_price where not dry_run]
+  uses @prices: PriceList[set_price]
```

```text include="steps/16-weakened/expected/rendered.txt#L1-L14,L18"
[U3023] Error: the header of `apply_sale` lets `@prices.set_price` run where `not dry_run` does not hold, which `ita.una` locks
    ╭─[ ita.una:8:5 ]
    │
  8 │     @prices: PriceList[set_price where not dry_run]
    │     ───────────────────────┬───────────────────────
    │                            ╰───────────────────────── lock
    │
    ├─[ src/store/sale.una:12:27 ]
    │
 12 │   uses @prices: PriceList[set_price]
    │                           ────┬────
    │                               ╰────── the header of `apply_sale` lets `@prices.set_price` run where `not dry_run` does not hold, which `ita.una` locks
    │
    │ Help: repair 1: restore the locked condition: write `set_price where not dry_run` in the header of `apply_sale`, or a condition that implies it; edit src/store/sale.una:12:36..12:36 to " where not dry_run"
    │ Note 2: counterexample: dry_run = true, percent = 4
```

The header now allows what the lock forbids, and the counterexample says when: `dry_run = true`, with any discount that `Percent` allows, here 4. The body would still behave, since its guard is still there, but the promise the header makes is weaker than the lock, and that is what U3023 reports. The repair writes the condition back, and `una fix .` applies it:

```text include="steps/16-weakened/expected/commands/fix.txt"
$ una fix --dry-run .
fixed src/store/sale.una:12:36 U3023 restore the locked condition: write `set_price where not dry_run` in the header of `apply_sale`, or a condition that implies it
```

The repair changes the module, never `ita.una`. To weaken the contract, someone must change `ita.una`, and that change is what a reviewer sees.

#### What a lock may say (U7008)

Each of these is U7008, at its line in `ita.una`: a name that is no public function of the package; a clause that does not parse, or lists no operation; one binding locked twice; a capability that the function's module does not see; an operation that the capability does not declare; and a condition that is not a `Bool` over the function's parameters. A handler is never locked: its operations are checked against its own header.

### When to lock a contract

:::decide
**Which to use:**

| You want… | Use |
| --- | --- |
| A function to keep what its body does, as its header says | Nothing more: the verifier already proves it |
| A header that cannot widen in a code change alone | A lock in `contracts` |
| To keep a supplier's module within what you grant it | A ceiling in `boundaries` ([section 13.2](#s13-2)) |
| The same rule on every call of a function | Its header; a lock only guards the header |
:::

Lock the functions whose authority matters to the business: the ones that change prices, send money or delete records.

### Check yourself: a narrower header

The header of `apply_sale` now asks for a stronger condition than its lock, and the guard matches it. The app adds a sale of 0 percent:

```diff include="steps/12-locked..steps/17-narrower:src/store/sale.una" context="0" title="src/store/sale.una"
--- a/src/store/sale.una
+++ b/src/store/sale.una
@@ -12 +12 @@
-  uses @prices: PriceList[set_price where not dry_run]
+  uses @prices: PriceList[set_price where not dry_run and percent > 0]
@@ -15 +15 @@
-  if not dry_run
+  if not dry_run and percent > 0
```

```una include="steps/17-narrower/src/store/app.una#main" title="steps/17-narrower/src/store/app.una"
pub main() -> Unit
  uses @console: Console[print]
=
  const planned = apply_sale("DESK-02", cents: 24900, percent: 20,
    dry_run: true
  ) with @prices = printed()
  @console.print("a dry run plans {planned}")
  const applied = apply_sale("LAMP-01", cents: 1990, percent: 10,
    dry_run: false
  ) with @prices = printed()
  @console.print("the sale applied {applied}")
  const kept = apply_sale("RUG-07", cents: 4500, percent: 0,
    dry_run: false
  ) with @prices = printed()
  @console.print("a sale of 0 percent keeps {kept}")
```

Does the package check against the same lock? If it does, what does `una run .` print?

:::answer Show the answer
It checks: the header's condition, `not dry_run and percent > 0`, implies the lock's, `not dry_run`, so the header grants less than the lock allows. `una run .` prints:

```text include="steps/17-narrower/expected/output.txt"
a dry run plans 19920
set LAMP-01 to 1791
the sale applied 1791
a sale of 0 percent keeps 4500
```

A sale of 0 percent changes nothing, so the guard skips `set_price`, and no `set` line is printed for the rug.
:::

## 13.4 Day-to-day: a price sale

### What the sale must do

Twice a year the store runs a sale: a percentage off every product on a list. Before the prices change, the staff want a rehearsal: a **dry run** that prints each old and new price, and the total taken off, and changes nothing. Then the sale runs for real: it sets each new price in the price list, and prints a shelf tag for each product.

Three rules must hold, and each one gets a rule of this chapter:

- A dry run never sets a price: a condition on `set_price`.
- No edit of the code alone can drop that rule: a lock in `ita.una`.
- The tag printer's module, which the store copied from the printer's maker, receives nothing but the console: a boundary.

The package has three modules: `vendor.tags`, the tag printer's code; `store.sale`, the sale itself; and `store.app`, which runs it.

### The manifest: a lock and a boundary

```una include="day-to-day/ita.una" title="day-to-day/ita.una"
ita store
  version 0.1.0
  edition 0.5

-- Code from the maker of the tag printer: the most the store may ever grant it.
boundaries
  vendor.tags
    may Console[print]

-- What the sale may do with the price list, and when.
contracts
  store.sale.apply_sale
    @prices: PriceList[set_price where not dry_run]
  store.sale.run_sale
    @prices: PriceList[set_price where not dry_run]
    @console: Console[print]

run
  entry store.app
  grants
    console
```

- `boundaries` gives `vendor.tags` the ceiling `Console[print]`.
- `contracts` locks the two functions that may set prices, `apply_sale` and `run_sale`, with the condition `not dry_run`. `run_sale` also prints, so its lock lists `@console` too: every binding of a locked header must be in its lock.

### The tag printer, a vendored module

```una include="day-to-day/src/vendor/tags.una" title="day-to-day/src/vendor/tags.una" verified="check"
module vendor.tags

--- Prints a price tag for a shelf. This module comes from the maker of the tag printer, and
--- `ita.una` lists it as a boundary.
pub print_tag(name: Text, cents: Int) -> Unit
  uses @console: Console[print]
=
  @console.print("  tag: [{name} | {cents} cents]")
```

The module is ordinary Una, and knows nothing of the boundary: its header asks for the console, as any public function that prints does. The boundary is the store's decision, in the store's `ita.una`.

### The price of one item

`store.sale` starts with its kinds and its capability:

```una include="day-to-day/src/store/sale.una#Percent..sale_price" title="day-to-day/src/store/sale.una" caption="the kinds, the capability and the price rule"
--- A discount in whole percent, from 0 to 100.
pub kind Percent = Int in 0..100

--- A product in the sale: its SKU, its name, and its price before the sale, in cents.
pub kind Item
  sku: Text
  name: Text
  cents: Nat

--- The store's price list, where the tills read each price.
pub capability PriceList
  op set_price(sku: Text, cents: Int) -> Unit

--- The price `cents` with `percent` taken off. The discount is rounded down to whole cents, so
--- the sale price is never above the price.
pub sale_price(cents: Nat, percent: Percent) -> Int
  ensures result <= cents
=
  cents - cents * percent / 100
```

- `Percent` is a refined kind ([chapter 5](/learn/contracts/#s5-3)): a sale takes 0 to 100 percent off, never more, so no price can go below zero.
- `Item` is a record of a product in the sale. Its price, `cents`, is a `Nat`, so it is never negative.
- `PriceList` is the store's price list, with one operation, `set_price`.
- `sale_price` is pure: it takes the discount off with whole numbers. `cents * percent / 100` divides by 100 and drops the remainder, so a discount that is not a whole number of cents is rounded down. Its `ensures result <= cents` is proven: the verifier knows that the product of a price and a percent, both at least 0, is at least 0, so the sale never raises a price. That the result is at least 0 is true as well, since `percent` is at most 100, but the verifier does not prove it: it would need to compare that product with `100 * cents`, and it knows only the sign of a product of two values ([section 5.4](/learn/contracts/#s5-4)).

`apply_sale` prices one item:

```una include="day-to-day/src/store/sale.una#apply_sale" title="day-to-day/src/store/sale.una" verified="check"
--- Takes `percent` off the price of one item, and gives back its sale price. A dry run changes
--- no price.
pub apply_sale(item: Item, percent: Percent, dry_run: Bool) -> Int
  uses @prices: PriceList[set_price where not dry_run]
=
  const sale = sale_price(item.cents, percent)
  if not dry_run
    @prices.set_price(item.sku, cents: sale)
  sale
```

Its header allows `set_price` only where `not dry_run` holds, and its body guards the operation with the same test. It gives back the sale price in both cases, so a dry run can report what it would set.

### Running the sale over every item

```una include="day-to-day/src/store/sale.una#planned_line..run_sale" title="day-to-day/src/store/sale.una" caption="the line of a dry run, and the whole sale"
--- The line a dry run prints for one item.
pub planned_line(item: Item,
  sale: Int
) -> Text = "  {item.sku} would go from {item.cents} to {sale}"

--- Runs the sale over every item, and gives back the cents taken off in all. A dry run prints
--- what it would do, and changes no price; a real run sets each price and prints its tag.
pub run_sale(items: List[Item], percent: Percent, dry_run: Bool) -> Int
  uses @prices: PriceList[set_price where not dry_run]
  uses @console: Console[print]
=
  var saved = 0
  for item in items
    const sale = apply_sale(item, percent, dry_run)
    saved = saved + item.cents - sale
    if dry_run
      @console.print(planned_line(item, sale))
    else
      print_tag(item.name, cents: sale) with @console = @console
  saved
```

`run_sale` walks the list with `for`, and keeps the total taken off in `saved`, a name made with `var`, so that it can change ([chapter 9](/learn/loops/#s9-2)). Two calls in its loop are checked by this chapter's rules:

- **`apply_sale(item, percent, dry_run)`.** A call of a function with a condition. `apply_sale` may set a price where `not dry_run` holds of the `dry_run` it receives, which is `run_sale`'s own, so the condition of `run_sale` covers the call.
- **`print_tag(item.name, cents: sale) with @console = @console`.** A call into the boundary: it grants the console by hand, and the console is within the ceiling. It sits in the `else` branch, so a dry run prints a planned line instead of a tag.

### The app: a dry run, then the sale

```una include="day-to-day/src/store/app.una" title="day-to-day/src/store/app.una" verified="check, run"
module store.app

import store.sale (Item, Percent, PriceList, run_sale)

--- A price list that prints each change instead of storing it.
handler printed() for PriceList
  uses @console: Console[print]
  op set_price(sku, cents) = @console.print("  set {sku} to {cents}")

--- The products of the spring sale.
spring_items() -> List[Item]
=
  const lamp = Item(sku: "LAMP-01", name: "Desk lamp", cents: 1990)
  const desk = Item(sku: "DESK-02", name: "Oak desk", cents: 24900)
  const rug = Item(sku: "RUG-07", name: "Wool rug", cents: 4500)
  [lamp, desk, rug]

--- Rehearses the spring sale, then runs it.
pub main() -> Unit
  uses @console: Console[print]
=
  const items = spring_items()
  const percent: Percent = 20
  @console.print("Dry run: {percent} percent off")
  const planned = run_sale(items, percent, dry_run: true) with @prices = printed()
  @console.print("The dry run plans {planned} cents off")
  @console.print("Sale: {percent} percent off")
  const saved = run_sale(items, percent, dry_run: false) with @prices = printed()
  @console.print("The sale took {saved} cents off")
```

The handler `printed` stands in for the price list: it prints each change instead of storing it, so the output shows exactly when `set_price` runs. `main` names the discount once, `percent`, a `Percent`, and calls `run_sale` twice on the same items with it: first with `dry_run: true`, then with `dry_run: false`, so the rehearsal and the sale cannot differ by a typed number.

### Running it

In the `day-to-day` directory:

```sh
una check .
una run .
```

```text include="day-to-day/expected/output.txt"
Dry run: 20 percent off
  LAMP-01 would go from 1990 to 1592
  DESK-02 would go from 24900 to 19920
  RUG-07 would go from 4500 to 3600
The dry run plans 6278 cents off
Sale: 20 percent off
  set LAMP-01 to 1592
  tag: [Desk lamp | 1592 cents]
  set DESK-02 to 19920
  tag: [Oak desk | 19920 cents]
  set RUG-07 to 3600
  tag: [Wool rug | 3600 cents]
The sale took 6278 cents off
```

The dry run prints three planned lines and no `set` line: `set_price` never ran. The sale prints a `set` line from the price list and a tag from the vendored module for each item. Both runs take off the same total, 6278 cents.

### The whole program

The sale module, with its tests, in one piece:

```una include="day-to-day/src/store/sale.una" title="day-to-day/src/store/sale.una" caption="the whole sale module" verified="check, test"
module store.sale

import vendor.tags (print_tag)

--- A discount in whole percent, from 0 to 100.
pub kind Percent = Int in 0..100

--- A product in the sale: its SKU, its name, and its price before the sale, in cents.
pub kind Item
  sku: Text
  name: Text
  cents: Nat

--- The store's price list, where the tills read each price.
pub capability PriceList
  op set_price(sku: Text, cents: Int) -> Unit

--- The price `cents` with `percent` taken off. The discount is rounded down to whole cents, so
--- the sale price is never above the price.
pub sale_price(cents: Nat, percent: Percent) -> Int
  ensures result <= cents
=
  cents - cents * percent / 100

--- Takes `percent` off the price of one item, and gives back its sale price. A dry run changes
--- no price.
pub apply_sale(item: Item, percent: Percent, dry_run: Bool) -> Int
  uses @prices: PriceList[set_price where not dry_run]
=
  const sale = sale_price(item.cents, percent)
  if not dry_run
    @prices.set_price(item.sku, cents: sale)
  sale

--- The line a dry run prints for one item.
pub planned_line(item: Item,
  sale: Int
) -> Text = "  {item.sku} would go from {item.cents} to {sale}"

--- Runs the sale over every item, and gives back the cents taken off in all. A dry run prints
--- what it would do, and changes no price; a real run sets each price and prints its tag.
pub run_sale(items: List[Item], percent: Percent, dry_run: Bool) -> Int
  uses @prices: PriceList[set_price where not dry_run]
  uses @console: Console[print]
=
  var saved = 0
  for item in items
    const sale = apply_sale(item, percent, dry_run)
    saved = saved + item.cents - sale
    if dry_run
      @console.print(planned_line(item, sale))
    else
      print_tag(item.name, cents: sale) with @console = @console
  saved

--- A price list that keeps nothing, for the tests.
handler ignored() for PriceList
  op set_price(sku, cents) = unit

test "20 percent off a desk lamp"
  do sale_price(1990, percent: 20)
  expect result == 1592

test "0 percent off keeps the price"
  do sale_price(4500, percent: 0)
  expect result == 4500

test "100 percent off gives the item away"
  do sale_price(4500, percent: 100)
  expect result == 0

test "a discount that is not whole cents is rounded down"
  do sale_price(999, percent: 15)
  expect result == 850

test "a dry run gives the sale price"
  given @prices = ignored()
  do apply_sale(Item(sku: "LAMP-01", name: "Desk lamp", cents: 1990), percent: 20, dry_run: true)
  expect result == 1592

test "a real run gives the same sale price"
  given @prices = ignored()
  do apply_sale(Item(sku: "LAMP-01", name: "Desk lamp", cents: 1990), percent: 20, dry_run: false)
  expect result == 1592

test "the line of a dry run names the old and the new price"
  do planned_line(Item(sku: "RUG-07", name: "Wool rug", cents: 4500), sale: 3600)
  expect result == "  RUG-07 would go from 4500 to 3600"
```

## 13.5 Testing it

### The price rule, at its edges

`sale_price` is pure, so its tests are the simple ones of [chapter 1](/learn/hello/#s1-7): a call and its result. They cover an ordinary discount, the two ends of `Percent`, and a discount that is not a whole number of cents:

```una include="day-to-day/src/store/sale.una#L60-L74" title="day-to-day/src/store/sale.una" caption="the price rule"
test "20 percent off a desk lamp"
  do sale_price(1990, percent: 20)
  expect result == 1592

test "0 percent off keeps the price"
  do sale_price(4500, percent: 0)
  expect result == 4500

test "100 percent off gives the item away"
  do sale_price(4500, percent: 100)
  expect result == 0

test "a discount that is not whole cents is rounded down"
  do sale_price(999, percent: 15)
  expect result == 850
```

### The dry run, with a stand-in price list

`apply_sale` uses the price list, so a test of it needs a price list to call. `given @prices = ignored()` installs the handler `ignored`, which keeps nothing, for one test, as in [chapter 12](/learn/capabilities/#s12-6). Both tests check the price that comes back, in a dry run and in a real one:

```una include="day-to-day/src/store/sale.una#L76-L84" title="day-to-day/src/store/sale.una" caption="a dry run and a real run"
test "a dry run gives the sale price"
  given @prices = ignored()
  do apply_sale(Item(sku: "LAMP-01", name: "Desk lamp", cents: 1990), percent: 20, dry_run: true)
  expect result == 1592

test "a real run gives the same sale price"
  given @prices = ignored()
  do apply_sale(Item(sku: "LAMP-01", name: "Desk lamp", cents: 1990), percent: 20, dry_run: false)
  expect result == 1592
```

The tests pin down the price itself, which no condition states: a dry run must report the same price that the real run sets.

### What must not happen: proved, not tested

That a dry run sets no price is not a test's job here. The condition on `set_price` puts the rule in the header, and the verifier proves it on every path, for every item and every percent, before any test runs. If the guard goes, `una check .` reports U5001, as [Setting a price without the guard](#setting-a-price-without-the-guard-u5001) shows, and `una test .` fails with it. A test can also check which operations a call performed, a tool of [section 14.3](/learn/testing/#s14-3).

### What the tests leave out: `run_sale` and the tags

`run_sale` prints, and its tests would need a stand-in for the console too ([chapter 14](/learn/testing/#s14-3)). A test outside the boundary also cannot call `print_tag`: a test's `do` line takes no `with`, so it can call into a boundary only a function with no `uses`. The text that a dry run prints for each item is the pure `planned_line`, which has its own test:

```una include="day-to-day/src/store/sale.una#L86-L88" title="day-to-day/src/store/sale.una" caption="the line of a dry run"
test "the line of a dry run names the old and the new price"
  do planned_line(Item(sku: "RUG-07", name: "Wool rug", cents: 4500), sale: 3600)
  expect result == "  RUG-07 would go from 4500 to 3600"
```

### Running the tests

```text include="day-to-day/expected/commands/test.txt#L2-L10"
test store.sale "20 percent off a desk lamp" ... ok
test store.sale "0 percent off keeps the price" ... ok
test store.sale "100 percent off gives the item away" ... ok
test store.sale "a discount that is not whole cents is rounded down" ... ok
test store.sale "a dry run gives the sale price" ... ok
test store.sale "a real run gives the same sale price" ... ok
test store.sale "the line of a dry run names the old and the new price" ... ok

7 tests: 7 passed, 0 failed
```

## 13.6 Common mistakes

Each mistake is a small change to a package of this chapter, followed by what `una check .` reports.

### Setting a price without the guard (U5001)

:::mistake
Drop the guard of `apply_sale` in the day-to-day program, and set the price on every call:

```diff include="day-to-day..mistakes/1:src/store/sale.una" context="1" title="src/store/sale.una"
--- a/src/store/sale.una
+++ b/src/store/sale.una
@@ -30,4 +30,3 @@
   const sale = sale_price(item.cents, percent)
-  if not dry_run
-    @prices.set_price(item.sku, cents: sale)
+  @prices.set_price(item.sku, cents: sale)
   sale
```

```text include="mistakes/1/expected/rendered.txt#L1-L12,L18"
[U5001] Error: `@prices.set_price` may run where `not dry_run` is not proven
    ╭─[ src/store/sale.una:31:3 ]
    │
 28 │   uses @prices: PriceList[set_price where not dry_run]
    │                                           ─────┬─────
    │                                                ╰─────── condition
    │
 31 │   @prices.set_price(item.sku, cents: sale)
    │   ────────────────────┬───────────────────
    │                       ╰───────────────────── `@prices.set_price` may run where `not dry_run` is not proven
    │
    │ Help 1: repair 1: guard the operation with `if not dry_run`
    │ Note 2: counterexample: dry_run = true, item = Item#0, item.cents = 0, item.sku = Text#0, percent = 0, sale = 0
```

*Why:* the header allows `set_price` only where `not dry_run` holds, and nothing in the body makes it hold before the operation. The counterexample has `dry_run = true`; the other values it lists, such as `Item#0`, are placeholders that any item fills. The marks show the condition in the header and the operation that may break it.

*Fix:* the first repair, a guard: `if not dry_run` around the operation, as the program has it. See [U5001](/docs/errors/U5001/).
:::

### Calling into a boundary by name (U3020)

:::mistake
Call the tag printer as you would call any function, without `with`:

```diff include="day-to-day..mistakes/2:src/store/sale.una" context="1" title="src/store/sale.una"
--- a/src/store/sale.una
+++ b/src/store/sale.una
@@ -52,3 +52,3 @@
     else
-      print_tag(item.name, cents: sale) with @console = @console
+      print_tag(item.name, cents: sale)
   saved
```

```text include="mistakes/2/expected/rendered.txt"
[U3020] Error: `print_tag` is in the boundary `vendor.tags` and needs `@console: Console[print]`, which a call into it grants only with `with`
    ╭─[ src/store/sale.una:53:7 ]
    │
 53 │       print_tag(item.name, cents: sale)
    │       ────────────────┬────────────────
    │                       ╰────────────────── `print_tag` is in the boundary `vendor.tags` and needs `@console: Console[print]`, which a call into it grants only with `with`
    │
    ├─[ src/vendor/tags.una:6:3 ]
    │
  6 │   uses @console: Console[print]
    │   ──────────────┬──────────────
    │                 ╰──────────────── the boundary's requirement
    │
    │ Help: repair 1: grant `with @console = @console[print]`, narrowed to the operations the callee declares, which lie within the ceiling of `vendor.tags`; edit src/store/sale.una:53:40..53:40 to " with @console = @console[print]"
    │
    │ Note: run `una explain U3020` for an explanation
────╯
1 of 1 diagnostics have an edit that `una fix` applies (`una fix --dry-run` lists them)
```

*Why:* `run_sale` holds `@console`, and outside a boundary the call would take it by name. A call into a boundary takes nothing by name, so that every grant to the module is written at the call. The first mark is the call, and the second the requirement inside the boundary that it leaves unmet.

*Fix:* grant it with `with`, as the line of `print_tag` in the day-to-day program does: `with @console = @console`. `una fix .` applies the repair instead, `with @console = @console[print]`, which grants the same, since `run_sale` holds only `print`. See [U3020](/docs/errors/U3020/).
:::

### Dropping the condition from a locked header (U3023, U5001)

:::mistake
Delete the condition from the header of `apply_sale`, and keep its guard:

```diff include="day-to-day..mistakes/3:src/store/sale.una" context="1" title="src/store/sale.una"
--- a/src/store/sale.una
+++ b/src/store/sale.una
@@ -27,3 +27,3 @@
 pub apply_sale(item: Item, percent: Percent, dry_run: Bool) -> Int
-  uses @prices: PriceList[set_price where not dry_run]
+  uses @prices: PriceList[set_price]
 =
```

```text include="mistakes/3/expected/rendered.txt#L1,L14,L18,L22,L29,L33,L39"
[U3023] Error: the header of `apply_sale` lets `@prices.set_price` run where `not dry_run` does not hold, which `ita.una` locks
    │ Help: repair 1: restore the locked condition: write `set_price where not dry_run` in the header of `apply_sale`, or a condition that implies it; edit src/store/sale.una:28:36..28:36 to " where not dry_run"
    │ Note 2: counterexample: dry_run = true, percent = 4
[U5001] Error: `@prices.set_price` may run where `not dry_run` is not proven
 48 │     const sale = apply_sale(item, percent, dry_run)
    │ Help 1: repair 1: write the condition in the `uses` of `apply_sale`, as `set_price where ...`: `not dry_run` with each parameter of this function replaced by the parameter of `apply_sale` it is passed as; `apply_sale` then proves it where it runs `set_price`
    │ Note 2: counterexample: dry_run = true, items = List#0, items.len = 1, percent = 0, saved = 0
```

*Why:* two rules see the change. The header no longer keeps its lock in `ita.una`, which is U3023 at the header. And `run_sale`, whose condition still says `not dry_run`, calls a function whose header may now set a price on every call, which is U5001 at the call: the verifier reads the callee's header, not its guard.

*Fix:* write the condition back, as the U3023 repair says; `una fix .` makes that edit, and both diagnostics go away. See [U3023](/docs/errors/U3023/).
:::

### A lock without its module (U7008)

:::mistake
Name the locked function by its short name:

```diff include="day-to-day..mistakes/4:ita.una" context="1" title="ita.una"
--- a/ita.una
+++ b/ita.una
@@ -11,3 +11,3 @@
 contracts
-  store.sale.apply_sale
+  apply_sale
     @prices: PriceList[set_price where not dry_run]
```

```text include="mistakes/4/expected/rendered.txt"
[U7008] Error: `contracts` locks `apply_sale`, which is not a public function of this package
    ╭─[ ita.una:12:3 ]
    │
 12 │   apply_sale
    │   ─────┬────
    │        ╰────── `contracts` locks `apply_sale`, which is not a public function of this package
    │
    │ Note: run `una explain U7008` for an explanation
────╯
```

*Why:* a lock under `contracts` names a public function by its qualified name: its module path, a dot, and its name. `apply_sale` alone names no function that una can find, so the lock guards nothing, and una refuses it rather than ignore it. The message calls the section `[contracts]`, its name in `una.toml`.

*Fix:* write `store.sale.apply_sale`. See [U7008](/docs/errors/U7008/).
:::

### A condition inside the narrowing brackets (U0101)

:::mistake
In the step of [Several operations, and calls outside a boundary](#several-operations-and-calls-outside-a-boundary), restate the caller's condition when you narrow the binding for `mark_down`:

```diff include="steps/18-narrow-forms..mistakes/5:src/pricing.una" context="0" title="src/pricing.una"
--- a/src/pricing.una
+++ b/src/pricing.una
@@ -60 +60 @@
-        const sale = mark_down(sku, percent, dry_run) with @prices = @prices[price, set_price]
+        const sale = mark_down(sku, percent, dry_run) with @prices = @prices[price, set_price where not dry_run]
```

```text include="mistakes/5/expected/rendered.txt"
[U0101] Error: unexpected keyword `where`, expected `,` or `]`
    ╭─[ src/pricing.una:60:95 ]
    │
 60 │         const sale = mark_down(sku, percent, dry_run) with @prices = @prices[price, set_price where not dry_run]
    │                                                                                               ──┬──
    │                                                                                                 ╰──── unexpected keyword `where`, expected `,` or `]`
    │
    │ Note: run `una explain U0101` for an explanation
────╯
```

*Why:* the brackets of a narrowed rebinding take names of operations only. `where` belongs in the brackets of `uses`, in a header, so here it is a syntax error, and the mark points at it. There is nothing to restate: the narrowed binding runs as the caller's, and keeps every condition that the caller's binding carries.

*Fix:* write the names alone, `@prices[price, set_price]`. See [U0101](/docs/errors/U0101/).
:::

## 13.7 Exercises

The exercises come with the chapter's download, `13-authority.tar.gz`. Each starts from `exercises/N/start`: the day-to-day program with a new function and its tests added. `una check .` reports a problem there, so `una test .` fails until the exercise is done.

### Exercise 1: a clearance that keeps its dry run

::::exercise
At the end of a season, the store halves the price of some products. A product of 1000 cents or less, `cheap_up_to`, is cheap already, and keeps its price. The start package adds the constant and `clearance`, whose header allows `set_price` only where `not dry_run and item.cents > cheap_up_to` holds, and three tests. A condition reads a module constant as a contract does, so the limit is written once:

```una include="exercises/1/start/src/store/sale.una#L90-L116" title="exercises/1/start/src/store/sale.una"
--- The highest price, in cents, that a clearance leaves alone: such an item is cheap already.
const cheap_up_to: Int = 1000

--- Halves the price of an item at the end of a season, and gives back its new price. An item of
--- `cheap_up_to` cents or less is cheap already, and keeps its price. A dry run changes no price. Exercise 1:
--- make the body keep its header.
pub clearance(item: Item, dry_run: Bool) -> Int
  uses @prices: PriceList[set_price where not dry_run and item.cents > cheap_up_to]
=
  const half = item.cents / 2
  @prices.set_price(item.sku, cents: half)
  half

test "a dry run of a clearance gives the new price"
  given @prices = ignored()
  do clearance(Item(sku: "RUG-07", name: "Wool rug", cents: 4500), dry_run: true)
  expect result == 2250

test "a clearance halves the price"
  given @prices = ignored()
  do clearance(Item(sku: "RUG-07", name: "Wool rug", cents: 4500), dry_run: false)
  expect result == 2250

test "a cheap item keeps its price"
  given @prices = ignored()
  do clearance(Item(sku: "SOAP-03", name: "Hand soap", cents: 800), dry_run: false)
  expect result == 800
```

`una check .` reports:

```text include="exercises/1/start/expected/diagnostics.txt"
error U5001 at src/store/sale.una:100:3: `@prices.set_price` may run where `not dry_run and item.cents > cheap_up_to` is not proven
  counterexample: dry_run = true, half = 500, item = "Item#0", item.cents = 1001, item.sku = "Text#0"
```

Change the body of `clearance` so that it keeps its header, and the three tests pass.

:::hint
*Hint:* the diagnostic's first repair guards the operation, but the result must change too: a cheap item gives back its own price. Let one `if` choose the price, and a second guard the operation inside the branch that halves it. The verifier proves the condition from both.
:::

Check your answer with `una test .`.

:::answer Answer (*check, run, test*; `exercises/1/answer`).
Keep a cheap item's price, and guard the operation in the branch that halves it:

```diff include="exercises/1/start..exercises/1/answer:src/store/sale.una" context="1" title="src/store/sale.una"
--- a/src/store/sale.una
+++ b/src/store/sale.una
@@ -93,4 +93,3 @@
 --- Halves the price of an item at the end of a season, and gives back its new price. An item of
---- `cheap_up_to` cents or less is cheap already, and keeps its price. A dry run changes no price. Exercise 1:
---- make the body keep its header.
+--- `cheap_up_to` cents or less is cheap already, and keeps its price. A dry run changes no price.
 pub clearance(item: Item, dry_run: Bool) -> Int
@@ -98,5 +97,9 @@
 =
-  const half = item.cents / 2
-  @prices.set_price(item.sku, cents: half)
-  half
+  if item.cents <= cheap_up_to
+    item.cents
+  else
+    const half = item.cents / 2
+    if not dry_run
+      @prices.set_price(item.sku, cents: half)
+    half
 
```

Inside the `else`, `item.cents > cheap_up_to` holds, and inside the guard `not dry_run` holds, so both parts of the condition are proven where `set_price` runs.
:::
::::

### Exercise 2: honor a lock

::::exercise
The start package adds `end_sale`, which puts an item's old price back and gives back that price, and a lock for it in `ita.una`:

```una include="exercises/2/start/ita.una" title="exercises/2/start/ita.una"
ita store
  version 0.1.0
  edition 0.5

-- Code from the maker of the tag printer: the most the store may ever grant it.
boundaries
  vendor.tags
    may Console[print]

-- What the sale may do with the price list, and when.
contracts
  store.sale.apply_sale
    @prices: PriceList[set_price where not dry_run]
  store.sale.end_sale
    @prices: PriceList[set_price where not dry_run]
  store.sale.run_sale
    @prices: PriceList[set_price where not dry_run]
    @console: Console[print]

run
  entry store.app
  grants
    console
```

```una include="exercises/2/start/src/store/sale.una#L90-L106" title="exercises/2/start/src/store/sale.una"
--- Puts back the price an item had before the sale, and gives back that price. A dry run changes
--- no price. Exercise 2: honor the lock in `ita.una`.
pub end_sale(item: Item, dry_run: Bool) -> Int
  uses @prices: PriceList[set_price]
=
  @prices.set_price(item.sku, cents: item.cents)
  item.cents

test "a dry run of the end of a sale gives the old price"
  given @prices = ignored()
  do end_sale(Item(sku: "RUG-07", name: "Wool rug", cents: 4500), dry_run: true)
  expect result == 4500

test "the end of a sale gives the old price back"
  given @prices = ignored()
  do end_sale(Item(sku: "RUG-07", name: "Wool rug", cents: 4500), dry_run: false)
  expect result == 4500
```

`una check .` reports that the header lets `set_price` run when `dry_run` is true:

```text include="exercises/2/start/expected/diagnostics.txt"
error U3023 at src/store/sale.una:93:27: the header of `end_sale` lets `@prices.set_price` run where `not dry_run` does not hold, which `ita.una` locks
  counterexample: dry_run = true
```

Change `end_sale` so that a dry run sets no price, and its header keeps the lock. Do not change `ita.una`.

:::hint
*Hint:* copy the condition from the lock into the header. The verifier then asks for the guard that makes the header true:

```text include="exercises/2/header-only/expected/rendered.txt#L1,L12"
[U5001] Error: `@prices.set_price` may run where `not dry_run` is not proven
    │ Help 1: repair 1: guard the operation with `if not dry_run`
```
:::

Check your answer with `una test .`. Both tests must pass, which needs `una check .` to report nothing: the verifier then proves that a dry run sets no price.

:::answer Answer (*check, run, test*; `exercises/2/answer`).
Write the locked condition in the header, and guard the operation to match it:

```diff include="exercises/2/start..exercises/2/answer:src/store/sale.una" context="1" title="src/store/sale.una"
--- a/src/store/sale.una
+++ b/src/store/sale.una
@@ -90,7 +90,8 @@
 --- Puts back the price an item had before the sale, and gives back that price. A dry run changes
---- no price. Exercise 2: honor the lock in `ita.una`.
+--- no price.
 pub end_sale(item: Item, dry_run: Bool) -> Int
-  uses @prices: PriceList[set_price]
+  uses @prices: PriceList[set_price where not dry_run]
 =
-  @prices.set_price(item.sku, cents: item.cents)
+  if not dry_run
+    @prices.set_price(item.sku, cents: item.cents)
   item.cents
```

The header now keeps the lock, and the body keeps the header: two separate proofs, as in [How a lock is checked](#how-a-lock-is-checked).
:::
::::

### Exercise 3: end the sale for every item

::::exercise
The start package adds `put_back`, which sets one item back to its old price, and `end_all`, which calls it for every item and adds up the prices it restores. `end_all` promises that a dry run sets no price, but its loop calls `put_back` on every turn:

```una include="exercises/3/start/src/store/sale.una#L90-L120" title="exercises/3/start/src/store/sale.una"
--- Sets one item back to its price before the sale.
pub put_back(item: Item) -> Unit
  uses @prices: PriceList[set_price]
=
  @prices.set_price(item.sku, cents: item.cents)

--- Ends the sale for every item, and gives back the total of the prices it puts back, in cents. A
--- dry run puts none back, and gives the total it would restore. Exercise 3: make the
--- dry run set no price.
pub end_all(items: List[Item], dry_run: Bool) -> Int
  uses @prices: PriceList[set_price where not dry_run]
=
  var restored = 0
  for item in items
    put_back(item)
    restored = restored + item.cents
  restored

test "a dry run gives the total it would restore"
  given @prices = ignored()
  do end_all([Item(sku: "RUG-07", name: "Wool rug", cents: 4500),
      Item(sku: "LAMP-01", name: "Desk lamp", cents: 1990)
    ], dry_run: true)
  expect result == 6_490

test "the end of the sale restores every price"
  given @prices = ignored()
  do end_all([Item(sku: "RUG-07", name: "Wool rug", cents: 4500),
      Item(sku: "LAMP-01", name: "Desk lamp", cents: 1990)
    ], dry_run: false)
  expect result == 6_490
```

`una check .` reports:

```text include="exercises/3/start/expected/diagnostics.txt"
error U5001 at src/store/sale.una:104:5: `@prices.set_price` may run where `not dry_run` is not proven
  counterexample: dry_run = true, items = "List#0", items.len = 1, restored = 0
```

Change `end_all` so that a dry run still adds up every price, sets none, and both tests pass. Do not change `put_back`.

:::hint
*Hint:* the diagnostic is at the call of `put_back`, not at an operation: its header has no condition, so it may set a price on every call. `put_back` has no `dry_run` parameter, so a condition in its header could not name one. Guard the call instead, and keep the sum outside the guard.
:::

Check your answer with `una test .`.

:::answer Answer (*check, run, test*; `exercises/3/answer`).
Guard the call, and add on every turn:

```diff include="exercises/3/start..exercises/3/answer:src/store/sale.una" context="1" title="src/store/sale.una"
--- a/src/store/sale.una
+++ b/src/store/sale.una
@@ -96,4 +96,3 @@
 --- Ends the sale for every item, and gives back the total of the prices it puts back, in cents. A
---- dry run puts none back, and gives the total it would restore. Exercise 3: make the
---- dry run set no price.
+--- dry run puts none back, and gives the total it would restore.
 pub end_all(items: List[Item], dry_run: Bool) -> Int
@@ -103,3 +102,4 @@
   for item in items
-    put_back(item)
+    if not dry_run
+      put_back(item)
     restored = restored + item.cents
```

A call of a function that may perform the operation is checked as the operation is. Inside the guard, `dry_run` is false, so the condition of `end_all` holds at the call.
:::
::::

## 13.8 Recap and reference

### With your agent

:::agents
The loop for this chapter: `una --json check .`, then `una fix --dry-run .` first when a public header would change, then `una fix .`, then `una test .`. `una fix` applies U3020's narrowed `with`, and the condition a U5001 at a call writes into a private callee's `uses` ([Check yourself: conditions](#check-yourself-conditions)). For the other U5001s, U3002, U7008 and U0101, the agent writes the change, and for U3021 it narrows the grant to fit the ceiling.

A rule to paste into the agent's instructions: *guard an operation that has `where`, never drop the condition; a call into a boundary grants every binding with `with`; never edit `boundaries` or `contracts` without asking.*

Not for the agent to decide alone:

- A wider ceiling under `boundaries`, U3021's other repair, when no narrower grant fits ([What a call grants stays within the ceiling](#what-a-call-grants-stays-within-the-ceiling-u3021)).
- A lock under `contracts` changed, or a public header edited to meet it, as U3023's edit does ([Weakening a locked header](#weakening-a-locked-header-u3023)): decide which is right.
- A `where` deleted from a header instead of the guard of [Setting a price without the guard](#setting-a-price-without-the-guard-u5001).

```text include="steps/16-weakened/expected/commands/fix.txt"
$ una fix --dry-run .
fixed src/store/sale.una:12:36 U3023 restore the locked condition: write `set_price where not dry_run` in the header of `apply_sale`, or a condition that implies it
```

What you review: every changed header, every `with` into `vendor.tags`, those `una fix` adds included, and `ita.una`. `una report .` shows each header's authority and what the calls grant `vendor.tags`:

```text include="day-to-day/expected/commands/report.txt#L8-L16"
authority:
  store.app.main (pub): @console: Console[print]
  store.sale.apply_sale (pub): @prices: PriceList[set_price where not dry_run]
  store.sale.run_sale (pub): @prices: PriceList[set_price where not dry_run], @console: Console[print]
  vendor.tags.print_tag (pub): @console: Console[print]
handler authority:
  store.app.printed for store.sale.PriceList (private): @console: Console[print]
boundary grants:
  vendor.tags: Console[print] by binding
```

The diagnostic, as the agent reads it:

```json include="steps/16-weakened/expected/commands/json.txt#L2"
{"schema":"una.diagnostics/1","diagnostics":[{"schema":"una.diagnostic/1","code":"U3023","severity":"error","domain":"authority","message":"the header of `apply_sale` lets `@prices.set_price` run where `not dry_run` does not hold, which `ita.una` locks","primary":{"file":"src/store/sale.una","start":{"line":12,"col":27},"end":{"line":12,"col":36}},"related":[{"file":"ita.una","start":{"line":8,"col":5},"end":{"line":8,"col":52},"message":"lock"}],"obligation":{"id":"ob-941d8a411eef","kind":"contract_lock","goal":"not dry_run","status":"refuted"},"counterexample":{"bindings":[{"name":"dry_run","value":true},{"name":"percent","value":4}]},"repairs":[{"rank":1,"escape_cost":0,"description":"restore the locked condition: write `set_price where not dry_run` in the header of `apply_sale`, or a condition that implies it","edit":{"file":"src/store/sale.una","start":{"line":12,"col":36},"end":{"line":12,"col":36},"replacement":" where not dry_run"}}],"explain":"una explain U3023"}],"fixable":1}
```
:::

### Recap

:::recap
- Conditions, narrowed rebindings, boundaries and locks need edition `0.3` or later.
- `PriceList[set_price where not dry_run]` allows `set_price` only where `dry_run` is false; guard it with `if not dry_run` (U5001).
- A call is checked as an operation is: the callee's header condition must imply the caller's.
- `boundaries` gives a module and those below it a ceiling; calls into it grant with `with` (U3020), within it (U3021).
- `with @x = @y[ops]` grants only the named operations, which the caller must hold (U3002); names only, and the caller's conditions still apply.
- `contracts` locks a public function's `uses`; its header may grant less, never more (U3023).
- `una fix .` restores a locked condition and writes the `with` a call into a boundary lacks (U3020), and never edits `ita.una`.
- Test a dry run's result with a stand-in handler; the condition, which the verifier proves, keeps it from setting a price.
:::

### Reference

:::reference
- Construct pages: [`uses`](/docs/language/capabilities/uses/), [`capability` and `op`](/docs/language/capabilities/capability/), [`handler`](/docs/language/capabilities/handler/), [`with`](/docs/language/capabilities/with/), [`where`](/docs/language/types/where/), [`test`](/docs/language/examples/test/)
- Configuration: [`ita.una`](/docs/configure/ita/manifest/), [`boundaries`](/docs/configure/boundaries/), [`contracts`](/docs/configure/contracts/), [editions](/docs/configure/package/edition/)
- Commands: [`una check`](/docs/cli/check/), [`una fix`](/docs/cli/fix/), [`una test`](/docs/cli/test/)
- Diagnostics: [U0101](/docs/errors/U0101/), [U3002](/docs/errors/U3002/), [U3006](/docs/errors/U3006/), [U3020](/docs/errors/U3020/), [U3021](/docs/errors/U3021/), [U3023](/docs/errors/U3023/), [U5001](/docs/errors/U5001/), [U7008](/docs/errors/U7008/)
- Specification: [capabilities and effects](/docs/spec/05-capabilities-and-effects/), [verification](/docs/spec/12-verification/), [diagnostics, the command line and project files](/docs/spec/13-diagnostics-and-abi/), [grammar](/docs/spec/02-grammar/)
:::
