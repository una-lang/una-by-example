---
pattern: 1
title: Sweep line over intervals
summary: A day of meeting bookings overlaps, and the office must know the most rooms in use at once and when that peak first comes.
editions: ["0.5"]
codes: [U5001]
---

# Sweep line over intervals

Every start and end of a booking becomes one event, the events are sorted once, and one walk over them counts the rooms in use.

## The problem

An office books its meeting rooms by the minute. Before it gives up a room, it wants to know the most rooms that one day of bookings needs at the same time, and the first minute that many are in use. Comparing every booking with every other answers it, but the work grows with the square of the number of bookings. The rule at the edges matters too: a meeting that ends at 10:00 frees its room for one that starts at 10:00, so those two need one room, not two. A count that gets that rule wrong asks for a room too many on every hour.

## How it works

A sweep line turns a set of intervals into events, one where each interval starts and one where it ends, sorts the events by time, and walks them once in that order, keeping a running count: a start adds one, an end takes one away. The largest count on the way is the most intervals that overlap at one moment, and the event where it is first reached is the moment. Ties need a rule: here an end comes before a start at the same minute, because a booking holds its room from its start up to its end, the end left out. The sort costs O(n log n) and the walk O(n), against O(n²) for comparing every pair. Reach for it for any question about how many intervals overlap: rooms, licenses, concurrent sessions, on-call cover. When intervals keep arriving and the question is asked between arrivals, a balanced tree or a segment tree over the times fits better than sorting again.

The run of this entry sorts the fourteen events of the seven bookings of `main` and walks them, here with the rooms in use after each event:

```mermaid
flowchart TD
    accTitle: The fourteen events of the run in sorted order, with the rooms in use after each. At 10:00 the end of the 9:00 meeting comes before the two starts. The count first reaches its peak of 4 at the start at 10:15
    e1["9:00 start: 1 in use"] --> e2["9:30 start: 2"]
    e2 --> e3["10:00 end: 1"]
    e3 --> e4["10:00 start: 2"]
    e4 --> e5["10:00 start: 3"]
    e5 --> e6["10:15 start: 4, the peak"]
    e6 --> e7["10:30 end: 3"]
    e7 --> e8["11:00 end: 2"]
    e8 --> e9["11:00 end: 1"]
    e9 --> e10["11:00 start: 2"]
    e10 --> e11["12:00 end: 1"]
    e11 --> e12["12:00 end: 0"]
    e12 --> e13["13:00 start: 1"]
    e13 --> e14["13:30 end: 0"]
```

## Una's form

A booking is a start and a length, and their kinds carry the facts the sweep relies on. Times are `Int of Minute`, so a time is never mixed with a plain number, and a length is at least one minute, so every booking ends after it starts:

```una include="program/src/rooms.una#Length"
--- How long a booking lasts: at least one minute, so every booking ends after it starts.
pub kind Length = Int of Minute where it >= 1
```

The prelude's `sort` orders numbers, texts and sums without payloads, not records, so each event is one number: twice its minute, plus 1 for a start. Sorting the numbers sorts the events by minute, and at the same minute an end, even, comes before a start, odd. The tie rule is in the encoding, and it is the one place it is written:

```una include="program/src/rooms.una#events_of"
--- The events of the sweep, two per booking, each one number: twice its minute, plus 1 for a
--- start. At equal minutes an end (even) sorts before a start (odd).
events_of(bookings: List[Booking]) -> List[Int]
=
  var events: List[Int] = []
  for booking in bookings
    events = events.append(item: 2 * booking.start.magnitude() + 1)
    events = events.append(item: 2 * finish(booking).magnitude())
  events
```

`magnitude()` takes the unit off for the encoding, and `minute_of` puts it back with `measured()` when the peak's minute is read out. The events are a list of their own, built once by appends and sorted once, never a list inside a record.

The walk reads each event through `event_at`. The prelude's `at` is total: it answers `None` past the end, and a `None` arm that returned a default would hide a read in the wrong place. Here the `None` arm calls a function whose precondition is `false`, so the verifier must prove that arm is never reached:

```una include="program/src/rooms.una#event_at"
--- Event `index` of `events`, which the caller has proven inside the list.
event_at(events: List[Int], index: Int) -> Int
  requires 0 <= index and index < events.len
=
  when events.at(index)
    is Some(event) -> event
    is None -> beyond(index)
```

