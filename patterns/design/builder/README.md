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
    accTitle: A Draft is filled with hours, a room and guests, then book checks it in five steps and returns a Meeting or fails with what it lacks
    D["draft(title): no hours, no room, 0 guests"] --> H["hours(edit draft, start, finish)"]
    H --> R["room(edit draft, seats)"]
    R --> I["invite(edit draft), once per guest"]
    I --> O["outcome: attempt book_copy, which books a copy with book(take copy)"]
    D -->|"the Retro draft, no step taken"| O
    O --> NH{"hours chosen?"}
    NH -->|no| E0[NoHours]
    NH -->|yes| NR{"room chosen?"}
    NR -->|no| E4[NoRoom]
    NR -->|yes| T{"title empty?"}
    T -->|yes| E1[NoTitle]
    T -->|no| B{"start below 0, finish not after start, or finish after 24?"}
    B -->|yes| E2["BadHours(start, finish)"]
    B -->|no| F{"more guests than seats?"}
    F -->|yes| E3["Full(seats, guests)"]
    F -->|no| M["a Booking of the parts, returned as a Meeting"]
    M --> L["line(meeting)"]
    E0 --> Y["reason(problem)"]
    E4 --> Y
    E1 --> Y
    E2 --> Y
    E3 --> Y
```

There is no builder object with a `build` method: the draft is a plain record changed through `edit`, and the rule a finished value keeps belongs to the kind `Meeting`, however the value was made.

## Una's form

There are three records and one condition. `Draft` is the record being filled: a part not chosen yet is `None`, so no value stands for "not set". `Booking` is a meeting with every part chosen, and `Meeting` is a `Booking` with a condition, a refined kind: a value is a `Meeting` only if the verifier can prove the condition where the value enters the kind.

```una include="program/src/booking.una#Hours..Meeting"
--- When a meeting starts and finishes, in whole hours of one day.
pub kind Hours
  start: Int
  finish: Int

--- A meeting being put together. `None` is a part not chosen yet.
pub kind Draft
  title: Text
  hours: Option[Hours]
  seats: Option[Nat]
  guests: Nat

--- A meeting as the calendar holds it, with every part chosen.
pub kind Booking
  title: Text
  start: Int
  finish: Int
  seats: Nat
  guests: Nat

--- A meeting that can be put on the calendar: it has a title, it ends after it starts, within one
--- day, and everyone invited has a seat.
pub kind Meeting = Booking where it.title.len >= 1 and 0 <= it.start and it.start < it.finish and it.finish <= 24 and it.guests <= it.seats
```

The steps change a draft in place, through an `edit` parameter. One function, `book`, checks a draft and builds a `Meeting` from its parts, or fails with what is missing. It takes its draft with `take`, so the draft cannot be changed, or booked twice, after it was booked.

```una include="program/src/booking.una#book"
--- Books the meeting, or says what the draft still lacks. It takes the draft: a draft that was
--- booked cannot be changed or booked again.
pub book(take draft: Draft) -> Meeting
  fails BookingError
=
  const hours = draft.hours
    if none fail NoHours
  const seats = draft.seats
    if none fail NoRoom
  if draft.title.len < 1
    fail NoTitle
  else if hours.start < 0 or hours.start >= hours.finish or hours.finish > 24
    fail BadHours(start: hours.start, finish: hours.finish)
  else if draft.guests > seats
    fail Full(seats: seats, guests: draft.guests)
  else
    Booking(title: draft.title, start: hours.start, finish: hours.finish, seats: seats,
      guests: draft.guests
    )
```

`book` has no `ensures`. Its return type is the promise. `if none fail` takes each chosen part out of its `Option`, or fails with the part that is missing; then, inside the last `else`, the three guards above it are what proves the condition of `Meeting` for the `Booking` it builds. [Refined kinds](/learn/contracts/) and [`edit` and `take`](/learn/memory/) are taught in the chapters behind this page.

## The program

```una title="program/src/booking.una" verified="check, run, test" include="program/src/booking.una"
module booking

