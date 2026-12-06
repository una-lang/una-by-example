---
pattern: 1
title: Consistent hashing
summary: Keys are spread over a set of cache nodes, and a node that joins should take over a few keys, not reshuffle them all.
editions: ["0.5"]
codes: [U5001]
---

# Consistent hashing

Keys and nodes placed on a ring of positions by one hash, each key owned by the first node clockwise from it, and a proof that a node that joins takes a key only when it comes first.

## The problem

A shop keeps its shopping carts in a cache spread over three nodes. Each cart lives on one node, and every server of the shop must find that node from the cart's key alone, without asking anyone. The plain way is the key's hash modulo the number of nodes. On a busy evening the shop adds a fourth node, and the modulus changes from 3 to 4: most carts now map to another node, and every one of them is a miss until it is copied over. The shop wants a fourth node to take over only its share of the carts, and leave every other cart where it is.

## How it works

Consistent hashing places both the nodes and the keys on a ring of positions with one hash function, and gives each key to the first node met going clockwise from it. Any client that knows the nodes finds a key's owner by itself, with no directory to ask. When a node joins, it takes only the keys between it and the node before it; when one leaves, only its own keys move, to the next node. Plain hashing modulo the number of nodes moves most keys on every change. Reach for it when the set of nodes changes while the keys should stay put, as in a cache cluster or a sharded store. When the set of nodes is fixed, the modulo is simpler, and a central directory that records where each key lives can balance the load more evenly than any hash.

What the join of this entry does with each cart key when cache-d joins the three nodes:

```mermaid
flowchart TD
    accTitle: For each cart key, the join hashes the key to a position, finds its owner on the ring before and after cache-d joins, and moves the key only when the owner changed
    K["A cart key, such as cart:1015"] --> P["Its position: a Horner hash of its bytes, times 633, mod 1024"]
    P --> B["Owner before: walk clockwise from the position to the first of cache-a, cache-b and cache-c, past 1023 back to 0"]
    P --> A["Owner after: the same walk on the ring with cache-d added at 145"]
    B --> Q{"Same owner?"}
    A --> Q
    Q -->|"yes, also when cache-d sits at the old owner's position"| S["The key stays on its node"]
    Q -->|"no, cache-d is reached strictly first"| M["Move the key from its old owner to cache-d, and count it"]
```

Each node sits at one position, and the owner is found by trying every node; real rings give each node many positions, its virtual nodes, and find the owner by a binary search over the sorted positions.

## Una's form

The ring has 1024 positions, and its size is a module constant that the types use ([Kinds](/learn/kinds/), [Contracts](/learn/contracts/)). A position has a refinement type, so every place that computes one must prove it lands on the ring. The hash is a recurrence over the bytes of a name, Horner's rule for a polynomial. Its step is a function of its own, with the remainder taken at each step, and a loop runs it over the bytes ([Loops](/learn/loops/)):

```una include="program/src/shards.una#horner..position"
--- One step of Horner's rule: the hash so far times the base, plus the next byte, on the ring.
pub horner(hash: Position, byte: U8) -> Position = (hash * base + byte.to_int()) mod ring

--- The position of a name: a polynomial hash of its bytes, then spread.
pub position(name: Text) -> Position
=
  var hash: Position = 0
  for byte in name.bytes()
    hash = horner(hash, byte: byte)
  (hash * spread) mod ring
```

A node is reached by walking clockwise from the key: first the positions from the key up to 1023, in order, then the positions from 0 up to the key. A `reflect` predicate states that order in linear comparisons the verifier reads, and the contracts of `nearer` say what choosing between two nodes means:

```una include="program/src/shards.una#sooner..nearer"
--- Whether a walk clockwise from `key` reaches `at` strictly before `other`: positions from
--- `key` up come first, in order, then the positions below `key`, past the top back to 0.
pub predicate reflect sooner(key: Int, at: Int,
  other: Int
) -> Bool = (at >= key and (other < key or at < other)) or (at < key and other < key and at < other)

--- Of two nodes, the one a walk clockwise from `key` reaches first. On a tie, `first`.
pub nearer(first: Node, second: Node, key: Position) -> Node
  ensures not sooner(key, at: first.at, other: result.at)
  ensures not sooner(key, at: second.at, other: result.at)
  ensures result == first or (result == second and sooner(key, at: second.at, other: first.at))
=
  if sooner(key, at: second.at, other: first.at) then second else first
```

The owner of a key is a fold of `nearer` over the ring's nodes ([Collections](/learn/collections/)). Its last step, on a ring with one node more, is `nearer(old owner, newcomer)`. So the third `ensures` is the rule of a join: a key leaves its owner only for the node that joined, and only when the walk from the key reaches the newcomer strictly first. A tie keeps the old owner.

