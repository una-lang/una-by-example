---
pattern: 1
title: Builder
summary: A value with many parts is put together in steps, and must not be used before it is whole.
editions: ["0.5"]
codes: [U2017, U5001]
---

# Builder

A draft you fill in steps, and a finished kind that only whole values can enter.

## The problem

A meeting has a title, hours, a room and guests. They arrive one at a time: the title first, the room once one is free, a guest whenever someone accepts. Until the last part is in, the meeting is not a meeting: it may end before it starts, or invite more people than the room seats. Code that puts it on the calendar must never be handed one of those.

## How it works

A builder separates putting a value together from using it. The parts go into a draft one call at a time, and one final step checks the draft and hands out the finished value, or says what is missing. Reach for it when a value has many parts that arrive at different moments, and a half-made value must never reach the code that uses it. When every part is known at once, write the value in one expression with its named fields instead. When the question is only which kind of value to make, not how to assemble one, see [Factory method](/patterns/design/factory-method/).

In this entry, a `Draft` is filled step by step, and `book` turns it into a `Meeting` or fails with the first part it lacks:

```mermaid
flowchart TD
    accTitle: A Draft is filled with hours, a room and guests, then book checks it in three steps and returns it as a Meeting or fails with what it lacks
    D["draft(title): 0 hours, 0 seats, 0 guests"] --> H["hours(edit draft, start, finish)"]
    H --> R["room(edit draft, seats)"]
    R --> I["invite(edit draft), once per guest"]
    I --> O["outcome: attempt book_copy, which books a copy with book(take copy)"]
    D -->|"the Retro draft, no step taken"| O
    O --> T{"title empty?"}
    T -->|yes| E1[NoTitle]
    T -->|no| B{"start below 0, finish not after start, or finish after 24?"}
    B -->|yes| E2["BadHours(start, finish)"]
    B -->|no| F{"more guests than seats?"}
    F -->|yes| E3["Full(seats, guests)"]
    F -->|no| M["the draft, returned as a Meeting"]
    M --> L["line(meeting)"]
    E1 --> Y["reason(problem)"]
    E2 --> Y
    E3 --> Y
```

There is no builder object with a `build` method: the draft is a plain record changed through `edit`, and the rule a finished value keeps belongs to the kind `Meeting`, however the value was made.

## Una's form

There are two kinds. `Draft` is the record being filled. `Meeting` is the same record with a condition, a refined kind: a value is a `Meeting` only if the verifier can prove the condition where the value enters the kind.

```una include="program/src/booking.una#Draft..Meeting"
--- A meeting being put together. Hours are whole hours of one day, and 0 seats means no room yet.
pub kind Draft
  title: Text
  start: Int
  finish: Int
  seats: Nat
  guests: Nat

--- A meeting that can be put on the calendar: it has a title, it ends after it starts, within one
--- day, and everyone invited has a seat.
pub kind Meeting = Draft where it.title.len >= 1 and 0 <= it.start and it.start < it.finish and it.finish <= 24 and it.guests <= it.seats
```

The steps change a draft in place, through an `edit` parameter. One function, `book`, checks a draft and returns it as a `Meeting`, or fails with what is missing. It takes its draft with `take`, so the draft cannot be changed, or booked twice, after it was booked.

```una include="program/src/booking.una#book"
--- Books the meeting, or says what the draft still lacks. It takes the draft: a draft that was
--- booked cannot be changed or booked again.
pub book(take draft: Draft) -> Meeting
  fails BookingError
=
  if draft.title.len < 1
    fail NoTitle
  else if draft.start < 0 or draft.start >= draft.finish or draft.finish > 24
    fail BadHours(start: draft.start, finish: draft.finish)
  else if draft.guests > draft.seats
    fail Full(seats: draft.seats, guests: draft.guests)
  else
    draft
```

`book` has no `ensures`. Its return type is the promise: inside the last `else`, the three guards above it are what proves the condition of `Meeting`. [Refined kinds](/learn/contracts/) and [`edit` and `take`](/learn/memory/) are taught in the chapters behind this page.

## The program

