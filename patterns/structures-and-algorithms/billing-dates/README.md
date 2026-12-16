---
pattern: 1
title: Billing dates
summary: A subscription that started on the 31st must fall due on a real date every month, and must not drift to an earlier day after a short month.
editions: ["0.5"]
codes: [U5001]
---

# Billing dates

Monthly due dates for a subscription, with the Gregorian leap-year rule written as a predicate, a `Date` kind that holds only dates that exist, and each due date computed from the day the subscription started.

## The problem

A customer subscribes on 31 January. The next charge cannot be on 31 February, which does not exist, so it falls on the last day of February: the 29th in 2028, the 28th in 2027 and in 2100. In March the charge must be back on the 31st. Billing code that gets this wrong either builds a date the database refuses, or charges on the wrong day for the rest of the subscription. The common bug is the second one: computing each due date from the previous one, so that after February the subscription is due on the 28th or the 29th forever.

## How it works

A date is real when its month has that day. Months have 31 days, except April, June, September and November, which have 30, and February, which has 28, or 29 in a leap year. A year is a leap year when it is divisible by 4, except a century, except a century divisible by 400: 2000 and 2028 are leap years, 2100 is not.

The due date in a month is the day the subscription started, its anchor, or the last day of the month when the month is shorter. Each due date is computed from the anchor and the month, never from the previous due date. The anchor never changes, so a short month affects only itself.

```mermaid
flowchart LR
    accTitle: due takes the anchor day and a month, finds the month's last day, and returns the anchor day, or the last day when the anchor is past it. The shortcut drifting calls due with the previous due date's day instead of the anchor
    A["anchor day, year, month"] --> L["last_day(year, month)"]
    L -->|"anchor fits"| D["the anchor day"]
    L -->|"anchor past the last day"| E["the last day"]
    P["previous due date"] -->|"drifting: its day as the anchor"| A
```

Reach for this whenever a schedule is anchored to a calendar day: monthly billing, rent, payroll on the last working day, reports on the 15th. Keep the anchor and compute each date from it.

## Una's form

The rules of the calendar are `reflect` predicates ([contracts](/learn/contracts/)): functions in the refinement language that the verifier reads as definitions, so a contract or a kind can use them and the solver can reason with them. `Ymd` is a year, a month and a day, each in its range; `Date` is a `Ymd` that is real ([kinds](/learn/kinds/)):

```una include="program/src/billing.una#leap..Date"
--- Every fourth year is a leap year, except centuries, except every fourth century.
pub predicate reflect leap(y: Int) -> Bool = (y mod 4 == 0 and y mod 100 != 0) or y mod 400 == 0

--- Whether month `m` of year `y` has a day `d`.
pub predicate reflect fits(y: Int, m: Int,
  d: Int
) -> Bool = 1 <= d and (d <= 28 or (d <= 30 and m != 2) or (d == 29 and leap(y)) or (d == 31 and (m == 1 or m == 3 or m == 5 or m == 7 or m == 8 or m == 10 or m == 12)))

--- A year, a month and a day, each in its range, whether or not the month has the day.
pub kind Ymd
  year: Year
  month: Month
  day: Day

pub predicate reflect real(d: Ymd) -> Bool = fits(d.year, m: d.month, d: d.day)

--- A date that exists. Every `Date` the program builds is proven to be one.
pub kind Date = Ymd where real(it)
```

Every value of kind `Date`, wherever it is built, must be proven real: a function that returns `Date`, a parameter, a `var` declared as one. `next`, `due` and `drifting` return `Date`, so the verifier proves each branch builds a real date, for every input their contracts allow. `last_day` promises its result is a day of the month and the day after it is not, and `due` promises the rule itself: the anchor day, or the last day of a month too short for it.

```una include="program/src/billing.una#last_day..due"
--- The last day of month `m` of year `y`.
last_day(y: Year, m: Month) -> Day
  ensures fits(y, m: m, d: result) and not fits(y, m: m, d: result + 1)
=
  if fits(y, m: m, d: 31)
    31
  else if fits(y, m: m, d: 30)
    30
  else if fits(y, m: m, d: 29)
    29
  else
    28

--- The due date in month `m` of year `y` of a subscription that started on day `anchor`: the
--- anchor day, or the month's last day when the month is shorter. Computed from the anchor each
--- month, never from the previous due date, so a short month does not move later ones.
pub due(anchor: Day, y: Year, m: Month) -> Date
  ensures result.year == y and result.month == m
  ensures result.day <= anchor and (result.day == anchor or not fits(y, m: m, d: result.day + 1))
=
  const last = last_day(y, m: m)
  Ymd(year: y, month: m, day: if anchor <= last then anchor else last)
```

