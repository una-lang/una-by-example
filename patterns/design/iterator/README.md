---
pattern: 1
title: Iterator
summary: Code must walk a sequence one piece at a time, without building it all first, and without skipping a piece, reading one twice or running past the end.
editions: ["0.5"]
codes: [U5001]
---

# Iterator

A cursor that is a value, a refinement type that keeps it inside its range, and contracts that prove each step moves forward to where the last piece ended.

## The problem

A metrics table needs a backfill: a hundred hours of history, loaded a day at a time, because a single load of everything is too large for the service that takes it. The code that loads should not care how the hours are cut. It asks for the next window until there is none. The cutting has three ways to go wrong, all of them quiet: a window skipped, so an hour is missing; a window that overlaps the last, so an hour is loaded twice; and a last window that runs past the end. A backfill that stops halfway should also be able to start again from where it stood.

## How it works

An iterator hands out a sequence one piece at a time to code that asks for the next piece until there is none. The code that uses the pieces does not know how they are made or cut. Reach for it when a sequence is computed as it goes, is too large to build at once, or is cut in a way the consumer should not care about. When the walk must stop and start again later, the position has to be something the caller can keep. For a list or a range that already exists, a `for` or the prelude's `map` and `fold` walk it with no iterator at all.

`drain` walks the cursor of this entry by recursion, and the labels give the positions the run's cursors stand at:

```mermaid
flowchart TD
    accTitle: drain asks has_next, loads the current window and calls itself on the advanced cursor until the cursor stands at its stop. The run drains once from hour 0 and once from a cursor kept at hour 72
    W["windows(first: 0, stop: 100, width: 24): the Cursor at 0"] --> D["drain(cursor)"]
    K["skip(span, count: 3): a kept Cursor at 72"] --> D
    D --> H{"has_next(cursor): is at less than stop?"}
    H -->|"no, at 100"| Z["Answer 0"]
    H -->|"yes, at 0, 24, 48, 72 or 96"| C["current(cursor): the Window from at to the smaller of at + width and stop"]
    C --> L["@loader.load(window): 960 rows, or 160 for hours 96 to 100"]
    L --> A["advance(cursor): the Cursor at the end of that window"]
    A --> R["drain(advance(cursor)), and answer the rows plus the rest"]
    R --> D
    Z -->|"each call returns its rows plus the rest"| T["4000 rows from hour 0, 1120 rows from hour 72"]
```

The usual iterator is an object whose `next` moves a hidden position and returns the piece; here `current` and `advance` are two functions with no effects, and the cursor is a value that can be kept as a checkpoint.

## Una's form

For a sequence that already exists, Una needs no iterator: `for` walks a range or a list, and the prelude's `map`, `filter` and `fold` walk a list ([Loops](/learn/loops/), [Collections](/learn/collections/)). This entry is about a sequence that is computed one piece at a time.

The iterator is a value, `Cursor`, a record refined so that its position is never past its stop. A [refined kind](/learn/contracts/) is a type, so every function that answers a `Cursor` must prove it, and every function that takes one may rely on it:

```una include="program/src/backfill.una#Width..Cursor"
--- A width of a window, in hours: at least one.
pub kind Width = Int where it >= 1

--- Hours from `start` up to `end`, `end` left out.
pub kind Span
  start: Int
  end: Int

--- A span that holds at least one hour.
pub kind Window = Span where it.start < it.end

--- A walk over the hours from `at` up to `stop`, in windows of `width` hours.
pub kind Walk
  at: Int
  stop: Int
  width: Width

--- Where a walk stands: never past its stop. A cursor is a value, so keeping it, copying it
--- or starting again from it costs nothing and changes nothing.
pub kind Cursor = Walk where it.at <= it.stop
```

Stepping is two functions, as `has_next` and `next` are elsewhere: `current` gives the window the cursor stands on, and `advance` gives the cursor on the next one. Their contracts pin the end of the window and the position of the next cursor to the same number, the smaller of `at + width` and `stop`:

