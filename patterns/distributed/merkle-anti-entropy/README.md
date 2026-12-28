---
pattern: 1
title: Anti-entropy with a Merkle tree
summary: Two replicas of a catalogue drifted apart while one was offline, and they should exchange only the parts that differ, not the whole catalogue.
editions: ["0.5"]
codes: [U5001]
---

# Anti-entropy with a Merkle tree

Two replicas hash their catalogues into the same tree of buckets, compare the trees from the root down, and exchange only the buckets whose hashes differ, with every node index proven inside the tree and every step down proven to follow a difference.

## The problem

A chain of shops keeps its product catalogue, the SKUs and their prices, at the head office, and each shop keeps a replica of it for its tills. One shop's link was down for a day. While it was offline the office raised three prices, added a product and dropped another. When the link comes back, the shop must catch up. Sending the whole catalogue over is simple, and it costs as much as the catalogue is long, even when five products changed. Comparing product by product costs the same, since each side must still send every product's hash. The shop wants the cost of catching up to follow the number of changes, not the size of the catalogue.

## How it works

Both replicas split their products into the same fixed number of buckets, by a hash of the SKU, so that a product lands in the same bucket on both sides. Each replica hashes each bucket, and then builds a binary tree over the bucket hashes: each inner node is a hash of its two children, up to one root. That tree is a Merkle tree, and the exchange that uses it to repair replicas is called anti-entropy.

Two replicas whose roots are equal hold the same catalogue, unless two different contents of some node give the same hash. When the roots differ, the replicas compare the two children of the root, then go below only the children that differ, one level at a time, down to the buckets. A bucket that differs is sent over whole. For d buckets that differ among n, the descent compares at most 1 + 2d log2(n) node hashes, instead of n leaf hashes, and moves d buckets instead of n.

Reach for it when two copies of a large, slowly changing data set must be brought back in line now and then: replicas of a key-value store after a partition, a backup against its source, two caches of a catalogue. When the copies differ in most of their buckets, sending every leaf hash, or the whole data set, is cheaper than the descent. When every change can be logged and replayed in order, replaying the log is cheaper still, and the tree is the repair for when the log is lost or too long.

This is the descent the program runs: the store's tree against the office's, sixteen buckets, nodes numbered in heap order from the root.

```mermaid
flowchart TD
    accTitle: The descent compares the root, then the children of every node whose hashes differ. It compares 21 of the 31 nodes and finds buckets 3, 4, 6 and 10
    N0["node 0, the root: differs"] --> N1["node 1: differs"]
    N0 --> N2["node 2: differs"]
    N1 --> N3["node 3: differs"]
    N1 --> N4["node 4: differs"]
    N2 --> N5["node 5: differs"]
    N2 --> N6["node 6: equal, stop"]
    N3 --> N7["node 7: equal, stop"]
    N3 --> N8["node 8: differs"]
    N4 --> N9["node 9: differs"]
    N4 --> N10["node 10: differs"]
    N5 --> N11["node 11: equal, stop"]
    N5 --> N12["node 12: differs"]
    N8 --> N17["leaf 17, bucket 2: equal"]
    N8 --> N18["leaf 18, bucket 3: differs, pull it"]
    N9 --> N19["leaf 19, bucket 4: differs, pull it"]
    N9 --> N20["leaf 20, bucket 5: equal"]
    N10 --> N21["leaf 21, bucket 6: differs, pull it"]
    N10 --> N22["leaf 22, bucket 7: equal"]
    N12 --> N25["leaf 25, bucket 10: differs, pull it"]
    N12 --> N26["leaf 26, bucket 11: equal"]
```

## Una's form

The tree is one list of hashes in heap order: the root at 0, and the children of node `i` at `2i + 1` and `2i + 2`. Its length is part of its type, and so is the range of a node's index ([Kinds](/learn/kinds/)):

```una include="program/src/catalogue.una#Digest..Wanted"
--- A hash: 64 bits.
pub kind Digest = U64

--- The place of a node in the tree. The root is 0, and the children of node `i` are `2i + 1`
--- and `2i + 2`.
pub kind NodeIndex = Int where it >= 0 and it < size

--- The number of a bucket. Bucket `b` is the leaf at node `leaves - 1 + b`.
pub kind Bucket = Int where it >= 0 and it < leaves

--- The hashes of a replica's tree, in heap order, every node present.
pub kind Tree = List[Digest] where it.len == size

--- A set of buckets, one bit each.
pub kind Wanted = BitSet where it.size == leaves
```

A read of the tree goes through one function. `at` never fails: an index outside the list gives `None`. So that a wrong index cannot hide in that arm, the arm calls `outside`, whose `requires false` no call can meet, and the verifier must prove the arm unreachable ([Contracts](/learn/contracts/)):

```una include="program/src/catalogue.una#part..outside"
--- The hash at node `node` of the tree.
pub part(tree: Tree, node: NodeIndex) -> Digest
=
  when tree.at(index: node)
    is Some(found) -> found
    is None -> outside(node)

--- A read outside the tree. `requires false` makes every call an obligation that must be
--- unreachable, so the verifier proves that no read of `part` lands outside the list.
outside(node: Int) -> Digest
  requires false
=
  0
```

The other replica is a capability, `Peer`, with two operations: the hash at one node of its tree, and the products of one bucket ([Capabilities](/learn/capabilities/)). Their parameters are a `NodeIndex` and a `Bucket`, so every call must prove its index inside the peer's tree. The function that compares the trees says in its header that it asks the peer for hashes, and nothing else:

```una include="program/src/catalogue.una#Peer"
--- The other replica, reached over the network: the hash at one node of its tree, and the
--- products of one bucket.
pub capability Peer
  op hash_at(node: NodeIndex) -> Digest
  op bucket(index: Bucket) -> List[Product]
```

The descent keeps one list of nodes per level, and a set of the buckets it wants, one bit per bucket ([Collections](/learn/collections/)). It goes below a node, or wants a bucket, only through two helpers whose `requires` holds the two hashes it compared, so a step down that does not follow a difference is refused:

```una include="program/src/catalogue.una#expand..differing"
--- Go below `node`, whose two hashes differ: its children join the next level.
expand(edit next: List[NodeIndex], node: NodeIndex, mine: Digest, theirs: Digest) -> Unit
  requires mine != theirs and node < leaves - 1
  ensures next.len == old(next).len + 2
=
  const left: NodeIndex = 2 * node + 1
  const right: NodeIndex = 2 * node + 2
  next = next.append(item: left)
  next = next.append(item: right)

--- Want the bucket of leaf `node`, whose two hashes differ.
mark(edit wanted: Wanted, node: NodeIndex, mine: Digest, theirs: Digest) -> Unit
  requires mine != theirs and node >= leaves - 1
=
  edit wanted.add(item: node - (leaves - 1))

--- Compare `tree` with the peer's from the root down, one level at a time, and go below a node
--- only where the two hashes differ. For d buckets that differ: at most 1 + 2d log2(leaves)
--- comparisons.
pub differing(tree: Tree) -> Descent
  ensures result.wanted.len <= leaves
  uses @peer: Peer[hash_at]
=
  var wanted: Wanted = empty_bit_set(size: leaves)
  var compared: Nat = 0
  var frontier: List[NodeIndex] = [0]
  var width: Width = 1
  for until width > leaves decreases leaves - width
    var next: List[NodeIndex] = []
    for node in frontier
      const mine = part(tree, node: node)
      const theirs = @peer.hash_at(node)
      compared = compared + 1
      if mine != theirs
        if node < leaves - 1
          expand(edit next, node: node, mine: mine, theirs: theirs)
        else
          mark(edit wanted, node: node, mine: mine, theirs: theirs)
    frontier = next
    width = width * 2
  Descent(wanted: wanted, compared: compared)
```

Three things make the form Una's own:

- **The shape of the tree is in its type.** `Tree` is a list whose length is `2 · leaves - 1`, and a `NodeIndex` is below that length. The build, the descent and the peer's stand-in read the tree only through `part`, and every child index the descent computes is proven to be a `NodeIndex` when it is made. No index is checked by a comment.
- **A step down is tied to a difference.** `expand` and `mark` take the two hashes that were compared, and their `requires` says they differ. The descent cannot go below a node, or want a bucket, whose two hashes are equal, and the verifier proves that at each call.
- **The network is a capability.** `differing` uses only `hash_at` and `repaired` only `bucket`, and each says so in its header ([Capabilities](/learn/capabilities/)). The program reaches the office through a stand-in written in Una, with no ambient authority to reach anything else.

Every hash is a `U64`, and every operation on it wraps modulo 2^64 by name: `wrapping_mul`, `wrapping_add`, `bit_xor` ([Numbers](/learn/numbers/)). A product's hash is FNV-1a over the bytes of its SKU, then its price, then the finalizer of SplitMix64. A leaf adds up its products' hashes, so the order of the products does not matter. A parent folds in its left child, mixes, folds in its right child and mixes again. The mixing step is what matters: without it a hash is linear in the prices, and a swap of two prices, or a rise on one product and an equal cut on another, leaves the root unchanged. The tests show four such drifts found and repaired, and one test checks that the parent hash is neither additive nor XOR-linear in its children.

```una include="program/src/catalogue.una#absorb..mixed"
--- One step of FNV-1a: fold `next` into the hash, then multiply by the prime, modulo 2^64.
pub absorb(hash: Digest, next: Digest) -> Digest = hash.bit_xor(mask: next).wrapping_mul(by: prime)

--- The finalizer of SplitMix64. Its shifts and multiplications make each bit of the input
--- change about half the bits of the result, so that small changes do not cancel in a sum.
pub mixed(value: Digest) -> Digest
=
  const first = value.bit_xor(mask: value.shift_right(by: 30)).wrapping_mul(by: 13787848793156543929)
  const second = first.bit_xor(mask: first.shift_right(by: 27)).wrapping_mul(by: 10723151780598845931)
  second.bit_xor(mask: second.shift_right(by: 31))
```

Edition 0.5 offers SHA-256 only as an HMAC through the host's `Keys` capability, and the `Hashed` value it gives can only be compared, not hashed again into a parent node. So the tree here is built from a hash that the program computes itself. Limits says what that costs.

## The program

