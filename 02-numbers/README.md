---
learn: "2"
title: Numbers
editions: ["0.5"]
codes: [U0007, U1001, U1002, U2001, U2022, U2037, U5001]
time: 75
builds: A packing slip that a store prints for the box of one order, with tests that check each line
prerequisites: ["1"]
template: 2
nav: ["Values, types and const", "Whole numbers: Int", "Fixed-width integers", "Exact decimals: Decimal", "Floating point: F32 and Complex", "Day-to-day: a packing slip", "Testing it", "Common mistakes", "Exercises", "Recap and reference"]
---

# 2 Numbers

A store counts all day: units on a shelf, lines of an order, boxes for a parcel, prices in cents. In chapter 1 every value your programs used was a text. This chapter adds numbers. You learn what a value and its type are, how to give a value a name with `const`, and how to print a number. Then you meet Una's whole numbers, `Int`, which never overflow, and the fixed-width integers, such as `U8`, for the places where a number must fit a set size. Then come numbers with a fraction: the exact `Decimal`, and the approximate `F32` and `Complex`. You end with the packing slip that goes into the box of an order, checked, run and tested.

## What you'll build

:::build
A packing slip: the sheet that goes into the box with an order, so that the customer can check what arrived. The program prints the slip of one sample order:

```text include="day-to-day/expected/output.txt"
Packing slip for order 1042
Ship to customer 318 <customer318@example.invalid>
  2 x LAMP-01  Desk lamp, brass
  1 x RUG-07  Wool rug, 120 by 180 cm
3 units in 2 lines
Boxes in this shipment: 2
Total paid: 8480 cents
Questions? Write to orders@example.invalid and quote the order number.
```

You will learn to:

- give values names with `const`, and say what type a name holds;
- put numbers into a text, so that `print` can show them;
- compute with whole numbers: `+`, `-`, `*`, `/` and `mod`, in the right order;
- keep money exact, in whole cents or in a `Decimal` that names each rounding;
- choose a fixed-width type, such as `U32`, or a floating-point `F32` or `Complex`, when the domain asks for one.
:::

## Why it works this way

In many languages the plain numbers are where quiet mistakes live. A whole number has a largest value, and a total that grows past it jumps to a wrong number, often a negative one, with no error. A price such as 0.10 is stored as an approximation, so that adding prices can give 0.30000000000000004. A division by zero stops the program while it runs, in front of a customer. A number can be turned into a text, or a text into a number, without a word in the code, and the result is not what anyone meant.

Una makes each of these a rule that `una check` enforces before the program runs:

:::steps
1. **`Int` has no largest value.** A sum or a product of whole numbers is always exact, however large it grows.
2. **Exact and approximate numbers do not mix.** A number written with a point, such as 19.90, is an `F64`, a binary approximation, and it never mixes with an `Int` in one operation. Money is whole cents, the `Int` 1990, or a `Decimal`, so it stays exact. `Int` `/` rounds down; a `Decimal` makes the code name each rounding.
3. **A division must be safe.** A division by a value that may be zero does not pass the check, and the check says which value breaks it.
4. **A fixed size is proved.** Where you choose a type with a set size, every operation on it must be proved to stay inside that size.
5. **No value changes its type on its own.** A number becomes a text only where the code puts it into one.
:::

> [!KEY]
> A number in Una means exactly what its type says: an `Int` is exact at any size, and a fixed-width value never leaves its range while the program runs.

## 2.1 Values, types and names: `const`

### What a value is

A **value** is one piece of data that a program works with: the number `18`, the text `"LAMP-01"`. A program computes new values from old ones, as `18 - 9` gives `9`, and prints some of them.

Every value has a **type**, which says what kind of value it is, and so what you can do with it. You can multiply two numbers, but not two product names. Think of the boxes of a paper form: one box takes a date, another a phone number, and a clerk refuses a form with a name in the date box. Types are those boxes, and `una check` is the clerk.

The types of this chapter:

| Type | Its values | Written as |
| --- | --- | --- |
| `Int` | whole numbers: positive, zero or negative | `18`, `1_990`, `-500` |
| `Text` | a sequence of characters, as in chapter 1 | `"Desk lamp, brass"` |
| `Unit` | one value only, which carries no information; `main` gives it back | `unit` |

