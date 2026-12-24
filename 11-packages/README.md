---
learn: "11"
title: Packages and modules
editions: ["0.5"]
codes: [U1001, U1002, U1003, U1004, U1008, U1009, U3020, U3021, U5001, U7001, U7008, U7009, U7012]
time: 35
builds: A store's invoice, split into modules for money, the catalog, prices and the invoice itself
prerequisites: ["1", "6", "7"]
template: 2
nav: ["Packages and modules", "pub and import", "The manifest and the lock", "Path dependencies", "Day-to-day: the store's invoice", "Testing it", "Common mistakes", "Exercises", "Recap and reference"]
---

# 11 Packages and modules

A program of one file is easy to read until it grows. Then the price rules, the catalog and the invoice text sit side by side, any function can call any other, and a reader cannot tell which functions other parts of the program are meant to use. In Una a package is split into modules, one file each. A module shares only what it marks `pub`, and every other module names what it takes with `import`. This chapter splits a store's invoice into modules, shows how one module shares a function with another, walks through `ita.una` and `ita.lock`, and uses a second package with only the authority the store grants it.

## What you'll build

:::build
An invoice for a small store, split into five modules: one for money, one for the catalog, one for prices, one for the invoice lines, and one that runs it all. Each module has its own tests, and `una test` runs them together. The invoice reads:

```text include="day-to-day/expected/output.txt"
2 x Desk lamp at 19.90 (members 17.91): 39.80
1 x Oak desk at 249.00 (members 224.10): 249.00
CHAIR-09: not in the catalog
```

You will learn to:

- lay out a package: one module per file, named after its path under `src/`;
- decide what a module shares with `pub`, and take it elsewhere with `import`;
- read and write `ita.una`, and know what `ita.lock` pins;
- use another package from `deps/` with `needs`, and grant it only what it must have;
- keep the imports free of cycles, and test a package of several modules with one command.
:::

## Why it works this way

In many languages, a file can see a great deal it never asked for: every public name of every file in the project, globals, and whatever an import brings in with it. Splitting a program into files does not, by itself, say which parts are the interface of a file and which are its details. A dependency added by one line in a manifest can bring in code that reads files or opens connections, and nothing in the caller's code shows it. In Una, a dependency receives only the capabilities its package grants it, within a ceiling written in the manifest ([section 11.4](#s11-4)).

Una keeps the structure small and visible:

:::steps
1. **One file is one module, and its path is its name.** `src/store/money.una` holds the module `store.money`, and nothing else.
2. **Private by default.** A declaration is visible outside its module only when it says `pub`. A `pub` function's header is its contract with the rest of the package, so it declares its `uses` and `fails`, as [section 6.3](/learn/functions/#s6-3) and [section 7.2](/learn/failure/#s7-2) showed.
3. **Every import is named.** `import store.money (format)` takes one declaration, by name. There is no import of everything.
4. **The manifest is checked.** `ita.una` holds a fixed set of sections and lines, and a section or line that una does not know is an error, not a setting that is silently ignored.
:::

> [!KEY]
> A module's `pub` declarations are its interface, and its imports say exactly what it uses of other modules. Both are in the source, where a reviewer reads them.

## 11.1 Packages and modules

### What a package and a module are

Think of a store's binder of procedures. The binder holds everything the staff need, and tabbed sections divide it: one for the till, one for deliveries, one for returns. A clerk looking for the refund rules opens one section, not the whole binder.

A **package** is the binder: one program, kept in one directory with everything `una` needs to check and run it. A **module** is one section: a single file of Una code under the package's `src/` directory. [Chapter 1](/learn/hello/#s1-2) made packages of one module each. A program grows by adding modules, and each module holds the code about one subject.

A few words name the parts, and the rest of the chapter uses them:

- A **path** is where a file sits, written as the directories that lead to it: `src/store/money.una` is the file `money.una` in the directory `store`, inside `src`.
- A **module path** is a module's name, built from its file's path: drop `src/` and `.una`, and write `.` for each `/`. So `src/store/money.una` holds the module `store.money`. Each part between dots is a **segment**. In chapter 1, every module path had one segment, such as `morning`.
- A **declaration** is a top-level item of a module: a function, a kind, a predicate and the like, each starting at the left edge of the file.
- The **entry** is the module that `una run` starts, the one with `pub main`.

