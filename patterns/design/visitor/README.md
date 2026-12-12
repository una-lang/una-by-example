---
pattern: 1
title: Visitor
summary: A tree of a few kinds of node needs more and more operations, and each new one should not mean editing every kind of node.
editions: ["0.5"]
codes: [U2007, U5001]
---

# Visitor

The nodes are the variants of one sum kind, and each operation is one function that walks the tree with `when`.

## The problem

A shop builds price quotes. A quote is an item at a price, two quotes added up, or a quote with an amount taken off. The shop needs the amount to pay, the number of items, and a line to show the customer, and next month it will need more: a breakdown for the accountant, a check of every discount. The kinds of node change rarely. The operations change often, and each one should be written in one place, without a method added to every kind of node.

## How it works

A visitor keeps each operation on a tree in one place, instead of spreading it over the kinds of node as one method each. The kinds of node stay fixed, and a new operation is new code that walks the tree. Reach for it when the set of node kinds rarely changes and the operations change often, as with a syntax tree or a price quote. When new kinds of node arrive more often than new operations, the trade runs the other way: a new kind of node costs an arm in every operation, and the checker lists those arms. When the one operation is running a small language, the walk is an [Interpreter](/patterns/design/interpreter/).

The quote that `main` builds is a tree of six nodes, and `amount` and `items` each walk it with one `when`, combining what the branches return:

```mermaid
flowchart TD
    accTitle: The quote of the run as a tree of six nodes, each labeled with its variant and with what amount and items return for it, computed from its branches
    R["Both: amount 25290, items 3"]
    Q["Off(by: 2500): 26890 is above 2500, so amount 24390, items 2"]
    B["Both: amount 26890, items 2"]
    D["Item, desk at 24900 cents: amount 24900, items 1"]
    L["Item, lamp at 1990 cents: amount 1990, items 1"]
    V["Item, delivery at 900 cents: amount 900, items 1"]
    R -->|left| Q
    R -->|right| V
    Q -->|of| B
    B -->|left| D
    B -->|right| L
```

There is no `accept` method and no interface of visit methods: `when` reads the variant of each node directly.

## Una's form

The tree is a sum kind whose variants refer to the kind itself. Una has no classes and no methods on them, so there is nothing to visit: an operation is a plain function that decides by `when` and calls itself on the branches.

```una include="program/src/quotes.una#Line..amount"
--- One line of a quote: what is sold, and its price in cents.
pub kind Line
  name: Text
  cents: Nat

--- A price quote, as a tree: a line, two quotes added up, or a quote with an amount, in cents,
--- taken off.
pub kind Quote = Item(line: Line) | Both(left: Quote, right: Quote) | Off(by: Nat, of: Quote)

--- What the customer pays. A discount never takes a quote below zero.
pub amount(quote: Quote) -> Int
  ensures result >= 0
=
  when quote
    is Item(line) -> line.cents
    is Both(left, right) -> amount(left) + amount(right)
    is Off(by, of) ->
      const before = amount(of)
      if before > by then before - by else 0
```

That is the whole form. Where a language has sum types and matching, it is the same form, and this page stays short. Two things are Una's own. A `when` over the kind with no `else` must name every variant, so a node added later is reported in every operation that does not handle it. And an operation can carry a contract, here `result >= 0`, that the verifier proves for every tree, by assuming it for the branches and proving it for the node. [Kinds](/learn/kinds/), [choices](/learn/choices/) and [contracts](/learn/contracts/) are the chapters behind this page.

## The program

:::steps
```una title="program/src/quotes.una" verified="check, run, test" include="program/src/quotes.una"
module quotes

--- One line of a quote: what is sold, and its price in cents.
pub kind Line
  name: Text
  cents: Nat

--- A price quote, as a tree: a line, two quotes added up, or a quote with an amount, in cents,
--- taken off.
pub kind Quote = Item(line: Line) | Both(left: Quote, right: Quote) | Off(by: Nat, of: Quote)

--- What the customer pays. A discount never takes a quote below zero.
pub amount(quote: Quote) -> Int
  ensures result >= 0
=
  when quote
    is Item(line) -> line.cents
    is Both(left, right) -> amount(left) + amount(right)
    is Off(by, of) ->
      const before = amount(of)
      if before > by then before - by else 0

--- How many items the quote names.
pub items(quote: Quote) -> Int
  ensures result >= 1
=
  when quote
    is Item -> 1
    is Both(left, right) -> items(left) + items(right)
    is Off(of) -> items(of)

--- The quote in one line, for a person to read.
pub show(quote: Quote) -> Text
=
  when quote
    is Item(line) -> "{line.name} {line.cents} cents"
    is Both(left, right) -> "{show(left)} + {show(right)}"
    is Off(by, of) -> "({show(of)}) - {by} cents"

--- A quote of one line.
pub item(name: Text, cents: Nat) -> Quote = Item(line: Line(name, cents))

pub main() -> Unit
  uses @console: Console[print]
=
  const desk = Both(left: item("desk", cents: 24900), right: item("lamp", cents: 1990))
  const quote = Both(left: Off(by: 2500, of: desk), right: item("delivery", cents: 900))
  @console.print(show(quote))
  @console.print("{items(quote)} items, {amount(quote)} cents to pay")

test "a discount larger than the quote gives zero"
  do amount(Off(by: 5000, of: item("mug", cents: 1200)))
  expect result == 0

test "a discount does not change the number of items"
  do items(Off(by: 100, of: Both(left: item("mug", cents: 1200), right: item("tray", cents: 800))))
  expect result == 2

test "two items are added up"
  do amount(Both(left: item("mug", cents: 1200), right: item("tray", cents: 800)))
  expect result == 2000
```

