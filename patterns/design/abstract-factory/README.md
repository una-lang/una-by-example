---
pattern: 1
title: Abstract factory
summary: Several related parts must come from the same family, such as the conventions of one locale, and code should not mix parts of two families.
editions: ["0.5"]
codes: [U3011, U5001]
---

# Abstract factory

The family is one capability with an operation per part, and each family is one handler of it: installing it gives every part at once, and a handler that leaves a part out is refused.

## The problem

An invoicing tool prints a page for each customer: the date the invoice is due, and the month around it as a calendar. How both are written depends on where the customer is. In the United States the week starts on Sunday and a date reads 12/24/2026; in the United Kingdom the week starts on Monday and the date reads 24/12/2026; in ISO 8601 it is 2026-12-24. The calendar code should not know any of these places, and a page should never start its weeks the British way and write its dates the American way.

## How it works

An abstract factory gives a family of related parts through one interface, and each family is one implementation of it. Code that uses the parts asks the factory for each one and never names a family, so it cannot take one part from one family and the next from another. Adding a family means writing one implementation; adding a part means changing the interface and every family. Reach for it when several parts must agree with each other, such as the conventions of one place. When only one part varies, [Factory method](/patterns/design/factory-method/) or [Strategy](/patterns/design/strategy/) is enough.

The program prints the same page three times, each time with one `Locale` handler in force, and every part of the page comes from that handler:

```mermaid
flowchart TD
    accTitle: main calls page three times, each with one Locale handler installed. page asks the handler for the date, and month_view asks the same handler for the first weekday and the weekday names
    M["main"] -->|"with @locale = one handler, three times"| P["page(2026, month: 12, due: 24)"]
    P -->|"@locale.date(year, month, day: due)"| H
    P --> V["month_view(year, month)"]
    V -->|"@locale.first_weekday()"| H
    V -->|"@locale.weekday_name, once for each of 7 columns"| H
    H{"Locale handler in force"}
    H -->|"united_states()"| US["weeks from Su, first_weekday 0, due 12/24/2026"]
    H -->|"united_kingdom()"| UK["weeks from Mo, first_weekday 1, due 24/12/2026"]
    H -->|"iso_8601()"| ISO["weeks from Mo, first_weekday 1, due 2026-12-24"]
```

The textbook form has a factory object that makes product objects; here there is no factory value and no product values, and the parts are the answers of the handler's operations.

## Una's form

The family is a capability with one operation for each part a page needs from it. The week's first day carries a promise, since the calendar computes columns from it, and a weekday name is asked for only for a weekday from 0 to 6:

```una include="program/src/calendar.una#Locale"
--- The conventions of one place for writing dates: one handler of it gives all of them, so
--- the parts of a calendar always come from the same place.
pub capability Locale
  --- The weekday a week starts on: 0 for Sunday to 6 for Saturday.
  op first_weekday() -> Int
    ensures 0 <= result and result < 7
  --- The short name of a weekday, two letters wide.
  op weekday_name(weekday: Int) -> Text
    requires 0 <= weekday and weekday < 7
  --- A date written out in full.
  op date(year: Int, month: Int, day: Int) -> Text
```

A family is a handler that gives every operation. Una checks that a handler implements every operation of its capability, so a family cannot come with a part missing:

```una include="program/src/calendar.una#united_kingdom"
--- Weeks from Monday, and dates as day/month/year.
handler united_kingdom() for Locale
  op first_weekday() = 1
  op weekday_name(weekday) = english_name(weekday)
  op date(year, month, day) = "{two_digits(day)}/{two_digits(month)}/{year}"
```

The calendar names the parts it uses in its header and never names a place. Whoever calls it installs one family with `with`, and every part the calendar asks for comes from that family. There is no second binding to take a part from, so the parts cannot be mixed by accident. [Capabilities](/learn/capabilities/) and [contracts](/learn/contracts/) are the chapters behind this page.

