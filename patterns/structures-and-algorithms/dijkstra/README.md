---
pattern: 1
title: Dijkstra's shortest paths
summary: What is the shortest distance by road from one town to every other, when roads have lengths and no length is negative?
editions: ["0.5"]
codes: [U5001, U5002]
---

# Dijkstra's shortest paths

A priority queue of towns, closest first, and a road whose length cannot be negative because a refinement type says so.

## The problem

A delivery firm has towns joined by roads of known length. For one depot, it wants the shortest distance to every town, and a mark for the towns no road reaches. Dijkstra's method settles the closest town not yet settled, again and again, and tries each road out of it. It is right only when no road has a negative length: one negative road, from a bad import or a sign error, and the answers are wrong with no error at all.

## How it works

Dijkstra's method finds the shortest distance from one start to every node of a graph whose edges have lengths. It keeps the nodes found so far in a priority queue, takes the closest one, and tries each edge out of it, and a node taken at its least distance is settled for good. That last step holds only when no length is negative. Reach for it for road maps, network costs and any graph whose lengths are 0 or more. When every edge counts the same, [Breadth-first search](/patterns/structures-and-algorithms/breadth-first-search/) gives the same answer with a plain queue, and a graph with negative lengths needs a slower method that tries every edge again in each round.

The run of this entry, on the map of `main`, where each line stands for two roads of the same length, one each way, and each town shows the distance the program prints from town 0:

```mermaid
flowchart LR
    accTitle: Seven towns and nine pairs of roads with their lengths in km. From town 0 the distances are 0, 7, 9, 20, 20, 11, and None for town 6, which no road reaches. Town 5 is reached at 11 km through town 2, not by its direct road of 14 km
    T0["town 0, start: 0 km"]
    T1["town 1: 7 km"]
    T2["town 2: 9 km"]
    T3["town 3: 20 km"]
    T4["town 4: 20 km"]
    T5["town 5: 11 km"]
    T6["town 6, no road: None"]
    T0 ---|"7 km"| T1
    T0 ---|"9 km"| T2
    T0 ---|"14 km"| T5
    T1 ---|"10 km"| T2
    T1 ---|"15 km"| T3
    T2 ---|"11 km"| T3
    T2 ---|"2 km"| T5
    T3 ---|"6 km"| T4
    T4 ---|"9 km"| T5
```

The queue cannot lower a priority, so a town can wait in it twice and its older entry is skipped, and the main loop takes a fixed number of turns, one more than the number of roads, where the textbook form loops while the queue is not empty.

With this lazy deletion, for V towns and E roads, the search takes O((V + E) log E) time and O(V + E) space. Every push after the first follows a road out of a town as it is settled, and each town is settled once, so the queue receives at most E + 1 entries, and each push and pop costs O(log E) comparisons, amortized. A stale entry costs one pop and one comparison. Counting the roads and making the table cost O(V + E). The table holds V entries and the queue at most E + 1. A queue that could lower a priority would hold at most V entries, for O((V + E) log V); since E is below V², log E is below 2 log V, and the two bounds are the same.

## Una's form

The rule "no negative road" is in the type of a road. A field of type `Nat` holds only whole numbers from 0 up, and every value that flows into it is a proof obligation:

```una include="program/src/roads.una#Road"
--- A road out of a town: the town it leads to, and its length in kilometers.
pub kind Road
  to: Int
  km: Nat
```

The waiting towns are a `PriorityQueue` from `std.collections`, made with `lowest_first()`, so `pop_ranked` gives the town of the least distance, with that distance. Each entry of the table is an `Option[Int]`: `Some(km)` for a town the search has reached, and `None` for one it has not, the value every entry starts with. "Not reached" is in the type, not in a number such as -1 that a caller could add to a distance by mistake. `shorter` compares a new way with what is known, and a town not reached yet loses to any way at all. The verifier proves the same facts as with plain numbers, since its contracts speak of the table's length, not of its entries. The header of `shortest` promises one entry per town, and asks for a depot that is a town:

```una include="program/src/roads.una#shorter..shortest:header"
--- Whether a way of `through` km beats the distance `known` so far, `None` for a town not reached yet.
shorter(through: Int, known: Option[Int]) -> Bool
=
  when known
    is Some(km) -> through < km
    is None -> true

--- The shortest distance from `start` to each town of `map`, or `None` for a town it cannot reach.
--- `map` lists, for each town, the roads out of it.
pub shortest(map: List[List[Road]], start: Int) -> List[Option[Int]]
  requires 0 <= start and start < map.len
  ensures result.len == map.len
```

