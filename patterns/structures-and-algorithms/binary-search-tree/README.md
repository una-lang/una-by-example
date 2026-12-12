---
pattern: 1
title: Binary search tree
summary: A collection of keys must stay in order while keys are added, and answer "is this key here?" without reading all of it.
editions: ["0.5"]
codes: [U5001]
---

# Binary search tree

A recursive kind for a tree you write yourself, left unbalanced to show why the ordered `Set` exists, and the `Set` whose membership the verifier knows.

## The problem

A shop keeps the prices on its shelf in order, adds new ones as stock arrives, and asks many times a day whether a price is on the shelf, or which prices lie in a range. A sorted list answers fast but is slow to add to. A binary search tree keeps each key with smaller keys to its left and larger keys to its right, so an insert and a lookup each walk one path from the top.

## How it works

A binary search tree keeps each key in a node, with the smaller keys in the subtree to its left and the larger keys in the subtree to its right. An insert and a lookup each walk one path from the top, comparing at each node, and reading the tree from left to right gives the keys in order. Reach for it when keys arrive one by one and must stay in order, for lookups and for ranges. A plain tree has no balance: keys that arrive in order make one long path, so a balanced ordered set from a library, such as the `Set` of `std.collections`, is the usual choice. A list that is sorted once and never changes needs no tree ([Binary search](/patterns/structures-and-algorithms/binary-search/)).

The costs, for n keys. In the tree written here, `insert` and `holds` take O(h) time for a tree of height h, and `insert` builds h new nodes, O(h) space, since a tree is a value and the old one stays as it was. h is about log2 n when the keys arrive in a random order, and n when they arrive in order. `keys` lists all n keys in O(n) time. The `Set` of `std.collections` keeps itself balanced: `with` and `has` take O(log n) comparisons on every input, and `between` O(log n + k) for the k keys it lists.

The tree that `main` builds from its seven prices, with the empty subtrees, `Leaf`, left out, and the path that `holds` walks to find 399:

```mermaid
flowchart TD
    accTitle: The tree built from 400, 120, 875, 250, 1200, 399 and 250 again. The lookup of 399 goes left from 400, right from 120 and right from 250. The second 250 meets an equal key and leaves the tree as it was
    N400["400, added 1st"] -->|"left, 399 is less than 400"| N120["120, added 2nd"]
    N400 -->|right| N875["875, added 3rd"]
    N120 -->|"right, 399 is more than 120"| N250["250, added 4th"]
    N875 -->|right| N1200["1200, added 5th"]
    N250 -->|"right, 399 is more than 250"| N399["399, added 6th, equal, so holds gives true"]
    D["250 again, added 7th"] -.->|"walks 400 and 120, meets an equal key, tree unchanged"| N250
```

The tree is a value: `insert` returns a new tree instead of changing a node in place, and no step rebalances it.

## Una's form

A tree you write yourself is a sum kind that contains itself, and its operations are recursive functions with `when`:

:::steps
```una include="program/src/shelf.una#Tree..insert"
--- A binary search tree of prices: smaller keys to the left, larger to the right.
pub kind Tree = Leaf | Node(left: Tree, key: Int, right: Tree)

--- `tree` with `key` in it. A key already there is not added twice.
pub insert(tree: Tree, key: Int) -> Tree
=
  when tree
    is Leaf -> Node(left: Leaf, key, right: Leaf)
    is Node(left, key: here, right) ->
      if key < here
        Node(left: insert(left, key), key: here, right)
      else if key > here
        Node(left, key: here, right: insert(right, key))
      else
        tree
```

