---
pattern: 1
title: Bloom filter
summary: A crawler must skip the pages it has already fetched, and a set of every address it has seen grows too large to keep.
editions: ["0.5"]
codes: [U5001]
---

# Bloom filter

A fixed array of bits that answers "certainly not seen" or "maybe seen", with every bit position proven inside the array and a false-positive rate measured against the formula.

## The problem

A crawler walks a shop's catalog and fetches each page once. Before it fetches an address, it asks whether it has fetched that address already. A set of every address answers exactly, but it holds every address in full, and a crawl of millions of pages makes it large. The crawler can afford a wrong "already fetched" now and then: it skips one page, which the next crawl finds. It cannot afford a wrong "never fetched" on a page it has fetched, because then it fetches the same pages again and again. The usual answer is a Bloom filter. Its classic bugs are a bit position computed outside the array, and two hash functions that collapse into one, so that a key sets one bit where it should set k.

## How it works

A Bloom filter is an array of m bits, all clear at the start, and k positions per key, each computed from the key's hash. Adding a key sets its k bits. A query reads them: if any of them is clear, the key was certainly never added; if all are set, it may have been, or other keys may have set the same bits. So the filter never answers "no" for a key it holds, and answers "yes" wrongly with a probability that depends on how full it is. With n keys, that probability is close to (1 - e^(-kn/m))^k. For a wanted rate p, the best size is m = -n ln p / (ln 2)^2 bits and the best k is (m / n) ln 2.

Reach for it when a wrong "maybe" costs a slower lookup or a skipped item, and memory matters more than exactness. Do not reach for it when keys must be removed (a plain filter cannot clear a bit that another key shares), when the set must be listed, or when a false "yes" is not acceptable: then a [binary search tree](/patterns/structures-and-algorithms/binary-search-tree/) or a hash set holds the keys themselves.

This entry sizes its filter for n = 1000 addresses and p = 1%: m = 9587 bits, the first prime above 9585, and k = 7. It computes the 7 positions of an address from one 64-bit hash by double hashing: the high half is where the positions start, the low half gives the stride between them.

```mermaid
flowchart LR
    accTitle: An address is hashed with FNV-1a, the high half of the hash gives the start and the low half the stride, and the 7 positions start plus i times stride modulo 9587 are set by remember or read by maybe_seen
    address["address"] --> hash["fnv1a: 64-bit hash"]
    hash -- high 32 bits --> start["h1: start"]
    hash -- low 32 bits --> stride["stride: 1 + h2 mod 9586"]
    start --> positions["position i = h1 + i * stride mod 9587, for i from 0 to 6"]
    stride --> positions
    positions -- remember --> set["set the 7 bits"]
    positions -- maybe_seen --> read["all 7 bits set: maybe seen. One clear: never seen"]
```

## Una's form

The bits are a `BitSet` of `std.collections`, a set of the integers from 0 to its size minus 1, one bit each. Its `add` has a precondition, `0 <= i and i < b.size`, that `una check` must prove at every call, and its size is part of what the verifier knows. The entry gives the filter a type of its own, a bit set whose size is exactly m:

```una include="program/src/crawler.una#Filter"
--- A filter: a bit set of exactly m bits.
pub kind Filter = BitSet where it.size == filter_bits
```

A loop forgets what it knew about a binding it changes, except the refinement of its type. With this refinement, the size of the filter survives every turn of the loops that fill it, so the precondition of `add` holds at every turn. The bit positions come from one formula, h1 + i * stride, reduced modulo m, and its header promises the range:

```una include="program/src/crawler.una#position"
--- The `i`-th bit of an address: h1 + i * stride, modulo m.
pub position(h1: Int, step: Int, i: Int) -> Int
  requires h1 >= 0 and step >= 1 and i >= 0
  ensures 0 <= result and result < filter_bits
=
  (h1 + i * step) mod filter_bits
```

`mod` is Euclidean, so its result is never negative. The divisor is a module constant: the verifier leaves a product or a remainder of two variables uninterpreted, and with m a variable it could not prove the range (U5002). With a constant divisor it proves the range for any h1, i and stride, products included. The stride has its own header, which keeps it from 0:

```una include="program/src/crawler.una#stride"
--- The distance between two consecutive bits of one address, from the low half of its hash.
pub stride(h2: Int) -> Int
  ensures 1 <= result and result < filter_bits
=
  1 + h2 mod strides
```

The hash is FNV-1a over the address's UTF-8 bytes, in `U64` arithmetic: `bit_xor` and `wrapping_mul` wrap at 64 bits by name, where `*` on `U64` would have to prove that it does not overflow. [Contracts](/learn/contracts/) teaches the clauses, [kinds](/learn/kinds/) the `where` refinement, [loops](/learn/loops/) what a loop keeps, and [numbers](/learn/numbers/) the fixed-width types and their wrapping operations.

## The program

```una title="program/src/crawler.una" verified="check, run, test" include="program/src/crawler.una"
module crawler

import std.collections (BitSet, empty_bit_set)

--- The number of bits of the filter, m. It is prime, so every stride below is coprime with it.
pub const filter_bits: Int = 9587

--- The number of strides: 1 up to m - 1.
pub const strides: Int = filter_bits - 1

--- The number of bits per address, k.
pub const hashes: Int = 7

--- A filter: a bit set of exactly m bits.
pub kind Filter = BitSet where it.size == filter_bits

--- FNV-1a, 64 bits, over the UTF-8 bytes of `address`.
pub fnv1a(address: Text) -> U64
=
  var hash: U64 = 14695981039346656037
  for byte in address.bytes()
    hash = hash.bit_xor(mask: byte.to_u64()).wrapping_mul(by: 1099511628211)
  hash

--- The distance between two consecutive bits of one address, from the low half of its hash.
pub stride(h2: Int) -> Int
  ensures 1 <= result and result < filter_bits
=
  1 + h2 mod strides

--- The `i`-th bit of an address: h1 + i * stride, modulo m.
pub position(h1: Int, step: Int, i: Int) -> Int
  requires h1 >= 0 and step >= 1 and i >= 0
  ensures 0 <= result and result < filter_bits
=
  (h1 + i * step) mod filter_bits

--- Sets the k bits of `address` in `seen`.
pub remember(edit seen: Filter, address: Text) -> Unit
=
  const hash = fnv1a(address)
  const h1 = hash.shift_right(by: 32).to_int()
  const step = stride(hash.bit_and(mask: 4294967295).to_int())
  for i in 0..<hashes
    edit seen.add(item: position(h1, step, i))

--- `false` when `address` was certainly never remembered, `true` when it may have been.
pub maybe_seen(seen: Filter, address: Text) -> Bool
=
  const hash = fnv1a(address)
  const h1 = hash.shift_right(by: 32).to_int()
  const step = stride(hash.bit_and(mask: 4294967295).to_int())
  var every = true
  for i in 0..<hashes
    every = every and seen.has(item: position(h1, step, i))
  every

--- A filter that has remembered every address of `addresses`.
pub remembered(addresses: List[Text]) -> Filter
=
  var seen: Filter = empty_bit_set(size: filter_bits)
  for address in addresses
    remember(edit seen, address)
  seen

--- The address of a page of the shop's catalog.
pub page(number: Int) -> Text = "https://shop.example/catalog/item/{number}"

--- The addresses of the pages numbered `low` up to `high`, `high` left out.
pub pages(low: Int, high: Int) -> List[Text]
=
  var addresses: List[Text] = []
  for number in low..<high
    addresses = addresses.append(item: page(number))
  addresses

pub main() -> Unit
  uses @console: Console[print]
=
  const fetched = pages(low: 0, high: 1000)
  const seen = remembered(fetched)
  const missed = fetched.filter(keep: fn(address) -> not maybe_seen(seen, address)).len
  const fresh = pages(low: 1000, high: 11000)
  const false_hits = fresh.filter(keep: fn(address) -> maybe_seen(seen, address)).len
  @console.print("bits set: {seen.len} of {seen.size}")
  @console.print("false negatives: {missed} of {fetched.len}")
  @console.print("false positives: {false_hits} of {fresh.len}")

test "FNV-1a of \"a\" is the published value"
  do fnv1a("a")
  expect result == 12638187200555641996

test "the bits of an address step by its stride"
  do position(h1: 9580, step: 3, i: 4)
  expect result == 5

test "an empty filter has seen nothing"
  do maybe_seen(empty_bit_set(size: filter_bits), address: page(1))
  expect result == false

test "a remembered address is maybe seen"
  do maybe_seen(remembered([page(1), page(2)]), address: page(2))
  expect result == true

test "one address sets k different bits"
  do remembered([page(7)]).len
  expect result == hashes
```

