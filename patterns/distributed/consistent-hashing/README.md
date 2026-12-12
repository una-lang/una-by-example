---
pattern: 1
title: Consistent hashing
summary: Keys are spread over a set of cache nodes, and a node that joins should take over a few keys, not reshuffle them all.
editions: ["0.5"]
codes: [U5001]
---

# Consistent hashing

Keys and nodes placed on a ring of positions by one hash, each node at four distinct positions, each key owned by the first position clockwise from it, found by a binary search in O(log n), and a proof that the search wraps past the top of the ring.

## The problem

A shop keeps its shopping carts in a cache spread over three nodes. Each cart lives on one node, and every server of the shop must find that node from the cart's key alone, without asking anyone. The plain way is the key's hash modulo the number of nodes. On a busy evening the shop adds a fourth node, and the modulus changes from 3 to 4: most carts now map to another node, and every one of them is a miss until it is copied over. The shop wants a fourth node to take over only its share of the carts, and leave every other cart where it is.

## How it works

Consistent hashing places both the nodes and the keys on a ring of positions with one hash function, and gives each key to the first node met going clockwise from it. Any client that knows the nodes finds a key's owner by itself, with no directory to ask. When a node joins, it takes only the keys between its positions and the positions before them; when one leaves, only its own keys move, each to the next position. Plain hashing modulo the number of nodes moves most keys on every change. Each node sits at several positions, its virtual nodes, so that its share of the ring is the sum of several arcs rather than one. Reach for it when the set of nodes changes while the keys should stay put, as in a cache cluster or a sharded store. When the set of nodes is fixed, the modulo is simpler, and a central directory that records where each key lives can balance the load more evenly than any hash.

What the join of this entry does with each cart key when cache-d joins the three nodes:

```mermaid
flowchart TD
    accTitle: For each cart key, the join hashes the key to a position, finds its owner by binary search on the ring before and after cache-d joins, and moves the key only when the owner changed
    K["A cart key, such as cart:1017"] --> P["Its position: a Horner hash of its bytes, times 633, mod 1024"]
    P --> B["Owner before: binary search for the first of the 12 positions of cache-a, cache-b and cache-c at or after it, past 1023 back to the lowest"]
    P --> A["Owner after: the same search on the ring with the 4 positions of cache-d added"]
    B --> Q{"Same owner?"}
    A --> Q
    Q -->|"yes"| S["The key stays on its node"]
    Q -->|"no, a position of cache-d comes first"| M["Move the key from its old owner to cache-d, and count it"]
```

## Una's form

The ring has 1024 positions, and its size is a module constant that the types use ([Kinds](/learn/kinds/), [Contracts](/learn/contracts/)). A position has a refinement type over `I64`, so every place that computes one must prove it lands on the ring ([Numbers](/learn/numbers/)). The hash is a recurrence over the bytes of a name, Horner's rule for a polynomial, with the remainder taken at each step. A node's virtual nodes are a second recurrence, a linear congruential one: the position of its name, then each one multiplied again by the spreading constant and moved on by an odd `stride`. With those two constants it passes through all 1024 positions before it repeats, so a node's four positions are always distinct ([Loops](/learn/loops/)):

```una include="program/src/shards.una#stride..virtuals"
--- The increment of the recurrence that places a node's virtual nodes. With an odd increment
--- and a multiplier one above a multiple of 4, as 633 is, the recurrence visits all 1024
--- positions before it repeats, so four steps in a row never meet the same position twice.
pub const stride: I64 = 1

--- A position on the ring.
pub kind Position = I64 where it >= 0 and it < ring

--- A cache node, and one position it sits at.
pub kind Node
  name: Text
  at: Position

--- One step of Horner's rule: the hash so far times the base, plus the next byte, on the ring.
pub horner(hash: Position, byte: U8) -> Position = (hash * base + byte.to_i64()) mod ring

--- The position of a name: a polynomial hash of its bytes, then spread.
pub position(name: Text) -> Position
=
  var hash: Position = 0
  for byte in name.bytes()
    hash = horner(hash, byte: byte)
  (hash * spread) mod ring

--- The positions of the node `name`, its virtual nodes: the position of its name, then each one
--- spread again and moved on by `stride`, four distinct positions.
pub virtuals(name: Text) -> List[Node]
=
  var at: Position = position(name)
  var placed: List[Node] = []
  for copy in 1..replicas
    placed = placed.append(item: Node(name: name, at: at))
    at = (at * spread + stride) mod ring
  placed
```