```una include="program/src/rooms.una#beyond"
--- A read past the events. `requires false` makes every call an obligation that must be
--- unreachable, so the verifier proves that no read of `event_at` lands outside the list.
beyond(index: Int) -> Int
  requires false
=
  0
```

The sweep itself is one loop over the positions of the sorted list:

```una include="program/src/rooms.una#busiest"
--- The peak of `bookings`: the events sorted once, in O(n log n), then walked once, in O(n).
pub busiest(bookings: List[Booking]) -> Peak
=
  const events = sort(events_of(bookings))
  var in_use: Nat = 0
  var most: Nat = 0
  var since: Option[Int of Minute] = None
  for index in 0..<events.len
    const event = event_at(events, index)
    if event mod 2 == 1
      in_use = in_use + 1
      if in_use > most
        most = in_use
        since = Some(minute_of(event))
    else
      -- Each booking starts before it ends, so an end always finds a room in use.
      if in_use > 0
        in_use = in_use - 1
  Peak(rooms: most, since)
```

Three things make the form Una's own:

- **Every read is proven inside the list.** Inside a loop over `0..<events.len`, the verifier knows `index` is in that range, which is the `requires` of `event_at`; and the contract of `at` tells it the `None` arm, with its `requires false`, cannot be reached ([Contracts](/learn/contracts/), [Collections](/learn/collections/)).
- **The count is a `Nat`, and every change to it is checked.** The verifier keeps nothing of a loop's variables from one turn to the next except the refinements of their types ([Loops](/learn/loops/)). So taking one from the count needs the guard `in_use > 0` in the same turn. The comment above the guard says why it never skips an end; the verifier cannot see that, since no contract speaks of what a list holds, and `refused/2` below shows what it answers without the guard.
- **Minutes are a unit, and a length is at least one of them.** `measure Minute` keeps times apart from plain numbers, and `Length` makes a booking of zero minutes a type error wherever one is built ([Kinds](/learn/kinds/); [Editions](/learn/editions/) shows measures).

## The program

