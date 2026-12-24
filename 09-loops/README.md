---
learn: "9"
title: Repeating: for
editions: ["0.5"]
codes: [U0101, U0103, U1002, U2001, U2019, U2028, U2034, U2040, U3027, U5001, U5002]
time: 70
builds: A weekly restock plan that follows each product's stock week by week and says when to order
prerequisites: ["2", "3", "4", "5", "6", "7", "8"]
template: 2
nav: ["for over ranges and texts", "var", "What a loop keeps", "Loops with no fixed end", "Day-to-day: restock plan", "Testing it", "Common mistakes", "Exercises", "Recap and reference"]
---

# 9 Repeating: for

Until now, a step that runs four times was written four times, or put in a function that calls itself. A plan for four weeks had four lines, and a plan for five weeks needed a fifth. Real work repeats: the same check for every week of a plan, every character of a SKU, every aisle of a store. This chapter teaches the `for` loop, which runs the same steps once for each number of a range or each character of a text, and `var`, the name that a loop changes from one turn to the next. It then shows what the verifier knows about a loop, loops with no fixed end, and a restock plan.

## What you'll build

:::build
A restock plan for the next four weeks. For each product, it follows the stock week by week: what is left after the week's sales, and the order the store places when the stock falls below its reorder point. It ends each product with the units ordered and the weeks the shelf started too low. The program prints:

```text include="day-to-day/expected/output.txt"
Restock plan, 4 weeks
LAMP-01, LAMP
  week 1: 9 left
  week 2: 4 left, order 10
  week 3: 9 left
  week 4: 4 left, order 10
  20 units ordered, 0 weeks short
RUG-07, RUG
  week 1: 1 left, order 4
  week 2: 3 left
  week 3: 1 left, order 4
  week 4: 3 left
  8 units ordered, 0 weeks short
DESK-02, DESK
  week 1: 0 left, order 2
  week 2: 0 left, order 2
  week 3: 0 left, order 2
  week 4: 0 left, order 2
  8 units ordered, 4 weeks short
```

You will learn to:

- repeat steps with `for` over a range or a text's characters, and leave early with `stop` and `skip`;
- choose between `..`, which includes the end of a range, and `..<`, which leaves it out;
- keep a total, a count or a growing text in an editable name, `var`;
- give an editable name a refined type, so that the verifier keeps its fact through the loop;
- end a loop on a condition with `for until`, or run it until stopped with `for ever`.
:::

## Why it works this way

In many languages, a loop is where a program goes wrong most quietly. A loop that counts from 0 to 10 when it meant 0 to 9 reads one item past the end. A loop that repeats "while the stock is above zero" never ends when its body forgets to lower the stock, and the program hangs. A name that any line may change makes a reader trace every line to know what it holds.

Una keeps the loop small and visible. A `for` loop walks a range of numbers, or a list such as the characters of a text, and what it walks is fixed before the first turn: a reader sees from its first line how far the loop can go. The range says in its own syntax whether its end is included. A name changes only when it is declared `var`, so a name declared `const` still holds the value it was given. And the verifier checks a loop's body once, for every turn at the same time: what it keeps from one turn to the next is what the types of the changing names say, and nothing else.

> [!KEY]
> In Una, a `for` loop over a range or a list walks values that are fixed before it starts, and only a name declared `var` changes from turn to turn.

## 9.1 `for` over ranges and texts

### What a loop is

A **loop** runs the same steps several times, once for each value of a group. Think of a store clerk who counts stock aisle by aisle. The instruction is not "count aisle 1, then count aisle 2, then count aisle 3". It is "for each aisle from 1 to 3, count its shelves": one instruction, the same steps, and the aisle changes at each step. The instruction stays the same for a store of three aisles or of thirty.

A few words name the parts of a loop, and the rest of this chapter uses them:

- The **body** is the indented block of lines under the loop's first line: the steps to repeat.
- A **turn** is one run of the body, for one value. A loop over the aisles 1 to 3 takes three turns. (Other books call a turn an *iteration*.)
- The **loop variable** is the name the body uses for the value of the current turn. You choose it, and each turn gives it the next value.
- What the loop **walks** is the group it takes the values from: a **range** of whole numbers, such as 1 to 3, or the characters of a text.

### Why programs repeat work

Here is a plan for four weeks, without a loop:

```una include="steps/01-no-loop/src/plan.una" title="src/plan.una" verified="check, run"
module plan

--- Prints a restock plan of four weeks, one line for each week, written out by hand.
pub main() -> Unit
  uses @console: Console[print]
=
  @console.print("week 1: count the lamp shelf")
  @console.print("week 2: count the lamp shelf")
  @console.print("week 3: count the lamp shelf")
  @console.print("week 4: count the lamp shelf")
```

