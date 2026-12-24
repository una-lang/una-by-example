---
learn: "15"
title: Concurrency and parallelism
editions: ["0.5"]
codes: [U0101, U0103, U1001, U2011, U2023, U2024, U2035, U3007, U3029, U5001]
time: 65
builds: A stock check that asks three warehouses at once about every line of an order
prerequisites: ["7", "10", "12", "14"]
template: 2
nav: ["together", "together for", "Failures and order", "tasks and start", "Day-to-day: every warehouse", "Testing it", "Common mistakes", "Exercises", "Recap and reference"]
---

# 15 Concurrency and parallelism

A program that asks a service a question waits for the answer. When it asks three warehouses how many lamps they hold, one after another, it waits three times, although none of the questions needs the answer of another. This chapter shows how to ask them all at once. You learn what it means for work to run at the same time, how to write it with `together` and `together for`, and exactly what Una promises about the result: what it can depend on, what happens when a warehouse does not answer, and in what order the effects are recorded. You end with a stock check that asks every warehouse about every line of an order at once.

## What you'll build

:::build
A stock check for a store with three warehouses, north, south and east. For every line of an order, it asks all three warehouses at the same time how many units they hold, and it checks all the lines at once too. It prints what each warehouse holds, whether the order ships, and which warehouse did not answer when one is offline:

```text include="day-to-day/expected/output.txt"
Order 1042
  LAMP-01: 5 wanted, 4 + 2 + 0 = 6 on hand, ships
  DESK-02: 2 wanted, 1 + 0 + 1 = 2 on hand, ships
  the whole order ships
Order 1043
  RUG-07: 6 wanted, 0 + 3 + 5 = 8 on hand, ships
  LAMP-01: 9 wanted, 4 + 2 + 0 = 6 on hand, short by 3
  the order waits for stock
Order 1042, again
  the east warehouse did not answer; check again later
```

You will learn to:

- run a few pieces of work at the same time, each bound to a name, with `together`;
- build a list with one piece of work per element, all at the same time, with `together for`;
- predict the result of concurrent work: the result of running it one piece after another;
- know which failure wins when several pieces fail, and in what order effects are recorded;
- test concurrent code with fakes, and read U2023 and the other diagnostics of this chapter.
:::

## Why it works this way

Running work at the same time is one of the hardest parts of programming in most languages. The trouble comes from two places. When two pieces of work change the same value, such as a counter, the result depends on which one gets there first: one update can be lost, and only on some runs. And when the result depends on timing, a test can pass a hundred times and fail on the next run, on another computer, or under load. Such bugs are hard to reproduce, and so hard to fix.

Una's main shape for concurrency, the `together` block, removes both sources. A piece of work that runs alongside others can read the values around it but cannot change them, so no two pieces ever change the same value. Every piece ends before the block that started it ends, so nothing keeps running in the background. And the result of the block is fixed: it is the result of running the pieces one after another, in the order they are written, stopping at the first failure. Running them at the same time can change how long the program waits, and the order in which the outside world sees their effects, but never what the program computes.

> [!KEY]
> In Una, a `together` block whose tasks use no time limit or `first of` gives the result of running them one after another, in the order written: concurrency changes when things happen, not what the program computes.

## 15.1 Running work at the same time: `together`

### What concurrent work is

Think of finding out how many lamps three warehouses hold, by phone. You can call the north warehouse, wait for the answer, then call the south one, then the east one. Or three clerks can each call one warehouse, at the same moment, while you wait until all three come back. The second way can take as long as the slowest call, not as long as all three together.

Work that runs this way is **concurrent**: several pieces of it are in progress at the same time, instead of one after another. Each piece is a **task**: a part of the program that runs on its own and ends with a result. In Una, a `together` block starts its tasks, waits until every one of them has ended, and then gives their results to the code that comes after it. No task outlives the block that started it. Running tasks this way, always inside a block that waits for them all, is called **structured concurrency**.

A word you will meet next to this one is **parallel**: two tasks run in parallel when the computer really runs them at the same instant, on two of its processor cores. Concurrency is the broader idea: the tasks are in progress at the same time, whether the computer runs them at the same instant or switches between them. Una lets you say that work may run concurrently; how much of it runs in parallel is the computer's business ([The interpreter and an executable](#the-interpreter-and-an-executable)).

### Why a program waits on several services at once

Most of the time a program spends waiting is not spent computing. It is spent waiting for answers: from a warehouse's stock service, a payment service, a database. In [chapter 12](/learn/capabilities/#s12-3) such a service is a capability, and each call of one of its operations waits until the service answers. Over a network, an answer can take a tenth of a second or more.

