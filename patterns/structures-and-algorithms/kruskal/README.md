---
pattern: 1
title: Kruskal's minimum spanning tree
summary: Which cables join every site at the least total cost, when each possible cable has its own price?
editions: ["0.5"]
codes: [U5001]
---

# Kruskal's minimum spanning tree

The cheapest offers first, a union-find table that groups the sites, and a proof that the table is never read outside itself.

## The problem

A rural network must join a depot, a school, a clinic, a farm and a mill. Contractors offer cables between pairs of sites, each at a price. The planner wants the set of cables that joins every site that can be joined, at the least total cost. Kruskal's method takes the offers from the cheapest up and keeps each cable that joins two sites not yet joined. To know whether two sites are already joined, it keeps the sites in groups, in a union-find table: each site points to a site above it, and the site at the top names the group.

## How it works

A minimum spanning tree is the set of edges that joins every node of a weighted graph at the least total weight, with no loop. This method takes the edges from the cheapest up, keeps an edge only when its two ends are in different groups, and then merges the two groups into one. A union-find table answers the question "same group?" by following each node up to the top of its group. Reach for it when the possible links come as a list of offers with prices, and the question is which of them to build. It does not say how to travel from one site to another along the cheapest route: that is a different question, answered by [shortest paths](/patterns/structures-and-algorithms/dijkstra/).

The run of this entry has five sites and seven offers, taken in the order of their cost:

```mermaid
flowchart LR
    accTitle: The five sites and seven offered cables of the run, with each cable's cost, the four cables kept at costs 1, 2, 3 and 5, and the three left out because their sites were already joined
    depot[depot]
    school[school]
    clinic[clinic]
    farm[farm]
    mill[mill]
    depot ---|"1, kept"| clinic
    school ---|"2, kept"| clinic
    farm ---|"3, kept"| mill
    depot -.-|"4, already joined"| school
    school ---|"5, kept"| farm
    clinic -.-|"8, already joined"| farm
    clinic -.-|"9, already joined"| mill
```

The table here links the top of one group under the top of the other and never shortens the paths it follows, where most versions add union by rank and path compression to keep the paths short.

## Una's form

The table is a list with one entry per site: the site above, or -1 for the top of a group. Finding the top is a recursive function, and its header says it reads and returns only positions of the table:

```una include="program/src/network.una#root_of"
--- The root of the group that holds `site`. `parent` holds, for each site, the site above it,
--- or -1 for the root of a group.
root_of(parent: List[Int], site: Int) -> Int
  requires 0 <= site and site < parent.len
  ensures 0 <= result and result < parent.len
=
  when parent.at(index: site)
    is Some(above) ->
      if 0 <= above and above < parent.len
        root_of(parent, site: above)
      else
        site
    is None -> site
```

A contract can name the table's length, not what is stored in it. So the verifier cannot know that every entry of the table is a site, and the function checks it: the line `if 0 <= above and above < parent.len` is the price of that. In return, the result can be written to with `set` without a second thought, and a table that points outside itself, by a bug elsewhere, ends the search instead of crashing it. The offers are ordered by a `PriorityQueue` from `std.collections`, made with `lowest_first()`. [Contracts](/learn/contracts/), [loops](/learn/loops/) and [collections](/learn/collections/) teach the parts, and `std.collections` is in [section 10.6](/learn/collections/#s10-6).

## The program

```una title="program/src/network.una" verified="check, run, test" include="program/src/network.una"
module network

import std.collections (PriorityQueue, lowest_first)

--- A cable that could join two sites, and what it costs to lay.
pub kind Cable
  a: Int
  b: Int
  cost: Nat

--- The cables chosen, and what they cost together.
pub kind Plan
  cables: List[Cable]
  cost: Nat

--- The root of the group that holds `site`. `parent` holds, for each site, the site above it,
--- or -1 for the root of a group.
root_of(parent: List[Int], site: Int) -> Int
  requires 0 <= site and site < parent.len
  ensures 0 <= result and result < parent.len
=
  when parent.at(index: site)
    is Some(above) ->
      if 0 <= above and above < parent.len
        root_of(parent, site: above)
      else
        site
    is None -> site

--- The cheapest set of cables that joins every site that can be joined (Kruskal's method).
pub cheapest(sites: List[Text], offers: List[Cable]) -> Plan
  ensures result.cost >= 0
=
  var parent = sites.map(each: fn(name) -> -1)
  var waiting: PriorityQueue[Cable, Int] = lowest_first()
  for offer in offers
    edit waiting.push(item: offer, priority: offer.cost)
  var chosen: List[Cable] = []
  var total: Nat = 0
  for turn in 0..<offers.len
    const next = edit waiting.pop()
    when next
      is Some(cable) ->
        if 0 <= cable.a and cable.a < parent.len and 0 <= cable.b and cable.b < parent.len
          const one = root_of(parent, site: cable.a)
          const other = root_of(parent, site: cable.b)
          if one != other
            edit parent.set(index: one, item: other)
            chosen = chosen.append(item: cable)
            total = total + cable.cost
      is None -> unit
  Plan(cables: chosen, cost: total)

pub main() -> Unit
  uses @console: Console[print]
=
  const sites = ["depot", "school", "clinic", "farm", "mill"]
  const offers = [Cable(a: 0, b: 1, cost: 4), Cable(a: 0, b: 2, cost: 1),
    Cable(a: 1, b: 2, cost: 2), Cable(a: 1, b: 3, cost: 5), Cable(a: 2, b: 3, cost: 8),
    Cable(a: 3, b: 4, cost: 3), Cable(a: 2, b: 4, cost: 9)
  ]
  const plan = cheapest(sites, offers)
  for cable in plan.cables
    const one = sites.at(index: cable.a).or_else(default: "?")
    const other = sites.at(index: cable.b).or_else(default: "?")
    @console.print("{one} to {other}: {cable.cost}")
  @console.print("total: {plan.cost}")

test "the dearest cable of a triangle is left out"
  do cheapest(["a", "b", "c"],
    offers: [Cable(a: 0, b: 1, cost: 1), Cable(a: 1, b: 2, cost: 2), Cable(a: 0, b: 2, cost: 3)]
  ).cost
  expect result == 3

test "a site no cable reaches is left alone"
  do cheapest(["a", "b", "c"], offers: [Cable(a: 0, b: 1, cost: 6)]).cost
  expect result == 6

test "a cable to a site that does not exist is ignored"
  do cheapest(["a", "b"], offers: [Cable(a: 0, b: 7, cost: 1), Cable(a: 0, b: 1, cost: 2)]).cost
  expect result == 2
```

