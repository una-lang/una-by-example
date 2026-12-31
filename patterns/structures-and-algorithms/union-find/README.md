---
pattern: 1
title: Union-find
summary: Which warehouses can reach each other by road, answered at once each time a road reopens or a load waits?
editions: ["0.5"]
codes: [U5001]
---

# Union-find

Groups that only ever merge, kept in a table where each warehouse points to the one above it, with union by rank and path compression, and a proof that the table is never written outside itself.

## The problem

After a flood, the roads of a region reopen one at a time. Seven warehouses wait to move loads between them: a harbor, an airport, a rail yard, two depots, a cold store and a bonded store. All day the dispatcher hears two kinds of news, in any order: a road between two warehouses has reopened, or a load is waiting to go from one warehouse to another. For each load the dispatcher must answer at once whether some chain of open roads joins the two, and for each road whether it joins two groups that were apart. Searching the map again for every question costs a walk over every open road. The answers have to come as fast as the news does.

## How it works

Union-find, also called a disjoint-set forest, keeps items in groups that only merge, and answers two questions: which group holds an item (find), and what happens when two groups join (union). Each item points to an item above it in its group. The item at the top points to itself: it is the group's root, and it names the group. Two items are in one group exactly when they have the same root. A union finds both roots and puts one under the other.

Reach for it when links are only ever added and the question is "connected yet?": road and network outages healing, pixels of one color region, accounts merged by shared details, and the test inside [Kruskal's minimum spanning tree](/patterns/structures-and-algorithms/kruskal/). It cannot split a group again: when a road closes, a different structure is needed. It answers whether two items are linked, not by which route: for the route, use [breadth-first search](/patterns/structures-and-algorithms/breadth-first-search/) or [Dijkstra's shortest paths](/patterns/structures-and-algorithms/dijkstra/).

Two rules keep the paths up to a root short:

- **Union by rank.** Each root carries a rank, 0 for a warehouse alone. When two groups join, the root of lower rank goes under the root of higher rank, and only a tie raises the rank of the new root, by one. A root of rank r has at least 2^r warehouses in its group, so no rank exceeds log2 n for n warehouses, and no path from a warehouse to its root is longer than the rank of that root.
- **Path compression.** A walk from a warehouse up to its root points every warehouse it passes straight at the root, so the next search from any of them takes one step.

What the program does with each event of the day:

```mermaid
flowchart TD
    accTitle: How the program answers each event. An event that names a warehouse off the map is answered not on the map. A road that opens finds the roots of its two ends, picks the root of higher rank, raises its rank on a tie, and walks both paths, pointing every warehouse at that root, then answers joined or already linked. A waiting load finds both roots, walks both paths to point each warehouse at its root, and answers linked when the roots are the same
    event{"event of the day"}
    offmap["not on the map"]
    roots_open["root_of both ends"]
    choose["top: the root of higher rank, its rank + 1 on a tie"]
    walk_open["point: both paths straight at top"]
    apart{"roots were apart?"}
    joined["joined, one group fewer"]
    inside["already linked"]
    roots_ask["root_of both ends"]
    walk_ask["compress: both paths straight at their roots"]
    same["linked when the roots are the same, else not linked"]
    event -->|"a warehouse off the map"| offmap
    event -->|"a road opens"| roots_open
    roots_open --> choose
    choose --> walk_open
    walk_open --> apart
    apart -->|yes| joined
    apart -->|no| inside
    event -->|"a load waits"| roots_ask
    roots_ask --> walk_ask
    walk_ask --> same
```

The cost, for n warehouses and m events:

- With both rules, m finds and unions on n items take O(m α(n)) steps in all, so O(α(n)) amortized per event (Tarjan, 1975). α is the inverse of Ackermann's function A: α(n) is the least k for which A(k, k) is at least n. A grows so fast that α(n) is at most 4 for any n a computer can hold, so in practice each event costs a constant number of steps, though no constant bounds α for every n.
- Each step reads an entry with `at` and writes one with `set`, both O(1) for a list that no other name holds, as the two tables are held here.
- The tables take O(n) space: one parent and one rank per warehouse. The replies take O(m).
- With ranks, the recursion of `root_of` is at most log2 n + 1 calls deep.