```una title="program/src/booking.una" verified="check, run, test" include="program/src/booking.una"
module booking

--- A meeting being put together. Hours are whole hours of one day, and 0 seats means no room yet.
pub kind Draft
  title: Text
  start: Int
  finish: Int
  seats: Nat
  guests: Nat

--- A meeting that can be put on the calendar: it has a title, it ends after it starts, within one
--- day, and everyone invited has a seat.
pub kind Meeting = Draft where it.title.len >= 1 and 0 <= it.start and it.start < it.finish and it.finish <= 24 and it.guests <= it.seats

--- Why a draft cannot be booked yet.
pub kind BookingError = NoTitle | BadHours(start: Int, finish: Int) | Full(seats: Nat, guests: Nat)

--- A draft with a title and nothing else.
pub draft(title: Text) -> Draft = Draft(title: title, start: 0, finish: 0, seats: 0, guests: 0)

--- Sets the hours.
pub hours(edit draft: Draft, start: Int, finish: Int) -> Unit
=
  draft.start = start
  draft.finish = finish

--- Picks a room by its number of seats.
pub room(edit draft: Draft, seats: Nat) -> Unit
=
  draft.seats = seats

--- Invites one more person.
pub invite(edit draft: Draft) -> Unit
=
  draft.guests = draft.guests + 1

--- Books the meeting, or says what the draft still lacks. It takes the draft: a draft that was
--- booked cannot be changed or booked again.
pub book(take draft: Draft) -> Meeting
  fails BookingError
=
  if draft.title.len < 1
    fail NoTitle
  else if draft.start < 0 or draft.start >= draft.finish or draft.finish > 24
    fail BadHours(start: draft.start, finish: draft.finish)
  else if draft.guests > draft.seats
    fail Full(seats: draft.seats, guests: draft.guests)
  else
    draft

--- How long a meeting takes. It needs no check of its own: a `Meeting` ends after it starts.
pub length(meeting: Meeting) -> Int
  ensures result >= 1
=
  meeting.finish - meeting.start

--- One line of the calendar.
pub line(meeting: Meeting) -> Text = "{meeting.start}h to {meeting.finish}h, {length(meeting)}h: {meeting.title} ({meeting.guests} of {meeting.seats} seats)"

--- Why a draft was not booked, for a person to read.
pub reason(problem: BookingError) -> Text
=
  when problem
    is NoTitle -> "the meeting has no title"
    is BadHours(start, finish) -> "{start}h to {finish}h is not a time of one day"
    is Full(seats, guests) -> "{guests} guests do not fit in {seats} seats"

--- A planning meeting for three, built step by step.
pub planning() -> Draft
=
  var meeting = draft("Planning")
  hours(edit meeting, start: 14, finish: 16)
  room(edit meeting, seats: 4)
  invite(edit meeting)
  invite(edit meeting)
  invite(edit meeting)
  meeting

--- Books a copy of a draft, for a caller that keeps its draft.
pub book_copy(draft: Draft) -> Meeting
  fails BookingError
=
  const copy = draft
  book(take copy)
    if error pass

--- The calendar's line for a draft, or why it cannot be booked.
pub outcome(draft: Draft) -> Text
=
  const booked = attempt book_copy(draft)
  when booked
    is Ok(meeting) -> line(meeting)
    is Err(problem) -> reason(problem)

pub main() -> Unit
  uses @console: Console[print]
=
  const ready = planning()
  @console.print(outcome(ready))
  var crowded = planning()
  invite(edit crowded)
  invite(edit crowded)
  @console.print(outcome(crowded))
  @console.print(outcome(draft("Retro")))

test "a draft with hours, a room and guests is booked"
  do outcome(planning())
  expect result == "14h to 16h, 2h: Planning (3 of 4 seats)"

test "a draft without hours is not booked"
  do book_copy(draft("Retro"))
  expect fails BadHours

test "more guests than seats is not booked"
  do outcome(Draft(title: "Sync", start: 9, finish: 10, seats: 2, guests: 3))
  expect result == "3 guests do not fit in 2 seats"

test "a meeting is at least an hour long"
  do length(Draft(title: "Sync", start: 9, finish: 10, seats: 2, guests: 2))
  expect result == 1
```

`una run .` prints:

```text include="program/expected/output.txt"
14h to 16h, 2h: Planning (3 of 4 seats)
5 guests do not fit in 4 seats
0h to 0h is not a time of one day
```

Three things to read in it:

- `planning` builds a draft in a `var`, the binding that can change, with one call for each step. Everything else is a `const`. Each step is one assignment, so it has no `ensures`: one would only repeat its body.
- `length` subtracts two hours and promises at least 1, with no check in its body. The fact it needs comes with its parameter's kind.
- `book_copy` exists because `take` ends a binding. A caller that wants to keep its draft books a copy of it, and the tests call that.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test booking "a draft with hours, a room and guests is booked" ... ok
test booking "a draft without hours is not booked" ... ok
test booking "more guests than seats is not booked" ... ok
test booking "a meeting is at least an hour long" ... ok

