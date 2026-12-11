---
pattern: 1
title: Topological sort
summary: Steps wait for other steps; in which order can they run, and what happens when two of them wait for each other?
editions: ["0.5"]
codes: [U5002]
---

# Topological sort

An order where every step follows what it waits for, or a declared failure when there is none.

## The problem

A build has steps: fetch the sources, configure, compile, test, package. Some steps wait for others. A build tool must run them in an order where no step starts before the steps it waits for. Kahn's method counts, for each step, how many steps it still waits for, runs the steps that wait for nothing, and lowers the counts of the steps they unlock. When steps wait for each other in a cycle, no order exists, and the usual bug is to return the steps placed so far as if they were the whole plan.

## How it works

A topological sort puts the nodes of a directed graph in an order where every node comes after the nodes that point to it. This method counts, for each node, the edges that come into it, starts from the nodes whose count is 0, and lowers the counts of the nodes each one unlocks, adding a node to the ready ones when its count falls to 0. When nodes wait for each other in a cycle, their counts never fall to 0, and the order comes out shorter than the graph. Reach for it to plan builds, migrations or courses, anything where steps wait for other steps. A depth-first search gives such an order too, but the counts make the steps that are ready at the same time visible, and when the question is the fewest edges from one start rather than an order, [breadth-first search](/patterns/structures-and-algorithms/breadth-first-search/) is the tool.

The function `order_of` runs one turn per step, then checks that every step was placed:

```mermaid
flowchart TD
    accTitle: The loop of order_of, which counts what each step waits for, runs the ready steps one turn at a time, lowers the counts of the steps they unlock, and fails with Cycle when not every step was placed
    count["waits: for each step, how many steps unlock it"] --> seed["ready: every step whose count is 0, in number order"]
    seed --> turn{"a turn left, one per step?"}
    turn -- yes --> pop{"ready gives a step?"}
    pop -- no --> turn
    pop -- yes --> place["append the step to done"]
    place --> later{"another step it unlocks?"}
    later -- yes --> lower["lower that step's count by 1"]
    lower --> was{"was the count 1?"}
    was -- yes --> push["push that step on ready"]
    push --> later
    was -- no --> later
    later -- no --> turn
    turn -- no --> check{"done holds every step?"}
    check -- yes --> plan["return done"]
    check -- no --> cycle["fail with Cycle, left: how many steps were not placed"]
```

Most versions loop while a step is ready; this one takes exactly one turn per step, fixed before the loop starts, and a turn with nothing ready does nothing.

For V steps and E edges, Kahn's method takes O(V + E) time and O(V) space. Counting the waits reads each edge once. Each step is popped at most once, since it is pushed only when its count reaches 0, and the edges out of it are read then: E more reads. Each read costs one `at` and one `set`, and each `push`, `pop` and `append` O(1), amortized. The counts, the queue and the plan hold at most V entries each.

## Una's form

The cycle is not a special value hidden in the result. It is a failure, declared in the header with `fails`, and so is a step that unlocks a step the plan does not have: `Missing` names it, where skipping it would give a plan that leaves a wait out. The header also promises that a plan that comes back holds one entry per step:

```una include="program/src/build.una#Planning..order_of"
--- Why no order exists: steps that wait for each other, or a step that is not in the plan.
pub kind Planning = Cycle(left: Int) | Missing(step: Int)

--- An order of the steps in which each step comes after every step it waits for.
--- `unlocks` lists, for each step, the steps that wait for it. It fails when some steps wait
--- for each other in a cycle, and says how many steps were left, and when a step unlocks a step
--- that does not exist, and names it.
pub order_of(unlocks: List[List[Int]]) -> List[Int]
  ensures result.len == unlocks.len
  fails Planning
=
  var waits = unlocks.map(each: fn(next) -> 0)
  for next in unlocks
    for step in next
      when waits.at(index: step)
        is Some(count) ->
          edit waits.set(index: step, item: count + 1)
        is None -> fail Missing(step)
  var ready: Queue[Int] = empty_queue()
  for step in 0..<unlocks.len
    if waits.at(index: step) == Some(0)
      edit ready.push(item: step)
  var done: List[Int] = []
  for turn in 0..<unlocks.len
    const next = edit ready.pop()
    when next
      is Some(step) ->
        done = done.append(item: step)
        for later in unlocks.at(index: step).or_else(default: [])
          when waits.at(index: later)
            is Some(count) ->
              edit waits.set(index: later, item: count - 1)
              if count == 1
                edit ready.push(item: later)
            is None -> unit
      is None -> unit
  if done.len != unlocks.len
    fail Cycle(left: unlocks.len - done.len)
  done
```