1. **`is Node(left, …`.** The arm takes a `Node` apart and binds its fields. `left` alone is short for `left: left`, the field `left` under its own name. `right` is the same.
2. **`key: here`.** The field `key` is bound under a new name, `here`. It cannot keep its own: `insert` already has a parameter `key`, the key being added, and a name an arm binds is new, so binding `key` again fails the check with U1002 ([a bound name is new](/learn/choices/when-in-full/#a-bound-name-is-new)).
3. **`key < here`.** So the two keys have two names: `key` is the new key, and `here` is the node's.
4. **`Node(left: insert(left, key), key: here, right)`.** The new node. `key: here` puts the node's own key back in its field `key`, `insert(left, key)` adds the new key to the left subtree, and `right` is short for `right: right`, the subtree as it was: a constructor of two or more fields labels every field, so a bare name there is short for the field of that name ([Building a value](/learn/kinds/records/#building-a-value)). The branch after it does the same on the right.
:::

That part is the same as everywhere else, and the verifier has little to say about it: a contract can name a list's length or a set's membership, but no property of a kind you declare that needs a recursion to state, such as "every key on the left is smaller".

What is Una's own is the other half. `std.collections` has `Set`, an ordered set whose items stay sorted and whose `has` and `len` are part of the language of contracts. A function that adds to it can promise what the addition does, and the verifier proves it:

```una include="program/src/shelf.una#stock"
--- `prices` with `price` in it, in the ordered set of `std.collections`.
pub stock(prices: Set[Int], price: Int) -> Set[Int]
  ensures result.has(item: price)
  ensures prices.has(item: price) implies result.len == prices.len
  ensures not prices.has(item: price) implies result.len == prices.len + 1
=
  prices.with(item: price)
```

[Kinds](/learn/kinds/) teaches sum kinds and `when`, [collections](/learn/collections/the-collections-module/#s10-6) teaches `std.collections`, and [contracts](/learn/contracts/) teaches the clauses.

## The program

```una title="program/src/shelf.una" verified="check, run, test" include="program/src/shelf.una"
module shelf

import std.collections (Set, empty_set)

--- A binary search tree of prices: smaller keys to the left, larger to the right.
pub kind Tree = Leaf | Node(left: Tree, key: Int, right: Tree)

--- `tree` with `key` in it. A key already there is not added twice.
pub insert(tree: Tree, key: Int) -> Tree
=
  when tree
    is Leaf -> Node(left: Leaf, key, right: Leaf)
    is Node(left, key: here, right) ->
      if key < here
        Node(left: insert(left, key), key: here, right)
      else if key > here
        Node(left, key: here, right: insert(right, key))
      else
        tree

--- Whether `tree` holds `key`, looking down one path only.
pub holds(tree: Tree, key: Int) -> Bool
=
  when tree
    is Leaf -> false
    is Node(left, key: here, right) ->
      if key < here
        holds(left, key)
      else if key > here
        holds(right, key)
      else
        true

--- The keys of `tree`, smallest first, added after `acc`.
pub keys(tree: Tree, acc: List[Int]) -> List[Int]
  ensures result.len >= acc.len
=
  when tree
    is Leaf -> acc
    is Node(left, key: here, right) ->
      const before = keys(left, acc)
      keys(right, acc: before.append(item: here))

--- `prices` with `price` in it, in the ordered set of `std.collections`.
pub stock(prices: Set[Int], price: Int) -> Set[Int]
  ensures result.has(item: price)
  ensures prices.has(item: price) implies result.len == prices.len
  ensures not prices.has(item: price) implies result.len == prices.len + 1
=
  prices.with(item: price)

pub main() -> Unit
  uses @console: Console[print]
=
  var tree = Leaf
  for price in [400, 120, 875, 250, 1200, 399, 250]
    tree = insert(tree, key: price)
  const listed = keys(tree, acc: [])
  @console.print("tree: {listed}")
  @console.print("tree holds 399: {holds(tree, key: 399)}")
  var shelf: Set[Int] = empty_set()
  for price in [400, 120, 875, 250, 1200, 399, 250]
    shelf = stock(shelf, price)
  @console.print("set: {shelf}")
  @console.print("from 200 to 500: {shelf.between(low: 200, high: 500)}")

test "a key added is found"
  do holds(insert(insert(Leaf, key: 5), key: 3), key: 3)
  expect result

test "a key never added is not found"
  do holds(insert(insert(Leaf, key: 5), key: 3), key: 4)
  expect not result

test "the keys come out smallest first, each once"
  do keys(insert(insert(insert(Leaf, key: 5), key: 3), key: 5), acc: [])
  expect result == [3, 5]

test "the tree and the set list the same keys"
  do keys(insert(insert(Leaf, key: 9), key: 1), acc: [])
  expect result == stock(stock(empty_set(), price: 9), price: 1).items()
```

`una run .` adds the same seven prices to the tree and to the set, and prints both:

```text include="program/expected/output.txt"
tree: [120, 250, 399, 400, 875, 1200]
tree holds 399: true
set: {120, 250, 399, 400, 875, 1200}
from 200 to 500: [250, 399, 400]
```

Three things to read in it:

- `insert` gives a new tree and leaves the old one as it was. `main` keeps the latest tree in a `var`.
- The price 250 is added twice, and listed once, by both. In the tree, the last arm of `insert` keeps the tree as it was. In the set, the contract of `with` says so, and `stock` promises it.
- `between(low:, high:)` lists a range of the set without reading the rest. The tree you write would need a function of its own for it.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test shelf "a key added is found" ... ok
test shelf "a key never added is not found" ... ok
test shelf "the keys come out smallest first, each once" ... ok
test shelf "the tree and the set list the same keys" ... ok

4 tests: 4 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| After `stock`, the set holds the price | proven | The first `ensures` of `stock`, from the contract of `with`. |
| `stock` grows the set by one exactly when the price is new | proven | The two other `ensures` of `stock`. |
| `keys` gives at least as many keys as it started with | proven | The `ensures` of `keys`, at both recursive calls. |
| The tree keeps smaller keys to the left and larger to the right | by construction | `insert` sends each key down by `<` and `>`. No contract states it. |
| A key added to the tree is found, and the keys come out in order, each once | tested | Four tests, one against the set. |
| The tree's operations take O(h) time, h its height, and the set's O(log n) | by construction | Each call of `insert` and `holds` goes one level down; the set's costs are those the standard library states. No test measures time. |
| The recursions end | not checked | Each call goes one level down a finite tree, but the verifier does not check that a recursion ends. |

Promise that every addition grows the set by one, forgetting that a price can already be there, and the package is refused:

```diff include="program..refused/1:src/shelf.una"
--- a/src/shelf.una
+++ b/src/shelf.una
@@ -44,8 +44,7 @@
 --- `prices` with `price` in it, in the ordered set of `std.collections`.
 pub stock(prices: Set[Int], price: Int) -> Set[Int]
   ensures result.has(item: price)
-  ensures prices.has(item: price) implies result.len == prices.len
-  ensures not prices.has(item: price) implies result.len == prices.len + 1
+  ensures result.len == prices.len + 1
 =
   prices.with(item: price)
 
```

`una check .` answers with [U5001](/docs/errors/U5001/), and a counterexample in which the set already holds the price: one item before, one item after.

```text include="refused/1/expected/rendered.txt"
[U5001] Error: postcondition of `stock` is refuted
    ╭─[ src/shelf.una:49:3 ]
    │
 47 │   ensures result.len == prices.len + 1
    │           ──────────────┬─────────────
    │                         ╰─────────────── ensures clause
    │
 49 │   prices.with(item: price)
    │   ────────────┬───────────
    │               ╰───────────── postcondition of `stock` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `result.len == prices.len + 1` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-c415d3a0e5a7 (postcondition) is refuted: result.len == prices.len + 1
    │
    │ Note 2: counterexample: price = 3, prices = Set#1, prices.len = 1, result = Set#0, result.len = 1
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

In most languages a binary search tree is a class with two child pointers, or an ordered map from the library. Its invariant, smaller keys to the left, is a comment and a test. In Una a hand-written tree is a value of a recursive kind with no pointers, so no part of it can be changed behind another holder's back, and the ordered collection of the standard library brings contracts that a function built on it can state and have proven.

## Limits

- The tree above is not balanced. Prices added in order make a path, and each lookup then reads every key. `Set` keeps its lookups at O(log n), as its specification states.
- The order of the hand-written tree is not proven. Stating it needs a recursive predicate, and a predicate the verifier can read may not call itself.
- `has` and `len` of a set are in the language of contracts; `first`, `last`, `between` and `items` are not. A contract cannot say that `between` lists the items in a range.
- A `Set` of `Int` items is shown here. A set of records needs a type with an order.