```una title="program/src/rooms.una" verified="check, run, test" include="program/src/rooms.una"
module rooms

--- Times and lengths here are whole numbers of minutes.
measure Minute

--- A moment of the day, in minutes after midnight.
pub kind Moment = Int of Minute where it >= 0

--- How long a booking lasts: at least one minute, so every booking ends after it starts.
pub kind Length = Int of Minute where it >= 1

--- One meeting: a room is taken at `start`, for `length` minutes, and is free again at the end.
pub kind Booking
  start: Moment
  length: Length

--- The most rooms in use at once, and the first minute that many are in use.
pub kind Peak
  rooms: Nat
  since: Option[Int of Minute]

--- The minute `booking` frees its room.
finish(booking: Booking) -> Int of Minute = booking.start + booking.length

--- The events of the sweep, two per booking, each one number: twice its minute, plus 1 for a
--- start. At equal minutes an end (even) sorts before a start (odd).
events_of(bookings: List[Booking]) -> List[Int]
=
  var events: List[Int] = []
  for booking in bookings
    events = events.append(item: 2 * booking.start.magnitude() + 1)
    events = events.append(item: 2 * finish(booking).magnitude())
  events

--- The minute of an event: the number halved, rounded down.
minute_of(event: Int) -> Int of Minute = (event / 2).measured()

--- Event `index` of `events`, which the caller has proven inside the list.
event_at(events: List[Int], index: Int) -> Int
  requires 0 <= index and index < events.len
=
  when events.at(index)
    is Some(event) -> event
    is None -> beyond(index)

--- A read past the events. `requires false` makes every call an obligation that must be
--- unreachable, so the verifier proves that no read of `event_at` lands outside the list.
beyond(index: Int) -> Int
  requires false
=
  0

--- The peak of `bookings`: the events sorted once, in O(n log n), then walked once, in O(n).
pub busiest(bookings: List[Booking]) -> Peak
=
  const events = sort(events_of(bookings))
  var in_use: Nat = 0
  var most: Nat = 0
  var since: Option[Int of Minute] = None
  for index in 0..<events.len
    const event = event_at(events, index)
    if event mod 2 == 1
      in_use = in_use + 1
      if in_use > most
        most = in_use
        since = Some(minute_of(event))
    else
      -- Each booking starts before it ends, so an end always finds a room in use.
      if in_use > 0
        in_use = in_use - 1
  Peak(rooms: most, since)

--- A minute of the day as `hh:mm`.
clock(time: Int of Minute) -> Text
=
  const hours = time.magnitude() / 60
  const minutes = time.magnitude() mod 60
  if minutes < 10 then "{hours}:0{minutes}" else "{hours}:{minutes}"

pub main() -> Unit
  uses @console: Console[print]
=
  const day: List[Booking] = [Booking(start: 9 * 60, length: 60),
    Booking(start: 9 * 60 + 30, length: 90), Booking(start: 10 * 60, length: 30),
    Booking(start: 10 * 60, length: 120), Booking(start: 10 * 60 + 15, length: 45),
    Booking(start: 11 * 60, length: 60), Booking(start: 13 * 60, length: 30)
  ]
  const peak = busiest(day)
  @console.print("bookings: {day.len}")
  when peak.since
    is Some(time) -> @console.print("rooms needed: {peak.rooms}, first at {clock(time)}")
    is None -> @console.print("rooms needed: 0")

--- The minute of the day at `hour`:`minute`.
time_of_day(hour: Int, minute: Int) -> Int of Minute = (60 * hour + minute).measured()

--- Whether `time` comes before `than`; any time comes before no time at all.
earlier(time: Int of Minute, than: Option[Int of Minute]) -> Bool
=
  when than
    is Some(other) -> time < other
    is None -> true

--- The peak counted the slow way: at the start of each booking, how many bookings are in use.
--- It compares every booking with every booking, itself included: O(n²). It is the oracle the
--- tests hold `busiest` to.
pairwise(bookings: List[Booking]) -> Peak
=
  var best: Nat = 0
  var since: Option[Int of Minute] = None
  for booking in bookings
    var in_use: Nat = 0
    for other in bookings
      if other.start <= booking.start and booking.start < finish(other)
        in_use = in_use + 1
    if in_use > best or in_use == best and earlier(booking.start, than: since)
      best = in_use
      since = Some(booking.start)
  Peak(rooms: best, since)

--- A day of `count` bookings on the quarter hours from 8:00, each one to eight quarters long,
--- drawn from `seed` by a linear congruential generator.
random_day(seed: Int, count: Int) -> List[Booking]
=
  var state = seed
  var day: List[Booking] = []
  for turn in 0..<count
    state = (state * 1103515245 + 12345) mod 2147483648
    const slot = state / 65536 mod 40
    state = (state * 1103515245 + 12345) mod 2147483648
    const quarters = state / 65536 mod 8 + 1
    const start: Int of Minute = (8 * 60 + 15 * slot).measured()
    const length: Int of Minute = (15 * quarters).measured()
    day = day.append(item: Booking(start, length))
  day

--- Whether `busiest` and `pairwise` agree on `days` random days of 1 to 24 bookings.
agrees_on_random_days(seed: Int, days: Int) -> Bool
=
  var agrees = true
  for day in 0..<days
    const bookings = random_day(seed: seed + day, count: 1 + day mod 24)
    if busiest(bookings) != pairwise(bookings)
      agrees = false
  agrees

test "a meeting that ends at 10:00 frees its room for one that starts at 10:00"
  do busiest([Booking(start: 9 * 60, length: 60), Booking(start: 10 * 60, length: 60)])
  expect result == Peak(rooms: 1, since: Some(time_of_day(hour: 9, minute: 0)))

test "meetings that overlap by one minute need two rooms"
  do busiest([Booking(start: 9 * 60, length: 61), Booking(start: 10 * 60, length: 60)])
  expect result == Peak(rooms: 2, since: Some(time_of_day(hour: 10, minute: 0)))

test "an empty day needs no room"
  do busiest([])
  expect result == Peak(rooms: 0, since: None)

test "one booking needs one room, from its start"
  do busiest([Booking(start: 14 * 60 + 30, length: 25)])
  expect result == Peak(rooms: 1, since: Some(time_of_day(hour: 14, minute: 30)))

test "identical bookings each need a room"
  do busiest([Booking(start: 11 * 60, length: 30), Booking(start: 11 * 60, length: 30),
      Booking(start: 11 * 60, length: 30)
    ])
  expect result == Peak(rooms: 3, since: Some(time_of_day(hour: 11, minute: 0)))

test "the peak is the first moment it is reached, not a later one"
  do busiest([Booking(start: 9 * 60, length: 30), Booking(start: 9 * 60, length: 30),
      Booking(start: 15 * 60, length: 30), Booking(start: 15 * 60, length: 30)
    ])
  expect result == Peak(rooms: 2, since: Some(time_of_day(hour: 9, minute: 0)))

test "the sweep agrees with the pairwise count on 200 random days"
  do agrees_on_random_days(seed: 2026, days: 200)
  expect result
```