Una has no classes, so there is no factory object to hand around and no product objects that it makes. When the products are behavior, as here, the operations of the capability are the products. The [Strategy](/patterns/design/strategy/) page shows a capability with one operation; an abstract factory is the same form with several operations that belong together.

## The program

```una title="program/src/calendar.una" verified="check, run, test" include="program/src/calendar.una"
module calendar

--- The days from 0000-03-01 to 1970-01-01, in the count of eras that starts in March.
const epoch_shift: Int = 719468

--- The days of one era of 400 years of the Gregorian calendar.
const days_per_era: Int = 146097

--- 1970-01-01 was a Thursday. Weekdays count from Sunday, 0, to Saturday, 6.
const thursday: Int = 4

--- The conventions of one place for writing dates: one handler of it gives all of them, so
--- the parts of a calendar always come from the same place.
pub capability Locale
  --- The weekday a week starts on: 0 for Sunday to 6 for Saturday.
  op first_weekday() -> Int
    ensures 0 <= result and result < 7
  --- The short name of a weekday, two letters wide.
  op weekday_name(weekday: Int) -> Text
    requires 0 <= weekday and weekday < 7
  --- A date written out in full.
  op date(year: Int, month: Int, day: Int) -> Text

--- Weekday names from Sunday on, two letters wide.
const english_days: List[Text] = ["Su", "Mo", "Tu", "We", "Th", "Fr", "Sa"]

--- The name of a weekday the list does not hold. No call reaches it: the verifier must show
--- that every read of `english_days` is in range.
no_name(weekday: Int) -> Text
  requires false
=
  "??"

--- The short name of a weekday from the list.
english_name(weekday: Int) -> Text
  requires 0 <= weekday and weekday < 7
=
  when english_days.at(index: weekday)
    is Some(name) -> name
    is None -> no_name(weekday)

--- A number written with two digits.
two_digits(n: Int) -> Text = if n < 10 then "0{n}" else "{n}"

--- A day of the month right-aligned in two characters.
cell(day: Int) -> Text = if day < 10 then " {day}" else "{day}"

--- Weeks from Sunday, and dates as month/day/year.
handler united_states() for Locale
  op first_weekday() = 0
  op weekday_name(weekday) = english_name(weekday)
  op date(year, month, day) = "{month}/{day}/{year}"

--- Weeks from Monday, and dates as day/month/year.
handler united_kingdom() for Locale
  op first_weekday() = 1
  op weekday_name(weekday) = english_name(weekday)
  op date(year, month, day) = "{two_digits(day)}/{two_digits(month)}/{year}"

--- ISO 8601: weeks from Monday, and dates as year-month-day.
handler iso_8601() for Locale
  op first_weekday() = 1
  op weekday_name(weekday) = english_name(weekday)
  op date(year, month, day) = "{year}-{two_digits(month)}-{two_digits(day)}"

--- The days since 1970-01-01 of a date of the Gregorian calendar, counted in eras of 400 years
--- of years that start in March (the method known as `days_from_civil`).
pub days_from_civil(year: Int in 1..9999, month: Int in 1..12, day: Int in 1..31) -> Int
=
  const y = if month <= 2 then year - 1 else year
  const era = y / 400
  const year_of_era = y - era * 400
  const month_from_march = (month + 9) mod 12
  const day_of_year = (153 * month_from_march + 2) / 5 + day - 1
  const day_of_era = year_of_era * 365 + year_of_era / 4 - year_of_era / 100 + day_of_year
  era * days_per_era + day_of_era - epoch_shift

--- The weekday of a day counted from 1970-01-01.
pub weekday(days: Int) -> Int
  ensures 0 <= result and result < 7
=
  (days + thursday) mod 7

--- The days of a month: 28 or 29 in February, and otherwise 31 and 30 by turns, with July and
--- August both 31.
pub days_in_month(year: Int, month: Int in 1..12) -> Int
  ensures 28 <= result and result <= 31
=
  if month == 2
    const leap = year mod 4 == 0 and (year mod 100 != 0 or year mod 400 == 0)
    if leap then 29 else 28
  else
    30 + (month + month / 8) mod 2

--- The column of a weekday, in a week that starts on `first`.
pub column(weekday: Int, first: Int) -> Int
  requires 0 <= weekday and weekday < 7 and 0 <= first and first < 7
  ensures 0 <= result and result < 7
=
  (weekday - first + 7) mod 7

--- A month as a grid of weeks, in the conventions of whichever locale is in force.
pub month_view(year: Int in 1..9999, month: Int in 1..12) -> List[Text]
  uses @locale: Locale[first_weekday, weekday_name]
=
  const first = @locale.first_weekday()
  var header: List[Text] = []
  for k in 0..<7
    const name = @locale.weekday_name((first + k) mod 7)
    header = header.append(item: name)
  var lines = [header.join(separator: " ")]
  const start = column(weekday(days_from_civil(year, month, day: 1)), first)
  var row: List[Text] = []
  for blank in 0..<start
    row = row.append(item: "  ")
  for day in 1..days_in_month(year, month)
    row = row.append(item: cell(day))
    if (start + day) mod 7 == 0
      lines = lines.append(item: row.join(separator: " "))
      row = []
  if row.len > 0
    lines = lines.append(item: row.join(separator: " "))
  lines

--- A page for one month: when an invoice is due, and the month around it, all in the
--- conventions of one locale.
pub page(year: Int in 1..9999, month: Int in 1..12, due: Int in 1..31) -> List[Text]
  uses @locale: Locale[first_weekday, weekday_name, date]
=
  const written = @locale.date(year, month, day: due)
  var lines = ["invoice due {written}"]
  const grid = month_view(year, month)
  for line in grid
    lines = lines.append(item: line)
  lines

pub main() -> Unit
  uses @console: Console[print]
=
  const us = page(2026, month: 12, due: 24) with @locale = united_states()
  const uk = page(2026, month: 12, due: 24) with @locale = united_kingdom()
  const international = page(2026, month: 12, due: 24) with @locale = iso_8601()
  for lines in [us, uk, international]
    for line in lines
      @console.print(line)
    @console.print("")

test "1970-01-01 is day zero"
  do days_from_civil(1970, month: 1, day: 1)
  expect result == 0

test "2000-01-01 was a Saturday"
  do weekday(days_from_civil(2000, month: 1, day: 1))
  expect result == 6

test "February has 29 days in a leap year, and 1900 was not one"
  do [days_in_month(2024, month: 2), days_in_month(1900, month: 2), days_in_month(2000, month: 2)]
  expect result == [29, 28, 29]

test "the months alternate, with July and August both long"
  do [days_in_month(2026, month: 6), days_in_month(2026, month: 7), days_in_month(2026, month: 8),
    days_in_month(2026, month: 9)
  ]
  expect result == [30, 31, 31, 30]

test "a week from Monday puts Sunday in the last column"
  do column(0, first: 1)
  expect result == 6

test "a date in the United States is month first"
  given @locale = united_states()
  do page(2026, month: 1, due: 5).first()
  expect result == Some("invoice due 1/5/2026")

test "a date in ISO 8601 is year first, with two digits for month and day"
  given @locale = iso_8601()
  do page(2026, month: 1, due: 5).first()
  expect result == Some("invoice due 2026-01-05")
```

