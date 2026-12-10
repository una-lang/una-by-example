---
pattern: 1
title: Prim's minimum spanning tree
summary: Which cables join every site at the least total cost, grown outward from one site, one cheapest cable at a time?
editions: ["0.5"]
codes: [U5001, U5002]
---

# Prim's minimum spanning tree

One tree grown from the depot, a priority queue of the cables that lead out of it, and a proof that each cable laid brings in a site the tree did not have.

## The problem

A rural network must join a depot, a school, a clinic, a farm and a mill. Contractors offer cables between pairs of sites, each at a price. The planner wants the set of cables that joins every site at the least total cost, and wants to hear about it when some site cannot be joined at all, rather than receive a plan that quietly leaves it out. The crew works outward from the depot: at each step it lays the cheapest offered cable that reaches a site the network does not have yet.

## How it works

A minimum spanning tree is the set of edges that joins every node of a weighted graph at the least total weight, with no loop. Prim's method grows one tree from a start node. It keeps the edges that lead out of the tree in a priority queue, takes the cheapest, and, when its far end is not in the tree yet, adds that node and puts the node's own edges on the queue. An edge whose far end has joined the tree since it was queued is stale: it would close a loop. This entry leaves stale edges in the queue and skips them when they come out, which is called lazy deletion. The other way, a queue that can lower the priority of a node it holds, needs an indexed heap, which `std.collections` does not have.