4 tests: 4 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| Every `Meeting` has a title, ends after it starts within one day, and seats its guests | proven | The condition of the kind, at each place a value enters it. |
| A meeting lasts at least one hour | proven | The `ensures` of `length`, from the kind of its parameter. |
| Each step sets the field it names, and no other | by construction | Each step is one or two assignments to the fields it names. |
| A room never has fewer than 0 seats, and a meeting never fewer than 0 guests | proven | `seats` and `guests` are `Nat`, and each assignment proves it. |
| A booked draft is not used again | proven | `take`: a later use of the binding is refused. |
| The planning meeting is booked, and a crowded one is not | tested | Four tests, for the drafts they name. |

Hand a draft to a function that needs a meeting, and the package is refused, though this draft would have passed `book`:

```diff include="program..refused/1:src/booking.una"
--- a/src/booking.una
+++ b/src/booking.una
@@ -96,7 +96,7 @@
   uses @console: Console[print]
 =
   const ready = planning()
-  @console.print(outcome(ready))
+  @console.print(line(ready))
   var crowded = planning()
   invite(edit crowded)
   invite(edit crowded)
```

```text include="refused/1/expected/diagnostics.txt"
error U5001 at src/booking.una:99:23: refinement `ready.title.len >= 1 and 0 <= ready.start and ready.start < ready.finish and ready.finish <= 24 and ready.guests <= ready.seats` is refuted
  counterexample: ready = "Draft#0", ready.finish = 25, ready.guests = 1, ready.seats = 0, ready.start = -1, ready.title = "Text#0", ready.title.len = 0
```

`planning` promises nothing about the draft it returns, so the verifier assumes nothing, and shows a draft that breaks the condition. The answer is [U5001](/docs/errors/U5001/). Change a draft after booking it, and the answer is [U2017](/docs/errors/U2017/):

```diff include="program..refused/2:src/booking.una"
--- a/src/booking.una
+++ b/src/booking.una
@@ -80,9 +80,11 @@
 pub book_copy(draft: Draft) -> Meeting
   fails BookingError
 =
-  const copy = draft
-  book(take copy)
+  var copy = draft
+  const meeting = book(take copy)
     if error pass
+  invite(edit copy)
+  meeting
 
 --- The calendar's line for a draft, or why it cannot be booked.
 pub outcome(draft: Draft) -> Text
```

```text include="refused/2/expected/rendered.txt"
[U2017] Error: `copy` was passed by `take`, so it cannot be used afterwards
    ╭─[ src/booking.una:86:15 ]
    │
 84 │   const meeting = book(take copy)
    │                             ──┬─
    │                               ╰─── passed by `take` here
    │
 86 │   invite(edit copy)
    │               ──┬─
    │                 ╰─── `copy` was passed by `take`, so it cannot be used afterwards
    │
    │ Note: run `una explain U2017` for an explanation
────╯
```

## What it replaces elsewhere

In a language with classes, a builder is a second class with one method for each part, each returning the builder, and a `build()` that makes the product. What `build()` checks is known when the program runs, and a product made some other way skips the check. Nothing stops a caller from keeping the builder and calling a setter after `build()`.

In Una the product's rule belongs to its kind, so it holds however the value was made: by `book`, by a literal, or by code written next year. The step-by-step part needs no class, since a record is a plain value: bound with `var`, it is changed in place by any function that takes it as `edit`.

When every part is known at once, none of this is needed: write the record with its named fields, `Draft(title: "Sync", start: 9, finish: 10, seats: 2, guests: 2)`, as the last test does. Where a `Meeting` is expected, the verifier checks the literal.

## Limits

- The condition is checked where a value enters the kind, and the verifier must be able to prove it there. A draft that happens to be whole is still refused until a guard, or `book`, establishes it.
- A step cannot be made mandatory by its order alone. `book` finds a missing room because 0 seats cannot hold a guest, not because `room` was never called. To force an order, give each stage its own kind.
- `take` ends the binding it is given. A caller that needs the draft afterwards copies it first, as `book_copy` does, and pays for the copy.
- A call with `edit` or `take` is a statement of its own. It cannot sit inside `attempt` or in the `do` line of a test, which is the other reason for `book_copy`.