```una title="program/src/catalogue.una" verified="check, run, test" include="program/src/catalogue.una"
module catalogue

import std.collections (BitSet, empty_bit_set)

--- The number of buckets a replica splits its catalogue into, a power of two: the leaves of
--- the tree.
pub const leaves: Int = 16

--- The number of nodes of the tree: the leaves and the `leaves - 1` nodes above them.
pub const size: Int = 2 * leaves - 1

--- The offset basis of 64-bit FNV-1a: the hash of no bytes.
pub const basis: U64 = 14695981039346656037

--- The 64-bit FNV prime.
pub const prime: U64 = 1099511628211

--- A hash: 64 bits.
pub kind Digest = U64

--- The place of a node in the tree. The root is 0, and the children of node `i` are `2i + 1`
--- and `2i + 2`.
pub kind NodeIndex = Int where it >= 0 and it < size

--- The number of a bucket. Bucket `b` is the leaf at node `leaves - 1 + b`.
pub kind Bucket = Int where it >= 0 and it < leaves

--- The hashes of a replica's tree, in heap order, every node present.
pub kind Tree = List[Digest] where it.len == size

--- A set of buckets, one bit each.
pub kind Wanted = BitSet where it.size == leaves

--- The number of nodes on one level of the tree: 1 at the root, doubling down to `leaves`.
pub kind Width = Int where it >= 1

--- A price in cents, below 1,000,000,000, so that it fits in 64 bits.
pub kind Cents = Int where it >= 0 and it < 1000000000

--- A product of the catalogue, and its price in cents.
pub kind Product
  sku: Text
  cents: Cents

--- One step of FNV-1a: fold `next` into the hash, then multiply by the prime, modulo 2^64.
pub absorb(hash: Digest, next: Digest) -> Digest = hash.bit_xor(mask: next).wrapping_mul(by: prime)

--- The finalizer of SplitMix64. Its shifts and multiplications make each bit of the input
--- change about half the bits of the result, so that small changes do not cancel in a sum.
pub mixed(value: Digest) -> Digest
=
  const first = value.bit_xor(mask: value.shift_right(by: 30)).wrapping_mul(by: 13787848793156543929)
  const second = first.bit_xor(mask: first.shift_right(by: 27)).wrapping_mul(by: 10723151780598845931)
  second.bit_xor(mask: second.shift_right(by: 31))

--- The FNV-1a hash of a text, over its bytes.
pub text_hash(text: Text) -> Digest
=
  var hash: Digest = basis
  for byte in text.bytes()
    hash = absorb(hash, next: byte.to_u64())
  hash

--- The bucket of a SKU, from its mixed hash. Both replicas compute it from the SKU alone, so they
--- agree on it.
pub bucket_of(sku: Text) -> Bucket = mixed(text_hash(sku)).to_int() mod leaves

--- The hash of one product: its SKU, then its price, then mixed.
pub product_hash(product: Product) -> Digest
=
  const named = text_hash(product.sku)
  mixed(absorb(named, next: product.cents.to_u64()))

--- The hash of an inner node: the left child folded in and mixed, then the right one.
pub joined(left: Digest, right: Digest) -> Digest
=
  const half = mixed(absorb(basis, next: left))
  mixed(absorb(half, next: right))

--- A tree that is still being built: never more nodes than a whole tree.
pub kind Partial = List[Digest] where it.len <= size

--- A tree whose every node holds the hash 0.
blank() -> Tree
=
  var tree: Partial = []
  for until tree.len == size decreases size - tree.len
    tree = tree.append(item: 0)
  tree

--- The hash at node `node` of the tree.
pub part(tree: Tree, node: NodeIndex) -> Digest
=
  when tree.at(index: node)
    is Some(found) -> found
    is None -> outside(node)

--- A read outside the tree. `requires false` makes every call an obligation that must be
--- unreachable, so the verifier proves that no read of `part` lands outside the list.
outside(node: Int) -> Digest
  requires false
=
  0

--- The tree of a catalogue. A leaf is the sum, modulo 2^64, of the hashes of its bucket's
--- products, so the order of the products does not matter. The inner nodes are filled from the last one up to
--- the root, each from its two children. O(n + leaves) for n products.
pub tree_of(products: List[Product]) -> Tree
=
  var tree: Tree = blank()
  for product in products
    const node: NodeIndex = leaves - 1 + bucket_of(product.sku)
    const sum = part(tree, node: node).wrapping_add(by: product_hash(product))
    edit tree.set(index: node, item: sum)
  for place in 1..<leaves
    const node: NodeIndex = leaves - 1 - place
    const left = part(tree, node: 2 * node + 1)
    const right = part(tree, node: 2 * node + 2)
    const both: Digest = joined(left, right: right)
    edit tree.set(index: node, item: both)
  tree

--- The other replica, reached over the network: the hash at one node of its tree, and the
--- products of one bucket.
pub capability Peer
  op hash_at(node: NodeIndex) -> Digest
  op bucket(index: Bucket) -> List[Product]

--- What a descent found: the buckets whose hashes differ, and how many node hashes it compared.
pub kind Descent
  wanted: Wanted
  compared: Nat

--- Go below `node`, whose two hashes differ: its children join the next level.
expand(edit next: List[NodeIndex], node: NodeIndex, mine: Digest, theirs: Digest) -> Unit
  requires mine != theirs and node < leaves - 1
  ensures next.len == old(next).len + 2
=
  const left: NodeIndex = 2 * node + 1
  const right: NodeIndex = 2 * node + 2
  next = next.append(item: left)
  next = next.append(item: right)

--- Want the bucket of leaf `node`, whose two hashes differ.
mark(edit wanted: Wanted, node: NodeIndex, mine: Digest, theirs: Digest) -> Unit
  requires mine != theirs and node >= leaves - 1
=
  edit wanted.add(item: node - (leaves - 1))

--- Compare `tree` with the peer's from the root down, one level at a time, and go below a node
--- only where the two hashes differ. For d buckets that differ: at most 1 + 2d log2(leaves)
--- comparisons.
pub differing(tree: Tree) -> Descent
  ensures result.wanted.len <= leaves
  uses @peer: Peer[hash_at]
=
  var wanted: Wanted = empty_bit_set(size: leaves)
  var compared: Nat = 0
  var frontier: List[NodeIndex] = [0]
  var width: Width = 1
  for until width > leaves decreases leaves - width
    var next: List[NodeIndex] = []
    for node in frontier
      const mine = part(tree, node: node)
      const theirs = @peer.hash_at(node)
      compared = compared + 1
      if mine != theirs
        if node < leaves - 1
          expand(edit next, node: node, mine: mine, theirs: theirs)
        else
          mark(edit wanted, node: node, mine: mine, theirs: theirs)
    frontier = next
    width = width * 2
  Descent(wanted: wanted, compared: compared)

--- The local catalogue with each wanted bucket replaced by the peer's copy of it.
pub repaired(local: List[Product], wanted: Wanted) -> List[Product]
  uses @peer: Peer[bucket]
=
  var kept = local.filter(keep: fn(product: Product) -> not wanted.has(item: bucket_of(product.sku)))
  for index in 0..<leaves
    if wanted.has(item: index)
      const fetched = @peer.bucket(index)
      for product in fetched
        kept = kept.append(item: product)
  kept

--- The products of `products` in bucket `index`.
pub in_bucket(products: List[Product],
  index: Bucket
) -> List[Product] = products.filter(keep: fn(product: Product) -> bucket_of(product.sku) == index)

--- A stand-in for the peer, written in Una: its catalogue and its tree, held in memory.
pub handler replica(products: List[Product], tree: Tree) for Peer
  op hash_at(node) = part(tree, node: node)
  op bucket(index) = in_bucket(products, index: index)

--- The same stand-in, which also prints each bucket it sends.
pub handler logged(products: List[Product], tree: Tree) for Peer
  uses @console: Console[print]
  op hash_at(node) = part(tree, node: node)
  op bucket(index) =
    const sent = in_bucket(products, index: index)
    for product in sent
      @console.print("bucket {index} sends {product.sku} at {product.cents} cents")
    sent

--- The head office's catalogue.
pub office() -> List[Product] = [Product(sku: "TEA-01", cents: 450),
  Product(sku: "TEA-02", cents: 520), Product(sku: "TEA-03", cents: 610),
  Product(sku: "TEA-04", cents: 385), Product(sku: "TEA-05", cents: 720),
  Product(sku: "TEA-06", cents: 495), Product(sku: "COF-01", cents: 899),
  Product(sku: "COF-02", cents: 1150), Product(sku: "COF-03", cents: 765),
  Product(sku: "COF-04", cents: 1290), Product(sku: "COF-05", cents: 940),
  Product(sku: "COF-06", cents: 1045), Product(sku: "RIC-01", cents: 315),
  Product(sku: "RIC-02", cents: 289), Product(sku: "RIC-03", cents: 410),
  Product(sku: "RIC-04", cents: 365), Product(sku: "RIC-05", cents: 530),
  Product(sku: "RIC-06", cents: 275), Product(sku: "OIL-01", cents: 1199),
  Product(sku: "OIL-02", cents: 845), Product(sku: "OIL-03", cents: 990),
  Product(sku: "OIL-04", cents: 1375), Product(sku: "OIL-05", cents: 760),
  Product(sku: "OIL-06", cents: 1420), Product(sku: "PAS-01", cents: 189),
  Product(sku: "PAS-02", cents: 215), Product(sku: "PAS-03", cents: 249),
  Product(sku: "PAS-04", cents: 199), Product(sku: "PAS-05", cents: 305),
  Product(sku: "PAS-06", cents: 229), Product(sku: "SUG-01", cents: 149),
  Product(sku: "SUG-02", cents: 175), Product(sku: "SUG-03", cents: 230),
  Product(sku: "SUG-04", cents: 199), Product(sku: "SUG-05", cents: 265),
  Product(sku: "RIC-07", cents: 345)
]

--- The store's copy, as it was when it came back online.
pub store() -> List[Product] = [Product(sku: "TEA-01", cents: 450),
  Product(sku: "TEA-02", cents: 520), Product(sku: "TEA-03", cents: 610),
  Product(sku: "TEA-04", cents: 385), Product(sku: "TEA-05", cents: 720),
  Product(sku: "TEA-06", cents: 495), Product(sku: "COF-01", cents: 899),
  Product(sku: "COF-02", cents: 1090), Product(sku: "COF-03", cents: 765),
  Product(sku: "COF-04", cents: 1290), Product(sku: "COF-05", cents: 940),
  Product(sku: "COF-06", cents: 1045), Product(sku: "RIC-01", cents: 315),
  Product(sku: "RIC-02", cents: 289), Product(sku: "RIC-03", cents: 410),
  Product(sku: "RIC-04", cents: 365), Product(sku: "RIC-05", cents: 530),
  Product(sku: "RIC-06", cents: 275), Product(sku: "OIL-01", cents: 1199),
  Product(sku: "OIL-02", cents: 845), Product(sku: "OIL-03", cents: 990),
  Product(sku: "OIL-04", cents: 1290), Product(sku: "OIL-05", cents: 760),
  Product(sku: "OIL-06", cents: 1420), Product(sku: "PAS-01", cents: 189),
  Product(sku: "PAS-02", cents: 215), Product(sku: "PAS-03", cents: 249),
  Product(sku: "PAS-04", cents: 199), Product(sku: "PAS-05", cents: 289),
  Product(sku: "PAS-06", cents: 229), Product(sku: "SUG-01", cents: 149),
  Product(sku: "SUG-02", cents: 175), Product(sku: "SUG-03", cents: 230),
  Product(sku: "SUG-04", cents: 199), Product(sku: "SUG-05", cents: 265),
  Product(sku: "SUG-06", cents: 310)
]

--- The store, back online, finds where its catalogue differs from the office's and repairs it.
pub main() -> Unit
  uses @console: Console[print]
=
  const theirs = tree_of(office())
  const mine = tree_of(store())
  @console.print("office root {part(theirs, node: 0)}, store root {part(mine, node: 0)}")
  const found = differing(mine) with @peer = replica(office(), tree: theirs)
  @console.print("compared {found.compared} of {size} node hashes")
  const fixed = repaired(store(), wanted: found.wanted) with @peer = logged(office(), tree: theirs)
  @console.print("pulled {found.wanted.len} of {leaves} buckets")
  @console.print("store root after the repair {part(tree_of(fixed), node: 0)}")

--- The local catalogue after a whole exchange with `remote`: the descent, then the repair.
synced(local: List[Product], remote: List[Product]) -> List[Product]
=
  const theirs = tree_of(remote)
  const found = differing(tree_of(local)) with @peer = replica(remote, tree: theirs)
  const fixed = repaired(local, wanted: found.wanted) with @peer = replica(remote, tree: theirs)
  fixed

test "replicas that agree compare only their roots"
  given @peer = replica(office(), tree: tree_of(office()))
  do differing(tree_of(office()))
  expect result.compared == 1
  expect result.wanted.len == 0

test "one changed price costs the root and two hashes on each level below it"
  given @peer = replica([Product(sku: "COF-02", cents: 1150)],
    tree: tree_of([Product(sku: "COF-02", cents: 1150)])
  )
  do differing(tree_of([Product(sku: "COF-02", cents: 1090)]))
  expect result.compared == 9
  expect result.wanted.len == 1
  expect result.wanted.has(item: 4)

test "the store's five changes fall in four buckets"
  given @peer = replica(office(), tree: tree_of(office()))
  do differing(tree_of(store()))
  expect result.compared == 21
  expect result.wanted.len == 4
  expect result.wanted.has(item: 3) and result.wanted.has(item: 4)
  expect result.wanted.has(item: 6) and result.wanted.has(item: 10)

test "after the repair the store's root is the office's"
  do synced(store(), remote: office())
  expect part(tree_of(result), node: 0) == part(tree_of(office()), node: 0)
  expect result.len == office().len

test "a product the office dropped leaves the store with its bucket"
  do synced([Product(sku: "SUG-06", cents: 310), Product(sku: "COF-05", cents: 940)],
    remote: [Product(sku: "COF-05", cents: 940)]
  )
  expect result == [Product(sku: "COF-05", cents: 940)]

test "an empty store pulls every bucket that holds a product"
  given @peer = replica(office(), tree: tree_of(office()))
  do differing(tree_of([]))
  expect result.wanted.len == 15

test "the order of the products does not change the tree"
  do tree_of([Product(sku: "TEA-01", cents: 450), Product(sku: "TEA-02", cents: 520)])
  expect result == tree_of([Product(sku: "TEA-02", cents: 520), Product(sku: "TEA-01", cents: 450)])

test "two prices swapped inside one bucket are found and repaired"
  do synced([Product(sku: "TEA-06", cents: 940), Product(sku: "COF-05", cents: 495)],
    remote: [Product(sku: "TEA-06", cents: 495), Product(sku: "COF-05", cents: 940)]
  )
  expect result == [Product(sku: "TEA-06", cents: 495), Product(sku: "COF-05", cents: 940)]

test "a rise and an equal cut inside one bucket are found and repaired"
  do synced([Product(sku: "TEA-06", cents: 545), Product(sku: "COF-05", cents: 890)],
    remote: [Product(sku: "TEA-06", cents: 495), Product(sku: "COF-05", cents: 940)]
  )
  expect result == [Product(sku: "TEA-06", cents: 495), Product(sku: "COF-05", cents: 940)]

test "changes in two sibling buckets do not cancel at their parent"
  given @peer = replica([Product(sku: "TEA-06", cents: 495), Product(sku: "COF-01", cents: 899)],
    tree: tree_of([Product(sku: "TEA-06", cents: 495), Product(sku: "COF-01", cents: 899)])
  )
  do differing(tree_of([Product(sku: "TEA-06", cents: 496), Product(sku: "COF-01", cents: 868)]))
  expect result.wanted.has(item: 0) and result.wanted.has(item: 1)

test "after changes in two sibling buckets the store holds the office's prices"
  do synced([Product(sku: "TEA-06", cents: 496), Product(sku: "COF-01", cents: 868)],
    remote: [Product(sku: "TEA-06", cents: 495), Product(sku: "COF-01", cents: 899)]
  )
  expect result == [Product(sku: "TEA-06", cents: 495), Product(sku: "COF-01", cents: 899)]

test "one cent up and one cent down in one bucket are found"
  do synced([Product(sku: "COF-02", cents: 1151), Product(sku: "OIL-02", cents: 844)],
    remote: [Product(sku: "COF-02", cents: 1150), Product(sku: "OIL-02", cents: 845)]
  )
  expect result == [Product(sku: "COF-02", cents: 1150), Product(sku: "OIL-02", cents: 845)]

test "the parent hash is neither additive nor xor-linear in its children"
  do joined(1, right: 0).wrapping_add(by: joined(0, right: 1))
  expect result != joined(1, right: 1).wrapping_add(by: joined(0, right: 0))
  expect joined(1, right: 0).bit_xor(mask: joined(0, right: 1)) != joined(1,
    right: 1
  ).bit_xor(mask: joined(0, right: 0))
```

