---
pattern: 1
title: Floyd-Warshall, all-pairs shortest paths
summary: What is the fastest time from every depot to every other depot, when some legs are one-way and some depots cannot be reached at all?
editions: ["0.5"]
codes: [U5001]
---

# Floyd-Warshall, all-pairs shortest paths

A table of travel times, improved one middle depot at a time, where "no route" is a value of its own and a negative time cannot be written into it.

## The problem

A delivery firm runs vans between five depots on one-way legs, each with a time in minutes. The dispatcher wants one table: for every depot, the fastest time to every other depot, and a plain "no route" where no chain of legs leads there. A route may change vans at several depots on the way, and the direct leg is often not the fastest. The table is small, at most a few hundred depots, and it is asked for every pair, many times a day, so it is worth computing whole.

Two mistakes spoil such a table without a single error. One writes a made-up number, such as -1 or a large constant, for "no route", and later code adds to it as if it were a time. The other lets a negative time in, from a bad import or a discount applied twice, and then a loop of legs whose times add up to less than zero makes every route through it "faster" without end.

## How it works

The Floyd-Warshall method computes the shortest distance between every pair of nodes of a graph with weighted, directed edges. It starts from a table that holds 0 from each node to itself, the weight of the direct edge where one exists, and "no path" everywhere else. It then takes the nodes one at a time as a possible middle stop. In the round of middle node `k`, each entry from `i` to `j` becomes the shorter of what it holds and the path from `i` to `k` followed by the path from `k` to `j`. After the round of `k`, each entry is the shortest path whose middle stops are all among the nodes taken so far, so after the last round it is the shortest path of all.