`una run .` prints the same page for three families:

```text include="program/expected/output.txt"
invoice due 12/24/2026
Su Mo Tu We Th Fr Sa
       1  2  3  4  5
 6  7  8  9 10 11 12
13 14 15 16 17 18 19
20 21 22 23 24 25 26
27 28 29 30 31

invoice due 24/12/2026
Mo Tu We Th Fr Sa Su
    1  2  3  4  5  6
 7  8  9 10 11 12 13
14 15 16 17 18 19 20
21 22 23 24 25 26 27
28 29 30 31

invoice due 2026-12-24
Mo Tu We Th Fr Sa Su
    1  2  3  4  5  6
 7  8  9 10 11 12 13
14 15 16 17 18 19 20
21 22 23 24 25 26 27
28 29 30 31

```

Three things to read in it:

- The date arithmetic is the same for every family. `days_from_civil` counts days from 1970-01-01 in eras of 400 years, with years that start in March so that the leap day falls at the end; `weekday` is that count modulo 7. `days_in_month` gives the length of a month by a formula, not a table: 30 plus one for every other month, the alternation shifting once at August.
- `column` places the first of the month under the right weekday for any first day of the week. It promises a column from 0 to 6, and its `requires` is proven at the call from the promises of `weekday` and `first_weekday`.
- `month_view` asks for two parts of the family and `page` for three. Each header lists exactly the parts its body uses.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test calendar "1970-01-01 is day zero" ... ok
test calendar "2000-01-01 was a Saturday" ... ok
test calendar "February has 29 days in a leap year, and 1900 was not one" ... ok
test calendar "the months alternate, with July and August both long" ... ok
test calendar "a week from Monday puts Sunday in the last column" ... ok
test calendar "a date in the United States is month first" ... ok
test calendar "a date in ISO 8601 is year first, with two digits for month and day" ... ok