`una run .` prints:

```text include="program/expected/output.txt"
bookings: 7
rooms needed: 4, first at 10:15
```

The rooms are four, first at 10:15, not at 10:00: at 10:00 the meeting that started at 9:00 ends before the two that start then. Three things to read in it:

- `pairwise` is the slow answer, kept for the tests: for each booking, it counts the bookings in use at its start. A count only rises at a start, so the peak is at one of them, and the earliest such start is the first moment. It compares every booking with every booking: O(n²).
- `random_day` draws bookings on the quarter hours from 8:00 with a linear congruential generator, so that equal starts, equal ends and meetings that touch are common. Its starts and lengths are proven to be a `Moment` and a `Length` where it builds them.
- `Peak` holds `since` as an `Option`: an empty day has no first moment, and the type says so instead of a time that means "none".

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test rooms "a meeting that ends at 10:00 frees its room for one that starts at 10:00" ... ok
test rooms "meetings that overlap by one minute need two rooms" ... ok
test rooms "an empty day needs no room" ... ok
test rooms "one booking needs one room, from its start" ... ok
test rooms "identical bookings each need a room" ... ok
test rooms "the peak is the first moment it is reached, not a later one" ... ok
test rooms "the sweep agrees with the pairwise count on 200 random days" ... ok

7 tests: 7 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| Every event the sweep reads is inside the list | proven | The `requires` of `event_at`, at its one call, from the range of the loop; and the `requires false` of `beyond`, which the contract of `at` proves unreachable. |
| The count of rooms in use is never below 0 | proven | Its type, `Nat`, at every assignment. The decrease is guarded by `in_use > 0`. |
| The guard never skips an end | by construction | A booking's start is `2 * s + 1` and its end `2 * (s + length)`, larger since `length` is at least 1, so each end sorts after its own start. No contract states what the sorted list holds. The tests and the model below also cover it. |
| Every booking ends after it starts, and starts at or after midnight | proven | The kinds `Length` and `Moment`, wherever a `Booking` is built: in `main`, in the tests and in `random_day`. |
| Times are never mixed with plain numbers | proven | `measure Minute`: a rule of the checker. The event numbers are plain `Int`, left by `magnitude()` and entered by `measured()`. |
| At equal minutes an end comes before a start | tested | It follows from the encoding. Two tests: meetings that touch at 10:00 need one room, and meetings that overlap by one minute need two. The run shows it at 10:00. |
| The answer is the most rooms in use at once, and its first minute | tested | Five tests: an empty day, one booking, three identical bookings, a later peak of the same size, and 200 random days against `pairwise`. Outside the package, a model in Python that counts every minute of the day checked 5,000 random days, 66,470 bookings, with no difference. |
| The answer is at most the number of bookings | tested | The same tests and model. It follows from one count per start, but stating it needs the number of starts among the events, which no contract can count. |
| The sweep ends | by construction | A `for` over a range fixed before it starts. |
| The sort costs O(n log n), the walk O(n) | not checked | The cost the standard library states for `sort`, and one turn per event. Measured, not proven: see Limits. |

Walk one event too far, with `..` in place of `..<`, and the package is refused:

```diff include="program..refused/1:src/rooms.una"
--- a/src/rooms.una
+++ b/src/rooms.una
@@ -57,7 +57,7 @@
   var in_use: Nat = 0
   var most: Nat = 0
   var since: Option[Int of Minute] = None
-  for index in 0..<events.len
+  for index in 0..events.len
     const event = event_at(events, index)
     if event mod 2 == 1
       in_use = in_use + 1
```

`una check .` answers with [U5001](/docs/errors/U5001/). Its counterexample is the smallest day there is: no events at all, where the first read is already past the end.