`una run .` prints the cables kept, cheapest first, and their total:

```text include="program/expected/output.txt"
depot to clinic: 1
school to clinic: 2
farm to mill: 3
school to farm: 5
total: 11
```

Three things to read in it:

- Every call of `root_of` in the loop meets its `requires` because of the `if` just before it, which compares both ends of the cable with the table's length. `root_of` then keeps its own `ensures`, so the two roots it returns are indexes the `set` may use.
- `total` is declared `Nat`, a whole number from 0 up. Each rebind of it is an obligation, and the type survives the loop, so the `Plan` is built with a cost the verifier knows is at least 0.
- A cable that names a site that does not exist is skipped by the `if` before it touches the table, as the last test shows.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test network "the dearest cable of a triangle is left out" ... ok
test network "a site no cable reaches is left alone" ... ok
test network "a cable to a site that does not exist is ignored" ... ok

3 tests: 3 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| The table is never read or written outside itself | proven | The `requires` and `ensures` of `root_of`, and the precondition of `set`. |
| The total cost is never negative | proven | The refinement of `total: Nat` at each rebind, and of the `cost: Nat` of a `Cable`. |
| The loop over the offers ends | by construction | It takes one turn per offer, fixed before it starts. |
| The cables chosen form no loop | by construction | A cable is kept only when its two sites have different tops, and then the two groups become one. |
| The total is the least possible | tested | The run and three tests, for the offers they name. |
| `root_of` ends | not checked | The table stays a forest by construction, but no tool checks that the recursion ends. |

Trust the table, and drop the half of the check that keeps it inside itself, and the package is refused:

```diff include="program..refused/1:src/network.una"
--- a/src/network.una
+++ b/src/network.una
@@ -21,7 +21,7 @@
 =
   when parent.at(index: site)
     is Some(above) ->
-      if 0 <= above and above < parent.len
+      if above >= 0
         root_of(parent, site: above)
       else
         site
```

`una check .` answers with [U5001](/docs/errors/U5001/). The counterexample is a table of one site whose entry points to site 1, which does not exist:

```text include="refused/1/expected/rendered.txt"
[U5001] Error: precondition `0 <= above and above < parent.len` of this call is refuted
    ╭─[ src/network.una:25:9 ]
    │
 19 │   requires 0 <= site and site < parent.len
    │            ───────────────┬───────────────
    │                           ╰───────────────── requires clause
    │
 25 │         root_of(parent, site: above)
    │         ──────────────┬─────────────
    │                       ╰─────────────── precondition `0 <= above and above < parent.len` of this call is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `0 <= above and above < parent.len` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, 0 <= above and above < parent.len) else fail <Variant>`
    │
    │ Note 1: obligation ob-04a5bfd713d2 (precondition) is refuted: 0 <= above and above < parent.len
    │
    │ Note 2: counterexample: above = 1, parent = List#0, parent.len = 1, site = 0
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

Kruskal's method with a union-find table is written the same way in most languages, with the edges sorted first. The table is trusted: an entry that points outside it is an exception or a read of the wrong memory. Here the table cannot be trusted by the verifier, so the code says what it does when an entry is wrong, and the verifier proves every other access. Sorting the offers by a priority queue keeps them in the order of their cost, and among equal costs in the order they were offered.

## Limits

- The table has no union by rank and no path compression, so a find can take as many steps as there are sites. Both are possible here; they add `set` calls, each one more precondition the verifier proves.
- Minimality is not proven. The contracts can speak of lengths and of the total's sign, not of which cables were chosen.
- The recursion of `root_of` is not proven to end. A table with a cycle in it would recurse until the run's depth limit ends it.
- The guard in `root_of` is a check at run time that the verifier cannot remove, because the contents of a list are outside the language of contracts.