What makes the form Una's own is that wrapping around the ring is not a branch someone may forget: it is part of the predicate the contracts are written in, and the verifier holds every choice of a node to it. Moving a key is a capability, so the one function that touches the network says so in its header ([Capabilities](/learn/capabilities/)).

## The program

```una title="program/src/shards.una" verified="check, run, test" include="program/src/shards.una"
module shards

--- The number of positions on the ring, 0 to 1023.
pub const ring: Int = 1024

--- The base of the polynomial hash of a name.
pub const base: Int = 31

--- An odd multiplier near 1024 times the golden ratio's fraction. Multiplying by it spreads
--- names that differ only in their last letter, which the polynomial hash leaves side by side.
pub const spread: Int = 633

--- A position on the ring.
pub kind Position = Int where it >= 0 and it < ring

--- A cache node, and the position it sits at.
pub kind Node
  name: Text
  at: Position

--- A ring of at least one node, in no particular order.
pub kind Ring
  first: Node
  rest: List[Node]

--- One step of Horner's rule: the hash so far times the base, plus the next byte, on the ring.
pub horner(hash: Position, byte: U8) -> Position = (hash * base + byte.to_int()) mod ring

--- The position of a name: a polynomial hash of its bytes, then spread.
pub position(name: Text) -> Position
=
  var hash: Position = 0
  for byte in name.bytes()
    hash = horner(hash, byte: byte)
  (hash * spread) mod ring

--- A node at the position of its name.
pub node(name: Text) -> Node = Node(name: name, at: position(name))

--- Whether a walk clockwise from `key` reaches `at` strictly before `other`: positions from
--- `key` up come first, in order, then the positions below `key`, past the top back to 0.
pub predicate reflect sooner(key: Int, at: Int,
  other: Int
) -> Bool = (at >= key and (other < key or at < other)) or (at < key and other < key and at < other)

--- Of two nodes, the one a walk clockwise from `key` reaches first. On a tie, `first`.
pub nearer(first: Node, second: Node, key: Position) -> Node
  ensures not sooner(key, at: first.at, other: result.at)
  ensures not sooner(key, at: second.at, other: result.at)
  ensures result == first or (result == second and sooner(key, at: second.at, other: first.at))
=
  if sooner(key, at: second.at, other: first.at) then second else first

--- The node that owns `key`: the first one clockwise from it, past the top back to 0.
pub owner(nodes: Ring, key: Position) -> Node = nodes.rest.fold(initial: nodes.first,
  step: fn(best, next) -> nearer(best, second: next, key: key)
)

--- The ring with one node more.
pub grown(nodes: Ring, joined: Node) -> Ring = Ring(first: nodes.first,
  rest: nodes.rest.append(item: joined)
)

--- The cache nodes, which hold the keys. Moving a key copies it over the network.
pub capability Cluster
  op move(key: Text, source: Text, target: Text) -> Unit

--- Moves to `joined` the keys it takes over when it joins `nodes`, and gives how many moved.
pub join(nodes: Ring, joined: Node, keys: List[Text]) -> Int
  uses @cluster: Cluster[move]
=
  const after = grown(nodes, joined: joined)
  var moved = 0
  for key in keys
    const was = owner(nodes, key: position(key))
    const now = owner(after, key: position(key))
    if now.name != was.name
      @cluster.move(key, source: was.name, target: now.name)
      moved = moved + 1
  moved

--- Three cache nodes.
pub cluster() -> Ring = Ring(first: node("cache-a"), rest: [node("cache-b"), node("cache-c")])

--- The keys of eight shopping carts.
pub carts() -> List[Text] = ["cart:1013", "cart:1014", "cart:1015", "cart:1016", "cart:1017",
  "cart:1018", "cart:1019", "cart:1020"
]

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
  for name in ["cache-a", "cache-b", "cache-c"]
    @console.print("{name} at {position(name)}")
  for key in carts()
    @console.print("{key} at {position(key)} on {owner(nodes, key: position(key)).name}")
  const newcomer = node("cache-d")
  @console.print("{newcomer.name} joins at {newcomer.at}")
  const moved = join(nodes, joined: newcomer, keys: carts()) with @cluster = printing()
  @console.print("{moved} of {carts().len} keys moved")

test "a join moves only the keys between the newcomer and the node before it"
  given @cluster = quiet()
  do join(cluster(), joined: node("cache-d"), keys: carts())
  expect result == 3

test "a node that joins where another sits takes nothing"
  given @cluster = quiet()
  do join(cluster(), joined: Node(name: "twin", at: position("cache-a")), keys: carts())
  expect result == 0

test "a key at a node's own position is that node's"
  do owner(Ring(first: Node(name: "low", at: 10), rest: [Node(name: "high", at: 20)]), key: 20)
  expect result.name == "high"

test "a key past the last node goes round to the first"
  do owner(Ring(first: Node(name: "low", at: 10), rest: [Node(name: "high", at: 20)]), key: 21)
  expect result.name == "low"
```