Refined types are taught in [contracts](/learn/contracts/), loops in [loops](/learn/loops/), lists in [collections](/learn/collections/), and `std.collections` in [section 10.6](/learn/collections/the-collections-module/#s10-6).

## The program

```una title="program/src/roads.una" verified="check, run, test" include="program/src/roads.una"
module roads

import std.collections (PriorityQueue, lowest_first)

--- A road out of a town: the town it leads to, and its length in kilometers.
pub kind Road
  to: Int
  km: Nat

--- Whether a way of `through` km beats the distance `known` so far, `None` for a town not reached yet.
shorter(through: Int, known: Option[Int]) -> Bool
=
  when known
    is Some(km) -> through < km
    is None -> true

--- The shortest distance from `start` to each town of `map`, or `None` for a town it cannot reach.
--- `map` lists, for each town, the roads out of it.
pub shortest(map: List[List[Road]], start: Int) -> List[Option[Int]]
  requires 0 <= start and start < map.len
  ensures result.len == map.len
=
  var roads = 0
  for out in map
    roads = roads + out.len
  var dist: List[Option[Int]] = map.map(each: fn(out) -> None)
  edit dist.set(index: start, item: Some(0))
  var waiting: PriorityQueue[Int, Int] = lowest_first()
  edit waiting.push(item: start, priority: 0)
  for turn in 0..roads
    const next = edit waiting.pop_ranked()
    when next
      is Some(ranked) ->
        const town = ranked.item
        const here = ranked.priority
        if dist.at(index: town) == Some(Some(here))
          const out = when map.at(index: town)
            is Some(listed) -> listed
            is None -> outside(town)
          for road in out
            const through = here + road.km
            when dist.at(index: road.to)
              is Some(known) ->
                if shorter(through, known)
                  edit dist.set(index: road.to, item: Some(through))
                  edit waiting.push(item: road.to, priority: through)
              is None -> unit
      is None -> unit
  dist

--- What a read outside the map would give. `requires false` holds at no call, so the verifier
--- must prove that no call reaches it: every town `shortest` settles is in the map.
outside(town: Int) -> List[Road]
  requires false
=
  []

pub main() -> Unit
  uses @console: Console[print]
=
  const map = [[Road(to: 1, km: 7), Road(to: 2, km: 9), Road(to: 5, km: 14)],
    [Road(to: 0, km: 7), Road(to: 2, km: 10), Road(to: 3, km: 15)],
    [Road(to: 0, km: 9), Road(to: 1, km: 10), Road(to: 3, km: 11), Road(to: 5, km: 2)],
    [Road(to: 1, km: 15), Road(to: 2, km: 11), Road(to: 4, km: 6)],
    [Road(to: 3, km: 6), Road(to: 5, km: 9)],
    [Road(to: 0, km: 14), Road(to: 2, km: 2), Road(to: 4, km: 9)], []
  ]
  const from_zero = shortest(map, start: 0)
  @console.print("km from town 0: {from_zero}")

test "the longer path of fewer roads loses"
  do shortest([[Road(to: 1, km: 10), Road(to: 2, km: 1)], [], [Road(to: 1, km: 2)]], start: 0)
  expect result == [Some(0), Some(3), Some(1)]

test "a town with no road to it is not reached"
  do shortest([[Road(to: 1, km: 4)], [], []], start: 0)
  expect result == [Some(0), Some(4), None]

test "a road of length zero is allowed"
  do shortest([[Road(to: 1, km: 0)], []], start: 0)
  expect result == [Some(0), Some(0)]
```

`una run .` prints the distances from town 0. Town 6 has no road to it.

```text include="program/expected/output.txt"
km from town 0: [Some(0), Some(7), Some(9), Some(20), Some(20), Some(11), None]
```

Four things to read in it:

- A town can be in the queue more than once, with an old distance. `dist.at(index: town) == Some(Some(here))` skips a town whose distance has improved since it was pushed. This is the usual "lazy" form, since the queue has no way to lower a priority.
- The main loop has a fixed number of turns: one more than the number of roads. Each push after the first follows a road out of a settled town, and with no negative road, each town is settled once, so no road is followed twice.
- The read `map.at(index: town)` has no default to hide behind: its `None` arm calls `outside`, whose `requires false` holds at no call. The verifier proves the arm is never taken from the check just above it: `dist.at(index: town)` gave a value, so `town` is an index of `dist`, and `dist` has one entry per town of `map`. A read of `town + 1` is refused, as the second refused change below shows.
- The write `dist.set(index: road.to, ...)` needs no guard: inside the arm `is Some(known)`, the verifier knows from the contract of `at` that `road.to` is an index of `dist`. A road to a town that does not exist is skipped.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test roads "the longer path of fewer roads loses" ... ok
test roads "a town with no road to it is not reached" ... ok
test roads "a road of length zero is allowed" ... ok

3 tests: 3 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| No road has a negative length | proven | The refinement of `km: Nat`, at every place a `Road` is made. |
| Every write to the table of distances is inside the table | proven | The precondition of `set`, at both calls. |
| Every read of the map finds the roads of the town: the `None` arm is never taken | proven | The `None` arm calls `outside`, whose `requires false` the verifier must prove unreachable at that call. |
| The table has one entry per town | proven | The `ensures` of `shortest`, through the length frame of the loops. |
| The search ends | by construction | Every loop walks a range or a list fixed before it starts. |
| One more turn than the number of roads is enough | not checked | It follows from Dijkstra's argument, which needs the lengths to be at least 0. No contract states it. |
| The distances are the shortest | tested | The run and three tests, for the maps they name. |
| The search takes O((V + E) log E) time and O(V + E) space | by construction | At most E + 1 pushes and pops, each O(log E) as the standard library states, and each town settled once. No test measures time. |

Read a road from data that gives meters, and forget that the data can be wrong, and the package is refused:

```diff include="program..refused/1:src/roads.una"
--- a/src/roads.una
+++ b/src/roads.una
@@ -79,3 +79,6 @@
 test "a road of length zero is allowed"
   do shortest([[Road(to: 1, km: 0)], []], start: 0)
   expect result == [Some(0), Some(0)]
+
+--- A road read from a file that gives its length in meters.
+pub road_in_meters(to: Int, meters: Int) -> Road = Road(to, km: meters / 1000)
```

`una check .` answers with [U5001](/docs/errors/U5001/) and the input that would make a negative road:

```text include="refused/1/expected/rendered.txt"
[U5001] Error: refinement `(meters / 1000) >= 0` is refuted
    ╭─[ src/roads.una:84:65 ]
    │
 84 │ pub road_in_meters(to: Int, meters: Int) -> Road = Road(to, km: meters / 1000)
    │                                                                 ──────┬──────
    │                                                                       ╰──────── refinement `(meters / 1000) >= 0` is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `(meters / 1000) >= 0` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, (meters / 1000) >= 0) else fail <Variant>`
    │
    │ Note 1: obligation ob-f704dd6f1208 (refinement) is refuted: (meters / 1000) >= 0
    │
    │ Note 2: counterexample: meters = -1000
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

Read the roads of the next town, `town + 1`, an off-by-one that a default of `[]` would hide, and the package is refused too:

```diff include="program..refused/2:src/roads.una"
--- a/src/roads.una
+++ b/src/roads.una
@@ -34,7 +34,7 @@
         const town = ranked.item
         const here = ranked.priority
         if dist.at(index: town) == Some(Some(here))
-          const out = when map.at(index: town)
+          const out = when map.at(index: town + 1)
             is Some(listed) -> listed
             is None -> outside(town)
           for road in out
```

`una check .` answers with [U5002](/docs/errors/U5002/), "could not be proven": nothing shows that `town + 1` is a town of the map, so the call to `outside` may be reached:

```text include="refused/2/expected/rendered.txt"
[U5002] Error: precondition `false` of this call could not be proven (the loop forgets every fact about the list `dist` and `waiting` and `roads` but the refinements of their types, and the length of `dist` when the loop only `set`s its elements, so the counterexample sets `dist` and `waiting` and `roads` freely; guard the use with an `if`, or move the update into a helper with an `edit` parameter whose `ensures` states what the use needs)
    ╭─[ src/roads.una:39:24 ]
    │
 39 │             is None -> outside(town)
    │                        ──────┬──────
    │                              ╰──────── precondition `false` of this call could not be proven (the loop forgets every fact about the list `dist` and `waiting` and `roads` but the refinements of their types, and the length of `dist` when the loop only `set`s its elements, so the counterexample sets `dist` and `waiting` and `roads` freely; guard the use with an `if`, or move the update into a helper with an `edit` parameter whose `ensures` states what the use needs)
    │
 54 │   requires false
    │            ──┬──
    │              ╰──── requires clause
    │
    │ Note 1: obligation ob-60bcbe25fe78 (precondition) is unknown: false
    │
    │ Note 2: run `una explain U5002` for an explanation
────╯
```

## What it replaces elsewhere

Dijkstra's method is the same in every language: a priority queue, a table of distances, and lazy deletion or a decrease-key operation. The rule that lengths are not negative is usually a line of documentation, or a check at run time that throws. In Una it is the type of the field, so the code that builds a road from outside data must prove the length is at least 0, or check it and fail, before a road exists.

## Limits

- "Shortest" is not proven. The contracts can speak of the table's length, not of the values in it, so the meaning of each entry is tested, not stated.
- The bound on the turns is an argument on this page, not a proof. If it were wrong, the loop would still end, but could leave a town at a distance too long. Only the tests would show it.
- The distances are `Int`, which has no bound in Una, so a sum of lengths never overflows.
- The queue may hold up to one entry per road, plus one for the start. A queue with a decrease-key operation would hold one per town; `PriorityQueue` has none.