7 tests: 7 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| Every family gives every part | proven | A rule of the checker: a handler implements every operation of its capability. |
| The parts of one page come from one family | by construction | One `with @locale` installs one handler for every operation that `page` and the functions it calls use. |
| Every family's week starts on a weekday from 0 to 6 | proven | The `ensures` of `first_weekday`, against each handler. |
| Every weekday name is read from inside the list | proven | `no_name` has `requires false`, so the verifier must show that the `None` arm of `english_name` is never reached: the list holds seven names, and the `requires` of `weekday_name` keeps the weekday from 0 to 6. `month_view` meets that `requires` by asking for `(first + k) mod 7`. |
| The first of the month lands in a column from 0 to 6 | proven | The `ensures` of `column`. Its `requires` is proven at the call from the promises of `weekday` and `first_weekday`. |
| A month has from 28 to 31 days | proven | The `ensures` of `days_in_month`. |
| The day count and the weekdays are those of the Gregorian calendar | tested | Tests for 1970-01-01, 2000-01-01, three Februaries and four months of 2026. |
| Each family writes the dates the way its place does | assumed | The conventions are written in the handlers, not checked against a standard. |

A family numbers Sunday the way ISO 8601 numbers it, 7:

```diff include="program..refused/1:src/calendar.una"
--- a/src/calendar.una
+++ b/src/calendar.una
@@ -47,7 +47,7 @@
 
 --- Weeks from Sunday, and dates as month/day/year.
 handler united_states() for Locale
-  op first_weekday() = 0
+  op first_weekday() = 7
   op weekday_name(weekday) = english_name(weekday)
   op date(year, month, day) = "{month}/{day}/{year}"
 
```

`una check .` answers with [U5001](/docs/errors/U5001/), at the handler. Every caller of `first_weekday` may rely on the promise, and `column` requires it: a family that breaks it is refused where it is written, not where a calendar is drawn with it.

```text include="refused/1/expected/rendered.txt"
[U5001] Error: postcondition of `first_weekday` is refuted
    ╭─[ src/calendar.una:50:24 ]
    │
 17 │     ensures 0 <= result and result < 7
    │             ─────────────┬────────────
    │                          ╰────────────── ensures clause
    │
 50 │   op first_weekday() = 7
    │                        ┬
    │                        ╰── postcondition of `first_weekday` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `0 <= result and result < 7` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-4a2c3336a6d7 (postcondition) is refuted: 0 <= result and result < 7
    │
    │ Note 2: counterexample: result = 7
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

A family that is not finished, with no way of writing a date:

```diff include="program..refused/2:src/calendar.una"
--- a/src/calendar.una
+++ b/src/calendar.una
@@ -62,6 +62,11 @@
   op first_weekday() = 1
   op weekday_name(weekday) = english_name(weekday)
   op date(year, month, day) = "{year}-{two_digits(month)}-{two_digits(day)}"