A function that `fails` can only be called where its failure is handled, with an `if error` clause or by `attempt`, which turns it into a `Result`. The check at the end, `if done.len != unlocks.len`, is what makes `ensures result.len == unlocks.len` hold on every normal return. [Failure](/learn/failure/) teaches `fails`, `fail` and `attempt`; [loops](/learn/loops/) and [collections](/learn/collections/) teach the rest, and `std.collections` is in [section 10.6](/learn/collections/#s10-6).

## The program

```una title="program/src/build.una" verified="check, run, test" include="program/src/build.una"
module build

import std.collections (Queue, empty_queue)

--- Why no order exists: steps that wait for each other, or a step that is not in the plan.
pub kind Planning = Cycle(left: Int) | Missing(step: Int)

--- An order of the steps in which each step comes after every step it waits for.
--- `unlocks` lists, for each step, the steps that wait for it. It fails when some steps wait
--- for each other in a cycle, and says how many steps were left, and when a step unlocks a step
--- that does not exist, and names it.
pub order_of(unlocks: List[List[Int]]) -> List[Int]
  ensures result.len == unlocks.len
  fails Planning
=
  var waits = unlocks.map(each: fn(next) -> 0)
  for next in unlocks
    for step in next
      when waits.at(index: step)
        is Some(count) ->
          edit waits.set(index: step, item: count + 1)
        is None -> fail Missing(step)
  var ready: Queue[Int] = empty_queue()
  for step in 0..<unlocks.len
    if waits.at(index: step) == Some(0)
      edit ready.push(item: step)
  var done: List[Int] = []
  for turn in 0..<unlocks.len
    const next = edit ready.pop()
    when next
      is Some(step) ->
        done = done.append(item: step)
        for later in unlocks.at(index: step).or_else(default: [])
          when waits.at(index: later)
            is Some(count) ->
              edit waits.set(index: later, item: count - 1)
              if count == 1
                edit ready.push(item: later)
            is None -> unit
      is None -> unit
  if done.len != unlocks.len
    fail Cycle(left: unlocks.len - done.len)
  done

--- One line that says what came of a plan.
report(planned: Result[List[Int], Planning], steps: List[Text]) -> Text
=
  when planned
    is Ok(done) -> done.map(each: fn(step) -> steps.at(index: step).or_else(default: "?")).join(separator: ", ")
    is Err(problem) ->
      when problem
        is Cycle(left) -> "a cycle: {left} steps left"
        is Missing(step) -> "no step {step}"

pub main() -> Unit
  uses @console: Console[print]
=
  const steps = ["fetch", "configure", "compile", "test", "package"]
  const unlocks = [[1, 2], [2], [3, 4], [4], []]
  const planned = attempt order_of(unlocks)
  @console.print(report(planned, steps))
  const looped = attempt order_of([[1], [2, 3], [1], []])
  @console.print(report(looped, steps))

test "a chain keeps its order"
  do order_of([[1], [2], []])
  expect result == [0, 1, 2]

test "independent steps keep their numbering"
  do order_of([[], [], []])
  expect result == [0, 1, 2]

test "two steps that wait for each other fail"
  do order_of([[1], [0]])
  expect fails Cycle

test "a step that unlocks a step not in the plan fails, and is named"
  do report(attempt order_of([[1, 7], []]), steps: ["fetch", "test"])
  expect result == "no step 7"
```

`una run .` prints the order of the five steps, then the answer for a plan in which steps 1 and 2 wait for each other:

```text include="program/expected/output.txt"
fetch, configure, compile, test, package
a cycle: 3 steps left
```

Three things to read in it:

- `main` calls `order_of` with `attempt`, which gives a `Result`, and `report` reads both cases. Its `or_else(default: "?")` prints `?` for a step that has no name in `steps`, a shorter list than the plan, since `at` gives `None` past the end of a list. A call with neither `attempt` nor an `if error` clause is refused with U3007.
- A step is pushed onto the queue exactly when its count falls from 1 to 0, so each step enters the queue at most once, and `unlocks.len` turns are enough.
- Each write to `waits` sits in an arm where `at` gave `Some`, so the verifier knows the index is inside the list, and a step number that does not exist is skipped.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test build "a chain keeps its order" ... ok
test build "independent steps keep their numbering" ... ok
test build "two steps that wait for each other fail" ... ok
test build "a step that unlocks a step not in the plan fails, and is named" ... ok

4 tests: 4 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| A plan that comes back holds one entry per step | proven | The `ensures` of `order_of`, on its only normal return. |
| A cycle or a missing step is never ignored by a caller | proven | A rule of the checker: a call of a function that `fails` must handle the failure. |
| Every write to the counts is inside the list | proven | The precondition of `set`, at both calls. |
| The sort ends | by construction | Every loop walks a range or a list fixed before it starts. |
| Each step comes after the steps it waits for | tested | The run and three tests, for the plans they name. |
| A plan holds each step once | by construction | A step is pushed only when its count reaches 0, which happens once. No contract states it. |
| A step that unlocks a step not in the plan fails with `Missing`, which names it | tested | The last test, through `report`. |
| The sort takes O(V + E) time and O(V) space | by construction | Each edge is read twice and each step popped once, with O(1) list and queue operations as the standard library states. No test measures time. |

Drop the final check, and return whatever was placed, and the package is refused:

```diff include="program..refused/1:src/build.una"
--- a/src/build.una
+++ b/src/build.una
@@ -38,8 +38,6 @@
                 edit ready.push(item: later)
             is None -> unit
       is None -> unit
-  if done.len != unlocks.len
-    fail Cycle(left: unlocks.len - done.len)
   done
 
 --- One line that says what came of a plan.
```

This time `una check .` answers with [U5002](/docs/errors/U5002/), "could not be proven", not with a counterexample. After the loop, the verifier knows nothing about the length of `done`, and its message says so. An unknown is an error, never a pass, so the promise needs a way to be proven: the check that the page removed is one, and a helper with an `edit` parameter is another, as Limits says.

```text include="refused/1/expected/rendered.txt"
[U5002] Error: postcondition of `order_of` could not be proven (the loop forgets every fact about the list `done` and the list `waits` but the refinements of their types, and the length of `done` and `waits` when the loop only `set`s its elements, so the counterexample sets `done` and `waits` freely; state what one iteration does as the `ensures` of a helper with an `edit` parameter, and call the helper in the loop)
    ╭─[ src/build.una:13:11 ]
    │
 13 │   ensures result.len == unlocks.len
    │           ────────────┬────────────
    │                       ╰────────────── postcondition of `order_of` could not be proven (the loop forgets every fact about the list `done` and the list `waits` but the refinements of their types, and the length of `done` and `waits` when the loop only `set`s its elements, so the counterexample sets `done` and `waits` freely; state what one iteration does as the `ensures` of a helper with an `edit` parameter, and call the helper in the loop)
    │                       │
    │                       ╰────────────── ensures clause
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `result.len == unlocks.len` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-97087aa431b6 (postcondition) is unknown: result.len == unlocks.len
    │
    │ Note 2: run `una explain U5002` for an explanation
────╯
```

## What it replaces elsewhere

Elsewhere a topological sort returns a list, and a cycle is a special case: an exception, an empty list, a null, or a flag the caller is meant to test. Forgetting to test it gives a build that skips steps. In Una the cycle is a variant of a declared failure kind, the caller must handle it to compile, and the length of a plan that does come back is proven.

## Limits

- The order itself is not proven. The contracts can speak of the plan's length, not of which step comes before which, so "every step after the steps it waits for" is tested.
- The proof of the length comes from the check at the end, not from the loop. As the refused change shows, the verifier forgets what a loop does to a list it appends to. The message of U5002 proposes the way around it: a helper with an `edit` parameter, whose `ensures` states one turn.
- `Cycle` reports how many steps were left, not which steps form the cycle. Finding the cycle is a second search.