Where the nodes sit is a `Map` from position to node name. A map lists its keys in ascending order ([Collections](/learn/collections/)), so its keys and values, copied once into two arrays, are the ring sorted for a binary search. A refinement of the record states what the lookup needs: at least one position, and one name for each. `claim` is the one place a position is taken, and its contracts state the rule of a collision: the node that was there first keeps it.

```una include="program/src/shards.una#claim"
--- `placed`, the positions taken on a ring with the name of the node at each, with `node` at
--- its position, unless a node sits there already: the first one keeps it.
pub claim(placed: Map[Position, Text], node: Node) -> Map[Position, Text]
  ensures result.has(key: node.at) and result.len >= 1
  ensures placed.has(key: node.at) implies result == placed
=
  if placed.has(key: node.at) then placed else placed.with(key: node.at, value: node.name)
```

```una include="program/src/shards.una#Layout..settle"
--- Where the nodes sit, and the same as two arrays for the lookup: `spots`, the positions in
--- ascending order, and `names`, the node at each position, index by index.
pub kind Layout
  placed: Map[Position, Text]
  spots: Array[I64]
  names: Array[Text]

--- A ring of at least one position, with one name for each.
pub kind Ring = Layout where it.spots.len >= 1 and it.names.len == it.spots.len

--- The ring of `placed`, where `anchor` was placed before. Claiming its position again changes
--- nothing, and tells the verifier that the ring holds a position. The arrays are the map's
--- keys and values, in its ascending order: O(n) to build.
pub settle(placed: Map[Position, Text], anchor: Node) -> Ring
=
  const held = claim(placed, node: anchor)
  Layout(placed: held, spots: array(held.keys()), names: array(held.values()))
```

The lookup is a binary search over the positions. Its contracts do not need the array to be sorted: they say that the position just before the index found is below the key, and the one at it is at least the key. Each recursive call keeps that, and the verifier checks it at every call ([Functions](/learn/functions/)). `owning` adds the wrap: when the search runs off the end, the walk goes past the top of the ring to index 0. What `owning` states about that case is that the last position is below the key; that every position is follows only from the array being sorted.

```una include="program/src/shards.una#lower..owner"
--- The index from `low` to `high` where `key` would go in `spots`, found by halving the range, in
--- O(log n): the position just before it is below `key`, and the one at it, when there is one,
--- is at least `key`. The bounds start that way, and each halving keeps them so.
pub lower(spots: Array[I64], key: I64, low: Int, high: Int) -> Int
  requires 0 <= low and low <= high and high <= spots.len
  requires low == 0 or spots.get(index: low - 1) < key
  requires high == spots.len or spots.get(index: high) >= key
  ensures low <= result and result <= high
  ensures result == 0 or spots.get(index: result - 1) < key
  ensures result == spots.len or spots.get(index: result) >= key
=
  if low == high
    low
  else
    const middle = low + (high - low) / 2
    if spots.get(index: middle) < key
      lower(spots, key: key, low: middle + 1, high: high)
    else
      lower(spots, key: key, low: low, high: middle)

--- The index of the position that owns `key`: the first at or after it, or, when every position
--- is below `key`, past the top of the ring back to index 0.
pub owning(nodes: Ring, key: Position) -> Int
  ensures 0 <= result and result < nodes.spots.len
  ensures result == 0 or nodes.spots.get(index: result - 1) < key
  ensures nodes.spots.get(index: result) >= key or (result == 0 and nodes.spots.get(index: nodes.spots.len - 1) < key)
=
  const after = lower(nodes.spots, key: key, low: 0, high: nodes.spots.len)
  if after == nodes.spots.len then 0 else after

--- The node that owns `key`: the node at the first position clockwise from it.
pub owner(nodes: Ring, key: Position) -> Text = nodes.names.get(index: owning(nodes, key: key))
```

What makes the form Una's own is that wrapping around the ring is not a fallback someone may forget: it is a postcondition, and a search that ends at the wrong end of the array is refused with the case that breaks it. Moving a key is a capability, so the one function that touches the network says so in its header ([Capabilities](/learn/capabilities/)).

## The program