What makes the form Una's own is that the calendar is a definition the verifier reads, not a table the program consults. A `Date` built without asking whether the month has that day is refused before it runs, with the year and the month that break it; even `Ymd(year: 2027, month: 2, day: 31)` returned as a `Date` is refused.

## The program

```una title="program/src/billing.una" verified="check, run, test" include="program/src/billing.una"
module billing

--- A year of the Gregorian calendar, as the billing system accepts it.
pub kind Year = Int where 1 <= it and it <= 9999

pub kind Month = Int where 1 <= it and it <= 12

pub kind Day = Int where 1 <= it and it <= 31

--- Every fourth year is a leap year, except centuries, except every fourth century.
pub predicate reflect leap(y: Int) -> Bool = (y mod 4 == 0 and y mod 100 != 0) or y mod 400 == 0

--- Whether month `m` of year `y` has a day `d`.
pub predicate reflect fits(y: Int, m: Int,
  d: Int
) -> Bool = 1 <= d and (d <= 28 or (d <= 30 and m != 2) or (d == 29 and leap(y)) or (d == 31 and (m == 1 or m == 3 or m == 5 or m == 7 or m == 8 or m == 10 or m == 12)))

--- A year, a month and a day, each in its range, whether or not the month has the day.
pub kind Ymd
  year: Year
  month: Month
  day: Day

pub predicate reflect real(d: Ymd) -> Bool = fits(d.year, m: d.month, d: d.day)

--- A date that exists. Every `Date` the program builds is proven to be one.
pub kind Date = Ymd where real(it)

--- The next day.
pub next(d: Date) -> Date
  requires d.year < 9999
=
  if d.day < 31 and fits(d.year, m: d.month, d: d.day + 1)
    Ymd(year: d.year, month: d.month, day: d.day + 1)
  else if d.month < 12
    Ymd(year: d.year, month: d.month + 1, day: 1)
  else
    Ymd(year: d.year + 1, month: 1, day: 1)

--- The last day of month `m` of year `y`.
last_day(y: Year, m: Month) -> Day
  ensures fits(y, m: m, d: result) and not fits(y, m: m, d: result + 1)
=
  if fits(y, m: m, d: 31)
    31
  else if fits(y, m: m, d: 30)
    30
  else if fits(y, m: m, d: 29)
    29
  else
    28

--- The due date in month `m` of year `y` of a subscription that started on day `anchor`: the
--- anchor day, or the month's last day when the month is shorter. Computed from the anchor each
--- month, never from the previous due date, so a short month does not move later ones.
pub due(anchor: Day, y: Year, m: Month) -> Date
  ensures result.year == y and result.month == m
  ensures result.day <= anchor and (result.day == anchor or not fits(y, m: m, d: result.day + 1))
=
  const last = last_day(y, m: m)
  Ymd(year: y, month: m, day: if anchor <= last then anchor else last)

--- The due date a month after `previous`, computed from `previous` itself: the shortcut that
--- drifts. After a short month the day is lost, and every later due date keeps the shorter day.
pub drifting(previous: Date) -> Date
  requires previous.year < 9999
  ensures result.year <= previous.year + 1
=
  if previous.month == 12
    due(previous.day, y: previous.year + 1, m: 1)
  else
    due(previous.day, y: previous.year, m: previous.month + 1)

--- A date as the statement prints it, `2028-02-29`.
pub shown(d: Date) -> Text
=
  const mm = if d.month < 10 then "0{d.month}" else "{d.month}"
  const dd = if d.day < 10 then "0{d.day}" else "{d.day}"
  "{d.year}-{mm}-{dd}"

pub main() -> Unit
  uses @console: Console[print]
=
  @console.print("from the anchor   from the last due date")
  var y: Year = 2027
  var m: Month = 11
  var drift: Date = due(31, y: 2027, m: 11)
  for i in 0..6
    @console.print("{shown(due(31, y: y, m: m))}        {shown(drift)}")
    drift = if drift.year < 9999 then drifting(drift) else drift
    if m == 12
      if y < 9999
        y = y + 1
      m = 1
    else
      m = m + 1

test "a subscription from the 31st is due on 29 February in a leap year"
  do due(31, y: 2028, m: 2)
  expect result == Ymd(year: 2028, month: 2, day: 29)

test "a subscription from the 31st is due on 28 February in 2100, a century that is not a leap year"
  do due(31, y: 2100, m: 2)
  expect result == Ymd(year: 2100, month: 2, day: 28)

test "the day after 28 February 2000 is the 29th"
  do next(Ymd(year: 2000, month: 2, day: 28))
  expect result == Ymd(year: 2000, month: 2, day: 29)

test "the day after 31 December is 1 January"
  do next(Ymd(year: 2027, month: 12, day: 31))
  expect result == Ymd(year: 2028, month: 1, day: 1)

test "a subscription from the 31st is due on 30 April"
  do due(31, y: 2028, m: 4)
  expect result == Ymd(year: 2028, month: 4, day: 30)

test "the shortcut loses the 31st after February, and keeps it lost"
  do drifting(drifting(Ymd(year: 2028, month: 1, day: 31)))
  expect result == Ymd(year: 2028, month: 3, day: 29)

test "a subscription from the 31st is due on 28 February in 2027, a common year"
  do due(31, y: 2027, m: 2)
  expect result == Ymd(year: 2027, month: 2, day: 28)
```