--- When a meeting starts and finishes, in whole hours of one day.
pub kind Hours
  start: Int
  finish: Int

--- A meeting being put together. `None` is a part not chosen yet.
pub kind Draft
  title: Text
  hours: Option[Hours]
  seats: Option[Nat]
  guests: Nat

--- A meeting as the calendar holds it, with every part chosen.
pub kind Booking
  title: Text
  start: Int
  finish: Int
  seats: Nat
  guests: Nat

--- A meeting that can be put on the calendar: it has a title, it ends after it starts, within one
--- day, and everyone invited has a seat.
pub kind Meeting = Booking where it.title.len >= 1 and 0 <= it.start and it.start < it.finish and it.finish <= 24 and it.guests <= it.seats

--- Why a draft cannot be booked yet.
pub kind BookingError = NoTitle | NoHours | BadHours(start: Int,
  finish: Int
) | NoRoom | Full(seats: Nat, guests: Nat)

--- A draft with a title and nothing else.
pub draft(title: Text) -> Draft = Draft(title: title, hours: None, seats: None, guests: 0)

--- Sets the hours.
pub hours(edit draft: Draft, start: Int, finish: Int) -> Unit
=
  draft.hours = Some(Hours(start: start, finish: finish))

--- Picks a room by its number of seats.
pub room(edit draft: Draft, seats: Nat) -> Unit
=
  draft.seats = Some(seats)

--- Invites one more person.
pub invite(edit draft: Draft) -> Unit
=
  draft.guests = draft.guests + 1

--- Books the meeting, or says what the draft still lacks. It takes the draft: a draft that was
--- booked cannot be changed or booked again.
pub book(take draft: Draft) -> Meeting
  fails BookingError
=
  const hours = draft.hours
    if none fail NoHours
  const seats = draft.seats
    if none fail NoRoom
  if draft.title.len < 1
    fail NoTitle
  else if hours.start < 0 or hours.start >= hours.finish or hours.finish > 24
    fail BadHours(start: hours.start, finish: hours.finish)
  else if draft.guests > seats
    fail Full(seats: seats, guests: draft.guests)
  else
    Booking(title: draft.title, start: hours.start, finish: hours.finish, seats: seats,
      guests: draft.guests
    )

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
    is NoHours -> "the meeting has no hours yet"
    is BadHours(start, finish) -> "{start}h to {finish}h is not a time of one day"
    is NoRoom -> "the meeting has no room yet"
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
  expect fails NoHours

test "a draft without a room is not booked"
  do outcome(Draft(title: "Sync", hours: Some(Hours(start: 9, finish: 10)), seats: None, guests: 2))
  expect result == "the meeting has no room yet"

test "hours that end before they start are not booked"
  do outcome(Draft(title: "Sync", hours: Some(Hours(start: 10, finish: 9)), seats: Some(4),
      guests: 2
    ))
  expect result == "10h to 9h is not a time of one day"

test "more guests than seats is not booked"
  do outcome(Draft(title: "Sync", hours: Some(Hours(start: 9, finish: 10)), seats: Some(2),
      guests: 3
    ))
  expect result == "3 guests do not fit in 2 seats"

test "a meeting is at least an hour long"
  do length(Booking(title: "Sync", start: 9, finish: 10, seats: 2, guests: 2))
  expect result == 1
```

`una run .` prints:

```text include="program/expected/output.txt"
14h to 16h, 2h: Planning (3 of 4 seats)
5 guests do not fit in 4 seats
the meeting has no hours yet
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
test booking "a draft without a room is not booked" ... ok
test booking "hours that end before they start are not booked" ... ok
test booking "more guests than seats is not booked" ... ok
test booking "a meeting is at least an hour long" ... ok