:::steps
```una title="program/src/shards.una" verified="check, run, test" include="program/src/shards.una"
module shards

--- The number of positions on the ring, 0 to 1023.
pub const ring: I64 = 1024

--- The base of the polynomial hash of a name.
pub const base: I64 = 31

--- An odd multiplier near 1024 times the golden ratio's fraction. Multiplying by it spreads
--- names that differ only in their last letter, which the polynomial hash leaves side by side.
pub const spread: I64 = 633

--- How many positions each node takes on the ring: its virtual nodes.
pub const replicas: Int = 4

--- The increment of the recurrence that places a node's virtual nodes. With an odd increment
--- and a multiplier one above a multiple of 4, as 633 is, the recurrence visits all 1024
--- positions before it repeats, so four steps in a row never meet the same position twice.
pub const stride: I64 = 1

--- A position on the ring.
pub kind Position = I64 where it >= 0 and it < ring

--- A cache node, and one position it sits at.
pub kind Node
  name: Text
  at: Position

--- One step of Horner's rule: the hash so far times the base, plus the next byte, on the ring.
pub horner(hash: Position, byte: U8) -> Position = (hash * base + byte.to_i64()) mod ring

--- The position of a name: a polynomial hash of its bytes, then spread.
pub position(name: Text) -> Position
=
  var hash: Position = 0
  for byte in name.bytes()
    hash = horner(hash, byte: byte)
  (hash * spread) mod ring

--- The positions of the node `name`, its virtual nodes: the position of its name, then each one
--- spread again and moved on by `stride`, four distinct positions.
pub virtuals(name: Text) -> List[Node]
=
  var at: Position = position(name)
  var placed: List[Node] = []
  for copy in 1..replicas
    placed = placed.append(item: Node(name: name, at: at))
    at = (at * spread + stride) mod ring
  placed

--- `placed`, the positions taken on a ring with the name of the node at each, with `node` at
--- its position, unless a node sits there already: the first one keeps it.
pub claim(placed: Map[Position, Text], node: Node) -> Map[Position, Text]
  ensures result.has(key: node.at) and result.len >= 1
  ensures placed.has(key: node.at) implies result == placed
=
  if placed.has(key: node.at) then placed else placed.with(key: node.at, value: node.name)

--- `placed` with every position of the node `name`.
pub occupy(placed: Map[Position, Text], name: Text) -> Map[Position, Text]
=
  const positions = virtuals(name)
  positions.fold(initial: placed, step: fn(taken, node) -> claim(taken, node: node))

--- Where the nodes sit, and the same as two arrays for the lookup: `spots`, the positions in
--- ascending order, and `names`, the node at each position, index by index.
pub kind Layout
  placed: Map[Position, Text]
  spots: Array[I64]
  names: Array[Text]

--- A ring of at least one position, with one name for each.
pub kind Ring = Layout where it.spots.len >= 1 and it.names.len == it.spots.len

--- The ring of `placed`, where `anchor` was placed before. Claiming its position again changes
--- nothing, and tells the verifier that the ring holds a position. The arrays are the map's
--- keys and values, in its ascending order: O(n) to build.
pub settle(placed: Map[Position, Text], anchor: Node) -> Ring
=
  const held = claim(placed, node: anchor)
  Layout(placed: held, spots: array(held.keys()), names: array(held.values()))

--- The ring of the nodes `first` and `rest`, placed in that order.
pub ring_of(first: Text, rest: List[Text]) -> Ring
=
  const placed = rest.fold(initial: occupy(empty_map(), name: first),
    step: fn(taken, name) -> occupy(taken, name: name)
  )
  settle(placed, anchor: Node(name: first, at: position(first)))

--- The ring with the node `name` added.
pub grown(nodes: Ring, name: Text) -> Ring = settle(occupy(nodes.placed, name: name),
  anchor: Node(name: name, at: position(name))
)

--- The index from `low` to `high` where `key` would go in `spots`, found by halving the range, in
--- O(log n): the position just before it is below `key`, and the one at it, when there is one,
--- is at least `key`. The bounds start that way, and each halving keeps them so.
pub lower(spots: Array[I64], key: I64, low: Int, high: Int) -> Int
  requires 0 <= low and low <= high and high <= spots.len
  requires low == 0 or spots.get(index: low - 1) < key
  requires high == spots.len or spots.get(index: high) >= key
  ensures low <= result and result <= high
  ensures result == 0 or spots.get(index: result - 1) < key
  ensures result == spots.len or spots.get(index: result) >= key
=
  if low == high
    low
  else
    const middle = low + (high - low) / 2
    if spots.get(index: middle) < key
      lower(spots, key: key, low: middle + 1, high: high)
    else
      lower(spots, key: key, low: low, high: middle)

--- The index of the position that owns `key`: the first at or after it, or, when every position
--- is below `key`, past the top of the ring back to index 0.
pub owning(nodes: Ring, key: Position) -> Int
  ensures 0 <= result and result < nodes.spots.len
  ensures result == 0 or nodes.spots.get(index: result - 1) < key
  ensures nodes.spots.get(index: result) >= key or (result == 0 and nodes.spots.get(index: nodes.spots.len - 1) < key)
=
  const after = lower(nodes.spots, key: key, low: 0, high: nodes.spots.len)
  if after == nodes.spots.len then 0 else after

--- The node that owns `key`: the node at the first position clockwise from it.
pub owner(nodes: Ring, key: Position) -> Text = nodes.names.get(index: owning(nodes, key: key))

--- The cache nodes, which hold the keys. Moving a key copies it over the network.
pub capability Cluster
  op move(key: Text, source: Text, target: Text) -> Unit

--- Moves the keys that the node `joined` takes over when it joins `nodes`, and gives how many
--- moved.
pub join(nodes: Ring, joined: Text, keys: List[Text]) -> Int
  uses @cluster: Cluster[move]
=
  const after = grown(nodes, name: joined)
  var moved = 0
  for key in keys
    const was = owner(nodes, key: position(key))
    const now = owner(after, key: position(key))
    if now != was
      @cluster.move(key, source: was, target: now)
      moved = moved + 1
  moved

--- Three cache nodes.
pub cluster() -> Ring = ring_of("cache-a", rest: ["cache-b", "cache-c"])

--- The keys of eight shopping carts.
pub carts() -> List[Text] = ["cart:1013", "cart:1014", "cart:1015", "cart:1016", "cart:1017",
  "cart:1018", "cart:1019", "cart:1020"
]

--- How many of the ring's positions `name` owns: the share of the keys that land on it.
pub share(nodes: Ring, name: Text) -> Int
=
  var owned = 0
  for spot in 0..ring - 1
    if owner(nodes, key: spot) == name
      owned = owned + 1
  owned

--- The node `name` and its positions, as a line of the output.
pub placement(name: Text) -> Text
=
  var line = "{name} at"
  for node in virtuals(name)
    line = "{line} {node.at}"
  line

--- A stand-in for the cluster that prints each move.
pub handler printing() for Cluster
  uses @console: Console[print]
  op move(key, source, target) = @console.print("move {key} from {source} to {target}")

--- A stand-in for the cluster that does nothing.
pub handler quiet() for Cluster
  op move(key, source, target) = unit

--- Places the carts on three nodes, then a fourth node joins.
pub main() -> Unit
  uses @console: Console[print]
=
  const nodes = cluster()
  const names = ["cache-a", "cache-b", "cache-c"]
  for name in names
    @console.print("{placement(name)}, owns {share(nodes, name: name)} of {ring}")
  for key in carts()
    @console.print("{key} at {position(key)} on {owner(nodes, key: position(key))}")
  const newcomer = "cache-d"
  const after = grown(nodes, name: newcomer)
  @console.print("{placement(newcomer)} joins, owns {share(after, name: newcomer)} of {ring}")
  const moved = join(nodes, joined: newcomer, keys: carts()) with @cluster = printing()
  @console.print("{moved} of {carts().len} keys moved")

--- Two nodes at one position each, 10 and 20.
pub pair() -> Ring
=
  const placed: Map[Position, Text] = empty_map()
  settle(placed.with(key: 10, value: "low").with(key: 20, value: "high"),
    anchor: Node(name: "low", at: 10)
  )

test "cache-d's join moves 2 of the 8 carts"
  given @cluster = quiet()
  do join(cluster(), joined: "cache-d", keys: carts())
  expect result == 2

test "a name whose hash is a multiple of 128 still gets four positions"
  do ring_of("node-171", rest: []).spots.len
  expect result == 4

test "every position of the ring has one owner"
  do ["cache-a", "cache-b", "cache-c"].fold(initial: 0,
    step: fn(sum, name) -> sum + share(cluster(), name: name)
  )
  expect result == ring.to_int()

test "a key at a node's own position is that node's"
  do owner(pair(), key: 20)
  expect result == "high"

test "a key past the last position goes round to the first"
  do owner(pair(), key: 21)
  expect result == "low"

test "a key below the first position goes to it"
  do owner(pair(), key: 0)
  expect result == "low"

test "a node that comes to a taken position leaves it to the node there"
  do claim(pair().placed, node: Node(name: "twin", at: 10)).get(key: 10)
  expect result == Some("low")
```