[Kruskal's method](/patterns/structures-and-algorithms/kruskal/) answers the same question on the same network, and finds the same total, 11. It takes the offers from the cheapest up, wherever they are, and merges groups of sites. Prim's method grows one connected tree, so a cable is kept by asking whether one site is in the tree, a bit of a `BitSet`, instead of comparing the tops of two groups in a union-find table. Reach for Prim's method when the network is given site by site, when the tree must stay connected while it grows, or when the network is dense: with a plain table of the cheapest cable to each site, instead of a queue, Prim's method takes O(V²) steps, which beats any method that sorts all E offers by comparison once E is near V². Reach for Kruskal's method when the offers come as one list, or when a forest of separate trees is an acceptable answer.

The run of this entry grows the tree from the depot. The four cables laid are numbered in the order they were laid; the cable of cost 4 comes out of the queue after the school has joined, and is skipped:

```mermaid
flowchart LR
    accTitle: The five sites and seven offered cables of the run, grown from the depot. Laid in order are depot to clinic at cost 1, clinic to school at 2, school to farm at 5 and farm to mill at 3. The cable of cost 4 between depot and school comes out of the queue after the school joined and is skipped, and the cables of cost 8 and 9 are skipped the same way
    depot[depot, start]
    school[school]
    clinic[clinic]
    farm[farm]
    mill[mill]
    depot ---|"laid 1st, 1"| clinic
    clinic ---|"laid 2nd, 2"| school
    depot -.-|"4, stale"| school
    school ---|"laid 3rd, 5"| farm
    farm ---|"laid 4th, 3"| mill
    clinic -.-|"8, stale"| farm
    clinic -.-|"9, stale"| mill
```

The cost, for V sites and E offers:

- Grouping the offers by site puts each offer on a `PriorityQueue` once under each of its two ends, keyed by the site, and takes them back in the order of the sites: 2E pushes and 2E pops, each O(log E) comparisons, amortized, so O(E log E). Building the two lists of the grouping then takes O(V + E).
- An offer goes on the queue of the growing tree at most once: when the first of its ends joins the tree, and only if the other end is still out. When the second end joins, the first is already in, and the offer is not queued again. So the loop pops at most E entries, a fixed number that its range states, and the pushes and pops take O(E log E).
- Each site joins once, and its offers are read once then: O(V + E) in all. Each test and each addition of a site to the `BitSet` is O(1).
- In all, the run takes O(V + E log E) time. The grouping takes O(V + E) space, the queue at most E entries and the bit set V bits: O(V + E).

With a binary heap, Prim's method and Kruskal's method, with union by rank and path compression as on its entry, share the bound O(E log E). Prim's method pulls ahead on dense networks only in the forms that leave the binary heap out, as said above, or that replace it with a Fibonacci heap, O(E + V log V).

## Una's form

Three things carry the method: a `PriorityQueue` of `std.collections`, made with `lowest_first()`, for the cables that lead out of the tree; a `BitSet` for the sites the tree has reached; and a function whose contract states what laying one cable does:

```una include="program/src/network.una#lay"
--- Lays `cable` to `site`, the end of the cable that the tree has not reached yet, so the tree
--- gains one cable and one site.
lay(edit reached: BitSet, edit cables: List[Cable], cable: Cable, site: Int) -> Unit
  requires site == cable.one_end or site == cable.other_end
  requires is_site(site, count: reached.size) and not reached.has(item: site)
  ensures reached.len == old(reached).len + 1
  ensures cables.len == old(cables).len + 1
=
  edit reached.add(item: site)
  cables = cables.append(item: cable)
```

A contract can name the members of a `BitSet`, with `has`, and the number of them, with `len`. So the `requires` can say "an end of this cable, at a site the tree has not reached", and the verifier proves the `ensures` from the contract of `add`: adding a site that is not a member makes the set one larger. Elsewhere this rule lives in a comment beside a `visited` array. Here every call of `lay` must show that its site is new, and a call that cannot is refused, as the first `refused` package below shows.

A site that cannot be joined is a declared failure, `Gap`, not a forest returned as if it were a tree. [Contracts](/learn/contracts/), [failure](/learn/failure/), [loops](/learn/loops/) and [collections](/learn/collections/) teach the parts.

## The program

```una title="program/src/network.una" verified="check, run, test" include="program/src/network.una"
module network

import std.collections (BitSet, PriorityQueue, empty_bit_set, lowest_first)

--- A cable that could join two sites, and what it costs to lay.
pub kind Cable
  one_end: Int
  other_end: Int
  cost: Nat

--- The cables that join every site, in the order they were laid, and what they cost together.
pub kind Tree
  cables: List[Cable]
  cost: Nat

--- Why no tree joins every site: some sites no cable reaches, or a cable names a site that does
--- not exist.
pub kind Gap = Disconnected(unreached: Int) | NoSuchSite(site: Int)

--- Whether `index` is one of the sites of a network of `count` sites, numbered from 0.
predicate reflect is_site(index: Int, count: Int) -> Bool = 0 <= index and index < count

--- The offers grouped by the site they touch: the offers that touch site `s` are the entries of
--- `slots` from position `starts[s]` up to, and not including, position `starts[s + 1]`.
pub kind Incidence
  starts: List[Int]
  slots: List[Cable]

--- Groups the offers by the sites they touch, each offer once under each of its two ends. It
--- fails on an offer that names a site that does not exist.
incidence(sites: List[Text], offers: List[Cable]) -> Incidence
  fails Gap
=
  var by_end: PriorityQueue[Cable, Int] = lowest_first()
  for offer in offers
    for site in [offer.one_end, offer.other_end]
      if not is_site(site, count: sites.len)
        fail NoSuchSite(site)
      edit by_end.push(item: offer, priority: site)
  var starts: List[Int] = []
  var slots: List[Cable] = []
  for turn in 0..<2 * offers.len
    const next = edit by_end.pop_ranked()
    when next
      is Some(ranked) ->
        for site in starts.len..ranked.priority
          starts = starts.append(item: slots.len)
        slots = slots.append(item: ranked.item)
      is None -> unit
  for site in starts.len..sites.len
    starts = starts.append(item: slots.len)
  Incidence(starts, slots)

--- Puts on `waiting` each offer that touches `site` and whose other end the tree has not
--- reached yet.
push_outward(edit waiting: PriorityQueue[Cable, Nat], grouped: Incidence, reached: BitSet,
  site: Int
) -> Unit
=
  const first = grouped.starts.at(index: site).or_else(default: 0)
  const after = grouped.starts.at(index: site + 1).or_else(default: 0)
  for position in first..<after
    when grouped.slots.at(index: position)
      is Some(offer) ->
        const beyond = if offer.one_end == site then offer.other_end else offer.one_end
        if not reached.has(item: beyond)
          edit waiting.push(item: offer, priority: offer.cost)
      is None -> unit

--- Lays `cable` to `site`, the end of the cable that the tree has not reached yet, so the tree
--- gains one cable and one site.
lay(edit reached: BitSet, edit cables: List[Cable], cable: Cable, site: Int) -> Unit
  requires site == cable.one_end or site == cable.other_end
  requires is_site(site, count: reached.size) and not reached.has(item: site)
  ensures reached.len == old(reached).len + 1
  ensures cables.len == old(cables).len + 1
=
  edit reached.add(item: site)
  cables = cables.append(item: cable)

--- The cheapest tree of cables that joins every site, grown from `start` (Prim's method). It fails
--- when a site cannot be joined, rather than give back a tree that leaves it out.
pub cheapest(sites: List[Text], offers: List[Cable], start: Int) -> Tree
  requires is_site(start, count: sites.len)
  ensures result.cables.len + 1 == sites.len
  fails Gap
=
  const grouped = incidence(sites, offers)
    if error pass
  var reached = empty_bit_set(size: sites.len)
  edit reached.add(item: start)
  var cables: List[Cable] = []
  var cost: Nat = 0
  var waiting: PriorityQueue[Cable, Nat] = lowest_first()
  push_outward(edit waiting, grouped, reached, site: start)
  for turn in 0..<offers.len
    const next = edit waiting.pop()
    when next
      is Some(cable) ->
        const far = if reached.has(item: cable.one_end) then cable.other_end else cable.one_end
        if is_site(far, count: reached.size) and not reached.has(item: far)
          lay(edit reached, edit cables, cable, site: far)
          cost = cost + cable.cost
          push_outward(edit waiting, grouped, reached, site: far)
      is None -> unit
  if cables.len + 1 != sites.len
    fail Disconnected(unreached: sites.len - 1 - cables.len)
  Tree(cables, cost)

--- The sites and offers of the run, the network of the Kruskal entry.
const sites: List[Text] = ["depot", "school", "clinic", "farm", "mill"]

const offers: List[Cable] = [Cable(one_end: 0, other_end: 1, cost: 4),
  Cable(one_end: 0, other_end: 2, cost: 1), Cable(one_end: 1, other_end: 2, cost: 2),
  Cable(one_end: 1, other_end: 3, cost: 5), Cable(one_end: 2, other_end: 3, cost: 8),
  Cable(one_end: 3, other_end: 4, cost: 3), Cable(one_end: 2, other_end: 4, cost: 9)
]

pub main() -> Unit
  uses @console: Console[print]
=
  const grown = attempt cheapest(sites, offers, start: 0)
  when grown
    is Ok(tree) ->
      for cable in tree.cables
        const one = sites.at(index: cable.one_end).or_else(default: "?")
        const other = sites.at(index: cable.other_end).or_else(default: "?")
        @console.print("{one} to {other}: {cable.cost}")
      @console.print("total: {tree.cost}")
    is Err(gap) -> @console.print("no tree: {gap}")

test "the total is Kruskal's on the network of its entry"
  do cheapest(sites, offers, start: 0).cost
  expect result == 11

test "grown from the mill, the tree costs the same"
  do cheapest(sites, offers, start: 4).cost
  expect result == 11

test "the cables are laid in the order the tree reaches the sites"
  do cheapest(sites, offers, start: 0).cables.map(each: fn(cable) -> cable.cost)
  expect result == [1, 2, 5, 3]

test "the dearest cable of a triangle is left out"
  do cheapest(["depot", "school", "clinic"],
    offers: [Cable(one_end: 0, other_end: 1, cost: 1), Cable(one_end: 1, other_end: 2, cost: 2),
      Cable(one_end: 0, other_end: 2, cost: 3)
    ], start: 2
  ).cost
  expect result == 3

test "a cable from a site to itself is never laid"
  do cheapest(["depot", "school"],
    offers: [Cable(one_end: 0, other_end: 0, cost: 0), Cable(one_end: 0, other_end: 1, cost: 6)],
    start: 0
  ).cables.len
  expect result == 1

test "a site no cable reaches is reported"
  do cheapest(["depot", "school", "clinic"], offers: [Cable(one_end: 0, other_end: 1, cost: 6)],
    start: 0
  )
  expect fails Disconnected

test "a cable to a site that does not exist is reported"
  do cheapest(["depot", "school"],
    offers: [Cable(one_end: 0, other_end: 7, cost: 1), Cable(one_end: 0, other_end: 1, cost: 2)],
    start: 0
  )
  expect fails NoSuchSite
```

`una run .` prints the cables in the order they were laid, and their total:

```text include="program/expected/output.txt"
depot to clinic: 1
school to clinic: 2
school to farm: 5
farm to mill: 3
total: 11
```

Kruskal's method, on the same offers, prints the same four cables in the order of their cost, 1, 2, 3, 5, and the same total, 11.

Five things to read in it:

- The `if` before `lay` asks two questions of the far end of a cable: whether it is a site, and whether the tree lacks it. The second is the lazy deletion. Together with the `const far` above it, which picks an end of the cable, it is exactly what `lay` requires, so a stale entry cannot be laid by mistake, and no site but an end of the cable can be recorded for it.
- `push_outward` reads the bounds of a site's offers with `or_else(default: 0)`. The verifier does not know how many entries `starts` has once the loops that build it are over, so a read that finds nothing gives the empty range 0 to 0, and a site with no offers queues nothing. The value 0 is never mistaken for a position, since the range is empty.
- After the loop, `cheapest` compares the number of cables with the number of sites. The loop forgets what it learned about `cables`, so this check is what proves the `ensures`, and it is also where a network that cannot be joined becomes `Disconnected`.
- `main` names the two ends of each cable with `or_else(default: "?")`, since `at` gives an `Option` and the verifier does not know the ends are inside the list of sites. They are, because `incidence` reported every offer that names a site outside it, so the `?` is never printed.
- The reached sites, the cables and their cost are three bindings, not one record. Each is updated in place, as the only holder of its value.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test network "the total is Kruskal's on the network of its entry" ... ok
test network "grown from the mill, the tree costs the same" ... ok
test network "the cables are laid in the order the tree reaches the sites" ... ok
test network "the dearest cable of a triangle is left out" ... ok
test network "a cable from a site to itself is never laid" ... ok
test network "a site no cable reaches is reported" ... ok
test network "a cable to a site that does not exist is reported" ... ok

7 tests: 7 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| Each cable laid brings into the tree a site it had not reached | proven | The two `requires` of `lay`: the site is an end of the cable, and the tree lacks it. The `const` and the `if` before its one call meet them, and its `ensures` follows from the contract of `add` on a `BitSet`, which grows the set only for a site that is not a member. |
| A tree is given back only with one cable fewer than there are sites | proven | The `ensures` of `cheapest`, through the check after the loop. |
| No site outside the network is added to the tree | proven | The precondition of `add`, through the `is_site` test in the loop and the `requires` of `cheapest` on `start`. |
| Each cable laid touches the tree | by construction | An offer is queued only from a site the tree has reached, and sites never leave the tree. |
| A tree of V - 1 such cables reaches all V sites | by construction | It follows from the first claim, one turn of the loop at a time; the verifier forgets the count once the loop ends. |
| The loop takes enough turns | by construction | Each offer is queued at most once, so E pops empty the queue. |
| A stale entry is skipped | tested | The third test: the cable of cost 4 comes out after the school joined, and is not laid. |
| An offer that names a site that does not exist is reported | tested | The last test, through the check in `incidence`. |
| The total is the least possible | tested | The run and the tests: Kruskal's total on the network of its entry, from two start sites, and a triangle. |
| The run takes O(V + E log E) time | not checked | The costs of `std.collections` stated by the language, added up above. No tool checks them, and the package holds no scaling test. |

Forget the lazy deletion, and lay every cable that comes out of the queue whose far end is a site, and the package is refused:

```diff include="program..refused/1:src/network.una"
--- a/src/network.una
+++ b/src/network.una
@@ -98,7 +98,7 @@
     when next
       is Some(cable) ->
         const far = if reached.has(item: cable.one_end) then cable.other_end else cable.one_end
-        if is_site(far, count: reached.size) and not reached.has(item: far)
+        if is_site(far, count: reached.size)
           lay(edit reached, edit cables, cable, site: far)
           cost = cost + cable.cost
           push_outward(edit waiting, grouped, reached, site: far)
```

`una check .` answers with [U5001](/docs/errors/U5001/). The counterexample is a network of one site, and a cable from that site to itself: its far end is the start, which the tree already holds.

```text include="refused/1/expected/rendered.txt"
[U5001] Error: precondition `is_site(far, reached.size) and not reached.has(item: far)` of this call is refuted
     ╭─[ src/network.una:102:11 ]
     │
  74 │   requires is_site(site, count: reached.size) and not reached.has(item: site)
     │            ─────────────────────────────────┬────────────────────────────────
     │                                             ╰────────────────────────────────── requires clause
     │
 102 │           lay(edit reached, edit cables, cable, site: far)
     │           ────────────────────────┬───────────────────────
     │                                   ╰───────────────────────── precondition `is_site(far, reached.size) and not reached.has(item: far)` of this call is refuted
     │
     │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `is_site(far, reached.size) and not reached.has(item: far)` does not hold
     │
     │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, is_site(far, reached.size) and not reached.has(item: far)) else fail <Variant>`
     │
     │ Note 1: obligation ob-e43076c193b2 (precondition) is refuted: is_site(far, reached.size) and not reached.has(item: far)
     │
     │ Note 2: counterexample: cable = Cable#0, cable.one_end = 0, cable.other_end = 0, cables = List#1, cables.len = 0, cost = 0, far = 0, next = Some, next.value = Unknown#0, offers = List#0, offers.len = 1, reached = BitSet#0, reached.len = 1, sites = List#0, sites.len = 1, start = 0, turn = 0, waiting = PriorityQueue#1, waiting.len = 1
     │
     │ Note 3: run `una explain U5001` for an explanation
─────╯
```

Trust the loop to have joined every site, and drop the check after it, and the package is refused too:

```diff include="program..refused/2:src/network.una"
--- a/src/network.una
+++ b/src/network.una
@@ -103,8 +103,6 @@
           cost = cost + cable.cost
           push_outward(edit waiting, grouped, reached, site: far)
       is None -> unit
-  if cables.len + 1 != sites.len
-    fail Disconnected(unreached: sites.len - 1 - cables.len)
   Tree(cables, cost)
 
 --- The sites and offers of the run, the network of the Kruskal entry.
```

`una check .` answers with [U5002](/docs/errors/U5002/): the postcondition cannot be proven, so it is refused, as an unknown always is. On a network with a site that no cable reaches, the result would be a forest returned as a tree. The help suggests a helper whose `ensures` states one turn of the loop; `lay` already is one, but no fact about `cables` survives the loop, which is why the check after it is needed.

```text include="refused/2/expected/rendered.txt"
[U5002] Error: postcondition of `cheapest` could not be proven (the loop forgets every fact about the list `cables` and `cost` but the refinements of their types, and the length of `cables` when the loop only `set`s its elements, so the counterexample sets `cables` and `cost` freely; state what one iteration does as the `ensures` of a helper with an `edit` parameter, and call the helper in the loop)
    ╭─[ src/network.una:85:11 ]
    │
 85 │   ensures result.cables.len + 1 == sites.len
    │           ─────────────────┬────────────────
    │                            ╰────────────────── postcondition of `cheapest` could not be proven (the loop forgets every fact about the list `cables` and `cost` but the refinements of their types, and the length of `cables` when the loop only `set`s its elements, so the counterexample sets `cables` and `cost` freely; state what one iteration does as the `ensures` of a helper with an `edit` parameter, and call the helper in the loop)
    │                            │
    │                            ╰────────────────── ensures clause
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `result.cables.len + 1 == sites.len` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-81a974c9961e (postcondition) is unknown: result.cables.len + 1 == sites.len
    │
    │ Note 2: run `una explain U5002` for an explanation
────╯
```

## What it replaces elsewhere

Prim's method is usually written with a binary heap of pairs and an array of booleans that marks the nodes in the tree. That a node is taken only once, and that the result has one edge fewer than the graph has nodes, are kept by the code's shape and stated, if at all, in a comment. Here the first is a contract of `lay`, checked at every call, and the second is a postcondition that the verifier holds the function to, with a declared failure for the network it does not fit. Lazy deletion is the usual choice when the heap at hand cannot lower a priority, as here.

## Limits

- Minimality is not proven. The contracts can speak of which sites are in the tree and of counts, not of the costs of the cables left out.
- That V - 1 cables reach every site rests on the loop, which the verifier does not carry past its end. The check after the loop proves the count, not that the count means what the first row of the table says.
- The queue may hold up to E entries, where a queue that could lower a priority would hold at most V. The bound stays O(E log E). On a network with at most one offer for each pair of sites, E is below V², so log E is below 2 log V and the two bounds are the same.
- The grouping orders the offers with a priority queue, O(E log E). A counting sort by site would take O(V + E), and would not change the bound of the whole run.
- Among trees of equal cost, which one is returned depends on the order of the offers. The total does not.
- The costs are plain numbers with no unit, as on the Kruskal entry, so that the two runs can be compared line for line.
