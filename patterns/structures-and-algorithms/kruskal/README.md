---
pattern: 1
title: Kruskal's minimum spanning tree
summary: Which cables join every site at the least total cost, when each possible cable has its own price?
editions: ["0.5"]
codes: [U5001]
---

# Kruskal's minimum spanning tree

The cheapest offers first, a union-find table kept shallow by union by rank and path compression, and a proof that the table is never written outside itself.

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

The table keeps its paths short by the two rules of the standard union-find:

- **Union by rank.** Each top carries a rank, 0 for a site alone. When two groups join, the top of lower rank goes under the top of higher rank, and only a tie raises the rank of the new top, by one. A top of rank r therefore has at least 2^r sites in its group, so no rank exceeds log2 V for V sites, and no path from a site up to its top is longer than the rank of that top.
- **Path compression.** A walk from a site up to its top points every site it passes straight at the top, so the next search from any of them takes one step.

In this entry one walk from each end of a cable does both: it points every site it passes at the top of the joined group, and when the walk from the other group reaches that group's top, it puts that top under the new one.

The cost, for V sites and E offers:

- Ordering the offers takes E pushes and at most E pops of a `PriorityQueue`, each O(log E) comparisons, amortized: O(E log E).
- The union-find takes, for each offer, two searches and two walks over the same paths. With both rules, m such operations on V sites take O(m α(V)) steps in all, where α is the inverse of Ackermann's function and is at most 4 for any V that fits in a computer (Tarjan, 1975). Here that is O(E α(V)).
- Each step reads an entry with `at` and writes one with `set`, both O(1) for a list that no other name holds, as the table is held here.
- In all, the run takes O(E log E) time. The table takes O(V) space, the queue O(E) and the cables chosen at most V - 1 entries: O(V + E). With ranks, the recursion of `root_of` is at most log2 V + 1 calls deep.

Without the two rules, one search can take as many steps as there are sites, and the run O(E log E + E·V).

## Una's form

The table is a list with one `Link` per site: the site above it, or -1 for the top of a group, and its rank. The -1 is a marker, not a site: no site is numbered below 0, so no entry can mistake it for one, and the code that reads the table treats any number outside the table as "no site above", -1 included. An `Option[Int]` would say the same with a `when` at every step of every walk, for no fact the verifier could use.

Finding the top is a recursive function, and its header says it reads and returns only positions of the table:

```una include="program/src/network.una#root_of"
--- The root of the group that holds `site`. `parent` holds, for each site, the site above it,
--- or -1 for the root of a group.
root_of(parent: List[Link], site: Int) -> Int
  requires 0 <= site and site < parent.len
  ensures 0 <= result and result < parent.len
=
  when parent.at(index: site)
    is Some(link) ->
      const above = link.above
      if 0 <= above and above < parent.len
        root_of(parent, site: above)
      else
        site
    is None -> site
```

A contract can name the table's length, not what is stored in it. So the verifier cannot know that every entry of the table is a site, and the function checks it: the line `if 0 <= above and above < parent.len` is the price of that. In return, the result can be written to with `set` without a second thought, and a table that points outside itself, by a bug elsewhere, ends the search instead of crashing it. The offers are ordered by a `PriorityQueue` from `std.collections`, made with `lowest_first()`. [Contracts](/learn/contracts/), [loops](/learn/loops/) and [collections](/learn/collections/) teach the parts, and `std.collections` is in [section 10.6](/learn/collections/the-collections-module/#s10-6).

The walks are the only writes. `point` takes the table as an `edit` parameter: it receives the caller's table, changes it with `set`, and hands it back, and its `ensures` states that the length is kept. `unite` finds both tops, chooses the top of the joined group by rank, and walks from each end of the cable:

```una include="program/src/network.una#point..unite"
--- Walks from `site` up to its root and points every site on the way straight at `top`. When
--- the walk reaches `top`, it gives `top` the rank `rank`; when it reaches another root first, that
--- root goes under `top` too, and its group joins the group of `top`.
point(edit parent: List[Link], site: Int, top: Int, rank: Nat) -> Unit
  ensures parent.len == old(parent).len
=
  var here = site
  for step in 0..<parent.len
    when parent.at(index: here)
      is Some(link) ->
        if here == top
          edit parent.set(index: here, item: Link(above: -1, rank))
          stop
        else
          edit parent.set(index: here, item: Link(above: top, rank: link.rank))
          if link.above < 0
            stop
          here = link.above
      is None ->
        stop

--- Joins the groups that hold the two ends of a cable, and answers whether they were apart. The
--- root of higher rank is the root of the joined group; on a tie, the root of `one_end` is, and
--- its rank grows by one.
unite(edit parent: List[Link], cable: Cable) -> Bool
  requires is_site(cable.one_end, count: parent.len)
  requires is_site(cable.other_end, count: parent.len)
  ensures parent.len == old(parent).len
=
  const one = root_of(parent, site: cable.one_end)
  const other = root_of(parent, site: cable.other_end)
  const high = rank_of(parent, site: one)
  const low = rank_of(parent, site: other)
  const top = if high < low then other else one
  const rank: Nat = if one != other and high == low then high + 1 else max(high, b: low)
  for site in [cable.one_end, cable.other_end]
    point(edit parent, site, top, rank)
  one != other
```