`una run .` prints:

```text include="program/expected/output.txt"
office root 13016155048629437269, store root 3435772147128529952
compared 21 of 31 node hashes
bucket 3 sends OIL-04 at 1375 cents
bucket 4 sends TEA-01 at 450 cents
bucket 4 sends COF-02 at 1150 cents
bucket 4 sends OIL-02 at 845 cents
bucket 6 sends PAS-01 at 189 cents
bucket 6 sends RIC-07 at 345 cents
bucket 10 sends OIL-01 at 1199 cents
bucket 10 sends OIL-03 at 990 cents
bucket 10 sends PAS-05 at 305 cents
bucket 10 sends SUG-03 at 230 cents
pulled 4 of 16 buckets
store root after the repair 13016155048629437269
```

Points worth reading in it:

- The roots differ, so the store descends. It compares 21 of the 31 nodes: the root, two nodes on the next level, four on the next, six, then eight leaves. The nodes it leaves out, such as the whole subtree under node 6, cover only buckets that agree.
- The office changed five products, and they fall in four buckets. RIC-07, which the office added, and SUG-06, which it dropped, both live in bucket 6, so one pull adds the one and removes the other: the store's bucket 6 holds SUG-06, the office's holds RIC-07, and replacing the bucket does both.
- A bucket travels whole. Bucket 10 sends four products to deliver one new price, PAS-05's: the cost of a pull is the size of a bucket, which is why the number of buckets is chosen with the catalogue's size in mind.
- After the repair, the store's root is the office's root, 13016155048629437269.
- A leaf is the sum of its products' hashes, modulo 2^64, so the two replicas may hold a bucket's products in any order. The inner nodes are built from the last one up to the root, so both children of a node are done before it.
- Each loop turn updates a list at most once: one `set`, one append, or one `edit` call. Up to una 0.5.7, two updates of one list in one turn could copy the list and make a loop O(n^2) (una#3026); una 0.6.0 does both in place. The measurements in Limits show linear growth.
- `logged` is the stand-in that prints what the office sends; `replica` is the same stand-in without the printing, and `synced` exists for the tests.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test catalogue "replicas that agree compare only their roots" ... ok
test catalogue "one changed price costs the root and two hashes on each level below it" ... ok
test catalogue "the store's five changes fall in four buckets" ... ok
test catalogue "after the repair the store's root is the office's" ... ok
test catalogue "a product the office dropped leaves the store with its bucket" ... ok
test catalogue "an empty store pulls every bucket that holds a product" ... ok
test catalogue "the order of the products does not change the tree" ... ok
test catalogue "two prices swapped inside one bucket are found and repaired" ... ok
test catalogue "a rise and an equal cut inside one bucket are found and repaired" ... ok
test catalogue "changes in two sibling buckets do not cancel at their parent" ... ok
test catalogue "after changes in two sibling buckets the store holds the office's prices" ... ok
test catalogue "one cent up and one cent down in one bucket are found" ... ok
test catalogue "the parent hash is neither additive nor xor-linear in its children" ... ok

13 tests: 13 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| Every hash is a 64-bit value, and every operation on it wraps modulo 2^64 by name | proven | A rule of the checker: `Digest` is `U64`, and a plain `+` on two of them carries an overflow obligation. |
| Every price fits in the 64 bits it is hashed into | proven | The refinement of `Cents`, at the conversion `to_u64` in `product_hash`. |
| The tree always has `2 · leaves - 1` nodes | proven | The refinement of `Tree`: at the end of `blank`, whose loop the bound of `Partial` keeps from growing past it, and at each `set`, which keeps the length. |
| Every node index that the build, the descent and the peer's stand-in read is inside the tree | proven | The refinement of `NodeIndex` at every child index and leaf index the code computes, and the `requires false` of `outside`, which the contract of `at` and the length of `Tree` prove unreachable. |
| Every call to the peer names a node or a bucket that exists | proven | The parameters of `hash_at` and `bucket` are a `NodeIndex` and a `Bucket`. In `repaired`, the range of the loop bounds the bucket. |
| The descent goes below a node, or wants a bucket, only where the two hashes it compared for that node differ | proven | The `requires mine != theirs` of `expand` and `mark`, at their only calls. That `mine` and `theirs` are the hashes of that node is by construction: the descent reads them from `part` and `hash_at` just before. |
| The descent wants at most `leaves` buckets | proven | The `ensures` of `differing`: `wanted` is a `BitSet` whose size the kind `Wanted` fixes at `leaves`, and a bit set never has more members than its size. |
| The repair pulls each wanted bucket once, and no other | by construction | `repaired` calls `bucket` in a `for` over the bucket numbers, once for each member of `wanted`. |
| The descent ends | proven | The measure `leaves - width`, with `Width` at least 1 and doubled every level. |
| A descent over d differing buckets compares at most 1 + 2d log2(leaves) node hashes | tested | Two tests, at 1 and at 4 differing buckets, and the measurements in Limits. The verifier does not count what a loop does. |
| After the repair, the store holds the office's catalogue | tested | Tests on the page's catalogues, and on three drifts that a linear hash misses: two prices swapped in one bucket, a rise and an equal cut in one bucket, changes of +1 and -31 cents in two sibling buckets, and one cent up and one cent down in one bucket. Another test checks that `joined` is neither additive nor XOR-linear, which a linear parent fails. Outside the package, a model written separately in Python matched every number of 1,003 random runs in Una, with swaps, offsetting changes, added and dropped products, on trees of 1 to 1,024 buckets and up to 4,000 products, and compared the repaired catalogue with the office's product by product: no difference was left. A further 159,068 drifts of the page's catalogue in the model, pairs of random changes, swaps and offsetting changes, left none either. |
| Equal roots mean equal catalogues | assumed | It holds unless, at some node, two different contents give the same 64-bit hash. See Limits. |
| The office's catalogue does not change during the exchange | assumed | A fact about the shop's operations. |
| The peer answers with its true hashes and products | assumed | A fact about the real office, played here by a stand-in. |

The descent stops at the leaves. Test one place too far down, and it goes below a leaf:

```diff include="program..refused/1:src/catalogue.una"
--- a/src/catalogue.una
+++ b/src/catalogue.una
@@ -165,7 +165,7 @@
       const theirs = @peer.hash_at(node)
       compared = compared + 1
       if mine != theirs
-        if node < leaves - 1
+        if node < leaves
           expand(edit next, node: node, mine: mine, theirs: theirs)
         else
           mark(edit wanted, node: node, mine: mine, theirs: theirs)
```

`una check .` answers with [U5001](/docs/errors/U5001/): node 15 is a leaf, the first one, and `expand` would give it children at 31 and 32, outside the tree.

```text include="refused/1/expected/rendered.txt"
[U5001] Error: precondition `mine != theirs and node < 16 - 1` of this call is refuted
     ╭─[ src/catalogue.una:169:11 ]
     │
 136 │   requires mine != theirs and node < leaves - 1
     │            ──────────────────┬─────────────────
     │                              ╰─────────────────── requires clause
     │
 169 │           expand(edit next, node: node, mine: mine, theirs: theirs)
     │           ────────────────────────────┬────────────────────────────
     │                                       ╰────────────────────────────── precondition `mine != theirs and node < 16 - 1` of this call is refuted
     │
     │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `mine != theirs and node < 16 - 1` does not hold
     │
     │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, mine != theirs and node < 16 - 1) else fail <Variant>`
     │
     │ Note 1: obligation ob-0c904bb5f73d (precondition) is refuted: mine != theirs and node < 16 - 1
     │
     │ Note 2: counterexample: compared = 1, frontier = List#1, frontier.len = 1, mine = 0, next = List#2, next.len = 0, node = 15, theirs = 1, tree = List#0, tree.len = 31, wanted = BitSet#0, wanted.len = 0, width = 1
     │
     │ Note 3: run `una explain U5001` for an explanation
─────╯
```

Flip the comparison, and the descent would go below the nodes that agree and stop where they differ:

```diff include="program..refused/2:src/catalogue.una"
--- a/src/catalogue.una
+++ b/src/catalogue.una
@@ -164,7 +164,7 @@
       const mine = part(tree, node: node)
       const theirs = @peer.hash_at(node)
       compared = compared + 1
-      if mine != theirs
+      if mine == theirs
         if node < leaves - 1
           expand(edit next, node: node, mine: mine, theirs: theirs)
         else
```

`una check .` answers with [U5001](/docs/errors/U5001/), at both helpers. In each counterexample the two hashes are equal, 0 and 0.

```text include="refused/2/expected/rendered.txt"
[U5001] Error: precondition `mine != theirs and node < 16 - 1` of this call is refuted
     ╭─[ src/catalogue.una:169:11 ]
     │
 136 │   requires mine != theirs and node < leaves - 1
     │            ──────────────────┬─────────────────
     │                              ╰─────────────────── requires clause
     │
 169 │           expand(edit next, node: node, mine: mine, theirs: theirs)
     │           ────────────────────────────┬────────────────────────────
     │                                       ╰────────────────────────────── precondition `mine != theirs and node < 16 - 1` of this call is refuted
     │
     │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `mine != theirs and node < 16 - 1` does not hold
     │
     │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, mine != theirs and node < 16 - 1) else fail <Variant>`
     │
     │ Note 1: obligation ob-0c904bb5f73d (precondition) is refuted: mine != theirs and node < 16 - 1
     │
     │ Note 2: counterexample: compared = 1, frontier = List#1, frontier.len = 1, mine = 0, next = List#2, next.len = 0, node = 0, theirs = 0, tree = List#0, tree.len = 31, wanted = BitSet#0, wanted.len = 0, width = 1
     │
     │ Note 3: run `una explain U5001` for an explanation
─────╯
[U5001] Error: precondition `mine != theirs and node >= 16 - 1` of this call is refuted
     ╭─[ src/catalogue.una:171:11 ]
     │
 146 │   requires mine != theirs and node >= leaves - 1
     │            ──────────────────┬──────────────────
     │                              ╰──────────────────── requires clause
     │
 171 │           mark(edit wanted, node: node, mine: mine, theirs: theirs)
     │           ────────────────────────────┬────────────────────────────
     │                                       ╰────────────────────────────── precondition `mine != theirs and node >= 16 - 1` of this call is refuted
     │
     │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `mine != theirs and node >= 16 - 1` does not hold
     │
     │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, mine != theirs and node >= 16 - 1) else fail <Variant>`
     │
     │ Note 1: obligation ob-f93f5a11bd0e (precondition) is refuted: mine != theirs and node >= 16 - 1
     │
     │ Note 2: counterexample: compared = 1, frontier = List#1, frontier.len = 1, mine = 0, next = List#2, next.len = 0, node = 15, theirs = 0, tree = List#0, tree.len = 31, wanted = BitSet#0, wanted.len = 0, width = 1
     │
     │ Note 3: run `una explain U5001` for an explanation