+
+--- Weeks from Monday. The way of writing a date is not written yet.
+handler australia() for Locale
+  op first_weekday() = 1
+  op weekday_name(weekday) = english_name(weekday)
 
 --- The days since 1970-01-01 of a date of the Gregorian calendar, counted in eras of 400 years
 --- of years that start in March (the method known as `days_from_civil`).
```

`una check .` answers with [U3011](/docs/errors/U3011/), at the handler, before anything installs it:

```text include="refused/2/expected/rendered.txt"
[U3011] Error: handler `australia` does not implement the operation `date` of `Locale`
    ╭─[ src/calendar.una:67:9 ]
    │
 67 │ handler australia() for Locale
    │         ────┬────
    │             ╰────── handler `australia` does not implement the operation `date` of `Locale`
    │
    │ Note: run `una explain U3011` for an explanation
────╯
```

A list of names that leaves out Saturday:

```diff include="program..refused/3:src/calendar.una"
--- a/src/calendar.una
+++ b/src/calendar.una
@@ -22,7 +22,7 @@
   op date(year: Int, month: Int, day: Int) -> Text
 
 --- Weekday names from Sunday on, two letters wide.
-const english_days: List[Text] = ["Su", "Mo", "Tu", "We", "Th", "Fr", "Sa"]
+const english_days: List[Text] = ["Su", "Mo", "Tu", "We", "Th", "Fr"]
 
 --- The name of a weekday the list does not hold. No call reaches it: the verifier must show
 --- that every read of `english_days` is in range.
```

`una check .` answers with [U5001](/docs/errors/U5001/), at the arm that was meant never to run. Weekday 6 now reads past the end of the list, so the `None` arm is reachable, and its call to `no_name` cannot meet `requires false`. Without that call, the arm would give a default name and the missing day would show up only in the printed calendar.

```text include="refused/3/expected/rendered.txt"
[U5001] Error: precondition `false` of this call is refuted
    ╭─[ src/calendar.una:40:16 ]
    │
 30 │   requires false
    │            ──┬──
    │              ╰──── requires clause
    │
 40 │     is None -> no_name(weekday)
    │                ────────┬───────
    │                        ╰───────── precondition `false` of this call is refuted
    │
    │ Note 1: obligation ob-d79eabb914a8 (precondition) is refuted: false
    │
    │ Note 2: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

In a language with classes, Abstract Factory is an interface with one creation method per product, a concrete factory class per family, and an interface per product with a class per family. The client receives a factory and creates every product through it, so the products it gets belong together, provided nobody passes it products made elsewhere.

In Una the factory is the handler and the products are the operations, so there is nothing to create and nothing to pass in from elsewhere. The promise a product makes to its client is an `ensures` that every family is verified against, and a missing product is an error of the checker, not an object that throws when it is first used.

## Limits

- A family is not a value. It cannot be stored with a customer's record or picked from a table; choosing a family from data is a branch with one `with` in each arm.
- The parts are behavior. When the products of a family are data that lives on, such as widgets with their own state, the operations return values of a kind, and those values carry no mark of the family that made them.
- A family can still be written wrong in ways no contract states: a date written day first in a family meant for the United States is accepted. Only the promises written as `ensures` are checked.
- The weekday names are kept in a list and read with `at`, which returns an option. The read is proven in range only because the list is a constant whose length the verifier sees; names read from a file or passed in would need their count in a `requires`.