`una run .` prints the due dates of a subscription anchored on the 31st, from November 2027 to May 2028, computed both ways:

```text include="program/expected/output.txt"
from the anchor   from the last due date
2027-11-30        2027-11-30
2027-12-31        2027-12-30
2028-01-31        2028-01-30
2028-02-29        2028-02-29
2028-03-31        2028-03-29
2028-04-30        2028-04-29
2028-05-31        2028-05-29
```

Points worth reading in it:

- The left column comes back to the 31st in every month that has one. The right column, the shortcut, takes the 30th from November and keeps it, then takes the 29th from February and keeps that.
- Both columns are real dates: the shortcut is a bug in the schedule, not in the calendar, and the verifier proves `drifting` returns a real date too. What it cannot know is which day the customer signed up for.
- The run's loop keeps only a year, a month and a date in `var`s of refined kinds; `drift` is declared `Date`, so the loop keeps that it is real. It needs nothing about the contents of a list.
- `next` is the step of a daily billing job, which walks its clock one day at a time and charges every subscription due that day; the tests check it at the end of February and at the end of the year.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test billing "a subscription from the 31st is due on 29 February in a leap year" ... ok
test billing "a subscription from the 31st is due on 28 February in 2100, a century that is not a leap year" ... ok
test billing "the day after 28 February 2000 is the 29th" ... ok
test billing "the day after 31 December is 1 January" ... ok
test billing "a subscription from the 31st is due on 30 April" ... ok
test billing "the shortcut loses the 31st after February, and keeps it lost" ... ok
test billing "a subscription from the 31st is due on 28 February in 2027, a common year" ... ok

7 tests: 7 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| Every `Date` the program builds is real | proven | The refinement of `Date`, at every return, argument and assignment of one. |
| `due` is the anchor day, or the last day of a month too short for it | proven | Its `ensures`, with the year and the month it was asked for. |
| `last_day` is a real day of the month, and the day after it is not | proven | Its `ensures`. |
| Every year, month and day the program builds is in range | proven | The refinements of `Year`, `Month` and `Day`, at every constructor. |
| Due dates computed from the anchor come back to the anchor day | tested | The run, and the tests of 29 February 2028, 28 February 2027 and 2100, and 30 April 2028. |
| The shortcut drifts and stays drifted | tested | The test of `drifting` twice from 31 January 2028, and the run's right column. |
| `leap` is the Gregorian rule | assumed | The predicate is the rule as written; the tests check 2000, 2027, 2028 and 2100 against it. No tool compares it with the calendar. |
| The anchor is the day the customer signed up for | assumed | The program takes it as given. |

Leave out the check that the month has the next day, and `next` returns 29 February in a year that has none:

```diff include="program..refused/1:src/billing.una"
--- a/src/billing.una
+++ b/src/billing.una
@@ -30,7 +30,7 @@
 pub next(d: Date) -> Date
   requires d.year < 9999
 =
-  if d.day < 31 and fits(d.year, m: d.month, d: d.day + 1)
+  if d.day < 31
     Ymd(year: d.year, month: d.month, day: d.day + 1)
   else if d.month < 12
     Ymd(year: d.year, month: d.month + 1, day: 1)
```