1. **`fn(taken, node) -> claim(taken, node: node)`.** [`fold`](/learn/collections/functions-over-lists-map-filter-and-fold/) calls the lambda once for each position of the node, in order. Its first parameter, `taken`, is the accumulator: `placed` at the start, then what the lambda gave for the position before. The second, `node`, is the position at hand.
2. **`fn(taken, name) -> occupy(taken, name: name)`.** The same shape over the nodes: `taken` is the accumulator, starting from the positions of `first`, and `name` the node at hand.
:::

`una run .` prints:

```text include="program/expected/output.txt"
cache-a at 294 759 192 705, owns 345 of 1024
cache-b at 927 40 745 546, owns 355 of 1024
cache-c at 536 345 274 387, owns 324 of 1024
cart:1013 at 835 on cache-b
cart:1014 at 444 on cache-c
cart:1015 at 53 on cache-a
cart:1016 at 686 on cache-a
cart:1017 at 295 on cache-c
cart:1018 at 928 on cache-b
cart:1019 at 537 on cache-b
cart:1020 at 127 on cache-a
cache-d at 145 650 827 228 joins, owns 313 of 1024
move cart:1015 from cache-a to cache-d
move cart:1020 from cache-a to cache-d
2 of 8 keys moved
```

Three things to read in it:

- The twelve positions, in order, are 40 (cache-b), 192 (cache-a), 274 (cache-c), 294 (cache-a), 345 and 387 (cache-c), 536 (cache-c), 546 (cache-b), 705 (cache-a), 745 (cache-b), 759 (cache-a) and 927 (cache-b). Cart 1018, at 928, is past the last of them: its walk goes round to 40, cache-b. Cart 1015, at 53, belongs to cache-a at 192.
- Cache-d joins at 145, 650, 827 and 228. Carts 1015, at 53, and 1020, at 127, now meet 145 before 192; those two move, both from cache-a. The other six carts stay where they were: cart 1017, at 295, still meets 345 first, since 228 is behind it.
- The shares are 345, 355 and 324 positions of 1024, where an even split is 341. One arc per node gives these names 242 to 391. These names split more evenly than most; Limits gives the typical figures. Cache-d takes 313 positions, from all three nodes.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test shards "cache-d's join moves 2 of the 8 carts" ... ok
test shards "a name whose hash is a multiple of 128 still gets four positions" ... ok
test shards "every position of the ring has one owner" ... ok
test shards "a key at a node's own position is that node's" ... ok
test shards "a key past the last position goes round to the first" ... ok
test shards "a key below the first position goes to it" ... ok
test shards "a node that comes to a taken position leaves it to the node there" ... ok