A value written out in the code, such as `18` or `"LAMP-01"`, is a **literal**. [Section 2.3](#s2-3) adds the fixed-width integers, and [chapter 3](/learn/text-and-conditions/#s3-3) adds `Bool`, the type of yes-or-no answers.

### Why every value has a type

`print` takes a text. Here is a program that prints when the store closes, and a version that gives `print` the number `18` instead:

```diff include="steps/01-closing..steps/02-print-number:src/closing.una" title="src/closing.una"
--- a/src/closing.una
+++ b/src/closing.una
@@ -4,4 +4,4 @@
 pub main() -> Unit
   uses @console: Console[print]
 =
-  @console.print("The store closes at 18:00")
+  @console.print(18)
```

```text include="steps/02-print-number/expected/rendered.txt"
[U2001] Error: argument `line` of operation `Console.print` must be `Text`, found `Int`
   ╭─[ src/closing.una:7:18 ]
   │
 7 │   @console.print(18)
   │                  ─┬
   │                   ╰── argument `line` of operation `Console.print` must be `Text`, found `Int`
   │
   │ Note: run `una explain U2001` for an explanation
───╯
```

The message says that the argument of `print`, which is called `line`, must be a `Text`, and that the value given is an `Int`. Some languages would turn the number into a text without a word, and some would fail only when the line runs. Una refuses before the program runs, and it never turns a value of one type into another unless the code says so. Saying so takes two braces, as [Putting values into a text](#putting-values-into-a-text) shows.

### How to write values and names

#### Literals

- An `Int` literal is written in decimal digits: `18`, `1990`. An `_` may group the digits, so `1_990` is 1990, easier to read. For a negative number, write a minus sign in front: `-500`. [Section 2.2](#s2-2) gives every rule.
- A `Text` literal is written between double quotes, on one line, as in chapter 1: `"Desk lamp, brass"`. [Chapter 3](/learn/text-and-conditions/#s3-1) covers texts in full.
- The one `Unit` value is written `unit`. You rarely write it: a function whose result type is `Unit`, such as `main`, gives it back on its own.

#### Naming a value: `const`

`const` gives a name to a value, so that the steps after it can use the value by its name:

- `const lamps = 2` names the value `2` as `lamps`. The type, `Int`, comes from the value.
- `const lamp_cents: Int = 1_990` writes the type too, after `:`. It is optional, and it tells a reader what the name holds. When it is written, `una check` holds the value to it.

A `const` is a step of a body, on a line of its own, like a call of `print`. Such a name is also called a **binding**: it binds a word to a value. A name of a value follows the rules of a function's name: small letters, digits and `_`, starting with a letter, with no `__` and no `_` at the end: `lamps`, `lamp_cents`, `sku2`.

#### Putting values into a text

A name or a computation in braces, inside a text, puts its value into the text: `"{lamps} x {sku}"` is the value of `lamps`, then ` x `, then the value of `sku`. This is an **interpolation**. An `Int` goes in as plain decimal digits, with a minus sign when it is negative, and with no `_`. A computation may stand in the braces too: `"{lamps * lamp_cents} cents"`.

That is how a program prints a number: it puts the number into a text, and prints the text. [Chapter 3](/learn/text-and-conditions/#s3-1) shows the rest of what braces can hold.

### Each step is a package

Each example of this chapter, and of every chapter after it, is a package of its own, made as in [chapter 1, Making the package](/learn/hello/#making-the-package): a directory with `ita.una`, `ita.lock` and the module under `src/`. Its `ita.una` names edition `0.5`, the edition for new code, which is a preview; only [chapter 19](/learn/editions/) also shows packages of older editions, on purpose. The book calls these packages the chapter's **steps**. Each one has a name such as `steps/03-values`: the number orders the steps in the download.

You can type each step, or take it whole from the chapter's download, `02-numbers.tar.gz`, which holds every package of this chapter. To make a step by hand next to the package of chapter 1, start in your home directory. A new terminal starts there already; if your terminal is still in `hello`, go up to your home directory with `cd ..` (`..` is the path of the directory above). Then make the new directory as before:

```sh
cd ..
mkdir values
cd values
mkdir src
```

Then write `ita.una` and `src/values.una` with your editor, and run `una ita lock` to write `ita.lock`, as in chapter 1. The manifest, `ita.una`, names the package and the module that `una run .` starts, here `values`, and grants the console. `ita.lock` is the same in every package of this chapter.

### Values in a store

This program names four values, two texts and two numbers, and prints them and what it computes from them:

:::steps
```una include="steps/03-values/src/values.una" title="steps/03-values/src/values.una" verified="check, run"
module values

--- Prints a few values of two types, named with `const`, and what is computed from them.
pub main() -> Unit
  uses @console: Console[print]
=
  const sku = "LAMP-01"
  const name: Text = "Desk lamp, brass"
  const lamps = 2
  const lamp_cents: Int = 1_990
  @console.print(sku)
  @console.print(name)
  @console.print("{lamps}")
  @console.print("{lamps} x {sku}")
  @console.print("{lamps * lamp_cents} cents for {lamps} lamps")
  const total = lamps * lamp_cents
  @console.print("Total: {total} cents")
```

1. **`const sku = "LAMP-01"`.** A name for a `Text`. A **SKU**, a stock keeping unit, is the code a store gives each product.
2. **`const name: Text = "Desk lamp, brass"`.** A `Text` with its type written out.
3. **`const lamps = 2`.** A name for an `Int`.
4. **`const lamp_cents: Int = 1_990`.** An `Int` with its type written out. Money is kept in **cents**, whole numbers, so that nothing ever rounds by accident; [section 2.2](#s2-2) says why.
5. **`@console.print(sku)`.** A name of a `Text` can go to `print` as it is.
6. **`@console.print("{lamps}")`.** A number goes into a text first: the text holds only the number.
7. **`"{lamps * lamp_cents} cents for {lamps} lamps"`.** A computation and a name inside one text.
8. **`const total = lamps * lamp_cents`.** A name for a computed value. The computation runs once, at this line, and `total` holds its result.
:::

`una run .` prints:

```text include="steps/03-values/expected/output.txt"
LAMP-01
Desk lamp, brass
2
2 x LAMP-01
3980 cents for 2 lamps
Total: 3980 cents
```

### Opening hours

Names make a computation read like the sentence it stands for. This program prints the store's hours from two numbers:

:::steps
```una include="steps/04-opening/src/opening.una" title="steps/04-opening/src/opening.una" verified="check, run"
module opening

--- Prints today's opening hours, and what follows from them.
pub main() -> Unit
  uses @console: Console[print]
=
  const opens = 9
  const closes = 18
  @console.print("Open today from {opens}:00 to {closes}:00")
  const hours = closes - opens
  @console.print("That is {hours} hours of trading")
  const cutoff = closes - 1
  @console.print("Orders placed before {cutoff}:00 ship today")
```

1. **`const opens = 9` and `const closes = 18`.** The two hours that everything else comes from.
2. **`"Open today from {opens}:00 to {closes}:00"`.** A text with two interpolations. The `:00` after each brace is plain text.
3. **`const hours = closes - opens`.** A computed value, 9, named for what it means.
4. **`const cutoff = closes - 1`.** The last hour at which an order ships the same day.
:::

Its manifest names the package and its module `opening`:

```una include="steps/04-opening/ita.una" title="steps/04-opening/ita.una"
ita opening
  version 0.1.0
  edition 0.5

run
  entry opening
  grants
    console
```

`una run .` prints:

```text include="steps/04-opening/expected/output.txt"
Open today from 9:00 to 18:00
That is 9 hours of trading
Orders placed before 17:00 ship today
```

When the store changes its closing time, one line changes, `const closes = 18`, and the three printed lines follow it.

### How values and names behave

#### A value keeps its type

No value turns into another type on its own. An `Int` becomes part of a text only where the code puts it in braces, and a text never turns into a number on its own. A name with a written type holds the value to that type. Write the price as a text, `const lamp_cents: Int = "1990"`, and `una check .` reports:

```text include="steps/07-declared/expected/rendered.txt#L1-L6"
[U2001] Error: `lamp_cents` is declared as `Int`, found `Text`
    ╭─[ src/values.una:10:27 ]
    │
 10 │   const lamp_cents: Int = "1990"
    │                           ───┬──
    │                              ╰──── `lamp_cents` is declared as `Int`, found `Text`
```

The quotes make `"1990"` a `Text`, four characters, not the number. The message names the binding, the type it was given, and the type it got.

#### A name exists from its line on

The steps of a body run in order, from the top, and a name exists only from the `const` that makes it. Move `const hours` of `opening` one line down, under the line that prints it:

```text include="steps/06-before/expected/rendered.txt#L1-L6"
[U1001] Error: cannot find name `hours` in this module, its imports or the prelude
    ╭─[ src/opening.una:10:28 ]
    │
 10 │   @console.print("That is {hours} hours of trading")
    │                            ──┬──
    │                              ╰──── cannot find name `hours` in this module, its imports or the prelude
```

At line 10 the name `hours` does not exist yet, so `una check .` cannot find it. The repair is to make the name before the step that uses it.

#### A name is made once

A body makes each name once. Reuse a name for a new value, as `const lamps = lamps * lamp_cents` would in `values`, and `una check .` points at both lines:

```text include="steps/05-twice/expected/rendered.txt"
[U1002] Error: `lamps` is already bound in this scope; a local cannot rebind another
    ╭─[ src/values.una:16:9 ]
    │
  9 │   const lamps = 2
    │         ──┬──
    │           ╰──── first defined here
    │
 16 │   const lamps = lamps * lamp_cents
    │         ──┬──
    │           ╰──── `lamps` is already bound in this scope; a local cannot rebind another
    │
    │ Note: run `una explain U1002` for an explanation
────╯
```

In the message, a **scope** is the part of the code where a name exists, here the body of the function, and a **local** is a name made inside it with `const`. If one name could hold two values, a reader would have to know which line they stand on to know what it means. Give the new value a name of its own, such as `total`.

#### A name keeps its value

A name made with `const` holds its value to the end of the body: no later step can give it another, and `una check` refuses an assignment to it. A count that changes as a program works, such as a running total, is made with `var` instead, as in `var boxes = 1`, and changed by an assignment, such as `boxes = boxes + 1`; [chapter 9](/learn/loops/#s9-2) teaches both with loops. Every name in this chapter is a `const`, and keeps its value.

### When to name a value

:::decide
**Which to use:**

| You want to… | Use |
| --- | --- |
| Use a value in several steps of one body | `const`, once, then its name |
| Give a computation a name that says what it means | `const hours = closes - opens` |
| State what type a name holds, for the reader and the check | `const lamp_cents: Int = 1_990` |
| Change a value as the program works | `var`, taught with loops in [chapter 9](/learn/loops/#s9-2) |
| Use the same value in several functions | a function that gives it back, as in [chapter 1](/learn/hello/#s1-4) |
| Print a number | an interpolation: `"{lamps}"` |
:::

### Check yourself: values and names

A program counts the places in the boxes of an order of mugs:

```una include="steps/08-names/src/names.una#main" title="steps/08-names/src/names.una"
--- Prints the labels of a box of mugs.
pub main() -> Unit
  uses @console: Console[print]
=
  const mugs = 6
  const per_box = 4
  const boxes = 2
  const places = boxes * per_box
  const spare = places - mugs
  @console.print("{mugs} mugs in {boxes} boxes")
  @console.print("{spare} empty places")
  @console.print("{places - spare} of {places} places taken")
```

What does `una run .` print?

:::answer Show the answer
```text include="steps/08-names/expected/output.txt"
6 mugs in 2 boxes
2 empty places
6 of 8 places taken
```

`places` is 2 × 4, 8, and `spare` is 8 − 6, 2. The last line computes `places - spare` inside the braces: 8 − 2 is 6.
:::

One more, without code. With `lamps` an `Int` and `sku` a `Text`, which of these steps check?

1. `@console.print(lamps)`
2. `@console.print("{lamps}")`
3. `const both = lamps * sku`
4. `@console.print("{lamps} x {sku}")`

:::answer Show the answer
Steps 2 and 4 check. Step 1 gives `print` an `Int` where it takes a `Text`: U2001, as in [Why every value has a type](#why-every-value-has-a-type). Step 3 multiplies a number by a text, which has no meaning, and the check reports U2001 for it too. In steps 2 and 4 the braces put the values into a text, so `print` gets the `Text` it takes.
:::

## 2.2 Whole numbers: `Int`

### What an integer is

An **integer** is a whole number: positive, zero or negative, with no fraction. `7`, `0` and `-1205` are integers; `19.90` is not. Una's integer type is `Int`, and it has no largest value: an `Int` can be as large as the computer's memory allows.

Most numbers in a store are counts of whole things: units on a shelf, lines of an order, labels to print. Money is one too, once you count it in its smallest unit. A price of 19.90 is 1990 **cents**, and an `Int` holds 1990 exactly.

### Why money is whole cents

A price written with a decimal point looks natural. In edition `0.5` it is a number, an `F64`, so try a few prices of the store with it, and then the same sums in cents:

:::steps
```una include="steps/09-fraction/src/shelf.una" title="steps/09-fraction/src/shelf.una" verified="check, run"
module shelf

--- Prints what an `F64` makes of the prices on a shelf tag, and the same sums in cents.
pub main() -> Unit
  uses @console: Console[print]
=
  const lamp = 19.90
  const wrap = 0.10
  const card = 0.20
  @console.print("a lamp: {lamp}")
  @console.print("three lamps: {lamp * 3.0}")
  @console.print("a lamp in cents: {lamp * 100.0}")
  @console.print("gift wrap and a card: {wrap + card}")
  const lamp_cents = 1_990
  const wrap_cents = 10
  const card_cents = 20
  @console.print("three lamps, in cents: {lamp_cents * 3}")
  @console.print("gift wrap and a card, in cents: {wrap_cents + card_cents}")
```

1. **`const lamp = 19.90`.** A literal with a point is an **`F64`**: a 64-bit **floating-point** number, which can hold a fraction.
2. **`lamp * 3.0`.** Three lamps. The 3 is written `3.0`: an `F64` and an `Int` never mix in one operation, and `lamp * 3` does not check.
3. **`lamp * 100.0`.** The price in cents, as a program that reads prices from shelf tags would compute it.
4. **`wrap + card`.** Gift wrap at 0.10 and a card at 0.20.
5. **`lamp_cents`, `wrap_cents` and `card_cents`.** The same prices as `Int` cents, and the same sums.
:::

`una run .` prints:

```text include="steps/09-fraction/expected/output.txt"
a lamp: 19.9
three lamps: 59.699999999999996
a lamp in cents: 1989.9999999999998
gift wrap and a card: 0.30000000000000004
three lamps, in cents: 5970
gift wrap and a card, in cents: 30
```

Check each line by eye:

- `19.90` prints as `19.9`. An `F64` is printed with the fewest digits that give back the same value, so the zero at the end goes.
- Three lamps at 19.90 cost 59.70, and the program prints 59.699999999999996.
- 19.90 is 1990 cents, and the program prints 1989.9999999999998. Rounded down to whole cents, that is 1989, one cent short.
- 0.10 and 0.20 make 0.30, and the program prints 0.30000000000000004.

An `F64` stores a number in base two, as a binary fraction. As 1/3 has no exact decimal form, 0.333…, most decimal fractions, such as 0.10, 0.20 and 19.90, have no exact binary form. Each literal stands for the nearest value an `F64` holds, and each operation rounds its result to the nearest such value again. The errors are tiny, but they show in a printed total, and an amount rounded down to whole cents can lose one.

The last two lines are exact: 5970 and 30. With whole cents, every sum and product is exact, and the one place a fraction appears, a division, rounds by a fixed rule, down. The book keeps money in `Int` cents wherever every amount is a whole number of cents, as the store's prices, totals and payments are. A rate applied to `Int` cents with `/` rounds down, so it is right only where the business rule is to round down and the amount is never negative. With any other rounding rule, or an amount that may be negative, such as a refund, the rate takes a `Decimal`, which [section 2.4](#s2-4) teaches. Money is never an `F64`.

### Numbers with a fraction in edition `0.5`

Edition `0.5` has two kinds of numbers with a fraction. A **decimal** type holds an amount exactly, in base ten, as people write it, with the number of digits after the point in its type: a `Decimal[2]` holds 19.90 exactly, and a `Decimal[4]` holds a tax rate of 0.0825. [Section 2.4](#s2-4) teaches it. **Floating-point** types, `F64`, the smaller `F32` and the complex numbers built on them, hold approximate values over a very wide range, for measurements, geometry and science, where a tiny rounding error does not matter. [Section 2.5](#s2-5) teaches them. Until then, this section and the next keep money in cents and measures in whole small units, such as grams or millimeters, all as `Int`.

### How to write integers and arithmetic

#### Integer literals

- Write an integer in decimal digits: `7`, `1990`.
- Group the digits with `_` to make large numbers readable: `1_990`, `10_000`, `1_000_000`. An `_` goes only between two digits: never two in a row, never at the start or the end.
- For a negative number, write a minus sign in front: `-1205`.
- A literal has no leading zero, except `0` itself: `007` is not a literal. [A number with a leading zero](#a-number-with-a-leading-zero-u0007) shows what `una check` says.

#### The operators

An **operator** is a sign that computes a value from the values next to it, its **operands**, as `+` does in `7 + 2`.

| Operator | Meaning | `7` and `2` give |
| --- | --- | --- |
| `+` | addition | `7 + 2` is 9 |
| `-` | subtraction, or a minus sign in front of one value | `7 - 2` is 5, `-7` is minus seven |
| `*` | multiplication | `7 * 2` is 14 |
| `/` | division, dropping the remainder | `7 / 2` is 3 |
| `mod` | the remainder of the division | `7 mod 2` is 1 |

#### The order of operations

- `*`, `/` and `mod` come before `+` and `-`, as in school arithmetic: `2 + 3 * 4` is 14.
- Operators of the same level go from left to right: `20 - 6 - 4` is 10.
- A minus sign in front of one value comes first of all: `-7 / 2` divides minus seven by 2.
- Parentheses change the order: `(2 + 3) * 4` is 20.

### The operators at work

The step tries each operator on a shelf of 7 units, packed 2 to a box:

```una include="steps/10-operators/src/arithmetic.una#L7-L14" title="steps/10-operators/src/arithmetic.una"
  const units = 7
  const per_box = 2
  @console.print("{units + per_box} after a box arrives, {units - per_box} after one is sold, {units * per_box} in {units} boxes")
  @console.print("{units / per_box} full boxes, {units mod per_box} unit left over")
  @console.print("{-units} is the change a sale of {units} makes, {per_box - units} is a shelf of {per_box} after an order of {units}")
  @console.print("{units + 5 * per_box} after 5 boxes arrive, {(units + per_box - 1) / per_box} boxes to pack them")
  @console.print("{units - 2 - 3} left after sales of 2 and 3")
  @console.print("{30_000_000_000_000 * 100} cents in 30 trillion units of money")
```

```text include="steps/10-operators/expected/output.txt#L1-L6"
9 after a box arrives, 5 after one is sold, 14 in 7 boxes
3 full boxes, 1 unit left over
-7 is the change a sale of 7 makes, -5 is a shelf of 2 after an order of 7
17 after 5 boxes arrive, 4 boxes to pack them
2 left after sales of 2 and 3
3000000000000000 cents in 30 trillion units of money
```

`units + per_box` and `units - per_box` are the shelf after a box arrives and after one is sold, and `units * per_box` is the units in 7 full boxes. `-units` is a sale of 7 written as a change of the count, and `per_box - units` is a shelf of 2 that takes an order of 7: −5, the 5 units the store owes on back order. A count below zero is an `Int` too. `7 / 2` gives 3 full boxes and drops the half, and `7 mod 2` gives the 1 unit left over. In `units + 5 * per_box`, the multiplication comes first: 7 + 10 is 17. `(units + per_box - 1) / per_box` computes the parentheses first: 8 / 2 is 4, the boxes that hold all 7 units, the last one half full. `units - 2 - 3` goes from left to right: 7 − 2 is 5, then 5 − 3 is 2. `30_000_000_000_000 * 100` is exact, with all its zeros.

### Money as `Int` cents

A price never needs a fraction, so it never needs rounding until the code chooses one:

:::steps
```una include="steps/11-prices/src/prices.una" title="steps/11-prices/src/prices.una" verified="check, run"
module prices

--- Prints a few computations on prices in cents.
pub main() -> Unit
  uses @console: Console[print]
=
  const lamp = 1_990
  const rug = 4_500
  const order = 2 * lamp + rug
  @console.print("order: {order} cents, or {order / 100} units and {order mod 100} cents")
  const discount = order * 15 / 100
  @console.print("15% off: {discount} cents off, {order - discount} to pay")
  const refund = -1_205
  @console.print("refund: {refund / 100} and {refund mod 100}")
  const year_cents = 10_000_000_000
  const rate = 1_234_567_890
  const converted = year_cents * rate
  @console.print("converted: {converted / 1_000_000_000} cents, by way of {converted}")
```

1. **`const order = 2 * lamp + rug`.** Multiplication first, then addition: 2 lamps at 1990 cents and a rug at 4500.
2. **`order / 100` and `order mod 100`.** Division of two `Int` values gives a whole number and drops the remainder; `mod` gives the remainder. Together they split cents into whole units of money and cents.
3. **`order * 15 / 100`.** A percentage. Multiply first, then divide, so that nothing is dropped before the division.
4. **`refund / 100` and `refund mod 100`.** Division of a negative amount.
5. **`year_cents * rate`.** A year of sales, 10_000_000_000 cents, converted to another currency at the rate 1.234567890, kept as a whole number of billionths, `1_234_567_890`. The product is divided by 1_000_000_000 to give cents again.
:::

`una run .` prints:

```text include="steps/11-prices/expected/output.txt"
order: 8480 cents, or 84 units and 80 cents
15% off: 1272 cents off, 7208 to pay
refund: -13 and 95
converted: 12345678900 cents, by way of 12345678900000000000
```

The discount is 15 percent of 8480 cents, 1272: the exact value is 1272.0, so nothing is dropped. Where a percentage does not come out whole, `/` drops the fraction, and so rounds down. That is right for a discount only where the store's rule is to round down and the amount is never negative; for any other rule, or a negative amount, use a `Decimal` with a named rounding, as [section 2.4](#why-a-rate-needs-a-scale-and-a-rounding-rule) shows. The refund line is the subject of [Euclidean division](#euclidean-division).

### Functions on whole numbers: `abs`, `min` and `max`

Una gives every module a few functions on `Int`, ready to call, without writing them. They belong to the **prelude**, the set of functions every module has, which [section 3.2](/learn/text-and-conditions/#s3-2) presents:

- `abs(x)` is the distance of `x` from zero: `abs(-3)` is 3, and `abs(3)` is 3.
- `min(a, b: c)` is the smaller of two values, and `max(a, b: c)` the larger. The second argument carries its label, `b`, as every argument after the first does.

The step computes three facts about the stock of one SKU:

:::steps
```una include="steps/12-int-functions/src/stock.una" title="steps/12-int-functions/src/stock.una" verified="check, run"
module stock

--- Prints what `abs`, `min` and `max` give for the stock of one SKU.
pub main() -> Unit
  uses @console: Console[print]
=
  const on_shelf = 14
  const reserved = 17
  const counted = 11
  const per_customer = 10
  @console.print("free to sell: {max(on_shelf - reserved, b: 0)}")
  @console.print("one customer may buy: {min(on_shelf, b: per_customer)}")
  @console.print("the count is off by {abs(counted - on_shelf)}")
```

1. **`max(on_shelf - reserved, b: 0)`.** 14 − 17 is −3: more units are promised to orders than the shelf holds. `max` with 0 makes the answer 0, never below.
2. **`min(on_shelf, b: per_customer)`.** The store's limit, `per_customer`, of 10 units for one customer, or fewer when the shelf holds fewer.
3. **`abs(counted - on_shelf)`.** How far a count is off, whichever way: 11 − 14 is −3, and its distance from zero is 3.
:::

```text include="steps/12-int-functions/expected/output.txt"
free to sell: 0
one customer may buy: 10
the count is off by 3
```

### How `Int` behaves

#### No 64-bit limit

The last line of `prices` shows that `Int` has no 64-bit limit: the product is exact. Many languages store whole numbers in 64 **bits**, binary digits, whose largest value is 9_223_372_036_854_775_807, and a result past it wraps around to a large negative number, or stops the program. The product `year_cents * rate`, 12_345_678_900_000_000_000, is past it, so there the conversion would print a wrong amount. In Una it is just a larger number, and the division after it gives the right cents.

#### Euclidean division

The refund line of `prices` shows how Una divides a negative number. Division and `mod` are **Euclidean**: the remainder is never negative, and the quotient is chosen to make that true. So `-1205 / 100` is `-13` and `-1205 mod 100` is `95`, since −13 × 100 + 95 is −1205. Many languages round toward zero instead, and give −12 and −5. For amounts that are not negative, both rules agree, so a function that splits cents into units and cents is right for every amount that is not negative.

#### Division by zero, a proof obligation

Dividing by zero has no answer, so Una does not let a program reach such a division. Here is a function whose divisor comes from a parameter:

```una include="steps/13-division/src/split.una" title="steps/13-division/src/split.una"
module split

--- What each of `people` pays when they share a bill of `total` cents, rounded down.
pub share(total: Int, people: Int) -> Int = total / people

--- Prints one share of a bill.
pub main() -> Unit
  uses @console: Console[print]
=
  @console.print("{share(9000, people: 4)} cents each")
```

```text include="steps/13-division/expected/rendered.txt"
[U5001] Error: division obligation `people != 0` is refuted
   ╭─[ src/split.una:4:45 ]
   │
 4 │ pub share(total: Int, people: Int) -> Int = total / people
   │                                             ───────┬──────
   │                                                    ╰──────── division obligation `people != 0` is refuted
   │
   │ Help: repair 1: guard the division with `if people != 0`
   │
   │ Note 1: obligation ob-7797c5169054 (division) is refuted: people != 0
   │
   │ Note 2: counterexample: people = 0
   │
   │ Note 3: run `una explain U5001` for an explanation
───╯
```

Read it in three steps, as in [chapter 1](/learn/hello/#if-una-check-finds-a-mistake):

1. **The message.** `una check` turned the division into a **proof obligation**: a fact that must be proved before the program may run. Here it is `people != 0`, "people is not zero". The part of `una check` that proves such facts is the **verifier**. It asks Z3, the solver built into `una`, whether the fact holds for every value the parameters can take. It does not, so the obligation is **refuted**, and the code is U5001.
2. **The place.** The marks point at the whole division, `total / people`.
3. **The notes.** `Note 2: counterexample: people = 0` gives a value that breaks the obligation, a **counterexample**: a call such as `share(9000, people: 0)` would divide by zero. `Note 1` repeats the obligation with its identifier, `ob-…`, which tools use to name it.

A divisor written as a literal other than zero, such as `100`, needs no proof. For a divisor that comes from a parameter, the function must say why it cannot be zero. The `Help` line proposes a **guard**: an `if` that runs the division only when `people != 0`, "people is not equal to 0", holds ([section 3.4](/learn/text-and-conditions/#s3-4) teaches `if`). The other way is a **precondition**, a rule every caller must meet, such as "people is greater than 0" ([section 5.1](/learn/contracts/#s5-1)).

#### Dividing by the literal 0

A division by the literal `0` can never be safe. Change one line of `arithmetic`, so that it divides by `0`:

```diff include="steps/10-operators..steps/14-zero:src/arithmetic.una" title="src/arithmetic.una" context="0"
--- a/src/arithmetic.una
+++ b/src/arithmetic.una
@@ -15 +15 @@
-  @console.print("{1990 * 3 / 100} whole units of money for 3 lamps at 1990 cents")
+  @console.print("{units / 0}")
```

```text include="steps/14-zero/expected/rendered.txt#L1-L6"
[U5001] Error: division obligation `0 != 0` is refuted
    ╭─[ src/arithmetic.una:15:20 ]
    │
 15 │   @console.print("{units / 0}")
    │                    ────┬────
    │                        ╰────── division obligation `0 != 0` is refuted
```

The obligation is `0 != 0`, false whatever the values are, so it needs no counterexample.

> [!NOTE]
> An `Int` that may grow past the computer's own number size costs a little more to compute with than a number of a fixed size. Where a number must have a fixed size, such as a number another program reads as one byte, use the fixed-width types of [section 2.3](#s2-3).

### `Int` or something else

:::decide
**Which to use:**

| The number is… | Use |
| --- | --- |
| A count, a quantity or an amount of money | `Int`, with money in cents |
| A field that another program, a file or a device reads with a fixed size | a fixed-width type ([section 2.3](#s2-3)) |
| A code made of digits, such as a postal code with a leading zero | `Text`: you never compute with it, and `01310` is not an integer literal |
| A price or a total that is a whole number of cents | `Int` cents, written with two decimals where the program prints it, as [exercise 3](#exercise-3-amounts-with-two-decimals) does |
| An amount finer than a cent, or a rate, with a rounding rule | `Decimal[s]` ([section 2.4](#s2-4)) |
| A measure with a fraction | `Int` in a smaller unit, such as grams or millimeters, or a floating-point type ([section 2.5](#s2-5)) when an approximation is right |
:::

### Check yourself: integers

The step `arithmetic` ends with two more lines:

```una include="steps/10-operators/src/arithmetic.una#L15-L16" title="steps/10-operators/src/arithmetic.una"
  @console.print("{1990 * 3 / 100} whole units of money for 3 lamps at 1990 cents")
  @console.print("{-units / per_box} and {-units mod per_box}")
```

What do they print? The first is three lamps at 19.90, in whole units of money. The second divides a shortage of 7 units, `-units`, into boxes of 2.

:::answer Show the answer
```text include="steps/10-operators/expected/output.txt#L7-L8"
59 whole units of money for 3 lamps at 1990 cents
-4 and 1
```

`1990 * 3` is 5970, and `/ 100` drops the remainder: 59. In `-units / per_box`, the minus sign comes first, so it is −7 divided by 2, and Euclidean division keeps the remainder at 0 or above: −4 × 2 is −8, and −7 − (−8) is 1. So the quotient is −4 and the remainder 1.
:::

## 2.3 Fixed-width integers

### What a fixed-width integer is

An `Int` grows as large as it needs. A **fixed-width integer** has a set number of bits, and so a smallest and a largest value. Think of the counter on a parking ticket machine with three digits: it shows 0 to 999, and nothing past that. A computer stores such a number in 8, 16, 32 or 64 bits, and other programs, file formats and devices often expect exactly that: a **byte**, 8 bits, holds 0 to 255.

Una has the **unsigned** types `U8`, `U16`, `U32` and `U64`, which hold 0 and up, and the **signed** types `I8`, `I16`, `I32` and `I64`, which hold negative values too. The number is the width in bits:

| Type | Smallest | Largest |
| --- | --- | --- |
| `U8` | 0 | 255 |
| `U16` | 0 | 65535 |
| `U32` | 0 | 4294967295 |
| `U64` | 0 | 18446744073709551615 |
| `I8` | -128 | 127 |
| `I16` | -32768 | 32767 |
| `I32` | -2147483648 | 2147483647 |
| `I64` | -9223372036854775808 | 9223372036854775807 |

Each is its own type, distinct from `Int` and from the others.

> [!NOTE]
> The fixed-width types belong to edition `0.2` and later, so every package of this chapter, of edition `0.5`, has them. In a package of edition `0.1`, `U8` and the others are ordinary names.

### Why every operation is proved

In many languages a fixed-width number that passes its largest value **wraps around**: 255 + 1 in a byte gives 0, with no error. A count of 256 labels kept in a byte becomes 0, the label printer prints nothing, and nobody knows why. In Una a fixed-width value never wraps around unless the code asks for it by name. Every `+`, `-`, `*`, `/`, `mod` and minus sign on one is a proof obligation: the verifier must prove that the exact result fits the type.

A function that adds 1 to a byte, with nothing to say the byte is below 255, does not check:

```una include="steps/16-overflow/src/printer.una#copies" title="steps/16-overflow/src/printer.una"
--- How many copies of a label to print: one per facing on the shelf, and one spare.
--- The label printer reads the count as one byte, so it is a `U8`.
pub copies(facings: U8) -> U8 = facings + 1
```

```text include="steps/16-overflow/expected/rendered.txt#L1,L8,L10,L12,L16"
[U5001] Error: overflow obligation `facings + 1 in 0..255` is refuted
   │ Help 1: repair 1: guard the operation with `if facings.to_int() + 1 in 0..255`
   │ Help 2: repair 2: give the values a wider type, converting them explicitly
   │ Help 3: repair 3: if wrapping or saturating is meant, use `wrapping_add`, `saturating_add` or their siblings
   │ Note 2: counterexample: facings = 255
```

The obligation `facings + 1 in 0..255` says that the sum must lie between 0 and 255, and the counterexample is the one value that breaks it, 255. The three repairs are the three honest choices: test the range first, with an `if` ([section 3.4](/learn/text-and-conditions/#s3-4)), use a wider type, or say that wrapping or stopping at the end of the range is what you mean. Each makes the behavior at the edge of the range visible in the code.

### How to write fixed-width values

#### A literal takes the type its place expects

`const copies: U8 = 200` makes 200 a `U8`, since the name's type says so. A literal also takes the type of the parameter it is passed to, or of the other operand of an operator. A literal that does not fit its type does not check, as [How fixed-width integers behave](#how-fixed-width-integers-behave) shows.

#### Method calls

The operations of this section are **methods**: functions written after a value, with a dot. `copies.to_int()` calls `to_int` on `copies`, as `@console.print(…)` calls `print` on the console. A method call always takes its parentheses here, and a second value goes in them with its label, as in `copies.wrapping_add(by: 100)`. [Section 3.2](/learn/text-and-conditions/#s3-2) covers method calls in full.

#### Converting between integer types

- `x.to_int()` turns any fixed-width value into an `Int`. Every value fits, so it never fails.
- `x.to_u8()`, `x.to_u16()`, `x.to_i32()` and the others turn a value into another integer type. Where every value fits, such as from `U8` to `U16`, the conversion is called **widening**, and it needs no proof. Every other conversion, to a type that cannot hold every value of the source, such as from `Int`, or from `I8` to `U16`, is **narrowing**, and the verifier must prove that the value fits.
- A `U8` and an `Int`, or a `U8` and a `U16`, do not mix in one operation: convert one of them first.

#### Wrapping and saturating, by name

- `a.wrapping_add(by: b)`, `wrapping_sub` and `wrapping_mul` wrap around, as other languages do silently.
- `a.saturating_add(by: b)`, `saturating_sub` and `saturating_mul` stop at the end of the range: at the smallest or at the largest value.

These never leave the range, so they need no proof.

### Each form at work

The step writes each form:

```una include="steps/17-widths/src/widths.una#L1-L15" title="steps/17-widths/src/widths.una"
module widths

--- Prints values of fixed-width types, and what their methods give.
pub main() -> Unit
  uses @console: Console[print]
=
  const copies: U8 = 200
  const freezer: I8 = -18
  const scans: U64 = 5_000_000_000
  @console.print("{copies}, {freezer} and {scans}")
  const reprint: U8 = 100
  @console.print("{copies.to_int() + reprint.to_int()} copies with a reprint of {reprint}, as an Int")
  @console.print("{copies.wrapping_add(by: reprint)} wrapped, {copies.saturating_add(by: reprint)} saturated")
  const spares = 42
  @console.print("{spares.to_u8()} spares, as a U8")
```

```text include="steps/17-widths/expected/output.txt#L1-L4"
200, -18 and 5000000000
300 copies with a reprint of 100, as an Int
44 wrapped, 255 saturated
42 spares, as a U8
```

`freezer` is a freezer's temperature in degrees Celsius, which a sensor reports as one signed byte, and `scans` is a scanner's count of scans since it was installed, past the 4294967295 that a `U32` holds. `reprint` is a reprint of 100 copies. `copies.to_int() + reprint.to_int()` is an `Int`, so 300 is fine. In a `U8`, 200 + 100 wraps around to 44, since 300 − 256 is 44, or saturates at 255. `spares.to_u8()` narrows the `Int` 42: the verifier knows that `spares` is 42, so it proves that it fits.

### Label copies as one byte: `U8`

The module `printer` counts the copies of a shelf label in a `U8`, and a roll of labels in a `U16`:

:::steps
```una include="steps/15-printer/src/printer.una" title="steps/15-printer/src/printer.una" verified="check, run"
module printer

--- How many copies of a label to print: one per facing on the shelf, and one spare.
--- The label printer reads the count as one byte, so it is a `U8`.
pub copies(facings: U8) -> U8
  requires facings < 255
=
  facings + 1

--- Prints how many labels two shelves need.
pub main() -> Unit
  uses @console: Console[print]
=
  const lamps: U8 = 4
  const mugs: U8 = 12
  const lamp_labels = copies(lamps)
  const mug_labels = copies(mugs)
  @console.print("{lamp_labels} and {mug_labels} labels")
  const labels = lamp_labels.to_int() + mug_labels.to_int()
  @console.print("{labels} labels in all")
  const roll: U16 = 1_000
  @console.print("{roll.saturating_sub(by: 1_200)} left on a roll of {roll} after 1200")
```

1. **`pub copies(facings: U8) -> U8`.** The label printer reads the number of copies as one byte, so the result is a `U8`. A **facing** is one row of a product on the front of a shelf.
2. **`requires facings < 255`.** A **precondition**: a rule every caller must meet, written on its own line under the header, before `=`. Here it says that `facings` is less than 255, so that `facings + 1` fits in a `U8`. The verifier proves the addition from it, and checks the rule at each call. [Chapter 5](/learn/contracts/#s5-1) covers preconditions in full.
3. **`const lamps: U8 = 4`.** A literal takes the type its place expects, here `U8`.
4. **`lamp_labels.to_int() + mug_labels.to_int()`.** Two `U8` values turned into `Int` before they are added. The sum is an `Int`, and cannot overflow.
5. **`roll.saturating_sub(by: 1_200)`.** Subtraction that stops at the bottom of the range, 0, instead of going below it.
:::

`una run .` prints:

```text include="steps/15-printer/expected/output.txt"
5 and 13 labels
18 labels in all
0 left on a roll of 1000 after 1200
```

### How fixed-width integers behave

#### A literal must fit at once

A literal that does not fit its type is refused before any proof. Write `300` for the `U8` of `widths`:

```text include="steps/18-literal-range/expected/rendered.txt#L1-L6"
[U2022] Error: the literal `300` does not fit `U8`, which holds `0` to `255`
   ╭─[ src/widths.una:7:22 ]
   │
 7 │   const copies: U8 = 300
   │                      ─┬─
   │                       ╰─── the literal `300` does not fit `U8`, which holds `0` to `255`
```

The message gives the range of the type, so you can see why: a `U8` holds 0 to 255. A minus sign with its literal counts as one literal, so `-18` fits an `I8`, and so does `-128`, the smallest `I8`.

#### Types do not mix

An operation takes two values of one type. Add the `Int` `spares` to the `U8` `copies`:

```text include="steps/19-mixed/expected/rendered.txt#L1-L6"
[U2001] Error: an operand of `+` must be `U8`, found `Int`
    ╭─[ src/widths.una:15:29 ]
    │
 15 │   @console.print("{copies + spares} copies in all")
    │                             ───┬──
    │                                ╰──── an operand of `+` must be `U8`, found `Int`
```

The `U8` came first, so the message asks the other operand to be a `U8` too. Convert one of them: `copies.to_int() + spares` is an `Int` sum.

#### A narrowing must be proved

A conversion that may not fit is proved like an operation. A function that narrows any `Int` to a `U8` does not check:

```una include="steps/20-narrowing/src/tags.una#copies_byte" title="steps/20-narrowing/src/tags.una"
--- The number of copies, as the label printer reads it: one byte.
pub copies_byte(copies: Int) -> U8 = copies.to_u8()
```

```text include="steps/20-narrowing/expected/rendered.txt#L1,L8,L16"
[U5001] Error: overflow obligation `copies.to_u8() in 0..255` is refuted
   │ Help 1: repair 1: guard the operation with `if copies in 0..255`
   │ Note 2: counterexample: copies = -1
```

The counterexample, `copies = -1`, is an `Int` that no `U8` can hold. A precondition that `copies` lies between 0 and 255 ([chapter 5](/learn/contracts/#s5-1)), or a value the verifier knows, as `spares` in `widths`, makes the conversion safe.

#### More rules

- **Every operation, even with literals.** `250 + 6` where a `U8` is expected is not one literal: it gets an overflow obligation, which is refuted.
- **Division too.** `/` and `mod` on fixed-width values are Euclidean, as on `Int`, and a divisor that may be zero is a division obligation, as in [section 2.2](#division-by-zero-a-proof-obligation).
- **Interpolation shows the number.** A fixed-width value in braces goes into the text as its decimal digits, as an `Int` does.
- **Lengths stay `Int`.** The length of a text, which [section 3.1](/learn/text-and-conditions/#s3-1) shows, is always an `Int`.

### When to use a fixed width

:::decide
**Which to use:**

| The number… | Use |
| --- | --- |
| Is a count, a total or money in your own code | `Int` |
| Is read or written by a device, a protocol or a file format with a set width | the fixed-width type it names |
| Must wrap around on purpose, as in a checksum | a fixed-width type and `wrapping_add` |
| Must stop at the end of the range, as a counter of labels left | `saturating_sub` and its siblings |
| Crosses between the two | `to_int()` one way, and a narrowing method, with its proof, the other |
:::

### Check yourself: fixed-width integers

Change the first `const` of `widths` so that the `U8` is computed:

```diff include="steps/17-widths..steps/21-constant-overflow:src/widths.una" title="src/widths.una" context="0"
--- a/src/widths.una
+++ b/src/widths.una
@@ -7 +7 @@
-  const copies: U8 = 200
+  const copies: U8 = 200 + 100
```

Does it still check? And in the original step, what does the last line print, with `roll` holding 500?

```una include="steps/17-widths/src/widths.una#L16-L17" title="steps/17-widths/src/widths.una"
  const roll: U16 = 500
  @console.print("{roll.saturating_sub(by: 600)} and {roll.wrapping_sub(by: 600)}")
```

:::answer Show the answer
It does not check:

```text include="steps/21-constant-overflow/expected/rendered.txt#L1"
[U5001] Error: overflow obligation `200 + 100 in 0..255` is refuted
```

`200 + 100` is 300, which a `U8` cannot hold, and the verifier proves that the sum leaves the range. The last line of the original prints:

```text include="steps/17-widths/expected/output.txt#L5"
0 and 65436
```

500 − 600 is −100. `saturating_sub` stops at 0. `wrapping_sub` wraps around the 65536 values of a `U16`: −100 + 65536 is 65436.
:::

## 2.4 Exact decimals: `Decimal`

### What a decimal number is

Whole cents cover every price on a shelf tag. Some numbers of a store are finer than a cent: a sales tax rate of 8.25%, an exchange rate of 0.923417, loose tea at 0.125 per gram. A **decimal** number holds such a value exactly, in base ten, as people write it. Its **scale** is the number of digits after the point, and in Una the scale is part of the type: a `Decimal[2]` holds amounts with two digits after the point, such as 19.90, and a `Decimal[4]` holds rates such as 0.0825.

Think of a till receipt. Every amount on it has exactly two digits after the point, and when a computation gives more, the store has a written rule for which cent to print. A `Decimal` keeps every digit a computation makes, and makes the code write that rule where the digits are cut.

Inside, a decimal is a whole number, its **coefficient**, and the scale says where the point goes: 19.90 at scale 2 is the coefficient 1990. A `Decimal[2]` is therefore the book's whole cents, with the point kept in the type. The coefficient has no largest value, as an `Int` has none, and the scale is a whole number from 0 to 38.

> [!NOTE]
> `Decimal` belongs to edition `0.5`, as do `F32` and `Complex` of [section 2.5](#s2-5). In earlier editions `Decimal` is an ordinary name and `Decimal[2]` does not parse. Edition `0.5` is a preview: the rules of these two sections may still change before a release makes the edition stable.

### Why a rate needs a scale and a rounding rule

A kettle costs 29.90, and the sales tax is 8.25%. The tax is 2.46675, which is not a whole number of cents, so some rule must cut it to a cent. The step computes the tax on the sale and on its refund, first in `Int` cents and then in decimals:

:::steps
```una include="steps/22-tax/src/tax.una" title="steps/22-tax/src/tax.una" verified="check, run"
module tax

--- Prints the sales tax on a kettle at 29.90 and on its refund, at a rate of 8.25%.
pub main() -> Unit
  uses @console: Console[print]
=
  const kettle_cents = 2_990
  const sale_cents = kettle_cents * 825 / 10_000
  const refund_cents = -kettle_cents * 825 / 10_000
  @console.print("in Int cents: {sale_cents} and {refund_cents}")
  const kettle: Decimal[2] = 29.90
  const rate: Decimal[4] = 0.0825
  const tax = kettle * rate
  @console.print("exact: {tax} and {-tax}")
  const sale = tax.rescale(scale: 2, rounding: HalfAwayFromZero)
  const refund = (-tax).rescale(scale: 2, rounding: HalfAwayFromZero)
  @console.print("to the cent: {sale} and {refund}")
```

1. **`kettle_cents * 825 / 10_000`.** The rate 8.25% as 825 parts in 10,000, in `Int` cents: multiply first, then divide.
2. **`-kettle_cents * 825 / 10_000`.** The same tax on the refund, a negative amount.
3. **`const rate: Decimal[4] = 0.0825`.** The rate as a decimal of scale 4. The type is written, since a literal with a point is an `F64` where nothing asks for a decimal.
4. **`kettle * rate`.** The exact product, with every digit.
5. **`tax.rescale(scale: 2, rounding: HalfAwayFromZero)`.** The tax cut to two digits after the point, by a rule named in the code: half a cent or more rounds away from zero.
:::

`una run .` prints:

```text include="steps/22-tax/expected/output.txt"
in Int cents: 246 and -247
exact: 2.466750 and -2.466750
to the cent: 2.47 and -2.47
```

The first line is the problem. `Int` division drops the fraction by rounding down, toward minus infinity, as [Euclidean division](#euclidean-division) says. The sale's tax, 2.46675, becomes 246 cents, and the refund's, −2.46675, becomes −247. The store refunds one cent more tax than it charged, and no line of the code says that a rounding happens at all.

The decimal lines keep the exact value, 2.466750 with the six digits of a scale 2 times a scale 4, and then round it once, by a rule you can read: 2.47 on the sale and −2.47 on the refund. Una has no `/` on decimals and no default rounding, so a decimal is never cut without a rule in the code.

### How to write decimals

#### The type `Decimal[s]`

Write `Decimal` and its scale in brackets: `Decimal[0]`, `Decimal[2]`, `Decimal[6]`. The scale is a whole-number literal from 0 to 38. `Decimal` without a scale is not a type.

#### Decimal literals

- A literal with a point becomes a decimal where a decimal is expected: `const price: Decimal[2] = 19.90`. Without the type, `19.90` is an `F64`.
- A literal with fewer digits than the scale is padded with zeros: `5.0` as a `Decimal[2]` is 5.00.
- A literal is never rounded. A literal with a nonzero digit past the scale does not check, as [A literal is never rounded](#a-literal-is-never-rounded-u2037) shows.
- An integer literal is not a decimal: write `5.0` or `5.00`, never `5`.
- Beside a decimal in `+`, `-` or `*`, a literal takes the other operand's scale. In a comparison, it keeps the scale of its own digits, so `price < 0.005` compares with 0.005 exactly.

#### Arithmetic and its scales

| Operation | Result |
| --- | --- |
| `x + y`, `x - y` | the larger of the two scales, exact |
| `-x` | the same scale |
| `x * y` | the two scales added: a `Decimal[2]` times a `Decimal[4]` is a `Decimal[6]`, exact |
| `==`, `!=`, `<`, `<=`, `>`, `>=` | by value, across scales: 19.9 equals 19.90 |
| `x / y`, `x mod y` | not defined: use `divide` and `remainder` |

A decimal never mixes with an `Int` or an `F64` in one operation. Convert the `Int` first: `quantity.to_decimal()` is a `Decimal[0]`, exact.

#### The rounding modes

Every operation that drops digits takes a **rounding mode**, one of the seven variants of `Rounding`, a type every module of edition `0.5` has:

| Mode | The dropped digits go… |
| --- | --- |
| `TowardZero` | nowhere: the kept digits stay as they are |
| `AwayFromZero` | up in size, whenever a dropped digit is not zero |
| `TowardPositive` | toward the larger number |
| `TowardNegative` | toward the smaller number |
| `HalfAwayFromZero` | to the nearer value, and a tie up in size |
| `HalfTowardZero` | to the nearer value, and a tie down in size |
| `HalfEven` | to the nearer value, and a tie to the even last digit |

A **tie** is a value exactly halfway, such as 0.125 cut to two digits. `HalfEven` sends ties up and down equally often, so that a long sum of rounded values does not drift. Which mode is right is a rule of the business, often set by a tax authority or a contract. The mode is always written: no operation has a default.

#### The methods

| Method | Gives |
| --- | --- |
| `x.widen(scale: s)` | the same value at a larger scale, exact |
| `x.rescale(scale: s, rounding: r)` | the value at a smaller scale, rounded once by `r` |
| `x.rescale_exact(scale: s)` | the value at a smaller scale, when no dropped digit is nonzero; the verifier must prove that |
| `x.divide(by: y, scale: s, rounding: r)` | the exact quotient, rounded once to scale `s` by `r` |
| `x.remainder(by: y, scale: s)` | what is left when `divide` rounds toward zero, so that `x` is `y` times the quotient plus the remainder |
| `x.to_int(rounding: r)` | an `Int`, rounded once by `r` |
| `x.coefficient()` | the coefficient, an `Int` |
| `x.abs()` | the value without its sign |
| `n.to_decimal()` | an `Int` or a fixed-width integer as a `Decimal[0]` |
| `x.to_f64()` | the nearest `F64` |
| `y.to_decimal(scale: s, rounding: r)` on an `F64` | an `Option[Decimal[s]]`: the float's exact binary value rounded once, or `None` for a NaN or an infinity |
| `parse_decimal(t, scale: s)` | the text `t`, such as an amount typed at a till, as a `Decimal[s]`; it fails with a `ParseError` on a text that is not a decimal, or that has a nonzero digit past the scale |

`divide` and `remainder` divide, so their divisor must be proved not zero, as an `Int` divisor is in [section 2.2](#division-by-zero-a-proof-obligation). A divisor that is a nonzero literal needs no proof.

### Each decimal form at work

The step writes each form:

```una include="steps/23-decimals/src/decimals.una#L7-L19" title="steps/23-decimals/src/decimals.una"
  const price: Decimal[2] = 19.90
  const fee: Decimal[2] = 5.0
  const rate: Decimal[4] = 0.0825
  @console.print("{price}, {fee} and {rate}")
  @console.print("{price + fee} and {price - rate}")
  @console.print("{price * rate} and {-price}")
  @console.print("{price == 19.9} and {rate < 0.1}")
  const tax = price * rate
  @console.print("{tax.rescale(scale: 2, rounding: HalfEven)} or {tax.rescale(scale: 2, rounding: AwayFromZero)}")
  @console.print("{price.widen(scale: 4)} and {price.rescale_exact(scale: 1)}")
  const total: Decimal[2] = 100.00
  @console.print("{total.divide(by: 3.00, scale: 2, rounding: HalfEven)}, {total.remainder(by: 3.00, scale: 2)} left")
  @console.print("{price.to_int(rounding: HalfAwayFromZero)}, {price.coefficient()} and {1_990.to_decimal()}")
```

```text include="steps/23-decimals/expected/output.txt#L1-L8"
19.90, 5.00 and 0.0825
24.90 and 19.8175
1.641750 and -19.90
true and true
1.64 or 1.65
19.9000 and 19.9
33.33, 0.0100 left
20, 1990 and 1990
```

Read it line by line:

- `fee` was written `5.0` and prints as 5.00: the literal is padded to the scale of its type.
- `price + fee` has scale 2, and `price - rate` scale 4, the larger of 2 and 4: 19.8175.
- `price * rate` has scale 6: 1.641750. A minus sign keeps the scale: −19.90.
- `price == 19.9` is `true`: a comparison is by value, across scales.
- The tax of 1.64175 cut to cents is 1.64 with `HalfEven`, the nearer cent, and 1.65 with `AwayFromZero`, since a dropped digit is not zero.
- `widen` adds zeros: 19.9000. `rescale_exact(scale: 1)` drops the final zero of 19.90, which the verifier proves is a zero, since `price` is a known literal.
- 100.00 divided by 3 is 33.33 at scale 2, and the remainder 0.0100 is what is left: 3 × 33.33 is 99.99. The remainder's scale is the larger of the dividend's scale and the divisor's scale plus the quotient's: here the larger of 2 and 2 + 2, so 4.
- `to_int` rounds 19.90 to 20. The coefficient of 19.90 is 1990, and `1_990.to_decimal()` is 1990 as a `Decimal[0]`.

A decimal also comes from a text and from an `F64`. The step ends with both:

```una include="steps/23-decimals/src/decimals.una#L23-L29" title="steps/23-decimals/src/decimals.una"
  const typed = "19.90"
  const typed_finer = "19.905"
  const read = attempt parse_decimal(typed, scale: 2)
  const refused = attempt parse_decimal(typed_finer, scale: 2)
  @console.print("{read} and {refused}")
  const scale_reading = 19.9
  @console.print("{scale_reading.to_decimal(scale: 2, rounding: HalfEven)} and {0.1.to_decimal(scale: 20, rounding: HalfEven)}")
```

```text include="steps/23-decimals/expected/output.txt#L10-L11"
Ok(19.90) and Err(NotADigit(5))
Some(19.90) and Some(0.10000000000000000555)
```

- `parse_decimal` reads an amount typed at a till. It can fail, so `attempt` keeps the outcome as a `Result`, which [section 7.4](/learn/failure/#s7-4) teaches: `Ok(19.90)` for "19.90", and `Err(NotADigit(5))` for "19.905", whose character at index 5, counted from 0, is a digit past the scale that is not a zero. Nothing is rounded on the way in.
- `to_decimal` on an `F64` gives an `Option` ([section 7.1](/learn/failure/#s7-1)): `Some` of the value, or `None` for a NaN or an infinity. The conversion starts from the float's exact binary value and rounds it once to the scale you ask for. So 19.9 at scale 2 is 19.90, while 0.1 at scale 20 is 0.10000000000000000555: the `F64` for 0.1 is slightly above 0.1, and its exact value, which has 55 digits after the point, is rounded here by `HalfEven` to 20 of them. Read money from text with `parse_decimal`, never through an `F64`.

### An invoice with tax and installments

The module `invoice` computes an order's tax, splits the total into seven weekly payments, and gives a price in another currency:

:::steps
```una include="steps/24-invoice/src/invoice.una" title="steps/24-invoice/src/invoice.una" verified="check, run, test"
module invoice

--- The amount of one line of an order: a price times a whole quantity, exact.
pub line(price: Decimal[2], quantity: Int) -> Decimal[2] = price * quantity.to_decimal()

--- The sales tax on a net amount: the exact product, rounded once to the cent, half away from zero.
pub tax(net: Decimal[2], rate: Decimal[4]) -> Decimal[2] = (net * rate).rescale(scale: 2,
  rounding: HalfAwayFromZero
)

--- One of `parts` equal payments of `total`, rounded down to the cent.
pub installment(total: Decimal[2], parts: Int) -> Decimal[2]
  requires parts >= 1
=
  total.divide(by: parts.to_decimal(), scale: 2, rounding: TowardZero)

--- The first payment: one installment, and the cents the equal payments leave over.
pub first_payment(total: Decimal[2], parts: Int) -> Decimal[2]
  requires parts >= 1
=
  total - installment(total, parts: parts) * (parts - 1).to_decimal()

--- A price in another currency, at a rate with six decimals, rounded once to the cent, half to even.
pub convert(price: Decimal[2], rate: Decimal[6]) -> Decimal[2] = (price * rate).rescale(scale: 2,
  rounding: HalfEven
)

test "half a cent rounds away from zero"
  do tax(10.00, rate: 0.0825)
  expect result == 0.83

test "the payments add up to the total"
  do first_payment(140.40, parts: 7) + installment(140.40, parts: 7) * 6.0
  expect result == 140.40

--- Prints the invoice of one order, paid in seven weekly payments.
pub main() -> Unit
  uses @console: Console[print]
=
  const lamp: Decimal[2] = 19.90
  const rug: Decimal[2] = 89.90
  const net = line(lamp, quantity: 2) + line(rug, quantity: 1)
  const sales_tax = tax(net, rate: 0.0825)
  const total = net + sales_tax
  @console.print("net {net}, tax {sales_tax}, total {total}")
  @console.print("first payment {first_payment(total, parts: 7)}, then 6 of {installment(total, parts: 7)}")
  @console.print("the lamp abroad: {convert(lamp, rate: 0.923_417)}")
```

1. **`price * quantity.to_decimal()`.** A quantity is a whole number, an `Int`. Turned into a `Decimal[0]`, it multiplies a `Decimal[2]` into a `Decimal[2]`: scale 2 plus scale 0.
2. **`(net * rate).rescale(scale: 2, rounding: HalfAwayFromZero)`.** The exact tax, a `Decimal[6]`, cut once to cents. The rule rounds half a cent away from zero, as the first test checks with a tax of exactly 0.825.
3. **`total.divide(by: parts.to_decimal(), scale: 2, rounding: TowardZero)`.** One installment, rounded down to the cent so that the payments never add up to more than the total. The `requires` line, a precondition of [section 2.3](#label-copies-as-one-byte-u8), says `parts` is at least 1, and from it the verifier proves the divisor is not zero.
4. **`total - installment(...) * (parts - 1).to_decimal()`.** The first payment takes the cents that the equal payments leave over, so the payments add up to the total exactly, as the second test checks.
5. **`(price * rate).rescale(scale: 2, rounding: HalfEven)`.** An exchange rate with six digits after the point, applied once and rounded once.
:::

`una run .` prints:

```text include="steps/24-invoice/expected/output.txt"
net 129.70, tax 10.70, total 140.40
first payment 20.10, then 6 of 20.05
the lamp abroad: 18.38
```

The net amount is 2 × 19.90 + 89.90, 129.70. The tax is 10.70025, which rounds to 10.70. The total, 140.40, divided by 7 is 20.057…, so each installment is 20.05, and the first payment is 140.40 − 6 × 20.05, 20.10. The lamp at 19.90 times 0.923417 is 18.3759983, which rounds to 18.38.

### How decimals behave

#### A literal is never rounded (U2037)

Write the tax rate of `decimals` at scale 2:

```text include="steps/25-literal-scale/expected/rendered.txt#L1-L8"
[U2037] Error: the literal `0.0825` has a nonzero digit beyond the scale of `Decimal[2]`, and a decimal literal is never rounded
   ╭─[ src/decimals.una:9:28 ]
   │
 9 │   const rate: Decimal[2] = 0.0825
   │                            ───┬──
   │                               ╰──── the literal `0.0825` has a nonzero digit beyond the scale of `Decimal[2]`, and a decimal literal is never rounded
   │
   │ Help: repair 1: give the literal its own type, as in `const fee: Decimal[4] = 0.0825`, or write at most 2 digits after the point
```

The message says why: `0.0825` has a nonzero digit past two digits after the point, and a literal is never rounded. The help gives both repairs, a type of a larger scale or fewer digits. Which is right depends on the rate, so `una fix` applies neither.

#### A quotient names its scale and its rounding (U2001)

Write an installment with `/`:

```text include="steps/26-slash/expected/rendered.txt#L1-L8"
[U2001] Error: `/` is not defined on `Decimal`; a quotient names its scale and its rounding
    ╭─[ src/invoice.una:15:3 ]
    │
 15 │   total / parts.to_decimal()
    │   ─────────────┬────────────
    │                ╰────────────── `/` is not defined on `Decimal`; a quotient names its scale and its rounding
    │
    │ Help: repair 1: write `x.divide(by: y, scale: 2, rounding: r)`, with the scale the quotient needs and, as `r`, the `Rounding` mode it needs: `HalfEven`, `HalfAwayFromZero`, `HalfTowardZero`, `TowardZero`, `AwayFromZero`, `TowardPositive` or `TowardNegative`
```

`/` is not defined on decimals. A quotient such as 140.40 / 7 has no end of digits, so the code must say where to cut it and how. The help names `divide` and lists the seven modes. The choice of mode is yours: the help does not pick one.

#### Dropping digits needs a rounding or a proof (U5001)

`rescale_exact` cuts digits without a rounding, so the verifier must prove that every digit it drops is a zero. Write the tax with it:

```text include="steps/27-rescale-exact/expected/rendered.txt#L1-L6,L14"
[U5001] Error: precondition `(net * rate) drops no nonzero digit at scale 2` of this call is refuted
   ╭─[ src/invoice.una:7:60 ]
   │
 7 │ pub tax(net: Decimal[2], rate: Decimal[4]) -> Decimal[2] = (net * rate).rescale_exact(scale: 2)
   │                                                            ──────────────────┬─────────────────
   │                                                                              ╰─────────────────── precondition `(net * rate) drops no nonzero digit at scale 2` of this call is refuted
   │ Note 2: counterexample: net = 0.01, rate = -0.0001
```

The obligation is that `net * rate` drops no nonzero digit at scale 2, and the counterexample gives values that break it: 0.01 times −0.0001 is −0.000001, which has a nonzero digit past the cents. A tax is rarely a whole number of cents, so it needs `rescale` with a mode. Use `rescale_exact` where you know the digits it drops are zeros, and the verifier can prove it.

#### A literal factor widens the scale (U2001)

Compute the net amount of `invoice` with a literal factor, `const net = 2.0 * lamp + rug`:

```text include="steps/28-literal-factor/expected/rendered.txt#L1-L6"
[U2001] Error: argument `net` of `tax` must be `Decimal[2]`, found `Decimal[4]`
    ╭─[ src/invoice.una:43:25 ]
    │
 43 │   const sales_tax = tax(net, rate: 0.0825)
    │                         ─┬─
    │                          ╰─── argument `net` of `tax` must be `Decimal[2]`, found `Decimal[4]`
```

In `2.0 * lamp`, the literal takes the scale of `lamp`, 2, and a product adds the scales: the result is a `Decimal[4]`. A `Decimal[4]` is not a `Decimal[2]`, so `tax` refuses it, and the same error comes for every later use. The fix is the one `invoice` uses: a whole quantity is an `Int`, and `quantity.to_decimal()` keeps the scale at 2. Where you do need fewer digits after a product, `rescale` names the rounding.

#### More rules of decimals

- **No negative zero.** `-0.00` is `0.00`.
- **The scale has a limit.** A product whose scales add up to more than 38 does not check (U2037).
- **Decimals print with their scale.** A `Decimal[2]` always prints two digits after the point, `-12.50` and `0.05`; a `Decimal[0]` prints as an integer.
- **Contracts.** A `requires` or an `ensures` may add, subtract and compare decimals, multiply one by a literal, and read its `coefficient()`. The verifier proves such facts as facts about whole numbers, the coefficients. `rescale`, `divide` and the other methods are code only: they may not appear in a contract.

### Whole cents or `Decimal`

Both are exact, and both keep money out of floating point. The difference is where the rounding lives:

:::decide
**Which to use:**

| The amount… | Use |
| --- | --- |
| Is always a whole number of cents: prices, totals, payments, refunds | `Int` cents, as the packing slip of this chapter does |
| Passes through a rate whose rule is to round down, on an amount that is never negative | `Int` cents, multiplied first and divided last, with a comment that says it rounds down |
| Passes through a rate, a share or a conversion with any other rounding rule, or on an amount that may be negative | `Decimal[s]`, and `rescale` or `divide` with the rule the business names |
| Has a scale set by law or by a contract, such as a rate with four or six digits | `Decimal[s]` of that scale |
| Is a measure, such as a weight, read from a device | `Int` in a small unit, or a floating-point type ([section 2.5](#s2-5)) |
:::

This is what the book does. Its store keeps every price, total and payment in `Int` cents, since each is a whole number of cents and `Int` is the simplest exact type. Several chapters apply a whole-percent discount to a price in `Int` cents that is never negative, in one of two forms, each rounding down on purpose, as the store's rule: `cents * (100 - percent) / 100` rounds the price down, and `price - price * off / 100` rounds the discount down, so the price rounds up. A tax or a conversion whose rule is another rounding, such as the invoice of this section, uses a `Decimal` and names the rounding.

### Check yourself: decimals

The step `decimals` ends with these lines:

```una include="steps/23-decimals/src/decimals.una#L20-L22" title="steps/23-decimals/src/decimals.una"
  const tea_per_gram: Decimal[3] = 0.125
  const credit: Decimal[3] = -0.125
  @console.print("{tea_per_gram.rescale(scale: 2, rounding: HalfEven)}, {tea_per_gram.rescale(scale: 2, rounding: HalfAwayFromZero)}, {credit.rescale(scale: 2, rounding: TowardNegative)}")
```

What does the last line print? Each value is exactly halfway between two numbers of cents.

:::answer Show the answer
```text include="steps/23-decimals/expected/output.txt#L9"
0.12, 0.13, -0.13
```

0.125 is halfway between 0.12 and 0.13. `HalfEven` takes the one whose last digit is even, 0.12. `HalfAwayFromZero` takes the larger in size, 0.13. `TowardNegative` takes the smaller number, and for −0.125 that is −0.13.
:::

## 2.5 Floating point: `F32` and `Complex`

### What a floating-point number is

A **floating-point** number is a number in scientific notation: a fixed count of significant digits, and an exponent that says where the point goes, as in 6.674 × 10⁻¹¹. The point "floats" to wherever the value needs it, so one type holds both the mass of a grain of salt and the distance to the moon. The price is precision: past its count of digits, a floating-point number keeps only the nearest value it can hold.

Think of a calculator with an eight-digit display. It shows 12345678 or 0.0012345678 just as well, but it cannot show 123456789 exactly: it keeps the first digits and the size.

You met `F64` in [Why money is whole cents](#why-money-is-whole-cents): 64 bits, in base two, with about 16 significant decimal digits. Edition `0.5` adds two more types:

- **`F32`**, the same idea in 32 bits, with about 7 significant digits. It takes half the memory of an `F64`, and it is the number that many devices, sensors, file formats and graphics programs read and write.
- **`Complex[F64]`** and **`Complex[F32]`**, the **complex numbers**: a pair of floating-point numbers, a real part and an imaginary part, with their own arithmetic. A complex number is also a point in a plane, or a turn and a stretch of that plane, which makes it a short way to compute with positions and rotations.

### Why the width of a float is in its type

The step shows what an `F32` keeps of a few values, beside an `F64`:

:::steps
```una include="steps/29-binary32/src/binary32.una" title="steps/29-binary32/src/binary32.una" verified="check, run"
module binary32

--- Prints what an `F32` keeps of a few values, beside an `F64`.
pub main() -> Unit
  uses @console: Console[print]
=
  const tenth: F32 = 0.1
  @console.print("0.1 as an F32: {tenth}, held exactly as {tenth.to_f64()}")
  @console.print("16777217 as an F32: {16_777_217.to_f32()}, and as an F64: {16_777_217.to_f64()}")
  const grams: F32 = 16_777_216.0
  @console.print("one gram more: {grams + 1.0}")
```

1. **`const tenth: F32 = 0.1`.** The literal becomes an `F32`, since the name's type says so.
2. **`tenth.to_f64()`.** The same value as an `F64`, which has the digits to show it exactly.
3. **`16_777_217.to_f32()`.** An `Int` turned into an `F32`, and the same `Int` turned into an `F64`.
4. **`grams + 1.0`.** One gram added to a total of 16,777,216 grams, in an `F32`.
:::

`una run .` prints:

```text include="steps/29-binary32/expected/output.txt"
0.1 as an F32: 0.1, held exactly as 0.10000000149011612
16777217 as an F32: 16777216.0, and as an F64: 16777217.0
one gram more: 16777216.0
```

- `0.1` prints as 0.1, but the `F32` holds 0.10000000149011612, the nearest value 32 bits can hold. An `F32` prints with the fewest digits that give back its exact value, as an `F64` does.
- An `F32` holds every whole number up to 16,777,216, which is 2²⁴, and from there on not every one. 16,777,217 becomes 16,777,216. An `F64` still holds it exactly.
- So a running total of grams in an `F32` stops counting at about 16.8 tonnes: one gram more is the same number.

In many languages a 32-bit float is silently widened to 64 bits in a mixed operation, or computed in 64 bits and rounded back, so the same program gives different digits on different machines. In Una an `F32` and an `F64` never mix in one operation: the code converts one of them, by name. The language's rule is that each `F32` operation is computed in 32 bits and rounded once, with no widening, so it gives the same bits in `una run` and in a built program, on every supported machine; each command first checks that the machine's floating-point setup is the default one, and stops with U6006 when it is not.

### How to write floating-point and complex values

#### `F32` values

A literal with a point becomes an `F32` where the context expects one: a name or a parameter of type `F32`, or the other operand of an operator or a comparison with an `F32`. Elsewhere it is an `F64`. An integer literal is never an `F32`: write `2.0`, not `2`.

#### Converting between the formats

- `x.to_f64()` turns an `F32` into an `F64`. It is exact: every `F32` is an `F64` too.
- `y.to_f32()` turns an `F64` into the nearest `F32`. A value too large becomes an infinity, never an error.
- `n.to_f32()` and `n.to_f64()` turn an `Int` or a fixed-width integer into the nearest float.

#### The finite kinds: `Finite64` and `Finite32`

A float may be an **infinity**, the result of an overflow or of a division by zero, or a **NaN**, "not a number", the result of 0.0 / 0.0. Neither is a measurement. Every module of edition `0.5` has two kinds that leave them out:

- `Finite64`, an `F64` whose `is_finite()` is true;
- `Finite32`, the same for `F32`.

A value becomes one through a branch: in `if grams.is_finite() then … else …`, the first branch may pass `grams` where a `Finite32` is expected, and the verifier proves it fits. The result of an operation on finite values is a plain `F64` or `F32` again, since the largest finite value plus itself is an infinity.

#### Complex numbers: `complex(re:, im:)`

- `complex(re: 3.0, im: 4.0)` makes a `Complex[F64]`; with two `F32` values it makes a `Complex[F32]`. Where the type is written, `const small: Complex[F32] = complex(re: 0.1, im: 0.2)`, both literals become `F32`.
- `z.re` and `z.im` are the two parts.
- `+`, `-`, `*` and `/` compute on two complex values of one type, and `-z` flips both signs.
- `z.conj()` flips the sign of the imaginary part, `z.norm_sqr()` is the square of the distance from zero, `re * re + im * im`, and `z.scale(by: k)` multiplies both parts by the real number `k`.
- `==` and `!=` compare both parts. Complex numbers have no order, so `<` and the other orderings do not check.

#### `simd` is an ordinary name

Earlier editions reserved the word `simd`. In edition `0.5` it is an ordinary name, so a function may be called `simd`, as in the next step.

### Each float form at work

The step's functions:

```una include="steps/30-floats/src/floats.una#simd..reading" title="steps/30-floats/src/floats.una"
--- How many `F32` values fit in a vector register of `bits` bits.
pub simd(bits: Int) -> Int = bits / 32

--- Twice a finite reading of the parcel scale. The result may overflow to an infinity, so it is an `F32`.
pub doubled(weight: Finite32) -> F32 = weight * 2.0

--- A reading of the parcel scale, doubled, or a note when the scale sent no finite number.
pub reading(grams: F32) -> Text = if grams.is_finite() then "{doubled(grams)} g" else "no reading"
```

And its `main`:

```una include="steps/30-floats/src/floats.una#L16-L28" title="steps/30-floats/src/floats.una"
  const weight: F32 = 1.5
  const heavier = weight + 0.25
  @console.print("{weight}, {heavier} and {weight.to_f64() * 2.0}")
  @console.print("{2.5.to_f32()} and {7.to_f32()}")
  @console.print("{reading(weight)} and {reading(infinity().to_f32())}")
  const spot = complex(re: 3.0, im: 4.0)
  const step = complex(re: 1.0, im: -2.0)
  @console.print("{spot + step}, {spot - step} and {spot * step}")
  @console.print("{spot / step} and {spot.conj()}")
  @console.print("{spot.re}, {spot.im}, {spot.norm_sqr()} and {spot.scale(by: 0.5)}")
  const small: Complex[F32] = complex(re: 0.1, im: 0.2)
  @console.print("{small}")
  @console.print("{simd(128)} values in 128 bits")
```

```text include="steps/30-floats/expected/output.txt#L1-L8"
1.5, 1.75 and 3.0
2.5 and 7.0
3.0 g and no reading
complex(re: 4.0, im: 2.0), complex(re: 2.0, im: 6.0) and complex(re: 11.0, im: -2.0)
complex(re: -1.0, im: 2.0) and complex(re: 3.0, im: -4.0)
3.0, 4.0, 25.0 and complex(re: 1.5, im: 2.0)
complex(re: 0.1, im: 0.2)
4 values in 128 bits
```

Read it line by line:

- `weight + 0.25` is an `F32` sum, since `0.25` takes the type of `weight`. `weight.to_f64() * 2.0` is an `F64` product.
- `2.5.to_f32()` converts an `F64` literal, and `7.to_f32()` an `Int` literal.
- `reading(weight)` passes the test `is_finite()`, so `doubled` gets a `Finite32` and gives 3.0. The infinity takes the other branch.
- The sum, difference and product of two complex numbers, then the quotient and the conjugate. (3 + 4i) × (1 − 2i) is 3 − 6i + 4i − 8i², and i² is −1, so it is 11 − 2i.
- `norm_sqr()` of 3 + 4i is 9 + 16, 25, and `scale(by: 0.5)` halves both parts.
- `small` is a `Complex[F32]`, and prints its parts as `F32` values.
- `simd(128)` is an ordinary call: 128 bits hold 4 values of 32 bits.

### Shelves on a floor plan

A floor plan of the store puts each shelf at a point: meters east as the real part, meters north as the imaginary part. A complex number then is a spot, and the arithmetic of complex numbers moves, turns and stretches the plan:

:::steps
```una include="steps/31-floor-plan/src/floor.una" title="steps/31-floor-plan/src/floor.una" verified="check, run"
module floor

--- The straight-line distance between two spots of the floor plan, in meters.
pub distance(start: Complex[F64], to: Complex[F64]) -> F64 = (to - start).norm_sqr().sqrt()

--- A spot as seen from another origin, such as a new entrance.
pub from_origin(spot: Complex[F64], origin: Complex[F64]) -> Complex[F64] = spot - origin

--- A spot after the plan turns about its origin by `heading`, a direction of length 1.
pub turned(spot: Complex[F64], heading: Complex[F64]) -> Complex[F64] = spot * heading

--- A spot on a plan drawn at another scale, in drawing units per meter.
pub drawn(spot: Complex[F64], per_meter: F64) -> Complex[F64] = spot.scale(by: per_meter)

--- Prints where two shelves are on the floor plan, and how far apart.
pub main() -> Unit
  uses @console: Console[print]
=
  const lamps = complex(re: 3.0, im: 4.0)
  const rugs = complex(re: 9.0, im: 12.0)
  @console.print("lamps to rugs: {distance(lamps, to: rugs)} m")
  const entrance = complex(re: 1.0, im: 1.0)
  @console.print("rugs from the side entrance: {from_origin(rugs, origin: entrance)}")
  const aisle_heading = complex(re: 0.6, im: 0.8)
  @console.print("lamps on the turned plan: {turned(lamps, heading: aisle_heading)}")
  @console.print("lamps on the drawing: {drawn(lamps, per_meter: 50.0)} mm")
```

1. **`(to - start).norm_sqr().sqrt()`.** The difference of two spots is the step from one to the other, and the square root of its `norm_sqr` is its length, the distance in a straight line.
2. **`spot - origin`.** A spot seen from another origin, such as a side entrance.
3. **`spot * heading`.** Multiplying by a complex number of length 1 turns the plan about its origin. `complex(re: 0.6, im: 0.8)` has length 1, since 0.36 + 0.64 is 1, and it turns the plan by about 53 degrees counterclockwise.
4. **`spot.scale(by: per_meter)`.** The plan drawn at another scale: 50 millimeters on the drawing for each meter of floor.
:::

`una run .` prints:

```text include="steps/31-floor-plan/expected/output.txt"
lamps to rugs: 10.0 m
rugs from the side entrance: complex(re: 8.0, im: 11.0)
lamps on the turned plan: complex(re: -1.4000000000000004, im: 4.800000000000001)
lamps on the drawing: complex(re: 150.0, im: 200.0) mm
```

The rugs are 6 meters east and 8 meters north of the lamps, so the distance is 10 meters. On the turned plan, the lamps are at −1.4 and 4.8, but the line shows −1.4000000000000004 and 4.800000000000001: 0.6 and 0.8 have no exact binary form, and each product rounds. A floor plan does not care about a few billionths of a millimeter. A sum of money would, which is why money is never a float.

### How floating point behaves

#### A literal without context is an `F64` (U2001)

Give the tare of the scale a name of its own, `const tare = 0.25`, and add it to `weight`:

```text include="steps/32-mixed-floats/expected/rendered.txt#L1-L8"
[U2001] Error: an operand of `+` must be `F32`, found `F64`
    ╭─[ src/floats.una:18:28 ]
    │
 18 │   const heavier = weight + tare
    │                            ──┬─
    │                              ╰─── an operand of `+` must be `F32`, found `F64`
    │
    │ Help: repair 1: convert it with `to_f32()`; edit src/floats.una:18:28..18:32 to "(tare).to_f32()"
```

`const tare = 0.25` has no type to expect, so `tare` is an `F64`, and `weight` is an `F32`. The two never mix. The help converts `tare` with `to_f32()`, an edit `una fix` applies; writing `const tare: F32 = 0.25` is the cleaner fix.

#### A complex value and a real one do not mix (U2001)

Multiply a spot of the floor plan by a real number with `*`:

```text include="steps/33-complex-real/expected/rendered.txt#L1-L8"
[U2001] Error: an operand of `*` must be `Complex[F64]`, found `F64`
    ╭─[ src/floor.una:13:72 ]
    │
 13 │ pub drawn(spot: Complex[F64], per_meter: F64) -> Complex[F64] = spot * per_meter
    │                                                                        ────┬────
    │                                                                            ╰────── an operand of `*` must be `Complex[F64]`, found `F64`
    │
    │ Help: repair 1: scale the complex value by the real one with `scale(by:)`; edit src/floor.una:13:65..13:81 to "(spot).scale(by: per_meter)"
```

`*` takes two complex values. To multiply both parts by a real number, `scale(by:)` says so, and the help rewrites the line to it.

#### More rules of floating point

- **No division obligation.** A float divided by zero gives an infinity, or a NaN for 0.0 / 0.0. It never stops the program, so a float division needs no proof.
- **Equality is identity.** `x == y` compares the bits: a NaN equals itself, and a negative zero does not equal a positive one. The methods `ieee_eq`, `ieee_lt` and their siblings compare as most other languages do.
- **No comparison with a literal zero.** `x == 0.0` does not check (U2033), since it would tell the two zeros apart. Write `x.is_zero()`, or an IEEE method such as `x.ieee_lt(other: 0.0)`.
- **No `mod` on floats.** Write `x.rem(by: y)`.
- **Scope.** Floats have no `exp`, `log`, `sin`, `cos` or `pow`, and complex numbers no `abs` or `sqrt`. An `F32` converts to a `Decimal` with `x.to_decimal(scale:, rounding:)`, which gives `None` for a NaN or an infinity.

### Which number to use

:::decide
**Which to use:**

| The number is… | Use |
| --- | --- |
| A count, a quantity, or money in whole cents | `Int` |
| Read or written with a set width by a device, a file format or a protocol | a fixed-width integer such as `U32` ([section 2.3](#s2-3)) |
| Money finer than a cent, or a rate, with a rounding rule | `Decimal[s]` ([section 2.4](#s2-4)) |
| A measurement, a position or a ratio, where a tiny error does not matter | `F64` |
| The same, stored or exchanged in 32 bits, such as a sensor's reading | `F32` |
| A measurement that must not be an infinity or a NaN | `Finite64` or `Finite32`, after a test with `is_finite()` |
| A point or a turn in a plane, or a signal with a phase | `Complex[F64]` or `Complex[F32]` |
:::

### Check yourself: floating point

Change `doubled` in `floats` so that it promises a finite result:

```diff include="steps/30-floats..steps/34-finite:src/floats.una" title="src/floats.una" context="0"
--- a/src/floats.una
+++ b/src/floats.una
@@ -7 +7 @@
-pub doubled(weight: Finite32) -> F32 = weight * 2.0
+pub doubled(weight: Finite32) -> Finite32 = weight * 2.0
```

Does it still check? And what does the last line of the step print?

```una include="steps/30-floats/src/floats.una#L29-L30" title="steps/30-floats/src/floats.una"
  const turn = complex(re: 0.0, im: 1.0)
  @console.print("{spot * turn} and {spot * turn * turn}")
```

:::answer Show the answer
It does not check:

```text include="steps/34-finite/expected/rendered.txt#L1,L14"
[U5001] Error: refinement `result.is_finite()` is refuted
   │ Note 2: counterexample: result = inf, weight = 2.1345912e38
```

Twice a finite `F32` may be an infinity: the counterexample is a weight of about 2.13 × 10³⁸, whose double is past the largest `F32`. The result is an `F32`, as the original says. The last line prints:

```text include="steps/30-floats/expected/output.txt#L9"
complex(re: -4.0, im: 3.0) and complex(re: -3.0, im: -4.0)
```

Multiplying by i, `complex(re: 0.0, im: 1.0)`, turns a point a quarter turn counterclockwise: 3 + 4i becomes −4 + 3i. Twice gives a half turn, −3 − 4i.
:::

## 2.6 Day-to-day: a packing slip

### What the program must do

A packing slip goes into every box the store ships. It names the order and the customer, lists each line of the order with its quantity, counts the units and the boxes, and gives the total paid. The warehouse prints it as the box is packed.

The design follows from the job and from what you have learned. Each line of the slip comes from its own function, which takes the values the line shows and gives back its text. Those functions have no `uses` line, so they print nothing, and a test can check each one by its result. `main` names the sample order's values with `const`, calls the functions, and prints what they give back, line by line.

### The slip's package and manifest

The program is one module, `slip`, in a package of its own, made as in [Each step is a package](#each-step-is-a-package), with this manifest:

```una include="day-to-day/ita.una" title="day-to-day/ita.una"
ita slip
  version 0.1.0
  edition 0.5

run
  entry slip
  grants
    console
```

### The lines of the slip

Nine functions, each with a doc comment, each written in the short form, on one line:

```una include="day-to-day/src/slip.una#title..closing" title="day-to-day/src/slip.una" caption="one function per line of the slip"
--- The first line of a slip: the order the box holds. The warehouse keeps an order's
--- number as an unsigned 32-bit number, so it is a `U32`.
pub title(order: U32) -> Text = "Packing slip for order {order}"

--- Where the box goes: the customer's number, a `U32` as well, and email address.
pub ship_to(customer: U32, email: Text) -> Text = "Ship to customer {customer} <{email}>"

--- One line of the order: how many units of a SKU, and what the SKU is.
pub item(quantity: Int, sku: Text, name: Text) -> Text = "  {quantity} x {sku}  {name}"

--- What one line of the order costs, in cents.
pub line_cents(quantity: Int, cents: Int) -> Int = quantity * cents

--- How many boxes the units need, at most `units_per_box` to a box: the units divided by it,
--- rounded up.
pub boxes(units: Int) -> Int
  requires units >= 0
=
  const units_per_box = 2
  (units + units_per_box - 1) / units_per_box

--- How much the order holds.
pub count_line(units: Int, lines: Int) -> Text = "{units} units in {lines} lines"

--- How many boxes the order ships in.
pub box_line(count: Int) -> Text = "Boxes in this shipment: {count}"

--- What the customer paid for the goods, in cents.
pub total_line(cents: Int) -> Text = "Total paid: {cents} cents"

--- The last line, the same on every slip.
pub closing() -> Text = "Questions? Write to orders@example.invalid and quote the order number."
```

Each function uses an idea of this chapter:

- `title` and `ship_to` take a `U32`. The warehouse keeps the numbers of orders and customers in 32 bits, so their type says so, and a number that does not fit is refused at the call.
- `item`, `count_line`, `box_line` and `total_line` put their parameters into a text with interpolation. `item` starts with two spaces, inside the text, so that the item lines stand out on paper.
- `line_cents` gives back an `Int`, not a text: it multiplies two `Int` values with `*`.
- `boxes` names the size of a box once, `units_per_box`, on a `const` line of its body; the body's last line is its result, a form that [section 3.4](/learn/text-and-conditions/#over-several-lines-a-block-in-each-branch) explains. It divides with `/`, which drops the remainder. Adding `units_per_box - 1` before dividing turns "rounded down" into "rounded up": with 2 to a box, 3 units need 2 boxes, and 4 units need 2 as well. A box of 3 is a change of one line. Its `requires units >= 0` is a precondition, as on `copies` in [section 2.3](#s2-3): an order never holds fewer than 0 units, and for -3 units the formula would give -1 boxes. `una check` proves it at each call: in `main`, `units` is the sum of two counts written in the program, and the tests pass numbers that are not negative.
- `closing` takes no parameters and always gives back the same text.

Money is in cents, as an `Int`: 1990 is 19 units of money and 90 cents. Whole cents never round, so the total is exact. [Exercise 3](#exercise-3-amounts-with-two-decimals) prints them with two decimals.

### Printing the slip

`main` names the order's values, computes what follows from them, then prints the slip one line at a time:

```una include="day-to-day/src/slip.una#main" title="day-to-day/src/slip.una" verified="check, run"
--- Prints the slip of order 1042: two desk lamps and one rug.
pub main() -> Unit
  uses @console: Console[print]
=
  const order: U32 = 1042
  const lamps = 2
  const rugs = 1
  const units = lamps + rugs
  const lamp_cents = line_cents(lamps, cents: 1990)
  const rug_cents = line_cents(rugs, cents: 4500)
  @console.print(title(order))
  @console.print(ship_to(318, email: "customer318@example.invalid"))
  @console.print(item(lamps, sku: "LAMP-01", name: "Desk lamp, brass"))
  @console.print(item(rugs, sku: "RUG-07", name: "Wool rug, 120 by 180 cm"))
  @console.print(count_line(units, lines: 2))
  @console.print(box_line(boxes(units)))
  @console.print(total_line(lamp_cents + rug_cents))
  @console.print(closing())
```

Read it in two parts:

1. **The six `const` lines** name the order's values. `order` is a `U32`, as `title` takes. `units` is the sum of the two quantities, and `lamp_cents` and `rug_cents` are what `line_cents` gives back for each line.
2. **The eight `print` lines** print the slip, each one calling the function of its line. `box_line(boxes(units))` calls `boxes` first, and passes its result to `box_line`.

`ship_to(318, …)` passes a literal where a `U32` is expected, so 318 is a `U32`. The calls with more than one argument label every argument after the first, as in chapter 1: `line_cents(lamps, cents: 1990)`.

### Why one function per line of the slip

Why so many small functions for a program this size? Each one is a line of the slip that someone may want to change: the wording of the closing line, the layout of an item, the size of a box. A change to one of them touches one line of code and its tests, and the header of each says, without a look at its body, that it only computes a text or a number. The same program written as one `main` with every text in place would be shorter, and nothing in it could be tested except by reading what it prints.

### Running it

In the `day-to-day` directory, `una run .` prints the slip shown in [What you'll build](#what-youll-build): the order and the customer, two item lines, three units in two lines, two boxes, and a total of 8480 cents, which is 2 × 1990 + 4500.

### The whole program

The whole file, to read in one piece or to copy:

```una include="day-to-day/src/slip.una" title="day-to-day/src/slip.una" caption="the whole program" verified="check, run, test"
module slip

-- A packing slip: the sheet that goes into the box with an order, so that the customer
-- can check what arrived. This version prints the slip of one sample order.

--- The first line of a slip: the order the box holds. The warehouse keeps an order's
--- number as an unsigned 32-bit number, so it is a `U32`.
pub title(order: U32) -> Text = "Packing slip for order {order}"

--- Where the box goes: the customer's number, a `U32` as well, and email address.
pub ship_to(customer: U32, email: Text) -> Text = "Ship to customer {customer} <{email}>"

--- One line of the order: how many units of a SKU, and what the SKU is.
pub item(quantity: Int, sku: Text, name: Text) -> Text = "  {quantity} x {sku}  {name}"

--- What one line of the order costs, in cents.
pub line_cents(quantity: Int, cents: Int) -> Int = quantity * cents

--- How many boxes the units need, at most `units_per_box` to a box: the units divided by it,
--- rounded up.
pub boxes(units: Int) -> Int
  requires units >= 0
=
  const units_per_box = 2
  (units + units_per_box - 1) / units_per_box

--- How much the order holds.
pub count_line(units: Int, lines: Int) -> Text = "{units} units in {lines} lines"

--- How many boxes the order ships in.
pub box_line(count: Int) -> Text = "Boxes in this shipment: {count}"

--- What the customer paid for the goods, in cents.
pub total_line(cents: Int) -> Text = "Total paid: {cents} cents"

--- The last line, the same on every slip.
pub closing() -> Text = "Questions? Write to orders@example.invalid and quote the order number."

--- Prints the slip of order 1042: two desk lamps and one rug.
pub main() -> Unit
  uses @console: Console[print]
=
  const order: U32 = 1042
  const lamps = 2
  const rugs = 1
  const units = lamps + rugs
  const lamp_cents = line_cents(lamps, cents: 1990)
  const rug_cents = line_cents(rugs, cents: 4500)
  @console.print(title(order))
  @console.print(ship_to(318, email: "customer318@example.invalid"))
  @console.print(item(lamps, sku: "LAMP-01", name: "Desk lamp, brass"))
  @console.print(item(rugs, sku: "RUG-07", name: "Wool rug, 120 by 180 cm"))
  @console.print(count_line(units, lines: 2))
  @console.print(box_line(boxes(units)))
  @console.print(total_line(lamp_cents + rug_cents))
  @console.print(closing())

test "the largest order number a U32 holds is printed in full"
  do title(4294967295)
  expect result == "Packing slip for order 4294967295"

test "an item line is indented and starts with the quantity"
  do item(2, sku: "LAMP-01", name: "Desk lamp, brass")
  expect result == "  2 x LAMP-01  Desk lamp, brass"

test "a line costs its quantity times the unit price"
  do line_cents(2, cents: 1990)
  expect result == 3980

test "a line of zero units costs nothing"
  do line_cents(0, cents: 1990)
  expect result == 0

test "an odd number of units needs one box more than half of them"
  do boxes(3)
  expect result == 2

test "an even number of units fills every box"
  do boxes(4)
  expect result == 2

test "a single unit needs a box of its own"
  do boxes(1)
  expect result == 1

test "no units need no box"
  do boxes(0)
  expect result == 0

test "the total is in cents"
  do total_line(8480)
  expect result == "Total paid: 8480 cents"
```

## 2.7 Testing it

### One test per function

Every function of the slip gives back a value, so each can have a test. A test earns its place where something can go wrong: a computation, the edge of a type, or a layout that is easy to break. Five of the nine functions have tests, in the form chapter 1 showed. `ship_to`, `count_line` and `box_line` only put their parameters into a fixed text, and `closing` always gives back the same text, so the run shows them. The form is `test` and its name, then `do` a call, then `expect result ==` the exact value. A test may expect a number as well as a text:

```una include="day-to-day/src/slip.una#L66-L72" title="day-to-day/src/slip.una" caption="two tests of line_cents"
test "a line costs its quantity times the unit price"
  do line_cents(2, cents: 1990)
  expect result == 3980

test "a line of zero units costs nothing"
  do line_cents(0, cents: 1990)
  expect result == 0
```

[Chapter 14](/learn/testing/#s14-1) covers tests in full.

### The edges of a computation

A computation can be right for the sample order and wrong elsewhere, so its tests try the edges too:

- `boxes` has four: an odd number of units, 3, which needs the rounding up; an even number, 4, which must not get a box too many; 1, the smallest order, which still needs a box; and 0, no units and no box.
- "the largest order number a U32 holds is printed in full" gives `title` 4294967295, the top of the `U32` range of [section 2.3](#s2-3).
- "a line of zero units costs nothing" covers a case the sample order never reaches.
- "an item line is indented and starts with the quantity" pins the two leading spaces, which are easy to lose in an edit and hard to see in the output.

A test that states the whole expected text catches a change of one character.

### Running the slip's tests

In the `day-to-day` directory, `una test .` prints:

```text include="day-to-day/expected/commands/test.txt#L2-L12"
test slip "the largest order number a U32 holds is printed in full" ... ok
test slip "an item line is indented and starts with the quantity" ... ok
test slip "a line costs its quantity times the unit price" ... ok
test slip "a line of zero units costs nothing" ... ok
test slip "an odd number of units needs one box more than half of them" ... ok
test slip "an even number of units fills every box" ... ok
test slip "a single unit needs a box of its own" ... ok
test slip "no units need no box" ... ok
test slip "the total is in cents" ... ok

9 tests: 9 passed, 0 failed
```

Each test takes one line of the report, so when one fails, the report names the line of the slip that changed.

### What the tests leave out: `main`

The tests do not call `main`. It only names values and prints what the functions give back, and the functions are what the tests cover. Most Una programs take this shape: a short `main` that prints, and functions with no `uses` line that hold the computations and their tests.

## 2.8 Common mistakes

Each mistake is a small change to `day-to-day/src/slip.una`, followed by what `una check .` reports. Read each diagnostic as [chapter 1](/learn/hello/#if-una-check-finds-a-mistake) shows: the message, then the place, then the help.

### Printing a number (U2001)

:::mistake
Print the total itself, instead of the line that holds it:

```diff include="day-to-day..mistakes/1:src/slip.una" context="1"
--- a/src/slip.una
+++ b/src/slip.una
@@ -54,3 +54,3 @@
   @console.print(box_line(boxes(units)))
-  @console.print(total_line(lamp_cents + rug_cents))
+  @console.print(lamp_cents + rug_cents)
   @console.print(closing())
```

```text include="mistakes/1/expected/rendered.txt#L1"
[U2001] Error: argument `line` of operation `Console.print` must be `Text`, found `Int`
```

*Why:* `print` takes a `Text`, and `lamp_cents + rug_cents` is an `Int`. Una turns no value into another type unless the code says so. The message names the parameter, `line`, the type it must have and the type it got.

*Fix:* put the number in a text, `"{lamp_cents + rug_cents}"`, or call `total_line`, which does. See [U2001](/docs/errors/U2001/).
:::

### A price with a decimal point (U2001)

:::mistake
Write the price of a lamp as it appears on a shelf tag:

```diff include="day-to-day..mistakes/2:src/slip.una" context="1"
--- a/src/slip.una
+++ b/src/slip.una
@@ -46,3 +46,3 @@
   const units = lamps + rugs
-  const lamp_cents = line_cents(lamps, cents: 1990)
+  const lamp_cents = line_cents(lamps, cents: 19.90)
   const rug_cents = line_cents(rugs, cents: 4500)
```

```text include="mistakes/2/expected/rendered.txt#L1"
[U2001] Error: argument `cents` of `line_cents` must be `Int`, found `F64`
```

*Why:* a literal with a point, such as `19.90`, is an `F64`, a number with a fraction, and the parameter `cents` of `line_cents` is an `Int`. An `F64` never turns into an `Int` on its own, since that would drop or round its fraction without a word. The marks point at the literal.

*Fix:* write the price in cents, `1990`, as every amount of the slip is. See [U2001](/docs/errors/U2001/).
:::

### A number with a leading zero (U0007)

:::mistake
Write the order number as a form would, with a leading zero:

```diff include="day-to-day..mistakes/3:src/slip.una" context="1"
--- a/src/slip.una
+++ b/src/slip.una
@@ -42,3 +42,3 @@
 =
-  const order: U32 = 1042
+  const order: U32 = 01042
   const lamps = 2
```

```text include="mistakes/3/expected/rendered.txt#L1-L12"
[U0007] Error: malformed integer literal `01042`
    ╭─[ src/slip.una:43:22 ]
    │
 43 │   const order: U32 = 01042
    │                      ──┬──
    │                        ╰──── malformed integer literal `01042`
    │
    │ Help: repair 1: write `1042`; edit src/slip.una:43:22..43:27 to "1042"
    │
    │ Note: run `una explain U0007` for an explanation
────╯
1 of 1 diagnostics have an edit that `una fix` applies (`una fix --dry-run` lists them)
```

*Why:* an integer literal has no leading zero, except `0` itself, so `01042` is a **malformed** literal: it breaks the rules of how a literal is written. The `Help` line gives the literal it means, and the last line of the output says that `una fix .` can make that edit.

*Fix:* write `1042`. A number whose zeros matter, such as a postal code, is a `Text`. See [U0007](/docs/errors/U0007/).
:::

### An `Int` where a `U32` is expected (U2001)

:::mistake
Leave out the type of `order`:

```diff include="day-to-day..mistakes/4:src/slip.una" context="1"
--- a/src/slip.una
+++ b/src/slip.una
@@ -42,3 +42,3 @@
 =
-  const order: U32 = 1042
+  const order = 1042
   const lamps = 2
```

```text include="mistakes/4/expected/rendered.txt#L1-L6"
[U2001] Error: argument `order` of `title` must be `U32`, found `Int`
    ╭─[ src/slip.una:49:24 ]
    │
 49 │   @console.print(title(order))
    │                        ──┬──
    │                          ╰──── argument `order` of `title` must be `U32`, found `Int`
```

*Why:* without a type, `const order = 1042` makes `order` an `Int`, and `title` takes a `U32`. The two are different types, and Una converts neither into the other on its own. The marks point at the argument, not at the `const`: the name is fine until it reaches a place that wants a `U32`.

*Fix:* write the type, `const order: U32 = 1042`, so that the literal is a `U32`. See [U2001](/docs/errors/U2001/).
:::

### A number too large for its type (U2022)

:::mistake
Give the order a number past the range of a `U32`:

```diff include="day-to-day..mistakes/5:src/slip.una" context="1"
--- a/src/slip.una
+++ b/src/slip.una
@@ -42,3 +42,3 @@
 =
-  const order: U32 = 1042
+  const order: U32 = 5_000_000_000
   const lamps = 2
```

```text include="mistakes/5/expected/rendered.txt#L1-L6"
[U2022] Error: the literal `5000000000` does not fit `U32`, which holds `0` to `4294967295`
    ╭─[ src/slip.una:43:22 ]
    │
 43 │   const order: U32 = 5_000_000_000
    │                      ──────┬──────
    │                            ╰──────── the literal `5000000000` does not fit `U32`, which holds `0` to `4294967295`
```

*Why:* a `U32` holds 0 to 4294967295, and 5000000000 is larger. The check refuses the literal at once, before any proof. The message writes the literal without its `_` and gives the range of the type.

*Fix:* use a number inside the range, or, when order numbers really grow past it, a wider type, `U64`, in `title` and in `main`. See [U2022](/docs/errors/U2022/).
:::

### One name made twice (U1002)

:::mistake
Copy the line of `lamps` for the rugs, and forget to change the name:

```diff include="day-to-day..mistakes/6:src/slip.una" context="1"
--- a/src/slip.una
+++ b/src/slip.una
@@ -44,3 +44,3 @@
   const lamps = 2
-  const rugs = 1
+  const lamps = 1
   const units = lamps + rugs
```

```text include="mistakes/6/expected/rendered.txt#L1-L13"
[U1002] Error: `lamps` is already bound in this scope; a local cannot rebind another
    ╭─[ src/slip.una:45:9 ]
    │
 44 │   const lamps = 2
    │         ──┬──
    │           ╰──── first defined here
 45 │   const lamps = 1
    │         ──┬──
    │           ╰──── `lamps` is already bound in this scope; a local cannot rebind another
    │
    │ Note: run `una explain U1002` for an explanation
────╯
[U1001] Error: cannot find name `rugs` in this module, its imports or the prelude
```

*Why:* a body makes each name once, so the second `const lamps` is refused, with marks on both lines. Three more diagnostics follow, each U1001: the lines that use `rugs` cannot find it, since no `const` makes it now. One slip, four reports: fix the first, and the others go with it.

*Fix:* write `const rugs = 1`. See [U1002](/docs/errors/U1002/).
:::

## 2.9 Exercises

The exercises come with the chapter's download, `02-numbers.tar.gz`. Each starts from `exercises/N/start`: the day-to-day program with the exercise's tests added at the end, and a **stub** of each function to write: its header, with a body that gives back a **placeholder**, a value of the right type that is not the answer, such as the empty text `""` or `0`. `una test .` fails there until the exercise is done. Work in this order:

1. Read the tests: they say what each function must give back.
2. Write the function's body, in place of the placeholder.
3. Run `una check .`, and fix what it reports.
4. Run `una test .` until every test passes, then `una run .` to see the slip.

### Exercise 1: the weight of the parcel

::::exercise
The warehouse wants the weight on the slip, in kilograms and grams. Write `weight_line(grams)`, which turns 2350 into `Parcel weight: 2 kg 350 g`. The start package ends with:

```una include="exercises/1/start/src/slip.una#L94-L103" title="exercises/1/start/src/slip.una"
--- The weight of a parcel, in kilograms and grams: 2350 is "Parcel weight: 2 kg 350 g".
pub weight_line(grams: Int) -> Text = ""

test "a weight shows whole kilograms and the grams left over"
  do weight_line(2350)
  expect result == "Parcel weight: 2 kg 350 g"

test "a parcel under one kilogram shows 0 kg"
  do weight_line(800)
  expect result == "Parcel weight: 0 kg 800 g"
```

:::hint
*Hint:* a kilogram is 1000 grams. `/` divides two `Int` values and drops the remainder, and `mod` gives the remainder: `2350 / 1000` is 2, and `2350 mod 1000` is 350. Both can go inside the braces of a text, as in [Putting values into a text](#putting-values-into-a-text).
:::

Check your answer with `una test .`. On the start package it reports:

```text include="exercises/1/start/expected/commands/test.txt#L11-L18"
test slip "a weight shows whole kilograms and the grams left over" ... FAILED
  src/slip.una:99: expect result == "Parcel weight: 2 kg 350 g"
  it is false, with `result` = `""`
test slip "a parcel under one kilogram shows 0 kg" ... FAILED
  src/slip.una:103: expect result == "Parcel weight: 0 kg 800 g"
  it is false, with `result` = `""`

11 tests: 9 passed, 2 failed
```

The placeholder gives back the empty text, `""`, which is what each report shows as `result`.

:::answer Answer (*check, run, test*; `exercises/1/answer`).
Give `weight_line` its body:

```diff include="exercises/1/start..exercises/1/answer:src/slip.una" context="1" title="src/slip.una"
--- a/src/slip.una
+++ b/src/slip.una
@@ -94,3 +94,3 @@
 --- The weight of a parcel, in kilograms and grams: 2350 is "Parcel weight: 2 kg 350 g".
-pub weight_line(grams: Int) -> Text = ""
+pub weight_line(grams: Int) -> Text = "Parcel weight: {grams / 1000} kg {grams mod 1000} g"
 
```

Each brace holds one computation, and the text puts the results in their places.
:::
::::

### Exercise 2: shipping and the amount to pay

::::exercise
The slip should also show the shipping charge, 450 cents for this order, and what the customer pays in all. Write `to_pay(goods, shipping)` and `pay_line(cents)`, and print two new lines after the total: `Shipping: 450 cents` and `To pay: 8930 cents`. The start package ends with:

```una include="exercises/2/start/src/slip.una#L94-L106" title="exercises/2/start/src/slip.una"
--- What the customer pays: the goods and the shipping, in cents.
pub to_pay(goods: Int, shipping: Int) -> Int = 0

--- The line with the amount to pay.
pub pay_line(cents: Int) -> Text = ""

test "shipping is added to the goods"
  do to_pay(8480, shipping: 450)
  expect result == 8930

test "the pay line is in cents"
  do pay_line(8930)
  expect result == "To pay: 8930 cents"
```

:::hint
*Hint:* `to_pay` adds its two parameters, and `pay_line` is written as `total_line` is. In `main`, give the sum of the two lines a name with `const`, so that both `total_line` and `to_pay` can use it, and print the new lines after the total.
:::

Check your answer with `una test .`, then `una run .` for the two new lines.

:::answer Answer (*check, run, test*; `exercises/2/answer`).
Give both functions their bodies, and print the new lines in `main`:

```diff include="exercises/2/start..exercises/2/answer:src/slip.una" context="1" title="src/slip.una"
--- a/src/slip.una
+++ b/src/slip.una
@@ -54,3 +54,7 @@
   @console.print(box_line(boxes(units)))
-  @console.print(total_line(lamp_cents + rug_cents))
+  const goods = lamp_cents + rug_cents
+  const shipping = 450
+  @console.print(total_line(goods))
+  @console.print("Shipping: {shipping} cents")
+  @console.print(pay_line(to_pay(goods, shipping: shipping)))
   @console.print(closing())
@@ -94,6 +98,6 @@
 --- What the customer pays: the goods and the shipping, in cents.
-pub to_pay(goods: Int, shipping: Int) -> Int = 0
+pub to_pay(goods: Int, shipping: Int) -> Int = goods + shipping
 
 --- The line with the amount to pay.
-pub pay_line(cents: Int) -> Text = ""
+pub pay_line(cents: Int) -> Text = "To pay: {cents} cents"
 
```

`goods` names the sum once and `shipping` the charge once, and two lines use each, so the slip cannot print one charge and add another. `to_pay(goods, shipping: shipping)` labels its second argument, as every argument after the first is labeled. When the value is a name equal to the label, the label may be left out, which [section 6.1](/learn/functions/#s6-1) teaches; this chapter writes it in full.
:::
::::

### Exercise 3: amounts with two decimals

::::exercise
Customers read `84.80` more easily than `8480 cents`. Write `amount(cents)`, which writes an amount of cents with two decimals, and use it in `total_line`, so that the slip says `Total paid: 84.80`. Watch the cents under ten: 1205 is `12.05`, not `12.5`. The start package ends with:

```una include="exercises/3/start/src/slip.una#L94-L107" title="exercises/3/start/src/slip.una"
--- An amount of cents with two decimals: 8480 is "84.80", and 1205 is "12.05".
pub amount(cents: Int) -> Text = ""

test "an amount has two decimals"
  do amount(8480)
  expect result == "84.80"

test "cents under ten keep their zero"
  do amount(1205)
  expect result == "12.05"

test "less than one unit starts with 0"
  do amount(7)
  expect result == "0.07"
```

:::hint
*Hint:* write the whole units, a point, and then the two digits of the cents one by one: the tens of cents and the cents left over. Each is a `/` or a `mod` of `cents`, or both. For 1205: the units are `1205 / 100`, 12; the cents are `1205 mod 100`, 5; the tens of cents are `5 / 10`, 0; and the last digit is `5 mod 10`, 5.
:::

Check your answer with `una test .`, then `una run .` for the new total. The test of `total_line` must change too, since the line it tests changes.

:::answer Answer (*check, run, test*; `exercises/3/answer`).
Give `amount` its body, and use it in `total_line` and its test:

```diff include="exercises/3/start..exercises/3/answer:src/slip.una" context="1" title="src/slip.una"
--- a/src/slip.una
+++ b/src/slip.una
@@ -33,3 +33,3 @@
 --- What the customer paid for the goods, in cents.
-pub total_line(cents: Int) -> Text = "Total paid: {cents} cents"
+pub total_line(cents: Int) -> Text = "Total paid: {amount(cents)}"
 
@@ -89,8 +89,8 @@
 
-test "the total is in cents"
+test "the total is an amount"
   do total_line(8480)
-  expect result == "Total paid: 8480 cents"
+  expect result == "Total paid: 84.80"
 
 --- An amount of cents with two decimals: 8480 is "84.80", and 1205 is "12.05".
-pub amount(cents: Int) -> Text = ""
+pub amount(cents: Int) -> Text = "{cents / 100}.{cents mod 100 / 10}{cents mod 10}"
 
```

`cents mod 100 / 10` is the tens of cents, and `cents mod 10` the cents left over, so each digit is printed on its own and a zero is never lost. This works for an amount that is not negative; a refund would need the rule of [Euclidean division](#euclidean-division), and a choice that [section 3.4](/learn/text-and-conditions/#s3-4) teaches.
:::
::::

## 2.10 Recap and reference

### With your agent

:::agents
The loop: `una --json check .`, then `una fix .`, then `una test .`. U0007 carries an exact edit, the literal rewritten, which `una fix` applies. U5001 has a counterexample and repairs in words only, so the agent writes the change. U2001 carries one for some causes, such as `to_f32()`; U1001, U1002, U2022 and U2037 carry none.

A rule to paste into the agent's instructions: *`Int` is unbounded and exact, with Euclidean `/` and `mod`; money is `Int` cents, rounded down by `/` only where that is the rule and amounts are never negative, else `Decimal[s]` with a named rounding, never a float; every division by a value that is not a nonzero literal, and every operation or narrowing on a fixed-width type, is a proof obligation; types never convert implicitly.*

Not for the agent to decide alone: which repair a refuted overflow gets. A guard, a wider type, `wrapping_add` and `saturating_add` all pass, but each answers differently at the counterexample, `facings = 255`: 256 in a wider type, 0 wrapped, 255 saturated. Each answer, like a `Decimal`'s `Rounding`, is a decision about the program.

What you review: the repair chosen for each U5001, and any type that changed in a header; `una report .` counts the obligations proven, refuted and unknown. The diagnostic, as the agent reads it:

```json include="steps/16-overflow/expected/commands/json.txt#L2"
{"schema":"una.diagnostics/1","diagnostics":[{"schema":"una.diagnostic/1","code":"U5001","severity":"error","domain":"verification","message":"overflow obligation `facings + 1 in 0..255` is refuted","primary":{"file":"src/printer.una","start":{"line":5,"col":33},"end":{"line":5,"col":44}},"related":[],"obligation":{"id":"ob-9672d7f4aadd","kind":"overflow","goal":"facings + 1 in 0..255","status":"refuted"},"counterexample":{"bindings":[{"name":"facings","value":255}]},"repairs":[{"rank":1,"escape_cost":0,"description":"guard the operation with `if facings.to_int() + 1 in 0..255`","edit":null},{"rank":2,"escape_cost":0,"description":"give the values a wider type, converting them explicitly","edit":null},{"rank":3,"escape_cost":0,"description":"if wrapping or saturating is meant, use `wrapping_add`, `saturating_add` or their siblings","edit":null}],"explain":"una explain U5001"}],"fixable":0}
```
:::

### Recap

:::recap
- Every value has a type. `print` takes a `Text`; put a number into one with braces: `"{units} units"`.
- `const name = value` names a value; `const name: Type = value` also states its type. A body makes each name once.
- `Int` is a whole number of any size, so a sum or a product is exact.
- Keep money in `Int` cents. `order * 15 / 100` rounds down: use it only for a round-down rule on amounts never negative; otherwise `Decimal[s]` with a named rounding.
- `*`, `/` and `mod` come before `+` and `-`, left to right; parentheses change the order.
- `/` and `mod` are Euclidean. A divisor that may be zero is refuted with a counterexample.
- A fixed-width type such as `U8` has a set size; every operation on it is proved to fit.
- Number types never mix: convert with `to_int()` or `to_decimal()`, or narrow with `to_u8()` and its proof.
:::

### Reference

:::reference
- Construct pages: [source files, comments and literals](/docs/language/lexical-structure/), [functions](/docs/language/functions/), [`test`](/docs/language/examples/test/)
- Configuration: [`edition`](/docs/configure/package/edition/)
- Commands: [`una check`](/docs/cli/check/), [`una run`](/docs/cli/run/), [`una test`](/docs/cli/test/), [`una fix`](/docs/cli/fix/), [`una explain`](/docs/cli/explain/)
- Standard library: [the prelude](/docs/std/) (`abs`, `min`, `max`, `Rounding`, `Finite64`, `Finite32`)
- Diagnostics: [U0007](/docs/errors/U0007/), [U1001](/docs/errors/U1001/), [U1002](/docs/errors/U1002/), [U2001](/docs/errors/U2001/), [U2022](/docs/errors/U2022/), [U2037](/docs/errors/U2037/), [U5001](/docs/errors/U5001/)
- Specification: [lexical structure](/docs/spec/01-lexical-structure/), [grammar](/docs/spec/02-grammar/), [types](/docs/spec/03-types/), [dynamic semantics](/docs/spec/11-dynamic-semantics/), [verification](/docs/spec/12-verification/), [the standard library](/docs/spec/14-standard-library/), [fixed-width integers](/docs/spec/18-fixed-width-integers/), [numerics](/docs/spec/29-numerics/) (§16 `Decimal`, §18 `F32` and the finite kinds, §19 `Complex`)
:::