─────╯
```

Read one place too far, and the `None` arm becomes reachable:

```diff include="program..refused/3:src/catalogue.una"
--- a/src/catalogue.una
+++ b/src/catalogue.una
@@ -91,7 +91,7 @@
 --- The hash at node `node` of the tree.
 pub part(tree: Tree, node: NodeIndex) -> Digest
 =
-  when tree.at(index: node)
+  when tree.at(index: node + 1)
     is Some(found) -> found
     is None -> outside(node)
 
```

`una check .` answers with [U5001](/docs/errors/U5001/): for the last node, 30, the read is at index 31, `at` gives `None`, and the call to `outside` is reached.

```text include="refused/3/expected/rendered.txt"
[U5001] Error: precondition `false` of this call is refuted
     ╭─[ src/catalogue.una:96:16 ]
     │
  96 │     is None -> outside(node)
     │                ──────┬──────
     │                      ╰──────── precondition `false` of this call is refuted
     │
 101 │   requires false
     │            ──┬──
     │              ╰──── requires clause
     │
     │ Note 1: obligation ob-1c1e4459d73d (precondition) is refuted: false
     │
     │ Note 2: run `una explain U5001` for an explanation
─────╯
```

## What it replaces elsewhere

Elsewhere, a Merkle tree for anti-entropy is often an array of hashes with the children of `i` at `2i + 1` and `2i + 2`, as here, and a recursive comparison over two such arrays. The bounds of each index rest on the array's length being right, and the rule that the comparison goes down only where hashes differ is the shape of an `if` that nothing checks. A replica that reaches the other over the network does it through a client that any function may call.

In Una the length of the tree and the range of every index are types the verifier holds every read and every call to, the rule of the descent is a precondition, and the only code that reaches the other replica is code whose header says it does.

## Limits

- **The hash.** FNV-1a and the SplitMix64 finalizer, 64 bits, with a leaf as the sum of its products' hashes modulo 2^64. A difference is missed only when two different contents of a node give the same 64-bit hash. The price is folded in by one XOR, so the hash is not a random function of SKU and price, and the belief is about natural drifts. If the hash behaves like a random function on them, which is a belief and not a proof, that happens with a probability near 2^-64 per differing node, about 5 · 10^-20. A miss does not heal: the same contents give the same hash, so running the repair again finds nothing, and only a write to that bucket brings it back to light. The hash has no key, and both functions are public and easy to invert, so anyone who can choose products can build two buckets with the same hash. A real tree uses a keyed or cryptographic hash of 128 bits or more, which edition 0.5 does not let a program compute over its own data.
- **When the tree pays.** Measured on 4,096 buckets and 32,768 products, with drifts of swaps, offsetting changes, single changes, added and dropped products, and the comparisons counted by `differing`:

  | Buckets that differ, d | Nodes compared | 1 + 2d log2(4,096) |
  | --- | --- | --- |
  | 2 | 45 | 49 |
  | 8 | 151 | 193 |
  | 14 | 237 | 337 |
  | 33 | 467 | 793 |
  | 85 | 989 | 2,041 |
  | 202 | 1,807 | 4,849 |
  | 373 | 2,739 | 8,953 |
  | 666 | 3,967 | 15,985 |
  | 1,224 | 5,595 | 29,377 |
  | 3,173 | 7,973 | 76,153 |
  | 4,088 | 8,191 | 98,113 |

  The comparisons follow d log n while d is small, and never exceed the 8,191 nodes of the tree. Somewhere between 666 and 1,224 differing buckets, sending the 4,096 leaf hashes becomes cheaper than the descent.
- **One call per node.** The stand-in answers one node per call, so the descent makes one call per comparison. A real protocol sends the hashes of a whole level, or of a subtree, in one message, and takes log2(leaves) + 1 round trips.
- **A fixed number of buckets.** Both replicas must use the same `leaves` and the same hash. Changing either changes every bucket, and the first exchange after it moves everything. The program has 16 buckets for a catalogue of 36 products; a real catalogue chooses the number so that a bucket holds a few dozen products.
- **The local work is O(n).** Building a tree costs O(n + leaves) for n products, and the repair filters the whole local catalogue. Measured in una 0.5.5 on a loaded machine, user time of a whole run, start-up and checking included, on 1,024 buckets: 1.15 s for 4,096 products, 1.46 s for 8,192, 2.05 s for 16,384, 3.30 s for 32,768 and 5.86 s for 65,536. Each doubling adds about twice the time of the doubling before, so the build is linear. On 8,192 products, 1,024, 4,096, 16,384 and 65,536 buckets took 1.45, 1.53, 1.85 and 3.12 s. A replica that keeps its tree up to date on each write, rather than rebuilding it, pays O(log leaves) per write instead.
- **The stand-in scans.** `in_bucket` finds a bucket's products by scanning the office's whole catalogue, so each pull costs O(n) in the stand-in. A real replica keeps its products by bucket.
- **One direction, no versions.** The store adopts the office's copy of each bucket. Two replicas that both accept writes need a version per product, a merge rule, and an exchange in both directions.
- **No writes during the exchange.** A product that changes between the descent and the pull is repaired to its new value, or missed until the next exchange. Nothing here checks for it.