7 tests: 7 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| Every position, of a key or of a virtual node, is from 0 to 1023 | proven | The refinement of `Position`, an obligation at the result of `horner`, `position` and each step of `virtuals`. |
| A node that comes to a taken position leaves it to the node there; afterwards the map holds the position | proven | The two `ensures` of `claim`. |
| A ring holds at least one position, and one name for each | proven | The refinement of `Ring`, an obligation at the result of `settle`. |
| The position just before the index the search finds is below the key, and the one at it is at least the key | proven | The `ensures` of `lower`, checked against its own `requires` at each recursive call. |
| The owner's position is at or after the key, or the last position is below the key and the owner is at index 0 | proven | The `ensures` of `owning`. |
| The positions are in ascending order, so the index found is the first position at or after the key, and when the search wraps, every position is below the key | by construction | The arrays are the keys and values of a `Map`, which lists its keys in ascending order (`spec/21`). No contract states the order of an array. |
| A node's four virtual positions are distinct | by construction | The recurrence of `virtuals` has a full period of 1024 (the Hull-Dobell theorem: an odd increment, and a multiplier one above a multiple of 4). A test checks a name whose hash, 128, made the previous recurrence repeat. |
| A lookup takes O(log n) for n positions, and ends | by construction | Each call of `lower` halves the range from `low` to `high`; no tool states the cost or the end of a recursion. |
| A join moves 2 of the 8 carts, the two whose first position clockwise is now cache-d's | tested | A test, for the ring it names, and the output, which the check compares byte for byte. |
| Every position of the ring has one owner: the three shares add up to 1024 | tested | A test, for the cluster it names. |
| A key at a position is that node's, a key past the last position wraps to the first, and a key below the first goes to it | tested | Three tests, at those boundaries. |
| Every server computes the same ring | assumed | A fact about deployment: each server must know the same nodes, in the same order. |
| A move copies the cart to the new node before readers look there | assumed | A fact about the real cluster, played here by a handler. |

A hash without its remainder leaves the ring. Here the step of Horner's rule loses its `mod`:

```diff include="program..refused/1:src/shards.una"
--- a/src/shards.una
+++ b/src/shards.una
@@ -27,7 +27,7 @@
   at: Position
 
 --- One step of Horner's rule: the hash so far times the base, plus the next byte, on the ring.
-pub horner(hash: Position, byte: U8) -> Position = (hash * base + byte.to_i64()) mod ring
+pub horner(hash: Position, byte: U8) -> Position = hash * base + byte.to_i64()
 
 --- The position of a name: a polynomial hash of its bytes, then spread.
 pub position(name: Text) -> Position
```

`una check .` answers with [U5001](/docs/errors/U5001/): a hash of 25 and a byte of 249 give 25 × 31 + 249 = 1024, one past the ring.

```text include="refused/1/expected/rendered.txt"
[U5001] Error: refinement `result >= 0 and result < 1024` is refuted
    ╭─[ src/shards.una:30:52 ]
    │
 22 │ pub kind Position = I64 where it >= 0 and it < ring
    │                               ──────────┬──────────
    │                                         ╰──────────── where clause
    │
 30 │ pub horner(hash: Position, byte: U8) -> Position = hash * base + byte.to_i64()
    │                                                    ─────────────┬─────────────
    │                                                                 ╰─────────────── refinement `result >= 0 and result < 1024` is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `result >= 0 and result < 1024` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, result >= 0 and result < 1024) else fail <Variant>`
    │
    │ Note 1: obligation ob-28e7eba7c751 (refinement) is refuted: result >= 0 and result < 1024
    │
    │ Note 2: counterexample: byte = 249, hash = 25, result = 1024
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

A search that does not wrap is refused too. Here a key past every position goes to the highest position instead of round to the lowest:

```diff include="program..refused/2:src/shards.una"
--- a/src/shards.una
+++ b/src/shards.una
@@ -121,7 +121,7 @@
   ensures nodes.spots.get(index: result) >= key or (result == 0 and nodes.spots.get(index: nodes.spots.len - 1) < key)
 =
   const after = lower(nodes.spots, key: key, low: 0, high: nodes.spots.len)
-  if after == nodes.spots.len then 0 else after
+  if after == nodes.spots.len then nodes.spots.len - 1 else after
 
 --- The node that owns `key`: the node at the first position clockwise from it.
 pub owner(nodes: Ring, key: Position) -> Text = nodes.names.get(index: owning(nodes, key: key))
```

`una check .` answers with [U5001](/docs/errors/U5001/), twice, one for each `ensures` the change breaks. In the counterexample the key is 0, the ring has two positions, and the lookup gives index 1. For the second `ensures` to fail, the position at index 0 is at least the key; for the third, the position at index 1 is below it, so it is negative and the array is not sorted. Neither can happen on a real ring, but the verifier does not know that: the arrays hold plain `I64`, neither refined to `Position` nor known to be sorted, and the contracts must hold for every such array. The mistake they catch is real all the same: on a sorted ring, a key past every position would go to the highest node instead of round to the lowest.