A program that asks two warehouses, one after the other, waits twice. Each step of a body runs to its end before the next one starts, as [chapter 1](/learn/hello/#s1-3) says, so the second question is not even sent until the first answer has come back. The two questions do not depend on each other, so nothing is gained by that order. With `together`, the program can send both and wait once, for the slower of the two.

Only the waiting can change. The result stays what it was, and this chapter shows that the result cannot change: the program computes the same totals, the same failures and the same report, whether the questions are asked one after another or at the same time.

### How to write `together`

Each example of this chapter is a package of its own, a step, as [chapter 2](/learn/numbers/#each-step-is-a-package) explains. The first step asks two warehouses for the units of one SKU, one after the other. `Warehouse` is a capability with one operation, `on_hand`, which can fail with `StockError` when a warehouse does not answer, and `shelves` is a handler that answers from a map, as the handler `warehouse` of [chapter 12](/learn/capabilities/#s12-3) does; here `Warehouse` names the capability, and the handler is `shelves`:

```una include="steps/01-one-after-another/src/stock.una" title="steps/01-one-after-another/src/stock.una" verified="check, run"
module stock

--- Why a warehouse gave no count.
kind StockError = | Offline(site: Text)

--- A warehouse's stock service: the units of a SKU on its shelves.
capability Warehouse
  op on_hand(sku: Text) -> Int
    fails StockError

--- A warehouse whose stock is held in a map: none of a SKU it does not stock.
handler shelves(stock: Map[Text, Int]) for Warehouse
  op on_hand(sku) = stock.get(key: sku).or_else(default: 0)

--- The units of `sku` in both warehouses, asked one after the other.
total(sku: Text) -> Int
  uses @north: Warehouse[on_hand]
  uses @south: Warehouse[on_hand]
  fails StockError
=
  const in_north = @north.on_hand(sku)
    if error pass
  const in_south = @south.on_hand(sku)
    if error pass
  in_north + in_south

pub main() -> Unit
  uses @console: Console[print]
=
  const north = empty_map().with(key: "LAMP-01", value: 4)
  const south = empty_map().with(key: "LAMP-01", value: 2)
  const counted = attempt total("LAMP-01") with @north = shelves(north), @south = shelves(south)
  when counted
    is Ok(units) -> @console.print("LAMP-01: {units} units")
    is Err(failure) -> @console.print("LAMP-01: no count, {failure}")
```

`una run .` prints:

```text include="steps/01-one-after-another/expected/output.txt"
LAMP-01: 6 units
```

`main` keeps the outcome of the call with `attempt`, and reads the `Result` with `when` ([chapter 7](/learn/failure/#s7-4)): a warehouse that does not answer is reported as such, never as a count of 0 units that no shelf holds.

The two `const` lines of `total` run in order: first the north warehouse is asked, and only when it has answered, the south one. To ask both at the same time, put the two `const` lines under `together`:

:::steps
```diff include="steps/01-one-after-another..steps/02-together:src/stock.una" title="src/stock.una"
--- a/src/stock.una
+++ b/src/stock.una
@@ -12,16 +12,17 @@
 handler shelves(stock: Map[Text, Int]) for Warehouse
   op on_hand(sku) = stock.get(key: sku).or_else(default: 0)
 
---- The units of `sku` in both warehouses, asked one after the other.
+--- The units of `sku` in both warehouses, both asked at the same time.
 total(sku: Text) -> Int
   uses @north: Warehouse[on_hand]
   uses @south: Warehouse[on_hand]
   fails StockError
 =
-  const in_north = @north.on_hand(sku)
-    if error pass
-  const in_south = @south.on_hand(sku)
-    if error pass
+  together
+    const in_north = @north.on_hand(sku)
+      if error pass
+    const in_south = @south.on_hand(sku)
+      if error pass
   in_north + in_south
 
 pub main() -> Unit
```

1. **`together`.** The keyword, alone on its line, opens the block. The block is a statement: a step of the body, like a `const` line.
2. **`const in_north = @north.on_hand(sku)`.** Each `const` line indented under `together` is a **branch**, and its expression is a task. This task asks the north warehouse.
3. **`if error pass`.** A branch keeps its handling clause, under it, as the same `const` would outside the block ([chapter 7](/learn/failure/#s7-3)).
4. **`const in_south = @south.on_hand(sku)`.** The second branch, a second task. The two tasks start together.
5. **`in_north + in_south`.** The first line after the block. It runs only when both tasks have ended, and both names are bound by then.
:::

`una run .` prints the same line as before:

```text include="steps/02-together/expected/output.txt"
LAMP-01: 6 units
```

That is the point of the change: the result is the same, and only the waiting can differ. Under `una run`, the tasks still run one after another, so this step takes no less time; the waiting shrinks in an executable that asks real services ([The interpreter and an executable](#the-interpreter-and-an-executable)).

### The forms of `together`

The module `forms` has one function for each way of writing a branch, and a `main` that calls them:

```una include="steps/03-together-forms/src/forms.una" title="steps/03-together-forms/src/forms.una" verified="check, run"
module forms

--- Why a warehouse gave no count.
kind StockError = | Offline(site: Text)

--- A warehouse's stock service: the units of a SKU on its shelves.
capability Warehouse
  op on_hand(sku: Text) -> Int
    fails StockError

--- A warehouse whose stock is held in a map: none of a SKU it does not stock.
handler shelves(stock: Map[Text, Int]) for Warehouse
  op on_hand(sku) = stock.get(key: sku).or_else(default: 0)

--- A warehouse that does not answer.
handler offline(site: Text) for Warehouse
  op on_hand(sku) = fail Offline(site)

--- Two branches: the units of `sku` in two warehouses.
total(sku: Text) -> Int
  uses @north: Warehouse[on_hand]
  uses @south: Warehouse[on_hand]
  fails StockError
=
  together
    const in_north = @north.on_hand(sku)
      if error pass
    const in_south = @south.on_hand(sku)
      if error pass
  in_north + in_south

--- Three branches: the units of `sku` in three warehouses, as a text.
three_sites(sku: Text) -> Text
  uses @north: Warehouse[on_hand]
  uses @south: Warehouse[on_hand]
  uses @east: Warehouse[on_hand]
  fails StockError
=
  together
    const in_north = @north.on_hand(sku)
      if error pass
    const in_south = @south.on_hand(sku)
      if error pass
    const in_east = @east.on_hand(sku)
      if error pass
  "{in_north} + {in_south} + {in_east} = {in_north + in_south + in_east}"

--- The units of `sku` in the one warehouse a caller hands over.
units_of(sku: Text) -> Int
  uses @warehouse: Warehouse[on_hand]
  fails StockError
=
  @warehouse.on_hand(sku)
    if error pass

--- A branch that installs its own handler: each store's stock comes from its own map.
two_stores(sku: Text, harbor: Map[Text, Int], market: Map[Text, Int]) -> Int
  fails StockError
=
  together
    const at_harbor = units_of(sku) with @warehouse = shelves(harbor)
      if error pass
    const at_market = units_of(sku) with @warehouse = shelves(market)
      if error pass
  at_harbor + at_market

--- Branches that handle their own failure: a warehouse that does not answer counts as none.
estimate(sku: Text) -> Int
  uses @north: Warehouse[on_hand]
  uses @south: Warehouse[on_hand]
=
  together
    const in_north = @north.on_hand(sku)
      if error use 0
    const in_south = @south.on_hand(sku)
      if error use 0
  in_north + in_south

--- A count as the log shows it: the units, or the failure that stopped the count.
shown(counted: Result[Int, StockError]) -> Text
=
  when counted
    is Ok(units) -> "{units}"
    is Err(failure) -> "no count, {failure}"

pub main() -> Unit
  uses @console: Console[print]
=
  const north = empty_map().with(key: "LAMP-01", value: 4)
  const south = empty_map().with(key: "LAMP-01", value: 2)
  const east = empty_map().with(key: "DESK-02", value: 3)
  const units = attempt total("LAMP-01") with @north = shelves(north), @south = shelves(south)
  @console.print("two branches: {shown(units)}")
  const line = attempt three_sites("LAMP-01") with @north = shelves(north), @south = shelves(south), @east = shelves(east)
  const summed = when line
    is Ok(sum) -> sum
    is Err(failure) -> "no count, {failure}"
  @console.print("three branches: {summed}")
  const stores = attempt two_stores("LAMP-01", harbor: north, market: south)
  @console.print("a handler per branch: {shown(stores)}")
  const silent = attempt total("LAMP-01") with @north = shelves(north), @south = offline("south")
  @console.print("a branch that fails: {shown(silent)}")
  const rough = estimate("LAMP-01") with @north = shelves(north), @south = shelves(south)
  @console.print("a clause per branch: {rough}")
```

`una run .` prints:

```text include="steps/03-together-forms/expected/output.txt"
two branches: 6
three branches: 4 + 2 + 0 = 6
a handler per branch: 6
a branch that fails: no count, Offline("south")
a clause per branch: 6
```

#### Two branches

`total` is the smallest `together`: two branches, each one call of an operation. A `together` block always has at least two branches.

`main` calls it twice. The second call installs `offline("south")`, a warehouse that does not answer: the south branch passes its failure on, `total` fails, and `attempt` keeps the failure. `shown` turns either outcome into the text of the line, so a warehouse that did not answer prints as `no count, Offline("south")`, not as a total. [Rule 2: the first failure in order wins](#rule-2-the-first-failure-in-order-wins) shows how the block ends then.

#### Three branches or more

`three_sites` asks three warehouses, `@north`, `@south` and `@east`, at once. A block may have as many branches as you need, each on its own `const` line, and they all may run at the same time. After the block, the three names are bound, and the last line puts them in a text.

#### A branch that installs a handler: `with`

`two_stores` has no warehouse bindings of its own. Each branch calls `units_of` with a handler installed for that one call, `with @warehouse = shelves(harbor)` and `with @warehouse = shelves(market)`, as [chapter 12](/learn/capabilities/#s12-4) shows. Each task gets its own installation, so the two tasks ask two different warehouses through the same function.

#### A branch that handles its own failure

`estimate` handles each failure in its branch, with `if error use 0`: a warehouse that does not answer counts as none. A branch takes any clause of [chapter 7](/learn/failure/#s7-3), and the clause applies to that branch alone. Since every failure is handled, `estimate` itself cannot fail, and its header has no `fails`. A branch may also keep its outcome with `attempt` in place of a clause, as in `const in_north = attempt @north.on_hand(sku)`: the name is then a `Result` ([chapter 7](/learn/failure/#s7-4)), and the branch never fails.

#### What a branch may hold

The expression of a branch is any expression a `const` takes: a call of an operation, a call of your own function, an arithmetic expression, a text. Usually it is a call that waits for something, since that is what is worth running at the same time. A branch may also call a function that has its own `together` inside: tasks may hold tasks.

### How `together` behaves

#### A branch sees what came before the block, not its siblings

The expression of a branch sees every name bound before the block: the parameters, and the `const` and `var` lines above `together`. It does not see the names of the other branches, its **siblings**, since they are computed at the same time and do not exist yet. Here a third branch tries to add the other two:

```diff include="steps/03-together-forms..steps/04-sibling:src/forms.una" title="src/forms.una"
--- a/src/forms.una
+++ b/src/forms.una
@@ -27,7 +27,8 @@
       if error pass
     const in_south = @south.on_hand(sku)
       if error pass
-  in_north + in_south
+    const both = in_north + in_south
+  both
 
 --- Three branches: the units of `sku` in three warehouses, as a text.
 three_sites(sku: Text) -> Text
```

```text include="steps/04-sibling/expected/rendered.txt"
[U1001] Error: cannot find name `in_north` in this module, its imports or the prelude
    ╭─[ src/forms.una:30:18 ]
    │
 30 │     const both = in_north + in_south
    │                  ────┬───
    │                      ╰───── cannot find name `in_north` in this module, its imports or the prelude
    │
    │ Note: run `una explain U1001` for an explanation
────╯
[U1001] Error: cannot find name `in_south` in this module, its imports or the prelude
    ╭─[ src/forms.una:30:29 ]
    │
 30 │     const both = in_north + in_south
    │                             ────┬───
    │                                 ╰───── cannot find name `in_south` in this module, its imports or the prelude
    │
    │ Note: run `una explain U1001` for an explanation
────╯
```

The message is the one for a name that does not exist at all, U1001, once for each sibling the branch reads. The marks point at the two names. Inside the block, `in_north` and `in_south` do not exist yet; after the block, they do. The repair is the one `total` already uses: compute the sum on the first line after the block.

#### At least two branches, and only `const` or `var` lines

A block of one branch would run one task while the function waits for it, which is what a plain `const` already does. So Una refuses it:

```diff include="steps/03-together-forms..steps/05-one-branch:src/forms.una" title="src/forms.una"
--- a/src/forms.una
+++ b/src/forms.una
@@ -25,9 +25,7 @@
   together
     const in_north = @north.on_hand(sku)
       if error pass
-    const in_south = @south.on_hand(sku)
-      if error pass
-  in_north + in_south
+  in_north
 
 --- Three branches: the units of `sku` in three warehouses, as a text.
 three_sites(sku: Text) -> Text
```

```text include="steps/05-one-branch/expected/rendered.txt"
[U2024] Error: `together` needs at least two branches; with one, write a plain `const`
    ╭─[ src/forms.una:25:3 ]
    │
 25 │   together
    │   ────┬───
    │       ╰───── `together` needs at least two branches; with one, write a plain `const`
    │
    │ Note: run `una explain U2024` for an explanation
────╯
```

The message gives the repair: with one task, write a plain `const`. The same code, U2024, reports a block that holds a line other than a `const` or a `var`, such as a call standing on its own: every line under `together` is a branch, and a branch is a `const` or a `var` line. A `var` branch binds a name that later lines may change, after the block, as a `var` outside it would. A step that needs several lines goes into a function, and the branch calls it.

#### After the block, the names come in order

When every task has ended, the names of the branches are bound in the order of the branches, as consecutive `const` lines would bind them. Each name has the type its `const` would give it outside the block, and the verifier knows about it what it would know after that `const`.

#### The block ends when every task has ended

The line after the block runs only when all its tasks have ended. A task cannot keep running after its block, and it cannot be handed to other code to finish later: a branch gives a value, not a task.

#### `together` is a step, not a value

`together` with branches is a statement: it binds names and gives no value of its own. So it cannot stand after `const` or `var`, and it cannot be the last line of a body, the line that gives the function's result. Both are U0101, and [Common mistakes](#s15-7) shows each one. To build a list of results, use `together for` ([section 15.2](#s15-2)).

#### Edition `0.2` and later

`together` is a keyword from edition `0.2` on, so it is one in edition `0.5`, the edition of this chapter's packages. In a package of edition `0.1`, it is a reserved word ([chapter 19](/learn/editions/)).

### `together` or plain `const` lines

:::decide
**Which to use:**

| You want… | Use |
| --- | --- |
| Two or more calls that wait on services and do not need each other's answers | `together`, one branch per call |
| A call that needs the result of an earlier one | plain `const` lines, in order |
| One call | a plain `const` |
| A failure of one service to fail the whole step | `if error pass` on that branch |
| A failure of one service to count as a default | `if error use` on that branch |
| One result for each element of a list | `together for` ([section 15.2](#s15-2)) |
:::

### Check yourself: a warehouse that does not answer

This step asks two warehouses twice, once with `estimate` and once with `total`. The north warehouse holds 4 lamps, and the south one does not answer: `offline` is a handler whose operation always fails with `Offline`.

```una include="steps/06-estimate/src/estimate.una" title="steps/06-estimate/src/estimate.una"
module estimate

--- Why a warehouse gave no count.
kind StockError = | Offline(site: Text)

--- A warehouse's stock service: the units of a SKU on its shelves.
capability Warehouse
  op on_hand(sku: Text) -> Int
    fails StockError

--- A warehouse whose stock is held in a map: none of a SKU it does not stock.
handler shelves(stock: Map[Text, Int]) for Warehouse
  op on_hand(sku) = stock.get(key: sku).or_else(default: 0)

--- A warehouse that does not answer.
handler offline(site: Text) for Warehouse
  op on_hand(sku) = fail Offline(site)

--- The units of `sku` in two warehouses: a warehouse that does not answer counts as none.
estimate(sku: Text) -> Int
  uses @north: Warehouse[on_hand]
  uses @south: Warehouse[on_hand]
=
  together
    const in_north = @north.on_hand(sku)
      if error use 0
    const in_south = @south.on_hand(sku)
      if error use 0
  in_north + in_south

--- The units of `sku` in two warehouses: a warehouse that does not answer fails the count.
total(sku: Text) -> Int
  uses @north: Warehouse[on_hand]
  uses @south: Warehouse[on_hand]
  fails StockError
=
  together
    const in_north = @north.on_hand(sku)
      if error pass
    const in_south = @south.on_hand(sku)
      if error pass
  in_north + in_south

pub main() -> Unit
  uses @console: Console[print]
=
  const north = empty_map().with(key: "LAMP-01", value: 4)
  const rough = estimate("LAMP-01") with @north = shelves(north), @south = offline("south")
  @console.print("estimate: {rough}")
  const exact = attempt total("LAMP-01") with @north = shelves(north), @south = offline("south")
  @console.print("total: {exact}")
```

What does `una run .` print?

:::answer Show the answer
```text include="steps/06-estimate/expected/output.txt"
estimate: 4
total: Err(Offline("south"))
```

In `estimate`, each branch handles its own failure, so the south branch gives 0 and the block ends normally: 4 + 0. In `total`, the south branch passes its failure on, so the block fails, `total` fails with it, and `main` keeps that failure with `attempt` ([section 7.4](/learn/failure/#s7-4)): `Err(Offline("south"))` names the warehouse that did not answer. Running the branches at the same time changes neither answer.
:::

## 15.2 Building a list at the same time: `together for`

### What `together for` is

`together` suits a few pieces of work you can name one by one. Often the pieces come from a list: one question per line of an order, one label per SKU. `together for` runs one task for each element of a list, or for each number of a range, all of them concurrent, and gives the list of their results.

It reads like the `for` loop of [chapter 9](/learn/loops/#s9-1), with one difference that matters. A `for` loop takes its turns one after another, and a turn may change a name declared before the loop with `var`. The tasks of `together for` run concurrently, and each one gives back a value. `together for` builds a list: one element per task, in the order of the list it walks.

### Why one task per element

A store checks an order of ten lines against its warehouses. Asked one line after another, the check takes ten times as long as one line. The lines do not depend on each other, so they can all be checked at once, and in an executable the check can take about as long as the slowest line. The number of lines is known only when the program runs, so a `together` block, whose branches are written one by one, cannot do it. `together for` makes as many tasks as the list has elements.

### How to write `together for`

The module `labels` has one function for each form:

```una include="steps/07-together-for-forms/src/labels.una" title="steps/07-together-for-forms/src/labels.una" verified="check, run"
module labels

--- A shelf label for each SKU: a `together for` over a list, as the value of a `const`.
labels(skus: List[Text]) -> List[Text]
  ensures result.len == skus.len
=
  const made = together for sku in skus
    "label {sku}"
  made

--- The shelf's quantity table: what 1, 2 and up to `most` units of a product cost, in cents. A
--- `together for` over a range.
price_table(cents: Int, most: Int) -> List[Int]
  requires most >= 0
  ensures result.len == most
=
  together for units in 1..most
    units * cents

--- A body of several lines, the sale price of each price at 15 percent off: its last line is
--- the task's value.
sale_prices(prices: List[Int]) -> List[Text]
=
  together for cents in prices
    const off = cents * 15 / 100
    const sale = cents - off
    "{sale} cents, {off} off"

--- A `together for` inside a `together for`: the label of each SKU of each order.
order_labels(orders: List[List[Text]]) -> List[List[Text]]
=
  together for order in orders
    labels(order)

pub main() -> Unit
  uses @console: Console[print]
=
  const skus = ["LAMP-01", "DESK-02", "RUG-07"]
  @console.print("{labels(skus)}")
  @console.print("{labels([])}")
  @console.print("{price_table(1_990, most: 3)}")
  @console.print("{price_table(1_990, most: 0)}")
  @console.print("{sale_prices([1_990, 15_900, 4_500])}")
  const lamps = ["LAMP-01"]
  const desks = ["DESK-02", "DESK-05"]
  @console.print("{order_labels([lamps, desks])}")
  var shelf: List[Text] = []
  shelf = together for sku in desks
    "shelf {sku}"
  @console.print("{shelf}")
```

`una run .` prints:

```text include="steps/07-together-for-forms/expected/output.txt"
["label LAMP-01", "label DESK-02", "label RUG-07"]
[]
[1990, 3980, 5970]
[]
["1692 cents, 298 off", "13515 cents, 2385 off", "3825 cents, 675 off"]
[["label LAMP-01"], ["label DESK-02", "label DESK-05"]]
["shelf DESK-02", "shelf DESK-05"]
```

#### Over a list

`together for sku in skus`, then an indented body. `sku` is the **element name**, as the loop variable of a `for` loop: in each task, it stands for one element of `skus`. The body is the work of one task, and its last line is the task's value: here the text `"label {sku}"`. The result is a `List[Text]`, one label per SKU. `labels([])` walks an empty list, starts no task, and gives an empty list.

#### Over a range

`together for units in 1..most` runs one task per whole number of the range, here one per quantity of the shelf's table, as a `for` loop over a range takes one turn per number ([chapter 9](/learn/loops/#s9-1)). Both kinds of range work, `..` with its end and `..<` without. `price_table(1_990, most: 0)` walks the empty range `1..0`, starts no task, and gives an empty list.

#### A body of several lines

The body of `sale_prices` has three lines. The first two are `const` lines of the task's own, and the last line is the task's value. A name made in the body is the task's own: each task has its own `off` and its own `sale`.

#### Where it stands: after `const`, as the last line, or in an assignment

`together for` gives a value, so it stands where a value goes:

- after `const`, as in `labels`: `const made = together for sku in skus`, or after `var`;
- as the last line of a body, as in `price_table` and `sale_prices`, where it is the function's result;
- after `=` in an assignment to a `var` name ([chapter 9](/learn/loops/#s9-2)), as `shelf = together for sku in desks` in `main`.

#### One inside another

`order_labels` walks a list of orders, each a list of SKUs, and its body calls `labels`, which has a `together for` of its own. The result is a list of lists, one per order, each in the order of its SKUs. A `together for` may also stand directly in the body of another.

### Counting the stock of every SKU

The forms together, with warehouses. `stock_lines` counts several SKUs at once, and each of its tasks calls `total`, which asks two warehouses at once:

:::steps
```una include="steps/08-stock-of-each/src/stock.una" title="steps/08-stock-of-each/src/stock.una" verified="check, run"
module stock

--- Why a warehouse gave no count.
kind StockError = | Offline(site: Text)

--- A warehouse's stock service: the units of a SKU on its shelves.
capability Warehouse
  op on_hand(sku: Text) -> Int
    fails StockError

--- A warehouse whose stock is held in a map: none of a SKU it does not stock.
handler shelves(stock: Map[Text, Int]) for Warehouse
  op on_hand(sku) = stock.get(key: sku).or_else(default: 0)

--- The units of `sku` in both warehouses, both asked at the same time.
total(sku: Text) -> Int
  uses @north: Warehouse[on_hand]
  uses @south: Warehouse[on_hand]
  fails StockError
=
  together
    const in_north = @north.on_hand(sku)
      if error pass
    const in_south = @south.on_hand(sku)
      if error pass
  in_north + in_south

--- One line per SKU, every SKU counted at the same time.
stock_lines(skus: List[Text]) -> List[Text]
  uses @north: Warehouse[on_hand]
  uses @south: Warehouse[on_hand]
  fails StockError
=
  together for sku in skus
    const units = total(sku)
      if error pass
    "{sku}: {units} units"

pub main() -> Unit
  uses @console: Console[print]
=
  const north = empty_map().with(key: "LAMP-01", value: 4).with(key: "DESK-02", value: 3)
  const south = empty_map().with(key: "LAMP-01", value: 2)
  const counted = attempt stock_lines(["LAMP-01", "DESK-02",
      "CHAIR-09"
    ]) with @north = shelves(north), @south = shelves(south)
  when counted
    is Ok(lines) ->
      for line in lines
        @console.print(line)
    is Err(failure) -> @console.print("no stock lines, {failure}")
```

1. **`total`, with a `together` of its own.** Tasks inside tasks: `total` asks the two warehouses at the same time, and each task of `stock_lines` calls it. Three SKUs, two warehouses each: six questions, which may all be in progress at once.
2. **`together for sku in skus`.** One task per SKU, as the last line of the body, so the list it builds is the function's result.
3. **`const units = total(sku)`, then `if error pass`.** A line of the body that can fail takes a clause, as in any block. A failure of `total` makes its task fail, and the task's failure makes `stock_lines` fail.
4. **`"{sku}: {units} units"`.** The last line, the task's value.
5. **`with @north = shelves(north), @south = shelves(south)`.** The bindings in tasks. Each task uses `@north` and `@south`, the bindings of the `uses` lines of `stock_lines`. `main` installs both handlers for the one call, and every task of that call sees them.
6. **`attempt`, then `when counted`.** `main` keeps the outcome of the call: the lines, when every task ended, or the failure that stopped the count. It prints the lines, or which warehouse did not answer, and never mixes a message into the stock lines.
:::

`una run .` prints:

```text include="steps/08-stock-of-each/expected/output.txt"
LAMP-01: 6 units
DESK-02: 3 units
CHAIR-09: 0 units
```

`CHAIR-09` is in neither map, so both warehouses answer 0.

### How `together for` behaves

#### The results come in the order of the list

The list `together for` gives has its results in the order of the elements, whatever order the tasks finish in. If the task for `CHAIR-09` finishes first, its line is still the third. You never sort the results back into place.

#### One element, one task

The result has exactly as many elements as the list it walks, or as the range has numbers: one per task. An empty list or an empty range starts no task, and gives an empty list.

#### What the verifier knows: the length

The verifier knows that length too. `labels` promises `ensures result.len == skus.len`, and `price_table` promises `ensures result.len == most`, from `requires most >= 0`. `una check .` proves both from the `together for` alone ([chapter 5](/learn/contracts/#s5-2)). Each element has the type of the body's last line, with whatever that type promises.

#### It gives a value, so it ends a block or names one

A `together for` that is neither named by a `const` or a `var`, nor assigned, nor the last line of its block would build a list and lose it. Here `stock_lines` gets a line after it:

```diff include="steps/08-stock-of-each..steps/09-for-statement:src/stock.una" title="src/stock.una"
--- a/src/stock.una
+++ b/src/stock.una
@@ -35,6 +35,7 @@
     const units = total(sku)
       if error pass
     "{sku}: {units} units"
+  ["no SKUs asked"]
 
 pub main() -> Unit
   uses @console: Console[print]
```

```text include="steps/09-for-statement/expected/rendered.txt"
[U0101] Error: a `together for` must be the last line of its block or the value of a `const` or of an assignment
    ╭─[ src/stock.una:34:3 ]
    │
 34 │   together for sku in skus
    │   ────┬───
    │       ╰───── a `together for` must be the last line of its block or the value of a `const` or of an assignment
    │
    │ Note: run `una explain U0101` for an explanation
────╯
```

The message says where a `together for` may stand: as the last line of its block, as the value of a `const`, or as the value of an assignment to a `var` name, as in `main` above. It may also be the value of a `var`, which the message leaves out. Name the list, or make it the last line.

#### It builds a list, not a total

A task cannot change a name declared outside it, so a `together for` cannot add up a running total as a `for` loop does. Build the list, then add it up after the block, with `sum` or `fold` ([chapter 10](/learn/collections/#s10-3)). [Section 15.3](#s15-3) says why.

### A loop, `map` or `together for`

:::decide
**Which to use:**

| You want… | Use |
| --- | --- |
| One result per element, each from a call that waits on a service | `together for` |
| One result per element, from a short pure computation | `map` ([chapter 10](/learn/collections/#s10-3)), or `together for` |
| A running total, or a turn that reads what the turn before it left | a `for` loop with `var` ([chapter 9](/learn/loops/#s9-2)) |
| A few different pieces of work, each with its own name | `together` with branches ([section 15.1](#s15-1)) |
| A step for each element that only prints | a `for` loop: printing in order is what you want |
| A step for each element that only has effects, a few at a time | `tasks` and `start` ([section 15.4](#s15-4)) |
:::

In an executable, the tasks run on a pool of threads ([The interpreter and an executable](#the-interpreter-and-an-executable)), and starting a task, and copying in what it reads, is work too. So `together for` pays off when each task waits for something, such as a service. For a short computation that waits for nothing, such as building a label, `map` reads more simply.

### Check yourself: the order of the results

`plan` decides, for each SKU, whether to order more of it:

```una include="steps/10-restock/src/restock.una" title="steps/10-restock/src/restock.una"
module restock

--- What to do about each SKU: order more when fewer than `reorder_below` units are left. A SKU
--- the stock does not list is not this store's to order.
plan(skus: List[Text], stock: Map[Text, Int], reorder_below: Int) -> List[Text]
=
  together for sku in skus
    when stock.get(key: sku)
      is Some(units) -> if units < reorder_below then "order {sku}" else "{sku} ok"
      is None -> "{sku} not stocked"

pub main() -> Unit
  uses @console: Console[print]
=
  const stock = empty_map().with(key: "DESK-02", value: 1).with(key: "LAMP-01", value: 8)
  const skus = ["RUG-07", "LAMP-01", "DESK-02"]
  @console.print("{plan(skus, stock: stock, reorder_below: 3)}")
```

Suppose the task for `LAMP-01` finishes first. What does `una run .` print?

:::answer Show the answer
```text include="steps/10-restock/expected/output.txt"
["RUG-07 not stocked", "LAMP-01 ok", "order DESK-02"]
```

The results come in the order of `skus`, `RUG-07`, `LAMP-01`, `DESK-02`, whatever order the tasks finish in. `RUG-07` is not in the map, so its task says that the store does not stock it, rather than ordering it as if it had run out. `DESK-02` has 1 unit left, fewer than `reorder_below`, and `LAMP-01` has 8.
:::

## 15.3 What the result can depend on: failures and order

### What it means for a result to depend on something

A result **depends** on something when changing that thing can change the result. The total of an order depends on its lines: change a quantity, and the total changes. A well-made program's result depends on its inputs, and on the answers its services give, and on nothing else.

With concurrent tasks, there is one more candidate: timing. Which task finishes first can change from run to run, with the load of the computer or the speed of the network. In Una, the result of a `together` block whose tasks use no time limit or `first of` never depends on it. This section states the guarantee, the three rules that give it, and what timing can still change.

### Why shared changes go wrong: races

Picture two clerks who keep one tally on a whiteboard. Each reads the number, adds the boxes they counted, and writes the new number. If both read 10 at the same moment, one adds 3 and writes 13, the other adds 5 and writes 15, and the 3 boxes are lost. Had one clerk waited for the other, the board would read 18. This is a **race**: two tasks change the same value, and the result depends on which one gets there first. It happens only on some runs, which is what makes a race so hard to find.

In many languages, tasks share values that both may change, and a programmer must add locks or other care to keep them from racing. In Una, tasks never share a value that changes, so a race cannot be written.

### The guarantee: the result of a run one after another

The result of a `together` block, and of a `together for`, is the result of running its tasks one after another, in the order they are written, and stopping at the first one that fails. You can always predict the result by reading the tasks in order, as if `together` were not there. Three rules give that guarantee.

### Rule 1: tasks share nothing that changes

A task **captures** the values of the names around it that it reads: it gets their values as they are when the block starts, as a lambda does ([chapter 10](/learn/collections/#s10-2)). It cannot change a name declared outside it. Here `stock_lines` counts the SKUs it was asked about in an outer `var` name:

```diff include="steps/08-stock-of-each..steps/11-shared-counter:src/stock.una" title="src/stock.una"
--- a/src/stock.una
+++ b/src/stock.una
@@ -31,10 +31,13 @@
   uses @south: Warehouse[on_hand]
   fails StockError
 =
-  together for sku in skus
+  var asked = 0
+  const lines = together for sku in skus
+    asked = asked + 1
     const units = total(sku)
       if error pass
     "{sku}: {units} units"
+  lines.append(item: "{asked} SKUs asked")
 
 pub main() -> Unit
   uses @console: Console[print]
```

```text include="steps/11-shared-counter/expected/rendered.txt"
[U2023] Error: `asked` is declared outside this `together` task, which captures its value and cannot change it, so it cannot be assigned here; return the new value from the task instead
    ╭─[ src/stock.una:36:5 ]
    │
 36 │     asked = asked + 1
    │     ──┬──
    │       ╰──── `asked` is declared outside this `together` task, which captures its value and cannot change it, so it cannot be assigned here; return the new value from the task instead
    │
    │ Note: run `una explain U2023` for an explanation
────╯
```

The marks point at `asked`, the name being assigned. The three tasks run at the same time, so `asked = asked + 1` would be the whiteboard of the two clerks, and the count could come out 1, 2 or 3. The message gives the repair: return the new value from the task. Here, each task already returns its line, so the number of SKUs asked is the length of the list, and `main` reads it there. The function keeps its body of step 8, and its list holds only stock lines:

```diff include="steps/08-stock-of-each..steps/12-count-returned:src/stock.una" title="src/stock.una"
--- a/src/stock.una
+++ b/src/stock.una
@@ -48,4 +48,5 @@
     is Ok(lines) ->
       for line in lines
         @console.print(line)
+      @console.print("{lines.len} SKUs asked")
     is Err(failure) -> @console.print("no stock lines, {failure}")
```

```text include="steps/12-count-returned/expected/output.txt"
LAMP-01: 6 units
DESK-02: 3 units
CHAIR-09: 0 units
3 SKUs asked
```

Passing an outer name to a function that changes it for its caller (`edit`, [section 16.2](/learn/memory/#s16-2)) or takes it over (`take`, [section 16.3](/learn/memory/#s16-3)) is U2023 too. A task's own names, made in its body, are its own: it may declare them with `var` and change them, as any block may.

### Rule 2: the first failure in order wins

When one task fails, the block fails too, and the failure it gives is the failure that a run one after another would give: the failure of the first task, in the order written, that fails.

- **The tasks after it are canceled.** A task written after a failing one is **canceled** if it is still running: it is stopped, and its result is dropped, since the block will fail anyway. One that has already ended keeps what it did, and its result is dropped too. A task that has not started yet never starts.
- **The tasks before it run on.** A task written before the failing one keeps running to its end, since a run one after another would have run it first. It may fail in turn, and then its failure is the one that wins.
- **Canceling waits for a safe point.** A canceled task stops at its next call, operation or loop turn. An operation already in progress, such as a question a warehouse is answering, completes, and what it already did stays done.
- **The block still waits.** It fails only after every task has ended, failed or stopped.

This step asks two warehouses with `total`, first with the south one offline, then with both offline:

```una include="steps/13-failures/src/failures.una" title="steps/13-failures/src/failures.una" verified="check, run, test"
module failures

--- Why a warehouse gave no count.
kind StockError = | Offline(site: Text)

--- A warehouse's stock service: the units of a SKU on its shelves.
capability Warehouse
  op on_hand(sku: Text) -> Int
    fails StockError

--- A warehouse whose stock is held in a map: none of a SKU it does not stock.
handler shelves(stock: Map[Text, Int]) for Warehouse
  op on_hand(sku) = stock.get(key: sku).or_else(default: 0)

--- A warehouse that does not answer.
handler offline(site: Text) for Warehouse
  op on_hand(sku) = fail Offline(site)

--- The units of `sku` in both warehouses, both asked at the same time.
total(sku: Text) -> Int
  uses @north: Warehouse[on_hand]
  uses @south: Warehouse[on_hand]
  fails StockError
=
  together
    const in_north = @north.on_hand(sku)
      if error pass
    const in_south = @south.on_hand(sku)
      if error pass
  in_north + in_south

pub main() -> Unit
  uses @console: Console[print]
=
  const north = empty_map().with(key: "LAMP-01", value: 4)
  const south_down = attempt total("LAMP-01") with @north = shelves(north), @south = offline("south")
  @console.print("south offline: {south_down}")
  const both_down = attempt total("LAMP-01") with @north = offline("north"), @south = offline("south")
  @console.print("both offline: {both_down}")

test "the north warehouse is asked even though the south one fails"
  given @north = shelves(empty_map().with(key: "LAMP-01", value: 4))
  given @south = offline("south")
  do total("LAMP-01")
  expect fails Offline
  expect performed @north.on_hand
```

`una run .` prints:

```text include="steps/13-failures/expected/output.txt"
south offline: Err(Offline("south"))
both offline: Err(Offline("north"))
```

With both warehouses offline, both tasks fail, perhaps the south one first. The block still fails with `Offline("north")`, the failure of the first branch, as a run one after another would. The test checks the second point of the list: when the south warehouse fails, the north one, the branch before it, was still asked. `una test .` prints:

```text include="steps/13-failures/expected/commands/test.txt#L2-L4"
test failures "the north warehouse is asked even though the south one fails" ... ok

1 test: 1 passed, 0 failed
```

Under `una test`, which runs the tasks one after another, a task after a failing one never starts, so a test could state that its warehouse was not asked, and pass every time. But that is the interpreter's schedule, not a promise of the language: in an executable, that task may have asked its warehouse before it was canceled. So `expect performed` and `expect not performed` belong on the tasks before a failing one, and on blocks that do not fail ([chapter 14](/learn/testing/#s14-3)).

### Rule 3: effects are recorded in task order

What a program does to the world outside it, such as asking a service or printing a line, is an effect ([chapter 12](/learn/capabilities/#s12-1)). Una keeps a record of the operations a run performs, the trace that `expect performed` reads ([section 14.3](/learn/testing/#s14-3)). In the trace, the operations of a block's tasks are listed task by task, in the order of the tasks, each task's operations in its own order, whatever order they really happened in. The trace of a canceled task ends where it stopped, with a mark that it was canceled.

What the record cannot fix is the moment each effect reaches the outside world. Here each task prints a line:

```una include="steps/14-printing-tasks/src/announce.una" title="steps/14-printing-tasks/src/announce.una" verified="check, run"
module announce

--- Prints a line for each SKU from its own task, and gives back the shelf label of each SKU.
announce(skus: List[Text]) -> List[Text]
  uses @console: Console[print]
=
  together for sku in skus
    @console.print("checking {sku}")
    "label {sku}"

pub main() -> Unit
  uses @console: Console[print]
=
  const labels = announce(["LAMP-01", "RUG-07", "DESK-02"])
  @console.print("labels: {labels}")
```

`una run .` prints:

```text include="steps/14-printing-tasks/expected/output.txt"
checking LAMP-01
checking RUG-07
checking DESK-02
labels: ["label LAMP-01", "label RUG-07", "label DESK-02"]
```

`una run` gives the lines in task order every time, for the reason of [The interpreter and an executable](#the-interpreter-and-an-executable). But tasks that run at the same time may print in any order: a program built into an executable may print `checking RUG-07` first. Each task's own lines keep their order, and the result, the list of labels in the order of the SKUs, is always the same. When the order of the lines matters, print after the block, from the results, as every other program of this chapter does.

### The interpreter and an executable

`una run` and `una test` run your program in Una's **interpreter**, which follows the program step by step. It runs the tasks of a block one after another, in their order: that is one of the ways the tasks may run, and it is the one the guarantee describes, so the interpreter is the reference. Its runs are the same every time.

`una build` turns a program into an **executable**, a file the computer runs directly ([section 18.5](/learn/tools/#s18-5)). There, the tasks run on a small pool of **threads**, by default one for each core of the processor. A thread is a line of work that the computer runs at the same time as others, on another core when it has one. Each task gets its own copy of the values it reads when it starts, and its result is copied back when it ends. The tasks may really run at the same time, but nothing promises it: an executable starts a block's tasks a group at a time, so a very long list does not run all at once, and how many run together is the implementation's choice. The executable gives the same result, the same failure and the same exit status as the interpreter, as long as the run stays within its limits. Each task's copies count toward the run's memory limit, so an executable can stop with U6003 where `una run` does not ([section 16.4](/learn/memory/#s16-4)). Within the limits, what may differ is only what timing decides: the order in which the lines of different tasks appear, and how far a canceled task got.

### What Una leaves out

This chapter teaches `together` and `together for`, which exist from edition `0.2` and are the whole of concurrency there, and tasks that only have effects, `tasks` and `start`, which edition `0.4` adds ([section 15.4](#s15-4)). Edition `0.4` also adds two forms whose result depends on timing by design, a time limit (`within`) and a race to take the first answer (`first of`), and edition `0.5`, the edition of this chapter's packages, keeps them; this chapter does not use them ([Tasks and time](/docs/guides/tasks-and-time/), [chapter 19](/learn/editions/)). No value stands for a task, to keep and wait for later, no task runs on after the code that started it, and there is no channel for tasks to send each other messages. `async` and `await`, which some languages use for waiting on a service, are not part of Una: `una check` answers U0103, "not supported; use `tasks` and `start`, or `together`" ([Writing `await` (U0103)](#writing-await-u0103)). A task that never ends keeps its block from ending: Una does not check that a task ends.

### Code whose result does not depend on timing

:::decide
**Which to use:**

| You want… | Use |
| --- | --- |
| A count or a total over the tasks | return a value from each task, then combine the list after the block |
| One service failure to fail everything | `if error pass` in the task: the first failure in order wins |
| To go on without a service that fails | `if error use` in the task, or `attempt` ([chapter 7](/learn/failure/#s7-4)) |
| Lines printed in a fixed order | print after the block, from its results |
| A test about the services a block asked | `expect performed` on tasks before the failing one, or on a block that does not fail |
:::

### Check yourself: the first failure

`close_sites` closes each site at once, and a site with no count fails:

```una include="steps/15-first-failure/src/closing.una" title="steps/15-first-failure/src/closing.una"
module closing

kind CloseError = | NotCounted(site: Text)

--- The closing count of a site, from the counts that came in. A site with no count fails.
closing_count(site: Text, counted: Map[Text, Int]) -> Int
  fails CloseError
=
  counted.get(key: site)
    if none fail NotCounted(site: site)

--- The closing count of every site, one task per site.
close_sites(sites: List[Text], counted: Map[Text, Int]) -> List[Int]
  fails CloseError
=
  together for site in sites
    closing_count(site, counted: counted)
      if error pass

pub main() -> Unit
  uses @console: Console[print]
=
  const counted = empty_map().with(key: "north", value: 12)
  const outcome = attempt close_sites(["north", "south", "east"], counted: counted)
  @console.print("{outcome}")
```

Only `north` has a count, so the tasks for `south` and `east` both fail. What does `una run .` print, every time?

:::answer Show the answer
```text include="steps/15-first-failure/expected/output.txt"
Err(NotCounted("south"))
```

The block fails with the failure of the first task, in list order, that fails: `south`, as a run one after another would. In an executable the `east` task may fail first, and the answer is the same.
:::

## 15.4 Tasks that only have effects: `tasks` and `start`

### What a started task is

Picture the packing tables of a store at the end of the day. A supervisor hands each order to the next free packer and goes on to the next order at once, without waiting for the first box to be closed. There are two tables, so at most two orders are packed at the same time; an order that comes up while both tables are busy waits for one to free up. No packer brings anything back to the supervisor: the work is the packed box. The supervisor leaves only when every order handed out is done.

In Una, `start` is the supervisor handing out an order. It starts a task and goes on at once, without waiting for it. A started task gives nothing back: no value and no failure, since no code receives either. Every `start` stands in the block of a `tasks` statement, and the statement ends only when its block has ended and every task it started has ended, so, as with `together`, no task outlives the code that started it. `tasks at most 2 at once` says how many of its tasks may run at the same time: two tables. That number is the statement's **bound**.

`tasks` and `start` exist from edition `0.4`, and edition `0.5`, the edition of this chapter's packages, keeps them.

### Why some work gives nothing back

At the end of the day, the store writes a packing slip for each order, one file per order, and then checks which slips are on file. Writing a slip is an effect: it changes the world outside the program, and gives the program nothing back. The orders do not depend on each other, so their slips can be written at the same time.

`together for` runs one task per element, but it builds a list, so it must stand where a list is used. In this version of `pack`, the function that writes the slips and then reports which are on file, each task of a `together for` writes one slip, and the `together for` stands as a statement. It is refused:

```diff include="steps/17-packing-slips..steps/16-slips-together-for:src/slips.una" title="src/slips.una"
--- a/src/slips.una
+++ b/src/slips.una
@@ -51,7 +51,9 @@
 pack(orders: List[Order]) -> List[Text]
   uses @files: Files[read, write]
 =
-  write_slips(orders)
+  together for order in orders
+    write_slip(order)
+      if error use unit
   slip_states(orders)
 
 --- A disk that is full: every write fails, so no file is ever there to read.
```

```text include="steps/16-slips-together-for/expected/rendered.txt"
[U0101] Error: a `together for` must be the last line of its block or the value of a `const` or of an assignment
    ╭─[ src/slips.una:54:3 ]
    │
 54 │   together for order in orders
    │   ────┬───
    │       ╰───── a `together for` must be the last line of its block or the value of a `const` or of an assignment
    │
    │ Note: run `una explain U0101` for an explanation
────╯
```

The message is the one of [section 15.2](#s15-2): a `together for` stands last in its block, or as the value of a `const` or of an assignment. Naming the list with a `const` would make it check, but the list would hold one `unit` per order, which nothing reads. And it would give you no say in how many files are written at once: an executable starts the tasks of a `together for` a group at a time, of a size it chooses. A disk, a printer or a service often allows only a few requests at once. `tasks` and `start` say what you mean: one task per order, at most so many at once, wait for them all, and expect nothing back.

### How to write `tasks` and `start`

The step `packing-slips` writes the slips of three orders with a `tasks` statement, then reports which slips are on file. `Files` is the capability of the files a package's grant opens, here `src/`, read and written ([chapter 12](/learn/capabilities/)):

```una include="steps/17-packing-slips/ita.una" title="steps/17-packing-slips/ita.una"
ita slips
  version 0.1.0
  edition 0.5

run
  entry slips
  grants
    console
    files "src" read, write
```

:::steps
```una include="steps/17-packing-slips/src/slips.una" title="steps/17-packing-slips/src/slips.una" verified="check, run, test"
module slips

--- One line of an order: a SKU and how many units the customer wants.
kind OrderLine
  sku: Text
  quantity: Int

--- An order to pack: its number and its lines.
kind Order
  number: Int
  lines: List[OrderLine]

--- The packing slip of an order: its lines, then the units in all.
slip(order: Order) -> Text
=
  const items = order.lines.map(each: fn(line) -> "{line.sku} x{line.quantity}")
  const units = order.lines.fold(initial: 0, step: fn(sum, line) -> sum + line.quantity)
  "order {order.number}: {items}, {units} units"

--- The file that holds the packing slip of order `number`.
slip_file(number: Int) -> Text = "slip-{number}.txt"

--- Writes the packing slip of an order to a file of its own.
write_slip(order: Order) -> Unit
  uses @files: Files[write]
  fails FileError
=
  @files.write(slip_file(order.number), content: slip(order))
    if error pass

--- Writes the slip of every order, at most two at a time. A slip that cannot be written is
--- left out, and `slip_states` reports it missing.
write_slips(orders: List[Order]) -> Unit
  uses @files: Files[write]
=
  tasks at most 2 at once
    for order in orders
      start write_slip(order)
        if error use unit

--- Whether the slip of each order is on file, in the order of the orders.
slip_states(orders: List[Order]) -> List[Text]
  uses @files: Files[read]
=
  together for order in orders
    const found = attempt @files.read(slip_file(order.number))
    const state = if found.is_ok() then "written" else "missing"
    "slip of order {order.number}: {state}"

--- Writes the slips of a batch of orders, then reports which are on file.
pack(orders: List[Order]) -> List[Text]
  uses @files: Files[read, write]
=
  write_slips(orders)
  slip_states(orders)

--- A disk that is full: every write fails, so no file is ever there to read.
handler full_disk() for Files
  op read(path) = fail NotFound
  op write(path, content) = fail Io

pub main() -> Unit
  uses @console: Console[print]
  uses @files: Files[read, write]
=
  const lamps = Order(number: 1042,
    lines: [OrderLine(sku: "LAMP-01", quantity: 5), OrderLine(sku: "DESK-02", quantity: 2)]
  )
  const rugs = Order(number: 1043, lines: [OrderLine(sku: "RUG-07", quantity: 6)])
  const desk = Order(number: 1044, lines: [OrderLine(sku: "DESK-02", quantity: 1)])
  const report = pack([lamps, rugs, desk])
  for line in report
    @console.print(line)

test "a slip that cannot be written is reported missing"
  given @files = full_disk()
  do pack([Order(number: 1042, lines: []), Order(number: 1043, lines: [])])
  expect result == ["slip of order 1042: missing", "slip of order 1043: missing"]
  expect performed @files.write

test "an empty batch writes no slip"
  given @files = full_disk()
  do pack([])
  expect result == []
  expect not performed @files.write
```

1. **`tasks at most 2 at once`.** The keyword `tasks` opens the statement, and `at most 2 at once` gives its bound. The statement is a step of the body, like a `for` loop; it gives no value.
2. **`for order in orders`.** The block of the statement is an ordinary block. It runs in the task that runs `write_slips`, here a `for` loop over the orders.
3. **`start write_slip(order)`.** Each turn of the loop starts a task for one call of `write_slip`, and goes on to the next turn without waiting for it. At the third order, two tasks may still be running; the `start` then waits until one of them ends.
4. **`if error use unit`.** `write_slip` can fail with `FileError`, and a started task must not fail, so the clause stands under the `start`. A slip that cannot be written is left out.
5. **`slip_states(orders)`.** The line after the call of `write_slips` in `pack` runs only once every slip task has ended. `slip_states` asks for one answer per order, so it uses `together for`, and it reports a slip that was left out as missing.
:::

`una run .` prints:

```text include="steps/17-packing-slips/expected/output.txt"
slip of order 1042: written
slip of order 1043: written
slip of order 1044: written
```

None of these lines comes from a started task: the tasks print nothing. `slip_states` reads the files after the `tasks` statement has ended, in the order of the orders, so the lines are the same whichever task wrote its file first.

The two tests install `full_disk`, a handler of `Files` whose every write fails. In the first, both started tasks fail, the clause drops each failure, and the report says that both slips are missing; `expect performed @files.write` states that the tasks did try. In the second, an empty batch starts no task, so nothing is written. `una test .` prints:

```text include="steps/17-packing-slips/expected/commands/test.txt#L2-L5"
test slips "a slip that cannot be written is reported missing" ... ok
test slips "an empty batch writes no slip" ... ok

2 tests: 2 passed, 0 failed
```

### The forms of `tasks` and `start`

The module `stations` has one function for each form, and a `main` that runs each one and then reports which files are on file:

```una include="steps/18-tasks-forms/src/stations.una" title="steps/18-tasks-forms/src/stations.una" verified="check, run"
module stations

--- One line of an order: a SKU and how many units the customer wants.
kind OrderLine
  sku: Text
  quantity: Int

--- An order to pack: its number and its lines.
kind Order
  number: Int
  lines: List[OrderLine]

--- The file that holds the packing slip of order `number`.
slip_file(number: Int) -> Text = "slip-{number}.txt"

--- Writes the packing slip of an order to a file of its own.
write_slip(order: Order) -> Unit
  uses @files: Files[write]
  fails FileError
=
  const units = order.lines.fold(initial: 0, step: fn(sum, line) -> sum + line.quantity)
  @files.write(slip_file(order.number), content: "order {order.number}: {units} units")
    if error pass

--- No bound: the statement chooses how many tasks run at once.
write_all(orders: List[Order]) -> Unit
  uses @files: Files[write]
=
  tasks
    for order in orders
      start write_slip(order)
        if error use unit

--- A bound from a parameter: one task per packing station.
write_at_stations(orders: List[Order], stations: Int) -> Unit
  requires stations >= 1
  uses @files: Files[write]
=
  tasks at most stations at once
    for order in orders
      start write_slip(order)
        if error use unit

--- A `start` of its own beside a loop of them: the summary of the batch, and a slip per order.
write_with_summary(batch: Int, orders: List[Order]) -> Unit
  uses @files: Files[write]
=
  tasks at most 4 at once
    start @files.write("batch-{batch}.txt", content: "batch {batch}: {orders.len} orders")
      if error use unit
    for order in orders
      start write_slip(order)
        if error use unit

--- A `start` under an `if`: an order with no lines gets no slip.
write_packable(orders: List[Order]) -> Unit
  uses @files: Files[write]
=
  tasks
    for order in orders
      if not order.lines.is_empty
        start write_slip(order)
          if error use unit

--- Whether each file is there, in the order of the paths.
on_file(paths: List[Text]) -> List[Text]
  uses @files: Files[read]
=
  together for path in paths
    const found = attempt @files.read(path)
    if found.is_ok() then "{path} written" else "{path} missing"

pub main() -> Unit
  uses @console: Console[print]
  uses @files: Files[read, write]
=
  const lamp = [OrderLine(sku: "LAMP-01", quantity: 2)]
  write_all([Order(number: 2001, lines: lamp), Order(number: 2002, lines: lamp)])
  const unbounded = on_file(["slip-2001.txt", "slip-2002.txt"])
  @console.print("no bound: {unbounded}")
  write_at_stations([Order(number: 3001, lines: lamp), Order(number: 3002, lines: lamp),
      Order(number: 3003, lines: lamp)
    ], stations: 2)
  const at_stations = on_file(["slip-3001.txt", "slip-3002.txt", "slip-3003.txt"])
  @console.print("two stations: {at_stations}")
  write_with_summary(7, orders: [Order(number: 4001, lines: lamp)])
  const batch = on_file(["batch-7.txt", "slip-4001.txt"])
  @console.print("with a summary: {batch}")
  write_packable([Order(number: 5001, lines: lamp), Order(number: 5002, lines: [])])
  const packable = on_file(["slip-5001.txt", "slip-5002.txt"])
  @console.print("packable only: {packable}")
```

`una run .` prints:

```text include="steps/18-tasks-forms/expected/output.txt"
no bound: ["slip-2001.txt written", "slip-2002.txt written"]
two stations: ["slip-3001.txt written", "slip-3002.txt written", "slip-3003.txt written"]
with a summary: ["batch-7.txt written", "slip-4001.txt written"]
packable only: ["slip-5001.txt written", "slip-5002.txt missing"]
```

#### Without a bound

`write_all` writes `tasks` alone. The statement still has a bound: the larger of 64 and the run's memory limit in MiB, the value of `--max-memory`, and on Linux at most a limit that the system sets. Write a bound of your own when the work needs one.

#### A bound from a value

`write_at_stations` takes its bound from a parameter, one task per packing station. The bound is any `Int` expression, computed once, before the block runs, and it must be at least 1. The verifier proves that from `requires stations >= 1`, as it proves any condition of [chapter 5](/learn/contracts/).

#### Several `start` lines in one statement

`write_with_summary` starts a task of its own for the summary of the batch, then one per order in a loop. A `start` may stand before a call of your own function or of an operation, such as `@files.write`. All the tasks of one statement count against its one bound, here 4.

#### A `start` under an `if`

`write_packable` starts a task only for an order that has lines, so order 5002, which has none, gets no slip. A `start` may stand at any depth of `for`, `if` and `when` inside the block, and it belongs to the innermost `tasks` statement around it.

### How `tasks` behaves

#### The statement waits for every task

The line after a `tasks` statement runs only when its block has ended and every task it started has ended. That is why `slip_states` finds every slip on file, and why the report can be printed in order. An empty list starts no task, and the statement ends at once.

#### A `start` waits at the bound

When as many tasks of the statement run as its bound, a `start` first waits until one of them ends, then starts its task. The bound is computed once, before the block runs. It must be at least 1, and a bound that the verifier cannot prove to be at least 1 is U5001:

```diff include="steps/17-packing-slips..steps/19-zero-bound:src/slips.una" title="src/slips.una"
--- a/src/slips.una
+++ b/src/slips.una
@@ -33,7 +33,7 @@
 write_slips(orders: List[Order]) -> Unit
   uses @files: Files[write]
 =
-  tasks at most 2 at once
+  tasks at most 0 at once
     for order in orders
       start write_slip(order)
         if error use unit
```

```text include="steps/19-zero-bound/expected/rendered.txt"
[U5001] Error: refinement `0 >= 1` is refuted
    ╭─[ src/slips.una:36:17 ]
    │
 36 │   tasks at most 0 at once
    │                 ┬
    │                 ╰── refinement `0 >= 1` is refuted
    │
    │ Note 1: obligation ob-1c9ad71c00c9 (refinement) is refuted: 0 >= 1
    │
    │ Note 2: run `una explain U5001` for an explanation
────╯
```

The mark points at the bound, `0`. The message gives the condition every bound must meet, `0 >= 1`, with the bound in place, and says that it is **refuted**: the verifier found it false. A bound below 1 would let no task run. Write a bound of 1 or more, or take it from a parameter with a `requires`, as `write_at_stations` does; without the `requires`, a parameter could be 0, and the bound is U5001 too.

#### A started task must not fail (U3029)

No code receives what a started task gives, so a failure of one would be lost. Una refuses a started call that can fail:

```diff include="steps/17-packing-slips..steps/20-failing-start:src/slips.una" title="src/slips.una"
--- a/src/slips.una
+++ b/src/slips.una
@@ -36,7 +36,6 @@
   tasks at most 2 at once
     for order in orders
       start write_slip(order)
-        if error use unit
 
 --- Whether the slip of each order is on file, in the order of the orders.
 slip_states(orders: List[Order]) -> List[Text]
```

```text include="steps/20-failing-start/expected/rendered.txt"
[U3029] Error: `write_slip` can fail, and a started task must not fail, since no code receives its failure; handle it with `if error use`, or wrap the call in `attempt`
    ╭─[ src/slips.una:38:13 ]
    │
 38 │       start write_slip(order)
    │             ────────┬────────
    │                     ╰────────── `write_slip` can fail, and a started task must not fail, since no code receives its failure; handle it with `if error use`, or wrap the call in `attempt`
    │
    │ Note: run `una explain U3029` for an explanation
────╯
```

The mark points at the started call, `write_slip(order)`. The message says why it is refused, a failure that no code receives, and names the repair that fits at a `start`, `if error use`. `if error pass` and `if error fail` are U3029 too, since each passes a failure on to a caller that does not wait. Choose what the clause gives with care: it decides what happens to the work the task stood for. Here a slip is left out, and the report shows it missing.

#### A `start` stands in the block of a `tasks` statement (U2035)

A started task must have a statement that waits for it. Without the `tasks` line, the `start` is refused:

```diff include="steps/17-packing-slips..steps/21-start-outside:src/slips.una" title="src/slips.una"
--- a/src/slips.una
+++ b/src/slips.una
@@ -33,10 +33,9 @@
 write_slips(orders: List[Order]) -> Unit
   uses @files: Files[write]
 =
-  tasks at most 2 at once
-    for order in orders
-      start write_slip(order)
-        if error use unit
+  for order in orders
+    start write_slip(order)
+      if error use unit
 
 --- Whether the slip of each order is on file, in the order of the orders.
 slip_states(orders: List[Order]) -> List[Text]
```

```text include="steps/21-start-outside/expected/rendered.txt"
[U2035] Error: `start` stands outside the block of a `tasks` statement, which waits for the tasks it starts; start tasks from the block of a `tasks` statement
    ╭─[ src/slips.una:37:5 ]
    │
 37 │     start write_slip(order)
    │     ──┬──
    │       ╰──── `start` stands outside the block of a `tasks` statement, which waits for the tasks it starts; start tasks from the block of a `tasks` statement
    │
    │ Note: run `una explain U2035` for an explanation
────╯
```

The mark points at `start`. A `start` inside a task of `together` or `together for`, or inside a lambda, is U2035 too, since each can run when no `tasks` statement waits for it. So is a `with` clause on a `start`: a `with` covers its own statement, and the task runs on after it. Install the handler around the call of the function that holds the `tasks` statement instead, as `main` does with `@files`.

#### A started task shares nothing that changes

A started task follows the rules of a `together` task ([section 15.3](#s15-3)). It captures the values of the names it reads as they are when it starts, and it cannot assign a name declared outside it, or pass one as `edit` or `take` (U2023). The block itself is not a task: it runs in the task that runs the statement.

#### A block that fails cancels its tasks

When the block of a `tasks` statement fails, every task the statement started is canceled at its next call, operation or loop turn, as the tasks after a failing one are in a `together` block. An operation already in progress completes, and what it did stays done. The statement fails once they have all stopped.

#### The order of effects: under `una run` and in an executable

The checker verifies each started call on its own, as it does a branch of `together`, and the interpreter of `una run` and `una test` runs the started tasks one at a time, on one thread, in the order they were started: each runs until it waits, ends, or has passed 1024 check points while another task is ready. So under `una run`, the slips of this section are written in the order of the orders. In an executable that `una build` makes, started tasks run on several threads, and the order of the effects of different tasks can differ from run to run; each task's own effects keep their order. That is why this section shows no output that a started task makes: every line it shows is printed after the `tasks` statement has ended, from what is on file.

### `tasks` or `together for`

:::decide
**Which to use:**

| You want… | Use |
| --- | --- |
| One result per element, which the code needs next | `together for` ([section 15.2](#s15-2)) |
| One piece of work per element that only has effects, such as writing a file | `tasks` and `start` |
| At most so many pieces of work running at once | `tasks at most n at once` |
| A failure of one element to fail the whole step | `together for` with `if error pass`: a started task must not fail |
| A few different pieces of work, each with its own result | `together` ([section 15.1](#s15-1)) |
| Effects in a fixed order, such as the lines of a report | a `for` loop, or printing after the statement |
:::

### Check yourself: the second repair of U3029

The message of U3029 names two repairs: handle the failure with `if error use`, or wrap the call in `attempt`. This version tries the second one:

```diff include="steps/17-packing-slips..steps/22-start-attempt:src/slips.una" title="src/slips.una"
--- a/src/slips.una
+++ b/src/slips.una
@@ -35,8 +35,7 @@
 =
   tasks at most 2 at once
     for order in orders
-      start write_slip(order)
-        if error use unit
+      start attempt write_slip(order)
 
 --- Whether the slip of each order is on file, in the order of the orders.
 slip_states(orders: List[Order]) -> List[Text]
```

Does it check?

:::answer Show the answer
No:

```text include="steps/22-start-attempt/expected/rendered.txt"
[U2011] Error: this statement has type `Result[Unit, FileError]`, and only `Unit` values can be discarded; bind the value with `const`
    ╭─[ src/slips.una:38:13 ]
    │
 38 │       start attempt write_slip(order)
    │             ────────────┬────────────
    │                         ╰────────────── this statement has type `Result[Unit, FileError]`, and only `Unit` values can be discarded; bind the value with `const`
    │
    │ Note: run `una explain U2011` for an explanation
────╯
```

`attempt` turns the failure into a value, a `Result[Unit, FileError]` ([chapter 7](/learn/failure/#s7-4)), and a started task gives no value: its expression must have the type `Unit`. So the `attempt` fails the check of the type, U2011, as a `Result` left on a line of its own would. At a `start`, the repair that fits is `if error use`. `attempt` belongs inside the function you start, where the code can read its `Result`.
:::

## 15.5 Day-to-day: asking every warehouse at once

### What the program must do

A store keeps its stock in three warehouses, north, south and east. When an order comes in, the store needs to know, for each line, how many units of the SKU each warehouse holds, whether the three together hold enough, and whether the whole order can ship. The warehouses are services, and asking each one takes time, so the check should ask all three at once, and check all the lines of the order at once. When a warehouse does not answer, the check stops, and says which warehouse to try again.

The program is one module, `availability`. Its warehouses are handlers inside the program, so the whole check runs with no network, and its tests replace each warehouse with a fake.

### The kinds and the warehouses

```una include="day-to-day/src/availability.una#StockError..offline" title="day-to-day/src/availability.una" caption="the kinds, the capability and the handlers" verified="check"
--- Why a warehouse gave no count.
pub kind StockError = | Offline(site: Text)

--- How many units of a SKU an order line asks for: at least one, so a line can never ask for
--- none, or for a negative number that would always ship.
pub kind Quantity = Int where it >= 1

--- One line of an order: a SKU and how many units the customer wants.
pub kind OrderLine
  sku: Text
  quantity: Quantity

--- What each warehouse holds of one line's SKU.
pub kind Availability
  sku: Text
  wanted: Int
  north: Int
  south: Int
  east: Int

--- A warehouse's stock service: the units of a SKU on its shelves.
pub capability Warehouse
  op on_hand(sku: Text) -> Int
    fails StockError

--- A warehouse whose stock is held in a map: none of a SKU it does not stock.
pub handler shelves(stock: Map[Text, Int]) for Warehouse
  op on_hand(sku) = stock.get(key: sku).or_else(default: 0)

--- A warehouse that does not answer.
pub handler offline(site: Text) for Warehouse
  op on_hand(sku) = fail Offline(site)
```

`OrderLine` is what the customer asks for, in a `Quantity` of at least one unit, a refined kind ([section 5.3](/learn/contracts/#s5-3)): a line of 0 or -2 units, which would always ship, does not check. `Availability` is what the warehouses answer about one line: the SKU, the units wanted, and one field per warehouse. `Warehouse` is the stock service, with one operation that can fail with `StockError`. `shelves` answers from a map, as a real warehouse would answer from its stock list, and `offline` stands for a warehouse that does not answer, with the name of its site in the failure.

### One line: three warehouses at once

```una include="day-to-day/src/availability.una#availability" title="day-to-day/src/availability.una" caption="one line" verified="check"
--- What the three warehouses hold of a line's SKU, all three asked at the same time.
pub availability(line: OrderLine) -> Availability
  uses @north: Warehouse[on_hand]
  uses @south: Warehouse[on_hand]
  uses @east: Warehouse[on_hand]
  fails StockError
=
  together
    const north = @north.on_hand(line.sku)
      if error pass
    const south = @south.on_hand(line.sku)
      if error pass
    const east = @east.on_hand(line.sku)
      if error pass
  Availability(sku: line.sku, wanted: line.quantity, north: north, south: south, east: east)
```

`availability` holds three warehouse bindings, `@north`, `@south` and `@east`, and asks all three in one `together` block, a branch each. Each branch passes its failure on: a count that misses a warehouse would be wrong, so any warehouse that does not answer fails the line. The record is built on the first line after the block, when the three counts are in.

### An order: every line at once

```una include="day-to-day/src/availability.una#check_order" title="day-to-day/src/availability.una" caption="the order" verified="check"
--- Every line of an order, all the lines checked at the same time.
pub check_order(lines: List[OrderLine]) -> List[Availability]
  uses @north: Warehouse[on_hand]
  uses @south: Warehouse[on_hand]
  uses @east: Warehouse[on_hand]
  fails StockError
=
  together for line in lines
    availability(line)
      if error pass
```

`check_order` runs one task per line of the order, and each task runs `availability`, which starts three tasks of its own. An order of two lines makes six questions, which may all be in progress at once. The list comes back in the order of the lines, and if any line fails, the whole order fails with the failure of the first line, in order, that fails.

### The pure parts: what is held, and the report

```una include="day-to-day/src/availability.una#held..reason" title="day-to-day/src/availability.una" caption="the pure functions" verified="check"
--- The units of the line's SKU in the three warehouses together.
pub held(found: Availability) -> Int = found.north + found.south + found.east

--- Whether the three warehouses together hold enough units for the line.
pub can_ship(found: Availability) -> Bool = held(found) >= found.wanted

--- Whether every line of the order can ship.
pub ships_whole(found: List[Availability]) -> Bool = found.filter(keep: fn(line) -> not can_ship(line)).is_empty

--- One line of the report: the SKU, what each warehouse holds, and whether it ships.
pub report_line(found: Availability) -> Text
=
  const counts = "{found.north} + {found.south} + {found.east} = {held(found)}"
  const verdict = if can_ship(found) then "ships" else "short by {found.wanted - held(found)}"
  "{found.sku}: {found.wanted} wanted, {counts} on hand, {verdict}"

--- What a person reads when a warehouse did not answer.
pub reason(failure: StockError) -> Text
=
  when failure
    is Offline(site) -> "the {site} warehouse did not answer; check again later"
```

Everything else is pure: it uses no service and runs no task. `held` adds the three counts, `can_ship` compares them with what is wanted, and `ships_whole` keeps the lines that cannot ship and checks that there are none. `report_line` builds one line of the report, and `reason` turns a failure into a sentence. The concurrent part of the program stays small, in two functions, and everything it gives back is an ordinary value.

### Printing the report

```una include="day-to-day/src/availability.una#north_stock..main" title="day-to-day/src/availability.una" caption="the stock and the report" verified="check, run"
--- The stock of the north warehouse.
pub north_stock() -> Map[Text, Int] = empty_map().with(key: "LAMP-01",
  value: 4
).with(key: "DESK-02", value: 1)

--- The stock of the south warehouse.
pub south_stock() -> Map[Text, Int] = empty_map().with(key: "LAMP-01", value: 2).with(key: "RUG-07",
  value: 3
)

--- The stock of the east warehouse.
pub east_stock() -> Map[Text, Int] = empty_map().with(key: "DESK-02", value: 1).with(key: "RUG-07",
  value: 5
)

--- Prints the report of one order, or why it could not be checked.
pub print_report(order: Text, outcome: Result[List[Availability], StockError]) -> Unit
  uses @console: Console[print]
=
  @console.print("Order {order}")
  when outcome
    is Ok(found) ->
      for line in found
        @console.print("  {report_line(line)}")
      const whole = if ships_whole(found) then "the whole order ships" else "the order waits for stock"
      @console.print("  {whole}")
    is Err(failure) -> @console.print("  {reason(failure)}")

--- Checks two orders against the three warehouses, then the first again while one is offline.
pub main() -> Unit
  uses @console: Console[print]
=
  const lamps = [OrderLine(sku: "LAMP-01", quantity: 5), OrderLine(sku: "DESK-02", quantity: 2)]
  const rugs = [OrderLine(sku: "RUG-07", quantity: 6), OrderLine(sku: "LAMP-01", quantity: 9)]
  const first = attempt check_order(lamps) with @north = shelves(north_stock()), @south = shelves(south_stock()), @east = shelves(east_stock())
  print_report("1042", outcome: first)
  const second = attempt check_order(rugs) with @north = shelves(north_stock()), @south = shelves(south_stock()), @east = shelves(east_stock())
  print_report("1043", outcome: second)
  const retry = attempt check_order(lamps) with @north = shelves(north_stock()), @south = shelves(south_stock()), @east = offline("east")
  print_report("1042, again", outcome: retry)
```

The three `*_stock` functions give each warehouse's stock list. `print_report` takes the outcome of a check, a `Result` from `attempt` ([chapter 7](/learn/failure/#s7-4)), and prints either the lines or the reason. It prints after the check has ended, with a plain `for` loop, so the lines are always in order. `main` checks two orders with all three warehouses, then the first order again with the east warehouse offline. Each check installs the three handlers for its one call, with `with`.

### Running it

In the `day-to-day` directory:

```sh
una check .
una run .
```

`una run .` prints:

```text include="day-to-day/expected/output.txt"
Order 1042
  LAMP-01: 5 wanted, 4 + 2 + 0 = 6 on hand, ships
  DESK-02: 2 wanted, 1 + 0 + 1 = 2 on hand, ships
  the whole order ships
Order 1043
  RUG-07: 6 wanted, 0 + 3 + 5 = 8 on hand, ships
  LAMP-01: 9 wanted, 4 + 2 + 0 = 6 on hand, short by 3
  the order waits for stock
Order 1042, again
  the east warehouse did not answer; check again later
```

Order 1042 ships whole. Order 1043 holds a line that is short: 9 lamps wanted, 6 on hand. The third check fails at the east warehouse, so it prints the reason and no lines.

### The whole program

```una include="day-to-day/src/availability.una" title="day-to-day/src/availability.una" caption="the whole program" verified="check, run, test"
module availability

-- Checks an order against the stock of three warehouses, asking all of them at once.

--- Why a warehouse gave no count.
pub kind StockError = | Offline(site: Text)

--- How many units of a SKU an order line asks for: at least one, so a line can never ask for
--- none, or for a negative number that would always ship.
pub kind Quantity = Int where it >= 1

--- One line of an order: a SKU and how many units the customer wants.
pub kind OrderLine
  sku: Text
  quantity: Quantity

--- What each warehouse holds of one line's SKU.
pub kind Availability
  sku: Text
  wanted: Int
  north: Int
  south: Int
  east: Int

--- A warehouse's stock service: the units of a SKU on its shelves.
pub capability Warehouse
  op on_hand(sku: Text) -> Int
    fails StockError

--- A warehouse whose stock is held in a map: none of a SKU it does not stock.
pub handler shelves(stock: Map[Text, Int]) for Warehouse
  op on_hand(sku) = stock.get(key: sku).or_else(default: 0)

--- A warehouse that does not answer.
pub handler offline(site: Text) for Warehouse
  op on_hand(sku) = fail Offline(site)

--- What the three warehouses hold of a line's SKU, all three asked at the same time.
pub availability(line: OrderLine) -> Availability
  uses @north: Warehouse[on_hand]
  uses @south: Warehouse[on_hand]
  uses @east: Warehouse[on_hand]
  fails StockError
=
  together
    const north = @north.on_hand(line.sku)
      if error pass
    const south = @south.on_hand(line.sku)
      if error pass
    const east = @east.on_hand(line.sku)
      if error pass
  Availability(sku: line.sku, wanted: line.quantity, north: north, south: south, east: east)

--- Every line of an order, all the lines checked at the same time.
pub check_order(lines: List[OrderLine]) -> List[Availability]
  uses @north: Warehouse[on_hand]
  uses @south: Warehouse[on_hand]
  uses @east: Warehouse[on_hand]
  fails StockError
=
  together for line in lines
    availability(line)
      if error pass

--- The units of the line's SKU in the three warehouses together.
pub held(found: Availability) -> Int = found.north + found.south + found.east

--- Whether the three warehouses together hold enough units for the line.
pub can_ship(found: Availability) -> Bool = held(found) >= found.wanted

--- Whether every line of the order can ship.
pub ships_whole(found: List[Availability]) -> Bool = found.filter(keep: fn(line) -> not can_ship(line)).is_empty

--- One line of the report: the SKU, what each warehouse holds, and whether it ships.
pub report_line(found: Availability) -> Text
=
  const counts = "{found.north} + {found.south} + {found.east} = {held(found)}"
  const verdict = if can_ship(found) then "ships" else "short by {found.wanted - held(found)}"
  "{found.sku}: {found.wanted} wanted, {counts} on hand, {verdict}"

--- What a person reads when a warehouse did not answer.
pub reason(failure: StockError) -> Text
=
  when failure
    is Offline(site) -> "the {site} warehouse did not answer; check again later"

--- The stock of the north warehouse.
pub north_stock() -> Map[Text, Int] = empty_map().with(key: "LAMP-01",
  value: 4
).with(key: "DESK-02", value: 1)

--- The stock of the south warehouse.
pub south_stock() -> Map[Text, Int] = empty_map().with(key: "LAMP-01", value: 2).with(key: "RUG-07",
  value: 3
)

--- The stock of the east warehouse.
pub east_stock() -> Map[Text, Int] = empty_map().with(key: "DESK-02", value: 1).with(key: "RUG-07",
  value: 5
)

--- Prints the report of one order, or why it could not be checked.
pub print_report(order: Text, outcome: Result[List[Availability], StockError]) -> Unit
  uses @console: Console[print]
=
  @console.print("Order {order}")
  when outcome
    is Ok(found) ->
      for line in found
        @console.print("  {report_line(line)}")
      const whole = if ships_whole(found) then "the whole order ships" else "the order waits for stock"
      @console.print("  {whole}")
    is Err(failure) -> @console.print("  {reason(failure)}")

--- Checks two orders against the three warehouses, then the first again while one is offline.
pub main() -> Unit
  uses @console: Console[print]
=
  const lamps = [OrderLine(sku: "LAMP-01", quantity: 5), OrderLine(sku: "DESK-02", quantity: 2)]
  const rugs = [OrderLine(sku: "RUG-07", quantity: 6), OrderLine(sku: "LAMP-01", quantity: 9)]
  const first = attempt check_order(lamps) with @north = shelves(north_stock()), @south = shelves(south_stock()), @east = shelves(east_stock())
  print_report("1042", outcome: first)
  const second = attempt check_order(rugs) with @north = shelves(north_stock()), @south = shelves(south_stock()), @east = shelves(east_stock())
  print_report("1043", outcome: second)
  const retry = attempt check_order(lamps) with @north = shelves(north_stock()), @south = shelves(south_stock()), @east = offline("east")
  print_report("1042, again", outcome: retry)

test "each warehouse's count goes into its own field"
  given @north = shelves(north_stock())
  given @south = shelves(south_stock())
  given @east = shelves(east_stock())
  do availability(OrderLine(sku: "LAMP-01", quantity: 5))
  expect result == Availability(sku: "LAMP-01", wanted: 5, north: 4, south: 2, east: 0)

test "the lines come back in the order of the order"
  given @north = shelves(north_stock())
  given @south = shelves(south_stock())
  given @east = shelves(east_stock())
  do check_order([OrderLine(sku: "RUG-07", quantity: 1), OrderLine(sku: "DESK-02", quantity: 1)])
  expect result.len == 2
  expect result.first() == Some(Availability(sku: "RUG-07", wanted: 1, north: 0, south: 3, east: 5))

test "an empty order asks no warehouse"
  given @north = shelves(north_stock())
  given @south = shelves(south_stock())
  given @east = shelves(east_stock())
  do check_order([])
  expect result == []
  expect not performed @north.on_hand

test "a warehouse that does not answer fails the line"
  given @north = shelves(north_stock())
  given @south = shelves(south_stock())
  given @east = offline("east")
  do availability(OrderLine(sku: "LAMP-01", quantity: 5))
  expect fails Offline

test "the warehouses before the one that fails are still asked"
  given @north = shelves(north_stock())
  given @south = offline("south")
  given @east = shelves(east_stock())
  do availability(OrderLine(sku: "LAMP-01", quantity: 5))
  expect fails Offline
  expect performed @north.on_hand

test "one line that cannot be checked fails the whole order"
  given @north = shelves(north_stock())
  given @south = offline("south")
  given @east = shelves(east_stock())
  do check_order([OrderLine(sku: "LAMP-01", quantity: 5), OrderLine(sku: "DESK-02", quantity: 2)])
  expect fails Offline

test "a line short of stock says by how much"
  do report_line(Availability(sku: "LAMP-01", wanted: 9, north: 4, south: 2, east: 0))
  expect result == "LAMP-01: 9 wanted, 4 + 2 + 0 = 6 on hand, short by 3"

test "an order ships whole only when every line can ship"
  do ships_whole([Availability(sku: "LAMP-01", wanted: 5, north: 4, south: 2, east: 0),
      Availability(sku: "RUG-07", wanted: 9, north: 0, south: 3, east: 5)
    ])
  expect not result

test "an empty order ships whole"
  do ships_whole([])
  expect result

test "the reason names the warehouse"
  do reason(Offline("east"))
  expect result == "the east warehouse did not answer; check again later"
```

## 15.6 Testing it

### Fakes for each warehouse

The tests install each warehouse with a `given` line, as [chapter 14](/learn/testing/#s14-3) shows: `shelves` with a stock list for a warehouse that answers, and `offline` for one that does not. The handlers are part of the program, so the tests need no network and give the same answer on every run. Every test of a function that asks the warehouses gives all three bindings a `given` line.

### The counts, and the order of the results

```una include="day-to-day/src/availability.una#L128-L149" title="day-to-day/src/availability.una" caption="the happy paths"
test "each warehouse's count goes into its own field"
  given @north = shelves(north_stock())
  given @south = shelves(south_stock())
  given @east = shelves(east_stock())
  do availability(OrderLine(sku: "LAMP-01", quantity: 5))
  expect result == Availability(sku: "LAMP-01", wanted: 5, north: 4, south: 2, east: 0)

test "the lines come back in the order of the order"
  given @north = shelves(north_stock())
  given @south = shelves(south_stock())
  given @east = shelves(east_stock())
  do check_order([OrderLine(sku: "RUG-07", quantity: 1), OrderLine(sku: "DESK-02", quantity: 1)])
  expect result.len == 2
  expect result.first() == Some(Availability(sku: "RUG-07", wanted: 1, north: 0, south: 3, east: 5))

test "an empty order asks no warehouse"
  given @north = shelves(north_stock())
  given @south = shelves(south_stock())
  given @east = shelves(east_stock())
  do check_order([])
  expect result == []
  expect not performed @north.on_hand
```

The first test checks that each warehouse's count lands in its own field. The second checks the guarantee of `together for`: the lines come back in the order of the order, whatever order their tasks finish in. The third checks the edge: an empty order starts no task, so no warehouse is asked, which `expect not performed` states.

### The failure paths

```una include="day-to-day/src/availability.una#L151-L171" title="day-to-day/src/availability.una" caption="the failure paths"
test "a warehouse that does not answer fails the line"
  given @north = shelves(north_stock())
  given @south = shelves(south_stock())
  given @east = offline("east")
  do availability(OrderLine(sku: "LAMP-01", quantity: 5))
  expect fails Offline

test "the warehouses before the one that fails are still asked"
  given @north = shelves(north_stock())
  given @south = offline("south")
  given @east = shelves(east_stock())
  do availability(OrderLine(sku: "LAMP-01", quantity: 5))
  expect fails Offline
  expect performed @north.on_hand

test "one line that cannot be checked fails the whole order"
  given @north = shelves(north_stock())
  given @south = offline("south")
  given @east = shelves(east_stock())
  do check_order([OrderLine(sku: "LAMP-01", quantity: 5), OrderLine(sku: "DESK-02", quantity: 2)])
  expect fails Offline
```

One warehouse offline fails the line, and one line that fails fails the whole order. The second test states the rule of the first failure from the other side: the south warehouse fails, and the north one, the branch before it, was still asked.

### What not to test: what timing decides

No test states whether the east warehouse was asked when the south one failed. Under `una test`, the east branch never starts, since the tasks run one after another. But the language does not promise that: in an executable, the east branch, which comes after the failing one, may have asked its warehouse before it was canceled. A test that states it would test the interpreter's schedule, not the guarantee. Test what the guarantee fixes: the result, the failure, and the effects of the tasks before a failing one.

### The pure functions

The last four tests check `report_line`, `ships_whole` and `reason` with plain values, without fakes. An empty order ships whole, since none of its lines is short.

### Running the tests

```text include="day-to-day/expected/commands/test.txt#L2-L13"
test availability "each warehouse's count goes into its own field" ... ok
test availability "the lines come back in the order of the order" ... ok
test availability "an empty order asks no warehouse" ... ok
test availability "a warehouse that does not answer fails the line" ... ok
test availability "the warehouses before the one that fails are still asked" ... ok
test availability "one line that cannot be checked fails the whole order" ... ok
test availability "a line short of stock says by how much" ... ok
test availability "an order ships whole only when every line can ship" ... ok
test availability "an empty order ships whole" ... ok
test availability "the reason names the warehouse" ... ok

10 tests: 10 passed, 0 failed
```

## 15.7 Common mistakes

Each mistake is a small change to `day-to-day/src/availability.una`, followed by what `una check .` reports. None of these diagnostics carries an edit that `una fix` can apply: each repair depends on what you meant.

### Counting in a shared name inside `together for` (U2023)

:::mistake
Count the lines checked in an outer `var` name:

```diff include="day-to-day..mistakes/1:src/availability.una" context="1"
--- a/src/availability.una
+++ b/src/availability.una
@@ -60,5 +60,8 @@
 =
-  together for line in lines
+  var asked = 0
+  const found = together for line in lines
+    asked = asked + 1
     availability(line)
       if error pass
+  found
 
```

```text include="mistakes/1/expected/rendered.txt"
[U2023] Error: `asked` is declared outside this `together` task, which captures its value and cannot change it, so it cannot be assigned here; return the new value from the task instead
    ╭─[ src/availability.una:63:5 ]
    │
 63 │     asked = asked + 1
    │     ──┬──
    │       ╰──── `asked` is declared outside this `together` task, which captures its value and cannot change it, so it cannot be assigned here; return the new value from the task instead
    │
    │ Note: run `una explain U2023` for an explanation
────╯
```

*Why:* each task captures the names around it as they were when the block started, and runs at the same time as the others. An assignment to an outer name would be two clerks writing on one whiteboard: a race, which Una refuses. The marks point at the name being assigned.

*Fix:* return what each task computes, and combine the results after the block. Here the count is `found.len`. See [U2023](/docs/errors/U2023/).
:::

### Building the result inside the block (U2024, U1001)

:::mistake
Indent the line that builds the record, so that it stands under `together`:

```diff include="day-to-day..mistakes/2:src/availability.una" context="1"
--- a/src/availability.una
+++ b/src/availability.una
@@ -51,3 +51,3 @@
       if error pass
-  Availability(sku: line.sku, wanted: line.quantity, north: north, south: south, east: east)
+    Availability(sku: line.sku, wanted: line.quantity, north: north, south: south, east: east)
 
```

```text include="mistakes/2/expected/rendered.txt#L1-L13"
[U2024] Error: the body of `together` holds only `const` or `var` statements, one per branch; call a function from a branch's `const` for more steps
    ╭─[ src/availability.una:45:3 ]
    │
 45 │   together
    │   ────┬───
    │       ╰───── the body of `together` holds only `const` or `var` statements, one per branch; call a function from a branch's `const` for more steps
    │
 52 │     Availability(sku: line.sku, wanted: line.quantity, north: north, south: south, east: east)
    │     ─────────────────────────────────────────────┬────────────────────────────────────────────
    │                                                  ╰────────────────────────────────────────────── not a `const` or `var` statement
    │
    │ Note: run `una explain U2024` for an explanation
────╯
```

*Why:* every line under `together` belongs to the block, and the block holds only `const` and `var` lines, one per task. The marks point at `together` and at the line that is not a `const` or `var` statement. Three more diagnostics follow, U1001 at `north`, `south` and `east`: the names that the block's tasks bind exist only after the block, so a line inside it cannot read them.

*Fix:* write the line that uses the branches' names after the block, at the indentation of `together`. See [U2024](/docs/errors/U2024/).
:::

### Naming a `together` block with `const` (U0101)

:::mistake
Give the block a name, as if it were a value:

```diff include="day-to-day..mistakes/3:src/availability.una" context="1"
--- a/src/availability.una
+++ b/src/availability.una
@@ -44,3 +44,3 @@
 =
-  together
+  const counts = together
     const north = @north.on_hand(line.sku)
```

```text include="mistakes/3/expected/rendered.txt"
[U0101] Error: `together` with branches is a statement; write `together for` to build a list
    ╭─[ src/availability.una:45:18 ]
    │
 45 │   const counts = together
    │                  ────┬───
    │                      ╰───── `together` with branches is a statement; write `together for` to build a list
    │
    │ Note: run `una explain U0101` for an explanation
────╯
```

*Why:* `together` with branches is a statement. Its results are the names of its branches, `north`, `south` and `east`, so there is no single value for `counts` to hold. The message also names the form that does give a value, `together for`, for a list of results.

*Fix:* remove `const counts =`, and use the names of the branches after the block. See [U0101](/docs/errors/U0101/).
:::

### A branch without its clause (U3007)

:::mistake
Leave out the clause of the east branch:

```diff include="day-to-day..mistakes/4:src/availability.una" context="1"
--- a/src/availability.una
+++ b/src/availability.una
@@ -50,3 +50,2 @@
     const east = @east.on_hand(line.sku)
-      if error pass
   Availability(sku: line.sku, wanted: line.quantity, north: north, south: south, east: east)
```

```text include="mistakes/4/expected/rendered.txt"
[U3007] Error: `@east.on_hand` can fail with `StockError`; handle the failure with an `if error` clause, or wrap the call in `attempt`
    ╭─[ src/availability.una:50:18 ]
    │
 50 │     const east = @east.on_hand(line.sku)
    │                  ───────────┬───────────
    │                             ╰───────────── `@east.on_hand` can fail with `StockError`; handle the failure with an `if error` clause, or wrap the call in `attempt`
    │
    │ Note: run `una explain U3007` for an explanation
────╯
```

*Why:* a branch is a `const` line, and handles its failures as that `const` would outside the block. `@east.on_hand` can fail, so its line needs a clause, as every call that can fail does ([chapter 7](/learn/failure/#s7-3)). The other two branches still have theirs; each branch is checked on its own.

*Fix:* put the clause back under the branch, `if error pass`, or choose another, such as `if error use 0` for a count that may miss a warehouse. See [U3007](/docs/errors/U3007/).
:::

### Printing with `together for` (U0101)

:::mistake
Print the lines of the report with `together for`, to print them all at once:

```diff include="day-to-day..mistakes/5:src/availability.una" context="1"
--- a/src/availability.una
+++ b/src/availability.una
@@ -108,3 +108,3 @@
     is Ok(found) ->
-      for line in found
+      together for line in found
         @console.print("  {report_line(line)}")
```

```text include="mistakes/5/expected/rendered.txt"
[U0101] Error: a `together for` must be the last line of its block or the value of a `const` or of an assignment
     ╭─[ src/availability.una:109:7 ]
     │
 109 │       together for line in found
     │       ────┬───
     │           ╰───── a `together for` must be the last line of its block or the value of a `const` or of an assignment
     │
     │ Note: run `una explain U0101` for an explanation
─────╯
```

*Why:* `together for` builds a list, so it must stand where its value is used: named by a `const` or a `var`, assigned to a `var` name, or as the last line of its block. Here it is neither, since the summary line follows it. Even where it is allowed, printing from tasks would print the lines in an order that timing decides.

*Fix:* keep the plain `for` loop. Printing after the check, in order, is what a report wants. See [U0101](/docs/errors/U0101/).
:::

### Writing `await` (U0103)

:::mistake
Wait for the warehouse with `await`, as some other languages do:

```diff include="day-to-day..mistakes/6:src/availability.una" context="1"
--- a/src/availability.una
+++ b/src/availability.una
@@ -45,3 +45,3 @@
   together
-    const north = @north.on_hand(line.sku)
+    const north = await @north.on_hand(line.sku)
       if error pass
```

```text include="mistakes/6/expected/rendered.txt"
[U0103] Error: `await` is not supported; use `tasks` and `start`, or `together`
    ╭─[ src/availability.una:46:19 ]
    │
 46 │     const north = await @north.on_hand(line.sku)
    │                   ──┬──
    │                     ╰──── `await` is not supported; use `tasks` and `start`, or `together`
    │
    │ Note: run `una explain U0103` for an explanation
────╯
```

*Why:* in Una, every call already waits for its answer, and work that should wait at the same time goes in a `together` block. `await` and `async` are reserved words that Una does not use, so the check reports them and names the constructs to use: `together`, and `tasks` and `start`, which [section 15.4](#s15-4) teaches.

*Fix:* remove `await`. The branch already runs at the same time as its siblings. See [U0103](/docs/errors/U0103/).
:::

## 15.8 Exercises

The exercises come with the chapter's download, `15-concurrency.tar.gz`. Each one starts from `exercises/N/start`: the day-to-day program with the exercise's test added, and a stub of the function to write, a header with a placeholder body. `una test .` fails there until the exercise is done. Check your work with `una check .` and `una test .`.

### Exercise 1: the shortfall of each line

::::exercise
Write `shortfalls(lines)`, which gives back how many units each line of an order is short, in the order of the lines, with `together for`: 0 for a line the three warehouses can fill, and otherwise the units missing. The start package has the stub and its test:

```una include="exercises/1/start/src/availability.una#shortfalls" title="exercises/1/start/src/availability.una"
--- How many units each line of an order is short, in the order of the lines: 0 for a line the
--- warehouses can fill. Every line is checked at the same time.
pub shortfalls(lines: List[OrderLine]) -> List[Int]
  uses @north: Warehouse[on_hand]
  uses @south: Warehouse[on_hand]
  uses @east: Warehouse[on_hand]
  fails StockError
=
  []
```

```una include="exercises/1/start/src/availability.una#L201-L206" title="exercises/1/start/src/availability.una"
test "each line's shortfall comes in the order of the lines"
  given @north = shelves(north_stock())
  given @south = shelves(south_stock())
  given @east = shelves(east_stock())
  do shortfalls([OrderLine(sku: "RUG-07", quantity: 6), OrderLine(sku: "LAMP-01", quantity: 9)])
  expect result == [0, 3]
```

:::hint
*Hint:* the body is a `together for` over `lines`. Each task asks `availability` for its line, passes a failure on, and ends with the shortfall, using `can_ship` and `held`.
:::

On the start package, `una test .` reports:

```text include="exercises/1/start/expected/commands/test.txt#L12-L16"
test availability "each line's shortfall comes in the order of the lines" ... FAILED
  src/availability.una:206: expect result == [0, 3]
  it is false, with `result` = `[]`

11 tests: 10 passed, 1 failed
```

:::answer Answer (*check, run, test*; `exercises/1/answer`).
One task per line, each asking the three warehouses for its SKU:

```diff include="exercises/1/start..exercises/1/answer:src/availability.una" context="1" title="src/availability.una"
--- a/src/availability.una
+++ b/src/availability.una
@@ -78,3 +78,6 @@
 =
-  []
+  together for line in lines
+    const found = availability(line)
+      if error pass
+    if can_ship(found) then 0 else found.wanted - held(found)
 
```

`RUG-07` has 8 units for 6 wanted, so it is short by none; `LAMP-01` has 6 for 9, so it is short by 3. Each task waits on three warehouses, so this is work worth running at the same time: every line of the order, and every warehouse of each line, may be asked at once. `lines.map` would ask them one line after another. A warehouse that does not answer fails its task, and so the whole call, as in `check_order`.
:::
::::

### Exercise 2: what each warehouse answered, a silent one included

::::exercise
A clerk wants to see what each warehouse answered for a line's SKU, even when one of them does not answer. A count of 0 for a silent warehouse would be false: the shelves may be full. Write `partial(line)`, which asks the three warehouses at the same time and gives back an `Answers`, a record that keeps each warehouse's `Result`: its count, or its failure. The start package has the kind, the stub, and a test in which the south warehouse is offline:

```una include="exercises/2/start/src/availability.una#Answers" title="exercises/2/start/src/availability.una"
--- What each warehouse answered for one line's SKU: its count, or why it gave none.
pub kind Answers
  sku: Text
  north: Result[Int, StockError]
  south: Result[Int, StockError]
  east: Result[Int, StockError]
```

```una include="exercises/2/start/src/availability.una#partial" title="exercises/2/start/src/availability.una"
--- What each warehouse answered for a line's SKU, all three asked at the same time. A warehouse
--- that does not answer is recorded with its failure, never as a count.
pub partial(line: OrderLine) -> Answers
  uses @north: Warehouse[on_hand]
  uses @south: Warehouse[on_hand]
  uses @east: Warehouse[on_hand]
=
  Answers(sku: line.sku, north: Ok(0), south: Ok(0), east: Ok(0))
```

```una include="exercises/2/start/src/availability.una#L207-L212" title="exercises/2/start/src/availability.una"
test "a warehouse that does not answer is recorded with its failure"
  given @north = shelves(north_stock())
  given @south = offline("south")
  given @east = shelves(east_stock())
  do partial(OrderLine(sku: "DESK-02", quantity: 2))
  expect result == Answers(sku: "DESK-02", north: Ok(1), south: Err(Offline("south")), east: Ok(1))
```

:::hint
*Hint:* start from the `together` block of `availability`. Wrap each branch's call in `attempt` ([chapter 7](/learn/failure/#s7-4)) in place of its clause, and build the record on the line after the block.
:::

On the start package, `una test .` reports:

```text include="exercises/2/start/expected/commands/test.txt#L12-L16"
test availability "a warehouse that does not answer is recorded with its failure" ... FAILED
  src/availability.una:212: expect result == Answers(sku: "DESK-02", north: Ok(1), south: Err(Offline("south")), east: Ok(1))
  it is false, with `result` = `Answers(sku: "DESK-02", north: Ok(0), south: Ok(0), east: Ok(0))`

11 tests: 10 passed, 1 failed
```

:::answer Answer (*check, run, test*; `exercises/2/answer`).
A `together` block whose branches each keep their outcome with `attempt`, then the record:

```diff include="exercises/2/start..exercises/2/answer:src/availability.una" context="1" title="src/availability.una"
--- a/src/availability.una
+++ b/src/availability.una
@@ -78,3 +78,7 @@
 =
-  Answers(sku: line.sku, north: Ok(0), south: Ok(0), east: Ok(0))
+  together
+    const north = attempt @north.on_hand(line.sku)
+    const south = attempt @south.on_hand(line.sku)
+    const east = attempt @east.on_hand(line.sku)
+  Answers(sku: line.sku, north: north, south: south, east: east)
 
```

`DESK-02` has 1 unit in the north warehouse and 1 in the east one. The south one does not answer, so its branch holds `Err(Offline("south"))`, and its field says so. `attempt` takes the place of a clause in a branch as it does on any `const` line, so no branch fails, the block never fails, and `partial` needs no `fails` in its header. Unlike `estimate` of [section 15.1](#s15-1), which counts a silent warehouse as none, `partial` never turns a failure into a number: the clerk sees which warehouse to call.
:::
::::

### Exercise 3: every order of the day at once

::::exercise
At the end of the day, the store checks every open order at once. Write `check_day(orders)`, which gives back, for each order, whether it ships whole, in the order of the orders. Every order is checked at the same time, and a warehouse that does not answer fails the whole day. The start package has the stub and its test:

```una include="exercises/3/start/src/availability.una#check_day" title="exercises/3/start/src/availability.una"
--- For each order of the day, whether it ships whole: every order checked at the same time.
pub check_day(orders: List[List[OrderLine]]) -> List[Bool]
  uses @north: Warehouse[on_hand]
  uses @south: Warehouse[on_hand]
  uses @east: Warehouse[on_hand]
  fails StockError
=
  []
```

```una include="exercises/3/start/src/availability.una#L200-L205" title="exercises/3/start/src/availability.una"
test "each order of the day gets its own answer, in order"
  given @north = shelves(north_stock())
  given @south = shelves(south_stock())
  given @east = shelves(east_stock())
  do check_day([[OrderLine(sku: "LAMP-01", quantity: 5)], [OrderLine(sku: "LAMP-01", quantity: 9)]])
  expect result == [true, false]
```

:::hint
*Hint:* a `together for` over the orders, whose body checks one order with `check_order` and then calls `ships_whole`. `check_order` can fail, so its line needs a `const` and a clause.
:::

Check your answer with `una test .`.

:::answer Answer (*check, run, test*; `exercises/3/answer`).
One task per order, and inside it, `check_order`'s own tasks:

```diff include="exercises/3/start..exercises/3/answer:src/availability.una" context="1" title="src/availability.una"
--- a/src/availability.una
+++ b/src/availability.una
@@ -71,3 +71,6 @@
 =
-  []
+  together for order in orders
+    const found = check_order(order)
+      if error pass
+    ships_whole(found)
 
```

The first order wants 5 lamps, and the warehouses hold 6: it ships. The second wants 9: it waits. Each task runs `check_order`, which runs a task per line, and each line asks three warehouses: tasks three levels deep, and the result is still the list a run one after another would give.
:::
::::

## 15.9 Recap and reference

### With your agent

:::agents
The loop for this chapter: `una --json check .`, then `una test .`. No diagnostic of this chapter carries an edit: all ten codes come with `fixable` 0, so `una fix .` changes nothing, and the agent writes every change.

A rule to paste into the agent's instructions: *a `together` block or a `together for` gives the result of running its tasks one after another, in order, stopping at the first failure; a task reads outer names and never assigns them; never add a `uses` line without asking.*

Not for the agent to decide alone:

- How a branch handles a failure, U3007 in [A branch without its clause](#a-branch-without-its-clause-u3007). A clause that passes the failure on stops the block at the first failure; a default records a silent warehouse as holding none, which changes the report.
- A `uses` line added so that a branch can ask another service, as in [Three branches or more](#three-branches-or-more): the function, and every caller, then hold it.
- The clause under a `start` (U3029, [A started task must not fail](#a-started-task-must-not-fail-u3029)): `if error use` leaves the task's work undone.

What you review: the clause of each branch, and the header of each function that runs tasks; `una report .` lists what each function may do. The diagnostic, as the agent reads it:

```json include="mistakes/4/expected/commands/json.txt#L2"
{"schema":"una.diagnostics/1","diagnostics":[{"schema":"una.diagnostic/1","code":"U3007","severity":"error","domain":"authority","message":"`@east.on_hand` can fail with `StockError`; handle the failure with an `if error` clause, or wrap the call in `attempt`","primary":{"file":"src/availability.una","start":{"line":50,"col":18},"end":{"line":50,"col":41}},"related":[],"repairs":[],"explain":"una explain U3007"}],"fixable":0}
```
:::

### Recap

:::recap
- `together` with two or more `const` or `var` branches runs them as tasks, and binds their names after the block, in order.
- A branch sees the names bound before the block, never its siblings, and keeps its own clause.
- `together for x in xs` runs one task per element and gives their values in list order.
- `together` is a statement; `together for` is a value: after `const` or `var`, in an assignment, or last in a block.
- A task never assigns an outer name (U2023): return a value, and combine the list after the block.
- The first failure in order wins; later tasks are canceled, earlier ones run on.
- Effects are recorded in task order, but printed lines may appear in any order: print after the block.
- A `tasks` statement waits for every task it starts; a started call is `Unit` and must not fail.
:::

### Reference

:::reference
- Guide: [Tasks and time](/docs/guides/tasks-and-time/)
- Construct pages: [`together`](/docs/language/control-flow/together/), [`for`](/docs/language/control-flow/for/), [`var` and `edit` parameters](/docs/language/control-flow/let-edit/), [`if error`](/docs/language/errors/if-error/), [`uses`](/docs/language/capabilities/uses/), [`test`](/docs/language/examples/test/)
- Commands: [`una run`](/docs/cli/run/), [`una test`](/docs/cli/test/), [`una build`](/docs/cli/build/)
- Standard library: [`Files` and the prelude](/docs/std/)
- Diagnostics: [U0101](/docs/errors/U0101/), [U0103](/docs/errors/U0103/), [U1001](/docs/errors/U1001/), [U2011](/docs/errors/U2011/), [U2023](/docs/errors/U2023/), [U2024](/docs/errors/U2024/), [U2035](/docs/errors/U2035/), [U3007](/docs/errors/U3007/), [U3029](/docs/errors/U3029/), [U5001](/docs/errors/U5001/)
- Specification: [structured concurrency](/docs/spec/19-structured-concurrency/), [tasks and time](/docs/spec/27-tasks-and-time/), [dynamic semantics](/docs/spec/11-dynamic-semantics/), [the native backend](/docs/spec/16-native-backend/), [capabilities and effects](/docs/spec/05-capabilities-and-effects/), [errors](/docs/spec/06-errors/)
:::