With union by rank alone, a find takes O(log n) steps. With neither rule, a line of n warehouses joined end to end makes one find take n steps, and the day O(m·n).

## Una's form

The table is two lists, held in two `var` bindings: `parent`, the warehouse above each warehouse, and `rank`, the rank of each root. A root is its own parent, so there is no marker for "nothing above". [Kruskal's minimum spanning tree](/patterns/structures-and-algorithms/kruskal/) keeps the same table as one list of records, with -1 for a root; that layout works as well, since one `set` changes one entry. This entry keeps the textbook form of two lists instead, so a root needs no marker. What both layouts avoid is one record that holds the lists in its fields: in una 0.6.1, a `set` on a list held in a field of a record copies the list, and the table is updated on almost every event.

A contract can name the length of a list, not what is stored in it ([Contracts](/learn/contracts/)). So what the verifier can prove is about positions: every position written is inside its table, and so is every position read by `root_of` and `rank_of`; every warehouse a search returns is a position of the table, and every value written into `parent` is one. The search for a root is a recursive function, and its header says so:

```una include="program/src/links.una#root_of"
--- The root of the group that holds `site`: the warehouse reached by going up from `site` until
--- a warehouse is its own parent.
root_of(parent: List[Int], site: Int) -> Int
  requires is_site(site, count: parent.len)
  ensures is_site(result, count: parent.len)
=
  when parent.at(index: site)
    is Some(above) ->
      if above != site and is_site(above, count: parent.len)
        root_of(parent, site: above)
      else
        site
    is None -> site
```

The verifier cannot know that every entry of `parent` is a warehouse, so `root_of` checks the entry it reads: the half `is_site(above, count: parent.len)` is the price of that, and the first `refused/N` below removes it. In return, every caller may use the root as a position with no other guard. The `None` arm cannot run, since `site` is inside the table, and `at` returns `None` only outside it. The `None` arm of `rank_of` cannot run either: its `requires` puts `root` inside the table of ranks, so it never answers its 0.

The table changes only in `point`, which takes `parent` as an `edit` parameter: it receives the caller's table, changes it with `set`, and hands it back ([Memory](/learn/memory/)). `unite` finds both roots, picks the root of the joined group by rank, and walks from each end of the road:

```una include="program/src/links.una#point..unite"
--- Walks from `site` up to its root and points every warehouse on the way straight at `top`
--- (path compression). The root the walk reaches goes under `top` too, unless it is `top`.
point(edit parent: List[Int], site: Int, top: Int) -> Unit
  requires is_site(top, count: parent.len)
  ensures parent.len == old(parent).len
=
  var here = site
  for step in 0..<parent.len
    when parent.at(index: here)
      is Some(above) ->
        edit parent.set(index: here, item: top)
        if above == here
          stop
        here = above
      is None ->
        stop

--- Points every warehouse on the way from `site` up to its root straight at that root.
compress(edit parent: List[Int], site: Int) -> Unit
  ensures parent.len == old(parent).len
=
  if is_site(site, count: parent.len)
    const root = root_of(parent, site)
    point(edit parent, site, top: root)

--- Joins the groups of the two ends of `road`, and answers whether they were apart. The root of
--- higher rank is the root of the joined group; on a tie, the root of `one_end` is, and its rank
--- grows by one (union by rank). Both walks also point every warehouse they pass at that root.
unite(edit parent: List[Int], edit rank: List[Nat], road: Road) -> Bool
  requires is_site(road.one_end, count: parent.len)
  requires is_site(road.other_end, count: parent.len)
  requires rank.len == parent.len
  ensures parent.len == old(parent).len
  ensures rank.len == old(rank).len
=
  const one = root_of(parent, site: road.one_end)
  const other = root_of(parent, site: road.other_end)
  const one_rank = rank_of(rank, root: one)
  const other_rank = rank_of(rank, root: other)
  const top = if one_rank < other_rank then other else one
  const tie = one != other and one_rank == other_rank
  const grown: Nat = if tie then one_rank + 1 else max(one_rank, b: other_rank)
  edit rank.set(index: top, item: grown)
  for site in [road.one_end, road.other_end]
    point(edit parent, site, top)
  one != other
```

The shape of `unite` follows from a cost that una 0.5.7 and earlier have: a list updated twice in one block is copied on the second update, which makes every event cost O(n). One update per turn of a loop is done in place in una 0.5.7 and in the releases after it, and since una 0.6.0 two updates in one block are in place too (una#3026). So `point` writes one entry per turn of its loop, `unite` walks both ends in one `for` with one call of `point` per turn, and each block updates `parent` and `rank` at most once. [Loops](/learn/loops/) and [collections](/learn/collections/) teach the parts.

## The program

```una title="program/src/links.una" verified="check, run, test" include="program/src/links.una"
module links

--- A road between two warehouses, each named by its place in the list of warehouses.
pub kind Road
  one_end: Int
  other_end: Int

--- What the dispatcher learns, in the order it happens: a road opens, or a load is waiting to go
--- by road from one warehouse to another.
pub kind Event = Opens(road: Road) | Asks(route: Road)

--- What the dispatcher answers: the road joined two groups, and so many groups are left; the road
--- is inside one group; the route is linked or apart; or the event names a warehouse not on the map.
pub kind Answer = Joined(groups: Int) | Inside | Linked | Apart | NotOnMap

--- One event of the day and its answer.
pub kind Reply
  event: Event
  answer: Answer

--- The replies to a day of events, and the union-find table the day leaves: for each warehouse
--- the warehouse above it, where a root is its own parent, and for each root its rank.
pub kind Day
  replies: List[Reply]
  parent: List[Int]
  rank: List[Nat]

--- Whether `index` is one of the warehouses of a map of `count`, numbered from 0.
predicate reflect is_site(index: Int, count: Int) -> Bool = 0 <= index and index < count

--- The root of the group that holds `site`: the warehouse reached by going up from `site` until
--- a warehouse is its own parent.
root_of(parent: List[Int], site: Int) -> Int
  requires is_site(site, count: parent.len)
  ensures is_site(result, count: parent.len)
=
  when parent.at(index: site)
    is Some(above) ->
      if above != site and is_site(above, count: parent.len)
        root_of(parent, site: above)
      else
        site
    is None -> site

--- The rank of `root`: no warehouse of its group is more steps below it than this.
rank_of(rank: List[Nat], root: Int) -> Nat
  requires is_site(root, count: rank.len)
=
  when rank.at(index: root)
    is Some(steps) -> steps
    is None -> 0

--- Walks from `site` up to its root and points every warehouse on the way straight at `top`
--- (path compression). The root the walk reaches goes under `top` too, unless it is `top`.
point(edit parent: List[Int], site: Int, top: Int) -> Unit
  requires is_site(top, count: parent.len)
  ensures parent.len == old(parent).len
=
  var here = site
  for step in 0..<parent.len
    when parent.at(index: here)
      is Some(above) ->
        edit parent.set(index: here, item: top)
        if above == here
          stop
        here = above
      is None ->
        stop

--- Points every warehouse on the way from `site` up to its root straight at that root.
compress(edit parent: List[Int], site: Int) -> Unit
  ensures parent.len == old(parent).len
=
  if is_site(site, count: parent.len)
    const root = root_of(parent, site)
    point(edit parent, site, top: root)

--- Joins the groups of the two ends of `road`, and answers whether they were apart. The root of
--- higher rank is the root of the joined group; on a tie, the root of `one_end` is, and its rank
--- grows by one (union by rank). Both walks also point every warehouse they pass at that root.
unite(edit parent: List[Int], edit rank: List[Nat], road: Road) -> Bool
  requires is_site(road.one_end, count: parent.len)
  requires is_site(road.other_end, count: parent.len)
  requires rank.len == parent.len
  ensures parent.len == old(parent).len
  ensures rank.len == old(rank).len
=
  const one = root_of(parent, site: road.one_end)
  const other = root_of(parent, site: road.other_end)
  const one_rank = rank_of(rank, root: one)
  const other_rank = rank_of(rank, root: other)
  const top = if one_rank < other_rank then other else one
  const tie = one != other and one_rank == other_rank
  const grown: Nat = if tie then one_rank + 1 else max(one_rank, b: other_rank)
  edit rank.set(index: top, item: grown)
  for site in [road.one_end, road.other_end]
    point(edit parent, site, top)
  one != other

--- Answers each event of the day as it comes, for `count` warehouses and no road open at first.
pub dispatch(count: Nat, events: List[Event]) -> Day
=
  var parent: List[Int] = []
  for site in 0..<count
    parent = parent.append(item: site)
  var rank: List[Nat] = parent.map(each: fn(site) -> 0)
  var groups = count
  var replies: List[Reply] = []
  for event in events
    when event
      is Opens(road) ->
        if is_site(road.one_end, count: parent.len) and is_site(road.other_end, count: parent.len)
          const joined = unite(edit parent, edit rank, road)
          if joined
            groups = groups - 1
            replies = replies.append(item: Reply(event, answer: Joined(groups)))
          else
            replies = replies.append(item: Reply(event, answer: Inside))
        else
          replies = replies.append(item: Reply(event, answer: NotOnMap))
      is Asks(route) ->
        if is_site(route.one_end, count: parent.len) and is_site(route.other_end, count: parent.len)
          const one = root_of(parent, site: route.one_end)
          const other = root_of(parent, site: route.other_end)
          for site in [route.one_end, route.other_end]
            compress(edit parent, site)
          const answer = if one == other then Linked else Apart
          replies = replies.append(item: Reply(event, answer))
        else
          replies = replies.append(item: Reply(event, answer: NotOnMap))
  Day(replies, parent, rank)

--- The name of warehouse `site`, or its number when it is not on the map.
name_of(names: List[Text], site: Int) -> Text
=
  when names.at(index: site)
    is Some(name) -> name
    is None -> "warehouse {site}"

--- The two ends of `road`, by name.
ends(road: Road, names: List[Text]) -> Text
=
  const one = name_of(names, site: road.one_end)
  const other = name_of(names, site: road.other_end)
  "{one} - {other}"

--- One line of the dispatcher's log: the event, the warehouses it names, and the answer.
describe(reply: Reply, names: List[Text]) -> Text
=
  const head = when reply.event
    is Opens(road) -> "open {ends(road, names)}"
    is Asks(route) -> "ask {ends(road: route, names)}"
  when reply.answer
    is Joined(groups) -> "{head}: joined, {groups} groups"
    is Inside -> "{head}: already linked"
    is Linked -> "{head}: linked"
    is Apart -> "{head}: not linked"
    is NotOnMap -> "{head}: not on the map"

--- The warehouses of the region, numbered from 0 in this order.
const warehouses: List[Text] = ["harbor", "airport", "rail yard", "north depot", "south depot",
  "cold store", "bonded store"
]

--- The events of the day in `main`: roads reopen one at a time after a flood, and loads wait.
const flood_day: List[Event] = [Asks(route: Road(one_end: 0, other_end: 1)),
  Opens(road: Road(one_end: 0, other_end: 2)), Opens(road: Road(one_end: 1, other_end: 3)),
  Asks(route: Road(one_end: 0, other_end: 3)), Opens(road: Road(one_end: 2, other_end: 3)),
  Asks(route: Road(one_end: 0, other_end: 1)), Opens(road: Road(one_end: 4, other_end: 5)),
  Opens(road: Road(one_end: 1, other_end: 0)), Asks(route: Road(one_end: 5, other_end: 0)),
  Opens(road: Road(one_end: 5, other_end: 2)), Asks(route: Road(one_end: 4, other_end: 1)),
  Asks(route: Road(one_end: 6, other_end: 0)), Opens(road: Road(one_end: 6, other_end: 9))
]

--- Roads that join eight warehouses along a line, each road from the last warehouse joined.
const line_forward: List[Event] = [Opens(road: Road(one_end: 0, other_end: 1)),
  Opens(road: Road(one_end: 1, other_end: 2)), Opens(road: Road(one_end: 2, other_end: 3)),
  Opens(road: Road(one_end: 3, other_end: 4)), Opens(road: Road(one_end: 4, other_end: 5)),
  Opens(road: Road(one_end: 5, other_end: 6)), Opens(road: Road(one_end: 6, other_end: 7))
]

--- The same line, each road named from its new warehouse.
const line_backward: List[Event] = [Opens(road: Road(one_end: 1, other_end: 0)),
  Opens(road: Road(one_end: 2, other_end: 1)), Opens(road: Road(one_end: 3, other_end: 2)),
  Opens(road: Road(one_end: 4, other_end: 3)), Opens(road: Road(one_end: 5, other_end: 4)),
  Opens(road: Road(one_end: 6, other_end: 5)), Opens(road: Road(one_end: 7, other_end: 6))
]

--- Two pairs joined into one group of four by a road between their roots, which leaves warehouse 3
--- two steps below the root.
const two_pairs: List[Event] = [Opens(road: Road(one_end: 0, other_end: 1)),
  Opens(road: Road(one_end: 2, other_end: 3)), Opens(road: Road(one_end: 0, other_end: 2))
]

pub main() -> Unit
  uses @console: Console[print]
=
  const day = dispatch(warehouses.len, events: flood_day)
  for reply in day.replies
    @console.print(describe(reply, names: warehouses))

test "the flood day leaves two groups, under harbor and bonded store"
  do dispatch(warehouses.len, events: flood_day)
  expect result.parent == [0, 0, 0, 0, 0, 0, 6]
  expect result.rank == [2, 1, 0, 0, 1, 0, 0]

test "a road inside one group joins nothing and leaves the count of groups alone"
  do dispatch(3,
    events: [Opens(road: Road(one_end: 0, other_end: 1)),
      Opens(road: Road(one_end: 1, other_end: 0)), Opens(road: Road(one_end: 2, other_end: 1))
    ]
  ).replies.map(each: fn(reply) -> reply.answer)
  expect result == [Joined(groups: 2), Inside, Joined(groups: 1)]

test "a warehouse not on the map is answered, and the table is left as it was"
  do dispatch(3,
    events: [Opens(road: Road(one_end: 0, other_end: 5)),
      Asks(route: Road(one_end: -1, other_end: 2))
    ]
  )
  expect result.replies.map(each: fn(reply) -> reply.answer) == [NotOnMap, NotOnMap]
  expect result.parent == [0, 1, 2]

test "a line of eight warehouses stays one step deep"
  do dispatch(8, events: line_forward)
  expect result.parent == [0, 0, 0, 0, 0, 0, 0, 0]
  expect result.rank == [1, 0, 0, 0, 0, 0, 0, 0]

test "the same line, joined from its other end, stays one step deep"
  do dispatch(8, events: line_backward)
  expect result.parent == [1, 1, 1, 1, 1, 1, 1, 1]
  expect result.rank == [0, 1, 0, 0, 0, 0, 0, 0]

test "two groups of equal rank join under the root of the first, whose rank grows"
  do dispatch(4, events: two_pairs)
  expect result.parent == [0, 0, 0, 2]
  expect result.rank == [2, 0, 1, 0]

test "a question points every warehouse on its way straight at the root"
  do dispatch(4, events: two_pairs.append(item: Asks(route: Road(one_end: 3, other_end: 0))))
  expect result.parent == [0, 0, 0, 0]
  expect result.replies.map(each: fn(reply) -> reply.answer).at(index: 3) == Some(Linked)
```

`una run .` prints the dispatcher's log of the flood day, one line per event:

```text include="program/expected/output.txt"
ask harbor - airport: not linked
open harbor - rail yard: joined, 6 groups
open airport - north depot: joined, 5 groups
ask harbor - north depot: not linked
open rail yard - north depot: joined, 4 groups
ask harbor - airport: linked
open south depot - cold store: joined, 3 groups
open airport - harbor: already linked
ask cold store - harbor: not linked
open cold store - rail yard: joined, 2 groups
ask south depot - airport: linked
ask bonded store - harbor: not linked
open bonded store - warehouse 9: not on the map
```

Points worth reading in it:

- Every call of `unite`, and every search for a question, meets its `requires` because of the `if` just before it, which checks both warehouses against the table with the predicate `is_site`. An event that names a warehouse off the map is answered before it touches the table: the last line of the log.
- `rank` is made from `parent` with `map`, so the verifier knows the two have the same length. `point`, `compress` and `unite` each promise to keep the lengths, so the loop over the events keeps knowing it, and every call of `unite` meets `rank.len == parent.len`.
- Each `set` in `point` writes at a position where `at` has just found an entry, and writes a `top` that its `requires` proves is a warehouse.
- After its first step, `point` reads at positions taken from the table itself, which the verifier cannot bound. Its `None -> stop` arm is what makes such a read safe: a walk that meets an entry outside the table ends there, as the check in `root_of` ends a search. On a table this code builds, no run or test reaches that arm, but nothing proves it unreachable: the verifier cannot bound those positions.
- The rank of a warehouse that is no longer a root stays as it was, as in the textbook form: only the ranks of roots are read.
- The tests read the table a day leaves: the flood day ends with five warehouses one step below the harbor and the bonded store alone, a line of eight stays one step deep whichever end it is joined from, and a question points the warehouses it passes at their root.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test links "the flood day leaves two groups, under harbor and bonded store" ... ok
test links "a road inside one group joins nothing and leaves the count of groups alone" ... ok
test links "a warehouse not on the map is answered, and the table is left as it was" ... ok
test links "a line of eight warehouses stays one step deep" ... ok
test links "the same line, joined from its other end, stays one step deep" ... ok
test links "two groups of equal rank join under the root of the first, whose rank grows" ... ok
test links "a question points every warehouse on its way straight at the root" ... ok

7 tests: 7 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| Every write of `parent` and `rank`, and every read in `root_of` and `rank_of`, is inside its table | proven | The `requires` of `root_of`, `rank_of` and `unite`, and the precondition of `set` in `point` and `unite`. |
| A walk of `point` that meets an entry outside the table stops there | by construction | `at` answers `None` outside a list, and the `None` arm of `point` stops. The positions `point` reads after its first step come from the table, and no contract bounds them. |
| A search answers a warehouse of the map | proven | The `ensures` of `root_of`. |
| Every value written into `parent` is a warehouse of the map | proven | The `requires` of `point` on `top`, met at each call by the `ensures` of `root_of`. The entries the table starts with are by construction: entry k is k. |
| The two tables keep their lengths, and stay as long as each other | proven | The `ensures` of `point`, `compress` and `unite`, and `rank` made from `parent` by `map`. |
| A root is its own parent | by construction | Each entry starts as itself, and a walk that reaches `top` writes `top` there. The tests and the run find it so. |
| After a road opens, both its ends have the same root | tested | The run and the tests, for the days they name. A contract cannot read the entries of a list. |
| An event that names a warehouse off the map leaves the table as it was | tested | The test "a warehouse not on the map is answered, and the table is left as it was". |
| No path from a warehouse to its root is longer than log2 n | by construction | Union by rank, as in How it works. The tests of a line of eight find every warehouse one step below its root, where linking without ranks leaves a path of seven steps. |
| A search points the warehouses it passes at their root | tested | The test "a question points every warehouse on its way straight at the root". |
| Each event costs O(α(n)) steps amortized, and the tables O(n) space | by construction | The published bound of union by rank with path compression, and the costs the standard library states for `at`, `set` and `append` on a list held once. No test measures time. |
| The walk of `point` ends | by construction | Its loop takes at most one turn per warehouse, fixed before it starts. |
| `root_of` ends | not checked | The table stays a forest by construction, and ranks bound its height by log2 n, but no tool checks that the recursion ends. |

Trust the table, and drop the half of the check in `root_of` that keeps a search inside it, and the package is refused:

```diff include="program..refused/1:src/links.una"
--- a/src/links.una
+++ b/src/links.una
@@ -36,7 +36,7 @@
 =
   when parent.at(index: site)
     is Some(above) ->
-      if above != site and is_site(above, count: parent.len)
+      if above != site
         root_of(parent, site: above)
       else
         site
```

`una check .` answers with [U5001](/docs/errors/U5001/). The counterexample is a table of one warehouse whose entry points to -1, a position that does not exist:

```text include="refused/1/expected/rendered.txt"
[U5001] Error: precondition `is_site(above, parent.len)` of this call is refuted
    ╭─[ src/links.una:40:9 ]
    │
 34 │   requires is_site(site, count: parent.len)
    │            ────────────────┬───────────────
    │                            ╰───────────────── requires clause
    │
 40 │         root_of(parent, site: above)
    │         ──────────────┬─────────────
    │                       ╰─────────────── precondition `is_site(above, parent.len)` of this call is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `is_site(above, parent.len)` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, is_site(above, parent.len)) else fail <Variant>`
    │
    │ Note 1: obligation ob-78ded54aa2ac (precondition) is refuted: is_site(above, parent.len)
    │
    │ Note 2: counterexample: above = -1, parent = List#0, parent.len = 1, site = 0
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

Forget, in the header of `unite`, that the two tables have the same length, and the package is refused again. A table of ranks shorter than the table of parents is the classic mistake of keeping two parallel lists by hand:

```diff include="program..refused/2:src/links.una"
--- a/src/links.una
+++ b/src/links.una
@@ -81,7 +81,6 @@
 unite(edit parent: List[Int], edit rank: List[Nat], road: Road) -> Bool
   requires is_site(road.one_end, count: parent.len)
   requires is_site(road.other_end, count: parent.len)
-  requires rank.len == parent.len
   ensures parent.len == old(parent).len
   ensures rank.len == old(rank).len
 =
```

`una check .` reports [U5001](/docs/errors/U5001/) three times: at the two reads of `rank_of`, and at the write of the new rank. The last one shows a counterexample of two warehouses and an empty table of ranks:

```text include="refused/2/expected/rendered.txt#L43-L59"
[U5001] Error: precondition `0 <= top and top < rank.len` of this call is refuted
    ╭─[ src/links.una:94:3 ]
    │
 94 │   edit rank.set(index: top, item: grown)
    │   ───────────────────┬──────────────────
    │                      ╰──────────────────── precondition `0 <= top and top < rank.len` of this call is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `0 <= top and top < rank.len` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, 0 <= top and top < rank.len) else fail <Variant>`
    │
    │ Note 1: obligation ob-7b42a5d667da (precondition) is refuted: 0 <= top and top < rank.len
    │
    │ Note 2: counterexample: grown = 1, one = 0, one_rank = 0, other = 1, other_rank = 0, parent = List#0, parent.len = 2, rank = List#1, rank.len = 0, road = Road#0, road.one_end = 1, road.other_end = 0, tie = true, top = 0
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

Union-find is written the same way in most languages: two arrays of integers, or one array of records, with the two rules, and a recursive or two-pass find. The arrays are trusted: an entry that points outside them, or a table of ranks shorter than the table of parents, is an exception at run time or a read of the wrong memory. Here every write is proven inside its table, and an entry read from the table itself, which the verifier cannot see, is checked where it is read: by the guard in `root_of`, and by the `None` arm of the walk in `point`. Many languages also offer the structure in a library; Una's standard library does not yet, so the entry writes it out.

## Limits

- The facts of union-find are about the contents of the table, which contracts cannot read. That two items share a root after a union, that a root is its own parent and that ranks stay at most log2 n are tested and argued, not proven.
- The check in `root_of` is a test at run time that the verifier cannot remove, because the contents of a list are outside the language of contracts. On a table only this code builds, it always passes.
- The recursion of `root_of` is not proven to end. A table with a cycle in it, which no code here can build, would recurse until the run's depth limit ends it.
- The shape of `unite`, one update per block and one per turn of a loop, works around the cost described in Una's form. Written with two `set`s in a row, the same code is still correct; in una 0.5.7 and earlier each event then copies the table.
- Groups never split. Closing a road again needs another structure, or a rebuild of the table from the roads still open.
- The bound on time is the published one, not measured by the package: no test measures time.