```una include="program/src/backfill.una#current..advance"
--- The window the cursor stands on: it starts at the cursor, and ends after `width` hours or
--- at the stop, whichever comes first.
pub current(cursor: Cursor) -> Window
  requires has_next(cursor)
  ensures result.start == cursor.at
  ensures result.end <= cursor.at + cursor.width and result.end <= cursor.stop
  ensures result.end == cursor.at + cursor.width or result.end == cursor.stop
=
  Span(start: cursor.at, end: min(cursor.at + cursor.width, b: cursor.stop))

--- The cursor on the next window. Its position is pinned by the same three facts as the end of
--- the current window, so the next window starts where this one ends.
pub advance(cursor: Cursor) -> Cursor
  requires has_next(cursor)
  ensures result.at > cursor.at
  ensures result.at <= cursor.at + cursor.width and result.at <= cursor.stop
  ensures result.at == cursor.at + cursor.width or result.at == cursor.stop
  ensures result.stop == cursor.stop and result.width == cursor.width
=
  Walk(at: min(cursor.at + cursor.width, b: cursor.stop), stop: cursor.stop, width: cursor.width)
```

What makes the form Una's own is that the three ways to go wrong are obligations. A `Window` is refined to hold at least one hour, so no window is empty. `advance` answers a `Cursor`, so it can never step past the stop. `result.at > cursor.at` says each step moves forward. And because the cursor is a value, not an object with a hidden position, a copy of it is a checkpoint: keep it, and a later walk starts again from it.

## The program

:::steps
```una title="program/src/backfill.una" verified="check, run, test" include="program/src/backfill.una"
module backfill

--- A width of a window, in hours: at least one.
pub kind Width = Int where it >= 1

--- Hours from `start` up to `end`, `end` left out.
pub kind Span
  start: Int
  end: Int

--- A span that holds at least one hour.
pub kind Window = Span where it.start < it.end

--- A walk over the hours from `at` up to `stop`, in windows of `width` hours.
pub kind Walk
  at: Int
  stop: Int
  width: Width

--- Where a walk stands: never past its stop. A cursor is a value, so keeping it, copying it
--- or starting again from it costs nothing and changes nothing.
pub kind Cursor = Walk where it.at <= it.stop

--- A walk over the hours from `first` up to `stop`.
pub windows(first: Int, stop: Int, width: Width) -> Cursor
  requires first <= stop
=
  Walk(at: first, stop, width)

--- Whether the walk has a window left.
pub predicate reflect has_next(cursor: Cursor) -> Bool = cursor.at < cursor.stop

--- The window the cursor stands on: it starts at the cursor, and ends after `width` hours or
--- at the stop, whichever comes first.
pub current(cursor: Cursor) -> Window
  requires has_next(cursor)
  ensures result.start == cursor.at
  ensures result.end <= cursor.at + cursor.width and result.end <= cursor.stop
  ensures result.end == cursor.at + cursor.width or result.end == cursor.stop
=
  Span(start: cursor.at, end: min(cursor.at + cursor.width, b: cursor.stop))

--- The cursor on the next window. Its position is pinned by the same three facts as the end of
--- the current window, so the next window starts where this one ends.
pub advance(cursor: Cursor) -> Cursor
  requires has_next(cursor)
  ensures result.at > cursor.at
  ensures result.at <= cursor.at + cursor.width and result.at <= cursor.stop
  ensures result.at == cursor.at + cursor.width or result.at == cursor.stop
  ensures result.stop == cursor.stop and result.width == cursor.width
=
  Walk(at: min(cursor.at + cursor.width, b: cursor.stop), stop: cursor.stop, width: cursor.width)

--- The hours between the end of the current window and the start of the next: none. The two
--- contracts above pin both to the same number, and this one makes the verifier say so.
pub gap(cursor: Cursor) -> Int
  requires has_next(cursor)
  ensures result == 0
=
  advance(cursor).at - current(cursor).end

--- The cursor `count` windows further on, or at the stop if the walk ends first.
pub skip(cursor: Cursor, count: Nat) -> Cursor
  ensures result.stop == cursor.stop and result.at >= cursor.at
=
  if count == 0 or not has_next(cursor)
    cursor
  else
    skip(advance(cursor), count: count - 1)

--- Where the rows of a window go. It answers how many rows it loaded.
pub capability Loader
  op load(window: Window) -> Int
    ensures result >= 0

--- Loads every window from the cursor to the stop, in order, and answers the rows loaded.
pub drain(cursor: Cursor) -> Int
  ensures result >= 0
  uses @loader: Loader[load]
=
  if has_next(cursor)
    const rows = @loader.load(current(cursor))
    const rest = drain(advance(cursor))
    rows + rest
  else
    0

--- Rows the stand-in table holds for each hour.
const rows_per_hour: Nat = 40

--- A stand-in for the table: it says what it loads, at `rows_per_hour` rows an hour.
pub handler printed() for Loader
  uses @console: Console[print]
  op load(window) =
    const rows = rows_per_hour * (window.end - window.start)
    @console.print("  hours {window.start}..<{window.end}: {rows} rows")
    rows

--- A stand-in that loads nothing and counts the hours: for tests.
pub handler hours() for Loader
  op load(window) = window.end - window.start

--- A stand-in that loads nothing and counts the windows: for tests.
pub handler counted() for Loader
  op load(window) = 1

pub main() -> Unit
  uses @console: Console[print]
=
  const span = windows(first: 0, stop: 100, width: 24)
  @console.print("backfill of hours 0..<100, a day at a time:")
  const rows = drain(span) with @loader = printed()
  @console.print("{rows} rows")
  const kept = skip(span, count: 3)
  @console.print("again, from a cursor kept after 3 windows ({kept}):")
  const again = drain(kept) with @loader = printed()
  @console.print("{again} rows")

test "the windows cover every hour once"
  given @loader = hours()
  do drain(windows(first: 7, stop: 107, width: 24))
  expect result == 100

test "100 hours in windows of 24 are 5 windows, the last one short"
  given @loader = counted()
  do drain(windows(first: 0, stop: 100, width: 24))
  expect result == 5

test "an empty span has no window"
  given @loader = counted()
  do drain(windows(first: 50, stop: 50, width: 24))
  expect result == 0

test "skipping past the end stops at the end"
  do skip(windows(first: 0, stop: 100, width: 24), count: 9).at
  expect result == 100
```