```text include="refused/2/expected/rendered.txt"
[U5001] Error: postcondition of `owning` is refuted
     ╭─[ src/shards.una:124:36 ]
     │
 120 │   ensures result == 0 or nodes.spots.get(index: result - 1) < key
     │           ───────────────────────────┬───────────────────────────
     │                                      ╰───────────────────────────── ensures clause
     │
 124 │   if after == nodes.spots.len then nodes.spots.len - 1 else after
     │                                    ─────────┬─────────
     │                                             ╰─────────── postcondition of `owning` is refuted
     │
     │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `result == 0 or nodes.spots.get(index: result - 1) < key` holds
     │
     │ Help 2: repair 2: adjust the `ensures` clause
     │
     │ Note 1: obligation ob-b930837d3d4f (postcondition) is refuted: result == 0 or nodes.spots.get(index: result - 1) < key
     │
     │ Note 2: counterexample: key = 0, nodes = Layout#0, nodes.names = Array#0, nodes.names.len = 2, nodes.spots = Array#0, nodes.spots.len = 2, result = 1
     │
     │ Note 3: run `una explain U5001` for an explanation
─────╯
[U5001] Error: postcondition of `owning` is refuted
     ╭─[ src/shards.una:124:36 ]
     │
 121 │   ensures nodes.spots.get(index: result) >= key or (result == 0 and nodes.spots.get(index: nodes.spots.len - 1) < key)
     │           ──────────────────────────────────────────────────────┬─────────────────────────────────────────────────────
     │                                                                 ╰─────────────────────────────────────────────────────── ensures clause
     │
 124 │   if after == nodes.spots.len then nodes.spots.len - 1 else after
     │                                    ─────────┬─────────
     │                                             ╰─────────── postcondition of `owning` is refuted
     │
     │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `nodes.spots.get(index: result) >= key or (result == 0 and nodes.spots.get(index: nodes.spots.len - 1) < key)` holds
     │
     │ Help 2: repair 2: adjust the `ensures` clause
     │
     │ Note 1: obligation ob-736d732aa186 (postcondition) is refuted: nodes.spots.get(index: result) >= key or (result == 0 and nodes.spots.get(index: nodes.spots.len - 1) < key)
     │
     │ Note 2: counterexample: key = 0, nodes = Layout#0, nodes.names = Array#0, nodes.names.len = 2, nodes.spots = Array#0, nodes.spots.len = 2, result = 1
     │
     │ Note 3: run `una explain U5001` for an explanation
─────╯
```

## What it replaces elsewhere

Elsewhere a consistent hash ring is often a sorted map from positions to nodes in a library, with a lookup of the first key at or above the hash and a fallback to the first entry. The wrap is that fallback, a line of its own, and nothing states the rule of a collision beyond the documentation.

In Una the ring is a sorted map copied into arrays, and the search over them carries contracts the verifier proves on every path, the wrap among them. The keys a join moves are found by comparing owners before and after, and only those cross the network.

## Limits

- The verifier proves the bounds of the search, not that the array is sorted: that the index found is the first position at or after the key, and that on a wrap every position is below it, follows from the order in which a map lists its keys, and the tests. Contracts cannot yet state that every item of an array is below the next.
- A join rebuilds the two arrays, in O(n) for n positions, and a lookup is then O(log n). A ring that changes often would keep the positions in a balanced tree with a successor query instead; `Set.between` lists every position in a range, in O(log n + k) for the k it lists, so it is not that query.
- Four virtual nodes per node are few, and the shares here are a lucky case. They run from 324 to 355 positions, where 341 is even, but that depends on the names and on `stride`. Increment 1 is the simplest odd one, and for these three names it happens to spread unusually well: of the 512 odd increments, it ranks among the best few, and the median one leaves a spread of about 240 positions; increment 7 gives 169 to 500. Over random sets of three names at increment 1, the median spread is about 265 positions with four virtual nodes, against about 490 with one. Production rings often use hundreds per node. Each is one more position in the map, and the same lookup.
- A node's four positions are distinct, but another node may hold one of them already. The first node keeps it, so a node can end with fewer than four positions on the ring, and a smaller share.
- A polynomial hash with a multiplier is fast and spreads short names, but it is not a strong hash: an adversary can choose keys that pile on one node. A ring that faces untrusted keys uses a keyed hash.
- It does not prove that the shop's servers agree on the nodes, or that a moved cart arrives.
- A node that leaves is the same rule read backwards: each of its positions' keys goes to the next position clockwise. The program does not show it.
