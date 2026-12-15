---
learn: "14"
title: Testing
editions: ["0.5"]
codes: [U0101, U1001, U1002, U2001, U3001, U3014, U5001]
time: 50
builds: A checkout that reserves stock, charges a card and mails a receipt, tested with fake services
prerequisites: ["7", "10", "12"]
template: 2
nav: ["do and expect", "expect fails", "Fakes and expect performed", "What proofs and tests show", "Day-to-day: checkout", "Testing it", "Common mistakes", "Exercises", "Recap and reference"]
---

# 14 Testing

The verifier proves what a contract states, for every input that meets `requires`. It cannot tell you whether a cart of two lamps costs 44.70, whether a declined card puts the stock back, or whether a receipt goes out only after the payment. You check those with tests that live next to the code, run against fake services you write in Una, and see every operation the code performs. This chapter writes tests for values, for failures and for effects, and shows where a test ends and a contract begins.

## What you'll build

:::build
A checkout for a small store. It reserves the units of a cart in the warehouse, charges the customer's card, and mails a receipt. When a step fails, it says why, and puts back what it took. Run against fake services, its log reads:

```text include="day-to-day/expected/output.txt"
paid, reference PAY-4470
not enough DESK-02 in stock
the card was declined for 24900 cents
the cart is empty
```

You will learn to:

- write a `test` in every form, with `do` and the conditions `expect` takes, and read what `una test` reports when one fails;
- test every failure path with `expect fails`;
- replace a service with a fake handler installed by `given`, and check what a call did with `expect performed` and `expect not performed`;
- decide what belongs in a contract and what belongs in a test.
:::

## Why it works this way

In many languages, tests live in other files, in another framework, with rules of their own. A test can reach the real network or the real clock by accident, so it passes on one machine and fails on the next. Fakes are often made by replacing functions while the program runs, and nothing checks that a fake behaves like the service it replaces. A reader who wants to know what a function is for has to find its tests first.

Una takes a different route:

:::steps
1. **A test sits next to the code it tests.** It is a declaration of the module, checked by `una check` like any other code, and run by `una test`.
2. **A test cannot touch the world.** It has no host capabilities: every service it needs comes from a handler written in Una, so it gives the same result on every machine.
3. **A fake is an ordinary handler.** The checker holds it to the capability's declaration, including the promises of its operations.
4. **Each run records its effects.** A test can state which operations the code performed, and which it did not.
:::

> [!KEY]
> A contract is proven before the program runs, for every input that meets `requires`, whenever the function returns. A test is checked for one input, when you run `una test`. State in a contract what must always hold, and write a test for the cases a reader should see and for what the code does to the world.

## 14.1 Tests: `do` and `expect`

### What a test is

A recipe book shows, next to each recipe, a photo of the finished dish. You follow the steps, then compare what is on your plate with the photo. If they differ, something went wrong, and you know it before the guests arrive.

A **test** is that photo, for a function. It names a case in plain words, runs the code once with chosen arguments, and states what must be true of what came back. In many languages, tests come from a separate framework; in Una, a test is a declaration of the language, written with the keyword `test`.