Each example of this chapter is a package of its own, made as [chapter 2](/learn/numbers/#each-step-is-a-package) explains, and the chapter's download, `09-loops.tar.gz`, holds them all. This one works, and `una run .` prints:

```text include="steps/01-no-loop/expected/output.txt"
week 1: count the lamp shelf
week 2: count the lamp shelf
week 3: count the lamp shelf
week 4: count the lamp shelf
```

But the program is fragile in three ways:

1. **It fits one size.** It plans exactly four weeks. A plan of six weeks needs two more lines, and a plan whose length comes from a parameter cannot be written this way at all: the number of lines is fixed when you write the code, not when it runs.
2. **It repeats itself.** The text of the line is written four times. To change it, you change four places, and a missed one prints two different lines in one plan.
3. **It grows with the work.** A plan of a year would be fifty-two lines that differ in one number.

A function that calls itself, as [section 6.1](/learn/functions/#s6-1) showed with `marked_down`, can repeat a step a number of times that comes from a parameter. A loop says the same thing more directly: do these steps for each week from 1 to `weeks`.

### How to write a `for` loop

Here is the plan with a loop:

:::steps
```una include="steps/02-for/src/plan.una#print_weeks" title="src/plan.una"
--- Prints the line of each week of the plan, from week 1 to week `weeks`.
pub print_weeks(weeks: Int) -> Unit
  uses @console: Console[print]
=
  for week in 1..weeks
    @console.print("week {week}: count the lamp shelf")
```

1. **`for`.** The keyword that starts a loop.
2. **`week`.** The loop variable. You choose the name; a good name says what one value is.
3. **`in 1..weeks`.** What the loop walks: here the range of whole numbers from 1 to `weeks`, both included.
4. **`@console.print("week {week}: count the lamp shelf")`.** The body, indented two spaces under the `for` line. It runs once for each number of the range, with `week` holding that number.
:::

`main` calls `print_weeks(4)`, and `una run .` prints the same four lines as the plan written by hand:

```text include="steps/02-for/expected/output.txt"
week 1: count the lamp shelf
week 2: count the lamp shelf
week 3: count the lamp shelf
week 4: count the lamp shelf
```

Follow it turn by turn. The range `1..4` holds the numbers 1, 2, 3 and 4. The first turn gives `week` the value 1, and the body prints `week 1: …`. The second turn gives it 2, and so on. After the turn for 4 there is no number left, the loop ends, and so does `print_weeks`. The text of the line is written once, and `print_weeks(6)` plans six weeks with no change to the function.

### What a loop can walk

What comes after `in` decides which values the loop visits. Each form below is a function of one package, `steps/03-range-forms`, whose `main` calls them with a few pairs of ends.

#### An inclusive range: `..`

`first..last` is the range from `first` to `last`, **both included**:

```una include="steps/03-range-forms/src/aisles.una#through" title="steps/03-range-forms/src/aisles.una"
--- Prints the aisles from `first` to `last`, `last` included: an inclusive range.
pub through(first: Int, last: Int) -> Unit
  uses @console: Console[print]
=
  @console.print("{first}..{last}:")
  for aisle in first..last
    @console.print("  aisle {aisle}")
```

`through(1, last: 3)` prints:

```text include="steps/03-range-forms/expected/output.txt#L1-L4"
1..3:
  aisle 1
  aisle 2
  aisle 3
```

#### An exclusive range: `..<`

`first..<last` is the range from `first` up to `last`, **with `last` left out**. Read `..<` as "up to, but less than":

```una include="steps/03-range-forms/src/aisles.una#before" title="steps/03-range-forms/src/aisles.una"
--- Prints the aisles from `first` up to `last`, `last` left out: an exclusive range.
pub before(first: Int, last: Int) -> Unit
  uses @console: Console[print]
=
  @console.print("{first}..<{last}:")
  for aisle in first..<last
    @console.print("  aisle {aisle}")
```

`before(1, last: 3)` prints:

```text include="steps/03-range-forms/expected/output.txt#L5-L7"
1..<3:
  aisle 1
  aisle 2
```

The exclusive form fits a count of things numbered from 0: `0..<count` takes exactly `count` turns, for the numbers 0 to `count - 1`.

#### Ends that are computed

The ends of a range may be any expressions that give whole numbers, such as a parameter plus 1. Both ends have one type, here `Int`:

```una include="steps/03-range-forms/src/aisles.una#next_two" title="steps/03-range-forms/src/aisles.una"
--- Prints the two aisles after `aisle`: the ends of a range may be computed.
pub next_two(aisle: Int) -> Unit
  uses @console: Console[print]
=
  @console.print("after aisle {aisle}:")
  for next in aisle + 1..aisle + 2
    @console.print("  aisle {next}")
```

`next_two(4)` prints:

```text include="steps/03-range-forms/expected/output.txt#L16-L18"
after aisle 4:
  aisle 5
  aisle 6
```

A range may also start below zero, for numbers that can be negative. `around` numbers the weeks from this one, so last week is -1:

```una include="steps/03-range-forms/src/aisles.una#around" title="steps/03-range-forms/src/aisles.una"
--- Prints the weeks around this one, each numbered from it: -1 is last week, 0 this week and 1
--- next week. A range may start below zero.
pub around(weeks: Int) -> Unit
  uses @console: Console[print]
=
  @console.print("{-weeks}..{weeks}:")
  for offset in -weeks..weeks
    @console.print("  week {offset}")
```

`around(1)` prints:

```text include="steps/03-range-forms/expected/output.txt#L12-L15"
-1..1:
  week -1
  week 0
  week 1
```

#### A range of a fixed-width type

The ends may be of a fixed-width type, such as `U8` ([section 2.3](/learn/numbers/#s2-3)). A literal end then takes the type of the other end, so in `first..255` the `255` is a `U8` too:

```una include="steps/03-range-forms/src/aisles.una#last_codes" title="steps/03-range-forms/src/aisles.una"
--- Prints the last two label codes of a roll, which fit in one byte: a range of `U8`.
pub last_codes() -> Unit
  uses @console: Console[print]
=
  const first: U8 = 254
  @console.print("codes from {first}:")
  for code in first..255
    @console.print("  code {code}")
```

```text include="steps/03-range-forms/expected/output.txt#L19-L21"
codes from 254:
  code 254
  code 255
```

An inclusive range stops at its end without computing the number after it, so a range up to 255, the largest `U8`, does not overflow.

#### The characters of a text: `chars`

`sku.chars()` gives the characters of a text, in order, each one a text of one character. A loop walks them one by one:

```una include="steps/04-texts/src/skus.una#print_characters" title="steps/04-texts/src/skus.una"
--- Prints each character of a SKU, between brackets.
pub print_characters(sku: Text) -> Unit
  uses @console: Console[print]
=
  for character in sku.chars()
    @console.print("[{character}]")
```

`print_characters("Café-2")` prints:

```text include="steps/04-texts/expected/output.txt#L1-L6"
[C]
[a]
[f]
[é]
[-]
[2]
```

`é` is one character, as `.len` counts it ([section 3.1](/learn/text-and-conditions/#s3-1)), and so is the dash. What `chars` gives back is a **list** of texts, a sequence of values; lists are the subject of [chapter 10](/learn/collections/#s10-1), which also shows a loop over any list. Here you need only what the loop does with it: one turn per character.

#### The parts of a text: `split`

`sku.split(on: "-")` cuts a text at each dash and gives the parts between them, also as a list of texts ([section 3.2](/learn/text-and-conditions/#s3-2) lists it):

```una include="steps/04-texts/src/skus.una#print_parts" title="steps/04-texts/src/skus.una"
--- Prints each part of a SKU, the texts between its dashes.
pub print_parts(sku: Text) -> Unit
  uses @console: Console[print]
=
  for part in sku.split(on: "-")
    @console.print("part: {part}")
```

`print_parts("LAMP-01-BR")` prints:

```text include="steps/04-texts/expected/output.txt#L7-L9"
part: LAMP
part: 01
part: BR
```

#### The positions of a text

A text's characters sit at positions numbered from 0, so `0..<sku.len` walks the positions of a text, from the first to the last:

```una include="steps/04-texts/src/skus.una#print_positions" title="steps/04-texts/src/skus.una"
--- Prints each position of a SKU, from 0 up to its length.
pub print_positions(sku: Text) -> Unit
  uses @console: Console[print]
=
  for position in 0..<sku.len
    @console.print("position {position} of {sku.len}")
```

`print_positions("RUG")` prints:

```text include="steps/04-texts/expected/output.txt#L10-L12"
position 0 of 3
position 1 of 3
position 2 of 3
```

A text of 3 characters has the positions 0, 1 and 2. With `..` in place of `..<`, the loop would also visit 3, a position past the end. [What the body knows](#what-the-body-knows) shows how the verifier catches that when the body cuts the text at the position.

### What a loop body can hold

The body of a loop is a block like the body of a function: it may hold a `const`, an `if`, a `when`, and another loop. The step for this part plans a store's week. `day_kind` turns the number of a day into its kind with literal arms ([section 8.2](/learn/choices/#s8-2)):

```una include="steps/05-bodies/src/week.una#Day..day_kind" title="steps/05-bodies/src/week.una" caption="the days"
--- The kind of a day of the week, for the store's hours.
kind Day = Weekday | Saturday | Sunday

--- The kind of day `day` is, counting Monday as day 1.
pub day_kind(day: Int) -> Day
=
  when day
    is 6 -> Saturday
    is 7 -> Sunday
    else -> Weekday
```

#### A `when` in the body

A `when` inside the body chooses, at each turn, by the variant of a sum kind ([section 4.3](/learn/kinds/#s4-3)):

```una include="steps/05-bodies/src/week.una#print_hours" title="steps/05-bodies/src/week.una"
--- Prints the hours of each day: a `when` inside a loop.
pub print_hours() -> Unit
  uses @console: Console[print]
=
  for day in 1..7
    when day_kind(day)
      is Weekday -> @console.print("day {day}: 9:00 to 18:00")
      is Saturday -> @console.print("day {day}: 10:00 to 16:00")
      is Sunday -> @console.print("day {day}: closed")
```

```text include="steps/05-bodies/expected/output.txt#L1-L7"
day 1: 9:00 to 18:00
day 2: 9:00 to 18:00
day 3: 9:00 to 18:00
day 4: 9:00 to 18:00
day 5: 9:00 to 18:00
day 6: 10:00 to 16:00
day 7: closed
```

#### An `if` in the body

An `if` without `else` inside the body runs its own lines only on the turns where its condition holds ([section 8.1](/learn/choices/#s8-1)):

```una include="steps/05-bodies/src/week.una#print_deliveries" title="steps/05-bodies/src/week.una"
--- Prints the days a delivery comes, Tuesday and Thursday: an `if` inside a loop.
pub print_deliveries() -> Unit
  uses @console: Console[print]
=
  for day in 1..7
    if day == 2 or day == 4
      @console.print("day {day}: delivery")
```

```text include="steps/05-bodies/expected/output.txt#L8-L9"
day 2: delivery
day 4: delivery
```

Seven turns run, and two of them print. This is how a loop skips a value: the steps that should not run for it go under an `if`.

#### A `const` in the body

A `const` inside the body names a value for one turn. Each turn computes it afresh, from that turn's `week`:

```una include="steps/05-bodies/src/week.una#print_sale" title="steps/05-bodies/src/week.una"
--- Prints the price of a lamp in each of three weeks of a sale: a `const` inside a loop.
pub print_sale(cents: Int) -> Unit
  uses @console: Console[print]
=
  for week in 1..3
    const off = week * 10
    const price = cents - cents * off / 100
    @console.print("week {week}: {off}% off, {price} cents")
```

`print_sale(2_000)` prints:

```text include="steps/05-bodies/expected/output.txt#L10-L12"
week 1: 10% off, 1800 cents
week 2: 20% off, 1600 cents
week 3: 30% off, 1400 cents
```

#### A loop inside a loop

A body may hold another loop. The inner loop runs all its turns during each turn of the outer one, so 2 aisles of 3 shelves give 6 turns of the inner body:

```una include="steps/05-bodies/src/week.una#print_shelf_codes" title="steps/05-bodies/src/week.una"
--- Prints the code of every shelf of the first aisles: a loop inside a loop.
pub print_shelf_codes(aisles: Int, shelves: Int) -> Unit
  uses @console: Console[print]
=
  for aisle in 1..aisles
    for shelf in 1..shelves
      @console.print("A{aisle}-S{shelf}")
```

`print_shelf_codes(2, shelves: 3)` prints:

```text include="steps/05-bodies/expected/output.txt#L13-L18"
A1-S1
A1-S2
A1-S3
A2-S1
A2-S2
A2-S3
```

All the shelves of aisle 1 come first, then all the shelves of aisle 2: the outer loop moves on only when the inner one has finished.

### How a loop behaves

#### Order, and how many turns

- A loop over a range visits its numbers in increasing order, each one once.
- A loop over the characters or the parts of a text visits them in the text's order.
- The range, or the list, is computed once, before the first turn. So the loop never takes more turns than it held when the loop started. [Section 9.2](#s9-2) shows that changing a name inside the body does not change it.

#### An empty range runs no turn

A range from a number to itself visits that number once with `..`, and nothing with `..<`. A range whose start is above its end visits nothing: Una never counts down. The calls `through(2, last: 2)`, `before(2, last: 2)` and `through(3, last: 1)` each print their heading, and only the first prints an aisle under it:

```text include="steps/03-range-forms/expected/output.txt#L8-L11"
2..2:
  aisle 2
2..<2:
3..1:
```

The same holds for a text: the empty text, `""`, has no characters, and a loop over `"".chars()` runs its body zero times.

#### A text is walked through `chars`, not by itself

A loop walks a range or a list, and a text is neither. Write `for character in sku` in `print_characters`, and `una check .` reports:

```text include="steps/06-text-itself/expected/rendered.txt"
[U2001] Error: expected `List[_]`, found `Text`
   ╭─[ src/skus.una:7:20 ]
   │
 7 │   for character in sku
   │                    ─┬─
   │                     ╰─── expected `List[_]`, found `Text`
   │
   │ Note: run `una explain U2001` for an explanation
───╯
```

The checker expected a list, `List[_]`, after `in`, and found a `Text`. Write `sku.chars()`, which gives the list of its characters.

#### A body has at least one line

The body is the indented block under the `for` line, and it cannot be empty. Leave the line of `print_weeks` unindented, and the loop has no body:

```text include="steps/07-empty-body/expected/rendered.txt#L1"
[U0101] Error: unexpected `@console`, expected an indented block
```

The line after `for` must be indented two spaces deeper than the `for` line.

#### No `break` and no `continue`

Una has no `break`, which other languages use to leave a loop early, and no `continue`, which skips the rest of a turn. Edition `0.5` has a statement for each job: `stop` ends the loop, and `skip` ends the turn. [Section 9.4](#s9-4) teaches them. Until then, every loop of this chapter runs every turn of its range, and skips a value by putting the steps under an `if`, as `print_deliveries` does.

#### A loop is a step, not a value

A `for` loop gives no value of its own: it is a **statement**, a step of a block that does something instead of giving a value. What a loop computes either goes out through its steps, as the printing loops of this section do, or stays in names that its body changes, which [section 9.2](#s9-2) introduces. A function whose result is `Unit` may end with a loop, as `print_weeks` does.

A loop's turns are not calls of a function, so a long loop does not count toward the limit on how many calls may wait at once, which [section 16.4](/learn/memory/#s16-4) explains.

### Una has no `while`

Many languages have a second kind of loop, `while`, which repeats its body for as long as a condition holds. Its end depends on the body changing something that the condition reads. When the body forgets to, the loop never ends, and the program hangs.

Una has no `while`. Write one anyway, in a `main` that counts how long the stock lasts:

```diff include="steps/08-weeks-of-stock..steps/09-while:src/stock.una" context="1" title="src/stock.una"
--- a/src/stock.una
+++ b/src/stock.una
@@ -14,3 +14,4 @@
 =
-  @console.print("100 units, 20 sold in the first week: {weeks_of_stock(100, sales: 20)} weeks")
-  @console.print("15 units, 20 sold in the first week: {weeks_of_stock(15, sales: 20)} weeks")
+  const stock = 100
+  while stock >= 20
+    @console.print("one more week")
```

`una check .` reports:

```text include="steps/09-while/expected/rendered.txt"
[U0103] Error: `while` is not a keyword in Una; use `for` or recursion
    ╭─[ src/stock.una:16:3 ]
    │
 16 │   while stock >= 20
    │   ──┬──
    │     ╰──── `while` is not a keyword in Una; use `for` or recursion
    │
    │ Note: run `una explain U0103` for an explanation
────╯
```

The message names the two ways Una repeats work: `for`, and **recursion**, a function that calls itself ([section 6.1](/learn/functions/#s6-1)). This `while` is the bug of the first paragraph, too: its body never lowers `stock`, so the condition never turns false. Here the sales grow by a tenth each week, rounded down to whole units, so each week's sales depend on the week before, and no single division gives the number of weeks the stock lasts. That number is the number of turns itself, so a range, which is fixed before the first turn, cannot say where to stop. Recursion can:

```una include="steps/08-weeks-of-stock/src/stock.una#weeks_of_stock" title="steps/08-weeks-of-stock/src/stock.una"
--- How many whole weeks `stock` units last when `sales` units sell in the first week, and each
--- week after sells a tenth more, rounded down: a function that calls itself, with less stock
--- and more sales each time.
pub weeks_of_stock(stock: Int, sales: Int) -> Int
  requires sales >= 1
=
  if stock < sales then 0 else 1 + weeks_of_stock(stock - sales, sales: sales + sales / 10)
```

```text include="steps/08-weeks-of-stock/expected/output.txt"
100 units, 20 sold in the first week: 4 weeks
15 units, 20 sold in the first week: 0 weeks
```

With 100 units and 20 sold in the first week, the function answers 1 + the weeks of 80 units at 22 a week, then 58 units at 24, then 34 units at 26, then 8 units at 28, which is 0: 4 weeks. The verifier proves that each call keeps `requires sales >= 1` ([section 5.1](/learn/contracts/#s5-1)). It does not prove that the calls end: una does not check that a recursion ends. The argument is this text's: each call lowers the stock by at least 1, and the calls stop once the stock is below the sales. Two limits apply. Below 10 units a week, a tenth rounds down to 0, so the sales stop growing and the count is a plain division again. And a recursion that goes too deep stops at run time with U6003, at the maximum call depth of 10000 ([section 16.4](/learn/memory/#s16-4)). When you know an upper limit, such as "at most 52 weeks", a range up to that limit with an `if` in the body is the other choice.

Edition `0.5` also has loops that end on a condition, rather than after a number of turns fixed before they start: `for until`, which runs until a condition holds and names a measure that proves it ends, and `for ever`, which runs until it is stopped. [Section 9.4](#s9-4) teaches both, with `stop` and `skip`.

### Choosing a range, the characters or recursion

:::decide
**Which to use:**

| You want to… | Use |
| --- | --- |
| Repeat steps a number of times, counting from 1 | `for n in 1..count` |
| Visit the positions of something numbered from 0 | `for position in 0..<count` |
| Visit each character of a text | `for character in text.chars()` |
| Visit the parts of a text between separators | `for part in text.split(on: separator)` |
| Run some steps only for some turns | an `if` without `else` in the body |
| Repeat until something happens, with no limit known in advance | `for until` with a measure ([section 9.4](#s9-4)), or recursion with a case that stops it |
| Visit each element of a list | `for` over the list ([section 10.1](/learn/collections/#s10-1)) |
:::

### Check yourself: loops

This program prints the shelves to count this morning:

```una include="steps/10-check-ranges/src/shelves.una" title="src/shelves.una"
module shelves

--- Prints the shelves to count this morning.
pub main() -> Unit
  uses @console: Console[print]
=
  for aisle in 1..2
    for shelf in 2..<4
      @console.print("{aisle}-{shelf}")
  for aisle in 5..4
    @console.print("aisle {aisle}")
  @console.print("done")
```

What does `una run .` print?

:::answer Show the answer
```text include="steps/10-check-ranges/expected/output.txt"
1-2
1-3
2-2
2-3
done
```

The outer loop takes two turns, for aisles 1 and 2. In each, the inner range `2..<4` gives the shelves 2 and 3, since `..<` leaves 4 out. The second loop's range, `5..4`, starts above its end, so it runs no turn, and the program goes on to `done`.
:::

## 9.2 Names that change: `var`

### What an editable name is

A name made with `const` keeps its value for good ([section 2.1](/learn/numbers/#s2-1)): like a price printed on a tag, it says the same thing every time you read it. Some values must change as a program runs. Think of the display of a till: it shows a total, and each scanned item changes what it shows. The display is one thing, with one name, whose value moves.

An **editable name** is such a name. You declare it with `var`, as section 2.1 showed in one line, and an **assignment**, a line of the form `name = value`, gives it a new value. Every later line that reads the name sees the new value.

### Why some names must change

Without editable names, a running total needs a new name for each step:

```una include="steps/11-names-per-scan/src/till.una" title="src/till.una" verified="check, run"
module till

--- Prints the total of a till after each of three scans, with a new name for each total.
pub main() -> Unit
  uses @console: Console[print]
=
  const lamp = 1_990
  const rug = 4_500
  const after_one = lamp
  const after_two = after_one + lamp
  const after_three = after_two + rug
  @console.print("after one item: {after_one} cents")
  @console.print("after two items: {after_two} cents")
  @console.print("after three items: {after_three} cents")
```

```text include="steps/11-names-per-scan/expected/output.txt"
after one item: 1990 cents
after two items: 3980 cents
after three items: 8480 cents
```

It works for three scans, written out one by one. In a loop it cannot work at all: the body is written once, so it cannot make a new name for each turn. A loop must carry its total from one turn to the next in the same name. A forecast of demand shows it: in the first week customers buy `first_week` units, and each week after, a tenth more. Each turn adds the week's sales to the total, then computes next week's sales, so the loop carries two names. Try it with `const`:

```una include="steps/12-plain-const-loop/src/demand.una#demand" title="src/demand.una"
--- The units customers are expected to buy over `weeks` weeks: `first_week` units in the first
--- week, and a tenth more each week after it, rounded down.
pub demand(weeks: Int, first_week: Int) -> Int
=
  const total = 0
  const sales = first_week
  for week in 1..weeks
    total = total + sales
    sales = sales + sales / 10
  total
```

`una check .` reports:

```text include="steps/12-plain-const-loop/expected/rendered.txt"
[U2019] Error: `total` is not editable; declare it `var total`, or the parameter `edit total`
    ╭─[ src/demand.una:10:5 ]
    │
 10 │     total = total + sales
    │     ──┬──
    │       ╰──── `total` is not editable; declare it `var total`, or the parameter `edit total`
    │
    │ Note: run `una explain U2019` for an explanation
────╯
[U2019] Error: `sales` is not editable; declare it `var sales`, or the parameter `edit sales`
    ╭─[ src/demand.una:11:5 ]
    │
 11 │     sales = sales + sales / 10
    │     ──┬──
    │       ╰──── `sales` is not editable; declare it `var sales`, or the parameter `edit sales`
    │
    │ Note: run `una explain U2019` for an explanation
────╯
```

There is one error for each assignment, and the marks point at the name on its left: `total`, then `sales`. A name declared with `const` is not editable, and each message names the declaration to write instead: `var total`, `var sales`. (The message also names an `edit` parameter, a parameter that a function may change for its caller, which [section 16.2](/learn/memory/#s16-2) covers.)

### How to write `var` and an assignment

A till adds up the items a cashier scans:

:::steps
```una include="steps/13-till/src/till.una" title="src/till.una" verified="check, run"
module till

--- Prints the running total of a till as three items are scanned.
pub main() -> Unit
  uses @console: Console[print]
=
  const lamp = 1_990
  var total = 0
  var items = 0
  total = total + lamp
  items = items + 1
  total = total + lamp
  items = items + 1
  @console.print("{items} items, {total} cents")
  total = total + 4_500
  items = items + 1
  @console.print("{items} items, {total} cents")
  var receipt: Text = "LAMP-01"
  receipt = "{receipt}, LAMP-01, RUG-07"
  @console.print(receipt)
```

1. **`const lamp = 1_990`.** A constant name. Its type, `Int`, comes from its value, and its value never changes.
2. **`var total = 0`.** An editable name. Its first value is 0, and its type is the type of that value, `Int`.
3. **`total = total + lamp`.** An assignment: the name on the left, `=`, and the new value on the right. The right side is worked out first, from the old value of `total`, and then `total` holds the result. An assignment is a statement, on a line of its own.
4. **`var receipt: Text = "LAMP-01"`.** A type written after the name, with `:`, as for a `const`. It is optional here, but it tells a reader what the name will hold.
5. **`receipt = "{receipt}, LAMP-01, RUG-07"`.** A text built from the old value: the way to add to the end of a text.
:::

`una run .` prints:

```text include="steps/13-till/expected/output.txt"
2 items, 3980 cents
3 items, 8480 cents
LAMP-01, LAMP-01, RUG-07
```

Read `=` in an assignment as "becomes", not as "is equal to": `total = total + lamp` says "the total becomes the old total plus the lamp". The comparison "is equal to" is `==` ([section 3.3](/learn/text-and-conditions/#s3-3)).

An assignment may also change one field of an editable record ([section 4.1](/learn/kinds/#s4-1)): `longer.total = longer.total + longer.next_week` gives the record a new `total` and keeps its other fields. [A record that changes](#a-record-that-changes) shows it in a loop.

### Accumulators: what a loop carries from turn to turn

An editable name that a loop builds up turn by turn is an **accumulator**. It is declared before the loop, with the value it should have when the loop takes no turn, and each turn updates it. After the loop, it holds the result. The step for this part has one function per kind of accumulator:

#### A sum

```una include="steps/14-accumulators/src/counts.una#demand" title="steps/14-accumulators/src/counts.una"
--- The units customers are expected to buy over `weeks` weeks: `first_week` units in the first
--- week, and a tenth more each week after it, rounded down. A sum, whose next term the loop
--- also carries.
pub demand(weeks: Int, first_week: Int) -> Int
=
  var total = 0
  var sales = first_week
  for week in 1..weeks
    total = total + sales
    sales = sales + sales / 10
  total
```

```text include="steps/14-accumulators/expected/output.txt#L1-L2"
demand over 4 weeks: 92
demand over 0 weeks: 0
```

Before the loop, `total` is 0 and `sales` is 20. Each turn adds the week's sales to `total`, then raises `sales` by a tenth, rounded down: `total` goes 20, 42, 66, 92 as `sales` goes 22, 24, 26, 28. The last line of the function, `total`, gives the last value back. The order of the two lines matters: the week's sales are added before they grow. With 0 weeks, the range `1..0` is empty, no turn runs, and `total` keeps its first value, 0: the right answer, with no special case.

#### A count

```una include="steps/14-accumulators/src/counts.una#dashes_in" title="steps/14-accumulators/src/counts.una"
--- How many dashes a SKU holds: a count.
pub dashes_in(sku: Text) -> Int
=
  var count = 0
  for character in sku.chars()
    if character == "-"
      count = count + 1
  count
```

```text include="steps/14-accumulators/expected/output.txt#L3"
dashes in LAMP-01-BR: 2
```

The count goes up only on the turns where the `if` holds: the two dashes of `LAMP-01-BR`.

#### A text that grows

```una include="steps/14-accumulators/src/counts.una#spaced" title="steps/14-accumulators/src/counts.una"
--- A SKU with a space after each character, for a sign that is read from afar: a text that
--- grows.
pub spaced(sku: Text) -> Text
=
  var sign = ""
  for character in sku.chars()
    sign = "{sign}{character} "
  sign.trim
```

```text include="steps/14-accumulators/expected/output.txt#L4"
sign: [R U G - 0 7]
```

Each turn adds one character and a space to the end of `sign`. The last turn leaves a space at the end, which `trim` removes before the function gives the text back.

#### A flag

```una include="steps/14-accumulators/src/counts.una#has_digit" title="steps/14-accumulators/src/counts.una"
--- Whether a SKU holds a digit: a flag that a turn may set.
pub has_digit(sku: Text) -> Bool
=
  var found = false
  for character in sku.chars()
    if character.is_digits()
      found = true
  found
```

```text include="steps/14-accumulators/expected/output.txt#L5"
a digit in RUG-07: true, in GIFTCARD: false
```

A **flag** is a `Bool` that starts `false` and that a turn sets to `true` when it sees what it looks for. `is_digits`, from the prelude, is `true` when every character of a text is a digit from 0 to 9. Once the flag is `true`, the later turns leave it so. The loop still visits every character, since every turn runs.

#### A record that changes

```una include="steps/14-accumulators/src/counts.una#Forecast" title="steps/14-accumulators/src/counts.una"
--- A sales forecast so far: the units expected in its next week, and the total of the weeks
--- it covers.
kind Forecast
  next_week: Int
  total: Int
```

```una include="steps/14-accumulators/src/counts.una#extended" title="steps/14-accumulators/src/counts.una"
--- The forecast `weeks` weeks further on. Each week adds its units to the total, and the week
--- after it sells a tenth more: two fields of one record change.
pub extended(forecast: Forecast, weeks: Int) -> Forecast
=
  var longer = forecast
  for week in 1..weeks
    longer.total = longer.total + longer.next_week
    longer.next_week = longer.next_week + longer.next_week / 10
  longer
```

```text include="steps/14-accumulators/expected/output.txt#L6"
after 4 weeks: 92 units, then 28 a week
```

`Forecast` holds the two values that `demand` kept in two names. `var longer = forecast` makes an editable copy of the parameter, and each turn changes both of its fields, in the same order as `demand`. From `Forecast(next_week: 20, total: 0)`, 4 weeks give the same 92 units, and the copy also says what the week after them sells: 28. The caller's forecast does not change: the function changes its own copy and gives it back.

### How editable names behave

#### A name lives to the end of its block

A **block** is a run of lines at the same indentation, such as the body of a function or of a loop. A name exists from its `const` or `var` line to the end of its block, and a line before that line cannot use it. This is why an accumulator is declared before its loop: a name declared inside the body would end with each turn.

#### One name, one meaning: no shadowing

Making a name that another `const` or `var` of the same body already made is an error, even with `const` both times:

```diff include="steps/13-till..steps/15-rebind:src/till.una" title="src/till.una" context="1"
--- a/src/till.una
+++ b/src/till.una
@@ -7,2 +7,3 @@
   const lamp = 1_990
+  const lamp = 2_490
   var total = 0
```

```text include="steps/15-rebind/expected/rendered.txt"
[U1002] Error: `lamp` is already bound in this scope; a local cannot rebind another
   ╭─[ src/till.una:8:9 ]
   │
 7 │   const lamp = 1_990
   │         ──┬─
   │           ╰─── first defined here
 8 │   const lamp = 2_490
   │         ──┬─
   │           ╰─── `lamp` is already bound in this scope; a local cannot rebind another
   │
   │ Note: run `una explain U1002` for an explanation
───╯
```

The diagnostic marks both lines: where the name was first defined, and where it was made again. Its **scope** is the stretch of code where a name can be used: here, the body of `main`. Some languages allow the second declaration, which **shadows** the first: the old value is still there, hidden behind the new one. Una does not, in a block or in a block nested in it, such as a loop's body. So a name means one thing from its line to the end of its block. To change a value, use `var` and an assignment; for a different value, choose a different name.

#### An editable name keeps its type

`var items = 0` makes `items` an `Int` for good. Assign it a text:

```diff include="steps/13-till..steps/16-edit-type:src/till.una" title="src/till.una" context="1"
--- a/src/till.una
+++ b/src/till.una
@@ -10,3 +10,3 @@
   total = total + lamp
-  items = items + 1
+  items = "one"
   total = total + lamp
```

```text include="steps/16-edit-type/expected/rendered.txt#L1"
[U2001] Error: expected `Int`, found `Text`
```

The checker expected an `Int`, the type of `items`, and found a `Text`. Every value an editable name takes must have the type it was declared with.

#### A name made in the body is new at each turn

A `const` inside a loop's body, such as `const price` in `print_sale` ([section 9.1](#s9-1)), is made afresh at each turn and is gone after it. Within its turn it does not change. To carry a value from one turn to the next, or out of the loop, declare it before the loop with `var`.

#### The loop variable is not editable

The loop variable is a plain name: each turn gives it the next value, and the body only reads it. Assign it, to skip a week:

```diff include="steps/14-accumulators..steps/17-loop-variable:src/counts.una" title="src/counts.una" context="1"
--- a/src/counts.una
+++ b/src/counts.una
@@ -18,2 +18,3 @@
     sales = sales + sales / 10
+    week = week + 1
   total
```

```text include="steps/17-loop-variable/expected/rendered.txt#L1"
[U2019] Error: `week` is the variable of a `for` loop, which is read-only; bind a copy in the body with `var`, as `var next_week = week`
```

The message says why: the loop owns its variable, which is read-only, so it cannot be declared `var`. What it offers is a copy, `var next_week = week`, a new name in the body that starts at the loop variable's value and may change within the turn; it does not change the turns the loop takes. To skip turns, put the steps under an `if`; to walk every second week, compute it from the loop variable, such as `const other = week * 2`.

#### The range is fixed before the first turn

A loop computes its range once, before the first turn. A body that changes a name used in the range does not change how many turns the loop takes:

```una include="steps/14-accumulators/src/counts.una#turns_taken" title="steps/14-accumulators/src/counts.una"
--- How many turns a loop takes when its body moves the end of its own range: the range
--- was computed before the first turn, so the change does not add a turn.
pub turns_taken(last: Int) -> Int
=
  var end = last
  var turns = 0
  for aisle in 1..end
    end = end + 1
    turns = turns + 1
  turns
```

```text include="steps/14-accumulators/expected/output.txt#L7"
turns of 1..3: 3
```

Each turn moves `end` one further, and the loop still takes the 3 turns of `1..3`, the range it had when it started.

> [!NOTE]
> `const` and `var` are the words of edition `0.5`. Editions `0.2` to `0.4` write them `let` and `let edit`, and `una fix` rewrites them when a package moves to edition `0.5`. Edition `0.1` has no editable names.

### Choosing between `const` and `var`

:::decide
**Which to use:**

| You want to… | Use |
| --- | --- |
| Name a value you compute once | `const` |
| Keep a total, a count, a flag or a text that a loop builds | `var`, declared before the loop |
| Name a value for one turn of a loop | `const`, inside the body |
| Say what type a name holds | `const name: Type = …`, with either word |
| A value that differs by case | `const` with an `if … then … else`, not a `var` assigned in two places |
:::

Prefer `const`. A name that cannot change is one less thing a reader must track, and in most functions every name can be a `const`. Use `var` when a value really accumulates, as `total` does in a loop.

### Check yourself: names

A shelf holds 10 units. Three are sold, then a delivery brings five:

```una include="steps/18-restock/src/restock.una" title="src/restock.una"
module restock

--- Prints the stock of a shelf after a sale and a delivery.
pub main() -> Unit
  uses @console: Console[print]
=
  var stock = 10
  stock = stock - 3
  const sold = 10 - stock
  stock = stock + 5
  @console.print("{stock} in stock, {sold} sold")
```

What does it print?

:::answer Show the answer
```text include="steps/18-restock/expected/output.txt"
12 in stock, 3 sold
```

`stock` goes 10, 7, 12. `sold` is computed once, when `stock` is 7, so it is 3, and it stays 3 when `stock` changes later: a `const` holds the value it was given, not a formula.
:::

## 9.3 What a loop keeps and what the verifier knows

### What the verifier knows inside a loop

The verifier proves the rules of a program before it runs: preconditions, postconditions and refined kinds ([chapter 5](/learn/contracts/)). For a loop it faces a problem: the body runs once for each value of a range that it may only learn when the program runs. So the verifier does not follow a loop turn by turn. It checks the body **once, for any turn at all**.

Think of a rule for the clerk who counts the aisles: "after each aisle, the count on your sheet is not negative". You can check that rule for one aisle without knowing which aisle it is or how many came before: if the count was not negative before the aisle, and the aisle only adds, it is not negative after it. That is how the verifier reads a loop. What it knows at the start of a turn is only what holds at the start of every turn.

### When a loop forgets a fact

Here `demand` gives back `Units`, a number that is never negative, and its two accumulators are plain `Int` names:

```una include="steps/19-loop-forgets/src/demand.una#Units..demand" title="steps/19-loop-forgets/src/demand.una"
--- A number of units. It is never negative.
kind Units = Int where it >= 0

--- The units customers are expected to buy over `weeks` weeks: `first_week` units in the first
--- week, and a tenth more each week after it, rounded down.
pub demand(weeks: Int, first_week: Units) -> Units
=
  var total = 0
  var sales = first_week
  for week in 1..weeks
    total = total + sales
    sales = sales + sales / 10
  total
```

`una check .` reports:

```text include="steps/19-loop-forgets/expected/rendered.txt#L1"
[U5002] Error: refinement `result >= 0` could not be proven (the loop forgets every fact about `total` but the refinements of its type, so the counterexample sets `total` freely; guard the use with an `if`, or move the update into a helper with an `edit` parameter whose `ensures` states what the use needs)
```

The total starts at 0 and only adds `sales`, which starts at `first_week`, never negative, and only grows, so the total is never negative either. But the proof is missing, and the reason in parentheses says why: "the loop forgets every fact about `total` but the refinements of its type". A **refinement** is the rule a refined kind adds to its base type, such as `it >= 0` for `Units` ([section 5.3](/learn/contracts/#s5-3)). `total` and `sales` are plain `Int` names, which have none. So at the start of a turn, as far as the verifier knows, `total` could be any whole number, and after the loop too: the result might be negative. The code is not wrong; the fact is not where the verifier looks for it. It is U5002, "could not be proven", not U5001, "refuted" ([section 5.4](/learn/contracts/#s5-4)), since no real run breaks the rule.

### Keeping a fact through the loop: a refined type

The fact the result needs, "not negative", can be the type of the accumulator:

```diff include="steps/19-loop-forgets..steps/20-loop-keeps:src/demand.una" context="1" title="src/demand.una"
--- a/src/demand.una
+++ b/src/demand.una
@@ -9,4 +9,4 @@
 =
-  var total = 0
-  var sales = first_week
+  var total: Units = 0
+  var sales: Units = first_week
   for week in 1..weeks
```

Now both accumulators are `Units`, and the step checks and prints:

```text include="steps/20-loop-keeps/expected/output.txt"
92 units
```

Two proofs make this work. First, each assignment must give its name a `Units`, as every value of a refined type must be. `sales + sales / 10` is not negative when `sales` is not, and `total + sales` is a sum of two numbers that are not negative, so the verifier proves both at every turn. Second, since every assignment keeps them `Units`, the verifier knows at the start of every turn, and after the loop, that `total >= 0` and `sales >= 0`. Typing `total` alone is not enough: the proof of `total + sales` needs the fact about `sales` too, and the loop forgets it unless its type keeps it. A type written on an editable name is a rule that holds at every turn: in other books, a **loop invariant**.

### What the body knows

Inside the body, the verifier knows more than the types of the names the loop changes.

#### The loop variable lies in its range

In a loop over a range, the loop variable lies between the range's ends at every turn: in `for position in 0..<sku.len`, the verifier knows that `0 <= position` and `position < sku.len`. That proves a cut of the text at the position:

```una include="steps/21-body-facts/src/signs.una#spaced" title="steps/21-body-facts/src/signs.una"
--- A SKU with a space after each character, for a sign that is read from afar. Each turn
--- cuts one character out of the SKU, at a position the range keeps inside it.
pub spaced(sku: Text) -> Text
=
  var sign = ""
  for position in 0..<sku.len
    sign = "{sign}{sku.slice(start: position, end: position + 1)} "
  sign.trim
```

`slice` requires its positions to lie inside the text ([section 3.2](/learn/text-and-conditions/#s3-2)): here `position + 1 <= sku.len`, which follows from `position < sku.len`. Change the range to `0..sku.len`, which also visits the position `sku.len`, one past the last character:

```text include="steps/22-one-too-far/expected/rendered.txt#L1-L6,L8,L14"
[U5001] Error: precondition `0 <= position and position <= (position + 1) and (position + 1) <= sku.len` of this call is refuted
   ╭─[ src/signs.una:9:20 ]
   │
 9 │     sign = "{sign}{sku.slice(start: position, end: position + 1)} "
   │                    ──────────────────────┬──────────────────────
   │                                          ╰──────────────────────── precondition `0 <= position and position <= (position + 1) and (position + 1) <= sku.len` of this call is refuted
   │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `0 <= position and position <= (position + 1) and (position + 1) <= sku.len` does not hold
   │ Note 2: counterexample: position = 0, sign = "", sku = Text#1, sku.len = 0
```

This one is U5001, refuted, with a real counterexample: an empty SKU, whose length is 0. The range `0..0` visits the position 0, and the text has no character there. The marks point at the call of `slice`. The `Help` line proposes a guard around the call, which would work, but the mistake is in the range: `..<` is the fix, and every position it visits is inside the text.

#### Facts from before the loop stay

Names that the loop does not change keep what the verifier knew about them before it. A `requires` on a parameter holds in every turn:

```una include="steps/21-body-facts/src/signs.una#boxes" title="steps/21-body-facts/src/signs.una"
--- The boxes needed over `weeks` weeks, when `first_week` units arrive in the first week, a
--- tenth more each week after it, rounded down, and each week's units are packed in boxes of
--- `per_box`. The division is proved in every turn by the `requires`, a fact from before the
--- loop.
pub boxes(weeks: Int, first_week: Int, per_box: Int) -> Int
  requires per_box >= 1
=
  var count = 0
  var units = first_week
  for week in 1..weeks
    count = count + (units + per_box - 1) / per_box
    units = units + units / 10
  count
```

The division by `per_box`, a value that is not a literal, must be proven safe ([section 2.2](/learn/numbers/#s2-2)). No turn changes `per_box`, so `per_box >= 1` from the `requires` holds in each one, and the division checks. `main` prints both results:

```text include="steps/21-body-facts/expected/output.txt"
[R U G - 0 7]
13 boxes
```

Each week's boxes are rounded up, since a part of a box is still a box: 30, 33, 36 and 39 units need 3, 3, 3 and 4 boxes of 12.

The rule: what the body knows is the facts of the code around the loop, the range of the loop variable, and the refined types of the names the loop changes. What it does not know is the value those names had at the end of the turn before.

### Each assignment is proved

Every assignment to an editable name of a refined type must give it a value of that type, and the verifier proves it at the line of the assignment. A shelf whose sales grow each week, as in `demand`:

```una include="steps/23-stock-below-zero/src/shelf.una#left_after" title="steps/23-stock-below-zero/src/shelf.una"
--- The units left on a shelf after `weeks` weeks of sales: `first_week` units in the first
--- week, and a tenth more each week after it, rounded down.
pub left_after(start: Units, weeks: Int, first_week: Units) -> Units
=
  var stock: Units = start
  var sales: Units = first_week
  for week in 1..weeks
    stock = stock - sales
    sales = sales + sales / 10
  stock
```

`una check .` reports:

```text include="steps/23-stock-below-zero/expected/rendered.txt#L1-L10,L12,L18"
[U5001] Error: refinement `(stock - sales) >= 0` is refuted
    ╭─[ src/shelf.una:13:13 ]
    │
  4 │ kind Units = Int where it >= 0
    │                        ───┬───
    │                           ╰───── where clause
    │
 13 │     stock = stock - sales
    │             ──────┬──────
    │                   ╰──────── refinement `(stock - sales) >= 0` is refuted
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `(stock - sales) >= 0` does not hold
    │ Note 2: counterexample: first_week = 1, sales = 1, start = 0, stock = 0, stock (assigned) = -1, week = 1, weeks = 1
```

Here the rule really breaks, so it is U5001 with a counterexample: a shelf with `start = 0` and sales of 1 unit, for one week. The line `stock (assigned) = -1` is the value the assignment would give, below zero. The repair is the guard that the `Help` line proposes ([section 8.3](/learn/choices/#s8-3)): a shelf cannot sell more than it holds.

```diff include="steps/23-stock-below-zero..steps/24-stock-guarded:src/shelf.una" context="1" title="src/shelf.una"
--- a/src/shelf.una
+++ b/src/shelf.una
@@ -12,3 +12,3 @@
   for week in 1..weeks
-    stock = stock - sales
+    stock = if stock >= sales then stock - sales else 0
     sales = sales + sales / 10
```

In the branch where `stock >= sales` holds, the difference is not negative, and the other branch gives 0. The step checks, and prints:

```text include="steps/24-stock-guarded/expected/output.txt"
34 units left
0 units left
```

A shelf of 100 units sells 20, 22 and 24 units and keeps 34. A shelf of 30 units has 10 left after the first week. The second week asks for 22, more than it holds, so the shelf ends at 0 and stays there.

### How the loop check behaves

- **The body is checked once.** The verifier checks it for any turn, with the names the loop changes holding any value of their types.
- **After the loop**, those names again hold any value of their types: no fact about their values survives, only their refined types.
- **The rest stays.** Names the loop does not change, and the facts about them, are the same in every turn and after the loop.
- **The loop variable** of a range loop lies between the range's ends, as a fact the body knows.
- **Every assignment is proved** against the type of its name, so an editable name of a refined type never holds a value outside it.
- **Unknown or refuted.** When the only values that break a rule come from forgetting, the verifier reports U5002, "could not be proven". When a real run breaks it, U5001, "refuted", with a counterexample.

The reason of a U5002 from a loop names one more repair: "move the update into a helper with an `edit` parameter whose `ensures` states what the use needs". The postcondition of such a helper tells the verifier what one call did to the name, in the turn that makes the call; [section 16.2](/learn/memory/#s16-2) covers `edit` parameters.

### A refined type, a guard or a helper

:::decide
**Which to use:**

| The fact the code after the loop needs… | Use |
| --- | --- |
| Holds of every value the name takes, such as "never negative" | a refined type on the name: `var total: Units = 0` |
| Could break at one assignment, such as a stock that sells more than it holds | a guard at that assignment: `if stock >= sales then … else 0` |
| Is about the loop variable and the range | nothing: the body knows it, if the range is right (`..<` for positions) |
| Is about a name the loop does not change | nothing: it stays |
| Depends on the number of turns, such as "exactly 5 units per week" | a test ([section 9.6](#s9-6)): the verifier forgets how many turns ran |
:::

### Check yourself: what a loop keeps

This function counts the days the store stays open late:

```una include="steps/25-late-days/src/hours.una#late_days" title="src/hours.una"
--- How many days of the week the store stays open late, from day `first_day` on, counting
--- Monday as day 1.
pub late_days(first_day: Int) -> Int in 0..7
=
  var count: Int in 0..7 = 0
  for day in 1..7
    if day >= first_day
      count = count + 1
  count
```

Does `una check .` pass, and if not, is it U5001 or U5002?

:::answer Show the answer
No, and it is U5002:

```text include="steps/25-late-days/expected/rendered.txt#L1"
[U5002] Error: refinement `(count + 1) in 0..7` could not be proven (the loop forgets every fact about `count` but the refinements of its type, so the counterexample sets `count` freely; guard the use with an `if`, or move the update into a helper with an `edit` parameter whose `ensures` states what the use needs)
```

The verifier checks the body for any turn, with `count` holding any value of its type, `Int in 0..7`. For `count = 7`, `count + 1` is 8, outside the range. No real run gets there, since the loop takes 7 turns and adds at most one per turn, but that fact depends on the number of turns, which the verifier forgets. So the proof is missing, not refuted. A guard is the repair: `count = if count < 7 then count + 1 else 7`.
:::

## 9.4 Loops with no fixed end

### What a loop with no fixed end is

Every loop so far knew, before its first turn, how many turns it could take: one per number of its range, or one per character of its text. Some work does not fit that shape. A clerk who restocks a shelf does not decide in advance how many boxes to open; the clerk opens boxes until the shelf is full. A till does not serve a fixed number of customers; it serves the next one, and the next, until the store closes.

Una has three tools for these loops:

- **`stop` and `skip`** leave a `for` loop early. `stop` ends the whole loop, and `skip` ends the current turn, so the loop goes on with the next one.
- **`for until`** runs its body until a condition holds, and names a **measure**: a number that gets smaller at every turn and never goes below zero. The measure is how the verifier proves that the loop ends.
- **`for ever`** runs its body again and again, until something stops it: a `stop` in its body, a failure, or the **host**, the program that runs yours (`una run`, or the operating system for a program that `una build` wrote).

These are the words of edition `0.5`, which this book uses. Editions `0.4` and `0.5` both have them; edition `0.3` does not.

### Why a range is not always enough

[Section 9.1](#s9-1) asked how many weeks a stock lasts, a number not known before the loop starts. A `while` was refused with U0103, and the answer was recursion: `weeks_of_stock` calls itself with less stock each time. That works, but the question "repeat until the stock is low" is a loop, and recursion hides it in a chain of calls. The other answer was a range up to a known limit, with an `if` in the body; then every turn after the answer is found still runs, and does nothing.

A program that should run until it is stopped, such as a till, a worker that takes jobs or a watcher that reads the stock every hour, cannot be a range at all: it has no last turn. The three tools of this section cover both cases, and each one keeps a promise that a reader and the verifier can check.

### Leaving a loop early: `stop` and `skip`

The step for this part has three functions, each with a loop over a range or over the characters of a text.

#### `stop when`: end the loop at a condition

```una include="steps/26-stop-skip/src/coverage.una#weeks_covered" title="steps/26-stop-skip/src/coverage.una"
--- How many of the next `weeks` weeks `stock` units cover, when `per_week` units sell each
--- week. The loop stops at the first week the stock left cannot cover.
pub weeks_covered(stock: Int, per_week: Int, weeks: Int) -> Int
=
  var left = stock
  var covered = 0
  for week in 1..weeks
    stop when left < per_week
    left = left - per_week
    covered = covered + 1
  covered
```

`stop when left < per_week` checks its condition at that line of each turn. When it holds, the loop ends at once: the rest of the body does not run, no later turn runs, and the code after the loop goes on. When it does not hold, the line does nothing. `main` asks for a plan of 4 weeks:

```text include="steps/26-stop-skip/expected/output.txt#L1-L3"
14 units at 5 a week cover 2 of 4 weeks
40 units at 5 a week cover 4 of 4 weeks
3 units at 5 a week cover 0 of 4 weeks
```

With 14 units and 5 sold a week, the first two turns leave 9 and then 4 units. At the third turn, 4 is less than 5, so the loop stops, and `covered` keeps the value it had: 2. With 40 units, the condition never holds, and the loop takes all 4 turns of its range. With 3 units, it holds at the first turn, and `covered` stays 0.

#### `skip`: end one turn

```una include="steps/26-stop-skip/src/coverage.una#digits_of" title="steps/26-stop-skip/src/coverage.una"
--- The digits of a SKU, in order. The turn of every other character is skipped.
pub digits_of(sku: Text) -> Text
=
  var digits = ""
  for character in sku.chars()
    if not character.is_digits()
      skip
    digits = "{digits}{character}"
  digits
```

`skip` ends the current turn, and the loop goes on with the next one. Here every character that is not a digit skips the line that adds it to `digits`. `skip` takes no `when`: write it under an `if`, as here. An `if` around the line that adds the digit would do the same; `skip` reads better when the rest of the body is long, since the case it leaves out is handled at the top and the body stays at one indentation.

#### `stop` on its own

`stop when c` is a short way to write an `if c` whose block is `stop`. `stop` on its own line ends the loop wherever it stands, usually inside an `if`. The serial of a SKU is the part between its first dash and its second, so a loop over its characters can end at the second dash:

```una include="steps/26-stop-skip/src/coverage.una#serial_of" title="steps/26-stop-skip/src/coverage.una"
--- The serial of a SKU: the characters between its first dash and its second. The loop skips
--- the dashes, and stops at the second one, since nothing after it is part of the serial.
pub serial_of(sku: Text) -> Text
=
  var serial = ""
  var dashes = 0
  for character in sku.chars()
    if character == "-"
      dashes = dashes + 1
      if dashes == 2
        stop
      skip
    if dashes == 1
      serial = "{serial}{character}"
  serial
```

Each dash adds 1 to `dashes` and is skipped, since a dash is not part of the serial. At the second dash, the loop stops, and the characters after it are never read. `main` prints the digits and the serial of three SKUs:

```text include="steps/26-stop-skip/expected/output.txt#L4-L6"
LAMP-01-B2: digits [012], serial [01]
RUG-07: digits [07], serial [07]
GIFTCARD: digits [], serial []
```

The digits of `LAMP-01-B2` are `012`, from every part, and its serial is `01`, from the part between the dashes. `GIFTCARD` has no dash and no digit, so both are empty.

`stop` and `skip` work in every `for` loop: over a range, over a text's characters or parts, and in the two loops that follow. In a loop inside a loop, `stop` ends the innermost loop around it.

### Ending on a condition: `for until … decreases`

A store orders more of a product when its stock falls below the **reorder point**. How many weeks pass before that happens?

:::steps
```una include="steps/27-until/src/reorder.una#weeks_until_reorder" title="steps/27-until/src/reorder.una"
--- How many weeks pass before a shelf of `stock` units falls below its reorder point, when
--- `per_week` units sell each week. The stock left is the measure: it gets smaller each week.
pub weeks_until_reorder(stock: Int, per_week: Int, reorder_point: Int) -> Int
  requires per_week >= 1
  requires reorder_point >= 0
=
  var left = stock
  var weeks = 0
  for until left < reorder_point decreases left
    left = left - per_week
    weeks = weeks + 1
  weeks
```

1. **`for until left < reorder_point`.** The loop checks the condition at the start of each turn, and ends when it holds. While it does not hold, the body runs.
2. **`decreases left`.** The measure: a whole number that the verifier reads and the program never computes. It must get smaller at each turn, and it must not be negative at any turn that runs.
3. **`requires per_week >= 1` and `requires reorder_point >= 0`.** The facts the verifier needs to prove those two things.
:::

```text include="steps/27-until/expected/output.txt"
14 units at 5 a week, reorder below 6: 2 weeks
4 units at 5 a week, reorder below 6: 0 weeks
```

14 units become 9, then 4, which is below 6: 2 weeks. With 4 units, the condition holds before the first turn, so the body never runs, and the answer is 0.

The verifier proves that the loop ends, before the program runs, from two facts about the measure `left`:

- **It is not negative where the loop goes on.** The loop goes on only when `left < reorder_point` is false, so `left >= reorder_point`, and `reorder_point >= 0` from the `requires`.
- **Each turn makes it smaller.** The body sets `left` to `left - per_week`, which is smaller than `left` since `per_week >= 1`.

A whole number that is never negative and always gets smaller cannot do so forever, so the loop ends. Compare this with `weeks_of_stock` in [section 9.1](#s9-1): the same question, written as the loop it is, with the reason it ends written next to it.

### Running until stopped: `for ever`, `diverges` and `on stop`

A till serves one customer per turn, for as long as the store is open:

:::steps
```una include="steps/28-till/src/till.una" title="steps/28-till/src/till.una" verified="check, run"
module till

--- Serves the customers at a till, one per turn, and prints the day's takings when the till
--- closes. A real till runs until the host stops it; this one closes after its third
--- customer, so that the run ends.
pub main() -> Unit
  uses @console: Console[print]
  diverges
=
  var served = 0
  var takings = 0
  for ever
    stop when served == 3
    served = served + 1
    takings = takings + 1_990
    @console.print("customer {served}: {takings} cents taken")
  on stop
    @console.print("till closed: {served} customers, {takings} cents")
  @console.print("cash counted")
```

1. **`diverges`.** A clause of the function's header, after `uses` and `fails`: this function may run forever. A function that holds a `for ever` must say it, and the clause is never inferred, so every reader and every caller sees it.
2. **`for ever`.** The loop. It has no condition and no range: its body runs again and again.
3. **`stop when served == 3`.** A `stop`, as in a range loop. A real till leaves it out; this one closes after its third customer, so that the run ends and the book can show its output.
4. **`on stop`.** A block after the loop, at the loop's indentation. It runs once, when the loop has ended, with the names at the values the loop left them.
:::

`una run .` prints:

```text include="steps/28-till/expected/output.txt"
customer 1: 1990 cents taken
customer 2: 3980 cents taken
customer 3: 5970 cents taken
till closed: 3 customers, 5970 cents
cash counted
```

The fourth turn starts, `stop when served == 3` holds, the loop ends, `on stop` prints the takings, and the code after the loop runs.

Without the `stop when` line, the till runs until the host asks it to stop: [[Ctrl]]+[[C]] in a terminal (the signal SIGINT), SIGTERM from a service manager, or the time given to `una run` by `--deadline <seconds>`. The loop then ends at the start of its next turn, `on stop` runs, and the program ends normally. This is how a program that runs forever still gets to clean up. `--stop-grace <seconds>` limits how long that cleanup may take, and `--stop-after-iterations <n>` gives each `for ever` a budget of `n` turns, for a quick try.

Leave `diverges` out, and `una check .` reports:

```text include="steps/29-no-diverges/expected/rendered.txt"
[U3027] Error: `for ever` may run forever here: its function does not say `diverges`; add `diverges` to the header of a function that may run forever
    ╭─[ src/till.una:11:3 ]
    │
 11 │ ╭─▶   for ever
    ┆ ┆
 17 │ ├─▶     @console.print("till closed: {served} customers, {takings} cents")
    │ │
    │ ╰──────────────────────────────────────────────────────────────────────────── `for ever` may run forever here: its function does not say `diverges`; add `diverges` to the header of a function that may run forever
    │
    │     Note: run `una explain U3027` for an explanation
────╯
```

The marks cover the whole loop, from `for ever` to the end of `on stop`. The repair is the one the message names: add `diverges` to the header. A function that calls a `diverges` function must say `diverges` too, so the promise travels up to `main`.

### Testing a loop that never ends: `stop after`

A program that runs forever is still tested. The step for this part watches the stock of a SKU: every turn reads it from a warehouse, and counts the readings below the reorder point. The warehouse is a **capability**, a set of operations a function may use only when its header says so, and a **handler** gives its operations; [section 12.3](/learn/capabilities/#s12-3) teaches both. The package has no `main`: it is a library, used here only by its test.

```una include="steps/30-watcher/src/watcher.una" title="steps/30-watcher/src/watcher.una" verified="test"
module watcher

import std.testing (elapse)
import std.time (Millisecond, minute)

--- Where the watcher reads the stock of a SKU: the warehouse's system in a real run, a
--- stand-in in a test.
pub capability Warehouse
  op stock_of(sku: Text) -> Int

--- A time to wait: a number of milliseconds, never negative.
pub kind Delay = Int of Millisecond where it >= 0

--- A stand-in warehouse whose shelf holds 4 units, and that takes `delay` to answer.
pub handler slow_warehouse(delay: Delay) for Warehouse
  op stock_of(sku) =
    elapse(delay)
    4

--- Reads the stock of `sku` again and again until the run is stopped, and gives back how many
--- readings were below `reorder_point`.
pub watch(sku: Text, reorder_point: Int) -> Int
  uses @warehouse: Warehouse[stock_of]
  diverges
=
  var low = 0
  for ever
    const stock = @warehouse.stock_of(sku)
    if stock < reorder_point
      low = low + 1
  low

test "three readings an hour apart find the lamp low each time"
  given @warehouse = slow_warehouse(delay: 60 * minute)
  do watch("LAMP-01", reorder_point: 6)
  expect result == 3
  stop after 3
```

The test calls `watch` with a stand-in warehouse, as [section 14.3](/learn/testing/#s14-3) shows with `given`. Its last line, `stop after 3`, gives each `for ever` of the test a budget of 3 turns: the loop stops at the start of its fourth turn, as if by `stop`, and `watch` gives back `low`. A test may call a `diverges` function only on its `do` line, and only when it ends with `stop after`.

Time in a test is **virtual**: it starts at 0 and moves only when the code waits. `elapse(delay)`, from `std.testing`, moves it at once. Each reading takes an hour of virtual time, three hours in all, and `una test .` prints, without waiting:

```text include="steps/30-watcher/expected/commands/test.txt#L2-L4"
test watcher "three readings an hour apart find the lamp low each time" ... ok

1 test: 1 passed, 0 failed
```

The test pins what the verifier cannot: that three readings of a shelf of 4 units, below a reorder point of 6, are all low.

### A time limit for each turn: `for ever within`

A loop that reads from the network should not wait forever on one reply. `for ever within d` gives each turn a deadline, `d` after the turn starts:

```diff include="steps/30-watcher..steps/31-within:src/watcher.una" title="src/watcher.una" context="1"
--- a/src/watcher.una
+++ b/src/watcher.una
@@ -26,3 +26,3 @@
   var low = 0
-  for ever
+  for ever within 2 * minute
     const stock = @warehouse.stock_of(sku)
```

The deadline is an `Int of Millisecond`, a number of milliseconds, from `std.time`; `2 * minute` is two minutes. A network request (`Http`, the host's capability for the web) still waiting when the deadline passes fails with a timeout, the turn runs on to its end, and the next turn gets a new deadline. The stand-in warehouse makes no network request, so the deadline changes nothing here, and the test still passes:

```text include="steps/31-within/expected/commands/test.txt#L2-L4"
test watcher "three readings an hour apart find the lamp low each time" ... ok

1 test: 1 passed, 0 failed
```

A plain number is refused, since it does not say its unit:

```text include="steps/32-within-plain/expected/rendered.txt#L1"
[U2028] Error: the deadline of `for ever within` is an `Int of Millisecond` from `std.time`, found `Int`
```

The `Help` line of the full diagnostic gives the repair: write the deadline with a unit, as `100 * millisecond`, and import that unit from `std.time`.

### How these loops behave

#### The names keep their values

After `stop`, the names the loop changed keep the values they had where it stopped: `covered` was 2 in `weeks_covered`. After `skip`, the next turn starts with the values of the turn that skipped. `on stop` sees the values the loop left.

#### Code after an unconditional `stop` or `skip` never runs

Take the `if` away from the `skip` in `digits_of`, so that every turn skips:

```diff include="steps/26-stop-skip..steps/33-skip-alone:src/coverage.una" title="src/coverage.una" context="1"
--- a/src/coverage.una
+++ b/src/coverage.una
@@ -19,4 +19,3 @@
   for character in sku.chars()
-    if not character.is_digits()
-      skip
+    skip
     digits = "{digits}{character}"
```

```text include="steps/33-skip-alone/expected/rendered.txt#L1"
[U2040] Error: this statement never runs: `skip` before it in the same block always ends the iteration
```

The line after the `skip` could never run, and the checker refuses it. Code after `stop when c`, or after an `if` that holds the `stop`, is fine: it runs when the condition is false.

#### `on stop` follows only a `for ever`

A loop over a range always ends by itself, so the code after it already runs when it ends:

```diff include="steps/26-stop-skip..steps/34-on-stop-range:src/coverage.una" title="src/coverage.una" context="1"
--- a/src/coverage.una
+++ b/src/coverage.una
@@ -50 +50,3 @@
     @console.print("{sku}: digits [{digits_of(sku)}], serial [{serial_of(sku)}]")
+  on stop
+    @console.print("every SKU read")
```

```text include="steps/34-on-stop-range/expected/rendered.txt#L1"
[U2034] Error: `on stop` follows only a `for ever` loop, which is the only one a host stop can end; run the statements after the loop instead
```

Move the line out of `on stop`, to after the loop.

#### `for until` needs its measure

Leave out `decreases left`, and the loop is not even parsed:

```text include="steps/35-no-measure/expected/rendered.txt#L1"
[U0101] Error: `for until` needs a `decreases` measure
```

#### The measure must decrease at every turn

Remove `requires per_week >= 1` from `weeks_until_reorder`:

```text include="steps/36-measure-flat/expected/rendered.txt#L1-L6,L14"
[U5001] Error: the measure `left` may not decrease in this iteration
    ╭─[ src/reorder.una:10:34 ]
    │
 10 │   for until left < reorder_point decreases left
    │                                  ────┬────
    │                                      ╰────── the measure `left` may not decrease in this iteration
    │ Note 2: counterexample: left = 0, per_week = 0, reorder_point = 0, stock = 0, weeks = 0
```

The marks point at the measure, and the counterexample says why: with `per_week = 0`, a turn sets `left` to `left - 0`, the same value, so the loop could run forever. The repair is the `requires` that keeps a caller from passing 0. A path through the body that ends at `stop` needs no decrease, since it ends the loop.

#### The measure must not be negative

Remove `requires reorder_point >= 0` instead:

```text include="steps/37-measure-negative/expected/rendered.txt#L1-L6,L14"
[U5001] Error: the measure `left` may be negative where the loop continues
    ╭─[ src/reorder.una:10:34 ]
    │
 10 │   for until left < reorder_point decreases left
    │                                  ────┬────
    │                                      ╰────── the measure `left` may be negative where the loop continues
    │ Note 2: counterexample: left = -1, per_week = 1, reorder_point = -1, stock = -1, weeks = 0
```

With a reorder point of -1, the loop goes on while `left >= -1`, so `left` could be -1 at a turn that runs, and a number that may be negative can keep getting smaller forever. Of the two repairs the full diagnostic offers, the second fits here: the loop must end before the measure is negative, and `requires reorder_point >= 0` makes sure it does.

### Choosing a loop

:::decide
**Which to use:**

| You want to… | Use |
| --- | --- |
| Repeat for each number of a range, or each character of a text | `for x in …` |
| Leave such a loop at the first value that answers the question | `stop when` in its body |
| Leave out some turns of such a loop | `skip` under an `if`, or the steps under an `if` |
| Repeat until a condition holds, when no limit is known in advance | `for until c decreases m`, with a measure that each turn lowers |
| Run until the host stops the program: a till, a worker, a watcher | `for ever` in a `diverges` function, with `on stop` to clean up |
| Give each turn of such a loop a time limit | `for ever within d` |
| Test a `for ever` | a test that ends with `stop after N` |
:::

Prefer the most bounded loop that fits. A range tells a reader how far it can go; `for until` tells the verifier why it ends; `for ever` promises nothing about its end, and says so with `diverges` in every header on the way to `main`.

### Check yourself: loops with no fixed end

A clerk counts the aisles this morning:

```una include="steps/38-aisles/src/aisles.una" title="src/aisles.una"
module aisles

--- Prints the aisles a clerk counts this morning.
pub main() -> Unit
  uses @console: Console[print]
=
  var counted = 0
  for aisle in 1..8
    if aisle == 2
      skip
    stop when aisle > 4
    counted = counted + 1
    @console.print("aisle {aisle}")
  @console.print("{counted} aisles counted")
```

What does `una run .` print?

:::answer Show the answer
```text include="steps/38-aisles/expected/output.txt"
aisle 1
aisle 3
aisle 4
3 aisles counted
```

Aisle 2 skips the rest of its turn, so it is neither counted nor printed. Aisles 3 and 4 are counted. At aisle 5, `stop when aisle > 4` holds, and the loop ends before the count, so aisles 5 to 8 never run, and `counted` is 3.
:::

## 9.5 Day-to-day: a weekly restock plan

### What the program must do

Every week, a store sells some units of each product, and when a shelf runs low, it orders more. A restock plan looks ahead: for the next weeks, it follows the stock of each product and shows when to order. For each product, the plan knows:

- its SKU and the stock on hand today;
- how many units sell in a week;
- the **reorder point**: when a week ends with fewer units than this, the store orders more;
- the **batch**: how many units one order brings. An order placed at the end of a week arrives before the next week starts.

For each week, the plan prints the units left after the week's sales and the order, if any. For each product, it ends with the units ordered and the number of weeks that started with too few units for the week's sales. The program is one module, `restock`, in a package whose `ita.una` names it as the entry and grants the console:

```una include="day-to-day/ita.una" title="day-to-day/ita.una"
ita restock
  version 0.1.0
  edition 0.5

run
  entry restock
  grants
    console
```

### The kinds and the products

```una include="day-to-day/src/restock.una#Units..desk" title="day-to-day/src/restock.una" caption="the kinds and the products" verified="check"
--- A number of units. It is never negative.
kind Units = Int where it >= 0

--- What the plan knows about one product: its stock today, how many units sell in a week,
--- the stock below which the store orders more, and how many units one order brings.
kind Product
  sku: Text
  on_hand: Units
  weekly_sales: Units
  reorder_at: Units
  batch: Units

--- The desk lamp, which sells fast.
pub lamp() -> Product = Product(sku: "LAMP-01", on_hand: 14, weekly_sales: 5, reorder_at: 6,
  batch: 10
)

--- The wool rug, which sells slowly.
pub rug() -> Product = Product(sku: "RUG-07", on_hand: 3, weekly_sales: 2, reorder_at: 2, batch: 4)

--- The oak desk, whose orders are too small for its sales.
pub desk() -> Product = Product(sku: "DESK-02", on_hand: 2, weekly_sales: 3, reorder_at: 3,
  batch: 2
)
```

`Units` is a refined kind: a number of units is never negative. Every number of `Product` is a `Units`, so a product with a negative stock cannot be built. The three products are functions that give back a record, so that `main` and the tests share them. The desk is set up to show a problem: it sells 3 a week, and an order brings only 2.

### The department of a SKU: a loop over characters

The plan prints each product's department, the part of its SKU before the first dash:

```una include="day-to-day/src/restock.una#department" title="day-to-day/src/restock.una" verified="check"
--- The department of a SKU: its characters before the first dash, such as `LAMP` for
--- `LAMP-01`.
pub department(sku: Text) -> Text
=
  var code = ""
  var past_dash = false
  for character in sku.chars()
    if character == "-"
      past_dash = true
    if not past_dash
      code = "{code}{character}"
  code
```

Two accumulators work together. `code` is a text that grows, and `past_dash` is a flag. Each turn first looks at its character: a dash sets the flag. Then, while the flag is still `false`, the character joins the code. The dash itself is not added, since the flag is already set when the second `if` reads it. A SKU without a dash, such as `GIFTCARD`, never sets the flag, so the whole SKU is its department.

### One week: selling and ordering

Two small functions say what one week does:

```una include="day-to-day/src/restock.una#sell_week..order_for" title="day-to-day/src/restock.una" verified="check"
--- The stock after one week of sales. A shelf cannot sell more than it holds, so the stock
--- left is never more than the stock the week started with, and never less than that stock
--- minus the week's sales.
pub sell_week(stock: Units, sales: Units) -> Units
  ensures result <= stock
  ensures result + sales >= stock
=
  if stock >= sales then stock - sales else 0

--- The units to order at the end of a week: a batch when the stock is below the reorder
--- point, and nothing otherwise.
pub order_for(product: Product, stock: Units) -> Units
=
  if stock < product.reorder_at
    product.batch
  else
    0
```

`sell_week` is the guard of [Each assignment is proved](#each-assignment-is-proved), made a function of its own: a shelf cannot sell more than it holds, so the result is never below 0 and is a `Units`. Its two `ensures` ([section 5.2](/learn/contracts/#s5-2)) bound what is left: never more than the stock the week started with, and never less than that stock minus the week's sales. The verifier proves both from the body, for every stock and every week's sales. `order_for` gives a batch when the stock is below the reorder point, and 0 otherwise. Neither has a loop: each is one step, which the tests check on its own.

### One week, written once

The plan follows the stock week by week, and several results need that walk: the stock at the end, the units ordered, the weeks short, and the lines it prints. Each is its own loop, but the rule for one week is not written in each. One function holds it, and every loop calls it:

```una include="day-to-day/src/restock.una#Week..next_week" title="day-to-day/src/restock.una" caption="one week of the plan" verified="check"
--- One week of the plan: its number, the units it sells, the units left after its sales,
--- and the units ordered at its end.
kind Week
  number: Int
  sold: Units
  left: Units
  order: Units

--- The week numbered `number`, which starts with `stock` units: it sells, then orders. Every
--- loop over the weeks calls it, so the rule for one week is written once.
pub next_week(product: Product, stock: Units, number: Int) -> Week
  ensures result.sold + result.left == stock
  ensures result.sold <= product.weekly_sales
=
  const left: Units = sell_week(stock, sales: product.weekly_sales)
  Week(number: number, sold: stock - left, left: left, order: order_for(product, stock: left))
```

`Week` is a record of one week: its number, the units it sells, the units left after its sales, and its order. `next_week` builds it from the stock the week starts with: it sells with `sell_week`, then asks `order_for` for the order. The stock the next week starts with is `left + order`.

The `Units` fields are where the verifier works. `left` is a `Units`, since `sell_week` gives one. `sold: stock - left` is a subtraction, which is a `Units` only when it is not negative. The verifier proves that from the first `ensures` of `sell_week`, `result <= stock`: a call is checked against its callee's contract, not its body. Without that `ensures`, the subtraction is U5001, refuted. The `ensures` of `next_week` then promise its callers two facts, proven the same way: the units sold and the units left add up to the stock, and a week never sells more than the product's weekly sales.

### The plan: loops over the weeks

Three functions walk the weeks, each for one result:

```una include="day-to-day/src/restock.una#stock_after..weeks_short" title="day-to-day/src/restock.una" caption="three loops over the weeks" verified="check"
--- The stock at the end of `weeks` weeks. Each week sells, then the week's order arrives.
pub stock_after(product: Product, weeks: Int) -> Units
=
  var stock: Units = product.on_hand
  for number in 1..weeks
    const week = next_week(product, stock: stock, number: number)
    stock = week.left + week.order
  stock

--- The units ordered over `weeks` weeks.
pub units_ordered(product: Product, weeks: Int) -> Units
=
  var stock: Units = product.on_hand
  var ordered: Units = 0
  for number in 1..weeks
    const week = next_week(product, stock: stock, number: number)
    ordered = ordered + week.order
    stock = week.left + week.order
  ordered

--- How many of the `weeks` weeks sell fewer units than the product's weekly sales: the weeks
--- that start with too few.
pub weeks_short(product: Product, weeks: Int) -> Int
=
  var stock: Units = product.on_hand
  var short = 0
  for number in 1..weeks
    const week = next_week(product, stock: stock, number: number)
    if week.sold < product.weekly_sales
      short = short + 1
    stock = week.left + week.order
  short
```

Each has the same accumulator: `var stock: Units = product.on_hand`, the stock today. Each turn names the week with a `const`, new at each turn, from `next_week`, reads what it needs from it, and moves the stock to `week.left + week.order`. The loop variable `number` gives the week its number. With 0 weeks, each loop runs no turn and gives back its first value.

The type `Units` is what lets the verifier prove each function's result. In `stock_after`, the result is `stock`, a `Units` at every turn. In `units_ordered`, a second accumulator, `ordered`, adds each week's order, and it is a `Units` too: without that type, the loop would forget that it is never negative, as [An accumulator without its refined type](#an-accumulator-without-its-refined-type-u5002) shows. `weeks_short` counts the weeks that sell fewer units than the weekly sales, which are the weeks that start with too few. It counts with a plain `Int`, since its result needs no fact.

A change to the rule for a week, such as a new rule for when to order, is one change in `next_week`, and every loop follows it.

### Printing the plan

```una include="day-to-day/src/restock.una#plan_line..main" title="day-to-day/src/restock.una" caption="the functions that print" verified="check, run"
--- One line of the plan: the week, the units left after its sales, and its order, if any.
pub plan_line(week: Week) -> Text
=
  if week.order > 0
    "  week {week.number}: {week.left} left, order {week.order}"
  else
    "  week {week.number}: {week.left} left"

--- Prints the plan of one product, week by week, then its totals.
print_plan(product: Product, weeks: Int) -> Unit
  uses @console: Console[print]
=
  @console.print("{product.sku}, {department(product.sku)}")
  var stock: Units = product.on_hand
  for number in 1..weeks
    const week = next_week(product, stock: stock, number: number)
    @console.print(plan_line(week))
    stock = week.left + week.order
  const ordered = units_ordered(product, weeks: weeks)
  const short = weeks_short(product, weeks: weeks)
  @console.print("  {ordered} units ordered, {short} weeks short")

--- Prints the restock plan of the next four weeks.
pub main() -> Unit
  uses @console: Console[print]
=
  const weeks = 4
  @console.print("Restock plan, {weeks} weeks")
  print_plan(lamp(), weeks: weeks)
  print_plan(rug(), weeks: weeks)
  print_plan(desk(), weeks: weeks)
```

`plan_line` builds the text of one week, with the order only when there is one. `print_plan` walks the weeks once more, with the same accumulator and the same `next_week`, and prints a line for each week. After the loop, it prints the totals, which `units_ordered` and `weeks_short` compute. `main` sets the number of weeks once, in `weeks`, and plans each product.

### Running it

In the `day-to-day` directory:

```sh
una check .
una run .
```

`una check .` prints nothing, and `una run .` prints the plan:

```text include="day-to-day/expected/output.txt"
Restock plan, 4 weeks
LAMP-01, LAMP
  week 1: 9 left
  week 2: 4 left, order 10
  week 3: 9 left
  week 4: 4 left, order 10
  20 units ordered, 0 weeks short
RUG-07, RUG
  week 1: 1 left, order 4
  week 2: 3 left
  week 3: 1 left, order 4
  week 4: 3 left
  8 units ordered, 0 weeks short
DESK-02, DESK
  week 1: 0 left, order 2
  week 2: 0 left, order 2
  week 3: 0 left, order 2
  week 4: 0 left, order 2
  8 units ordered, 4 weeks short
```

Read the lamp's plan: 14 units, minus 5, leave 9, which is not below 6, so no order. The next week leaves 4, below 6, so the store orders 10, and the third week starts with 14 again. The desk's plan shows the problem it was set up for: it starts every week with 2 units, fewer than the 3 it sells, so it is short all 4 weeks. A larger batch fixes it.

### The whole program

```una include="day-to-day/src/restock.una" title="day-to-day/src/restock.una" caption="the whole program" verified="check, run, test"
module restock

-- The weekly restock plan of the store: for each product, the stock at the end of each week,
-- and the orders that keep its shelf from running empty.

--- A number of units. It is never negative.
kind Units = Int where it >= 0

--- What the plan knows about one product: its stock today, how many units sell in a week,
--- the stock below which the store orders more, and how many units one order brings.
kind Product
  sku: Text
  on_hand: Units
  weekly_sales: Units
  reorder_at: Units
  batch: Units

--- The desk lamp, which sells fast.
pub lamp() -> Product = Product(sku: "LAMP-01", on_hand: 14, weekly_sales: 5, reorder_at: 6,
  batch: 10
)

--- The wool rug, which sells slowly.
pub rug() -> Product = Product(sku: "RUG-07", on_hand: 3, weekly_sales: 2, reorder_at: 2, batch: 4)

--- The oak desk, whose orders are too small for its sales.
pub desk() -> Product = Product(sku: "DESK-02", on_hand: 2, weekly_sales: 3, reorder_at: 3,
  batch: 2
)

--- The department of a SKU: its characters before the first dash, such as `LAMP` for
--- `LAMP-01`.
pub department(sku: Text) -> Text
=
  var code = ""
  var past_dash = false
  for character in sku.chars()
    if character == "-"
      past_dash = true
    if not past_dash
      code = "{code}{character}"
  code

--- The stock after one week of sales. A shelf cannot sell more than it holds, so the stock
--- left is never more than the stock the week started with, and never less than that stock
--- minus the week's sales.
pub sell_week(stock: Units, sales: Units) -> Units
  ensures result <= stock
  ensures result + sales >= stock
=
  if stock >= sales then stock - sales else 0

--- The units to order at the end of a week: a batch when the stock is below the reorder
--- point, and nothing otherwise.
pub order_for(product: Product, stock: Units) -> Units
=
  if stock < product.reorder_at
    product.batch
  else
    0

--- One week of the plan: its number, the units it sells, the units left after its sales,
--- and the units ordered at its end.
kind Week
  number: Int
  sold: Units
  left: Units
  order: Units

--- The week numbered `number`, which starts with `stock` units: it sells, then orders. Every
--- loop over the weeks calls it, so the rule for one week is written once.
pub next_week(product: Product, stock: Units, number: Int) -> Week
  ensures result.sold + result.left == stock
  ensures result.sold <= product.weekly_sales
=
  const left: Units = sell_week(stock, sales: product.weekly_sales)
  Week(number: number, sold: stock - left, left: left, order: order_for(product, stock: left))

--- The stock at the end of `weeks` weeks. Each week sells, then the week's order arrives.
pub stock_after(product: Product, weeks: Int) -> Units
=
  var stock: Units = product.on_hand
  for number in 1..weeks
    const week = next_week(product, stock: stock, number: number)
    stock = week.left + week.order
  stock

--- The units ordered over `weeks` weeks.
pub units_ordered(product: Product, weeks: Int) -> Units
=
  var stock: Units = product.on_hand
  var ordered: Units = 0
  for number in 1..weeks
    const week = next_week(product, stock: stock, number: number)
    ordered = ordered + week.order
    stock = week.left + week.order
  ordered

--- How many of the `weeks` weeks sell fewer units than the product's weekly sales: the weeks
--- that start with too few.
pub weeks_short(product: Product, weeks: Int) -> Int
=
  var stock: Units = product.on_hand
  var short = 0
  for number in 1..weeks
    const week = next_week(product, stock: stock, number: number)
    if week.sold < product.weekly_sales
      short = short + 1
    stock = week.left + week.order
  short

--- One line of the plan: the week, the units left after its sales, and its order, if any.
pub plan_line(week: Week) -> Text
=
  if week.order > 0
    "  week {week.number}: {week.left} left, order {week.order}"
  else
    "  week {week.number}: {week.left} left"

--- Prints the plan of one product, week by week, then its totals.
print_plan(product: Product, weeks: Int) -> Unit
  uses @console: Console[print]
=
  @console.print("{product.sku}, {department(product.sku)}")
  var stock: Units = product.on_hand
  for number in 1..weeks
    const week = next_week(product, stock: stock, number: number)
    @console.print(plan_line(week))
    stock = week.left + week.order
  const ordered = units_ordered(product, weeks: weeks)
  const short = weeks_short(product, weeks: weeks)
  @console.print("  {ordered} units ordered, {short} weeks short")

--- Prints the restock plan of the next four weeks.
pub main() -> Unit
  uses @console: Console[print]
=
  const weeks = 4
  @console.print("Restock plan, {weeks} weeks")
  print_plan(lamp(), weeks: weeks)
  print_plan(rug(), weeks: weeks)
  print_plan(desk(), weeks: weeks)

test "a department is the part of the SKU before its dash"
  do department("LAMP-01")
  expect result == "LAMP"

test "a SKU without a dash is its own department"
  do department("GIFTCARD")
  expect result == "GIFTCARD"

test "a week sells its sales from the stock"
  do sell_week(9, sales: 5)
  expect result == 4

test "a shelf cannot sell more than it holds"
  do sell_week(3, sales: 5)
  expect result == 0

test "a stock below the reorder point orders a batch"
  do order_for(lamp(), stock: 4)
  expect result == 10

test "a stock at the reorder point orders nothing"
  do order_for(lamp(), stock: 6)
  expect result == 0

test "a week that runs short sells what the shelf holds, then orders"
  do next_week(rug(), stock: 1, number: 3)
  expect result == Week(number: 3, sold: 1, left: 0, order: 4)

test "a plan of no weeks leaves the stock as it is"
  do stock_after(lamp(), weeks: 0)
  expect result == 14

test "the lamp ends four weeks with 14 units"
  do stock_after(lamp(), weeks: 4)
  expect result == 14

test "the lamp orders two batches in four weeks"
  do units_ordered(lamp(), weeks: 4)
  expect result == 20

test "the lamp is never short"
  do weeks_short(lamp(), weeks: 4)
  expect result == 0

test "the desk is short every week"
  do weeks_short(desk(), weeks: 4)
  expect result == 4

test "a week with an order says how many units"
  do plan_line(Week(number: 2, sold: 5, left: 4, order: 10))
  expect result == "  week 2: 4 left, order 10"
```

## 9.6 Testing it

### The single steps and their edges

The functions with no loop get a test for each side of their choice, and one week gets a test where it runs short:

```una include="day-to-day/src/restock.una#L152-L170" title="day-to-day/src/restock.una" caption="selling, ordering and one week"
test "a week sells its sales from the stock"
  do sell_week(9, sales: 5)
  expect result == 4

test "a shelf cannot sell more than it holds"
  do sell_week(3, sales: 5)
  expect result == 0

test "a stock below the reorder point orders a batch"
  do order_for(lamp(), stock: 4)
  expect result == 10

test "a stock at the reorder point orders nothing"
  do order_for(lamp(), stock: 6)
  expect result == 0

test "a week that runs short sells what the shelf holds, then orders"
  do next_week(rug(), stock: 1, number: 3)
  expect result == Week(number: 3, sold: 1, left: 0, order: 4)
```

`sell_week` is tested where the stock is enough and where it is not. `order_for` is tested just below the reorder point and exactly at it, where nothing is ordered: the edge where a `<` written as `<=` would be caught. The rug's week starts with 1 unit: it sells that one, leaves 0, and orders a batch. The `ensures` need no test of their own: they are proven for every stock. They are weaker than the body, though: a `sell_week` that kept the whole stock when it is short would still meet them, and the test of a short shelf is what catches it.

### The loops, with no weeks and with many

A loop gets a test where it runs no turn, and tests where it runs several:

```una include="day-to-day/src/restock.una#L172-L190" title="day-to-day/src/restock.una" caption="the loops"
test "a plan of no weeks leaves the stock as it is"
  do stock_after(lamp(), weeks: 0)
  expect result == 14

test "the lamp ends four weeks with 14 units"
  do stock_after(lamp(), weeks: 4)
  expect result == 14

test "the lamp orders two batches in four weeks"
  do units_ordered(lamp(), weeks: 4)
  expect result == 20

test "the lamp is never short"
  do weeks_short(lamp(), weeks: 4)
  expect result == 0

test "the desk is short every week"
  do weeks_short(desk(), weeks: 4)
  expect result == 4
```

The plan of 0 weeks checks the first value of the accumulator, which is the whole answer when the range is empty. The others pin the results of four weeks. The verifier proves that each result is a `Units`; it does not prove that the lamp ends with 14 units, since that depends on the number of turns. A test states it. `department` gets one test with a dash and one without, so the flag is tested both ways.

### Running the tests

In the `day-to-day` directory, `una test .` checks the package, then runs the tests:

```text include="day-to-day/expected/commands/test.txt#L2-L16"
test restock "a department is the part of the SKU before its dash" ... ok
test restock "a SKU without a dash is its own department" ... ok
test restock "a week sells its sales from the stock" ... ok
test restock "a shelf cannot sell more than it holds" ... ok
test restock "a stock below the reorder point orders a batch" ... ok
test restock "a stock at the reorder point orders nothing" ... ok
test restock "a week that runs short sells what the shelf holds, then orders" ... ok
test restock "a plan of no weeks leaves the stock as it is" ... ok
test restock "the lamp ends four weeks with 14 units" ... ok
test restock "the lamp orders two batches in four weeks" ... ok
test restock "the lamp is never short" ... ok
test restock "the desk is short every week" ... ok
test restock "a week with an order says how many units" ... ok

13 tests: 13 passed, 0 failed
```

Each test names what it shows, so a failing line of the report says which rule broke. The tests leave out `print_plan` and `main`, which print. They check only what the tested functions give back, and a test of a function that prints needs a stand-in for the console, which [section 14.3](/learn/testing/#s14-3) shows.

## 9.7 Common mistakes

Each mistake is a small change to `day-to-day/src/restock.una`, followed by what `una check .` reports.

### Assigning a `const` (U2019)

:::mistake
Declare the accumulator of `stock_after` with `const`:

```diff include="day-to-day..mistakes/1:src/restock.una" context="1"
--- a/src/restock.una
+++ b/src/restock.una
@@ -81,3 +81,3 @@
 =
-  var stock: Units = product.on_hand
+  const stock: Units = product.on_hand
   for number in 1..weeks
```

```text include="mistakes/1/expected/rendered.txt#L1-L9"
[U2019] Error: `stock` is not editable; declare it `var stock`, or the parameter `edit stock`
    ╭─[ src/restock.una:85:5 ]
    │
 85 │     stock = week.left + week.order
    │     ──┬──
    │       ╰──── `stock` is not editable; declare it `var stock`, or the parameter `edit stock`
    │
    │ Note: run `una explain U2019` for an explanation
────╯
```

*Why:* a name declared with `const` holds one value for good, and only a name declared `var` can be assigned. The loop assigns `stock` once in its body, and the diagnostic is at that assignment. The marks point at the name on the left of the assignment.

*Fix:* `var stock: Units = product.on_hand`, as the message says. See [U2019](/docs/errors/U2019/).
:::

### A second `const` inside the loop (U1002)

:::mistake
Make the running total of `units_ordered` a new `const` inside the body:

```diff include="day-to-day..mistakes/2:src/restock.una" context="1"
--- a/src/restock.una
+++ b/src/restock.una
@@ -94,3 +94,3 @@
     const week = next_week(product, stock: stock, number: number)
-    ordered = ordered + week.order
+    const ordered = ordered + week.order
     stock = week.left + week.order
```

```text include="mistakes/2/expected/rendered.txt#L1-L13"
[U1002] Error: `ordered` is already bound in this scope; a local cannot rebind another
    ╭─[ src/restock.una:95:11 ]
    │
 92 │   var ordered: Units = 0
    │       ───┬───
    │          ╰───── first defined here
    │
 95 │     const ordered = ordered + week.order
    │           ───┬───
    │              ╰───── `ordered` is already bound in this scope; a local cannot rebind another
    │
    │ Note: run `una explain U1002` for an explanation
────╯
```

*Why:* the body is a block nested in the function's body, where `ordered` is already a name, and Una lets no name shadow another. The diagnostic marks both: where `ordered` was first defined, and the new `const`. Had it been allowed, the new `ordered` would be gone at the end of the turn, and the function would give back 0.

*Fix:* assign the name the loop carries, `ordered = ordered + week.order`, without `const`. See [U1002](/docs/errors/U1002/).
:::

### Walking a text without `chars` (U2001)

:::mistake
Walk the SKU itself in `department`:

```diff include="day-to-day..mistakes/3:src/restock.una" context="1"
--- a/src/restock.una
+++ b/src/restock.una
@@ -36,3 +36,3 @@
   var past_dash = false
-  for character in sku.chars()
+  for character in sku
     if character == "-"
```

```text include="mistakes/3/expected/rendered.txt#L1"
[U2001] Error: expected `List[_]`, found `Text`
```

*Why:* a `for` loop walks a range or a list. A text is neither, so the checker reports the type it expected after `in`, a list, `List[_]`, where `_` stands for any type of element, and the type it found, `Text`. The marks point at `sku`, after `in`.

*Fix:* walk `sku.chars()`, the list of the characters of the text. See [U2001](/docs/errors/U2001/).
:::

### An accumulator without its refined type (U5002)

:::mistake
Leave the type out of `ordered`, in `units_ordered`:

```diff include="day-to-day..mistakes/4:src/restock.una" context="1"
--- a/src/restock.una
+++ b/src/restock.una
@@ -91,3 +91,3 @@
   var stock: Units = product.on_hand
-  var ordered: Units = 0
+  var ordered = 0
   for number in 1..weeks
```

```text include="mistakes/4/expected/rendered.txt#L1"
[U5002] Error: refinement `result >= 0` could not be proven (the loop forgets every fact about `ordered` but the refinements of its type, so the counterexample sets `ordered` freely; guard the use with an `if`, or move the update into a helper with an `edit` parameter whose `ensures` states what the use needs)
```

*Why:* without the annotation, `ordered` is a plain `Int`, the type of its first value. The verifier checks the body once for any turn and keeps, about `ordered`, only the refinements of its type: none. So after the loop, `ordered` could be negative as far as it knows, and the result of the function, a `Units`, is not proven. The code is right; the proof is missing.

*Fix:* `var ordered: Units = 0`. Each assignment then proves that `ordered` stays a `Units`, and the fact survives the loop. See [U5002](/docs/errors/U5002/).
:::

### A subtraction that can go below zero (U5001)

:::mistake
Sell the week's units in `next_week` without `sell_week`:

```diff include="day-to-day..mistakes/5:src/restock.una" context="1"
--- a/src/restock.una
+++ b/src/restock.una
@@ -75,3 +75,3 @@
 =
-  const left: Units = sell_week(stock, sales: product.weekly_sales)
+  const left: Units = stock - product.weekly_sales
   Week(number: number, sold: stock - left, left: left, order: order_for(product, stock: left))
```

```text include="mistakes/5/expected/rendered.txt#L1-L10,L12,L18"
[U5001] Error: refinement `(stock - product.weekly_sales) >= 0` is refuted
    ╭─[ src/restock.una:76:23 ]
    │
  7 │ kind Units = Int where it >= 0
    │                        ───┬───
    │                           ╰───── where clause
    │
 76 │   const left: Units = stock - product.weekly_sales
    │                       ──────────────┬─────────────
    │                                     ╰─────────────── refinement `(stock - product.weekly_sales) >= 0` is refuted
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `(stock - product.weekly_sales) >= 0` does not hold
    │ Note 2: counterexample: left = -1, product = Product#0, product.weekly_sales = 1, stock = 0
```

*Why:* `left` is a `Units`, so the value it is given must not be negative. A shelf that holds fewer units than a week's sales would end the week below zero, and the counterexample is such a shelf: `stock = 0` and `product.weekly_sales = 1`. `left = -1` is the value the subtraction would give. This rule really breaks, so it is U5001, refuted.

*Fix:* sell with `sell_week`, whose guard gives 0 when the stock is short. See [U5001](/docs/errors/U5001/).
:::

### Counting the weeks with `while` (U0103)

:::mistake
Count the weeks of `stock_after` by hand, with a `while` loop:

```diff include="day-to-day..mistakes/6:src/restock.una" context="1"
--- a/src/restock.una
+++ b/src/restock.una
@@ -82,5 +82,7 @@
   var stock: Units = product.on_hand
-  for number in 1..weeks
+  var number = 1
+  while number <= weeks
     const week = next_week(product, stock: stock, number: number)
     stock = week.left + week.order
+    number = number + 1
   stock
```

```text include="mistakes/6/expected/rendered.txt#L1"
[U0103] Error: `while` is not a keyword in Una; use `for` or recursion
```

*Why:* Una has no `while`. A `for` loop walks a range or a list whose length is known before the first turn, so a reader sees how far each one can go. The message names the two ways Una repeats work, `for` and recursion. Here the number of weeks is known before the loop starts, so `for` fits, and its loop variable numbers the weeks with no assignment.

*Fix:* `for number in 1..weeks`, as in the program. See [U0103](/docs/errors/U0103/).
:::

## 9.8 Exercises

The exercises come with the chapter's download, `09-loops.tar.gz`, which holds every package of this chapter. Each exercise starts from `exercises/N/start`: the day-to-day program with the exercise's tests added, and a stub of the function to write, whose body gives back a placeholder. `una test .` fails there until the exercise is done. Run `una check .` as you go, and `una test .` until every test passes.

### Exercise 1: the units sold

::::exercise
Write `units_sold`, the units the shelf really sells over the weeks of the plan. A week sells the product's weekly sales when the shelf holds that many, and only what it holds otherwise, so a shelf that runs short sells less than customers ask for. The start package has the stub and two tests:

```una include="exercises/1/start/src/restock.una#units_sold" title="exercises/1/start/src/restock.una"
--- The units the shelf sells over `weeks` weeks: each week sells the product's weekly sales,
--- or the whole stock when it holds fewer, and the week's order arrives after its sales.
pub units_sold(product: Product, weeks: Int) -> Units = 0
```

```una include="exercises/1/start/src/restock.una#L200-L208" title="exercises/1/start/src/restock.una"
test "a shelf that runs short in its third week sells 9 of the 12 units asked for"
  do units_sold(Product(sku: "VASE-03", on_hand: 7, weekly_sales: 3, reorder_at: 1, batch: 2),
    weeks: 4
  )
  expect result == 9

test "no weeks, no sales"
  do units_sold(lamp(), weeks: 0)
  expect result == 0
```

:::hint
*Hint:* walk the weeks as `units_ordered` does, with `next_week` and the same `stock` accumulator, and add each week's `sold` to a second accumulator that starts at 0. The result is a `Units`, so give that accumulator the type, or the loop forgets that it is never negative.
:::

Check your answer with `una test .`. On the start package it reports:

```text include="exercises/1/start/expected/commands/test.txt#L15-L20"
test restock "a shelf that runs short in its third week sells 9 of the 12 units asked for" ... FAILED
  src/restock.una:204: expect result == 9
  it is false, with `result` = `0`
test restock "no weeks, no sales" ... ok

15 tests: 14 passed, 1 failed
```

:::answer Answer (*check, run, test*; `exercises/1/answer`).
A sum over the weeks, whose term depends on the stock that the weeks before left:

```diff include="exercises/1/start..exercises/1/answer:src/restock.una" context="1" title="src/restock.una"
--- a/src/restock.una
+++ b/src/restock.una
@@ -113,3 +113,11 @@
 --- or the whole stock when it holds fewer, and the week's order arrives after its sales.
-pub units_sold(product: Product, weeks: Int) -> Units = 0
+pub units_sold(product: Product, weeks: Int) -> Units
+=
+  var stock: Units = product.on_hand
+  var sold: Units = 0
+  for number in 1..weeks
+    const week = next_week(product, stock: stock, number: number)
+    sold = sold + week.sold
+    stock = week.left + week.order
+  sold
 
```

The vase of the first test starts with 7 units and sells 3 a week. It sells 3 in each of the first two weeks and keeps 1, at its reorder point, so it orders nothing. The third week sells that last unit, and the order of 2 that follows is all the fourth week can sell: 3 + 3 + 1 + 2 = 9 units, not 12. `next_week` already knows what a short week sells, so the answer adds `week.sold` and writes no rule of its own. The empty range of 0 weeks runs no turn, so `sold` keeps 0, and the second test passes with no special case.
:::
::::

### Exercise 2: how many orders

::::exercise
Write `orders_placed`, the number of weeks that end with an order, and add it to the last line of each product's plan, so that it reads `20 units ordered in 2 orders, 0 weeks short`. The start package has the stub and two tests:

```una include="exercises/2/start/src/restock.una#orders_placed" title="exercises/2/start/src/restock.una"
--- How many of the `weeks` weeks end with an order.
pub orders_placed(product: Product, weeks: Int) -> Int = 0
```

```una include="exercises/2/start/src/restock.una#L199-L205" title="exercises/2/start/src/restock.una"
test "the lamp orders in two of four weeks"
  do orders_placed(lamp(), weeks: 4)
  expect result == 2

test "the desk orders every week"
  do orders_placed(desk(), weeks: 4)
  expect result == 4
```

:::hint
*Hint:* walk the weeks as `units_ordered` does, with `next_week` and the same `stock` accumulator, and count, in a second accumulator, the weeks whose order is above 0. In `print_plan`, name the count with a `const`, as `ordered` and `short` are, and put it in the text.
:::

Check your answer with `una test .`, then `una run .` for the new totals.

:::answer Answer (*check, run, test*; `exercises/2/answer`).
A count inside the walk of the weeks, and one more value on the last line:

```diff include="exercises/2/start..exercises/2/answer:src/restock.una" context="1" title="src/restock.una"
--- a/src/restock.una
+++ b/src/restock.una
@@ -112,3 +112,12 @@
 --- How many of the `weeks` weeks end with an order.
-pub orders_placed(product: Product, weeks: Int) -> Int = 0
+pub orders_placed(product: Product, weeks: Int) -> Int
+=
+  var stock: Units = product.on_hand
+  var orders = 0
+  for number in 1..weeks
+    const week = next_week(product, stock: stock, number: number)
+    if week.order > 0
+      orders = orders + 1
+    stock = week.left + week.order
+  orders
 
@@ -134,3 +143,4 @@
   const short = weeks_short(product, weeks: weeks)
-  @console.print("  {ordered} units ordered, {short} weeks short")
+  const orders = orders_placed(product, weeks: weeks)
+  @console.print("  {ordered} units ordered in {orders} orders, {short} weeks short")
 
```

The stock must still be followed, since whether a week orders depends on what the weeks before left; `next_week` decides it, as it does for the plan. The count is a plain `Int`, since its result needs no fact.
:::
::::

### Exercise 3: the lowest stock

::::exercise
Write `lowest_stock`, the fewest units the shelf holds after a week's sales over the plan. With no weeks, it is the stock today. The stub gives back the stock today, which passes only the last of its three tests:

```una include="exercises/3/start/src/restock.una#lowest_stock" title="exercises/3/start/src/restock.una"
--- The fewest units the shelf holds after a week's sales, over `weeks` weeks: the stock
--- today when there are no weeks.
pub lowest_stock(product: Product, weeks: Int) -> Units = product.on_hand
```

```una include="exercises/3/start/src/restock.una#L200-L210" title="exercises/3/start/src/restock.una"
test "the lamp's shelf gets down to 4 units"
  do lowest_stock(lamp(), weeks: 4)
  expect result == 4

test "the desk's shelf runs empty"
  do lowest_stock(desk(), weeks: 4)
  expect result == 0

test "with no weeks, the lowest stock is the stock today"
  do lowest_stock(rug(), weeks: 0)
  expect result == 3
```

:::hint
*Hint:* two accumulators: the stock, as in `units_ordered`, and the lowest value seen so far, which starts at the stock today. Look at each week's `left`, the stock after its sales and before its order arrives. The result is a `Units`, so the lowest value needs that type, and every value you assign it must be a `Units` too.
:::

Check your answer with `una test .`. On the start package it reports:

```text include="exercises/3/start/expected/commands/test.txt#L15-L23"
test restock "the lamp's shelf gets down to 4 units" ... FAILED
  src/restock.una:202: expect result == 4
  it is false, with `result` = `14`
test restock "the desk's shelf runs empty" ... FAILED
  src/restock.una:206: expect result == 0
  it is false, with `result` = `2`
test restock "with no weeks, the lowest stock is the stock today" ... ok

16 tests: 14 passed, 2 failed
```

:::answer Answer (*check, run, test*; `exercises/3/answer`).
Keep the lowest value in a `Units` accumulator, and lower it when a week's `left` is below it:

```diff include="exercises/3/start..exercises/3/answer:src/restock.una" context="1" title="src/restock.una"
--- a/src/restock.una
+++ b/src/restock.una
@@ -113,3 +113,12 @@
 --- today when there are no weeks.
-pub lowest_stock(product: Product, weeks: Int) -> Units = product.on_hand
+pub lowest_stock(product: Product, weeks: Int) -> Units
+=
+  var stock: Units = product.on_hand
+  var lowest: Units = product.on_hand
+  for number in 1..weeks
+    const week = next_week(product, stock: stock, number: number)
+    if week.left < lowest
+      lowest = week.left
+    stock = week.left + week.order
+  lowest
 
```

`lowest = week.left` proves itself, since `left` is a `Units`. A week's `left` comes before its order arrives, so the lamp's lowest is 4, and not 14.
:::
::::

## 9.9 Recap and reference

### With your agent

:::agents
The loop for this chapter: `una --json check .`, then `una test .`. No diagnostic of this chapter carries an edit, so `una fix .` changes nothing here and the agent writes every change. U2019's message names the fix, and U5002's says which fact the loop forgot.

A rule to paste into the agent's instructions: *`for` walks `a..b` (end included), `a..<b` (end left out), `t.chars()` or `t.split(on: s)`; a name a loop changes is `var`, declared before it, with a refined type when the code after the loop needs its fact.*

Not for the agent to decide alone:

- The value a guard gives where an update would break its type. In [A subtraction that can go below zero](#a-subtraction-that-can-go-below-zero-u5001), `sell_week` gives 0 when the stock is short: the plan's answer for an empty shelf.
- A refinement dropped or widened so that an assignment checks, such as `where it >= 0` on `Units`: the code after the loop loses the fact.

What you review: the refined type of each `var` a loop changes, each guard against its counterexample, and the tests for no weeks and for many ([section 9.6](#s9-6)). `una report .` counts the obligations proven, refuted and unknown. U2019, as the agent reads it in `una --json check .`:

```json include="mistakes/1/expected/commands/json.txt#L2"
{"schema":"una.diagnostics/1","diagnostics":[{"schema":"una.diagnostic/1","code":"U2019","severity":"error","domain":"types","message":"`stock` is not editable; declare it `var stock`, or the parameter `edit stock`","primary":{"file":"src/restock.una","start":{"line":85,"col":5},"end":{"line":85,"col":10}},"related":[],"repairs":[],"explain":"una explain U2019"}],"fixable":0}
```
:::

### Recap

:::recap
- `a..b` includes `b`, `a..<b` leaves it out, and a range whose start is above its end runs no turn.
- Walk a text with `text.chars()` or `text.split(on: s)`, never the text itself.
- The range is fixed before the first turn, there is no `while`, `stop` ends a loop, and `skip` ends a turn.
- Declare an accumulator before its loop with `var`, at the value for no turn, and change it by assignment.
- A `const` and the loop variable are never assigned, and no name shadows another.
- The verifier checks a body once for any turn, and keeps only the refined types of the names the loop changes.
- Give an accumulator a refined type, `var total: Units = 0`, when the code after the loop needs its fact.
- With no limit known in advance, use `for until c decreases m`; to run until stopped, `for ever` in a `diverges` function, tested with `stop after N`.
:::

### Reference

:::reference
- Construct pages: [`for`](/docs/language/control-flow/for/), [`stop`, `skip`, `for until` and `for ever`](/docs/language/control-flow/for-ever/), [`var`, written `let edit` before edition `0.5`](/docs/language/control-flow/let-edit/), [refined kinds and `where`](/docs/language/types/where/), [`requires`](/docs/language/functions/requires/), [what the verifier proves](/docs/language/verification/), [`test`](/docs/language/examples/test/)
- Standard library: [the prelude](/docs/std/) (`is_digits`, `trim`), [text](/docs/std/text/) (`chars`, `split`, `slice`)
- Diagnostics: [U0101](/docs/errors/U0101/), [U0103](/docs/errors/U0103/), [U1002](/docs/errors/U1002/), [U2001](/docs/errors/U2001/), [U2019](/docs/errors/U2019/), [U2028](/docs/errors/U2028/), [U2034](/docs/errors/U2034/), [U2040](/docs/errors/U2040/), [U3027](/docs/errors/U3027/), [U5001](/docs/errors/U5001/), [U5002](/docs/errors/U5002/)
- Specification: [memory model: editable bindings and loops](/docs/spec/17-memory-model/), [verification](/docs/spec/12-verification/), [text](/docs/spec/22-text/), [standard library](/docs/spec/14-standard-library/), [long-running programs](/docs/spec/26-long-running-programs/)
:::