## The program

```una title="program/src/network.una" verified="check, run, test" include="program/src/network.una"
module network

import std.collections (PriorityQueue, lowest_first)

--- A cable that could join two sites, and what it costs to lay.
pub kind Cable
  one_end: Int
  other_end: Int
  cost: Nat

--- A site's entry in the union-find table: the site above it, or -1 for the root of a group,
--- and its rank, which bounds the steps from any site below it up to it.
pub kind Link
  above: Int
  rank: Nat

--- The cables chosen, what they cost together, and the union-find table they leave: two sites are
--- joined by the cables chosen exactly when they have the same root in `links`.
pub kind Plan
  cables: List[Cable]
  cost: Nat
  links: List[Link]

--- The root of the group that holds `site`. `parent` holds, for each site, the site above it,
--- or -1 for the root of a group.
root_of(parent: List[Link], site: Int) -> Int
  requires 0 <= site and site < parent.len
  ensures 0 <= result and result < parent.len
=
  when parent.at(index: site)
    is Some(link) ->
      const above = link.above
      if 0 <= above and above < parent.len
        root_of(parent, site: above)
      else
        site
    is None -> site

--- The rank of `site` in the table.
rank_of(parent: List[Link], site: Int) -> Nat
=
  when parent.at(index: site)
    is Some(link) -> link.rank
    is None -> 0

--- Walks from `site` up to its root and points every site on the way straight at `top`. When
--- the walk reaches `top`, it gives `top` the rank `rank`; when it reaches another root first, that
--- root goes under `top` too, and its group joins the group of `top`.
point(edit parent: List[Link], site: Int, top: Int, rank: Nat) -> Unit
  ensures parent.len == old(parent).len
=
  var here = site
  for step in 0..<parent.len
    when parent.at(index: here)
      is Some(link) ->
        if here == top
          edit parent.set(index: here, item: Link(above: -1, rank))
          stop
        else
          edit parent.set(index: here, item: Link(above: top, rank: link.rank))
          if link.above < 0
            stop
          here = link.above
      is None ->
        stop

--- Joins the groups that hold the two ends of a cable, and answers whether they were apart. The
--- root of higher rank is the root of the joined group; on a tie, the root of `one_end` is, and
--- its rank grows by one.
unite(edit parent: List[Link], cable: Cable) -> Bool
  requires is_site(cable.one_end, count: parent.len)
  requires is_site(cable.other_end, count: parent.len)
  ensures parent.len == old(parent).len
=
  const one = root_of(parent, site: cable.one_end)
  const other = root_of(parent, site: cable.other_end)
  const high = rank_of(parent, site: one)
  const low = rank_of(parent, site: other)
  const top = if high < low then other else one
  const rank: Nat = if one != other and high == low then high + 1 else max(high, b: low)
  for site in [cable.one_end, cable.other_end]
    point(edit parent, site, top, rank)
  one != other

--- The cheapest set of cables that joins every site that can be joined (Kruskal's method).
pub cheapest(sites: List[Text], offers: List[Cable]) -> Plan
=
  var parent = sites.map(each: fn(name) -> Link(above: -1, rank: 0))
  var waiting: PriorityQueue[Cable, Int] = lowest_first()
  for offer in offers
    edit waiting.push(item: offer, priority: offer.cost)
  var chosen: List[Cable] = []
  var total: Nat = 0
  for turn in 0..<offers.len
    const next = edit waiting.pop()
    when next
      is Some(cable) ->
        if is_site(cable.one_end, count: parent.len) and is_site(cable.other_end, count: parent.len)
          const joins = unite(edit parent, cable)
          if joins
            chosen = chosen.append(item: cable)
            total = total + cable.cost
      is None -> unit
  Plan(cables: chosen, cost: total, links: parent)

--- Whether `index` is one of the sites of a network of `count` sites, numbered from 0.
predicate reflect is_site(index: Int, count: Int) -> Bool = 0 <= index and index < count

--- Eight sites, for the tests that join them along a line.
const villages: List[Text] = ["depot", "school", "clinic", "farm", "mill", "quarry", "harbor",
  "station"
]

pub main() -> Unit
  uses @console: Console[print]
=
  const sites = ["depot", "school", "clinic", "farm", "mill"]
  const offers = [Cable(one_end: 0, other_end: 1, cost: 4),
    Cable(one_end: 0, other_end: 2, cost: 1), Cable(one_end: 1, other_end: 2, cost: 2),
    Cable(one_end: 1, other_end: 3, cost: 5), Cable(one_end: 2, other_end: 3, cost: 8),
    Cable(one_end: 3, other_end: 4, cost: 3), Cable(one_end: 2, other_end: 4, cost: 9)
  ]
  const plan = cheapest(sites, offers)
  for cable in plan.cables
    const one = sites.at(index: cable.one_end).or_else(default: "?")
    const other = sites.at(index: cable.other_end).or_else(default: "?")
    @console.print("{one} to {other}: {cable.cost}")
  @console.print("total: {plan.cost}")

test "the dearest cable of a triangle is left out"
  do cheapest(["depot", "school", "clinic"],
    offers: [Cable(one_end: 0, other_end: 1, cost: 1), Cable(one_end: 1, other_end: 2, cost: 2),
      Cable(one_end: 0, other_end: 2, cost: 3)
    ]
  ).cost
  expect result == 3

test "a site no cable reaches is left alone"
  do cheapest(["depot", "school", "clinic"], offers: [Cable(one_end: 0, other_end: 1, cost: 6)])
  expect result.cost == 6
  expect result.links.map(each: fn(link) -> link.above) == [-1, 0, -1]

test "a cable to a site that does not exist is ignored"
  do cheapest(["depot", "school"],
    offers: [Cable(one_end: 0, other_end: 7, cost: 1), Cable(one_end: 0, other_end: 1, cost: 2)]
  ).cost
  expect result == 2

test "a line of eight sites stays one step deep"
  do cheapest(villages,
    offers: [Cable(one_end: 0, other_end: 1, cost: 1), Cable(one_end: 1, other_end: 2, cost: 2),
      Cable(one_end: 2, other_end: 3, cost: 3), Cable(one_end: 3, other_end: 4, cost: 4),
      Cable(one_end: 4, other_end: 5, cost: 5), Cable(one_end: 5, other_end: 6, cost: 6),
      Cable(one_end: 6, other_end: 7, cost: 7)
    ]
  ).links
  expect result.map(each: fn(link) -> link.above) == [-1, 0, 0, 0, 0, 0, 0, 0]
  expect result.map(each: fn(link) -> link.rank) == [1, 0, 0, 0, 0, 0, 0, 0]

test "a search points every site on its way at the root"
  do cheapest(["depot", "school", "clinic", "farm"],
    offers: [Cable(one_end: 0, other_end: 1, cost: 1), Cable(one_end: 2, other_end: 3, cost: 2),
      Cable(one_end: 1, other_end: 3, cost: 3), Cable(one_end: 3, other_end: 0, cost: 4)
    ]
  ).links
  expect result.map(each: fn(link) -> link.above) == [-1, 0, 0, 0]
  expect result.map(each: fn(link) -> link.rank) == [2, 0, 1, 0]

test "the same line, each cable named from its new site, stays one step deep"
  do cheapest(villages,
    offers: [Cable(one_end: 1, other_end: 0, cost: 1), Cable(one_end: 2, other_end: 1, cost: 2),
      Cable(one_end: 3, other_end: 2, cost: 3), Cable(one_end: 4, other_end: 3, cost: 4),
      Cable(one_end: 5, other_end: 4, cost: 5), Cable(one_end: 6, other_end: 5, cost: 6),
      Cable(one_end: 7, other_end: 6, cost: 7)
    ]
  ).links
  expect result.map(each: fn(link) -> link.above) == [1, -1, 1, 1, 1, 1, 1, 1]
  expect result.map(each: fn(link) -> link.rank) == [0, 1, 0, 0, 0, 0, 0, 0]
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

- Every call of `unite` in the loop meets its `requires` because of the `if` just before it, which checks both ends of the cable against the table's length with the predicate `is_site`. `unite` passes the same facts on to `root_of`.
- Each `set` in `point` writes at a position where `at` has just found an entry, so its precondition holds with no other guard. The loop forgets what it knew of `here` from one turn to the next, and needs nothing more. After its first step, `point` reads at positions taken from the table itself, which the verifier cannot bound. Its `None -> stop` arm is what makes such a read safe: with the `if link.above < 0` before it, a walk that meets an entry outside the table ends there, as the guard in `root_of` ends a search. On a table this code builds, no run or test reaches that arm, but nothing proves it unreachable: the verifier cannot bound those positions.
- A cable that names a site that does not exist is skipped by the `if` before it touches the table, as the third test shows.
- The last three tests read the table the run leaves, in `links`: a line of eight sites, joined from either end, stays one step deep, and a later search points the sites it passes at their top.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test network "the dearest cable of a triangle is left out" ... ok
test network "a site no cable reaches is left alone" ... ok
test network "a cable to a site that does not exist is ignored" ... ok
test network "a line of eight sites stays one step deep" ... ok
test network "a search points every site on its way at the root" ... ok
test network "the same line, each cable named from its new site, stays one step deep" ... ok

6 tests: 6 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| Every write of the table, and every read in `root_of`, is inside it | proven | The `requires` and `ensures` of `root_of`, the `requires` of `unite`, and the precondition of `set` in `point`. |
| A walk of `point` that meets an entry outside the table stops there | by construction | `at` answers `None` outside a list, and the `None` arm of `point` stops; an entry below 0 stops the walk before it is read. The positions `point` reads after its first step come from the table, and no contract bounds them. |
| The table keeps one entry per site | proven | The `ensures` of `point` and `unite`: `set` keeps a list's length. |
| The loop over the offers ends, and so does each walk | by construction | Each takes at most one turn per offer or per site, fixed before it starts. |
| The cables chosen form no loop | by construction | A cable is kept only when its two sites have different tops, and then the two groups become one. |
| The total is the least possible | tested | The run and the first three tests, for the offers they name. |
| No path from a site to its top is longer than log2 V | by construction | Union by rank, as in How it works. The two tests of a line of eight sites find every site one step below its top, where linking without ranks leaves a path of seven steps. |
| A search points the sites it passes at their top | tested | The test "a search points every site on its way at the root". |
| The run takes O(E log E) time and O(V + E) space | by construction | The costs the standard library states for `PriorityQueue`, `at`, `set` and `append`, and the published bound of union by rank with path compression. No test measures time. |
| `root_of` ends | not checked | The table stays a forest by construction, and ranks bound its height by log2 V, but no tool checks that the recursion ends. |

Trust the table, and drop the half of the check that keeps it inside itself, and the package is refused:

```diff include="program..refused/1:src/network.una"
--- a/src/network.una
+++ b/src/network.una
@@ -30,7 +30,7 @@
   when parent.at(index: site)
     is Some(link) ->
       const above = link.above