```text include="refused/1/expected/rendered.txt"
[U5001] Error: refinement `real(result)` is refuted
    ╭─[ src/billing.una:34:5 ]
    │
 27 │ pub kind Date = Ymd where real(it)
    │                           ────┬───
    │                               ╰───── where clause
    │
 34 │     Ymd(year: d.year, month: d.month, day: d.day + 1)
    │     ────────────────────────┬────────────────────────
    │                             ╰────────────────────────── refinement `real(result)` is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `real(result)` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, real(result)) else fail <Variant>`
    │
    │ Note 1: obligation ob-b1a7c79a36da (refinement) is refuted: real(result)
    │
    │ Note 2: counterexample: d = Ymd#3, d.day = 28, d.month = 2, d.year = 2, result = Ymd#2
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

Use the anchor without clamping it to the month, and `due` returns 30 February:

```diff include="program..refused/2:src/billing.una"
--- a/src/billing.una
+++ b/src/billing.una
@@ -58,7 +58,7 @@
   ensures result.day <= anchor and (result.day == anchor or not fits(y, m: m, d: result.day + 1))
 =
   const last = last_day(y, m: m)
-  Ymd(year: y, month: m, day: if anchor <= last then anchor else last)
+  Ymd(year: y, month: m, day: anchor)
 
 --- The due date a month after `previous`, computed from `previous` itself: the shortcut that
 --- drifts. After a short month the day is lost, and every later due date keeps the shorter day.
```

```text include="refused/2/expected/rendered.txt"
[U5001] Error: refinement `real(result)` is refuted
    ╭─[ src/billing.una:61:3 ]
    │
 27 │ pub kind Date = Ymd where real(it)
    │                           ────┬───
    │                               ╰───── where clause
    │
 61 │   Ymd(year: y, month: m, day: anchor)
    │   ─────────────────┬─────────────────
    │                    ╰─────────────────── refinement `real(result)` is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `real(result)` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, real(result)) else fail <Variant>`
    │
    │ Note 1: obligation ob-0d125012aa95 (refinement) is refuted: real(result)
    │
    │ Note 2: counterexample: anchor = 30, m = 2, result = Ymd#0, y = 4
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

Forget the 29th in `last_day`, and the day after the last day of a leap February is still in the month:

```diff include="program..refused/3:src/billing.una"
--- a/src/billing.una
+++ b/src/billing.una
@@ -45,8 +45,6 @@
     31
   else if fits(y, m: m, d: 30)
     30
-  else if fits(y, m: m, d: 29)
-    29
   else
     28
 
```

```text include="refused/3/expected/rendered.txt"
[U5001] Error: postcondition of `last_day` is refuted
    ╭─[ src/billing.una:49:5 ]
    │
 42 │   ensures fits(y, m: m, d: result) and not fits(y, m: m, d: result + 1)
    │           ──────────────────────────────┬──────────────────────────────
    │                                         ╰──────────────────────────────── ensures clause
    │
 49 │     28
    │     ─┬
    │      ╰── postcondition of `last_day` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `fits(y, m: m, d: result) and not fits(y, m: m, d: result + 1)` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-d772a5b4d15f (postcondition) is refuted: fits(y, m: m, d: result) and not fits(y, m: m, d: result + 1)
    │
    │ Note 2: counterexample: m = 2, result = 28, y = 4
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

A date library usually refuses 31 February when the object is built, at run time, in production, on the first short month after the code ships. Clamping is then added where it failed, and the drift goes unnoticed because every date it produces is valid. Here a `Date` that does not exist is a refused program, with the month that breaks it. The drift is not a type error in any language; the page keeps it visible by printing the two schedules side by side.

## Limits

- **`Ymd` is not checked.** A `Ymd` may be 31 February; only a `Date` is proven real. The program keeps `Ymd` for building, and every function hands out `Date`.
- **Time zones.** A date here has no time and no zone. Whether a charge at 23:30 in one zone falls on the 31st or the 1st is a question for the code that turns instants into dates.
- **Years 1 to 9999.** The kinds stop there, as Python's `datetime` does; `next` and `drifting` require a year before 9999, so the last year has no next day here. The proleptic Gregorian calendar is used for every year, also before 1582.
- **The rule is a definition.** The verifier proves that the program follows `leap` and `fits`, not that they are the calendar. They are short enough to read, and the tests check the four kinds of year: common, leap, a century that is not leap, and one that is.
- **Working days.** Moving a due date off a weekend or a holiday needs a calendar of holidays, which this entry does not have.