- **Cost.** Three nested loops over the nodes: O(V³) time and O(V²) space for V nodes, whatever the number of edges.
- **When to reach for it.** A dense graph, where most pairs have an edge, a graph of at most a few hundred nodes, and a question about every pair. The method is three loops and a table, with no queue.
- **When not.** On a sparse graph, such as a road map where each node has a few edges, running [Dijkstra's shortest paths](/patterns/structures-and-algorithms/dijkstra/) once from each node costs O(V · E log V) for E edges, far less than V³ when E is close to V. When only one start matters, one run of Dijkstra's method is enough.
- **Negative weights.** The method stays correct with negative edges as long as no cycle has a negative total; a negative cycle shows as a negative entry on the diagonal. Travel times are never negative, so this entry rules them out in the type instead of detecting them: see Una's form.

The network of `main`, with the time of each one-way leg. The north store only receives goods, so no leg leaves it:

```mermaid
flowchart LR
    accTitle: Five depots and seven one-way legs with their times in minutes. Harbor to market 12, market to rail yard 9, harbor to rail yard 30, rail yard to airport 15, airport to harbor 25, market to airport 40, airport to north store 7. No leg leaves the north store
    H["harbor"]
    M["market"]
    R["rail yard"]
    A["airport"]
    N["north store"]
    H -->|"12 min"| M
    M -->|"9 min"| R
    H -->|"30 min"| R
    R -->|"15 min"| A
    A -->|"25 min"| H
    M -->|"40 min"| A
    A -->|"7 min"| N
```

From the harbor, the direct leg to the rail yard takes 30 minutes, but the round of the market finds 21, through the market. The market reaches the airport in 24 minutes through the rail yard, not in 40 by its own leg. Every depot reaches the north store, and the north store reaches nothing but itself.

## Una's form

A time is a `Nat`, a whole number from 0 up, and a time that may not exist is an `Option[Nat]`: `Some(minutes)`, or `None` for no route. There is no sentinel: code that wants a number out of an entry must say what it does with `None`, and the type of a leg refuses a negative time where the leg is made.

```una include="program/src/depots.una#Leg"
--- A one-way leg between two depots, by their numbers, and how many minutes it takes.
pub kind Leg
  origin: Int
  target: Int
  minutes: Nat
```

Two small functions carry the arithmetic of a round. `through` gives the time of a trip through a middle depot, which exists only when both halves do, and `shorter` keeps the faster of two times, where no route at all counts as the slowest. Each states what it does with `None` as an `ensures`, which the verifier proves:

```una include="program/src/depots.una#through..shorter"
--- The time of a trip through a middle depot: both halves must exist.
pub through(first: Option[Nat], second: Option[Nat]) -> Option[Nat]
  ensures (result is Some) == (first is Some and second is Some)
=
  when first
    is Some(head) ->
      when second
        is Some(tail) -> Some(head + tail)
        is None -> None
    is None -> None

--- The shorter of a known time and an offer, where no route at all is the longest.
pub shorter(known: Option[Nat], offer: Option[Nat]) -> Option[Nat]
  ensures (result is Some) == (known is Some or offer is Some)
=
  when offer
    is Some(minutes) ->
      when known
        is Some(current) -> Some(min(current, b: minutes))
        is None -> Some(minutes)
    is None -> known
```

The table is a `List[List[Option[Nat]]]`: row `origin`, entry `target`. Una has no `invariant` clause for loops. The refinements of the bindings a loop updates are its invariant instead, checked at every write in every round. So the annotation `var times: List[List[Option[Nat]]]` states, and the verifier proves, that every time in the table stays at least 0 through all three loops, and each `set` keeps the table's length. With no negative time, no cycle can have a negative total, and the method needs no check of the diagonal and no failure for a negative cycle. The one failure left is a leg that names a depot that does not exist:

```una include="program/src/depots.una#Routing..travel_times"
--- Why the table cannot be built.
pub kind Routing = | UnknownDepot(origin: Int, target: Int)

--- The shortest time from each depot to each depot, or `None` where no route exists.
--- Row `origin`, entry `target`, is the time from depot `origin` to depot `target`. It fails
--- when a leg names a depot that is not in `depots`.
pub travel_times(depots: List[Text], legs: List[Leg]) -> List[List[Option[Nat]]]
  ensures result.len == depots.len
  fails Routing
=
  var times: List[List[Option[Nat]]] = depots.map(each: fn(row) -> depots.map(each: fn(column) -> None))
  for depot in 0..<depots.len
    when times.at(index: depot)
      is Some(row) ->
        edit times.set(index: depot, item: improve(row, index: depot, offer: Some(0)))
      is None -> unit
  for leg in legs
    if leg.origin < 0 or leg.origin >= depots.len or leg.target < 0 or leg.target >= depots.len
      fail UnknownDepot(origin: leg.origin, target: leg.target)
    when times.at(index: leg.origin)
      is Some(row) ->
        const direct = improve(row, index: leg.target, offer: Some(leg.minutes))
        edit times.set(index: leg.origin, item: direct)
      is None -> unit
  for via in 0..<depots.len
    const onward = times.at(index: via).or_else(default: [])
    for origin in 0..<depots.len
      when times.at(index: origin)
        is Some(row) ->
          const to_via = row.at(index: via).or_else(default: None)
          edit times.set(index: origin, item: relax(row, to_via: to_via, onward: onward))
        is None -> unit
  times
```

Each round reads the middle depot's row, `onward`, once, and rebuilds every row with `relax`. That row does not change during its own round: its entry for itself is 0, and no time is negative.

Refined types and `ensures` are taught in [contracts](/learn/contracts/), `Option` and `when` in [choices](/learn/choices/), loops in [loops](/learn/loops/), lists in [collections](/learn/collections/), and `fails` with `attempt` in [failure](/learn/failure/).

## The program

```una title="program/src/depots.una" verified="check, run, test" include="program/src/depots.una"
module depots

--- A one-way leg between two depots, by their numbers, and how many minutes it takes.
pub kind Leg
  origin: Int
  target: Int
  minutes: Nat

--- The time of a trip through a middle depot: both halves must exist.
pub through(first: Option[Nat], second: Option[Nat]) -> Option[Nat]
  ensures (result is Some) == (first is Some and second is Some)
=
  when first
    is Some(head) ->
      when second
        is Some(tail) -> Some(head + tail)
        is None -> None
    is None -> None

--- The shorter of a known time and an offer, where no route at all is the longest.
pub shorter(known: Option[Nat], offer: Option[Nat]) -> Option[Nat]
  ensures (result is Some) == (known is Some or offer is Some)
=
  when offer
    is Some(minutes) ->
      when known
        is Some(current) -> Some(min(current, b: minutes))
        is None -> Some(minutes)
    is None -> known

--- `row` with its entry at `index` replaced by the shorter of that entry and `offer`.
pub improve(row: List[Option[Nat]], index: Int, offer: Option[Nat]) -> List[Option[Nat]]
  ensures result.len == row.len
=
  when row.at(index: index)
    is Some(known) ->
      var updated: List[Option[Nat]] = row
      edit updated.set(index: index, item: shorter(known, offer: offer))
      updated
    is None -> row

--- One row of the table after a round: each entry becomes the shorter of itself and the trip
--- that goes `to_via` the middle depot and then on along `onward`, the middle depot's row.
pub relax(row: List[Option[Nat]], to_via: Option[Nat],
  onward: List[Option[Nat]]
) -> List[Option[Nat]]
  ensures result.len == row.len
=
  var updated: List[Option[Nat]] = row
  for target in 0..<row.len
    when updated.at(index: target)
      is Some(known) ->
        const offer = through(to_via, second: onward.at(index: target).or_else(default: None))
        edit updated.set(index: target, item: shorter(known, offer: offer))
      is None -> unit
  updated

--- Why the table cannot be built.
pub kind Routing = | UnknownDepot(origin: Int, target: Int)

--- The shortest time from each depot to each depot, or `None` where no route exists.
--- Row `origin`, entry `target`, is the time from depot `origin` to depot `target`. It fails
--- when a leg names a depot that is not in `depots`.
pub travel_times(depots: List[Text], legs: List[Leg]) -> List[List[Option[Nat]]]
  ensures result.len == depots.len
  fails Routing
=
  var times: List[List[Option[Nat]]] = depots.map(each: fn(row) -> depots.map(each: fn(column) -> None))
  for depot in 0..<depots.len
    when times.at(index: depot)
      is Some(row) ->
        edit times.set(index: depot, item: improve(row, index: depot, offer: Some(0)))
      is None -> unit
  for leg in legs
    if leg.origin < 0 or leg.origin >= depots.len or leg.target < 0 or leg.target >= depots.len
      fail UnknownDepot(origin: leg.origin, target: leg.target)
    when times.at(index: leg.origin)
      is Some(row) ->
        const direct = improve(row, index: leg.target, offer: Some(leg.minutes))
        edit times.set(index: leg.origin, item: direct)
      is None -> unit
  for via in 0..<depots.len
    const onward = times.at(index: via).or_else(default: [])
    for origin in 0..<depots.len
      when times.at(index: origin)
        is Some(row) ->
          const to_via = row.at(index: via).or_else(default: None)
          edit times.set(index: origin, item: relax(row, to_via: to_via, onward: onward))
        is None -> unit
  times

--- One line of the table: the time from one depot to each depot, by name.
pub describe(depots: List[Text], row: List[Option[Nat]]) -> Text
=
  var parts: List[Text] = []
  for target in 0..<row.len
    const name = depots.at(index: target).or_else(default: "depot {target}")
    const entry = row.at(index: target).or_else(default: None)
    const time = when entry
      is Some(minutes) -> "{minutes} min"
      is None -> "no route"
    parts = parts.append(item: "{name} {time}")
  parts.join(separator: ", ")

--- The lines that say what came of building the table.
report(built: Result[List[List[Option[Nat]]], Routing], depots: List[Text]) -> List[Text]
=
  when built
    is Ok(times) ->
      var lines: List[Text] = []
      for origin in 0..<times.len
        const name = depots.at(index: origin).or_else(default: "depot {origin}")
        const row = times.at(index: origin).or_else(default: [])
        lines = lines.append(item: "from {name}: {describe(depots, row: row)}")
      lines
    is Err(problem) ->
      when problem
        is UnknownDepot(origin,
          target
        ) -> ["refused: a leg from depot {origin} to depot {target}, which does not exist"]

pub main() -> Unit
  uses @console: Console[print]
=
  const depots = ["harbor", "market", "rail yard", "airport", "north store"]
  const legs = [Leg(origin: 0, target: 1, minutes: 12), Leg(origin: 1, target: 2, minutes: 9),
    Leg(origin: 0, target: 2, minutes: 30), Leg(origin: 2, target: 3, minutes: 15),
    Leg(origin: 3, target: 0, minutes: 25), Leg(origin: 1, target: 3, minutes: 40),
    Leg(origin: 3, target: 4, minutes: 7)
  ]
  const built = attempt travel_times(depots, legs: legs)
  for line in report(built, depots: depots)
    @console.print(line)
  const typo = attempt travel_times(depots,
    legs: legs.append(item: Leg(origin: 4, target: 7, minutes: 3))
  )
  for line in report(typo, depots: depots)
    @console.print(line)

test "a later middle depot shortens a route an earlier one already shortened"
  do travel_times(["dock", "depot 1", "depot 2", "depot 3"],
    legs: [Leg(origin: 0, target: 1, minutes: 10), Leg(origin: 1, target: 2, minutes: 10),
      Leg(origin: 0, target: 2, minutes: 30), Leg(origin: 0, target: 3, minutes: 4),
      Leg(origin: 3, target: 2, minutes: 4)
    ]
  )
  expect result.at(index: 0) == Some([Some(0), Some(10), Some(8), Some(4)])

test "a route of three legs is found whatever the numbers of its depots"
  do travel_times(["dock", "depot 1", "depot 2", "depot 3"],
    legs: [Leg(origin: 0, target: 2, minutes: 1), Leg(origin: 2, target: 3, minutes: 1),
      Leg(origin: 3, target: 1, minutes: 1)
    ]
  )
  expect result.at(index: 0) == Some([Some(0), Some(3), Some(1), Some(2)])

test "a depot no leg reaches has no route to it"
  do travel_times(["dock", "yard", "island"], legs: [Leg(origin: 0, target: 1, minutes: 5)])
  expect result == [[Some(0), Some(5), None], [None, Some(0), None], [None, None, Some(0)]]

test "of two legs between the same depots, the faster one counts"
  do travel_times(["dock", "yard"],
    legs: [Leg(origin: 0, target: 1, minutes: 9), Leg(origin: 0, target: 1, minutes: 6)]
  )
  expect result == [[Some(0), Some(6)], [None, Some(0)]]

test "a leg to a depot that does not exist fails"
  do travel_times(["dock", "yard"], legs: [Leg(origin: 0, target: 2, minutes: 3)])
  expect fails UnknownDepot
```

`una run .` prints one line per depot, then what happens when one more leg names depot 7, which does not exist:

```text include="program/expected/output.txt"
from harbor: harbor 0 min, market 12 min, rail yard 21 min, airport 36 min, north store 43 min
from market: harbor 49 min, market 0 min, rail yard 9 min, airport 24 min, north store 31 min
from rail yard: harbor 40 min, market 52 min, rail yard 0 min, airport 15 min, north store 22 min
from airport: harbor 25 min, market 37 min, rail yard 46 min, airport 0 min, north store 7 min
from north store: harbor no route, market no route, rail yard no route, airport no route, north store 0 min
refused: a leg from depot 4 to depot 7, which does not exist
```

Three things to read in it:

- The textbook form writes `dist[i][j] = min(dist[i][j], dist[i][k] + dist[k][j])`, with a large number for "no path" that must not overflow when two of them are added. Here `through` and `shorter` handle `None` explicitly, and `Int` arithmetic in Una has no bound to overflow.
- A leg to a depot outside the table is a declared failure, `UnknownDepot`, with the two depot numbers. It is not dropped in silence, so a typo in the data cannot quietly leave a route out.
- Every write is behind a `when` on `at`. The verifier knows from the contract of `at` that an index it answered `Some` for is inside the list, so each `set` needs no other guard.

The second test is the one that fails when the loop of middle depots is put inside the other two, the classic mistake: the route 0, 2, 3, 1 needs depot 3 as a middle stop before depot 2's row is complete. `una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test depots "a later middle depot shortens a route an earlier one already shortened" ... ok
test depots "a route of three legs is found whatever the numbers of its depots" ... ok
test depots "a depot no leg reaches has no route to it" ... ok
test depots "of two legs between the same depots, the faster one counts" ... ok
test depots "a leg to a depot that does not exist fails" ... ok

5 tests: 5 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| No leg and no time in the table is negative, so no cycle has a negative total | proven | The refinement `Nat` of `minutes`, and of the entries of `times`, at every write in every round. |
| A trip through a middle depot exists exactly when both halves exist | proven | The `ensures` of `through`. |
| Keeping the shorter time never turns a route into no route | proven | The `ensures` of `shorter`. |
| Each update keeps a row's length | proven | The `ensures` of `improve` and `relax`. |
| The table has one row per depot | proven | The `ensures` of `travel_times`, through the length frame of loops that only `set`. |
| Every write is inside its row and inside the table | proven | The precondition of `set`, at each call. |
| Each row has one entry per depot | by construction | Each row is built by `depots.map`, and every update keeps its length. No contract states it for every row at once. |
| After the round of a middle depot, each entry is the shortest time through the middle depots taken so far | not checked | The loop invariant of the method. It speaks of the values in the table, which the contracts cannot name. |
| The times are the shortest, and "no route" is right | tested | The run and four tests, for the networks they name. |
| A leg to a depot that does not exist fails | tested | The last test and the run. |
| The computation ends | by construction | Every loop walks a range or a list fixed before it starts. |

Each proven row was checked by breaking it: a change to the code it names, one at a time, and `una check` refused each one. Two of those changes follow.

Take a minute off each change of van at a middle depot, for a handover that is quicker than the timetable says, and the package is refused:

```diff include="program..refused/1:src/depots.una"
--- a/src/depots.una
+++ b/src/depots.una
@@ -13,7 +13,7 @@
   when first
     is Some(head) ->
       when second
-        is Some(tail) -> Some(head + tail)
+        is Some(tail) -> Some(head + tail - 1)
         is None -> None
     is None -> None
 
```

`una check .` answers with [U5001](/docs/errors/U5001/): two legs of 0 minutes would make a time of -1, and with it a cycle with a negative total:

```text include="refused/1/expected/rendered.txt"
[U5001] Error: refinement `(head + tail - 1) >= 0` is refuted
    ╭─[ src/depots.una:16:31 ]
    │
 16 │         is Some(tail) -> Some(head + tail - 1)
    │                               ───────┬───────
    │                                      ╰───────── refinement `(head + tail - 1) >= 0` is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `(head + tail - 1) >= 0` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, (head + tail - 1) >= 0) else fail <Variant>`
    │
    │ Note 1: obligation ob-c6b969b4bac6 (refinement) is refuted: (head + tail - 1) >= 0
    │
    │ Note 2: counterexample: first = Some, first.value = 0, head = 0, second = Some, second.value = 0, tail = 0
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

Count a trip whose second half does not exist as if it ended at the middle depot, the mistake of reading "no route" as 0, and the package is refused:

```diff include="program..refused/2:src/depots.una"
--- a/src/depots.una
+++ b/src/depots.una
@@ -14,7 +14,7 @@
     is Some(head) ->
       when second
         is Some(tail) -> Some(head + tail)
-        is None -> None
+        is None -> Some(head)
     is None -> None
 
 --- The shorter of a known time and an offer, where no route at all is the longest.
```

`una check .` answers with [U5001](/docs/errors/U5001/), and a first half that exists with a second half that does not:

```text include="refused/2/expected/rendered.txt"
[U5001] Error: postcondition of `through` is refuted
    ╭─[ src/depots.una:17:20 ]
    │
 11 │   ensures (result is Some) == (first is Some and second is Some)
    │           ───────────────────────────┬──────────────────────────
    │                                      ╰──────────────────────────── ensures clause
    │
 17 │         is None -> Some(head)
    │                    ─────┬────
    │                         ╰────── postcondition of `through` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `(result is Some) == (first is Some and second is Some)` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-9f37e11b89ee (postcondition) is refuted: (result is Some) == (first is Some and second is Some)
    │
    │ Note 2: counterexample: first = Some, first.value = 0, result = Some, second = None
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

The method is the same in every language: a square table and three nested loops, with the middle node outermost. "No path" is usually a large constant, chosen small enough that adding two of them does not overflow, or a floating-point infinity, and a negative cycle is found by reading the diagonal after the loops. In Una, "no path" is `None`, so no constant can be added by mistake, and a time is a `Nat`, so a negative cycle is refused where a leg or a sum is made, before the program runs.

## Limits

- "Shortest" is not proven, nor is the loop invariant of the method. The contracts can speak of the lengths of the table and its rows, not of the values in them, so the meaning of each entry is tested, not stated.
- A graph with negative edges is outside this entry. With `Int` instead of `Nat` the loops are the same, and the function would read the diagonal after the last round and fail on a negative entry. Nothing would then prove that check is there.
- The cost is O(V³) time for the rounds and O(V²) space for the table. By the costs the standard library states, each update copies a row of V entries, since the row is shared with the table when it is changed, which stays inside the V² updates of the rounds. Loading the legs copies a row for each leg, O(E · V) for E legs, which is within O(V³) unless the data repeats legs between the same depots many times over.
- The table gives the times, not the routes. Rebuilding a route needs a second table that records, for each pair, the middle depot that last improved it.
- Depots are numbers, positions in the list of names. A leg names its depots by number, and a number outside the list is a failure at run time, not a refusal by the checker.