1. **`is Off(of)`.** An arm binds only the fields it uses. `items` counts what is under a discount and never reads its amount, so it binds `of` and leaves `by` out ([binding fields by name](/learn/kinds/taking-a-sum-apart-when/#binding-fields-by-name)).
:::

`una run .` prints the quote and two of its readings:

```text include="program/expected/output.txt"
(desk 24900 cents + lamp 1990 cents) - 2500 cents + delivery 900 cents
3 items, 25290 cents to pay
```

Three things to read in it:

- `amount`, `items` and `show` are three operations, and `Quote` names none of them. A fourth is one more function, in this module or another.
- An arm binds only the fields it reads: `is Item -> 1` binds nothing, `is Off(of)` binds one of two.
- `items` promises at least one item for every quote. The verifier proves it from the shape of the kind: an `Item` gives 1, and the other nodes add up or pass on what their branches give.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test quotes "a discount larger than the quote gives zero" ... ok
test quotes "a discount does not change the number of items" ... ok
test quotes "two items are added up" ... ok

3 tests: 3 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| Every operation handles every kind of node | proven | A rule of the checker: a `when` over a sum kind with no `else` names every variant. |
| No quote costs less than zero, however deep its discounts | proven | The `ensures` of `amount`, for every quote, with the recursive calls assumed to keep it. |
| Every quote names at least one item | proven | The `ensures` of `items`. |
| The operations only read the tree | proven | They are public and declare no `uses`, and their parameters are not `edit`. |
| The walk ends | not checked | Termination is not checked. It does end: each call is on a branch of the node, and a value of a kind is a finite tree. |
| The amounts are the expected ones for the quotes the tests name | tested | Three tests. |

Take a discount away without the floor at zero, and the promise of `amount` is broken:

```diff include="program..refused/1:src/quotes.una"
--- a/src/quotes.una
+++ b/src/quotes.una
@@ -16,9 +16,7 @@
   when quote
     is Item(line) -> line.cents
     is Both(left, right) -> amount(left) + amount(right)
-    is Off(by, of) ->
-      const before = amount(of)
-      if before > by then before - by else 0
+    is Off(by, of) -> amount(of) - by
 
 --- How many items the quote names.
 pub items(quote: Quote) -> Int
```

`una check .` answers with [U5001](/docs/errors/U5001/). The counterexample is a discount of 2 on a quote that costs 0. It also lists `line.cents`, a field of the `Item` below the discount, which does not matter here; only `by` and `result` do.

```text include="refused/1/expected/rendered.txt"
[U5001] Error: postcondition of `amount` is refuted
    ╭─[ src/quotes.una:19:23 ]
    │
 14 │   ensures result >= 0
    │           ─────┬─────
    │                ╰─────── ensures clause
    │
 19 │     is Off(by, of) -> amount(of) - by
    │                       ───────┬───────
    │                              ╰───────── postcondition of `amount` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `result >= 0` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-d69263b2499f (postcondition) is refuted: result >= 0
    │
    │ Note 2: counterexample: line.cents = 0, quote = Off, quote.by = 2, quote.of = Item, result = -2
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

Add a kind of node, a quote given away, and every operation that does not know it is reported. The new variant is the one change; `una fmt` wraps the longer line:

```diff include="program..refused/2:src/quotes.una"
--- a/src/quotes.una
+++ b/src/quotes.una
@@ -7,7 +7,9 @@
 
 --- A price quote, as a tree: a line, two quotes added up, or a quote with an amount, in cents,
 --- taken off.
-pub kind Quote = Item(line: Line) | Both(left: Quote, right: Quote) | Off(by: Nat, of: Quote)
+pub kind Quote = Item(line: Line) | Both(left: Quote, right: Quote) | Off(by: Nat,
+  of: Quote
+) | Free(of: Quote)
 
 --- What the customer pays. A discount never takes a quote below zero.
 pub amount(quote: Quote) -> Int
```

`una check .` answers with [U2007](/docs/errors/U2007/), once for each of the three operations:

```text include="refused/2/expected/diagnostics.txt"
error U2007 at src/quotes.una:18:3: `when` does not match variant `Free` of `Quote`
error U2007 at src/quotes.una:29:3: `when` does not match variant `Free` of `Quote`
error U2007 at src/quotes.una:37:3: `when` does not match variant `Free` of `Quote`
```

## What it replaces elsewhere

In a language with classes and no sum types, Visitor is an interface with one `visit` method per kind of node, and an `accept` method on every node that calls the right one. The double call recovers the kind of a node from a reference to its base class. Adding an operation is a new class that implements the interface; adding a kind of node means a new method on the interface and on every visitor.

In Una the kind of a node is known from its variant, and `when` reads it directly, so there is no `accept` and no interface of visit methods. The trade-off stays the one Visitor makes: operations are cheap to add, and a new kind of node costs an arm in every operation. The checker lists those arms.

## Limits

- The kinds of node are closed. Code outside the module cannot add a variant to `Quote`; it can only add operations.
- An `else` arm hides new variants from the check. These operations use none, and that is a choice to keep.
- Whether the recursion ends is not stated. The verifier proves each contract assuming the calls on the branches return.
- Of a product of two unknowns the verifier knows only the sign. A node such as "n times a quote" would keep `amount` at least 0, but a contract that caps a quote, or says how a product compares with its factors, would leave an unproven obligation, which is an error.