`una run .` prints:

```text include="program/expected/output.txt"
cache-a at 294
cache-b at 927
cache-c at 536
cart:1013 at 835 on cache-b
cart:1014 at 444 on cache-c
cart:1015 at 53 on cache-a
cart:1016 at 686 on cache-b
cart:1017 at 295 on cache-c
cart:1018 at 928 on cache-a
cart:1019 at 537 on cache-b
cart:1020 at 127 on cache-a
cache-d joins at 145
move cart:1015 from cache-a to cache-d
move cart:1018 from cache-a to cache-d
move cart:1020 from cache-a to cache-d
3 of 8 keys moved
```

Three things to read in it:

- The nodes sit at 294 (cache-a), 536 (cache-c) and 927 (cache-b). Each cart goes to the first node at or after its own position. Cart 1018, at 928, is one place past cache-b and so past every node: its walk goes round to cache-a at 294. Cart 1017, at 295, is one place past cache-a, so it belongs to cache-c.
- Cache-d joins at 145. The node before it is cache-b at 927, so it takes the arc from 928, round past 0, to 145: carts 1018 (928), 1015 (53) and 1020 (127). All three were cache-a's. The other five carts stay where they were.
- A name that ends in another letter lands far away: cache-a, cache-b and cache-c differ in one byte, and the final multiplication by 633 spreads them over the ring.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test shards "a join moves only the keys between the newcomer and the node before it" ... ok
test shards "a node that joins where another sits takes nothing" ... ok
test shards "a key at a node's own position is that node's" ... ok
test shards "a key past the last node goes round to the first" ... ok

4 tests: 4 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| Every position, of a key or of a node, is from 0 to 1023 | proven | The refinement of `Position`, an obligation at the result of `horner` and of `position`. |
| Of two nodes, `nearer` gives one that no walk from the key reaches later than the other | proven | The first two `ensures` of `nearer`. |
| Between an owner and a newcomer, the key goes to the newcomer only when the newcomer comes strictly first, and stays otherwise | proven | The third `ensures` of `nearer`. |
| The owner of a key is the first node clockwise from it, wrapping past 1023 | by construction | `owner` folds `nearer` over every node; the contracts hold at each step, and no tool states them of the whole list. |
| On a ring with one node more, a key's owner is the nearer of its old owner and the newcomer | by construction | The fold of `owner` ends with the node appended by `grown`. |
| A join moves 3 of the 8 carts, those between cache-b and cache-d; a node that joins at an existing node's position takes nothing | tested | Two tests, for the rings they name, and the output, which the check compares byte for byte. |
| A key at a node's own position is that node's, and a key past the last node wraps to the first | tested | Two tests, at those boundaries. |
| Every server computes the same ring | assumed | A fact about deployment: each server must know the same nodes. |
| A move copies the cart to the new node before readers look there | assumed | A fact about the real cluster, played here by a handler. |

A hash without its remainder leaves the ring. Here the step of Horner's rule loses its `mod`:

```diff include="program..refused/1:src/shards.una"
--- a/src/shards.una
+++ b/src/shards.una
@@ -24,7 +24,7 @@
   rest: List[Node]
 
 --- One step of Horner's rule: the hash so far times the base, plus the next byte, on the ring.
-pub horner(hash: Position, byte: U8) -> Position = (hash * base + byte.to_int()) mod ring
+pub horner(hash: Position, byte: U8) -> Position = hash * base + byte.to_int()
 
 --- The position of a name: a polynomial hash of its bytes, then spread.
 pub position(name: Text) -> Position
```

`una check .` answers with [U5001](/docs/errors/U5001/): a hash of 25 and a byte of 249 give 25 × 31 + 249 = 1024, one past the ring.

```text include="refused/1/expected/rendered.txt"
[U5001] Error: refinement `result >= 0 and result < 1024` is refuted
    ╭─[ src/shards.una:27:52 ]
    │
 14 │ pub kind Position = Int where it >= 0 and it < ring
    │                               ──────────┬──────────
    │                                         ╰──────────── where clause
    │
 27 │ pub horner(hash: Position, byte: U8) -> Position = hash * base + byte.to_int()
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

A walk that does not wrap is refused too. Here `nearer` compares plain differences, so a node past the key loses to one below it:

```diff include="program..refused/2:src/shards.una"
--- a/src/shards.una
+++ b/src/shards.una
@@ -49,7 +49,7 @@
   ensures not sooner(key, at: second.at, other: result.at)
   ensures result == first or (result == second and sooner(key, at: second.at, other: first.at))
 =