6 tests: 6 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| Every `Meeting` has a title, ends after it starts within one day, and seats its guests | proven | The condition of the kind, at each place a value enters it. |
| A meeting lasts at least one hour | proven | The `ensures` of `length`, from the kind of its parameter. |
| Each step sets the field it names, and no other | by construction | Each step is one assignment to the field it names. |
| A booked draft is not used again | proven | `take`: a later use of the binding is refused. |
| The planning meeting is booked; drafts without hours, without a room, with hours that end before they start, or crowded are not | tested | Six tests, for the drafts they name. |

Drop the last guard of `book`, the one that compares guests and seats, and the package is refused:

```diff include="program..refused/1:src/booking.una"
--- a/src/booking.una
+++ b/src/booking.una
@@ -60,8 +60,6 @@
     fail NoTitle
   else if hours.start < 0 or hours.start >= hours.finish or hours.finish > 24
     fail BadHours(start: hours.start, finish: hours.finish)
-  else if draft.guests > seats
-    fail Full(seats: seats, guests: draft.guests)
   else
     Booking(title: draft.title, start: hours.start, finish: hours.finish, seats: seats,
       guests: draft.guests
```

```text include="refused/1/expected/diagnostics.txt"
error U5001 at src/booking.una:64:5: refinement `result.title.len >= 1 and 0 <= result.start and result.start < result.finish and result.finish <= 24 and result.guests <= result.seats` is refuted
  counterexample: draft = "Draft#0", draft.guests = 1, draft.hours = "Some", draft.seats = "Some", draft.title = "Text#0", hours.finish = 1, hours.start = 0, result = "Booking#0", result.finish = 1, result.guests = 1, result.seats = 0, result.start = 0, result.title = "Text#0", result.title.len = 1
```

The verifier shows a draft that would now be booked as a `Meeting`: one guest and a room of 0 seats. The answer is [U5001](/docs/errors/U5001/). No test is needed to find it: every path into `Meeting` is checked. Handing a `Draft` itself to `line` is not even a question for the verifier any more: a `Draft` is not a `Booking`, so it is a type error. Change a draft after booking it, and the answer is [U2017](/docs/errors/U2017/):

```diff include="program..refused/2:src/booking.una"
--- a/src/booking.una
+++ b/src/booking.una
@@ -101,9 +101,11 @@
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
     ╭─[ src/booking.una:107:15 ]
     │
 105 │   const meeting = book(take copy)
     │                             ──┬─
     │                               ╰─── passed by `take` here
     │
 107 │   invite(edit copy)
     │               ──┬─
     │                 ╰─── `copy` was passed by `take`, so it cannot be used afterwards
     │
     │ Note: run `una explain U2017` for an explanation
─────╯
```

## What it replaces elsewhere

In a language with classes, a builder is a second class with one method for each part, each returning the builder, and a `build()` that makes the product. What `build()` checks is known when the program runs, and a product made some other way skips the check. Nothing stops a caller from keeping the builder and calling a setter after `build()`.

In Una the product's rule belongs to its kind, so it holds however the value was made: by `book`, by a literal, or by code written next year. The step-by-step part needs no class, since a record is a plain value: bound with `var`, it is changed in place by any function that takes it as `edit`.

When every part is known at once, none of this is needed: write the record with its named fields, `Booking(title: "Sync", start: 9, finish: 10, seats: 2, guests: 2)`, as the last test does. Where a `Meeting` is expected, the verifier checks the literal.

## Limits

- The condition is checked where a value enters the kind, and the verifier must be able to prove it there. A `Booking` that happens to be whole is still refused where a `Meeting` is expected, until a guard, or `book`, establishes it.
- A step cannot be made mandatory by the type of `Draft`. `book` finds a missing room when it runs, because `seats` is still `None`, not when the program is checked. To refuse a draft without a room before it runs, give each stage its own kind, as [Typestate](/patterns/design/typestate/) does.
- `take` ends the binding it is given. A caller that needs the draft afterwards copies it first, as `book_copy` does, and pays for the copy.
- A call with `edit` or `take` is a statement of its own. It cannot sit inside `attempt` or in the `do` line of a test, which is the other reason for `book_copy`.