The run remembers 1000 fetched pages, asks again for each of them, and then asks for 10 000 pages it never fetched. `una run .` prints:

```text include="program/expected/output.txt"
bits set: 4954 of 9587
false negatives: 0 of 1000
false positives: 110 of 10000
```

The 110 false positives are 1.10% of the fresh pages. The formula (1 - e^(-kn/m))^k gives 1.003% for n = 1000, m = 9587 and k = 7, that is 100.3 of 10 000, and the count of a rate of 1% over 10 000 trials has a standard deviation of about 10. So the run lies about one standard deviation above the formula. The bits set agree too: the formula m(1 - e^(-kn/m)) expects 4967.7, and the run sets 4954.

Three things to read in it:

- `remember` takes the filter as `edit`, so it sets its 7 bits in place: O(k) per address after the hash, with no copy of the 150 words of the bit set.
- `maybe_seen` reads all k bits and joins them with `and`. It never changes the filter, so a query cannot disturb a later answer.
- The stride is at least 1 and below m, and m is prime, so the 7 positions of one address are 7 different bits. The last test shows it for one address; with a stride of 0, all 7 would be one bit, and the filter would behave as if k were 1.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test crawler "FNV-1a of \"a\" is the published value" ... ok
test crawler "the bits of an address step by its stride" ... ok
test crawler "an empty filter has seen nothing" ... ok
test crawler "a remembered address is maybe seen" ... ok
test crawler "one address sets k different bits" ... ok

5 tests: 5 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| Every bit position lies inside the filter, from 0 to m - 1 | proven | The `ensures` of `position`, for every start, stride and index. |
| Every bit the filter sets is one of its bits | proven | The precondition of `add` at its call, from the `ensures` of `position` and the refinement of `Filter`. A read with `has` has no precondition; its positions are in range by the row above. |
| Every filter has exactly m bits | proven | The refinement of `Filter`, at `empty_bit_set` and at every turn of the loops that fill it. |
| The stride is never 0, and stays below m | proven | The `ensures` of `stride`, and the precondition of `position` at both calls. |
| The 7 positions of one address are 7 different bits | by construction | m is prime and the stride lies from 1 to m - 1, so i * stride differs modulo m for every i below m. No contract states it. The last test shows it for one address. |
| An address remembered always answers "maybe seen": no false negative | tested | The run, for its 1000 addresses, and the fourth test. A contract cannot state it: it holds because the same 7 positions are set and then read, and the verifier keeps no fact across a loop but a type's refinement. |
| The false-positive rate is close to (1 - e^(-kn/m))^k | tested | The run: 110 of 10 000, 1.10%, against 1.003%. |
| `fnv1a` is FNV-1a | tested | The first test, against the published value for "a". |
| Each add and each query takes O(k) steps after the hash, and the hash O(length of the address) | by construction | Each runs one loop of k turns over the bit set, and `edit` updates it in place. |
| The loops end | by construction | Each walks a range or a list fixed before it starts. |

Take away the modulo in `position`, a classic bug of a hand-written filter, and the package is refused:

```diff include="program..refused/1:src/crawler.una"
--- a/src/crawler.una
+++ b/src/crawler.una
@@ -33,7 +33,7 @@
   requires h1 >= 0 and step >= 1 and i >= 0
   ensures 0 <= result and result < filter_bits
 =
-  (h1 + i * step) mod filter_bits
+  h1 + i * step
 
 --- Sets the k bits of `address` in `seen`.
 pub remember(edit seen: Filter, address: Text) -> Unit
```

`una check .` answers with [U5001](/docs/errors/U5001/), and its counterexample is a start of exactly m, one past the last bit:

```text include="refused/1/expected/rendered.txt"
[U5001] Error: postcondition of `position` is refuted
    ╭─[ src/crawler.una:36:3 ]
    │
 34 │   ensures 0 <= result and result < filter_bits
    │           ──────────────────┬─────────────────
    │                             ╰─────────────────── ensures clause
    │
 36 │   h1 + i * step
    │   ──────┬──────
    │         ╰──────── postcondition of `position` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `0 <= result and result < filter_bits` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-97915242409a (postcondition) is refuted: 0 <= result and result < filter_bits
    │
    │ Note 2: counterexample: h1 = 9587, i = 0, result = 9587, step = 1
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

Take the `1 +` out of `stride`, so that a hash whose low half is a multiple of m - 1 gives a stride of 0 and puts all 7 positions on one bit, and the package is refused again:

```diff include="program..refused/2:src/crawler.una"
--- a/src/crawler.una
+++ b/src/crawler.una
@@ -26,7 +26,7 @@
 pub stride(h2: Int) -> Int
   ensures 1 <= result and result < filter_bits
 =
-  1 + h2 mod strides
+  h2 mod strides
 
 --- The `i`-th bit of an address: h1 + i * stride, modulo m.
 pub position(h1: Int, step: Int, i: Int) -> Int
```

`una check .` answers with [U5001](/docs/errors/U5001/), and its counterexample is the low half 0:

```text include="refused/2/expected/rendered.txt"
[U5001] Error: postcondition of `stride` is refuted
    ╭─[ src/crawler.una:29:3 ]
    │
 27 │   ensures 1 <= result and result < filter_bits
    │           ──────────────────┬─────────────────
    │                             ╰─────────────────── ensures clause
    │
 29 │   h2 mod strides
    │   ───────┬──────
    │          ╰──────── postcondition of `stride` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `1 <= result and result < filter_bits` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-524666cad81a (postcondition) is refuted: 1 <= result and result < filter_bits
    │
    │ Note 2: counterexample: h2 = 0, result = 0
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

A Bloom filter elsewhere is the same array of bits and the same k hashes, usually over a byte or word array indexed by hand. The modulo is in the code, and nothing but a test or a crash says that it is everywhere it must be; a signed hash reduced with a remainder that keeps the sign gives a negative index, the same bug from the other side. Here `mod` is Euclidean, the range of every position is a proven `ensures`, and the precondition of `add` is checked at every call by `una check`, not by a bounds check at run time alone. The size of the array is a type, so a filter built with a different size is refused where it is built.

Libraries that ship a Bloom filter choose m and k from n and p as this entry does. This entry fixes them as module constants, which the proof of the range needs.

## Limits

- m is a constant. A filter whose size is chosen at run time, from an expected n read from a configuration, needs a remainder by a variable, which the verifier of 0.5.5 leaves uninterpreted: the range would have to be guarded by an `if` instead of proven.
- "No false negative" is tested, not proven. A contract can say that a bit is set, not that 7 positions computed in a loop are all set, and the loop keeps no fact about the filter beyond its size.
- The false-positive rate is a measurement for the addresses of this run. FNV-1a is fast and well spread on short texts, but it is not a keyed hash: someone who chooses the addresses can choose many that share bits and raise the rate. A filter that faces such input needs a keyed hash.
- Keys cannot be removed: clearing a bit could clear it for another key, which would turn a "maybe" into a false "no". A counting filter keeps a small counter per position instead of a bit, often of 4 bits, and removes keys at that multiple of the memory.
- The filter does not grow. Past its n, the rate rises fast: with the same m and k, it is 0.025% at 500 addresses, 1.0% at 1000 and 15.7% at 2000.