-  if sooner(key, at: second.at, other: first.at) then second else first
+  if second.at - key < first.at - key then second else first
 
 --- The node that owns `key`: the first one clockwise from it, past the top back to 0.
 pub owner(nodes: Ring, key: Position) -> Node = nodes.rest.fold(initial: nodes.first,
```

`una check .` answers with [U5001](/docs/errors/U5001/), three times. In the first counterexample the key is at 1, the first node sits on it, and the second node, at 0, is chosen: a walk reaches it only after going all the way round.

```text include="refused/2/expected/rendered.txt"
[U5001] Error: postcondition of `nearer` is refuted
    ╭─[ src/shards.una:52:44 ]
    │
 48 │   ensures not sooner(key, at: first.at, other: result.at)
    │           ───────────────────────┬───────────────────────
    │                                  ╰───────────────────────── ensures clause
    │
 52 │   if second.at - key < first.at - key then second else first
    │                                            ───┬──
    │                                               ╰──── postcondition of `nearer` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `not sooner(key, at: first.at, other: result.at)` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-53912f710e9e (postcondition) is refuted: not sooner(key, at: first.at, other: result.at)
    │
    │ Note 2: counterexample: first = Node#0, first.at = 1, key = 1, result = Node#1, result.at = 0, second = Node#1, second.at = 0
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
[U5001] Error: postcondition of `nearer` is refuted
    ╭─[ src/shards.una:52:44 ]
    │
 50 │   ensures result == first or (result == second and sooner(key, at: second.at, other: first.at))
    │           ──────────────────────────────────────────┬──────────────────────────────────────────
    │                                                     ╰──────────────────────────────────────────── ensures clause
    │
 52 │   if second.at - key < first.at - key then second else first
    │                                            ───┬──
    │                                               ╰──── postcondition of `nearer` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `result == first or (result == second and sooner(key, at: second.at, other: first.at))` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-4bdf69c5d85a (postcondition) is refuted: result == first or (result == second and sooner(key, at: second.at, other: first.at))
    │
    │ Note 2: counterexample: first = Node#0, first.at = 1, key = 1, result = Node#1, second = Node#1, second.at = 0
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
[U5001] Error: postcondition of `nearer` is refuted
    ╭─[ src/shards.una:52:56 ]
    │
 49 │   ensures not sooner(key, at: second.at, other: result.at)
    │           ────────────────────────┬───────────────────────
    │                                   ╰───────────────────────── ensures clause
    │
 52 │   if second.at - key < first.at - key then second else first
    │                                                        ──┬──
    │                                                          ╰──── postcondition of `nearer` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `not sooner(key, at: second.at, other: result.at)` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-a75a46317579 (postcondition) is refuted: not sooner(key, at: second.at, other: result.at)
    │
    │ Note 2: counterexample: first = Node#0, first.at = 0, key = 1, result = Node#0, result.at = 0, second = Node#1, second.at = 1
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

Elsewhere a consistent hash ring is often a sorted map from positions to nodes in a library, with a lookup of the first key at or above the hash and a fallback to the first entry. The wrap is that fallback, a line of its own, and nothing states the rule of a join beyond the documentation.

In Una the walk around the ring is one predicate, and the choice between two nodes carries contracts over it that the verifier proves on every path. The keys a join moves are found by comparing owners before and after, and only those cross the network.

## Limits

- The lookup walks every node, in O(n) per key. A production ring keeps the nodes sorted and finds the owner by binary search, in O(log n); the verifier cannot know that a list is sorted, so that form would move the wrap rule from proven to tested.
- With one position per node, the arcs are uneven: here cache-a owns 391 positions and cache-c 242. Real rings place each node at many positions, its virtual nodes, to even out the load. That is a list of positions per node, the same lookup.
- A polynomial hash with a multiplier is fast and spreads short names well, but it is not a strong hash: an adversary can choose keys that pile on one node. A ring that faces untrusted keys uses a keyed hash.
- The verifier proves each step of the fold, not the fold as a whole: the claim about the whole ring is by construction. It does not prove that the shop's servers agree on the nodes, or that a moved cart arrives.
- A node that leaves is the same rule read backwards: its keys go to the next node clockwise. The program does not show it.