1. **`Walk(at: first, stop, width)`.** `stop` and `width` are [punned](/learn/functions/calls-in-depth-labels-the-order-of-evaluation-method-calls-on-your-own-kinds/#punning-a-name-that-matches), short for `stop: stop` and `width: width`: the parameters of `windows` have the fields' names. The field `at` takes `first`, a name of its own, so it is written with its label.
:::

`una run .` loads hours 0 to 100 a day at a time, then starts again from a cursor kept after three windows:

```text include="program/expected/output.txt"
backfill of hours 0..<100, a day at a time:
  hours 0..<24: 960 rows
  hours 24..<48: 960 rows
  hours 48..<72: 960 rows
  hours 72..<96: 960 rows
  hours 96..<100: 160 rows
4000 rows
again, from a cursor kept after 3 windows (Walk(at: 72, stop: 100, width: 24)):
  hours 72..<96: 960 rows
  hours 96..<100: 160 rows
1120 rows
```

Three things to read in it:

- `drain` knows nothing of widths and stops. It asks `has_next`, loads `current`, and walks on from `advance`. The cutting can change without a change to it.
- `has_next` is a `predicate reflect`, so the verifier reads its body: under `if has_next(cursor)`, the precondition of `current` and `advance` holds.
- `gap` is a function whose only job is its contract. It states that the next window starts where the current one ends, and the verifier proves it from the contracts of `current` and `advance`.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test backfill "the windows cover every hour once" ... ok
test backfill "100 hours in windows of 24 are 5 windows, the last one short" ... ok
test backfill "an empty span has no window" ... ok
test backfill "skipping past the end stops at the end" ... ok

4 tests: 4 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| No window is empty | proven | `current` answers a `Window`, refined by `it.start < it.end`. |
| No cursor is past its stop, and no window ends past the stop | proven | The refinement of `Cursor`, and the `ensures` of `current`. |
| No window is wider than the width | proven | The `ensures` of `current`. |
| The next window starts where the current one ends: no hour skipped, none read twice | proven | The `ensures result == 0` of `gap`, from the contracts of `current` and `advance`. |
| Each step moves the cursor forward | proven | `ensures result.at > cursor.at` of `advance`. |
| `drain` and `skip` keep their contracts | proven | Their `ensures`, with the recursive call assumed to keep them. |
| The walk ends | not checked | Termination is not checked. It does end, since the stop never changes and each step moves the cursor forward by at least one hour. |
| 100 hours in windows of 24 make 5 windows that cover every hour once | tested | Four tests, for the spans they name. |
| The loader keeps what it is given | not checked | `printed` stands in for it; a real loader would be a Una handler that uses a capability of the host, such as `Http`, whose answers are assumed. |

Advance by the full width, without stopping at the end:

```diff include="program..refused/1:src/backfill.una"
--- a/src/backfill.una
+++ b/src/backfill.una
@@ -49,7 +49,7 @@
   ensures result.at == cursor.at + cursor.width or result.at == cursor.stop
   ensures result.stop == cursor.stop and result.width == cursor.width
 =
-  Walk(at: min(cursor.at + cursor.width, b: cursor.stop), stop: cursor.stop, width: cursor.width)
+  Walk(at: cursor.at + cursor.width, stop: cursor.stop, width: cursor.width)
 
 --- The hours between the end of the current window and the start of the next: none. The two
 --- contracts above pin both to the same number, and this one makes the verifier say so.
```

`una check .` answers with [U5001](/docs/errors/U5001/), twice: the new cursor breaks the refinement of `Cursor`, and the contract of `advance`. The counterexample is the solver's model, not a run: a cursor one hour before its stop, with a width of 2, steps past the stop.

```text include="refused/1/expected/rendered.txt"
[U5001] Error: refinement `result.at <= result.stop` is refuted
    ╭─[ src/backfill.una:52:3 ]
    │
 22 │ pub kind Cursor = Walk where it.at <= it.stop
    │                              ────────┬───────
    │                                      ╰───────── where clause
    │
 52 │   Walk(at: cursor.at + cursor.width, stop: cursor.stop, width: cursor.width)
    │   ─────────────────────────────────────┬────────────────────────────────────
    │                                        ╰────────────────────────────────────── refinement `result.at <= result.stop` is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `result.at <= result.stop` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, result.at <= result.stop) else fail <Variant>`
    │
    │ Note 1: obligation ob-d85c4edcd361 (refinement) is refuted: result.at <= result.stop
    │
    │ Note 2: counterexample: cursor = Walk#0, cursor.at = -1, cursor.stop = 0, cursor.width = 2, result = Walk#1, result.at = 1, result.stop = 0
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
[U5001] Error: postcondition of `advance` is refuted
    ╭─[ src/backfill.una:52:3 ]
    │
 48 │   ensures result.at <= cursor.at + cursor.width and result.at <= cursor.stop
    │           ─────────────────────────────────┬────────────────────────────────
    │                                            ╰────────────────────────────────── ensures clause
    │
 52 │   Walk(at: cursor.at + cursor.width, stop: cursor.stop, width: cursor.width)
    │   ─────────────────────────────────────┬────────────────────────────────────
    │                                        ╰────────────────────────────────────── postcondition of `advance` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `result.at <= cursor.at + cursor.width and result.at <= cursor.stop` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-91f074c413f1 (postcondition) is refuted: result.at <= cursor.at + cursor.width and result.at <= cursor.stop
    │
    │ Note 2: counterexample: cursor = Walk#0, cursor.at = -1, cursor.stop = 0, cursor.width = 2, result = Walk#1, result.at = 1
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

The Iterator pattern is usually an object with a hidden position and two methods, `hasNext` and `next`, where `next` moves the position and returns the element. The rules that `next` must not be called past the end, and that the elements must not overlap, live in the documentation. Languages with generators write the same as a function that yields, whose position is hidden in a suspended call.

In Una the position is a field of a value. Nothing is hidden, nothing changes in place, and `advance` answers a new cursor instead of moving the old one. The rules are contracts the verifier proves.

## Limits

- Termination is not checked. `drain` and `skip` are recursive, and their contracts are proven only assuming the recursive call keeps them; the proof of a forward step is what makes the walk end, but no tool closes that argument.
- The contracts cover one step and the seam between two. That the windows together cover every hour from the first to the stop follows from them, and a test shows it for one span; no single obligation states it.
- There is no generic iterator. A `Cursor` walks hours; a cursor over another sequence is another kind with its own `current` and `advance`. Una's `for` takes a range or a list, not a cursor.
- A handler keeps no state between calls, so the cursor cannot live in a capability. Whoever walks it holds it, which is also what makes it a checkpoint.
