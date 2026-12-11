---
pattern: 1
title: Breadth-first search
summary: How many hops separate one stop of a network from every other, when some stops cannot be reached at all?
editions: ["0.5"]
codes: [U5001]
---

# Breadth-first search

A queue of stops to visit, a table of hops that keeps its size, and a loop whose number of turns is fixed before it starts.

## The problem

A bus network has numbered stops, and each stop lists the stops one ride away. A journey planner wants, for one starting stop, the fewest rides to every other stop, and a clear mark for the stops the network does not connect. The usual method visits the stops in waves: the start, then every stop one ride away, then every stop two rides away. Its mistakes are an index outside the table of stops, a stop visited twice, and a loop that never ends on a network with a cycle.

## How it works

Breadth-first search visits a graph in waves from one start: first the start, then every node one edge away, then every node two edges away. A queue holds the nodes found but not yet visited, so they leave it in the order of their distance, and each node is first reached by the fewest edges. Reach for it when every edge counts the same, as one ride or one hop. When edges have lengths, the fewest edges is not the shortest way, and [Dijkstra's shortest paths](/patterns/structures-and-algorithms/dijkstra/) is the tool. When only reachability matters and not the distance, a depth-first walk works as well.

The loop of this entry takes one turn per stop, and visits at most one stop in each turn:

```mermaid
flowchart TD
    accTitle: hops sets every stop to -1 and the start to 0, then takes graph.len turns. Each turn pops a stop, if one is waiting, gives each neighbor still at -1 one hop more and pushes it. After the last turn it returns the table
    A["dist holds -1 for every stop and 0 for start, the queue holds start"] --> B{"Is a turn left, of graph.len in all?"}
    B -->|no| Z["Return dist"]
    B -->|yes| C{"Pop the queue. Is a stop waiting?"}
    C -->|"no, the turn does nothing"| B
    C -->|"yes, stop"| D["here = dist of stop"]
    D --> E{"Is there another stop, other, one hop from stop?"}
    E -->|"no, next turn"| B
    E -->|yes| G{"Does dist hold -1 for other?"}
    G -->|"no, reached already or no such stop"| E
    G -->|yes| H["Set dist of other to here + 1, push other"]
    H --> E
```

The common form loops while the queue is not empty; this one takes `graph.len` turns, fixed before it starts, and a turn that finds the queue empty does nothing.

For V stops and E edges, the search takes O(V + E) time and O(V) space. Each stop enters the queue at most once, since it is pushed only when its entry leaves -1, so the edges out of each stop are read in one turn only: E reads in all. Each read costs one `at`, and at most one `set` and one `push`, each O(1), the push amortized. Making the table, the V turns and a queue that never holds more than V stops give the rest. The table and the queue take O(V) space each.

## Una's form

The waves are a `Queue` from `std.collections`, and the table of hops is a list with one entry per stop. A stop the search cannot reach keeps -1, the value every entry starts with. A count of hops starts at 0, so -1 can never be mistaken for one, and the same comparison, `dist.at(index: other) == Some(-1)`, both finds a stop not yet reached and proves that `other` is a stop. A `List[Option[Int]]` would say "not reached" in its type, at the price of a `when` at every read, and would let the verifier prove nothing more. The header promises the table's size, and asks for a start that is a stop:

```una include="program/src/routes.una#hops"
--- The number of hops from `start` to each stop of `graph`, or -1 for a stop it cannot reach.
--- `graph` lists, for each stop, the stops one hop away.
pub hops(graph: List[List[Int]], start: Int) -> List[Int]
  requires 0 <= start and start < graph.len
  ensures result.len == graph.len
=
  var dist = graph.map(each: fn(edges) -> -1)
  edit dist.set(index: start, item: 0)
  var waiting: Queue[Int] = empty_queue()
  edit waiting.push(item: start)
  for turn in 0..<graph.len
    const next = edit waiting.pop()
    when next
      is Some(stop) ->
        const here = dist.at(index: stop).or_else(default: 0)
        const edges = graph.at(index: stop).or_else(default: [])
        for other in edges
          if dist.at(index: other) == Some(-1)
            edit dist.set(index: other, item: here + 1)
            edit waiting.push(item: other)
      is None -> unit
  dist
```

Three things make this Una's own:

- `set` on a list has a precondition, an index inside the list. The verifier proves it at both calls. For the second, it needs no extra guard: `dist.at(index: other) == Some(-1)` can only hold when `other` is an index of `dist`, since the contract of `at` says it gives `None` outside the list.
- `dist` changes only through `set`, which keeps a list's length. The verifier keeps that fact through the loops, so it proves `result.len == graph.len`.
- A `for` loop takes one turn per value of its range, fixed before it starts. The search takes at most one turn per stop, so it ends on any network, cycles included.

[Loops](/learn/loops/) teaches `for` and editable names, [collections](/learn/collections/) teaches lists and [`std.collections`](/learn/collections/#s10-6), and [contracts](/learn/contracts/) teaches the clauses.

## The program

```una title="program/src/routes.una" verified="check, run, test" include="program/src/routes.una"
module routes

import std.collections (Queue, empty_queue)

--- The number of hops from `start` to each stop of `graph`, or -1 for a stop it cannot reach.
--- `graph` lists, for each stop, the stops one hop away.
pub hops(graph: List[List[Int]], start: Int) -> List[Int]
  requires 0 <= start and start < graph.len
  ensures result.len == graph.len
=
  var dist = graph.map(each: fn(edges) -> -1)
  edit dist.set(index: start, item: 0)
  var waiting: Queue[Int] = empty_queue()
  edit waiting.push(item: start)
  for turn in 0..<graph.len
    const next = edit waiting.pop()
    when next
      is Some(stop) ->
        const here = dist.at(index: stop).or_else(default: 0)
        const edges = graph.at(index: stop).or_else(default: [])
        for other in edges
          if dist.at(index: other) == Some(-1)
            edit dist.set(index: other, item: here + 1)
            edit waiting.push(item: other)
      is None -> unit
  dist

pub main() -> Unit
  uses @console: Console[print]
=
  const lines = [[1, 2], [0, 3], [0, 3], [1, 2, 4], [3], [6], [5]]
  const from_zero = hops(lines, start: 0)
  @console.print("hops from stop 0: {from_zero}")
  const from_five = hops(lines, start: 5)
  @console.print("hops from stop 5: {from_five}")

test "a stop next to the start is one hop away"
  do hops([[1], [0]], start: 0)
  expect result == [0, 1]

test "a stop off the network stays at -1"
  do hops([[1], [0], []], start: 0)
  expect result == [0, 1, -1]

test "an edge to a stop that does not exist is ignored"
  do hops([[1, 9], [0]], start: 1)
  expect result == [1, 0]
```

`una run .` prints the hops from stop 0, then from stop 5, on a network of two parts: stops 0 to 4, and stops 5 and 6.

```text include="program/expected/output.txt"
hops from stop 0: [0, 1, 1, 2, 3, -1, -1]
hops from stop 5: [-1, -1, -1, -1, -1, 0, 1]
```

Three things to read in it:

- A stop is pushed onto the queue only when its entry is still -1, and its entry is set in the same step. So each stop enters the queue at most once, and `graph.len` turns are enough to empty it.
- An edge to a stop that does not exist, such as `9` in the last test, finds no entry with `at`, and is skipped. It does not crash the search.
- `waiting.pop()` changes the queue, so it is written with `edit`, and its result, an `Option`, is bound with `const` before the `when` reads it.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test routes "a stop next to the start is one hop away" ... ok
test routes "a stop off the network stays at -1" ... ok
test routes "an edge to a stop that does not exist is ignored" ... ok

3 tests: 3 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| Every write to the table of hops is inside the table | proven | The precondition of `set`, at both calls. |
| The table has one entry per stop | proven | The `ensures` of `hops`, through the length frame of the loops. |
| The search ends, on any network | by construction | Both loops walk a range or a list fixed before they start. |
| Each stop enters the queue at most once | by construction | A stop is pushed only after its entry leaves -1, and no entry returns to -1. No contract states it. |
| The hops are the fewest rides | tested | The run and three tests, for the networks they name. |
| An edge to a missing stop is ignored | tested | The last test. |
| The search takes O(V + E) time and O(V) space | by construction | Each stop enters the queue once, as the row above says, and `at`, `set` and `push` cost O(1) as the standard library states. No test measures time. |

Take away the `requires` clause, so that any number may be the start, and the package is refused:

```diff include="program..refused/1:src/routes.una"
--- a/src/routes.una
+++ b/src/routes.una
@@ -5,7 +5,6 @@
 --- The number of hops from `start` to each stop of `graph`, or -1 for a stop it cannot reach.
 --- `graph` lists, for each stop, the stops one hop away.
 pub hops(graph: List[List[Int]], start: Int) -> List[Int]
-  requires 0 <= start and start < graph.len
   ensures result.len == graph.len
 =
   var dist = graph.map(each: fn(edges) -> -1)
```

`una check .` answers with [U5001](/docs/errors/U5001/) at the first write, and a counterexample: an empty network, and the start `-1`.

```text include="refused/1/expected/rendered.txt"
[U5001] Error: precondition `0 <= start and start < dist.len` of this call is refuted
    ╭─[ src/routes.una:11:3 ]
    │
 11 │   edit dist.set(index: start, item: 0)
    │   ──────────────────┬─────────────────
    │                     ╰─────────────────── precondition `0 <= start and start < dist.len` of this call is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `0 <= start and start < dist.len` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, 0 <= start and start < dist.len) else fail <Variant>`
    │
    │ Note 1: obligation ob-37ff36753b80 (precondition) is refuted: 0 <= start and start < dist.len
    │
    │ Note 2: counterexample: dist = List#0, dist.len = 0, graph = List#0, graph.len = 0, start = -1
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

A breadth-first search elsewhere is the same: a queue, a table of distances or a visited set, and a loop while the queue is not empty. An index outside the table is an exception or a read of the wrong memory, and a missing visited check makes the loop run forever on a cycle. Here the writes are proven inside the table, and the loop has a fixed number of turns, so a forgotten check gives wrong hops, never a hang.

## Limits

- "Fewest rides" is not proven. The contracts can speak of the table's length, not of the values in it, so the meaning of each entry is tested, not stated.
- The bound of `graph.len` turns relies on each stop entering the queue at most once. If a change broke that, the loop would still end, but could stop before the queue is empty, and give -1 for a reachable stop. Only the tests would show it.
- The edges are given as positions in a list. A network keyed by names would use a `HashMap` from `std.collections`, whose `has` the contracts can name, and whose `get` they cannot.