-      if 0 <= above and above < parent.len
+      if above >= 0
         root_of(parent, site: above)
       else
         site
```

`una check .` answers with [U5001](/docs/errors/U5001/). The counterexample is a table of one site whose entry points to site 1, which does not exist:

```text include="refused/1/expected/rendered.txt"
[U5001] Error: precondition `0 <= above and above < parent.len` of this call is refuted
    ╭─[ src/network.una:34:9 ]
    │
 27 │   requires 0 <= site and site < parent.len
    │            ───────────────┬───────────────
    │                           ╰───────────────── requires clause
    │
 34 │         root_of(parent, site: above)
    │         ──────────────┬─────────────
    │                       ╰─────────────── precondition `0 <= above and above < parent.len` of this call is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `0 <= above and above < parent.len` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, 0 <= above and above < parent.len) else fail <Variant>`
    │
    │ Note 1: obligation ob-04a5bfd713d2 (precondition) is refuted: 0 <= above and above < parent.len
    │
    │ Note 2: counterexample: above = 1, link = Link#0, link.above = 1, parent = List#0, parent.len = 1, site = 0
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

Kruskal's method with a union-find table is written the same way in most languages, with the edges sorted first. The table is trusted: an entry that points outside it is an exception or a read of the wrong memory. Here every write is proven inside the table, and an entry read from the table itself, which the verifier cannot see, is checked where it is read: by the guard in `root_of`, and by the `None` arm of the walk in `point`. Sorting the offers by a priority queue keeps them in the order of their cost, and among equal costs in the order they were offered.

## Limits

- Minimality is not proven. The contracts can speak of lengths, not of which cables were chosen.
- The bounds on ranks and on time are argued, not checked. The ranks live inside the list, outside the language of contracts, so no contract can state that a rank stays at most log2 V. The tests show the shape of the table for the runs they name; none measures time.
- The recursion of `root_of` is not proven to end. A table with a cycle in it, which no code here can build, would recurse until the run's depth limit ends it.
- The guard in `root_of` is a check at run time that the verifier cannot remove, because the contents of a list are outside the language of contracts.