```text include="refused/1/expected/rendered.txt"
[U5001] Error: precondition `0 <= index and index < events.len` of this call is refuted
    ╭─[ src/rooms.una:61:19 ]
    │
 40 │   requires 0 <= index and index < events.len
    │            ────────────────┬────────────────
    │                            ╰────────────────── requires clause
    │
 61 │     const event = event_at(events, index)
    │                   ───────────┬───────────
    │                              ╰───────────── precondition `0 <= index and index < events.len` of this call is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `0 <= index and index < events.len` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, 0 <= index and index < events.len) else fail <Variant>`
    │
    │ Note 1: obligation ob-7421e32105ea (precondition) is refuted: 0 <= index and index < events.len
    │
    │ Note 2: counterexample: events = List#1, events.len = 0, in_use = 0, index = 0, most = 0, since = None
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

Drop the guard and take one from the count at every end, and the package is refused:

```diff include="program..refused/2:src/rooms.una"
--- a/src/rooms.una
+++ b/src/rooms.una
@@ -66,8 +66,7 @@
         since = Some(minute_of(event))
     else
       -- Each booking starts before it ends, so an end always finds a room in use.
-      if in_use > 0
-        in_use = in_use - 1
+      in_use = in_use - 1
   Peak(rooms: most, since)
 
 --- A minute of the day as `hh:mm`.
```

`una check .` answers with [U5001](/docs/errors/U5001/), and the counterexample is a list of one event, an end, with no room in use. `events_of` never builds such a list, but no contract says so: the verifier knows the length of the list, not what it holds, so the guard stays and the claim that it never fires is by construction.

```text include="refused/2/expected/rendered.txt"
[U5001] Error: refinement `(in_use - 1) >= 0` is refuted
    ╭─[ src/rooms.una:69:16 ]
    │
 69 │       in_use = in_use - 1
    │                ─────┬────
    │                     ╰────── refinement `(in_use - 1) >= 0` is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `(in_use - 1) >= 0` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, (in_use - 1) >= 0) else fail <Variant>`
    │
    │ Note 1: obligation ob-a3fdf745ee84 (refinement) is refuted: (in_use - 1) >= 0
    │
    │ Note 2: counterexample: event = 0, events = List#1, events.len = 1, in_use = 0, in_use (assigned) = -1, index = 0, most = 0, since = None
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

The usual first answers compare every booking with every booking, which costs O(n²), or count the bookings in use at every minute of the span, which costs O(n × m) for m minutes. The sweep line elsewhere is the same as here: build the events, sort them with a comparator that breaks ties, and walk them. The tie rule lives in that comparator, often with a comment, and the reads are checked at run time, if at all, for the inputs that reach them.

Here the tie rule is in the encoding of one number per event, every read is proven inside the list before the program runs, and a booking of zero minutes cannot be built. What stays outside the proofs is what a contract cannot say about a list's elements: that the events are sorted, and that each end follows its start.

## Limits

- Contracts speak of a list's length, not its elements. That each end in the sorted list comes after its own start, that the guard never fires, and that the answer is at most the number of bookings are by construction and tested, not proven.
- The bound on the answer is not proven by any form of the walk. A loop keeps only the refinements of its variables, and a recursion that carries the count in a `requires` bounds it by the number of events, not of bookings: bounding it by the bookings needs the number of starts among the events, a fact about the list's elements, and that the events are twice as many as the bookings is lost in the loop of `events_of`.
- The cost is stated and measured, not proven. With una 0.5.5 on one loaded machine, in user CPU time and with the making up of the bookings subtracted, `busiest` took 0.05 s for 8,000 bookings, 0.10 s for 16,000, 0.19 s for 32,000, 0.39 s for 64,000 and 0.79 s for 128,000: about twice as long for twice the bookings. `pairwise` took 0.98 s for 1,000 bookings, 3.89 s for 2,000, 15.50 s for 4,000 and 62.15 s for 8,000: four times as long for twice the bookings. Timing runs are not part of the check.
- Times are whole minutes from midnight of one day. A meeting may run past midnight, as a minute after 1,439, but bookings over several days need a time that counts the days as well.
- The answer is one number and one minute. Which bookings meet at the peak, or how long it lasts, needs one more walk, or a record of the events kept beside the count.