You have written tests since [section 1.7](/learn/hello/#s1-7), and every chapter since has used them, mostly in the same three lines: `test "…"` with a name, a `do` line that makes one call, and `expect result == …`. That is the simplest form. This section starts from it and covers every line a test can hold, and every condition an `expect` line can state. A few words name the parts, and the rest of the chapter uses them:

- The **`do` line** is the code under test, usually one call.
- **`result`** is the value the `do` line gave back.
- An **`expect` line** is a condition that must hold after the `do` line has run. A test **passes** when every `expect` line holds, and **fails** otherwise.
- **`una test`** is the command that runs every test of a package and reports each one.

### Why tests live next to the code

Each step of this chapter is a package, made as [chapter 2 explains](/learn/numbers/#each-step-is-a-package); the chapter's download, `14-testing.tar.gz`, holds them all. Here is a cart that adds up its lines. It has a bug: it counts one unit per line, instead of the line's quantity:

```una include="steps/01-unchecked/src/cart.una" title="steps/01-unchecked/src/cart.una" verified="check, run"
module cart

--- One line of a cart: a SKU, how many units, and the price of one unit in cents.
pub kind Line
  sku: Text
  quantity: Int
  unit_cents: Int

--- What a whole cart holds: its units, and their price in cents.
pub kind Summary
  units: Int
  cents: Int

--- Adds up the units and the price of every line.
pub summarize(lines: List[Line]) -> Summary
=
  var units = 0
  var cents = 0
  for line in lines
    units = units + 1
    cents = cents + line.quantity * line.unit_cents
  Summary(units: units, cents: cents)

pub main() -> Unit
  uses @console: Console[print]
=
  const cart = [Line(sku: "LAMP-01", quantity: 2, unit_cents: 1990),
    Line(sku: "MUG-03", quantity: 1, unit_cents: 890)
  ]
  const summary = summarize(cart)
  @console.print("{summary.units} units, {summary.cents} cents")
```

`una check .` passes, and `una run .` prints:

```text include="steps/01-unchecked/expected/output.txt"
2 units, 4870 cents
```

Two lamps and a mug are 3 units, not 2. Nothing in the program says so. The header of `summarize` promises a `Summary`, and it returns one; the checker has no way to know that `units` should count every unit. `una check` proves many things, such as types, labels and contracts, but not what you meant. You would notice the wrong number only by reading the output, on the one cart that `main` happens to try, and only if you knew the right answer.

A test writes the right answer down, once, next to the function, and `una test` compares it on every run. When a later change breaks the count, the test fails, and says where. Because the test sits in the same module, a reader who opens `summarize` finds, a few lines down, what it must give for a real cart.

### How to write a test

A test is a top-level declaration of a module, like a function. Its lines come in this order, each under `test` indented two spaces:

1. **`test "…"`.** The keyword, and a name in double quotes. The name is what `una test` prints, so write it as the fact the test checks. Names are unique within a module.
2. **`given` lines, if the code needs services.** Each installs a fake for one capability. [Section 14.3](#s14-3) covers them; the tests of this section call functions that need none.
3. **One `do` line.** The code under test, run once.
4. **One or more `expect` lines.** Each states something that must hold.

An `expect` line takes one of four forms: a condition, `expect fails`, `expect performed` and `expect not performed`. This section covers the first. [Section 14.2](#s14-2) covers `expect fails`, and [section 14.3](#s14-3) the other two.

The next step shows each way to write the `do` line and a condition, on a shelf of products:

```una include="steps/02-test-forms/src/shelf.una#Product..edge_label" title="steps/02-test-forms/src/shelf.una" caption="the code under test"
--- A product on a shelf: its SKU, its price in cents, and how many units are left.
pub kind Product
  sku: Text
  cents: Int
  units: Int

--- The price of `quantity` units, in cents.
pub price_of(product: Product, quantity: Int) -> Int = product.cents * quantity

--- Whether a product has at least one unit left.
pub in_stock(product: Product) -> Bool = product.units > 0

--- The SKUs of the products that have run out, in shelf order.
pub sold_out(products: List[Product]) -> List[Text] = products.filter(keep: fn(product) -> product.units == 0).map(each: fn(product) -> product.sku)

--- The product with the SKU `sku`, if the shelf holds it.
pub find(products: List[Product],
  sku: Text
) -> Option[Product] = products.first_where(keep: fn(product) -> product.sku == sku)

--- A label for the shelf edge. Private: only this module calls it.
edge_label(product: Product) -> Text = "{product.sku} {product.cents}"
```

#### A comparison with `==`

The most common condition compares `result` with the value you expect. It is the form of chapter 1:

```una include="steps/02-test-forms/src/shelf.una#L32-L34" title="steps/02-test-forms/src/shelf.una"
test "three lamps cost 59.70"
  do price_of(Product(sku: "LAMP-01", cents: 1990, units: 4), quantity: 3)
  expect result == 5970
```

#### Other comparisons, and several `expect` lines

Any condition that is `true` or `false` works: `!=`, `<`, `<=`, `>`, `>=`, and `and`, `or`, `not` to combine them ([section 3.3](/learn/text-and-conditions/#s3-3)). Use them when only a bound matters. A test may hold several `expect` lines, and every one must hold:

```una include="steps/02-test-forms/src/shelf.una#L36-L39" title="steps/02-test-forms/src/shelf.una"
test "three lamps cost at least one lamp"
  do price_of(Product(sku: "LAMP-01", cents: 1990, units: 4), quantity: 3)
  expect result >= 1990
  expect result != 0
```

#### A result that is already a condition

When the function returns a `Bool`, `result` is the condition itself. `expect result` states that it is `true`, and `expect not result` that it is `false`:

```una include="steps/02-test-forms/src/shelf.una#L41-L47" title="steps/02-test-forms/src/shelf.una"
test "a lamp with units left is in stock"
  do in_stock(Product(sku: "LAMP-01", cents: 1990, units: 4))
  expect result

test "a mug with no units left is not"
  do in_stock(Product(sku: "MUG-03", cents: 890, units: 0))
  expect not result
```

#### Fields, lengths and variants

`result` is a value like any other, so you can read its fields, its `.len`, or test its variant with `is` ([section 4.2](/learn/kinds/#s4-2)):

```una include="steps/02-test-forms/src/shelf.una#L49-L58" title="steps/02-test-forms/src/shelf.una"
test "only the mug has run out"
  do sold_out([Product(sku: "LAMP-01", cents: 1990, units: 4),
      Product(sku: "MUG-03", cents: 890, units: 0)
    ])
  expect result.len == 1
  expect result == ["MUG-03"]

test "a SKU the shelf does not hold is not found"
  do find([Product(sku: "LAMP-01", cents: 1990, units: 4)], sku: "DESK-02")
  expect result is None
```

`expect result is None` holds when `find` found nothing. A whole value can be compared at once too: `expect result == ["MUG-03"]` compares the list element by element.

#### Any expression on the `do` line

The `do` line is usually one call, but it may be any expression. Here it adds two prices, and `result` is the sum:

```una include="steps/02-test-forms/src/shelf.una#L60-L64" title="steps/02-test-forms/src/shelf.una"
test "two lamps and a mug cost 48.70"
  do price_of(Product(sku: "LAMP-01", cents: 1990, units: 4),
    quantity: 2
  ) + price_of(Product(sku: "MUG-03", cents: 890, units: 0), quantity: 1)
  expect result == 4870
```

Keep the expression short: the name of the test says what it computes, and a long `do` line is harder to read than two tests.

#### A call in an `expect` line

An `expect` line may call functions too, those of the prelude or of the module, as long as the whole line is a `Bool`. `contains` ([section 10.1](/learn/collections/#s10-1)) asks whether the list holds an element:

```una include="steps/02-test-forms/src/shelf.una#L66-L70" title="steps/02-test-forms/src/shelf.una"
test "the mug is among the SKUs that have run out"
  do sold_out([Product(sku: "LAMP-01", cents: 1990, units: 4),
      Product(sku: "MUG-03", cents: 890, units: 0)
    ])
  expect result.contains(item: "MUG-03")
```

#### A private function

A test belongs to its module, so it may call the module's private functions, those without `pub`, such as a helper you want to pin down on its own:

```una include="steps/02-test-forms/src/shelf.una#L72-L74" title="steps/02-test-forms/src/shelf.una"
test "the shelf edge shows the SKU and the price"
  do edge_label(Product(sku: "LAMP-01", cents: 1990, units: 4))
  expect result == "LAMP-01 1990"
```

#### Running the forms

`una test .` prints one line per test, then a count:

```text include="steps/02-test-forms/expected/commands/test.txt"
$ una test .
test shelf "three lamps cost 59.70" ... ok
test shelf "three lamps cost at least one lamp" ... ok
test shelf "a lamp with units left is in stock" ... ok
test shelf "a mug with no units left is not" ... ok
test shelf "only the mug has run out" ... ok
test shelf "a SKU the shelf does not hold is not found" ... ok
test shelf "two lamps and a mug cost 48.70" ... ok
test shelf "the mug is among the SKUs that have run out" ... ok
test shelf "the shelf edge shows the SKU and the price" ... ok

9 tests: 9 passed, 0 failed
```

### Two lamps and a mug

Now the cart of [Why tests live next to the code](#why-tests-live-next-to-the-code), with the bug fixed and two tests:

:::steps
```una include="steps/03-tests/src/cart.una" title="steps/03-tests/src/cart.una" verified="check, run, test"
module cart

--- One line of a cart: a SKU, how many units, and the price of one unit in cents.
pub kind Line
  sku: Text
  quantity: Int
  unit_cents: Int

--- What a whole cart holds: its units, and their price in cents.
pub kind Summary
  units: Int
  cents: Int

--- Adds up the units and the price of every line.
pub summarize(lines: List[Line]) -> Summary
=
  var units = 0
  var cents = 0
  for line in lines
    units = units + line.quantity
    cents = cents + line.quantity * line.unit_cents
  Summary(units: units, cents: cents)

pub main() -> Unit
  uses @console: Console[print]
=
  const cart = [Line(sku: "LAMP-01", quantity: 2, unit_cents: 1990),
    Line(sku: "MUG-03", quantity: 1, unit_cents: 890)
  ]
  const summary = summarize(cart)
  @console.print("{summary.units} units, {summary.cents} cents")

test "two lamps and a mug"
  do summarize([Line(sku: "LAMP-01", quantity: 2, unit_cents: 1990),
      Line(sku: "MUG-03", quantity: 1, unit_cents: 890)
    ])
  expect result.units == 3
  expect result.cents == 4870

test "an empty cart holds nothing"
  do summarize([])
  expect result == Summary(units: 0, cents: 0)
```

1. **`test "two lamps and a mug"`.** The text names the case. It is what `una test` prints, so write it as a sentence a reader can follow.
2. **`do summarize([...])`.** The `do` line runs the code under test, once. A test has exactly one `do` line.
3. **`expect result.units == 3`.** Each `expect` line is a `Bool` that must be true. `result` is the value the `do` line gave, so you can read its fields. Here there is one `expect` line for each field.
4. **`expect result == Summary(units: 0, cents: 0)`.** Records compare field by field ([section 4.1](/learn/kinds/#s4-1)), so one line can state a whole value. The empty cart is the edge case: a loop over no lines must still give a correct summary.
:::

### Running the tests with `una test`

`una run .` runs `main` only, and ignores the tests:

```text include="steps/03-tests/expected/output.txt"
3 units, 4870 cents
```

`una test .` checks the package first, as `una check` does, then runs every test of every module and prints one line per test. It runs nothing else: `main` runs only if a test calls it.

```text include="steps/03-tests/expected/commands/test.txt"
$ una test .
test cart "two lamps and a mug" ... ok
test cart "an empty cart holds nothing" ... ok

2 tests: 2 passed, 0 failed
```

Each line names the module, `cart`, and the test. `ok` means every `expect` line held. The last line counts them.

### How a test behaves

#### When a test fails

Put the bug back. Count one unit per line, instead of the line's quantity:

```diff include="steps/03-tests..steps/04-a-bug:src/cart.una" context="1" title="src/cart.una"
--- a/src/cart.una
+++ b/src/cart.una
@@ -19,3 +19,3 @@
   for line in lines
-    units = units + line.quantity
+    units = units + 1
     cents = cents + line.quantity * line.unit_cents
```

The package still checks. `una test .` finds the bug:

```text include="steps/04-a-bug/expected/commands/test.txt"
$ una test .
test cart "two lamps and a mug" ... FAILED
  src/cart.una:37: expect result.units == 3
  it is false, with `result` = `Summary(units: 2, cents: 4870)`
test cart "an empty cart holds nothing" ... ok

2 tests: 1 passed, 1 failed
```

Read the failure from the top. `FAILED` marks the test. The next line gives the file and line of the `expect` that did not hold, `src/cart.una:37`, and its text. The last line says why: *it is false, with `result` = …*, followed by the whole value the `do` line gave. Here `units` is 2, so the count is wrong, and `cents` is right, so the price is not. `una test` exits with code 1 when any test fails, so a build script, or a continuous-integration job that checks every change automatically, stops there.

#### The checks run in order

The `expect` lines of a test are checked from the top, and the first that does not hold fails the test. The lines below it are not reported, so put the most telling check first.

#### Each test runs alone

Each test runs in a fresh machine, as if the program had just started, with nothing left over from another test or from `main`. The order of tests in the file does not matter, and a test cannot depend on another.

#### A test is code, and is checked

`una check .` checks tests like any other code: names, types, labels and proofs. A test that compares a number with a text does not run at all:

```diff include="steps/02-test-forms..steps/05-wrong-type:src/shelf.una" context="1" title="src/shelf.una"
--- a/src/shelf.una
+++ b/src/shelf.una
@@ -33,3 +33,3 @@
   do price_of(Product(sku: "LAMP-01", cents: 1990, units: 4), quantity: 3)
-  expect result == 5970
+  expect result == "59.70"
 
```

```text include="steps/05-wrong-type/expected/rendered.txt#L1-L6"
[U2001] Error: `==` needs operands of one type, and these are `Int` and `Text`
    ╭─[ src/shelf.una:34:10 ]
    │
 34 │   expect result == "59.70"
    │          ────────┬────────
    │                  ╰────────── `==` needs operands of one type, and these are `Int` and `Text`
```

`==` compares values of one type, and `price_of` returns an `Int`. `una test .` reports the same diagnostic and runs nothing: a package that does not check has no tests to run.

#### One `do` line, then at least one `expect` line

A test with a `do` line and nothing to expect checks nothing, and Una refuses it:

```diff include="steps/02-test-forms..steps/06-no-expect:src/shelf.una" context="1" title="src/shelf.una"
--- a/src/shelf.una
+++ b/src/shelf.una
@@ -73,2 +73 @@
   do edge_label(Product(sku: "LAMP-01", cents: 1990, units: 4))
-  expect result == "LAMP-01 1990"
```

```text include="steps/06-no-expect/expected/rendered.txt#L1-L6"
[U0101] Error: unexpected end of block, expected `expect`
    ╭─[ src/shelf.una:73:65 ]
    │
 73 │   do edge_label(Product(sku: "LAMP-01", cents: 1990, units: 4))
    │                                                                 │
    │                                                                 ╰─ unexpected end of block, expected `expect`
```

The mark points at the end of the `do` line, where Una expected an `expect` line. The order of the lines is fixed too. A second `do` line is the same error, U0101, with the message ``unexpected keyword `do`, expected `expect` ``: a test checks one piece of code. A `given` line after the `do` line is refused the same way.

### One fact, stated exactly

A good test states one fact, in its name and in its `expect` lines. When it fails, its name tells you what broke before you read any code.

Prefer exact values over loose ones. `expect result == 4870` catches a price that is off by one cent, which `expect result > 0` would miss. A bound is right when the bound is the fact, as in "three lamps cost at least one lamp". A test checks its one input, so its name claims no more than that input shows: a rule for every quantity, such as "a price is never below the price of one unit", belongs in a contract, as [section 14.4](#s14-4) shows.

When a test fails, the report alone cannot tell you which side is wrong: the code, or the test. Read the function's doc comment and decide which states what the store means, then fix that side. Never change a test only to make it pass.

### A test, a print in `main`, or a contract

:::decide
**Which to use:**

| You want to… | Use |
| --- | --- |
| See what a function gives, once, while you write it | a print in `main`, with `una run .` |
| State the right answer, and be told when it changes | a `test`, with `una test .` |
| Pin down an edge case, such as an empty cart | a `test` for that case alone |
| Know that the code has the right types and authority | `una check .`, which needs no test |
| A rule that must hold for every input that meets `requires` | a contract ([section 14.4](#s14-4)) |
:::

### Check yourself: tests

The cart gains a third test. Its author thinks of `units` as the number of lines:

```una include="steps/07-predict/src/cart.una#L44-L47" title="steps/07-predict/src/cart.una"
test "three mugs on one line"
  do summarize([Line(sku: "MUG-03", quantity: 3, unit_cents: 890)])
  expect result.units == 1
  expect result.cents == 2670
```

What does `una test .` print for it?

:::answer Show the answer
```text include="steps/07-predict/expected/commands/test.txt#L4-L6"
test cart "three mugs on one line" ... FAILED
  src/cart.una:46: expect result.units == 1
  it is false, with `result` = `Summary(units: 3, cents: 2670)`
```

`summarize` counts units, so three mugs are 3, and the first `expect` fails. The second line, about `cents`, is not reported: the first failing `expect` ends the test. Here the code is right and the test is wrong, which the report alone cannot tell you: read the function's doc comment, then fix whichever side is wrong.
:::

## 14.2 Testing failures: `expect fails`

### What a failure path is

A function that can fail ([section 7.2](/learn/failure/#s7-2)) declares how, with `fails` and a kind of errors, and fails with `fail` and one of the kind's variants. Each way a function can end, by returning or by failing with a given variant, is a **path** through it. The return is the happy path; each variant it can fail with is a **failure path**.

A failure path is behavior, as much as a returned value is. A coupon code that does not exist must be refused, and saying so is part of what the function is for. The order intake of [section 7.8](/learn/failure/#s7-8) already tested its failure paths with `expect fails`, with a short explanation. This section covers it in full.

### Why every failure path needs a test

Here is a coupon function where an unknown code takes nothing off, instead of failing, and its one test. The codes the store accepts are a map ([section 10.4](/learn/collections/#s10-4)), and `or_else(default: 0)` gives 0 for a code the map does not hold:

```una include="steps/08-happy-only/src/coupons.una" title="steps/08-happy-only/src/coupons.una" verified="check, run, test"
module coupons

--- The coupon codes the store accepts, each with the percent it takes off.
codes() -> Map[Text, Int]
=
  var percents: Map[Text, Int] = empty_map()
  edit percents.set(key: "SPRING10", value: 10)
  edit percents.set(key: "VIP25", value: 25)
  percents

--- The percent that a coupon code takes off. An unknown code takes nothing off.
pub percent_off(code: Text) -> Int = codes().get(key: code).or_else(default: 0)

--- The price of a cart after a coupon, in cents.
pub apply_coupon(code: Text, cents: Int) -> Int = cents - cents * percent_off(code) / 100

pub main() -> Unit
  uses @console: Console[print]
=
  const spring = apply_coupon("SPRING10", cents: 5000)
  const winter = apply_coupon("WINTER5", cents: 5000)
  @console.print("SPRING10: {spring}, WINTER5: {winter}")

test "SPRING10 takes 10 percent off"
  do apply_coupon("SPRING10", cents: 5000)
  expect result == 4500
```

`una run .` prints:

```text include="steps/08-happy-only/expected/output.txt"
SPRING10: 4500, WINTER5: 5000
```

```text include="steps/08-happy-only/expected/commands/test.txt"
$ una test .
test coupons "SPRING10 takes 10 percent off" ... ok

1 test: 1 passed, 0 failed
```

Every check passes. Yet a customer who mistypes `SPRING10` pays full price and is never told why. The test covers the one path someone thought of. What the store wanted, that an unknown code is refused, is written nowhere, so nothing can fail when the code does not do it. A test for each failure path is how you write it down.

### How to write `expect fails`

`expect fails` and the name of a variant:

- **`expect fails Unknown`** holds when the `do` line failed with the variant `Unknown`.
- **Name the variant only,** without its fields: `expect fails Unknown`, not `expect fails Unknown("WINTER5")`.
- **The variant is of the `do` call's error kind,** the kind its `fails` clause names.
- **The `do` line needs no handling clause.** Whatever it fails with, the test catches it, and `expect fails` names the variant. A handling clause such as `if error use` under a `do` line is a syntax error, U0101. When you want the failure as a value instead, `do attempt f(…)` gives a `Result` ([section 7.4](/learn/failure/#s7-4)), which `expect result is Err` can test. [A failure as a value](#a-failure-as-a-value-do-attempt) shows both.

### The failure paths of a coupon

This step applies a coupon code to a cart. A code can be unknown, and a coupon needs a cart of at least 20.00, `minimum_cents`, named once and read both by the comparison in `apply_coupon` and by the failure it reports:

:::steps
```una include="steps/09-failures/src/coupons.una" title="steps/09-failures/src/coupons.una" verified="check, run, test"
module coupons

--- Why a coupon was not accepted.
pub kind CouponError = Unknown(code: Text) | BelowMinimum(minimum: Int)

--- The coupon codes the store accepts, each with the percent it takes off.
codes() -> Map[Text, Int]
=
  var percents: Map[Text, Int] = empty_map()
  edit percents.set(key: "SPRING10", value: 10)
  edit percents.set(key: "VIP25", value: 25)
  percents

--- The percent that a coupon code takes off.
pub percent_off(code: Text) -> Int
  fails CouponError
=
  codes().get(key: code)
    if none fail Unknown(code)

--- The smallest cart, in cents, that a coupon applies to: 20.00.
const minimum_cents: Int = 2000

--- The price of a cart after a coupon, in cents. A coupon needs a cart of at least
--- `minimum_cents`.
pub apply_coupon(code: Text, cents: Int) -> Int
  fails CouponError
=
  const percent = percent_off(code)
    if error pass
  if cents < minimum_cents
    fail BelowMinimum(minimum: minimum_cents)
  else
    cents - cents * percent / 100

pub main() -> Unit
  uses @console: Console[print]
=
  const spring = attempt apply_coupon("SPRING10", cents: 5000)
  const winter = attempt apply_coupon("WINTER5", cents: 5000)
  @console.print("{spring} {winter}")

test "SPRING10 takes 10 percent off"
  do apply_coupon("SPRING10", cents: 5000)
  expect result == 4500

test "an unknown code is Unknown"
  do apply_coupon("WINTER5", cents: 5000)
  expect fails Unknown

test "a small cart is BelowMinimum, even with a good code"
  do apply_coupon("VIP25", cents: 1500)
  expect fails BelowMinimum

test "the code is checked before the amount"
  do apply_coupon("WINTER5", cents: 1500)
  expect fails Unknown
```

1. **`if none fail Unknown(code)`.** A code the map does not hold is now a failure, with the code it was given ([section 7.3](/learn/failure/#s7-3)).
2. **`expect result == 4500`.** The happy path: 10 percent off 50.00.
3. **`expect fails Unknown`.** `apply_coupon` fails with `CouponError`, and `Unknown` is one of its variants. You name the variant only, without its fields.
4. **`"a small cart is BelowMinimum, even with a good code"`.** The second failure path gets its own test.
5. **`"the code is checked before the amount"`.** When both inputs are wrong, the order of the checks decides which failure the caller sees. A test pins that order down, so a later edit that swaps the checks fails a test.
:::

```text include="steps/09-failures/expected/commands/test.txt"
$ una test .
test coupons "SPRING10 takes 10 percent off" ... ok
test coupons "an unknown code is Unknown" ... ok
test coupons "a small cart is BelowMinimum, even with a good code" ... ok
test coupons "the code is checked before the amount" ... ok

4 tests: 4 passed, 0 failed
```

### How `expect fails` behaves

#### What the report says when an expectation is wrong

The expectations of a test are checked in order, and the first that does not hold fails it. Two mistakes are common. Here are both, written on purpose:

```una include="steps/10-misread/src/coupons.una#L43-L49" title="steps/10-misread/src/coupons.una"
test "SPRING10 on 50.00 is refused"
  do apply_coupon("SPRING10", cents: 5000)
  expect fails BelowMinimum

test "WINTER5 takes 5 percent off"
  do apply_coupon("WINTER5", cents: 5000)
  expect result == 4750
```

```text include="steps/10-misread/expected/commands/test.txt"
$ una test .
test coupons "SPRING10 on 50.00 is refused" ... FAILED
  src/coupons.una:45: expect fails BelowMinimum
  the `do` line completed with `4500`
test coupons "WINTER5 takes 5 percent off" ... FAILED
  src/coupons.una:49: expect result == 4750
  the `do` line failed with `Unknown("WINTER5")`, so `result` has no value

2 tests: 0 passed, 2 failed
```

- **`expect fails`, and the call succeeded.** The report gives the value it returned instead: `4500`. A cart of 50.00 meets the minimum, so the test was wrong, not the code.
- **`expect result`, and the call failed.** There is no `result` to compare, and the report gives the failure: `Unknown("WINTER5")`.

#### A failure no `expect fails` line expects

A third rule closes the gap between those two mistakes. When the `do` line fails and no `expect fails` line expects it, the test fails, even if every other line held. A failure is never silently accepted. [A failure nobody expected](#a-failure-nobody-expected) shows the report.

#### A failure stops the `do` line

A `do` line may nest several calls, and more than one of them may fail or use a service. Elsewhere, a call that can fail is the whole of its line ([chapter 7](/learn/failure/#nesting-a-call-that-can-fail-u3013)); a `do` line is free of that rule. The calls run from left to right, the first failure ends the `do` line, and the test then checks its `expect` lines against that failure.

#### A failure as a value: `do attempt`

A `do` line takes no handling clause. Handle the unknown code on the `do` line of a new test, as a statement elsewhere would:

```una include="steps/11-clause-on-do/src/coupons.una#L59-L62" title="steps/11-clause-on-do/src/coupons.una"
test "an unknown code, handled on the do line"
  do apply_coupon("WINTER5", cents: 5000)
    if error use 0
  expect result == 0
```

```text include="steps/11-clause-on-do/expected/rendered.txt#L1"
[U0101] Error: unexpected indentation, expected `expect`
```

The test ends at the `do` line, so Una expects an `expect` line where the clause stands. To look at the failure as a value instead, put `attempt` in front of the call ([section 7.4](/learn/failure/#s7-4)). The `do` line then gives a `Result`, `Err` for a failure, and an `expect` line can test its variant with `is`:

```una include="steps/12-attempt-on-do/src/coupons.una#L59-L61" title="steps/12-attempt-on-do/src/coupons.una"
test "an unknown code, kept as a value"
  do attempt apply_coupon("WINTER5", cents: 5000)
  expect result is Err
```

```text include="steps/12-attempt-on-do/expected/commands/test.txt#L6-L8"
test coupons "an unknown code, kept as a value" ... ok

5 tests: 5 passed, 0 failed
```

Prefer `expect fails Unknown`: it names the variant and reads as the rule. Use `do attempt` when the test needs the `Result` itself.

### Choosing what to expect

:::decide
**Which to use:**

| The case… | Write |
| --- | --- |
| Returns a value you know | `expect result == …` |
| Must fail, and the variant matters | `expect fails V` |
| Fails, and you also care what it did before failing | `expect fails V` and `expect performed` or `expect not performed` ([section 14.3](#s14-3)) |
| Has two wrong inputs at once | one test that pins which failure wins |
:::

### Check yourself: failures

A new test, at the end of the coupon step:

```una include="steps/13-wrong-order/src/coupons.una#L59-L61" title="steps/13-wrong-order/src/coupons.una"
test "a small cart with a lowercase code is BelowMinimum"
  do apply_coupon("vip25", cents: 1500)
  expect fails BelowMinimum
```

The cart is under 20.00. Does the test pass?

:::answer Show the answer
No:

```text include="steps/13-wrong-order/expected/commands/test.txt#L6-L8"
test coupons "a small cart with a lowercase code is BelowMinimum" ... FAILED
  src/coupons.una:61: expect fails BelowMinimum
  the `do` line failed with `Unknown("vip25")`
```

Codes are compared exactly, so `vip25` is not `VIP25`, and the code is checked before the amount. The call fails with `Unknown("vip25")`, which is not the variant the test expects. The test of the order of checks, `"the code is checked before the amount"`, states the same rule.
:::

## 14.3 Fakes: `given`, `expect performed` and `expect not performed`

### What a fake is

A pilot trains in a flight simulator before flying a real plane. The simulator answers like the plane: it climbs, it stalls, it can lose an engine on demand. Nothing is at risk, and the same exercise can be run again and again.

Most code worth testing talks to something: a warehouse, a card processor, a mail service. In Una that something is a **capability** ([chapter 12](/learn/capabilities/)), a declared service with operations, and the code that does its work is a **handler** ([section 12.3](/learn/capabilities/#s12-3)). A **fake** is a handler written for tests: it answers like the real service, from values you choose, and touches nothing outside the program. A program installs a handler for one call with `with` ([section 12.4](/learn/capabilities/#s12-4)); a test installs a fake with a `given` line.

### Why a test cannot use a real service

A test must give the same result on every machine and every day. A real mail service sends mail, a real clock moves, and a real warehouse changes its stock. So a test never reaches the host, and every capability its `do` line needs must come from a fake.

Here is a function that needs two services. The warehouse says how many units of a SKU are left, and the mail service sends the buyer a message when the stock runs low:

```una include="steps/14-no-given/src/restock.una#Stock..warn_if_low" title="steps/14-no-given/src/restock.una"
--- The warehouse's stock.
pub capability Stock
  op left(sku: Text) -> Int
    ensures result >= 0

--- The store's mail service.
pub capability Mailer
  op send(to: Text, body: Text) -> Unit

--- The stock below which a SKU runs low, in units.
const low_mark: Int = 3

--- Mails the buyer when a SKU runs low, with fewer than `low_mark` units left. Says whether it did.
pub warn_if_low(sku: Text) -> Bool
  uses @stock: Stock[left]
  uses @mailer: Mailer[send]
=
  const units = @stock.left(sku)
  if units < low_mark
    @mailer.send("buyer@example.invalid", body: "{sku}: {units} left")
    true
  else
    false
```

A test of it calls it with nothing standing in for the warehouse or the mail service:

```una include="steps/14-no-given/src/restock.una#L45-L47" title="steps/14-no-given/src/restock.una"
test "two units left mails the buyer"
  do warn_if_low("LAMP-01")
  expect result
```

`una check .` refuses it, once for each service:

```text include="steps/14-no-given/expected/diagnostics.txt"
error U3001 at src/restock.una:46:6: `warn_if_low` needs `@stock: Stock[left]`, which no `given` line binds
error U3001 at src/restock.una:46:6: `warn_if_low` needs `@mailer: Mailer[send]`, which no `given` line binds
```

Both diagnostics are U3001: `warn_if_low` needs `@stock` and `@mailer`, and nothing in the test provides them. The words `given` and `binds` in the message name the line that would: a `given` line, which installs a fake for one service and is the subject of the next subsection. A test never falls back to a real service. A function that needs a host capability, such as the console, gets a fake of it too ([A fake of a host capability](#a-fake-of-a-host-capability)).

### How to write a fake and install it

#### A `given` line

`given @name = handler(arguments)` installs a handler for one capability binding, for this test only. `@name` is the binding the `do` call's `uses` clause names, such as `@catalog` for `uses @catalog: Catalog[price]`. One `given` line per binding, before the `do` line. The right side names a handler and its arguments: an installation, not any expression.

The next step quotes prices from a catalog service, and has one fake per kind of answer a test needs:

```una include="steps/15-fake-forms/src/quotes.una#CatalogError..quote" title="steps/15-fake-forms/src/quotes.una" caption="the code under test"
--- How the catalog service can fail.
pub kind CatalogError = | CatalogDown

--- Why a quote could not be made.
pub kind QuoteError = NoPrice(sku: Text) | Unavailable

--- The store's catalog, a service on the network.
pub capability Catalog
  op price(sku: Text) -> Option[Int]
    fails CatalogError

--- The price of `quantity` units of a SKU, in cents, as the catalog says today.
pub quote(sku: Text, quantity: Int) -> Int
  uses @catalog: Catalog[price]
  fails QuoteError
=
  const cents = @catalog.price(sku)
    if error fail Unavailable
    if none fail NoPrice(sku)
  cents * quantity
```

#### A fake that always answers the same

```una include="steps/15-fake-forms/src/quotes.una#flat_price" title="steps/15-fake-forms/src/quotes.una"
--- A catalog that gives every SKU the same price.
handler flat_price(cents: Int) for Catalog
  op price(sku) = Some(cents)
```

The handler's parameter, `cents`, is given where it is installed, so each test chooses the price: `given @catalog = flat_price(1990)`.

#### A fake that holds data

```una include="steps/15-fake-forms/src/quotes.una#price_list" title="steps/15-fake-forms/src/quotes.una"
--- A catalog that knows the prices in `prices`, and no others.
handler price_list(prices: Map[Text, Int]) for Catalog
  op price(sku) = prices.get(key: sku)
```

A map ([section 10.4](/learn/collections/#s10-4)) of the prices it knows. A SKU outside the map gives `None`, which is the path where the catalog has no price.

#### A fake that fails

```una include="steps/15-fake-forms/src/quotes.una#catalog_down" title="steps/15-fake-forms/src/quotes.una"
--- A catalog that never answers.
handler catalog_down() for Catalog
  op price(sku) = fail CatalogDown
```

A service that never answers is a case you cannot easily make with a real one. A fake makes it with one line.

#### A fake that decides by its arguments

```una include="steps/15-fake-forms/src/quotes.una#mugs_only" title="steps/15-fake-forms/src/quotes.una"
--- A catalog that decides by the SKU it is asked about: mugs cost 890, and it is down for
--- anything else.
handler mugs_only() for Catalog
  op price(sku) = if sku.starts_with(prefix: "MUG") then Some(890) else fail CatalogDown
```

An operation of a fake can branch on what it receives, so one handler can answer some calls and fail others.

#### A fake of a host capability

A handler may implement a host capability too, such as `Console`. This one prints nothing:

```una include="steps/15-fake-forms/src/quotes.una#quiet" title="steps/15-fake-forms/src/quotes.una"
--- A console that prints nothing: a fake of a host capability.
handler quiet() for Console
  op print(line) = unit
```

With it, a test can run a function that prints, `main` included, without reaching the terminal. A function that holds the console under another name gets the same fake through that name, as [A console held under another name](#a-console-held-under-another-name) shows.

### What the code did: `expect performed`

Each run of a test keeps a **trace**: the list of operations the code performed, in order, each with its arguments and its outcome. Two forms of `expect` read it:

- **`expect performed @mailer.send`** holds when the trace has at least one `send` on the binding `@mailer`, whether it completed or failed.
- **`expect not performed @mailer.send`** holds when it has none.

The binding is the one a `given` line installed, and the operation must exist on its capability. Neither line mentions `result`, so both are checked even when the `do` line failed.

#### Running the fake forms

```una include="steps/15-fake-forms/src/quotes.una#L51-L76" title="steps/15-fake-forms/src/quotes.una" caption="the tests"
test "two lamps at a flat price"
  given @catalog = flat_price(1990)
  do quote("LAMP-01", quantity: 2)
  expect result == 3980
  expect performed @catalog.price

test "a SKU the list does not hold has no price"
  given @catalog = price_list(empty_map().with(key: "LAMP-01", value: 1990))
  do quote("DESK-02", quantity: 1)
  expect fails NoPrice

test "a catalog that does not answer"
  given @catalog = catalog_down()
  do quote("LAMP-01", quantity: 1)
  expect fails Unavailable
  expect performed @catalog.price

test "three mugs from a catalog that knows only mugs"
  given @catalog = mugs_only()
  do quote("MUG-03", quantity: 3)
  expect result == 2670

test "main prints, and nothing reaches the terminal"
  given @console = quiet()
  do main()
  expect performed @console.print
```

```text include="steps/15-fake-forms/expected/commands/test.txt"
$ una test .
test quotes "two lamps at a flat price" ... ok
test quotes "a SKU the list does not hold has no price" ... ok
test quotes "a catalog that does not answer" ... ok
test quotes "three mugs from a catalog that knows only mugs" ... ok
test quotes "main prints, and nothing reaches the terminal" ... ok

5 tests: 5 passed, 0 failed
```

The third test states both what the call returned, a failure, and what it did before failing: it asked the catalog.

### Faking the warehouse and the mail service

This step mails the buyer when a SKU runs low. The warehouse promises, in the `ensures` of its operation, that it never reports fewer than 0 units:

:::steps
```una include="steps/16-fakes/src/restock.una" title="steps/16-fakes/src/restock.una" verified="check, run, test"
module restock

--- A count of units, never below zero.
kind Units = Int where it >= 0

--- The warehouse's stock.
pub capability Stock
  op left(sku: Text) -> Int
    ensures result >= 0

--- The store's mail service.
pub capability Mailer
  op send(to: Text, body: Text) -> Unit

--- The stock below which a SKU runs low, in units.
const low_mark: Int = 3

--- Mails the buyer when a SKU runs low, with fewer than `low_mark` units left. Says whether it did.
pub warn_if_low(sku: Text) -> Bool
  uses @stock: Stock[left]
  uses @mailer: Mailer[send]
=
  const units = @stock.left(sku)
  if units < low_mark
    @mailer.send("buyer@example.invalid", body: "{sku}: {units} left")
    true
  else
    false

--- A fake warehouse that holds `units` of every SKU.
handler flat_stock(units: Units) for Stock
  op left(sku) = units

--- A fake mail service: it accepts every message and delivers none.
handler outbox() for Mailer
  op send(to, body) = unit

pub main() -> Unit
  uses @console: Console[print]
=
  const low = warn_if_low("LAMP-01") with @stock = flat_stock(2), @mailer = outbox()
  const plenty = warn_if_low("DESK-02") with @stock = flat_stock(40), @mailer = outbox()
  @console.print("LAMP-01 warned: {low}, DESK-02 warned: {plenty}")

test "two units left mails the buyer"
  given @stock = flat_stock(2)
  given @mailer = outbox()
  do warn_if_low("LAMP-01")
  expect result
  expect performed @mailer.send

test "forty units left mails nobody"
  given @stock = flat_stock(40)
  given @mailer = outbox()
  do warn_if_low("LAMP-01")
  expect not result
  expect not performed @mailer.send
```

1. **`handler flat_stock(units: Units) for Stock`.** A fake warehouse that holds `units` of every SKU. `Units` is a refined kind ([section 5.3](/learn/contracts/#s5-3)): an `Int` that is never below zero. Its parameter is given where it is installed, so each test sets the stock it needs: `flat_stock(2)`, `flat_stock(40)`.
2. **`handler outbox() for Mailer`.** A fake mail service that accepts every message. It delivers nothing, and it does not need to: the test only needs to know that a message was sent.
3. **`given @stock = flat_stock(2)`.** Installs the handler as `@stock` for this test only, as `with` does for one call in `main`. Every capability the `do` line needs must have a `given` line.
4. **`expect result` and `expect not result`.** `warn_if_low` returns a `Bool`, so `result` is already the condition.
5. **`expect performed @mailer.send`.** This line holds when the trace has at least one `send` on `@mailer`. `expect not performed @mailer.send` holds when it has none.
:::

```text include="steps/16-fakes/expected/commands/test.txt"
$ una test .
test restock "two units left mails the buyer" ... ok
test restock "forty units left mails nobody" ... ok

2 tests: 2 passed, 0 failed
```

### A console held under another name

The dispatch step of [section 12.5](/learn/capabilities/#s12-5) writes its log through `@log`, the console under a name that says what it is for. [Section 12.6](/learn/capabilities/#s12-6) left `dispatch` without a test, since it prints. With a fake console it can have one:

```una include="steps/17-dispatch/src/notices.una#dispatch" title="steps/17-dispatch/src/notices.una"
--- Sends a notice for every shipment and logs each outcome. One failure does not stop the batch.
pub dispatch(shipments: List[Shipment]) -> Unit
  uses @customers: Customers[find]
  uses @mailer: Mailer[send]
  uses @log: Console[print]
=
  for shipment in shipments
    const outcome = attempt notify(shipment)
    @log.print(log_line(shipment, outcome: outcome))
```

This step is the program of section 12.5 with two handlers added, `quiet` and `printed`, and with its tests replaced by the two of this subsection:

```una include="steps/17-dispatch/src/notices.una#quiet..printed" title="steps/17-dispatch/src/notices.una"
--- A console that prints nothing: a fake of a host capability.
handler quiet() for Console
  op print(line) = unit

--- A mail service for a developer's machine: it prints each message instead of sending it.
handler printed(prefix: Text) for Mailer
  uses @console: Console[print]
  op send(to, subject, body) = @console.print("{prefix} to {to}: {subject}")
```

A `given` line names the binding of the function's header, not its capability. `dispatch` holds the console as `@log`, so its test installs the fake console with `given @log = quiet()`:

```una include="steps/17-dispatch/src/notices.una#L137-L143" title="steps/17-dispatch/src/notices.una"
test "a skipped shipment still writes a log line"
  given @customers = directory(sample_customers())
  given @mailer = mail_down()
  given @log = quiet()
  do dispatch([Shipment(order: "A-1005", customer: "C-17", carrier: "Rapida")])
  expect performed @log.print
  expect performed @mailer.send
```

The mail service never answers, so `notify` fails for the one shipment, and `attempt` keeps that failure as a value. `dispatch` itself does not fail, so the test has no `expect fails` line. `expect performed @mailer.send` shows that the mail service was asked, and `expect performed @log.print` that the log was written even though the mail failed.

#### A fake with capabilities of its own

`printed` is the mail service of [section 12.3](/learn/capabilities/#a-handler-with-capabilities-of-its-own) that prints each message instead of sending it, so it holds the console itself. A fake's own `uses` come from the `given` lines above it. In this test, `given @console = quiet()` comes first, and `printed` takes its console from it:

```una include="steps/17-dispatch/src/notices.una#L145-L151" title="steps/17-dispatch/src/notices.una"
test "a notice goes out through a mail service that prints"
  given @customers = directory(sample_customers())
  given @console = quiet()
  given @mailer = printed("[mail]")
  do notify(Shipment(order: "A-1001", customer: "C-17", carrier: "Parcelo"))
  expect result == "customer17@example.invalid"
  expect performed @console.print
```

So the order of the `given` lines matters here. With `given @mailer = printed("[mail]")` first, no `given` line above it binds `@console`, and Una refuses the test with U3014: `printed` would need the host's console, which a test never uses.

```text include="steps/17-dispatch/expected/commands/test.txt"
$ una test .
test notices "a skipped shipment still writes a log line" ... ok
test notices "a notice goes out through a mail service that prints" ... ok

2 tests: 2 passed, 0 failed
```

### An order line that never reaches the inventory

The order intake of [section 7.7](/learn/failure/#s7-7) read its stock from a function, `on_hand`. In a store, the stock lives in a service. This step replaces that function with the inventory service of [section 12.3](/learn/capabilities/#recovering-with-a-default-from-a-service): the same `Inventory` capability, the same failure kind, `StoreError`, and the same two handlers, `warehouse` and `offline`. Here `StoreError` and `Inventory` are declared `pub`, since the public functions of the module use them.

```una include="steps/18-order-intake/src/orders.una#StoreError..Inventory" title="steps/18-order-intake/src/orders.una"
--- How the inventory service can fail.
pub kind StoreError = | Timeout

--- The inventory service: how many units of a SKU are on hand, or `None` for a SKU it does not
--- stock.
pub capability Inventory
  op on_hand(sku: Text) -> Option[Int]
    fails StoreError
```

```una include="steps/18-order-intake/src/orders.una#warehouse..offline" title="steps/18-order-intake/src/orders.una"
--- An inventory held in memory: the units on hand of each SKU.
handler warehouse(stock: Map[Text, Int]) for Inventory
  op on_hand(sku) = stock.get(key: sku)

--- An inventory that never answers.
handler offline() for Inventory
  op on_hand(sku) = fail Timeout
```

`Order`, `OrderError` and `parse_order` are those of section 7.7, unchanged. The rest changes in three places:

- **`check_stock` asks the service.** It calls `@inventory.on_hand` where 7.7 called `on_hand`, so it declares `uses @inventory: Inventory[on_hand]`. So does `accept`, which calls it, since a caller holds at least what its callees use ([section 12.1](/learn/capabilities/#s12-1)).
- **`Unavailable` means that the inventory did not answer.** It still carries the SKU, and `reason` now says "the inventory did not answer about" that SKU.
- **A batch function replaces `report`.** `process` runs every line of a batch and keeps each outcome with `attempt`, so one bad line does not stop the others. `describe` writes the report line of one outcome, and `main` runs the batch.

```una include="steps/18-order-intake/src/orders.una#check_stock..process" title="steps/18-order-intake/src/orders.una"
--- Confirms that the inventory holds enough units of the order's SKU.
pub check_stock(order: Order) -> Order
  uses @inventory: Inventory[on_hand]
  fails OrderError
=
  const left = @inventory.on_hand(order.sku)
    if error fail Unavailable(sku: order.sku)
    if none fail UnknownSku(sku: order.sku)
  if order.quantity > left
    fail OutOfStock(sku: order.sku, wanted: order.quantity, left: left)
  else
    order

--- One line, from text to an order that can be shipped.
pub accept(line: Text) -> Order
  uses @inventory: Inventory[on_hand]
  fails OrderError
=
  const order = parse_order(line)
    if error pass
  check_stock(order)
    if error pass

--- Every line, accepted or rejected: one bad line does not stop the batch.
pub process(lines: List[Text]) -> List[Result[Order, OrderError]]
  uses @inventory: Inventory[on_hand]
=
  var results: List[Result[Order, OrderError]] = []
  for line in lines
    const outcome = attempt accept(line)
    results = results.append(item: outcome)
  results
```

`accept` parses the line first, then asks the inventory. A malformed line must be rejected before anyone is asked about stock. A test can state that order of the steps:

```una include="steps/18-order-intake/src/orders.una#L114-L118" title="steps/18-order-intake/src/orders.una"
test "a malformed line never reaches the inventory"
  given @inventory = offline()
  do accept("LAMP-01")
  expect fails Malformed
  expect not performed @inventory.on_hand
```

`expect fails Malformed` says what the caller sees. `expect not performed @inventory.on_hand` says what the code did not do: it never asked the inventory. The fake is `offline()` on purpose. Had the code asked it, the call would have failed with `Unavailable`, and the first line would fail too. The test of a quantity that is not a number states the same order:

```una include="steps/18-order-intake/src/orders.una#L130-L134" title="steps/18-order-intake/src/orders.una"
test "a quantity that is not a number is BadQuantity, before the inventory is asked"
  given @inventory = offline()
  do accept("LAMP-01, two")
  expect fails BadQuantity
  expect not performed @inventory.on_hand
```

The other tests of the step cover the paths that reach the inventory: a line in stock, too many units, an inventory that does not answer, and a SKU it does not know:

```text include="steps/18-order-intake/expected/commands/test.txt#L2-L9"
test orders "a line in stock is accepted" ... ok
test orders "too many units are out of stock" ... ok
test orders "a malformed line never reaches the inventory" ... ok
test orders "an inventory that does not answer is Unavailable" ... ok
test orders "a SKU the inventory does not know is UnknownSku" ... ok
test orders "a quantity that is not a number is BadQuantity, before the inventory is asked" ... ok

6 tests: 6 passed, 0 failed
```

### A fallback, tested with fakes

The product page of [section 12.3](/learn/capabilities/#recovering-with-a-default-from-a-service) must offer a number even when the inventory does not answer, so `orderable` turns every failure into 0:

```una include="steps/19-orderable/src/orderable.una#orderable" title="steps/19-orderable/src/orderable.una"
--- How many units of a SKU a customer may order on the product page. The page must show a
--- number even when the inventory does not answer, and must never promise stock it cannot
--- confirm, so a failure and an unknown SKU both give 0.
orderable(sku: Text) -> Int
  uses @inventory: Inventory[on_hand]
=
  const units = @inventory.on_hand(sku)
    if error use None
    if none use 0
  units
```

A fallback is a path like any other, and it is easy to break without noticing: the page still shows a number. This step is the package of section 12.3 with two tests added. Its fakes are the handlers of section 12.3, `warehouse` and `offline`, and each test reaches one fallback:

```una include="steps/19-orderable/src/orderable.una#L43-L52" title="steps/19-orderable/src/orderable.una"
test "an unknown SKU offers 0"
  given @inventory = warehouse(empty_map().with(key: "LAMP-01", value: 4))
  do orderable("CHAIR-09")
  expect result == 0

test "an inventory that does not answer offers 0, and does not fail"
  given @inventory = offline()
  do orderable("LAMP-01")
  expect result == 0
  expect performed @inventory.on_hand
```

```text include="steps/19-orderable/expected/commands/test.txt#L2-L5"
test orderable "an unknown SKU offers 0" ... ok
test orderable "an inventory that does not answer offers 0, and does not fail" ... ok

2 tests: 2 passed, 0 failed
```

The second test has no `expect fails` line, and passes: the clause `if error use None` turns the inventory's failure into a value, so no failure leaves `orderable`. `expect performed @inventory.on_hand` shows that the inventory was asked, so the 0 comes from the fallback. If a later change let the failure through, this test would fail and name it.

### How fakes behave

#### Fakes are checked too

A fake is a handler, and the verifier checks every handler against the operations it implements. Give `flat_stock` a plain `Int` instead of `Units`, the count that is never below zero:

```diff include="steps/16-fakes..steps/20-dishonest-fake:src/restock.una" context="1" title="src/restock.una"
--- a/src/restock.una
+++ b/src/restock.una
@@ -30,3 +30,3 @@
 --- A fake warehouse that holds `units` of every SKU.
-handler flat_stock(units: Units) for Stock
+handler flat_stock(units: Int) for Stock
   op left(sku) = units
```

```text include="steps/20-dishonest-fake/expected/rendered.txt#L1,L18"
[U5001] Error: postcondition of `left` is refuted
    │ Note 2: counterexample: result = -1, units = -1
```

The counterexample, `units = -1`, is a warehouse no real store has. A test that passed against it would show nothing about the real one. Una rejects the fake before any test runs, so every fake keeps the promises that the code under test relies on.

#### A failure nobody expected

`expect performed` runs even when the `do` line failed, but the failure still has to be expected. Here is the test of the catalog that does not answer, without its `expect fails` line:

```una include="steps/21-unexpected-failure/src/quotes.una#L78-L81" title="steps/21-unexpected-failure/src/quotes.una"
test "a catalog that does not answer was asked"
  given @catalog = catalog_down()
  do quote("LAMP-01", quantity: 1)
  expect performed @catalog.price
```

```text include="steps/21-unexpected-failure/expected/commands/test.txt#L7-L8"
test quotes "a catalog that does not answer was asked" ... FAILED
  the `do` line failed with `Unavailable`, and no `expect fails` line expects a failure
```

The report names the failure, and says that no `expect fails` line expects it. Add `expect fails Unavailable`, and the test passes.

#### What `expect performed` does not say

`expect performed` says that an operation ran, not how often or with which arguments. When those matter, return them: a value the test can compare is the clearest evidence. `una --json test .` also lists every operation with its arguments, in the `trace` of each test, whose fields [For agents](#for-agents) names.

#### A fake holds no state

> [!NOTE]
> A handler holds no state between operations: `outbox` cannot count the messages it was given, and a fake cannot fail once and then answer. Each `given` line installs a fresh copy of the handler, and each test runs in a fresh machine, so no test sees what another did.

### Which fake to write

:::decide
**Which to use:**

| The test needs a service that… | Write a handler that… |
| --- | --- |
| Answers, and the answer does not matter | returns a fixed value, or `unit` |
| Answers with a value the test chooses | takes it as a parameter, such as `flat_price(1990)` |
| Knows some data and not other data | takes a map or a list, such as `price_list(…)` |
| Does not answer | fails, such as `catalog_down()` |
| Answers some calls and refuses others | branches on its arguments, such as `card(limit: 10000)` in [section 14.5](#s14-5) |
| Must not be reached at all | fails, such as `offline()`, and `expect not performed` |
:::

### Check yourself: fakes

The restock step gains a test with exactly 3 units left:

```una include="steps/22-three-units/src/restock.una#L59-L63" title="steps/22-three-units/src/restock.una"
test "three units left mails the buyer"
  given @stock = flat_stock(3)
  given @mailer = outbox()
  do warn_if_low("LAMP-01")
  expect performed @mailer.send
```

Does it pass?

:::answer Show the answer
No:

```text include="steps/22-three-units/expected/commands/test.txt#L4-L6"
test restock "three units left mails the buyer" ... FAILED
  src/restock.una:63: expect performed @mailer.send
  the trace has no `@mailer.send`
```

`warn_if_low` mails when fewer than `low_mark` units are left, `units < low_mark`, and `low_mark` is 3, so 3 units send nothing, and the trace has no `send`. The fake did its job: it gave the stock the test chose, and the trace shows what the code did with it. A boundary like this one is where tests earn their place.
:::

## 14.4 What the verifier proves, and what tests show

### Two kinds of evidence

A contract ([chapter 5](/learn/contracts/)) and a test both state what a function must do, and Una checks both. [A contract or a test](/learn/contracts/#a-contract-or-a-test), in section 5.2, compared them in a table. This section shows the difference on real bugs:

- A **contract**, `requires` and `ensures` in the header, is proven by the verifier for every input that meets `requires`, before the program runs. It states a rule, such as "the fee is never above 4.90".
- A **test** is checked by running the code on one input. It states one exact case, such as "an order of 49.99 pays 4.90".

Neither is weaker. A contract covers inputs no one thought to try. A test states the exact answer, which a contract that gives a range does not.

### Why one kind is not enough

Take the store's shipping fee: 4.90, and free from 50.00 on. The rule comes from the store's terms, so the step records it as a requirement and ties the contract to it with `derived from`, as [section 5.5](/learn/contracts/#s5-5) teaches:

```una include="steps/23-contracts/src/shipping.una" title="steps/23-contracts/src/shipping.una" verified="check, run, test"
module shipping

requirement SHIPPING_1
  text "Orders of 50.00 or more ship for free"
  source policy "Store terms, section 4"
  owner checkout
  status active

--- The shipping fee of an order, in cents: 4.90, and nothing from 50.00 on.
pub shipping_fee(subtotal: Int) -> Int
  ensures result >= 0 and result <= 490
  ensures subtotal >= 5000 implies result == 0
  derived from SHIPPING_1
=
  if subtotal >= 5000 then 0 else 490

pub main() -> Unit
  uses @console: Console[print]
=
  @console.print("49.99 pays {shipping_fee(4999)}, 50.00 pays {shipping_fee(5000)}")

test "an order of 49.99 pays 4.90"
  do shipping_fee(4999)
  expect result == 490

test "an order of exactly 50.00 ships for free"
  do shipping_fee(5000)
  expect result == 0
```

Now compare two bugs.

#### A bug the verifier catches: off by one

In the first, the threshold is off by one, `>` instead of `>=`:

```diff include="steps/23-contracts..steps/24-off-by-one:src/shipping.una" context="0" title="src/shipping.una"
--- a/src/shipping.una
+++ b/src/shipping.una
@@ -15 +15 @@
-  if subtotal >= 5000 then 0 else 490
+  if subtotal > 5000 then 0 else 490
```

```text include="steps/24-off-by-one/expected/diagnostics.txt"
error U5001 at src/shipping.una:15:34: postcondition of `shipping_fee` is refuted
  counterexample: result = 490, subtotal = 5000
```

The verifier rejects it before anything runs, and its counterexample, `subtotal = 5000`, is exactly the order the bug charges.

#### A bug only a test catches: a dropped zero

In the second bug, a zero is missing from the fee:

```diff include="steps/23-contracts..steps/25-dropped-zero:src/shipping.una" context="0" title="src/shipping.una"
--- a/src/shipping.una
+++ b/src/shipping.una
@@ -15 +15 @@
-  if subtotal >= 5000 then 0 else 490
+  if subtotal >= 5000 then 0 else 49
```

The package checks clean: 49 cents is between 0 and 490, so every promise still holds. Only the test sees it:

```text include="steps/25-dropped-zero/expected/commands/test.txt"
$ una test .
test shipping "an order of 49.99 pays 4.90" ... FAILED
  src/shipping.una:24: expect result == 490
  it is false, with `result` = `49`
test shipping "an order of exactly 50.00 ships for free" ... ok

2 tests: 1 passed, 1 failed
```

The contract states a range, and the test states one exact value. Neither replaces the other.

### The parts of the shipping rule

:::steps
1. **`requirement SHIPPING_1`.** The rule in words, where it came from, and who answers for it ([section 5.5](/learn/contracts/#s5-5)).
2. **`ensures`.** Two promises, proven for every `subtotal`: the fee is between 0 and 4.90, and an order of 50.00 or more pays nothing.
3. **`derived from SHIPPING_1`.** Ties the contract to the requirement.
4. **The tests.** Two chosen cases, one on each side of the threshold: 49.99 pays 4.90, and exactly 50.00 pays nothing.
:::

### How proofs and tests work together

#### `una test` proves before it runs

`una test .` checks the package first, proofs included. A bug that breaks a contract therefore stops every test of the package: the verifier reports it, with a counterexample, and nothing runs. A bug that keeps every contract reaches the tests, which are the only check left.

#### A counterexample becomes a test

The counterexample of the off-by-one bug, `subtotal = 5000`, is the order of the second test, "an order of exactly 50.00 ships for free". [From a counterexample to a test](/learn/contracts/#from-a-counterexample-to-a-test), in section 5.2, keeps such a case as a test. The proof already covers it; the test shows a reader the edge the rule turns on, in the words of a real order.

#### What each one covers

A contract covers every input that meets `requires`, but only the facts it states, and only when the function returns. A loop written `for until ... decreases` is proven to end, but a recursion is never checked to end. A test covers one input, but states the whole answer, and with fakes, the effects. So write the rule as a contract, and add a test at each edge of the rule, such as each side of a threshold, and for each exact value a reader should see.

### Choosing a contract or a test

:::decide
**Which to use:**

| You want to… | Use |
| --- | --- |
| A rule that must hold for every input that meets `requires`, such as a bound or a threshold | `ensures` in the header, proven by `una check` |
| A precondition that callers must meet | `requires` |
| An exact value for a case a reader should see | a `test` with `expect result == …` |
| A failure path | a `test` with `expect fails` |
| What a call did, or did not do, to a service | a `test` with fakes and `expect performed` |
| Where a rule came from | a `requirement` and `derived from` ([section 5.5](/learn/contracts/#s5-5)) |
:::

### Check yourself: proofs and tests

A third bug: the fee becomes 5.00 instead of 4.90.

```diff include="steps/23-contracts..steps/26-fee-500:src/shipping.una" context="0" title="src/shipping.una"
--- a/src/shipping.una
+++ b/src/shipping.una
@@ -15 +15 @@
-  if subtotal >= 5000 then 0 else 490
+  if subtotal >= 5000 then 0 else 500
```

Which catches it first: `una check`, or the test `"an order of 49.99 pays 4.90"`?

:::answer Show the answer
`una check`, before any test runs:

```text include="steps/26-fee-500/expected/diagnostics.txt"
error U5001 at src/shipping.una:15:35: postcondition of `shipping_fee` is refuted
  counterexample: result = 500, subtotal = 4999
```

500 is above the bound of the first `ensures`, `result <= 490`, so the verifier refutes it, with an order of 49.99 as the counterexample. The contract catches it because it writes 490 apart from the body: it restates the store's terms, and a fee changed in the body breaks it. With one module constant for both, the change would move the contract too, and only the test would see it. Here the test would see it as well, but `una test` checks the package first and runs nothing when it does not check. A bug that breaks a contract is caught for every input that meets `requires`; a bug that stays inside the contract, like the dropped zero, needs a test.
:::

## 14.5 Day-to-day: checkout

### What the checkout must do

Now the program from the start of the chapter. A checkout takes a cart and an email address. It reserves the units of every line in the warehouse, charges the card for the total, and mails a receipt. Three services, each a capability, and each step can fail. Each part below says what it is for, and how the tests of [section 14.6](#s14-6) reach it.

### The kinds and the services

```una include="day-to-day/src/checkout.una#L1-L27" title="day-to-day/src/checkout.una" caption="the kinds and the services"
module checkout

--- One line of a cart: a SKU, how many units, and the price of one unit in cents.
pub kind Line
  sku: Text
  quantity: Nat
  unit_cents: Nat

--- Why a checkout did not go through.
pub kind CheckoutError = EmptyCart | OutOfStock(sku: Text) | Declined(cents: Int) | PaymentDown

--- How the card processor can fail.
pub kind PaymentError = Refused | Unreachable

--- The warehouse. `reserve` holds units for an order and says whether it could.
pub capability Inventory
  op reserve(sku: Text, quantity: Int) -> Bool
  op release(sku: Text, quantity: Int) -> Unit

--- The card processor. A charge gives the processor's reference for the payment.
pub capability Payments
  op charge(cents: Int) -> Text
    fails PaymentError

--- The store's mail service.
pub capability Mailer
  op send(to: Text, body: Text) -> Unit
```

`CheckoutError` is what the caller sees. `PaymentError` is what the card processor says, and the checkout translates it: a refused card becomes `Declined`, with the amount, and a processor that does not answer becomes `PaymentDown`.

`reserve` returns a `Bool` instead of failing. A warehouse that says "not enough units" has answered the question, and the checkout decides what that means for the order. A failure is kept for the case where a service cannot answer at all, as `Unreachable` is for the card processor. Each service is its own capability, so each test can fake one of them without touching the others, and a header shows which of them a function needs.

### The total, a pure step

`shipping_fee` is the function of [section 14.4](#why-one-kind-is-not-enough), with its contract and without the requirement, and with its two amounts named once, as module constants: in a program that grows, the store's terms then live in one place, and a change of terms is a change of two lines. Its contract now reads the same constants as its body, so a changed fee moves both, and the contract no longer catches it on its own as in [Check yourself](#check-yourself-proofs-and-tests); the test "a cart under 50.00 pays shipping" pins the exact amount instead. `total` adds the lines and the fee. A line's `quantity` and `unit_cents` are `Nat`s ([section 5.3](/learn/contracts/#s5-3)), so a line cannot carry a negative amount into the charge. The running `subtotal` is a `Nat` too: a loop keeps only the facts its variables' types state ([section 9.3](/learn/loops/#s9-3)), and this one is what lets the verifier prove `ensures result >= 0`. `total` performs no operation, so its tests need no fakes.

```una include="day-to-day/src/checkout.una#shipping_fee..total" title="day-to-day/src/checkout.una"
--- The shipping fee in cents: `fee_cents`, and nothing from `free_from` on.
pub shipping_fee(subtotal: Int) -> Int
  ensures result >= 0 and result <= fee_cents
  ensures subtotal >= free_from implies result == 0
=
  if subtotal >= free_from then 0 else fee_cents

--- What the customer pays for a cart, shipping included.
pub total(lines: List[Line]) -> Int
  ensures result >= 0
=
  var subtotal: Nat = 0
  for line in lines
    subtotal = subtotal + line.quantity * line.unit_cents
  subtotal + shipping_fee(subtotal)
```

### Reserving and releasing

Two private helpers, one for each direction. `reserve_all` fails at the first line the warehouse cannot hold. Private functions may leave their `uses` and `fails` to inference, but these two declare them, so each helper's effects can be read where it is defined.

```una include="day-to-day/src/checkout.una#reserve_all..release_all" title="day-to-day/src/checkout.una"
--- Reserves the units of every line, and fails at the first line the warehouse cannot hold.
reserve_all(lines: List[Line]) -> Unit
  uses @inventory: Inventory[reserve]
  fails CheckoutError
=
  for line in lines
    const held = @inventory.reserve(line.sku, quantity: line.quantity)
    if not held
      fail OutOfStock(sku: line.sku)

--- Hands the units of every line back to the warehouse.
release_all(lines: List[Line]) -> Unit
  uses @inventory: Inventory[release]
=
  for line in lines
    @inventory.release(line.sku, quantity: line.quantity)
```

### The checkout

An empty cart fails before any service is asked. Then the stock is reserved, and `attempt` keeps the outcome of the charge as a value, a `Result` that is `Ok` or `Err` ([chapter 7](/learn/failure/#s7-4)), so the checkout can clean up before it fails: when the card is refused or the processor does not answer, the units go back to the warehouse.

```una include="day-to-day/src/checkout.una#checkout" title="day-to-day/src/checkout.una"
--- Reserves the cart, charges the card, and mails a receipt. Gives the payment's reference.
pub checkout(lines: List[Line], email: Text) -> Text
  uses @inventory: Inventory[reserve, release]
  uses @payments: Payments[charge]
  uses @mailer: Mailer[send]
  fails CheckoutError
=
  if lines.len == 0
    fail EmptyCart
  else
    reserve_all(lines)
      if error pass
    const cents = total(lines)
    const charged = attempt @payments.charge(cents)
    when charged
      is Ok(reference) ->
        @mailer.send(email, body: "Paid {cents} cents. Reference {reference}.")
        reference
      is Err(problem) ->
        release_all(lines)
        when problem
          is Refused -> fail Declined(cents)
          is Unreachable -> fail PaymentDown
```

Step by step:

- `reserve_all(lines)` fails with `CheckoutError`, the checkout's own kind, so `if error pass` hands an `OutOfStock` to the caller unchanged.
- A handling clause does not fit the charge: `if error fail Declined(cents)` would leave the function at once, with the units still reserved, and could not tell `Refused` from `Unreachable`. `attempt` keeps the outcome as a value instead, so the `Err` arm can call `release_all` first, then fail.
- In the `Err` arm, a `when` on the processor's failure picks the checkout's variant: `Refused` becomes `Declined(cents)`, and `Unreachable` becomes `PaymentDown`.
- In the `Ok` arm, the receipt is mailed, and the processor's reference is the checkout's result.

The order of the statements is the order of the effects: reserve, charge, then mail. The tests in [section 14.6](#s14-6) pin that order down.

### The log

`describe` turns an outcome into a line of the store's log, and `reason` gives each failure its words. Neither performs an operation.

```una include="day-to-day/src/checkout.una#describe..reason" title="day-to-day/src/checkout.una"
--- What the store's log says about a checkout.
pub describe(outcome: Result[Text, CheckoutError]) -> Text
=
  when outcome
    is Ok(reference) -> "paid, reference {reference}"
    is Err(problem) -> reason(problem)

reason(problem: CheckoutError) -> Text
=
  when problem
    is EmptyCart -> "the cart is empty"
    is OutOfStock(sku) -> "not enough {sku} in stock"
    is Declined(cents) -> "the card was declined for {cents} cents"
    is PaymentDown -> "the card processor did not answer"
```

### The fakes

One handler per behavior a test needs, as in [Which fake to write](#which-fake-to-write): a warehouse with a given stock, a card processor with a limit, one that never answers, and a mail service that accepts everything. Each fits on a line or two. The parameters choose the case: `card(limit: 10000)` approves a cart of 44.70 and refuses one of 249.00, so one handler covers both outcomes, and each test shows its limit next to its cart.

```una include="day-to-day/src/checkout.una#shelf..outbox" title="day-to-day/src/checkout.una"
--- A fake warehouse that holds the units in `stock`.
handler shelf(stock: Map[Text, Int]) for Inventory
  op reserve(sku, quantity) = stock.get(key: sku).or_else(default: 0) >= quantity
  op release(sku, quantity) = unit

--- A fake card processor that accepts every charge up to `limit` cents.
handler card(limit: Int) for Payments
  op charge(cents) = if cents <= limit then "PAY-{cents}" else fail Refused

--- A fake card processor that never answers.
handler processor_down() for Payments
  op charge(cents) = fail Unreachable

--- A fake mail service: it accepts every message and delivers none.
handler outbox() for Mailer
  op send(to, body) = unit
```

### Running it

`main` installs the same fakes with `with`, and runs four carts: two lamps, two desks when one is in stock, one desk over the card's limit, and an empty cart. In a real store, the handlers would call the warehouse, the card processor and the mail server; the checkout itself would not change.

```una include="day-to-day/src/checkout.una#main" title="day-to-day/src/checkout.una"
pub main() -> Unit
  uses @console: Console[print]
=
  const stock = empty_map().with(key: "LAMP-01", value: 4).with(key: "DESK-02", value: 1)
  const lamps = [Line(sku: "LAMP-01", quantity: 2, unit_cents: 1990)]
  const two_desks = [Line(sku: "DESK-02", quantity: 2, unit_cents: 24900)]
  const one_desk = [Line(sku: "DESK-02", quantity: 1, unit_cents: 24900)]
  const empty: List[Line] = []
  for cart in [lamps, two_desks, one_desk, empty]
    const outcome = attempt checkout(cart,
      email: "buyer@example.invalid"
    ) with @inventory = shelf(stock), @payments = card(limit: 10000), @mailer = outbox()
    @console.print(describe(outcome))
```

One `with` clause binds the three services, separated by commas, for the call it ends. `main` itself holds only `@console`, so the checkout can reach no other service than the ones installed there.

`una run .` prints the log shown in [What you'll build](#what-youll-build).

> [!WARNING]
> One path is still wrong. When the first line of a cart is reserved and the second is out of stock, the checkout fails without releasing the first. No test covers that case yet, so `una test .` passes. [Exercise 3](#exercise-3-put-back-what-was-reserved) writes the test that exposes it, then fixes the code.

### The whole program

The whole file, to read in one piece or to copy:

```una include="day-to-day/src/checkout.una" title="day-to-day/src/checkout.una" caption="the whole program" verified="check, run, test"
module checkout

--- One line of a cart: a SKU, how many units, and the price of one unit in cents.
pub kind Line
  sku: Text
  quantity: Nat
  unit_cents: Nat

--- Why a checkout did not go through.
pub kind CheckoutError = EmptyCart | OutOfStock(sku: Text) | Declined(cents: Int) | PaymentDown

--- How the card processor can fail.
pub kind PaymentError = Refused | Unreachable

--- The warehouse. `reserve` holds units for an order and says whether it could.
pub capability Inventory
  op reserve(sku: Text, quantity: Int) -> Bool
  op release(sku: Text, quantity: Int) -> Unit

--- The card processor. A charge gives the processor's reference for the payment.
pub capability Payments
  op charge(cents: Int) -> Text
    fails PaymentError

--- The store's mail service.
pub capability Mailer
  op send(to: Text, body: Text) -> Unit

--- The shipping fee below `free_from`, in cents: 4.90.
const fee_cents: Int = 490

--- The subtotal, in cents, from which an order ships for free: 50.00.
const free_from: Int = 5000

--- The shipping fee in cents: `fee_cents`, and nothing from `free_from` on.
pub shipping_fee(subtotal: Int) -> Int
  ensures result >= 0 and result <= fee_cents
  ensures subtotal >= free_from implies result == 0
=
  if subtotal >= free_from then 0 else fee_cents

--- What the customer pays for a cart, shipping included.
pub total(lines: List[Line]) -> Int
  ensures result >= 0
=
  var subtotal: Nat = 0
  for line in lines
    subtotal = subtotal + line.quantity * line.unit_cents
  subtotal + shipping_fee(subtotal)

--- Reserves the units of every line, and fails at the first line the warehouse cannot hold.
reserve_all(lines: List[Line]) -> Unit
  uses @inventory: Inventory[reserve]
  fails CheckoutError
=
  for line in lines
    const held = @inventory.reserve(line.sku, quantity: line.quantity)
    if not held
      fail OutOfStock(sku: line.sku)

--- Hands the units of every line back to the warehouse.
release_all(lines: List[Line]) -> Unit
  uses @inventory: Inventory[release]
=
  for line in lines
    @inventory.release(line.sku, quantity: line.quantity)

--- Reserves the cart, charges the card, and mails a receipt. Gives the payment's reference.
pub checkout(lines: List[Line], email: Text) -> Text
  uses @inventory: Inventory[reserve, release]
  uses @payments: Payments[charge]
  uses @mailer: Mailer[send]
  fails CheckoutError
=
  if lines.len == 0
    fail EmptyCart
  else
    reserve_all(lines)
      if error pass
    const cents = total(lines)
    const charged = attempt @payments.charge(cents)
    when charged
      is Ok(reference) ->
        @mailer.send(email, body: "Paid {cents} cents. Reference {reference}.")
        reference
      is Err(problem) ->
        release_all(lines)
        when problem
          is Refused -> fail Declined(cents)
          is Unreachable -> fail PaymentDown

--- What the store's log says about a checkout.
pub describe(outcome: Result[Text, CheckoutError]) -> Text
=
  when outcome
    is Ok(reference) -> "paid, reference {reference}"
    is Err(problem) -> reason(problem)

reason(problem: CheckoutError) -> Text
=
  when problem
    is EmptyCart -> "the cart is empty"
    is OutOfStock(sku) -> "not enough {sku} in stock"
    is Declined(cents) -> "the card was declined for {cents} cents"
    is PaymentDown -> "the card processor did not answer"

--- A fake warehouse that holds the units in `stock`.
handler shelf(stock: Map[Text, Int]) for Inventory
  op reserve(sku, quantity) = stock.get(key: sku).or_else(default: 0) >= quantity
  op release(sku, quantity) = unit

--- A fake card processor that accepts every charge up to `limit` cents.
handler card(limit: Int) for Payments
  op charge(cents) = if cents <= limit then "PAY-{cents}" else fail Refused

--- A fake card processor that never answers.
handler processor_down() for Payments
  op charge(cents) = fail Unreachable

--- A fake mail service: it accepts every message and delivers none.
handler outbox() for Mailer
  op send(to, body) = unit

pub main() -> Unit
  uses @console: Console[print]
=
  const stock = empty_map().with(key: "LAMP-01", value: 4).with(key: "DESK-02", value: 1)
  const lamps = [Line(sku: "LAMP-01", quantity: 2, unit_cents: 1990)]
  const two_desks = [Line(sku: "DESK-02", quantity: 2, unit_cents: 24900)]
  const one_desk = [Line(sku: "DESK-02", quantity: 1, unit_cents: 24900)]
  const empty: List[Line] = []
  for cart in [lamps, two_desks, one_desk, empty]
    const outcome = attempt checkout(cart,
      email: "buyer@example.invalid"
    ) with @inventory = shelf(stock), @payments = card(limit: 10000), @mailer = outbox()
    @console.print(describe(outcome))

test "a cart under 50.00 pays shipping"
  do total([Line(sku: "MUG-03", quantity: 1, unit_cents: 4999)])
  expect result == 5489

test "a cart of two lamps is charged and mailed"
  given @inventory = shelf(empty_map().with(key: "LAMP-01", value: 4))
  given @payments = card(limit: 10000)
  given @mailer = outbox()
  do checkout([Line(sku: "LAMP-01", quantity: 2, unit_cents: 1990)], email: "buyer@example.invalid")
  expect result == "PAY-4470"
  expect performed @mailer.send

test "an empty cart asks nobody anything"
  given @inventory = shelf(empty_map())
  given @payments = processor_down()
  given @mailer = outbox()
  do checkout([], email: "buyer@example.invalid")
  expect fails EmptyCart
  expect not performed @inventory.reserve
  expect not performed @payments.charge
  expect not performed @mailer.send

test "a cart the warehouse cannot hold is never charged"
  given @inventory = shelf(empty_map().with(key: "DESK-02", value: 1))
  given @payments = card(limit: 100000)
  given @mailer = outbox()
  do checkout([Line(sku: "DESK-02", quantity: 2, unit_cents: 24900)],
    email: "buyer@example.invalid"
  )
  expect fails OutOfStock
  expect not performed @payments.charge

test "a declined card releases the stock and mails nothing"
  given @inventory = shelf(empty_map().with(key: "DESK-02", value: 1))
  given @payments = card(limit: 10000)
  given @mailer = outbox()
  do checkout([Line(sku: "DESK-02", quantity: 1, unit_cents: 24900)],
    email: "buyer@example.invalid"
  )
  expect fails Declined
  expect performed @inventory.release
  expect not performed @mailer.send

test "a card processor that does not answer is PaymentDown"
  given @inventory = shelf(empty_map().with(key: "LAMP-01", value: 4))
  given @payments = processor_down()
  given @mailer = outbox()
  do checkout([Line(sku: "LAMP-01", quantity: 2, unit_cents: 1990)], email: "buyer@example.invalid")
  expect fails PaymentDown
  expect performed @inventory.release
```

## 14.6 Testing it

### One test per path

Each test covers one path through `checkout`, and each states both the outcome and the effects that matter for that path:

```una include="day-to-day/src/checkout.una#L138-L187" title="day-to-day/src/checkout.una" caption="the tests"
test "a cart under 50.00 pays shipping"
  do total([Line(sku: "MUG-03", quantity: 1, unit_cents: 4999)])
  expect result == 5489

test "a cart of two lamps is charged and mailed"
  given @inventory = shelf(empty_map().with(key: "LAMP-01", value: 4))
  given @payments = card(limit: 10000)
  given @mailer = outbox()
  do checkout([Line(sku: "LAMP-01", quantity: 2, unit_cents: 1990)], email: "buyer@example.invalid")
  expect result == "PAY-4470"
  expect performed @mailer.send

test "an empty cart asks nobody anything"
  given @inventory = shelf(empty_map())
  given @payments = processor_down()
  given @mailer = outbox()
  do checkout([], email: "buyer@example.invalid")
  expect fails EmptyCart
  expect not performed @inventory.reserve
  expect not performed @payments.charge
  expect not performed @mailer.send

test "a cart the warehouse cannot hold is never charged"
  given @inventory = shelf(empty_map().with(key: "DESK-02", value: 1))
  given @payments = card(limit: 100000)
  given @mailer = outbox()
  do checkout([Line(sku: "DESK-02", quantity: 2, unit_cents: 24900)],
    email: "buyer@example.invalid"
  )
  expect fails OutOfStock
  expect not performed @payments.charge

test "a declined card releases the stock and mails nothing"
  given @inventory = shelf(empty_map().with(key: "DESK-02", value: 1))
  given @payments = card(limit: 10000)
  given @mailer = outbox()
  do checkout([Line(sku: "DESK-02", quantity: 1, unit_cents: 24900)],
    email: "buyer@example.invalid"
  )
  expect fails Declined
  expect performed @inventory.release
  expect not performed @mailer.send

test "a card processor that does not answer is PaymentDown"
  given @inventory = shelf(empty_map().with(key: "LAMP-01", value: 4))
  given @payments = processor_down()
  given @mailer = outbox()
  do checkout([Line(sku: "LAMP-01", quantity: 2, unit_cents: 1990)], email: "buyer@example.invalid")
  expect fails PaymentDown
  expect performed @inventory.release
```

Read them as a specification of the checkout.

### The total and the happy path

Two tests cover paths on which nothing fails:

- **The total.** A cart under 50.00 pays 4.90 of shipping: 49.99 plus 4.90 is 54.89.
- **The happy path.** Two lamps cost 44.70 with shipping, the processor's reference comes back, and a receipt is sent.

### The failure paths: `expect fails`

Four tests each cover a failure, one for each variant of `CheckoutError`:

- **An empty cart** fails with `EmptyCart`, and none of the three services is asked anything.
- **A cart the warehouse cannot hold** fails with `OutOfStock`, and the card is never charged.
- **A declined card** fails with `Declined`, the stock is released, and no receipt goes out.
- **A processor that does not answer** fails with `PaymentDown`, and the stock is released too.

### What must not happen: `expect not performed`

The `expect not performed` lines carry as much weight as the `expect fails` lines. A checkout that charged the card before it reserved the stock would still fail with `OutOfStock` for the test of a cart the warehouse cannot hold, but `expect not performed @payments.charge` would catch the charge.

### Two habits that keep tests useful

Two habits keep a set of tests like this one useful. First, each test states the effects that matter for its path and no more: the happy path checks that a receipt was sent, and leaves the stock to the paths where it can go wrong. Second, when a bug turns up, the first change is a test that fails because of it. [Exercise 3](#exercise-3-put-back-what-was-reserved) does exactly that for the gap in the reservations, so the fix comes with the evidence that it works.

### Running the tests

`una test .` prints:

```text include="day-to-day/expected/commands/test.txt"
$ una test .
test checkout "a cart under 50.00 pays shipping" ... ok
test checkout "a cart of two lamps is charged and mailed" ... ok
test checkout "an empty cart asks nobody anything" ... ok
test checkout "a cart the warehouse cannot hold is never charged" ... ok
test checkout "a declined card releases the stock and mails nothing" ... ok
test checkout "a card processor that does not answer is PaymentDown" ... ok

6 tests: 6 passed, 0 failed
```

## 14.7 Common mistakes

Each mistake below is a small change to `day-to-day/src/checkout.una`, followed by what `una check .` reports. `una test .` reports the same diagnostics and runs nothing, since a package that does not check has no tests to run.

### Testing `main` (U3014)

:::mistake
Add a test that runs the whole program:

```diff include="day-to-day..mistakes/1:src/checkout.una" context="1" title="src/checkout.una"
--- a/src/checkout.una
+++ b/src/checkout.una
@@ -187 +187,5 @@
   expect performed @inventory.release
+
+test "the log shows four checkouts"
+  do main()
+  expect result == unit
```

```text include="mistakes/1/expected/rendered.txt#L1"
[U3014] Error: `main` needs `@console: Console[print]`, a host capability, and tests cannot use host capabilities; give it a handler with `given`
```

*Why:* `main` needs the console, a host capability, and a test never reaches the host. That is what keeps it deterministic. It happens when you want to test "the whole thing" at once. The message names the binding `main` needs, says why it is refused, and gives the repair.

*Fix:* give `@console` a handler of your own, as the help says, and as [A fake of a host capability](#a-fake-of-a-host-capability) does: `handler quiet() for Console` with `op print(line) = unit`, then `given @console = quiet()` in the test. Better, test the functions `main` calls, `checkout` and `describe`, whose results a test can compare. A fake console holds no state, so it cannot show what was printed.
:::

### A service with no `given` (U3001)

:::mistake
Leave out the card processor in the happy-path test:

```diff include="day-to-day..mistakes/2:src/checkout.una" context="1" title="src/checkout.una"
--- a/src/checkout.una
+++ b/src/checkout.una
@@ -143,3 +143,2 @@
   given @inventory = shelf(empty_map().with(key: "LAMP-01", value: 4))
-  given @payments = card(limit: 10000)
   given @mailer = outbox()
```

```text include="mistakes/2/expected/rendered.txt#L1"
[U3001] Error: `checkout` needs `@payments: Payments[charge]`, which no `given` line binds
```

*Why:* every capability the `do` line needs must be bound by a `given` line. A test never falls back to a real service. It happens when a test is copied from one that tested a function with fewer services. The message names the function and the binding, with its capability and operations, so you know which fake to install.

*Fix:* add `given @payments = card(limit: 10000)`.
:::

### A misspelled operation (U1001)

:::mistake
Write `@mailer.sent` for `@mailer.send`:

```diff include="day-to-day..mistakes/3:src/checkout.una" context="1" title="src/checkout.una"
--- a/src/checkout.una
+++ b/src/checkout.una
@@ -147,3 +147,3 @@
   expect result == "PAY-4470"
-  expect performed @mailer.send
+  expect performed @mailer.sent
 
```

```text include="mistakes/3/expected/rendered.txt#L1,L8"
[U1001] Error: capability `Mailer` has no operation `sent`
     │ Help: repair 1: write `send`; edit src/checkout.una:148:28..148:32 to "send"
```

*Why:* `expect performed` names an operation of the capability, and the checker resolves it like a call. It happens because the line reads like English, where *sent* is natural. The help line gives the closest operation, and the exact edit.

*Fix:* `una fix .` applies the repair shown ([section 18.2](/learn/tools/#s18-2)).
:::

### Expecting the service's failure (U1001)

:::mistake
Expect `Refused`, what the card processor says, instead of `Declined`, what the checkout says:

```diff include="day-to-day..mistakes/4:src/checkout.una" context="1" title="src/checkout.una"
--- a/src/checkout.una
+++ b/src/checkout.una
@@ -176,3 +176,3 @@
   )
-  expect fails Declined
+  expect fails Refused
   expect performed @inventory.release
```

```text include="mistakes/4/expected/rendered.txt#L1"
[U1001] Error: cannot find variant `Refused` in `CheckoutError`
```

*Why:* `expect fails` names a variant of the error kind of the `do` call, and `checkout` fails with `CheckoutError`. It translated `Refused` into `Declined`. It happens when you think of what went wrong, the refusal, rather than of what the caller sees. The message names the kind it searched, `CheckoutError`, which is the kind to read.

*Fix:* expect the caller's variant, `Declined`.
:::

### Copying a test and keeping its name (U1002)

:::mistake
Copy the first test and change only its body:

```diff include="day-to-day..mistakes/5:src/checkout.una" context="1" title="src/checkout.una"
--- a/src/checkout.una
+++ b/src/checkout.una
@@ -141,2 +141,6 @@
 
+test "a cart under 50.00 pays shipping"
+  do total([Line(sku: "LAMP-01", quantity: 2, unit_cents: 1990)])
+  expect result == 4470
+
 test "a cart of two lamps is charged and mailed"
```

```text include="mistakes/5/expected/rendered.txt#L1"
[U1002] Error: test "a cart under 50.00 pays shipping" is defined twice in this module
```

*Why:* the name is how `una test` reports a test, so it is unique within its module. It happens whenever a test is copied to make a similar one. The message quotes the name, and the mark points at the second declaration.

*Fix:* name the case the new test covers, such as `"two lamps pay shipping"`.
:::

### Installing a fake with `with` on a `do` line (U0101)

:::mistake
Move the card processor from a `given` line to the `do` line:

```diff include="day-to-day..mistakes/6:src/checkout.una" context="1" title="src/checkout.una"
--- a/src/checkout.una
+++ b/src/checkout.una
@@ -182,5 +182,4 @@
   given @inventory = shelf(empty_map().with(key: "LAMP-01", value: 4))
-  given @payments = processor_down()
   given @mailer = outbox()
-  do checkout([Line(sku: "LAMP-01", quantity: 2, unit_cents: 1990)], email: "buyer@example.invalid")
+  do checkout([Line(sku: "LAMP-01", quantity: 2, unit_cents: 1990)], email: "buyer@example.invalid") with @payments = processor_down()
   expect fails PaymentDown
```

```text include="mistakes/6/expected/rendered.txt#L1"
[U0101] Error: unexpected keyword `with`, expected end of line
```

*Why:* a `do` line is one expression, and a test installs its handlers with `given` lines only. It happens because `with` is how `main` installs handlers. The message is a syntax error, U0101: Una read the call, and did not expect another word after it.

*Fix:* write `given @payments = processor_down()` above the `do` line.
:::

## 14.8 Exercises

Each exercise starts from `exercises/N/start`, a package of the chapter's download: for exercises 1 to 3, the day-to-day program, and for exercises 4 and 5, the order intake of [section 14.3](#an-order-line-that-never-reaches-the-inventory), each with the exercise's tests added at the end. `una test .` fails there until the exercise is done. Work in the start package: run `una test .` first and read which test fails and why, edit the code, run `una fmt .` to put it in canonical form, since the check requires it, then `una test .` again.

### Exercise 1: a card that refuses everything

::::exercise
The start package has a test that needs a fake card processor which refuses every charge, whatever the amount:

```una include="exercises/1/start/src/checkout.una#L189-L195" title="exercises/1/start/src/checkout.una"
test "a card that refuses every charge is Declined"
  given @inventory = shelf(empty_map().with(key: "LAMP-01", value: 4))
  given @payments = refusing()
  given @mailer = outbox()
  do checkout([Line(sku: "LAMP-01", quantity: 1, unit_cents: 1990)], email: "buyer@example.invalid")
  expect fails Declined
  expect performed @inventory.release
```

`una test .` stops at the check, since no handler is called `refusing`:

```text include="exercises/1/start/expected/diagnostics.txt"
error U1001 at src/checkout.una:191:21: cannot find handler `refusing` in this module, its imports or the prelude
```

:::hint
*Hint:* a handler implements every operation of its capability ([How to write a fake and install it](#how-to-write-a-fake-and-install-it)). `Payments` has one operation, `charge`, and it fails with `PaymentError`. Copy `processor_down`, rename it, and fail with the other variant.
:::

Check your answer with `una test .`.

:::answer Answer (*check, run, test*; `exercises/1/answer`).
Add the handler next to the other fakes:

```diff include="exercises/1/start..exercises/1/answer:src/checkout.una" context="1" title="src/checkout.una"
--- a/src/checkout.una
+++ b/src/checkout.una
@@ -115,2 +115,6 @@
 
+--- A fake card processor that refuses every charge.
+handler refusing() for Payments
+  op charge(cents) = fail Refused
+
 --- A fake card processor that never answers.
```
:::
::::

### Exercise 2: tell the customer

::::exercise
When the card is declined, the store wants to mail the customer, so that they can try another card. The start package has this test:

```una include="exercises/2/start/src/checkout.una#L189-L195" title="exercises/2/start/src/checkout.una"
test "a declined card mails the customer"
  given @inventory = shelf(empty_map().with(key: "LAMP-01", value: 4))
  given @payments = card(limit: 1000)
  given @mailer = outbox()
  do checkout([Line(sku: "LAMP-01", quantity: 2, unit_cents: 1990)], email: "buyer@example.invalid")
  expect fails Declined
  expect performed @mailer.send
```

:::hint
*Hint:* the `Refused` arm of `checkout` becomes a block: send the mail, then fail. The arm then needs two lines, each indented under `is Refused ->`. Then run `una test .` again, and read which test fails now.
:::

If you change only the code, `una test .` reports another test:

```text include="exercises/2/code-only/expected/commands/test.txt#L6-L8"
test checkout "a declined card releases the stock and mails nothing" ... FAILED
  src/checkout.una:183: expect not performed @mailer.send
  the trace has `@mailer.send` at event 4
```

That test states the old behavior. A change of behavior changes the tests that describe it, in the same edit.

Check your answer with `una test .`.

:::answer Answer (*check, run, test*; `exercises/2/answer`).
Mail the customer in the `Refused` arm, and update the test that said no mail goes out:

```diff include="exercises/2/start..exercises/2/answer:src/checkout.una" context="1" title="src/checkout.una"
--- a/src/checkout.una
+++ b/src/checkout.una
@@ -88,3 +88,7 @@
         when problem
-          is Refused -> fail Declined(cents)
+          is Refused ->
+            @mailer.send(email,
+              body: "Your card was declined for {cents} cents. Nothing was charged."
+            )
+            fail Declined(cents)
           is Unreachable -> fail PaymentDown
@@ -169,3 +173,3 @@
 
-test "a declined card releases the stock and mails nothing"
+test "a declined card releases the stock"
   given @inventory = shelf(empty_map().with(key: "DESK-02", value: 1))
@@ -178,3 +182,2 @@
   expect performed @inventory.release
-  expect not performed @mailer.send
 
```
:::
::::

### Exercise 3: put back what was reserved

::::exercise
Fix the gap named in [section 14.5](#running-it). The start package has two tests. The first fails: a cart whose second line is out of stock must release the first. The second passes, and must keep passing: a cart whose first line is out of stock has nothing to release.

```una include="exercises/3/start/src/checkout.una#L189-L207" title="exercises/3/start/src/checkout.una"
test "a line out of stock releases the lines reserved before it"
  given @inventory = shelf(empty_map().with(key: "LAMP-01", value: 4))
  given @payments = card(limit: 100000)
  given @mailer = outbox()
  do checkout([Line(sku: "LAMP-01", quantity: 2, unit_cents: 1990),
      Line(sku: "DESK-02", quantity: 1, unit_cents: 24900)
    ], email: "buyer@example.invalid")
  expect fails OutOfStock
  expect performed @inventory.release

test "a first line out of stock releases nothing"
  given @inventory = shelf(empty_map().with(key: "LAMP-01", value: 4))
  given @payments = card(limit: 100000)
  given @mailer = outbox()
  do checkout([Line(sku: "DESK-02", quantity: 1, unit_cents: 24900),
      Line(sku: "LAMP-01", quantity: 2, unit_cents: 1990)
    ], email: "buyer@example.invalid")
  expect fails OutOfStock
  expect not performed @inventory.release
```

```text include="exercises/3/start/expected/commands/test.txt#L8-L13"
test checkout "a line out of stock releases the lines reserved before it" ... FAILED
  src/checkout.una:197: expect performed @inventory.release
  the trace has no `@inventory.release`
test checkout "a first line out of stock releases nothing" ... ok

8 tests: 7 passed, 1 failed
```

:::hint
*Hint:* in `reserve_all`, keep a `var` list of the lines reserved so far ([section 9.2](/learn/loops/#s9-2)), and hand them to `release_all` before you fail. `reserve_all` then needs `release` in its `uses` too. Releasing every line of the cart passes the first test, but not the second.
:::

Check your answer with `una test .`.

:::answer Answer (*check, run, test*; `exercises/3/answer`).
Track the reserved lines, and release them at the first line that cannot be held:

```diff include="exercises/3/start..exercises/3/answer:src/checkout.una" context="1" title="src/checkout.una"
--- a/src/checkout.una
+++ b/src/checkout.una
@@ -50,7 +50,9 @@
 
---- Reserves the units of every line, and fails at the first line the warehouse cannot hold.
+--- Reserves the units of every line. At the first line the warehouse cannot hold, it releases
+--- the lines it reserved before it, and fails.
 reserve_all(lines: List[Line]) -> Unit
-  uses @inventory: Inventory[reserve]
+  uses @inventory: Inventory[reserve, release]
   fails CheckoutError
 =
+  var reserved: List[Line] = []
   for line in lines
@@ -58,3 +60,5 @@
     if not held
+      release_all(reserved)
       fail OutOfStock(sku: line.sku)
+    reserved = reserved.append(item: line)
 
```
:::
::::

### Exercise 4: units shipped

::::exercise
This exercise works on the order intake of [An order line that never reaches the inventory](#an-order-line-that-never-reaches-the-inventory). Write `shipped(results)`, the total of the units of the accepted lines of a batch. The start package has it with a body of `0`, and this test:

```una include="exercises/4/start/src/orders.una#L136-L142" title="exercises/4/start/src/orders.una"
--- How many units a batch ships in all. Exercise 4: replace the 0.
pub shipped(results: List[Result[Order, OrderError]]) -> Int = 0

test "a batch ships only its accepted units"
  given @inventory = warehouse(empty_map().with(key: "LAMP-01", value: 4))
  do shipped(process(["LAMP-01, 2", "LAMP-01, 9", "LAMP-01, 1"]))
  expect result == 3
```

The `do` line nests two calls. `process` asks the inventory, which the `given` line fakes, and `shipped` adds up what `process` gave back. `shipped` itself performs no operation.

:::hint
*Hint:* first write a private function from one outcome to its units: a `when` over the `Result` ([section 7.4](/learn/failure/#s7-4)) whose `Ok` arm gives the order's quantity and whose `Err` arm gives 0. Then `shipped` is one line: `map` that function over the results, and `sum` the list ([section 10.3](/learn/collections/#s10-3)).
:::

Check your answer with `una test .`. On the start package it reports:

```text include="exercises/4/start/expected/commands/test.txt#L8-L12"
test orders "a batch ships only its accepted units" ... FAILED
  src/orders.una:142: expect result == 3
  it is false, with `result` = `0`

7 tests: 6 passed, 1 failed
```

:::answer Answer (*check, run, test*; `exercises/4/answer`).
Add `units`, and give `shipped` its body:

```diff include="exercises/4/start..exercises/4/answer:src/orders.una" context="1" title="src/orders.una"
--- a/src/orders.una
+++ b/src/orders.una
@@ -135,4 +135,11 @@
 
---- How many units a batch ships in all. Exercise 4: replace the 0.
-pub shipped(results: List[Result[Order, OrderError]]) -> Int = 0
+--- The units an outcome ships: its quantity when accepted, 0 when rejected.
+units(outcome: Result[Order, OrderError]) -> Int
+=
+  when outcome
+    is Ok(value) -> value.quantity
+    is Err -> 0
+
+--- How many units a batch ships in all.
+pub shipped(results: List[Result[Order, OrderError]]) -> Int = results.map(each: units).sum()
 
```
:::
::::

### Exercise 5: fall back to the backup

::::exercise
This exercise works on the order intake of [An order line that never reaches the inventory](#an-order-line-that-never-reaches-the-inventory). The store keeps a backup copy of its inventory. When the inventory does not answer, ask the backup once before giving up. The start package has `on_hand_or_backup`, which asks only the inventory, and three tests:

```una include="exercises/5/start/src/orders.una#on_hand_or_backup" title="exercises/5/start/src/orders.una"
--- The units of `sku` on hand: asks the inventory, and asks the backup copy once when the
--- inventory does not answer.
pub on_hand_or_backup(sku: Text) -> Option[Int]
  uses @inventory: Inventory[on_hand]
  uses @backup: Inventory[on_hand]
  fails StoreError
=
  -- Exercise 5: ask @backup when this call fails.
  @inventory.on_hand(sku)
    if error pass
```

```una include="exercises/5/start/src/orders.una#L147-L164" title="exercises/5/start/src/orders.una"
test "when the inventory does not answer, the backup does"
  given @inventory = offline()
  given @backup = warehouse(empty_map().with(key: "LAMP-01", value: 4))
  do on_hand_or_backup("LAMP-01")
  expect result == Some(4)

test "the backup is not asked when the inventory answers"
  given @inventory = warehouse(empty_map().with(key: "LAMP-01", value: 4))
  given @backup = offline()
  do on_hand_or_backup("LAMP-01")
  expect result == Some(4)
  expect not performed @backup.on_hand

test "when neither answers, the failure is Timeout"
  given @inventory = offline()
  given @backup = offline()
  do on_hand_or_backup("LAMP-01")
  expect fails Timeout
```

A handler holds no state, so no test can make one inventory fail once and then answer. With two bindings of `Inventory`, `@inventory` and `@backup`, each case is one a test can set up: one fake fails and the other answers.

:::hint
*Hint:* `attempt` works on a capability operation too. Keep the outcome of `@inventory.on_hand(sku)` with `const first = attempt …`, then take it apart with a `when`. The `Ok` arm gives the value as it is. The `Err` arm asks `@backup.on_hand(sku)`, on a line of its own, indented under the arm. The backup fails with `StoreError` too, the kind of `on_hand_or_backup`, so a plain `if error pass` under that call hands on its failure.
:::

Check your answer with `una test .`. The first test fails on the start package, and the second fails on an answer that always asks the backup.

:::answer Answer (*check, run, test*; `exercises/5/answer`).
Replace the body:

```diff include="exercises/5/start..exercises/5/answer:src/orders.una" context="1" title="src/orders.una"
--- a/src/orders.una
+++ b/src/orders.una
@@ -142,5 +142,8 @@
 =
-  -- Exercise 5: ask @backup when this call fails.
-  @inventory.on_hand(sku)
-    if error pass
+  const first = attempt @inventory.on_hand(sku)
+  when first
+    is Ok(value) -> value
+    is Err ->
+      @backup.on_hand(sku)
+        if error pass
 
```

To use it in the program, call it from `check_stock` in place of `@inventory.on_hand`. Then `check_stock`, `accept` and `process` also declare `uses @backup: Inventory[on_hand]`, `main` installs a handler for `@backup` in the same `with`, and every test that calls them gives `@backup` a `given` line.
:::
::::

## 14.9 Recap and reference

### With your agent

:::agents
The loop for this chapter: `una --json check .`, then `una fix .`, then `una test .`. The U1001 of a misspelled operation carries an exact edit, which `una fix` applies; the other U1001s carry none. U0101, U1002, U2001, U3001 and U3014 are repaired by hand; U5001's repairs are descriptions.

A rule to paste into the agent's instructions: *a test has a `given` line for every capability its `do` line needs, one `do` line, and one or more `expect` lines; it never uses a host capability; a failing test is fixed in the code, never in the expectation.*

Not for the agent to decide alone:

- An `expect` line changed to the value the code returns, as the [dropped zero](#a-bug-only-a-test-catches-a-dropped-zero) invites: the expected value is the business rule.
- A weaker `ensures`, U5001's second repair, for the [off-by-one bug](#a-bug-the-verifier-catches-off-by-one): its counterexample is the order the bug charges.
- A fake that gives answers no real service gives, such as a count below zero ([Fakes are checked too](#fakes-are-checked-too)), or a contract loosened so that such a fake checks.

What you review: each changed `expect`, `given` line, fake and `ensures`; `una report .` counts the obligations proven, refuted and unknown. A failed test, as the agent reads it:

```json include="steps/25-dropped-zero/expected/commands/json-test.txt#L2"
{"schema":"una.test/2","tier":1,"redacted":false,"diagnostics":[],"tests":[{"module":"shipping","name":"an order of 49.99 pays 4.90","outcome":"fail","reason":"it is false, with `result` = `49`","expectation":{"file":"src/shipping.una","line":24,"text":"expect result == 490"},"result":{"kind":"ok","value":"49"},"trace":[]},{"module":"shipping","name":"an order of exactly 50.00 ships for free","outcome":"pass","reason":null,"expectation":null,"result":{"kind":"ok","value":"0"},"trace":[]}],"passed":1,"failed":1}
```

And a diagnostic with an exact edit:

```json include="mistakes/3/expected/commands/json.txt#L2"
{"schema":"una.diagnostics/1","diagnostics":[{"schema":"una.diagnostic/1","code":"U1001","severity":"error","domain":"names","message":"capability `Mailer` has no operation `sent`","primary":{"file":"src/checkout.una","start":{"line":148,"col":28},"end":{"line":148,"col":32}},"related":[],"repairs":[{"rank":1,"escape_cost":0,"description":"write `send`","edit":{"file":"src/checkout.una","start":{"line":148,"col":28},"end":{"line":148,"col":32},"replacement":"send"}}],"explain":"una explain U1001"}],"fixable":1}
```
:::

### Recap

:::recap
- Write a `test` next to the code: a name a reader understands, one `do` line, and `expect` lines that must hold.
- `una test .` checks the package, runs every test in a fresh machine, and exits with code 1 when one fails.
- Give every failure path its own test with `expect fails`, naming a variant of the `do` call's error kind.
- Replace each service with a fake handler installed by `given`. Tests never use host capabilities.
- Check effects with `expect performed` and `expect not performed`: what a call must do, and what it must not.
- A fake is checked against the operations it implements, so it keeps their promises.
- Prove in `ensures` what must hold for every input that meets `requires`; pin exact values, the edges of each rule, and effects with tests.
:::

### Reference

:::reference
- Construct pages: [`test`](/docs/language/examples/test/), [`handler`](/docs/language/capabilities/handler/), [`with`](/docs/language/capabilities/with/), [`capability` and `op`](/docs/language/capabilities/capability/), [`ensures`](/docs/language/functions/ensures/), [`attempt`](/docs/language/errors/attempt/)
- Diagnostics: [U0101](/docs/errors/U0101/), [U1001](/docs/errors/U1001/), [U1002](/docs/errors/U1002/), [U2001](/docs/errors/U2001/), [U3001](/docs/errors/U3001/), [U3014](/docs/errors/U3014/), [U5001](/docs/errors/U5001/)
- Specification: [requirements and tests](/docs/spec/08-requirements-and-examples/), [capabilities and effects](/docs/spec/05-capabilities-and-effects/), [verification](/docs/spec/12-verification/), [dynamic semantics](/docs/spec/11-dynamic-semantics/) (traces and the test harness), [diagnostics and the command line](/docs/spec/13-diagnostics-and-abi/)
:::