Each example of this chapter is a package of its own, a step, made as [chapter 2](/learn/numbers/#each-step-is-a-package) explains; the chapter's download, `11-packages.tar.gz`, holds every one of them.

### Why a program is split into modules

Every module has its own set of names, so one module cannot declare two things with the same name. Here is a store's program kept in one module. It formats an amount of money, and it also formats a tax rate, and both functions are called `format`:

```una include="steps/01-one-file/src/store.una" title="steps/01-one-file/src/store.una"
module store

--- An amount in cents as a person reads it: 1990 is "19.90".
format(cents: Int) -> Text
=
  const rest = cents mod 100
  if rest < 10 then "{cents / 100}.0{rest}" else "{cents / 100}.{rest}"

--- A tax rate as a person reads it: 8 is "8%".
format(percent: Int) -> Text = "{percent}%"

pub main() -> Unit
  uses @console: Console[print]
=
  @console.print("a lamp costs {format(1990)}, with tax at {format(8)}")
```

`una check .` reports:

```text include="steps/01-one-file/expected/rendered.txt"
[U1002] Error: `format` is defined twice in this module, both times as a function
    ╭─[ src/store.una:10:1 ]
    │
  4 │ format(cents: Int) -> Text
    │ ───┬──
    │    ╰──── first defined here
    │
 10 │ format(percent: Int) -> Text = "{percent}%"
    │ ───┬──
    │    ╰──── `format` is defined twice in this module, both times as a function
    │
    │ Note: run `una explain U1002` for an explanation
────╯
```

The first line names the problem: `format` is defined twice. The two marks point at both declarations, so you see which one came first. Inside one module, a name means one thing, and the checker refuses to guess which `format` a call means.

In one file, every new function has to find a name that no other function of the whole program uses, and every function can call every other. As the file grows, so do both problems: names get longer to stay apart, and a change to any helper can affect any line of the program. Modules solve both. Each module has its own names, so the money module and the tax module can each have a `format` of their own. And each module decides which of its declarations other modules may use, which [section 11.2](#s11-2) covers.

### How to write a module

The next step splits a store's program into two modules. `store.money` formats an amount, and `store.app` prints with it:

```una include="steps/02-modules/src/store/money.una" title="steps/02-modules/src/store/money.una" verified="check"
module store.money

--- An amount in cents as a person reads it: 1990 is "19.90".
pub format(cents: Int) -> Text
=
  const rest = cents mod 100
  if rest < 10 then "{cents / 100}.0{rest}" else "{cents / 100}.{rest}"
```

```una include="steps/02-modules/src/store/app.una" title="steps/02-modules/src/store/app.una" verified="check, run"
module store.app

import store.money (format)

pub main() -> Unit
  uses @console: Console[print]
=
  @console.print("a lamp costs {format(1990)}, a desk {format(24905)}")
```

`una run .` prints:

```text include="steps/02-modules/expected/output.txt"
a lamp costs 19.90, a desk 249.05
```

A module file has three parts, always in this order:

:::steps
1. **The `module` line.** The first line of the file names the module: `module store.money`. It must be the module path of the file's own path.
2. **The imports.** Zero or more `import` lines, each naming a module of the package and the declarations it takes: `import store.money (format)`. [Section 11.2](#s11-2) covers imports.
3. **The declarations.** The functions, kinds and other declarations of the module, in any order, separated by blank lines. All of them see each other: a function can call one declared further down.
:::

Two smaller things in this step. `pub` before `format`, the word [section 6.3](/learn/functions/#s6-3) introduced, is what lets the module `store.app` call it; [section 11.2](#s11-2) shows how one module takes a function from another. `cents mod 100` is the remainder of dividing `cents` by 100, as `/` is the quotient: 1990 divided by 100 is 19, remainder 90 ([section 2.2](/learn/numbers/#s2-2) covers both).

#### The entry module in `ita.una`

`una check .` checks every module, but `una run .` must know where to start. The manifest, `ita.una`, says so: the line `entry` of the section `run` is a module path, here `store.app`, and that module has the `pub main`.

```una include="steps/02-modules/ita.una" title="steps/02-modules/ita.una"
ita store
  version 0.1.0
  edition 0.5

run
  entry store.app
  grants
    console
```

[Section 11.3](#s11-3) explains every line of this file.

### Modules at every depth

A module path has as many segments as its file has directories under `src/`, plus one for the file. This step has three modules at three depths:

| File | Module |
| --- | --- |
| `src/app.una` | `app` |
| `src/store/money.una` | `store.money` |
| `src/store/tax/rates.una` | `store.tax.rates` |

The tax module knows the store's sales tax, and has a `format` of its own, for percentages:

```una include="steps/03-paths/src/store/tax/rates.una" title="steps/03-paths/src/store/tax/rates.una" verified="check"
module store.tax.rates

--- The store's sales tax, in percent.
const rate: Int = 8

--- The tax on an amount, in cents, rounded down.
pub tax_cents(cents: Int) -> Int = cents * rate / 100

--- The rate as a person reads it: 8 is "8%".
pub rate_text() -> Text = format(rate)

--- A percentage as a person reads it.
format(percent: Int) -> Text = "{percent}%"
```

The entry is `app`, a module of one segment, directly under `src/`:

```una include="steps/03-paths/src/app.una" title="steps/03-paths/src/app.una" verified="check, run"
module app

import store.money (format)
import store.tax.rates (rate_text, tax_cents)

pub main() -> Unit
  uses @console: Console[print]
=
  const cents = 1990
  @console.print("a lamp costs {format(cents)}, and tax at {rate_text()} adds {format(tax_cents(cents))}")
```

```una include="steps/03-paths/ita.una" title="steps/03-paths/ita.una"
ita store
  version 0.1.0
  edition 0.5

run
  entry app
  grants
    console
```

`una run .` prints:

```text include="steps/03-paths/expected/output.txt"
a lamp costs 19.90, and tax at 8% adds 1.59
```

Two functions called `format` now live in one package without a clash: `store.money` has one, and `store.tax.rates` has another. `app` imports only the money one, and calls the tax module's `rate_text`, which uses its own `format` inside.

### How una finds and checks the modules

#### Every file under `src/` is a module

There is no list of modules to keep up to date. `una check .` reads every `.una` file under `src/`, checks all of them together, and reports each diagnostic with its file. A new file is part of the package as soon as it exists, and a deleted file is gone from it. Hidden entries, whose names start with a dot, are skipped.

A directory under `src/` only groups modules: it is not a module itself, and it needs no file of its own. `src/store/` holds `store.money`, but there is no module `store`.

#### The `module` line must match the path

A file whose `module` line does not match its path is U1008, at that line, with a repair that writes the right path. [A module header that does not match its path](#a-module-header-that-does-not-match-its-path-u1008) shows one.

#### The rules for a module path

Each segment is a lower-case name, as a function's name is: a lower-case letter, then lower-case letters, digits and underscores, such as `store`, `tax_rates` or `v2`. It may not contain `__` or end with `_` (U1005), and it may not be a keyword.

Paths that start with `std` or `prelude` belong to the standard library. Add a file `src/std/money.una` to the package of the last step, and `una check .` reports:

```text include="steps/04-reserved/expected/rendered.txt"
[U1009] Error: module `std.money` starts with `std`, a segment that only the standard library may use
   ╭─[ src/std/money.una:1:1 ]
   │
 1 │ module std.money
   │ ────────┬───────
   │         ╰───────── module `std.money` starts with `std`, a segment that only the standard library may use
   │
   │ Note: run `una explain U1009` for an explanation
───╯
```

The standard library has its own modules there, such as `std.host`, so a package may not add any. Choose another first segment, such as `store`.

#### Where checking and running start

`una check .` and `una test .` take every module. `una run .` starts at `main` in the entry module, and runs only what `main` calls. A module that nothing calls is still checked, and its tests still run under `una test .`.

### Grouping and moving modules

Group modules by what they are about, not by what kind of declaration they hold: `store.money` keeps the type of an amount, its formatting and its tests together. A reader who wants to know how amounts are printed then opens one file.

A module path follows the file system, so moving a file renames its module. The checker then reports the header that no longer matches, and every import of the old name, so nothing is left pointing at a module that is gone.

:::decide
**Which to use:**

| You have… | Use |
| --- | --- |
| A small program, a few functions about one subject | One module, such as `src/app.una` |
| Code about two subjects, such as money and the catalog | One module per subject |
| Several modules about one area | A directory for the area: `src/store/money.una`, `src/store/catalog.una` |
| A helper that two modules need | Its own module, or the module that owns its subject, imported by both |
:::

### Check yourself: module paths

The file `src/store/tax/rates.una` of [Modules at every depth](#modules-at-every-depth) now starts with a shorter line:

```diff include="steps/03-paths..steps/05-tax-header:src/store/tax/rates.una" context="0" title="src/store/tax/rates.una"
--- a/src/store/tax/rates.una
+++ b/src/store/tax/rates.una
@@ -1 +1 @@
-module store.tax.rates
+module tax.rates
```

The rest of the package is unchanged, and `app` still imports `store.tax.rates`. What does `una check .` report? Count the diagnostics before you open the answer.

:::answer Show the answer
Four diagnostics, three of them in `app`:

```text include="steps/05-tax-header/expected/diagnostics.txt"
error U1001 at src/app.una:4:8: module `store.tax.rates` is not a module of this package; the standard modules that can be imported are `std.host`, `std.testing`, `std.time`, `std.drive`, `std.collections` and `std.limit`
error U1001 at src/app.una:10:61: cannot find name `rate_text` in this module, its imports or the prelude
error U1001 at src/app.una:10:87: cannot find name `tax_cents` in this module, its imports or the prelude
error U1008 at src/store/tax/rates.una:1:8: module `tax.rates` is in `src/store/tax/rates.una`, which must hold module `store.tax.rates`
```

The file still sits at `src/store/tax/rates.una`, so its module must be `store.tax.rates` (U1008, with a repair that writes it). And since no file now holds `store.tax.rates`, the import in `app` names a module that does not exist (U1001), and the two names it imported cannot be found. Fix the `module` line, and all four go away: when several diagnostics appear at once, look first for the one the others follow from.
:::

## 11.2 `pub` and `import`

### What `pub` and `import` do

[Section 6.3](/learn/functions/#s6-3) compared a module to a shop: its public functions are the counter, where anyone may ask, and its private ones the back room. Until now every program was one module, so the counter had no other customers. With several modules, it does:

- **`pub`**, short for public, makes a declaration visible to the other modules of the package.
- A declaration without `pub` is **private**: only its own module can use it, as before.
- A module's **interface** is the set of its `pub` declarations: what the rest of the package may rely on.
- An **import** is a line at the top of a module that takes declarations of another module by name, so the module can use them as if they were its own. `import store.money (format)` takes `format` from `store.money`.

A module sees exactly three sources of names: its own declarations, the names it imports, and the **prelude**, the functions and types that every module sees without importing, such as `List`, `Option` and `Console`.

### Why a module keeps its helpers private

A helper is often written for one job, and assumes things that its module guarantees. Here is the money code again, in one module. `format` handles a negative amount, a refund, by putting the minus sign in front and passing the amount without its sign to `digits`. `digits` was written for amounts of 0 or more. Nothing stops `main` from calling it directly:

```una include="steps/06-helper/src/store.una" title="steps/06-helper/src/store.una" verified="check, run"
module store

--- An amount in cents as a person reads it: 1990 is "19.90", and -150 is "-1.50".
format(cents: Int) -> Text = if cents < 0 then "-{digits(0 - cents)}" else digits(cents)

--- The digits of an amount of 0 or more, with two after the point.
digits(cents: Int) -> Text
=
  const rest = cents mod 100
  if rest < 10 then "{cents / 100}.0{rest}" else "{cents / 100}.{rest}"

pub main() -> Unit
  uses @console: Console[print]
=
  @console.print("a refund of 150 cents, by format: {format(-150)}")
  @console.print("the same refund, by digits: {digits(-150)}")
```

`una run .` prints:

```text include="steps/06-helper/expected/output.txt"
a refund of 150 cents, by format: -1.50
the same refund, by digits: -2.50
```

The second line is wrong: a refund of 150 cents is 1.50, not 2.50. `digits` divides with Una's division, which rounds down, toward the smaller number: -150 / 100 is -2, and the remainder is 50 ([section 2.2](/learn/numbers/#s2-2) shows why). That is right for the job `digits` was written for, and wrong for any other. Here that job is stated only in a doc comment, which the checker does not read; a `requires cents >= 0` on `digits` would state it, and the checker would reject this call ([section 5.1](/learn/contracts/#s5-1)).

When `digits` is private to `store.money`, no other module can call it, so it can only be reached through `format`, which keeps its assumption. The module can also change `digits`, rename it or delete it, and no code outside it breaks. [Private stays private](#private-stays-private) shows what happens when another module tries.

### How to write `pub`

Write `pub` at the very start of the declaration, before its name:

```una include="steps/07-imports/src/store/money.una#format" title="steps/07-imports/src/store/money.una"
--- An amount in cents as a person reads it: 1990 is "19.90", and -150 is "-1.50".
pub format(cents: Int) -> Text = if cents < 0 then "-{digits(0 - cents)}" else digits(cents)
```

`pub` goes on a function, a kind or a predicate, and on two declarations of later chapters: a capability and a handler ([chapter 12](/learn/capabilities/)), and a policy ([chapter 17](/learn/information-flow/)). A `test` or a `requirement` is never `pub`: a test belongs to its module, as [Tests of private functions](#tests-of-private-functions) shows.

A `pub` function promises its callers a header they can rely on, so it writes every clause: its `uses` and its `fails`. A private function may leave them to inference ([section 6.3](/learn/functions/#s6-3), [section 7.2](/learn/failure/#s7-2)), since all its callers are in its own module. Give every `pub` declaration a doc comment (`---`), since other modules read it to learn what the declaration does.

### How to write an import

An import line has four parts:

:::steps
```una include="steps/07-imports/src/store/app.una#L3-L4" title="steps/07-imports/src/store/app.una"
import store.catalog (Product, find)
import store.money (format)
```

1. **`import`.** The keyword that starts the line.
2. **`store.catalog`.** The module path of a module of the same package, or of a standard module.
3. **`(Product, find)`.** In parentheses, each declaration the line takes, by its name, separated by commas. At least one name, and each name once.
4. **`import store.money (format)`.** One line per module: a module that takes names from two modules has two import lines. They come right after the `module` line, before any declaration, sorted by module path, with the names inside each sorted too, names with a capital letter first: `una fmt .` keeps them in that order.
:::

There is no form that imports every name of a module, and no form that imports a module without naming what it takes. A reader of the import lines knows exactly which names come from where.

#### Functions

An imported function is used by its plain name, `format(1990)` or `find(catalog, sku)`, as if the importing module had declared it. The same holds for an imported predicate ([section 5.3](/learn/contracts/#s5-3)).

#### Record kinds, with their constructor and fields

Importing a record kind brings its type, its constructor and its fields. This step's catalog module shares a record, `Product`, and a function that looks a product up, both `pub`:

:::steps
```una include="steps/07-imports/src/store/catalog.una" title="steps/07-imports/src/store/catalog.una" verified="check"
module store.catalog

import store.money (Cents)

--- A product the store sells.
pub kind Product
  sku: Text
  name: Text
  cents: Cents

--- The product with a SKU in a catalog, or `None` for a SKU the catalog does not list.
pub find(catalog: List[Product],
  sku: Text
) -> Option[Product] = catalog.first_where(keep: fn(product) -> product.sku == sku)
```

1. **`import store.money (Cents)`.** A module imports what it uses, even another module's kinds. `Cents`, an `Int` that is never below zero, is a refined kind of [section 5.3](/learn/contracts/#s5-3). `Product.cents` is a `Cents`, so a negative price cannot be built anywhere in the package.
2. **`pub kind Product`.** The record, its constructor and its fields are part of the interface. A module that imports `Product` can write `Product(sku: …, name: …, cents: …)` and read `product.name`.
3. **`pub find(...)`.** The lookup: the first product of the list whose SKU matches, found with `first_where` ([section 10.3](/learn/collections/#s10-3)), or `None` ([section 7.1](/learn/failure/#s7-1)). The catalog is a parameter, so each caller passes the list of products it works with.
:::

A capability and a handler, which [chapter 12](/learn/capabilities/) teaches, are shared and imported in the same way: `pub` on the declaration, and the name in an import.

#### Sum kinds, with their variants

Importing a sum kind brings its variants with it, so the importing module can build them. This step has a module that tells whether a shelf can sell a SKU:

```una include="steps/08-import-forms/src/store/stock.una" title="steps/08-import-forms/src/store/stock.una" verified="check"
module store.stock

--- Whether a shelf can sell a SKU now.
pub kind Availability = InStock(units: Int) | SoldOut

--- The availability of a shelf that holds `units` units.
pub availability(units: Int) -> Availability = if units > 0 then InStock(units: units) else SoldOut
```

The app imports `Availability`, and with it `InStock` and `SoldOut`:

```una include="steps/08-import-forms/src/store/app.una" title="steps/08-import-forms/src/store/app.una" verified="check, run"
module store.app

import std.host (Console)
import store.stock (Availability, availability)

--- What a shelf card says.
card(sku: Text, stock: Availability) -> Text
=
  when stock
    is InStock(units) -> "{sku}: {units} in stock"
    is SoldOut -> "{sku}: sold out"

--- Prints the card of each shelf.
report(cards: List[Text]) -> Unit
  uses @console: Console[print]
=
  for line in cards
    @console.print(line)

pub main() -> Unit
  uses @console: Console[print]
=
  const lamp = card("LAMP-01", stock: availability(4))
  const desk = card("DESK-02", stock: availability(0))
  const chair = card("CHAIR-09", stock: SoldOut)
  report([lamp, desk, chair])
```

```text include="steps/08-import-forms/expected/output.txt"
LAMP-01: 4 in stock
DESK-02: sold out
CHAIR-09: sold out
```

`card` writes the kind in a parameter's type, and `main` builds a variant, `SoldOut`, so both need the import. A `when` needs no import to match a variant, even in a module that did not import the kind: its arms take the variants of the value's type, whatever module declared it.

#### The host's capabilities: `std.host`

The same step also writes `import std.host (Console)`. `std.host` is one of the standard modules a package can import. It holds the host's capabilities, such as `Console` and `Clock` ([chapter 12](/learn/capabilities/#s12-2)), which the prelude already puts in every module. So the import changes nothing but makes the source explicit, and you may leave it out. Another standard module, `std.testing`, holds helpers for tests; the answer to [Check yourself: module paths](#check-yourself-module-paths) shows a diagnostic that lists them all.

### A private helper next to a public function

Back to money, now split into modules. `store.money` keeps the helper, `digits`, next to its public `format`. Here `digits` also states its job in code, `requires cents >= 0`, so the checker proves at each call that the amount is not negative: in `format`, the `else` branch has `cents >= 0`, and the other branch passes `0 - cents` where `cents < 0`. The precondition and privacy do different work: the precondition makes every call meet the rule, and privacy keeps other modules from depending on `digits` at all.

```una include="steps/07-imports/src/store/money.una" title="steps/07-imports/src/store/money.una" verified="check"
module store.money

--- An amount of money in cents, never below zero.
pub kind Cents = Int where it >= 0

--- An amount in cents as a person reads it: 1990 is "19.90", and -150 is "-1.50".
pub format(cents: Int) -> Text = if cents < 0 then "-{digits(0 - cents)}" else digits(cents)

--- The digits of an amount of 0 or more, with two after the point.
digits(cents: Int) -> Text
  requires cents >= 0
=
  const rest = cents mod 100
  if rest < 10 then "{cents / 100}.0{rest}" else "{cents / 100}.{rest}"
```

The app takes what it needs from the two modules, one name at a time:

```una include="steps/07-imports/src/store/app.una" title="steps/07-imports/src/store/app.una" verified="check, run"
module store.app

import store.catalog (Product, find)
import store.money (format)

--- Why a price could not be shown.
kind PriceError = | NotListed(sku: Text)

--- The price of a SKU in a catalog, as a person reads it.
price_tag(sku: Text, catalog: List[Product]) -> Text
  fails PriceError
=
  const product = find(catalog, sku)
    if none fail NotListed(sku)
  "{product.name}: {format(product.cents)}"

pub main() -> Unit
  uses @console: Console[print]
=
  const catalog = [Product(sku: "LAMP-01", name: "Desk lamp", cents: 1990)]
  const lamp = attempt price_tag("LAMP-01", catalog)
  const chair = attempt price_tag("CHAIR-09", catalog)
  @console.print("{lamp}")
  @console.print("{chair}")
```

```text include="steps/07-imports/expected/output.txt"
Ok("Desk lamp: 19.90")
Err(NotListed("CHAIR-09"))
```

`PriceError` and `price_tag` have no `pub`, so they belong to `store.app` alone. A private function may leave its `fails` to inference, but `price_tag` writes it, so its header can be read without its body. `price_tag` calls `find` and `format` by their plain names, since the import lines name them. It also writes `Product` in a parameter's type, `List[Product]`, and `main` builds one, so `Product` is imported too. `attempt` keeps each lookup's outcome as a `Result` ([section 7.4](/learn/failure/#s7-4)), and the two lines print them: the lamp's text, and the failure for a SKU the catalog does not list.

### How names are found

#### Where a name comes from

When a module uses a name, una looks for it in this order, and the first place that has it wins:

1. the local names: parameters, `const` and `var` bindings and the like;
2. the module's own declarations;
3. the names it imports, and the variants of the sum kinds it imports;
4. the prelude.

A name found nowhere is U1001, "cannot find name … in this module, its imports or the prelude". [Using a name you did not import](#using-a-name-you-did-not-import-u1001) shows it. An import of a module that the package does not have, or of a name that the module does not declare, is U1001 too.

#### Private stays private

Try to import `digits` into the app:

```diff include="steps/07-imports..steps/09-private:src/store/app.una" context="0" title="src/store/app.una"
--- a/src/store/app.una
+++ b/src/store/app.una
@@ -4 +4 @@
-import store.money (format)
+import store.money (digits, format)
```

`una check .` reports:

```text include="steps/09-private/expected/rendered.txt"
[U1004] Error: function `digits` is private to module `store.money`
    ╭─[ src/store/app.una:4:21 ]
    │
  4 │ import store.money (digits, format)
    │                     ───┬──
    │                        ╰──── function `digits` is private to module `store.money`
    │
    ├─[ src/store/money.una:10:1 ]
    │
 10 │ digits(cents: Int) -> Text
    │ ───┬──
    │    ╰──── declared here without `pub`
    │
    │ Help: repair 1 (widens visibility: every module may then call it: check that it belongs to the module's interface): declare `digits` with `pub`; edit src/store/money.una:10:1..10:1 to "pub "
    │
    │ Note: run `una explain U1004` for an explanation
────╯
```

Read it from the top. The first line names the problem and the module that owns the function. The first mark points at the name in the import, and the second at the declaration in `store.money`, "declared here without `pub`". The help line offers the repair, adding `pub`, but marks it as one that **widens visibility**: every module may then call it. `una fix .` does not apply such a repair by itself. Making a helper public is a decision about the module's interface, and you take it by editing the declaration, with a doc comment for its new callers.

#### One name, one meaning

An import and a declaration of the same module share one set of names, so a module cannot declare a name it also imports, and cannot import one name from two modules. Both are U1002, as two declarations of one name are ([An import that clashes with a declaration](#an-import-that-clashes-with-a-declaration-u1002)). A declaration or an import may reuse a name of the prelude: the module's own wins.

#### No cycles

If `store.money` imports `store.pricing`, then `store.pricing` cannot import `store.money`, directly or through other modules. A loop of imports is an **import cycle**, U1003 ([An import cycle](#an-import-cycle-u1003)). Without cycles, every module can be read, and checked, after the modules it uses.

### Choosing what to share and what to import

:::decide
**Which to use:**

| You want… | Use |
| --- | --- |
| A function, kind or predicate that other modules need | `pub`, with a doc comment, and every clause of its header written |
| A helper that only this module uses | no `pub`: it stays private, and may infer its `uses` and `fails` |
| A declaration of another module | `import module.path (name, …)`, one name per declaration |
| A host capability's name, written explicitly | `import std.host (Console)`, optional, since the prelude has it |
| The same helper in two modules | One `pub` declaration in the module it belongs to, imported by the other |
:::

Share as little as the other modules need. Every `pub` declaration is a promise: changing its header changes every module that uses it.

### Check yourself: names and imports

The app of [A private helper next to a public function](#a-private-helper-next-to-a-public-function) changes one line: `price_tag` now calls `digits` directly, without importing it.

```diff include="steps/07-imports..steps/10-unimported:src/store/app.una" context="0" title="src/store/app.una"
--- a/src/store/app.una
+++ b/src/store/app.una
@@ -15 +15 @@
-  "{product.name}: {format(product.cents)}"
+  "{product.name}: {digits(product.cents)}"
```

Does it check? If not, which code does `una check .` report: U1004, since `digits` is private, or another one?

:::answer Show the answer
It does not check, and the code is U1001, not U1004:

```text include="steps/10-unimported/expected/rendered.txt#L1"
[U1001] Error: cannot find name `digits` in this module, its imports or the prelude
```

The app never imported `digits`, so the name is in none of its three sources: its declarations, its imports and the prelude. U1004 is reported only when an import names a private declaration, as in [Private stays private](#private-stays-private). Either way, the fix is the same: call `format`, which is public and handles every amount.
:::

## 11.3 The manifest and the lock

### What a manifest is

A **manifest** is a file that describes a package to the tools: its name, its version, which edition of the language it is written in, and how to run it. In edition `0.5`, the edition of this chapter's packages, it is `ita.una`, at the root of the package (editions `0.1` to `0.3` use `una.toml` instead, [chapter 19](/learn/editions/)). Every command reads it before it reads any module.

`ita.una` is written in Una's own layout, as [chapter 1](/learn/hello/#making-the-package) showed, but it holds no code: no expressions and no conditions, only settings. You need four of its rules:

- The **head** comes first: `ita` and the package's name, then lines indented by two spaces under it, such as `version 0.2.0`.
- A **section** is a group of settings, opened by its name at the start of a line of its own, such as `run`. Its lines are indented under it, and it runs until the next section.
- A value is written as it is, with no quotes and no `=`: a version (`0.2.0`), a module path (`store.app`), a name (`PII`) or a whole number (`0`). Only a few lines, such as a `files` grant, take a text in double quotes.
- A line that starts with `--` is a comment, for people only, as in a module.

### Why the manifest is checked

A settings file that accepts anything turns a typing mistake into a setting that silently does nothing. Here a manifest means to allow each module one use of `checked` ([chapter 7](/learn/failure/#s7-5)), and misspells the line:

```diff include="steps/11-manifest..steps/12-misspelt:ita.una" context="0" title="ita.una"
--- a/ita.una
+++ b/ita.una
@@ -12 +12 @@
-  checked per module 0
+  checked per modules 1
```

`una check .` reports:

```text include="steps/12-misspelt/expected/rendered.txt"
[U7008] Error: a line of `escapes` is `checked per module <n>`
    ╭─[ ita.una:12:3 ]
    │
 12 │   checked per modules 1
    │   ──────────┬──────────
    │             ╰──────────── a line of `escapes` is `checked per module <n>`
    │
    │ Note: run `una explain U7008` for an explanation
────╯
```

U7008 is the code of a manifest una cannot accept. It points at the line, and its message gives the form that a line of `escapes` must have. In a tool that ignored unknown lines, the budget would silently stay at 0, and the mistake would show up later, as an error at the first `checked` of some module, far from its cause. Here it shows up at the line that has it.

### How to write `ita.una`

`ita.una` holds the head, then the sections the package needs. No other section or line is allowed. The sections appear in a fixed order; of those of this chapter, `labels`, `trusted` and `escapes` come before `run`, and a section out of its place is U7008 too. Two more sections, `boundaries` and `contracts`, put limits on what code may do; [chapter 13](/learn/authority/) covers them.

#### The head: what the package is

| Line | Value |
| --- | --- |
| `ita <name>` | The first line: the package's name, such as `ita store`. |
| `version` | The package's own version, three whole numbers separated by dots, `MAJOR.MINOR.PATCH`, such as `0.2.0`, optionally followed by a pre-release suffix, such as `0.2.0-beta.1`. Any other form, such as `0.2`, is U7008. |
| `edition` | The edition of Una its modules are written in: `0.4` or `0.5` in `ita.una` ([chapter 19, Editions](/learn/editions/)). Every package of this chapter uses `0.5`. |

The head is required, with both of its lines.

#### `run`: what `una run` starts and grants

| Line | Value |
| --- | --- |
| `entry` | The module path of the module whose `pub main` `una run` starts. |
| `grants` | The host capabilities the run is given, one per line indented under it, such as `console`, besides those of a `--grant` flag ([section 12.2](/learn/capabilities/#s12-2)). |

#### `labels`, `trusted` and `escapes`

| Section and its lines | Value |
| --- | --- |
| `labels`, one category per line | The categories that labels may name, such as `PII`. A label marks data, such as a customer's address, whose flow through the program Una follows ([chapter 17, Information flow](/learn/information-flow/)). |
| `trusted`, one module path per line | The modules that may declare policies, the rules that let labeled data out, each also marked `trusted module` in its header ([chapter 17](/learn/information-flow/)). |
| `escapes`, the line `checked per module <n>` | How many uses of `checked` each module may have, 0 by default ([section 7.5](/learn/failure/#s7-5)). |

These three are optional. Without them, a package has no label categories, no trusted modules and a budget of 0.

### A manifest, section by section

Here is a manifest that uses the head and three sections, with a comment on each:

```una include="steps/11-manifest/ita.una" title="steps/11-manifest/ita.una"
-- The package: its name, its version, and the edition of the language it is written in.
ita store
  version 0.2.0
  edition 0.5

-- The categories that labels may name.
labels
  PII

-- How many uses of `checked` each module may have.
escapes
  checked per module 0

-- What `una run` starts, and the host capabilities it grants, besides those of a `--grant` flag.
run
  entry store.app
  grants
    console
```

The package still runs as before, with the same modules. Only `ita.una` changed.

### Dependencies on other packages

A package depends on another package only through a section of `ita.una`, `needs`, which names each package it uses and the directory that holds it, its **path dependencies** ([section 11.4](#s11-4)). Without a `needs` section, a package imports only its own modules and the standard modules, such as `std.host` and `std.testing`. Importing anything else says so:

```text include="steps/13-no-dependencies/expected/rendered.txt#L1"
[U1001] Error: module `vendor.tax` is not a module of this package; the standard modules that can be imported are `std.host`, `std.testing`, `std.time`, `std.drive`, `std.collections` and `std.limit`
```

So everything a package runs is in its own `src/`, the prelude, the standard modules, a dependency it names in `needs`, or the host capabilities that `una run` grants, in `grants` of `run` or by a `--grant` flag. Code from elsewhere, such as a supplier's library, is copied into `src/` as modules of the package, or named in `needs`. Either way, `una check` checks it with the package, as one program. Code copied into `src/` is called **vendored** code, and [chapter 13](/learn/authority/) shows how to put a limit on what such a module may do.

### `ita.lock`

`ita.lock` is the other file at the root of every package. It pins the verifier, the part of una that proves contracts ([chapter 5](/learn/contracts/#s5-1)), so that every machine gets the same answers. You never write it: `una ita lock` reads `ita.una` and writes it, and its first line says not to edit it. The lock of the day-to-day package is:

```una include="day-to-day/ita.lock" title="day-to-day/ita.lock"
-- Written by `una ita`; do not edit.
lock 1

solver
  encoding "una-smt-1"
  name "z3"
  version "5.1.0"
  logic "QF_UFLIA"
  steps 5000000
  seed 0
```

Its section `solver` has six lines:

| Line | What it fixes |
| --- | --- |
| `encoding` | How una writes its questions for the solver: `"una-smt-1"` |
| `name` and `version` | The solver and its exact version: `"z3"`, `"5.1.0"` |
| `logic` | The kind of arithmetic the questions use: `"QF_UFLIA"` |
| `steps` | How much work the solver may do on one question before it answers "unknown" |
| `seed` | The solver's starting point, so its search runs the same way every time |

A package with path dependencies has one more section in its lock for each of them, with its version, a digest of its files and what its code uses ([section 11.4](#s11-4)). With the same sources, `ita.una` and lock, `una check` gives the same diagnostics and the same proofs on every machine. A missing lock is U7009, "the package has no ita.lock; run `una ita lock`", and so is a lock with a missing or unknown line. A solver of another version is U5003. Run `una ita lock` again only to adopt a new solver, in a change of its own.

### How the manifest is checked

- A section or a line that is not one of the forms of this section is U7008, at its line: an unknown section, a misspelt line, a line given twice, or a section out of its order.
- A value of the wrong form, such as a version that is not `MAJOR.MINOR.PATCH`, an `entry` that names no module of the package, or a missing `version` or `edition` line, is U7008 too.
- A manifest error does not stop the check: the modules are still checked, and their diagnostics are reported with it. When una cannot tell the edition, as with no `edition` line, the modules are checked in an older edition, so a manifest error can bring other diagnostics with it, which go away once it is fixed.
- `una run .` also checks that `main`'s `uses` are granted: a capability that `main` uses but neither `grants` nor a `--grant` flag grants stops the run before it starts (U3012, [section 12.2](/learn/capabilities/#s12-2)).

:::decide
**Which to use:**

| The setting… | Belongs in |
| --- | --- |
| Is about the whole package: its name, edition, entry or grants | `ita.una` |
| Is about how the verifier answers | `ita.lock`, written by `una ita lock`, never edited |
| Is about one function: what it may do or how it fails | The function's header, in the module |
| Limits what code may do, reviewed apart from the code | The section `contracts` or `boundaries` of `ita.una` ([chapter 13](/learn/authority/)) |
:::

### Check yourself: a manifest

This manifest writes the version as a single number:

```diff include="steps/11-manifest..steps/14-number:ita.una" context="0" title="ita.una"
--- a/ita.una
+++ b/ita.una
@@ -3 +3 @@
-  version 0.2.0
+  version 2
```

Does the package check? If not, where does `una check .` point?

:::answer Show the answer
It does not check:

```text include="steps/14-number/expected/rendered.txt"
[U7008] Error: expected a version after `version`, found `2`
   ╭─[ ita.una:3:11 ]
   │
 3 │   version 2
   │           ┬
   │           ╰── expected a version after `version`, found `2`
   │
   │ Note: run `una explain U7008` for an explanation
───╯
```

A version in `ita.una` is three whole numbers separated by dots, and `2` is only one: the mark points at the value. Write it in full, `version 2.0.0`. Every other line of the file is right, but this value is not a version: una checks the form of each value too, not only the names of the sections and lines.
:::

## 11.4 Path dependencies

### What a path dependency is

Think of a store that ships its parcels with a carrier. The carrier hands over its rate card and its label printer, and the store uses both without rewriting them. The carrier's code is not the store's, and it is kept apart: its own name, its own version, its own files.

A **dependency** is another package that your package uses. A **path dependency** is a dependency that sits in a directory next to your package, here under `deps/`, rather than one fetched from elsewhere. You name it in the section `needs` of `ita.una`, and from then on your modules import its modules as they import their own. `una check` reads the dependency's modules with yours and checks them together, as one program: no step builds, installs or runs anything of it first.

Path dependencies need edition `0.4` or later. Like everything of editions `0.4` and `0.5`, they are a preview, so their rules may still change before the edition is stable.

### Why a dependency starts with no authority

In many languages, adding a dependency is one line of a manifest, and the code it brings runs with everything the program may do: it can read files, open connections or print, and nothing at the call shows it. A new version can start doing any of that with no change to your code.

Una turns that around. A dependency's functions declare their `uses` as any function does, but a dependency holds no capability of its own. It receives one only when your code hands it over at a call, and only within a **ceiling** that your `ita.una` writes for it with `may` lines, the most it may ever be handed. Your code hands it over with `with`, or inside a function value it passes as an argument. Without `may` lines the ceiling is empty: the dependency reaches no console, no clock and no file, whatever its code says. Every module of a dependency is a boundary, the construct of [section 13.2](/learn/authority/#s13-2), with that ceiling.

### How to write a need

A path dependency takes two things: the dependency itself, a package under `deps/`, and a need in your `ita.una` that names it.

#### The dependency: a package under `deps/`

The dependency is a package like yours, with an `ita.una` and a `src/`, in a directory of its own under `deps/`. Here the carrier's package is `parcels`, in `deps/parcels/`:

```una include="steps/15-path-dependency/deps/parcels/ita.una" title="steps/15-path-dependency/deps/parcels/ita.una"
ita parcels
  version 1.2.0
  edition 0.5
```

Its head names it, `parcels`, with its own version and edition. Its edition is yours or an earlier one; a later edition is U7012. The dependencies of this book hold their head only. In una 0.5.7, a path dependency may not have `needs`, labels, boundaries or contracts of its own (U7008 at your need), and its `run` and `sources` sections, if it has them, are not read. It may have trusted modules, as [Trusted modules: a second grant](#trusted-modules-a-second-grant) explains.

Its modules are named by their paths under its own `src/`, as yours are, but from the dependency's root. The rate card is `src/rates.una`, the module `rates`:

```una include="steps/15-path-dependency/deps/parcels/src/rates.una" title="steps/15-path-dependency/deps/parcels/src/rates.una" verified="check"
module rates

--- A parcel's weight in grams: at least 1.
pub kind Grams = Int where it >= 1

--- The postage of a parcel, in cents: 450 for the first 500 g, and 120 for each 500 g or part of it after that.
pub postage(grams: Grams) -> Int
  ensures result >= 450
=
  450 + 120 * ((grams - 1) / 500)

test "the first 500 g cost the base fee"
  do postage(500)
  expect result == 450

test "one gram more starts the next step"
  do postage(501)
  expect result == 570
```

`Grams` is a refined kind ([section 5.3](/learn/contracts/#s5-3)): a weight of at least 1 g. `postage` is a step formula: `(grams - 1) / 500` counts the 500 g steps after the first, so 500 g costs 450 cents and 501 g costs 570. Its `ensures` is proven for every weight it accepts.

The label printer is the module `label`, which imports `rates` by its path in its own package:

```una include="steps/15-path-dependency/deps/parcels/src/label.una" title="steps/15-path-dependency/deps/parcels/src/label.una" verified="check"
module label

import rates (Grams, postage)

--- Prints the shipping label of one parcel: its order, its weight and its postage in cents.
pub print_label(order: Text, grams: Grams) -> Unit
  uses @console: Console[print]
=
  @console.print("{order} | {grams} g | {postage(grams)} cents")
```

#### The need: `from path` and `accept name`

Your `ita.una` names the dependency in a section `needs`, which comes right after the head:

```una include="steps/15-path-dependency/ita.una" title="steps/15-path-dependency/ita.una"
ita store
  version 0.1.0
  edition 0.5

needs
  parcels from path "deps/parcels"
    accept name

run
  entry store.app
  grants
    console
```

:::steps
1. **`needs`.** The section of dependencies, one need per line indented under it.
2. **`parcels`.** The dependency's name, as the head of its `ita.una` says. It is also its **local name**, the first part of the path of each of its modules in your package: its `rates` is your `parcels.rates`.
3. **`from path "deps/parcels"`.** The directory that holds it, relative to your package, in double quotes. A path need has no version: the version is the one in the dependency's own `ita.una`.
4. **`accept name`.** A line under the need, indented once more. A published package could carry the same name, `parcels`; this line says that you mean this directory under this name, so a local directory never takes the place of another package by accident.
:::

#### Another local name: `as`

When the dependency's name would clash with a name of your own, or a shorter name reads better, `as` gives it another local name. Only the local name changes: the imports use it, and the lock does not mention it.

```diff include="steps/15-path-dependency..steps/17-local-name:ita.una" context="0" title="ita.una"
--- a/ita.una
+++ b/ita.una
@@ -6 +6 @@
-  parcels from path "deps/parcels"
+  parcels as post from path "deps/parcels"
```

```diff include="steps/15-path-dependency..steps/17-local-name:src/store/app.una" context="0" title="src/store/app.una"
--- a/src/store/app.una
+++ b/src/store/app.una
@@ -3 +3 @@
-import parcels.rates (Grams, postage)
+import post.rates (Grams, postage)
```

The package runs as before.

### Postage from a carrier's package

The store's app imports `Grams` and `postage` from the dependency, and its own `format` from `store.money`, the module of [section 11.2](#s11-2):

```una include="steps/15-path-dependency/src/store/app.una" title="steps/15-path-dependency/src/store/app.una" verified="check, run"
module store.app

import parcels.rates (Grams, postage)
import store.money (format)

--- A parcel ready to ship: the order it belongs to, and its weight.
kind Shipment
  order: Text
  grams: Grams

--- Prints the postage of each parcel of the day.
pub main() -> Unit
  uses @console: Console[print]
=
  const shipments = [Shipment(order: "A-1001", grams: 350), Shipment(order: "A-1002", grams: 501),
    Shipment(order: "A-1003", grams: 1200)
  ]
  for shipment in shipments
    @console.print("{shipment.order}: {shipment.grams} g, postage {format(postage(shipment.grams))}")
```

```text include="steps/15-path-dependency/expected/output.txt"
A-1001: 350 g, postage 4.50
A-1002: 501 g, postage 5.70
A-1003: 1200 g, postage 6.90
```

The import names the module by the dependency's local name, `parcels`, then by its path in that package, `rates`; otherwise it reads like an import of your own. `postage` needs no capability, so the call is an ordinary call. `una test .` runs the examples of your package's modules only, here the three of `store.money`. The two examples of `rates` belong to the carrier's package, and `una test .` does not run them:

```text include="steps/15-path-dependency/expected/commands/test.txt"
$ una test .
test store.money "two digits after the point" ... ok
test store.money "a leading zero is kept" ... ok
test store.money "a refund keeps its sign" ... ok

3 tests: 3 passed, 0 failed
```

### The dependency's entry in `ita.lock`

Run `una ita lock` after you add a need or change a dependency. It writes one more section in the lock, after `solver`, for each dependency:

```una include="steps/15-path-dependency/ita.lock" title="steps/15-path-dependency/ita.lock"
-- Written by `una ita`; do not edit.
lock 2

solver
  encoding "una-smt-1"
  name "z3"
  version "5.1.0"
  logic "QF_UFLIA"
  steps 5000000
  seed 0

package parcels 1.2.0
  from path "deps/parcels"
  digest "sha256:d60f6fe6b553cae89e00253346455e35554155ba67a665e39969ad2714539f85"
  uses "Console[print]"
```

| Line | What it records |
| --- | --- |
| `package parcels 1.2.0` | The dependency's name and the version its `ita.una` gave when the lock was written. |
| `from path "deps/parcels"` | Where it was read from. |
| `digest "sha256:…"` | A fingerprint of its files: any change to them gives another digest. |
| `granted by store may …` | The ceiling your package grants it, when it has one, as [Granting a dependency a capability](#granting-a-dependency-a-capability-may-and-with) shows. |
| `uses "Console[print]"` | What its code uses: the `uses` of its functions and handlers, then each `uses of` clause of its public functions. |

Each command checks that the lock has the dependency at the version its `ita.una` gives, that every `may` line is within the ceiling the lock records, and that the dependency's files still give the digest the lock records (U7009 otherwise). So a dependency changed after the lock was written is checked, built and run only after `una ita lock` records it again, and `una ita lock --check` catches it too.

The second line, `lock 2`, is the lock's format. Format 2 records what each path dependency uses; una 0.5.7 writes it for every package with path dependencies. A lock of format 1, written by una 0.5.5 or earlier, has no `uses` lines: una 0.5.7 still reads it, and its first `una ita lock` adds the line for each dependency whose files have not changed, and says so. A use wider than the recorded line is refused (U7009) until `una ita lock --accept-use parcels` records it, as a wider ceiling is in [Widening a ceiling is a reviewed change](#widening-a-ceiling-is-a-reviewed-change).

### Granting a dependency a capability: `may` and `with`

The carrier's `print_label` prints, so it declares `uses @console: Console[print]`. To call it, your package does two things. First, `ita.una` writes the ceiling, a `may` line under the need:

```diff include="steps/15-path-dependency..steps/19-label:ita.una" context="0" title="ita.una"
--- a/ita.una
+++ b/ita.una
@@ -6,0 +7 @@
+    may Console[print]
```

A `may` line names host capabilities and their operations, such as `Console[print]`, each operation once; several may share a line, separated by commas. Second, each call grants what the callee declares, with `with`:

```una include="steps/19-label/src/store/app.una#main" title="steps/19-label/src/store/app.una" verified="check, run"
--- Prints the label of each parcel of the day.
pub main() -> Unit
  uses @console: Console[print]
=
  const shipments = [Shipment(order: "A-1001", grams: 350), Shipment(order: "A-1002", grams: 501),
    Shipment(order: "A-1003", grams: 1200)
  ]
  for shipment in shipments
    print_label(shipment.order, grams: shipment.grams) with @console = @console[print]
```

```text include="steps/19-label/expected/output.txt"
A-1001 | 350 g | 450 cents
A-1002 | 501 g | 570 cents
A-1003 | 1200 g | 690 cents
```

`with @console = @console[print]` reads: the callee's `@console` is your `@console`, narrowed to its operation `print` ([section 12.4](/learn/capabilities/#s12-4) covers rebinding and narrowing). The grant is written at the call, so a reader sees there what goes in. [A function value carries authority too](#a-function-value-carries-authority-too) shows the other way a call hands a capability over.

`una report .` lists what your calls grant each dependency, and each dependency with the ceiling your package grants it and the capabilities its own `uses` clauses declare:

```text include="steps/19-label/expected/commands/report.txt#L1,L8-L10,L12-L15"
$ una report .
authority:
  parcels.label.print_label (pub): @console: Console[print]
  store.app.main (pub): @console: Console[print]
boundary grants:
  parcels: Console[print] by narrowed binding
dependencies:
  parcels 1.2.0 (path deps/parcels): may Console[print] (by store); uses Console[print]; trust none
```

Under `boundary grants`, `parcels: Console[print] by narrowed binding` says that the calls into `parcels` grant it the console's `print`, through your `@console` narrowed with `[print]`. `trust none` at the end of the dependency's line says that your package consents to none of the dependency's trusted modules, as [Trusted modules: a second grant](#trusted-modules-a-second-grant) explains.

### Widening a ceiling is a reviewed change

A new or wider `may` line does not take effect on its own. Until the lock records it, `una check .` refuses it at the line:

```text include="steps/20-unrecorded/expected/rendered.txt"
[U7009] Error: the ceiling of `parcels` allows `Console[print]`, which ita.lock does not record as consented; review it and run `una ita lock --accept-authority parcels`
   ╭─[ ita.una:7:9 ]
   │
 7 │     may Console[print]
   │         ───────┬──────
   │                ╰──────── the ceiling of `parcels` allows `Console[print]`, which ita.lock does not record as consented; review it and run `una ita lock --accept-authority parcels`
   │
   │ Note: run `una explain U7009` for an explanation
───╯
```

`una ita lock` then prints the change for review, and writes nothing:

```text include="steps/20-unrecorded/expected/commands/lock.txt"
$ una ita lock
change parcels 1.2.0 (path deps/parcels): digest sha256:d60f6fe6b553cae89e00253346455e35554155ba67a665e39969ad2714539f85; may nothing -> Console[print]; uses Console[print]
to accept, after reviewing: una ita lock --accept-authority parcels
nothing written
```

Its line reads: the version and directory of `parcels`, its digest, the ceiling before and after (`may nothing -> Console[print]`), and what its code uses. After reviewing it, you record the ceiling with the command it names, `una ita lock --accept-authority parcels`. The lock then gains the line `granted by store may Console[print]`:

```una include="steps/19-label/ita.lock#L12-L16" title="steps/19-label/ita.lock"
package parcels 1.2.0
  from path "deps/parcels"
  digest "sha256:d60f6fe6b553cae89e00253346455e35554155ba67a665e39969ad2714539f85"
  granted by store may Console[print]
  uses "Console[print]"
```

So every widening of what a dependency may receive is a change to `ita.una` and to `ita.lock`, both in the diff a reviewer reads. A narrower ceiling needs no such step: `una ita lock` records it directly.

### How a path dependency behaves

#### Without `accept name`, the dependency is not used (U7012)

```diff include="steps/15-path-dependency..steps/16-no-accept:ita.una" title="ita.una"
--- a/ita.una
+++ b/ita.una
@@ -4,7 +4,6 @@
 
 needs
   parcels from path "deps/parcels"
-    accept name
 
 run
   entry store.app
```

```text include="steps/16-no-accept/expected/rendered.txt#L1-L9"
[U7012] Error: `parcels` is a local package with a name a registry may hold; write `accept name` under the need to use it
   ╭─[ ita.una:6:3 ]
   │
 6 │   parcels from path "deps/parcels"
   │   ────────────────┬───────────────
   │                   ╰───────────────── `parcels` is a local package with a name a registry may hold; write `accept name` under the need to use it
   │
   │ Note: run `una explain U7012` for an explanation
───╯
```

U7012 points at the need, and its message names the line to write. A dependency that is not used is not read, so every import of its modules is U1001 as well, at each import and each use; they go away with the U7012.

#### Its contracts are checked at your calls

A dependency's `requires`, `ensures` and refined kinds hold across the package line. Here a shipment of 0 g reaches `Grams`, whose refinement is in the carrier's package:

```diff include="steps/15-path-dependency..steps/18-zero-grams:src/store/app.una" context="0" title="src/store/app.una"
--- a/src/store/app.una
+++ b/src/store/app.una
@@ -16 +16 @@
-    Shipment(order: "A-1003", grams: 1200)
+    Shipment(order: "A-1003", grams: 0)
```

```text include="steps/18-zero-grams/expected/rendered.txt"
[U5001] Error: refinement `0 >= 1` is refuted
    ╭─[ deps/parcels/src/rates.una:4:28 ]
    │
  4 │ pub kind Grams = Int where it >= 1
    │                            ───┬───
    │                               ╰───── where clause
    │
    ├─[ src/store/app.una:16:38 ]
    │
 16 │     Shipment(order: "A-1003", grams: 0)
    │                                      ┬
    │                                      ╰── refinement `0 >= 1` is refuted
    │
    │ Note 1: obligation ob-7524f67a30c8 (refinement) is refuted: 0 >= 1
    │
    │ Note 2: run `una explain U5001` for an explanation
────╯
```

The diagnostic has two places: the `where` clause in `deps/parcels/src/rates.una`, and the value in your `src/store/app.una` that breaks it. The repair is yours: the weight must be at least 1 g.

#### A call into it takes no capability by name (U3020)

In your own package, a call passes the capabilities its callee needs by name ([section 12.4](/learn/capabilities/#s12-4)). A call into a dependency does not: a capability the callee declares in its `uses` must be granted with `with`, or it is U3020.

```text include="steps/21-no-with/expected/rendered.txt"
[U3020] Error: `print_label` is in the boundary `parcels` and needs `@console: Console[print]`, which a call into it grants only with `with`
    ╭─[ deps/parcels/src/label.una:7:3 ]
    │
  7 │   uses @console: Console[print]
    │   ──────────────┬──────────────
    │                 ╰──────────────── the boundary's requirement
    │
    ├─[ src/store/app.una:19:5 ]
    │
 19 │     print_label(shipment.order, grams: shipment.grams)
    │     ─────────────────────────┬────────────────────────
    │                              ╰────────────────────────── `print_label` is in the boundary `parcels` and needs `@console: Console[print]`, which a call into it grants only with `with`
    │
    │ Help: repair 1: grant `with @console = @console[print]`, narrowed to the operations the callee declares, which lie within the ceiling of `parcels`; edit src/store/app.una:19:55..19:55 to " with @console = @console[print]"
    │
    │ Note: run `una explain U3020` for an explanation
────╯
1 of 1 diagnostics have an edit that `una fix` applies (`una fix --dry-run` lists them)
```

The repair adds the grant, narrowed to what the callee declares and within the ceiling. Since it stays within the ceiling, `una fix` applies it, as the last line says.

#### A grant beyond the ceiling is refused (U3021)

With no `may` line, the ceiling is empty, and a grant of the console is beyond it:

```diff include="steps/19-label..steps/22-over-ceiling:ita.una" context="0" title="ita.una"
--- a/ita.una
+++ b/ita.una
@@ -7 +6,0 @@
-    may Console[print]
```

```text include="steps/22-over-ceiling/expected/rendered.txt"
[U3021] Error: the call of `print_label` grants `Console[print]` to `parcels`, whose ceiling in `ita.una` allows no operation of `Console`
    ╭─[ src/store/app.una:19:5 ]
    │
 19 │     print_label(shipment.order, grams: shipment.grams) with @console = @console[print]
    │     ─────────────────────────┬────────────────────────
    │                              ╰────────────────────────── the call of `print_label` grants `Console[print]` to `parcels`, whose ceiling in `ita.una` allows no operation of `Console`
    │
    │ Help: repair 1: no grant keeps both, a handler's included: the callee declares `Console[print]`, and the ceiling of `parcels` allows no operation of `Console`; narrow the callee's requirement `@console` to operations the ceiling allows, which changes the callee, or the consumer decides between this module and its ceiling, which `una fix` never changes
    │
    │ Note: run `una explain U3021` for an explanation
────╯
```

The call is the same as in [Granting a dependency a capability](#granting-a-dependency-a-capability-may-and-with); only the ceiling changed. The repair says that no grant fits, a handler's included: a console that your own handler provides counts against the ceiling as the host's does. So the repair is a decision: change the callee, widen the ceiling, as [Widening a ceiling is a reviewed change](#widening-a-ceiling-is-a-reviewed-change) shows, or stop calling `print_label`.

#### A function value carries authority too

A dependency's function may take a function as an argument and declare `uses of` for it ([section 12.4](/learn/capabilities/#s12-4)): it then uses whatever the function value it receives may use. Here the carrier's package has a module `batch`, whose `each_label` hands each label line to `emit`:

```una include="steps/25-callback/deps/parcels/src/batch.una" title="steps/25-callback/deps/parcels/src/batch.una" verified="check"
module batch

--- Hands the line of each order's label to `emit`, in order.
pub each_label(orders: List[Text], emit: fn(Text) -> Unit) -> Unit
  uses of emit
=
  for order in orders
    emit("label for {order}")
```

The store passes a function that prints. There is no `with` at the call, and the ceiling is `may Console[print]`:

```una include="steps/25-callback/src/store/app.una#main" title="steps/25-callback/src/store/app.una" verified="check, run"
--- Prints a label line for each order of the day, through a function the store hands over.
pub main() -> Unit
  uses @console: Console[print]
=
  each_label(["A-1001", "A-1002"], emit: fn(line) -> @console.print(line))
```

```text include="steps/25-callback/expected/output.txt"
label for A-1001
label for A-1002
```

The dependency decides when and how often the store's console prints. The ceiling still bounds it: with no `may` line, the same call is U3021, and the repair asks for a function value whose own `uses` lie within the ceiling:

```text include="steps/26-callback-no-ceiling/expected/rendered.txt#L1,L8"
[U3021] Error: the call of `each_label` grants `Console[print]` to `parcels`, whose ceiling in `ita.una` allows no operation of `Console`
   │ Help: repair 1: narrow what this gives `parcels` to its ceiling, which allows no operation of `Console`: a handler or a function value whose own `uses` lie within it
```

So when you review the calls into a dependency, read the function values they pass as well as their `with` lines. `una report .` shows this grant too: after the dependency's own capabilities, the `uses` of its `dependencies` line lists each `uses of` clause of its public functions, written `of` and then the module, the function and the parameter. Here that is the parameter `emit` of `each_label`. The line lists these clauses since una 0.5.6; earlier releases print `uses nothing` there even when the dependency prints, so upgrade and run the report again. The report of this step:

```text include="steps/25-callback/expected/commands/report.txt#L1,L12-L13"
$ una report .
dependencies:
  parcels 1.2.0 (path deps/parcels): may Console[print] (by store); uses of batch.each_label.emit; trust none
```

#### Trusted modules: a second grant

Labels mark data, such as a customer's address, whose flow una follows, and a trusted module may declare the policies that let labeled data out ([chapter 17](/learn/information-flow/)). That is a second kind of authority, and the `needs` line does not grant it. A dependency's trusted modules count only when your `ita.una` names the package and each of its trusted modules in a section `trust`, and `una ita lock --accept-trust` records your consent for its exact content: any later change to the dependency's files withdraws it (U7012) until you consent again ([the `trust` page](/docs/configure/ita/trust/)). With such consent, the dependency's ceiling becomes the intersection of the need's `may` lines and the `may` lines of its trust line, never wider than either. The `trust none` of the report line says that your package consents to none. Without that consent, a call into a dependency never reaches a release of a label (U3024). The packages of this book give no dependency a trusted module.

#### The rest of the rules

- **Only your direct dependencies are importable,** and a dependency's modules import their own modules and the standard modules, never one of yours.
- **A module of yours may not start with a local name.** A module path such as `parcels.extra` in your `src/` could be taken for the dependency's: U1010.
- **Each package keeps its edition.** A dependency's modules are checked under the edition of its own `ita.una`, not yours.
- **Nothing of it runs when it is read.** There are no install scripts or build steps.
- **A dependency holds no symbolic link.** A link in its directory, or below it, refuses the whole dependency (U7008).
- **Its files are its own.** `una fmt` formats your modules, `una fix` never edits a dependency's files, and `una test .` runs only your examples.

### Copying code in, a boundary or a need

[Dependencies on other packages](#dependencies-on-other-packages) named two ways to use a supplier's code: copy it into `src/`, or name it in `needs`.

:::decide
**Which to use:**

| You want… | Use |
| --- | --- |
| Code that becomes yours, maintained with your modules | Copy it into `src/` as modules of your package |
| Copied code with a limit on what it may receive | Copy it into `src/`, and give it a boundary ([section 13.2](/learn/authority/#s13-2)) |
| Another package, with its own name, version and edition, that you update as a whole | A need `from path`, with `accept name` and the `may` lines it needs |
:::

A need always has a ceiling, empty by default, and the lock records any ceiling that is not empty; copied code has none unless you write a boundary.

### Check yourself: a dependency that wants more

A new version of the carrier's label printer also reads the clock. Your code and your `ita.una` do not change:

```diff include="steps/19-label..steps/23-clock:deps/parcels/src/label.una" title="deps/parcels/src/label.una"
--- a/deps/parcels/src/label.una
+++ b/deps/parcels/src/label.una
@@ -2,8 +2,10 @@
 
 import rates (Grams, postage)
 
---- Prints the shipping label of one parcel: its order, its weight and its postage in cents.
+--- Prints the shipping label of one parcel: its order, its weight and its postage in cents. This version also reads the clock.
 pub print_label(order: Text, grams: Grams) -> Unit
   uses @console: Console[print]
+  uses @clock: Clock[now]
 =
+  const printed_at = @clock.now()
   @console.print("{order} | {grams} g | {postage(grams)} cents")
```

Does the package still check? If not, what would make it check, and who should decide?

:::answer Show the answer
It does not check. First, `una check .` reports at the need that the code of `parcels` is not the content `ita.lock` records (U7009). A changed dependency is a change to review, and `una ita lock` prints it and writes nothing:

- `change parcels 1.2.0 (path deps/parcels): digest sha256:d60f…f85 -> sha256:14e9…bae; may Console[print]; uses Console[print] -> Clock[now], Console[print]`
- `to accept, after reviewing: una ita lock --accept-use parcels`

Its line shows the new digest and the wider use, `uses Console[print] -> Clock[now], Console[print]`. Accepting it with `una ita lock --accept-use parcels` records what the new code uses, and grants it nothing: the ceiling stays `may Console[print]`. The check then reaches the call:

```text include="steps/23-clock/expected/rendered.txt"
[U3020] Error: `print_label` is in the boundary `parcels` and needs `@clock: Clock[now]`, which a call into it grants only with `with`
    ╭─[ deps/parcels/src/label.una:8:3 ]
    │
  8 │   uses @clock: Clock[now]
    │   ───────────┬───────────
    │              ╰───────────── the boundary's requirement
    │
    ├─[ src/store/app.una:19:5 ]
    │
 19 │     print_label(shipment.order, grams: shipment.grams) with @console = @console[print]
    │     ─────────────────────────┬────────────────────────
    │                              ╰────────────────────────── `print_label` is in the boundary `parcels` and needs `@clock: Clock[now]`, which a call into it grants only with `with`
    │
    │ Help: repair 1: the ceiling of `parcels` allows no operation of `Clock` and withholds `now` of `@clock`, which the callee declares; a grant of them, by a binding or by a handler, is U3021, so no grant keeps both: narrow the callee's requirement to operations the ceiling allows, which changes the callee, or the consumer decides between this module and its ceiling in `ita.una`, which `una fix` never changes
    │
    │ Note: run `una explain U3020` for an explanation
────╯
```

The call grants the console only, and a call into a dependency takes nothing by name, so the clock the new version uses never reaches it. The repair says that no grant fits: the ceiling has no `Clock`, and a clock that your own handler provides counts against the ceiling as the host's clock does (U3021, since una 0.5.6). So the dependency runs only if your package widens its ceiling, and that is your package's decision. Widening it is the reviewed change of [Widening a ceiling is a reviewed change](#widening-a-ceiling-is-a-reviewed-change):

```diff include="steps/19-label..steps/24-fixed-clock:ita.una" context="0" title="ita.una"
--- a/ita.una
+++ b/ita.una
@@ -7 +7 @@
-    may Console[print]
+    may Console[print], Clock[now]
```

`una ita lock` prints the wider ceiling for review, `may Console[print] -> Clock[now], Console[print]`, and records it after `una ita lock --accept-authority parcels`. The lock now holds both consents, the ceiling and the use:

```una include="steps/24-fixed-clock/ita.lock#L12-L16" title="steps/24-fixed-clock/ita.lock"
package parcels 1.2.0
  from path "deps/parcels"
  digest "sha256:14e959af6fd1f39fbb0abecb24d9412d4023484a1cb06a98f1df1476895efbae"
  granted by store may Clock[now], Console[print]
  uses "Clock[now], Console[print]"
```

A wider ceiling still leaves the choice of the clock to the store. Here it writes a clock that it controls ([section 12.3](/learn/capabilities/#s12-3) covers handlers), and the call installs it:

```diff include="steps/19-label..steps/24-fixed-clock:src/store/app.una" title="src/store/app.una"
--- a/src/store/app.una
+++ b/src/store/app.una
@@ -8,6 +8,10 @@
   order: Text
   grams: Grams
 
+--- A clock that the store controls: it always reads 0, and reaches no host capability.
+handler fixed_time() for Clock
+  op now() = 0
+
 --- Prints the label of each parcel of the day.
 pub main() -> Unit
   uses @console: Console[print]
@@ -16,4 +20,6 @@
     Shipment(order: "A-1003", grams: 1200)
   ]
   for shipment in shipments
-    print_label(shipment.order, grams: shipment.grams) with @console = @console[print]
+    print_label(shipment.order,
+      grams: shipment.grams
+    ) with @console = @console[print], @clock = fixed_time()
```

```text include="steps/24-fixed-clock/expected/output.txt"
A-1001 | 350 g | 450 cents
A-1002 | 501 g | 570 cents
A-1003 | 1200 g | 690 cents
```

The dependency reads a clock that always says 0, and the host's clock stays out of the program: `main` and the grants of `run` do not change. Giving it the host's clock instead takes two more changes: the clock in `main`'s `uses` and in the grants of `run`, and the grant `@clock = @clock[now]` at the call. Either way, the wider ceiling is a person's decision, made after reviewing why a label printer needs the clock.
:::

## 11.5 Day-to-day: the store's invoice

### Five modules, one job each

Now the program from the start of the chapter. An order is a list of SKUs with quantities. The invoice looks each SKU up in the catalog, prices the line, shows what a member would pay for one unit, and names the SKUs the catalog does not list. Five modules under `src/store/` share the work, each about one subject:

- `money.una`: `Cents`, and `format` for amounts as people read them;
- `catalog.una`: `Product`, `catalog_of`, which keys a list of products by SKU in a map, and `find`, which looks a SKU up in that map;
- `pricing.una`: line prices and the members' price;
- `invoice.una`: order lines, lookups, and the text of each line;
- `app.una`: `main`, the entry of the package.

The manifest is the one of [section 11.1](#s11-1), in edition `0.5`, with `store.app` as its entry.

### The import graph

The imports form a graph with no cycle: `money` imports nothing, `catalog` and `pricing` import `money`, `invoice` imports the three, and `app` imports `catalog` and `invoice`. An import cycle is U1003 ([An import cycle](#an-import-cycle-u1003)).

Each import goes from a module that knows more to one that knows less. `money` knows nothing of products, and `pricing` takes amounts, not products, so a price rule can be tested without a catalog. Only `invoice` puts a product, its price and its text together, and only `app` decides which catalog the program runs against.

### The interface of each module

The `pub` lines are the interface of each module. `money` shares `Cents` and `format`. `catalog` shares all it declares. `pricing` shares `line_cents` and `member_price`, and keeps `discount` and `member_percent`. `invoice` shares its two kinds and its two functions. `app` shares only `main`, which `una run` needs, since the entry's `main` must be `pub`.

### Money

The same module as in [section 11.2](#s11-2), with its tests. `format` handles a negative amount, for a refund, and its private helper handles the digits:

```una include="day-to-day/src/store/money.una" title="day-to-day/src/store/money.una" verified="check"
module store.money

--- An amount of money in cents, never below zero.
pub kind Cents = Int where it >= 0

--- An amount in cents as a person reads it: 1990 is "19.90", and -150 is "-1.50".
pub format(cents: Int) -> Text = if cents < 0 then "-{digits(0 - cents)}" else digits(cents)

--- The digits of an amount of 0 or more, with two after the point.
digits(cents: Int) -> Text
  requires cents >= 0
=
  const rest = cents mod 100
  if rest < 10 then "{cents / 100}.0{rest}" else "{cents / 100}.{rest}"

test "two digits after the point"
  do format(1990)
  expect result == "19.90"

test "a leading zero is kept"
  do format(24905)
  expect result == "249.05"

test "a refund keeps its sign"
  do format(-150)
  expect result == "-1.50"
```

The tests sit in the module, next to the function they test, as [Testing it](#s11-6) explains.

### The catalog

The record of [section 11.2](#s11-2), and a lookup that no longer walks a list. A store's catalog grows to thousands of products, and an order looks up each of its lines, so `catalog_of` puts each product under its SKU in a `Map` ([section 10.4](/learn/collections/#s10-4)), once, and `find` is a `get` on it: O(log n) steps for a catalog of n products, where `first_where` walked up to all n. `find` still takes the catalog as a parameter, so the app and each test pass the catalog they need, and the module keeps no product list of its own.

```una include="day-to-day/src/store/catalog.una" title="day-to-day/src/store/catalog.una" verified="check"
module store.catalog

import store.money (Cents)

--- A product the store sells.
pub kind Product
  sku: Text
  name: Text
  cents: Cents

--- A catalog: each product under its SKU, so that a lookup does not walk every product. Building
--- it takes O(n log n) steps for n products, once; a SKU listed twice keeps its last product.
pub catalog_of(products: List[Product]) -> Map[Text, Product]
=
  var catalog: Map[Text, Product] = empty_map()
  for product in products
    edit catalog.set(key: product.sku, value: product)
  catalog

--- The product with a SKU in a catalog, or `None` for a SKU the catalog does not list. A
--- lookup takes O(log n) steps in a catalog of n products.
pub find(catalog: Map[Text, Product], sku: Text) -> Option[Product] = catalog.get(key: sku)
```

### Pricing

Two public functions and one private helper:

```una include="day-to-day/src/store/pricing.una" title="day-to-day/src/store/pricing.una" verified="check, test"
module store.pricing

import store.money (Cents)

--- The price of `quantity` units at `cents` each.
pub line_cents(cents: Cents, quantity: Nat) -> Cents = cents * quantity

--- The members' discount, in percent.
const member_percent: Int = 10

--- What a member pays: `member_percent` percent off, rounded in the store's favor.
pub member_price(cents: Cents) -> Int
  ensures result >= 0 and result <= cents
=
  cents - discount(cents)

--- The members' discount, rounded down to a whole cent.
discount(cents: Cents) -> Int
  ensures result >= 0 and result <= cents
=
  cents * member_percent / 100

test "members pay 10 percent less"
  do member_price(24900)
  expect result == 22410

test "the discount rounds down"
  do discount(1999)
  expect result == 199
```

`line_cents` returns a `Cents`. Its `quantity` is a `Nat`, a whole number of 0 or more, as the `quantity` of an order line is, and the verifier knows that a product of two values that are at least 0 is at least 0, so it proves the result. With a plain `Int` quantity, a line of -1 units would give a negative total, and the `Cents` result would be refuted (U5001, with `quantity = -1`). `format` still takes any `Int`, since a refund is negative.

`member_percent` names the members' discount once, as a module constant ([section 5.3](/learn/contracts/#named-values-in-contracts-module-constants)), and `discount` computes `cents * member_percent / 100`; a discount of 15 percent changes that line and the two tests that pin the amounts. `member_price` promises that a member never pays more than the price, nor less than 0. The verifier proves that promise from `discount`'s header, not from its body, so `discount` states its own bounds in `ensures`. Both take a `Cents`, so neither can be called with a negative price. `discount` stays private: the invoice shows what a member pays, not how the discount is computed. [Exercise 2](#exercise-2-show-what-a-member-saves) changes that decision on purpose.

### The invoice

It imports from three modules, and is the only module that knows how an invoice line reads:

```una include="day-to-day/src/store/invoice.una#L1-L27" title="day-to-day/src/store/invoice.una"
module store.invoice

import store.catalog (Product, catalog_of, find)
import store.money (format)
import store.pricing (line_cents, member_price)

--- Why a line could not be invoiced.
pub kind InvoiceError = | UnknownSku(sku: Text)

--- One line of an order: a SKU and how many units of it.
pub kind OrderLine
  sku: Text
  quantity: Nat

--- The product an order line names, looked up in a catalog.
pub product_of(line: OrderLine, catalog: Map[Text, Product]) -> Product
  fails InvoiceError
=
  find(catalog, sku: line.sku)
    if none fail UnknownSku(sku: line.sku)

--- One line of the invoice, as text, with the members' price of one unit.
pub describe(line: OrderLine, product: Product) -> Text
=
  const total = line_cents(product.cents, quantity: line.quantity)
  const member = member_price(product.cents)
  "{line.quantity} x {product.name} at {format(product.cents)} (members {format(member)}): {format(total)}"
```

`product_of` looks the line's SKU up in the catalog it is given, with `find`, and turns a missing product into its own failure, `UnknownSku`, with the SKU. Its header writes its `fails`, since it is `pub`. `describe` needs no catalog at all: it takes the product that `product_of` found, so a test can call it with any product. It uses three imported functions, `line_cents`, `member_price` and `format`, and the import lines at the top of the file name each of them, so a reader knows where to look for each one.

### The app

It holds the products and the order as lists, builds the catalog from the products with `catalog_of`, and runs the order against the catalog. `attempt` keeps each lookup's outcome, so an unknown SKU becomes a line of the invoice instead of stopping it:

```una include="day-to-day/src/store/app.una" title="day-to-day/src/store/app.una" verified="check, run"
module store.app

import store.catalog (Product, catalog_of)
import store.invoice (OrderLine, describe, product_of)

--- Prints the invoice of one order.
pub main() -> Unit
  uses @console: Console[print]
=
  const products = [Product(sku: "LAMP-01", name: "Desk lamp", cents: 1990),
    Product(sku: "DESK-02", name: "Oak desk", cents: 24900)
  ]
  const catalog = catalog_of(products)
  const order = [OrderLine(sku: "LAMP-01", quantity: 2), OrderLine(sku: "DESK-02", quantity: 1),
    OrderLine(sku: "CHAIR-09", quantity: 1)
  ]
  for line in order
    const found = attempt product_of(line, catalog)
    when found
      is Ok(product) -> @console.print(describe(line, product))
      is Err -> @console.print("{line.sku}: not in the catalog")
```

`store.app` imports `product_of` and `describe`, but not `InvoiceError`. It never writes that type's name, and `is Err` matches any failure. A module imports a kind when it writes the kind, in a parameter's type for example, or builds one of its variants.

`main` passes the same catalog to every lookup: `product_of(line, catalog)` names its second argument by a name equal to the parameter's, so it needs no label ([section 6.1](/learn/functions/#s6-1)), and so does `describe(line, product)`. Only `app` decides which products the program knows. In a real store the catalog would come from a service outside the program; [chapter 12](/learn/capabilities/) shows how a function declares that it uses one.

### Running it

The whole package checks, runs and passes its tests. `una run .` prints the invoice shown in [What you'll build](#what-youll-build): two lines for the products the catalog lists, with their members' prices, and one for the chair it does not.

## 11.6 Testing it

### One command for every module

Each module carries the tests of its own functions, and `una test .` runs every test of every module, module by module. It checks the whole package first: when any module has a diagnostic, it reports them all and runs no test, since the package as a whole is what the tests check.

```text include="day-to-day/expected/commands/test.txt"
$ una test .
test store.invoice "a known SKU is found" ... ok
test store.invoice "a line shows the members' price of one unit" ... ok
test store.invoice "an unknown SKU is UnknownSku" ... ok
test store.money "two digits after the point" ... ok
test store.money "a leading zero is kept" ... ok
test store.money "a refund keeps its sign" ... ok
test store.pricing "members pay 10 percent less" ... ok
test store.pricing "the discount rounds down" ... ok

8 tests: 8 passed, 0 failed
```

Each line names the module, then the test. Two modules may use the same test name, since the module tells them apart; within one module, each name is used once (U1002).

### Tests of private functions

A test sits in the module whose function it checks, so it can call the module's private functions too: `"the discount rounds down"` tests `discount`, which no other module can see. A test is never `pub`: it belongs to its module.

### Tests that bring their own catalog

Two of the invoice's tests look products up, and each passes the catalog it needs, as a list:

```una include="day-to-day/src/store/invoice.una#L29-L43" title="day-to-day/src/store/invoice.una" caption="the invoice's tests"
test "a known SKU is found"
  do product_of(OrderLine(sku: "LAMP-01", quantity: 2),
    catalog: catalog_of([Product(sku: "LAMP-01", name: "Desk lamp", cents: 1990)])
  )
  expect result.name == "Desk lamp"

test "a line shows the members' price of one unit"
  do describe(OrderLine(sku: "LAMP-01", quantity: 2),
    product: Product(sku: "LAMP-01", name: "Desk lamp", cents: 1990)
  )
  expect result == "2 x Desk lamp at 19.90 (members 17.91): 39.80"

test "an unknown SKU is UnknownSku"
  do product_of(OrderLine(sku: "CHAIR-09", quantity: 1), catalog: catalog_of([]))
  expect fails UnknownSku
```

The first test builds a catalog of one product with `catalog_of` and expects it back; the third passes an empty catalog, `catalog_of([])`, so every SKU is unknown, and expects the failure, `expect fails UnknownSku`, as [section 7.8](/learn/failure/#the-failure-paths-expect-fails) showed. Since the catalog is a parameter, a test needs nothing but values. The `Product` it builds is the record that `store.invoice` imports from `store.catalog`, so the tests use the same import as the code. When a function uses a service outside the program in place of a parameter, a test gives it a stand-in for that service, which [section 14.3](/learn/testing/#s14-3) shows.

### An entry module with no tests

`store.app` has no tests of its own. Everything it does is a call to a function that another module tests. A test of `main` would need a stand-in for the console ([section 14.3](/learn/testing/#s14-3)), and would only show that something was printed. Keep an entry module this thin: building the values, passing them to functions, and printing what they return. The less it decides, the less goes untested.

## 11.7 Common mistakes

Each mistake below is a small change to the day-to-day package, followed by what `una check .` reports.

### A module header that does not match its path (U1008)

:::mistake
Add `src/store/shipping.una`, and name the module after the file alone:

```una include="mistakes/1/src/store/shipping.una" title="mistakes/1/src/store/shipping.una"
module shipping

--- The subtotal, in cents, from which an order ships for free: 50.00.
const free_from: Int = 5000

--- The shipping fee below `free_from`, in cents: 4.90.
const fee_cents: Int = 490

--- The shipping fee in cents: `fee_cents` below `free_from`, and nothing from it on.
pub fee(subtotal: Int) -> Int = if subtotal >= free_from then 0 else fee_cents
```

```text include="mistakes/1/expected/rendered.txt"
[U1008] Error: module `shipping` is in `src/store/shipping.una`, which must hold module `store.shipping`
   ╭─[ src/store/shipping.una:1:8 ]
   │
 1 │ module shipping
   │        ────┬───
   │            ╰───── module `shipping` is in `src/store/shipping.una`, which must hold module `store.shipping`
   │
   │ Help: repair 1: declare `module store.shipping`, or move the file to match `shipping`; edit src/store/shipping.una:1:8..1:16 to "store.shipping"
   │
   │ Note: run `una explain U1008` for an explanation
───╯
1 of 1 diagnostics have an edit that `una fix` applies (`una fix --dry-run` lists them)
```

*Why:* a module's name is its path under `src/`, so that an import says where to find the file. The diagnostic quotes both: the name the line declares, and the name its path requires.

*Fix:* write `module store.shipping`. The repair carries that edit, and `una fix .` applies it. See [U1008](/docs/errors/U1008/).
:::

### Using a name you did not import (U1001)

:::mistake
Drop `member_price` from the invoice's import, and keep the call:

```diff include="day-to-day..mistakes/2:src/store/invoice.una" context="1" title="src/store/invoice.una"
--- a/src/store/invoice.una
+++ b/src/store/invoice.una
@@ -4,3 +4,3 @@
 import store.money (format)
-import store.pricing (line_cents, member_price)
+import store.pricing (line_cents)
 
```

```text include="mistakes/2/expected/rendered.txt"
[U1001] Error: cannot find name `member_price` in this module, its imports or the prelude
    ╭─[ src/store/invoice.una:26:18 ]
    │
 26 │   const member = member_price(product.cents)
    │                  ──────┬─────
    │                        ╰─────── cannot find name `member_price` in this module, its imports or the prelude
    │
    │ Note: run `una explain U1001` for an explanation
────╯
```

*Why:* a module sees its own declarations, its imports and the prelude. Being `pub` in another module is not enough. The mark points at the call, not at the import, since the import line itself is fine.

*Fix:* add the name to the import of `store.pricing`. See [U1001](/docs/errors/U1001/).
:::

### An import that clashes with a declaration (U1002)

:::mistake
Declare a private `format` in the invoice, next to the imported one:

```diff include="day-to-day..mistakes/3:src/store/invoice.una" context="1" title="src/store/invoice.una"
--- a/src/store/invoice.una
+++ b/src/store/invoice.una
@@ -20,2 +20,5 @@
     if none fail UnknownSku(sku: line.sku)
+
+--- A quantity as the invoice writes it.
+format(quantity: Int) -> Text = "{quantity} x"
 
```

```text include="mistakes/3/expected/rendered.txt"
[U1002] Error: `format` is already defined in this module
    ╭─[ src/store/invoice.una:4:21 ]
    │
  4 │ import store.money (format)
    │                     ───┬──
    │                        ╰──── `format` is already defined in this module
    │
 23 │ format(quantity: Int) -> Text = "{quantity} x"
    │ ───┬──
    │    ╰──── first defined here
    │
    │ Note: run `una explain U1002` for an explanation
────╯
```

*Why:* an explicit import and a declaration of the module share one set of names, so one name cannot mean two things. The first mark is on the imported name, and the second, "first defined here", on the new declaration.

*Fix:* rename the new function, for example `quantity_text`. See [U1002](/docs/errors/U1002/).
:::

### An import cycle (U1003)

:::mistake
Add a helper for members' prices to `store.money`, which then imports `store.pricing`, which imports `store.money`:

```diff include="day-to-day..mistakes/4:src/store/money.una" context="1" title="src/store/money.una"
--- a/src/store/money.una
+++ b/src/store/money.una
@@ -1,2 +1,4 @@
 module store.money
+
+import store.pricing (member_price)
 
@@ -7,2 +9,5 @@
 pub format(cents: Int) -> Text = if cents < 0 then "-{digits(0 - cents)}" else digits(cents)
+
+--- What a member pays, as a person reads it.
+pub format_member(cents: Cents) -> Text = format(member_price(cents))
 
```

```text include="mistakes/4/expected/rendered.txt"
[U1003] Error: import cycle between modules `store.money` and `store.pricing`
   ╭─[ src/store/money.una:3:8 ]
   │
 3 │ import store.pricing (member_price)
   │        ──────┬──────
   │              ╰──────── import cycle between modules `store.money` and `store.pricing`
   │
   │ Note: run `una explain U1003` for an explanation
───╯
```

*Why:* modules form a graph with no cycle, so each can be read, and checked, after the modules it uses. The diagnostic names the two modules of the cycle, and points at the import in `store.money` that starts it.

*Fix:* put the helper where both of its parts are visible, such as `store.pricing` or `store.invoice`. See [U1003](/docs/errors/U1003/).
:::

### Imports out of order (U7001)

:::mistake
Put `store.money` before `store.catalog`:

```diff include="day-to-day..mistakes/5:src/store/invoice.una" context="1" title="src/store/invoice.una"
--- a/src/store/invoice.una
+++ b/src/store/invoice.una
@@ -2,4 +2,4 @@
 
+import store.money (format)
 import store.catalog (Product, catalog_of, find)
-import store.money (format)
 import store.pricing (line_cents, member_price)
```

```text include="mistakes/5/expected/rendered.txt"
[U7001] Error: line 3 is not in canonical form
   ╭─[ src/store/invoice.una:3:1 ]
   │
 3 │ import store.money (format)
   │ ─────────────┬─────────────
   │              ╰─────────────── line 3 is not in canonical form
   │
   │ Help: repair 1: rewrite in canonical form, as `una fmt` does; edit src/store/invoice.una:3:1..4:1 to ""
   │
   │ Note: run `una explain U7001` for an explanation
───╯
[U7001] Error: the canonical form adds lines before line 5
   ╭─[ src/store/invoice.una:5:1 ]
   │
 5 │ import store.pricing (line_cents, member_price)
   │ │
   │ ╰─ the canonical form adds lines before line 5
   │
   │ Help: repair 1: rewrite in canonical form, as `una fmt` does; edit src/store/invoice.una:5:1..5:1 to "import store.money (format)\n"
   │
   │ Note: run `una explain U7001` for an explanation
───╯
2 of 2 diagnostics have an edit that `una fix` applies (`una fix --dry-run` lists them)
```

*Why:* canonical form sorts imports by module path, and the names inside each import, so two people who add imports never produce two orders. U7001 reports each region that differs from the canonical form: here line 3 must go, and the same import must come back before line 5. Each repair carries its edit.

*Fix:* `una fmt .` sorts them, and so does `una fix .`. See [U7001](/docs/errors/U7001/).
:::

## 11.8 Exercises

The exercises come with the chapter's download, `11-packages.tar.gz`. Each one starts from `exercises/N/start`: the day-to-day package with the exercise's tests added, and a stub of what to write when there is one. `una test .` fails there until the exercise is done. Run `una fmt .` before `una check .`, so the layout is canonical.

### Exercise 1: a module for shipping

::::exercise
The invoice gains a total with shipping, 4.90 below 50.00 and nothing from 50.00 on. It imports `shipping_fee` from `store.shipping`, a module that does not exist yet:

```una include="exercises/1/start/src/store/invoice.una#L30-L31" title="exercises/1/start/src/store/invoice.una"
--- What an order costs with shipping. Exercise 1: write `store.shipping`.
pub with_shipping(subtotal: Int) -> Int = subtotal + shipping_fee(subtotal)
```

```una include="exercises/1/start/src/store/invoice.una#L49-L55" title="exercises/1/start/src/store/invoice.una"
test "an order of 49.99 pays 4.90 of shipping"
  do with_shipping(4999)
  expect result == 5489

test "an order of 50.00 ships for free"
  do with_shipping(5000)
  expect result == 5000
```

`una test .` stops at the check until the module exists:

```text include="exercises/1/start/expected/diagnostics.txt"
error U1001 at src/store/invoice.una:6:8: module `store.shipping` is not a module of this package; the standard modules that can be imported are `std.host`, `std.testing`, `std.time`, `std.drive`, `std.collections` and `std.limit`
error U1001 at src/store/invoice.una:31:54: cannot find name `shipping_fee` in this module, its imports or the prelude
```

Create the file, write its `module` line, and write the function. Amounts are in cents, so 50.00 is `5000` and 4.90 is `490`; name each once, as a module constant ([section 5.3](/learn/contracts/#named-values-in-contracts-module-constants)).

:::hint
*Hint:* the module `store.shipping` lives in `src/store/shipping.una`, and its function must be `pub` for the invoice to import it. Two constants and one `if … then … else …` on one line are enough.
:::

Check your answer with `una test .`.

:::answer Answer (*check, run, test*; `exercises/1/answer`).
Add the module:

```una include="exercises/1/answer/src/store/shipping.una" title="exercises/1/answer/src/store/shipping.una" verified="check, run, test"
module store.shipping

--- The subtotal, in cents, from which an order ships for free: 50.00.
const free_from: Int = 5000

--- The shipping fee below `free_from`, in cents: 4.90.
const fee_cents: Int = 490

--- The shipping fee of an order, in cents: `fee_cents` below `free_from`, and nothing from it on.
pub shipping_fee(subtotal: Int) -> Int = if subtotal >= free_from then 0 else fee_cents
```

`free_from`, 5000, is the first subtotal that ships for free, so the comparison is `>=`, and both tests pass. The constants are private: the invoice needs only `shipping_fee`.
:::
::::

### Exercise 2: show what a member saves

::::exercise
The invoice wants a note with the discount on one unit, such as `members save 1.99`. The start package has `saving_note` with an empty text, and this test:

```una include="exercises/2/start/src/store/invoice.una#L48-L50" title="exercises/2/start/src/store/invoice.una"
test "a note says what a member saves on one unit"
  do saving_note(Product(sku: "LAMP-01", name: "Desk lamp", cents: 1990))
  expect result == "members save 1.99"
```

```text include="exercises/2/start/expected/commands/test.txt#L5-L7"
test store.invoice "a note says what a member saves on one unit" ... FAILED
  src/store/invoice.una:50: expect result == "members save 1.99"
  it is false, with `result` = `""`
```

The report shows what the stub returns, an empty text, next to the expectation.

:::hint
*Hint:* `store.pricing` already computes the discount, in a private function. Importing it gives the U1004 of [section 11.2](#s11-2). Decide that it belongs to the module's interface, and say so in the declaration. Then `format` turns the cents into text.
:::

Check your answer with `una test .`.

:::answer Answer (*check, run, test*; `exercises/2/answer`).
Make `discount` public in `store.pricing`:

```diff include="day-to-day..exercises/2/answer:src/store/pricing.una" context="1" title="src/store/pricing.una"
--- a/src/store/pricing.una
+++ b/src/store/pricing.una
@@ -17,3 +17,3 @@
 --- The members' discount, rounded down to a whole cent.
-discount(cents: Cents) -> Int
+pub discount(cents: Cents) -> Int
   ensures result >= 0 and result <= cents
```

Then import it in the invoice, and use it:

```diff include="exercises/2/start..exercises/2/answer:src/store/invoice.una" context="1" title="src/store/invoice.una"
--- a/src/store/invoice.una
+++ b/src/store/invoice.una
@@ -4,3 +4,3 @@
 import store.money (format)
-import store.pricing (line_cents, member_price)
+import store.pricing (discount, line_cents, member_price)
 
@@ -28,4 +28,4 @@
 
---- What a member saves on one unit. Exercise 2: replace the empty text.
-pub saving_note(product: Product) -> Text = ""
+--- What a member saves on one unit.
+pub saving_note(product: Product) -> Text = "members save {format(discount(product.cents))}"
 
```

`discount` now belongs to the interface of `store.pricing`: any module may call it, and changing its header later affects them all.
:::
::::

### Exercise 3: a members' price that both modules need

::::exercise
The money module gains a helper that writes a members' price as text, `format_member`, with a test of its own. To call `member_price`, `store.money` now imports `store.pricing`, and the package no longer checks:

```una include="exercises/3/start/src/store/money.una#L1-L12" title="exercises/3/start/src/store/money.una"
module store.money

import store.pricing (member_price)

--- An amount of money in cents, never below zero.
pub kind Cents = Int where it >= 0

--- An amount in cents as a person reads it: 1990 is "19.90", and -150 is "-1.50".
pub format(cents: Int) -> Text = if cents < 0 then "-{digits(0 - cents)}" else digits(cents)

--- What a member pays, as a person reads it.
pub format_member(cents: Cents) -> Text = format(member_price(cents))
```

```una include="exercises/3/start/src/store/money.una#L33-L35" title="exercises/3/start/src/store/money.una"
test "a member's price, as a person reads it"
  do format_member(1990)
  expect result == "17.91"
```

```text include="exercises/3/start/expected/diagnostics.txt"
error U1003 at src/store/money.una:3:8: import cycle between modules `store.money` and `store.pricing`
```

Make the package check again, and keep `format_member` and its test, so that `una test .` runs all nine tests and they pass.

:::hint
*Hint:* `store.pricing` already imports `store.money`, for `Cents`. Ask which module can see both `format` and `member_price` without a new cycle, and move the function there, with its test. Then `store.money` needs no import at all.
:::

Check your answer with `una test .`.

:::answer Answer (*check, run, test*; `exercises/3/answer`).
Take the helper and its test out of `store.money`, with the import it needed:

```diff include="exercises/3/start..exercises/3/answer:src/store/money.una" context="1" title="src/store/money.una"
--- a/src/store/money.una
+++ b/src/store/money.una
@@ -1,4 +1,2 @@
 module store.money
-
-import store.pricing (member_price)
 
@@ -9,5 +7,2 @@
 pub format(cents: Int) -> Text = if cents < 0 then "-{digits(0 - cents)}" else digits(cents)
-
---- What a member pays, as a person reads it.
-pub format_member(cents: Cents) -> Text = format(member_price(cents))
 
@@ -31,5 +26 @@
   expect result == "-1.50"
-
-test "a member's price, as a person reads it"
-  do format_member(1990)
-  expect result == "17.91"
```

Put them in `store.pricing`, which takes `format` from `store.money` next to `Cents`:

```diff include="day-to-day..exercises/3/answer:src/store/pricing.una" context="1" title="src/store/pricing.una"
--- a/src/store/pricing.una
+++ b/src/store/pricing.una
@@ -2,3 +2,3 @@
 
-import store.money (Cents)
+import store.money (Cents, format)
 
@@ -22,2 +22,5 @@
 
+--- What a member pays, as a person reads it.
+pub format_member(cents: Cents) -> Text = format(member_price(cents))
+
 test "members pay 10 percent less"
@@ -29 +32,5 @@
   expect result == 199
+
+test "a member's price, as a person reads it"
+  do format_member(1990)
+  expect result == "17.91"
```

The imports again go one way only: `store.pricing` uses `store.money`, and `store.money` uses nothing. The test moved with the function it checks, so it is now listed under `store.pricing`:

```text include="exercises/3/answer/expected/commands/test.txt#L8-L12"
test store.pricing "members pay 10 percent less" ... ok
test store.pricing "the discount rounds down" ... ok
test store.pricing "a member's price, as a person reads it" ... ok

9 tests: 9 passed, 0 failed
```
:::
::::

## 11.9 Recap and reference

### With your agent

:::agents
The loop for this chapter: `una --json check .`, then `una fix .`, then `una test .`. `una fix` applies the edits of U1008 (the `module` line), U7001 (canonical imports) and U3020 (a grant that fits the ceiling). It skips U1004's, which widens visibility. The other codes depend on intent.

A rule to paste into the agent's instructions: *one module per file, its `module` line the file's path under `src/`; import each name you use, by name; keep the imports sorted and free of cycles; never add `pub`, a dependency or a line of `ita.una` without asking.*

Not for the agent to decide alone:

- `pub` on a helper, the repair of U1004 in [Private stays private](#private-stays-private): every module may then call it.
- A need, or a supplier's code copied into `src/` ([Dependencies on other packages](#dependencies-on-other-packages)).
- A wider `may` line ([Widening a ceiling is a reviewed change](#widening-a-ceiling-is-a-reviewed-change)), use or `trust` line ([Trusted modules: a second grant](#trusted-modules-a-second-grant)), and the `una ita lock` flag that records it.
- A higher `checked per module`, or a module added to `trusted` ([`labels`, `trusted` and `escapes`](#labels-trusted-and-escapes)).

```text include="steps/09-private/expected/commands/fix.txt"
$ una fix --dry-run .
skipped src/store/money.una:10:1 U1004 declare `digits` with `pub`: widens authority
```

What you review: `pub` declarations, imports, the calls into `deps/`, and every change to `ita.una` and `ita.lock`. `una report .` lists what each function may do, the escapes and each dependency's ceiling. The diagnostic, as the agent reads it:

```json include="steps/09-private/expected/commands/json.txt#L2"
{"schema":"una.diagnostics/1","diagnostics":[{"schema":"una.diagnostic/1","code":"U1004","severity":"error","domain":"names","message":"function `digits` is private to module `store.money`","primary":{"file":"src/store/app.una","start":{"line":4,"col":21},"end":{"line":4,"col":27}},"related":[{"file":"src/store/money.una","start":{"line":10,"col":1},"end":{"line":10,"col":7},"message":"declared here without `pub`"}],"repairs":[{"rank":1,"escape_cost":0,"widens":{"kind":"visibility","cost":"every module may then call it: check that it belongs to the module's interface"},"description":"declare `digits` with `pub`","edit":{"file":"src/store/money.una","start":{"line":10,"col":1},"end":{"line":10,"col":1},"replacement":"pub "}}],"explain":"una explain U1004"}],"fixable":0}
```
:::

### Recap

:::recap
- One file is one module, and its header names its path under `src/`: `src/store/money.una` is `module store.money`.
- Declarations are private by default. Mark `pub` only what other modules need.
- Import each declaration you use by name. A sum kind brings its variants, and a record its constructor and fields.
- Keep the imports a graph with no cycle, and let `una fmt` keep them sorted.
- `ita.una` has a head and a fixed set of sections, in a fixed order; an unknown or misspelt line is U7008.
- `ita.lock` pins the solver and the dependencies: `una ita lock` writes it, and you never edit it.
- A dependency gets only what a call hands it, within its `may` lines; widen a ceiling only after a review.
- Keep each module's tests in the module; `una test .` runs those of every module.
:::

### Reference

:::reference
- Construct and configuration pages: [modules and imports](/docs/language/modules/), [`kind`](/docs/language/types/kind/), [`where`](/docs/language/types/where/), [`test`](/docs/language/examples/test/), [canonical form](/docs/language/canonical-form/), [`ita.una`](/docs/configure/ita/manifest/), [`ita.lock`](/docs/configure/ita/lock/), [`una ita`](/docs/configure/ita/commands/), [path dependencies](/docs/configure/ita/path-dependencies/), [`may`](/docs/configure/ita/authority/), [`trust`](/docs/configure/ita/trust/), [`version`](/docs/configure/package/version/), [`edition`](/docs/configure/package/edition/), [`entry`](/docs/configure/run/entry/), [`grants`](/docs/configure/run/grants/), [`labels`](/docs/configure/labels/categories/), [`trusted`](/docs/configure/trusted/modules/), [`escapes`](/docs/configure/escape-budget/checked-per-module/)
- Diagnostics: [U1001](/docs/errors/U1001/), [U1002](/docs/errors/U1002/), [U1003](/docs/errors/U1003/), [U1004](/docs/errors/U1004/), [U1005](/docs/errors/U1005/), [U1008](/docs/errors/U1008/), [U1009](/docs/errors/U1009/), [U3012](/docs/errors/U3012/), [U3020](/docs/errors/U3020/), [U3021](/docs/errors/U3021/), [U3024](/docs/errors/U3024/), [U5001](/docs/errors/U5001/), [U5002](/docs/errors/U5002/), [U5003](/docs/errors/U5003/), [U7001](/docs/errors/U7001/), [U7008](/docs/errors/U7008/), [U7009](/docs/errors/U7009/), [U7012](/docs/errors/U7012/)
- Specification: [diagnostics, the command line and project files](/docs/spec/13-diagnostics-and-abi/), [grammar](/docs/spec/02-grammar/), [static semantics](/docs/spec/10-static-semantics/), [functions and contracts](/docs/spec/04-functions-and-contracts/), [canonical form](/docs/spec/15-canonical-form/), [verification](/docs/spec/12-verification/), [packages](/docs/spec/30-packages/)
:::
