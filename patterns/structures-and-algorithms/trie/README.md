---
pattern: 1
title: Trie
summary: A clerk types the start of a product code, and the catalog must list every code that begins that way, in order.
editions: ["0.5"]
codes: [U5001, U5002]
---

# Trie

A tree of letters, kept in one flat list of nodes, with every index the insertion follows proven inside the list and at most one new node per letter.

## The problem

A hardware catalog names its parts by codes such as `BLT-M8-040`: a bolt, metric 8, 40 millimeters long. The codes are built from left to right, so the start of a code is a question in itself. A clerk who types `BLT-M8-` wants every M8 bolt, and one who types `PIN` wants every pin, listed in order as the typing goes on. The same question comes from a shell that completes a command, or a router that picks a handler by the start of a path.

A map or a set answers "is this exact code stored?" at once. "Which codes start with this?" is not a question a map answers directly: it would compare the prefix with every key.

## How it works

A trie stores keys by their letters. The root stands for the empty prefix, and each node below it adds one letter, so the path from the root to a node spells a prefix. Codes that share a start share its nodes: `PIN-D3-020` and `PIN-D3-030` share the eight nodes of `PIN-D3-0` and differ only in their last two. A node where a stored code ends is marked with that code. To look up a code, walk down one letter at a time. To list every code with a prefix, walk down the prefix, then visit everything below that node.

The children of a node can be kept in three ways: an array with one slot per possible letter, a map from letter to child, or a chain of children in letter order. This entry uses the chain, known as a de la Briandais trie after its author: each node holds its first child and its next sibling, and the siblings run in ascending letter order. It takes no space for letters that are absent, and a walk that visits the first child before the next sibling lists the codes in ascending order with no sort. The cost is a walk along the chain at each letter.

Reach for a trie when prefix questions are frequent, or when keys share long starts. When the keys are few and prefix questions are rare, a sorted set is simpler: see Limits.

The run of this entry stores 24 codes. The diagram shows the chain of the root's children, and the nodes below `P`, where three pin codes end:

```mermaid
flowchart TD
    accTitle: The root's children B, N, P, S and W in one chain of next siblings, and below P the nodes of PIN-D3-020, PIN-D3-030 and PIN-D4-030, where 3 and 4 are siblings under D and 2 and 3 are siblings under the 0 of PIN-D3-0
    root["node 0: the root"]
    root -- first child --> B["B"]
    B -- next sibling --> N["N"]
    N -- next sibling --> P["P"]
    P -- next sibling --> S["S"]
    S -- next sibling --> W["W"]
    P -- first child --> I["I"]
    I -- first child --> N2["N"]
    N2 -- first child --> dash["-"]
    dash -- first child --> D["D"]
    D -- first child --> three["3"]
    three -- next sibling --> four["4"]
    three -- first child --> dash3["-"]
    dash3 -- first child --> zero3["0"]
    zero3 -- first child --> two["2"]
    two -- next sibling --> three3["3"]
    two -- first child --> end1["0: ends PIN-D3-020"]
    three3 -- first child --> end2["0: ends PIN-D3-030"]
    four -- first child --> dash4["-"]
    dash4 -- first child --> zero4["0"]
    zero4 -- first child --> three4["3"]
    three4 -- first child --> end3["0: ends PIN-D4-030"]
```

## Una's form

The nodes are records in one list, and a link is the index of a node in that list. A link that may be absent is an `Option[Int]`, so "no child" is `None`, not a number that means nothing. The list is a refined kind: a trie always has its root.

```una include="program/src/catalog.una#Node"
--- One node of a trie: the letter on the edge into it, its first child, the next child of the
--- same parent, and the code that ends here, when one does. The children of a node are a chain
--- in ascending letter order, from `first_child` through each `next_sibling`.
pub kind Node
  letter: Text
  first_child: Option[Int]
  next_sibling: Option[Int]
  code: Option[Text]
```

```una include="program/src/catalog.una#Trie"
--- The nodes of a trie, in one flat list indexed by node. Node 0 is the root, so there is one.
pub kind Trie = List[Node] where it.len > 0
```

The list is a `var` that the insertion takes as an `edit` parameter, and the nodes hold no list of their own. A node is a few fields, so replacing one with `set` takes constant time once the list is held only by `trie`; Limits says where una 0.5.5 falls short of that.

Each step down is a function whose header says what it gives back. `child_for` finds the child of a node for one letter, or links a new one in at its place in the chain. Its `ensures` clause promises an index inside the trie and at most one new node:

```una include="program/src/catalog.una#child_for"
--- The child of `parent` for `letter`. When there is none, a new node is linked in at its place
--- in letter order.
child_for(edit trie: Trie, parent: Int, letter: Text) -> Int
  requires 0 <= parent and parent < trie.len
  ensures 0 <= result and result < trie.len and trie.len >= old(trie).len and trie.len <= old(trie).len + 1
=
  when trie.at(index: parent)
    is Some(above) ->
      when above.first_child
        is Some(head) ->
          when trie.at(index: head)
            is Some(first) ->
              if first.letter == letter
                head
              else if letter < first.letter
                link_below(edit trie, parent, above, letter, next: Some(head))
              else
                child_after(edit trie, previous: head, letter)
            -- As in `child_after`, a link always names a node, and this arm does not run.
            is None ->
              link_below(edit trie, parent, above, letter, next: None)
        is None ->
          link_below(edit trie, parent, above, letter, next: None)
    -- `requires` keeps `parent` inside the trie: the verifier knows this arm cannot run.
    is None -> parent
```

`at` answers `Some` exactly when an index is inside the list, so in the arms where it does, the verifier knows `head` is a node of the trie. The `requires` clause keeps `parent` inside the trie, so the verifier knows the last arm never runs. The arm marked "does not run" is different: a link always names a node made before it, but no contract can say so of the values in a list, so the code handles it anyway.

`insert` sums the steps up: storing a code adds at most one node per letter.

```una include="program/src/catalog.una#insert"
--- Stores `code`. It adds one node for each letter past the longest prefix already stored.
pub insert(edit trie: Trie, code: Text) -> Unit
  ensures trie.len >= old(trie).len and trie.len <= old(trie).len + code.len
=
  place(edit trie, node: 0, letters: code.chars(), position: 0, code)
```

[Kinds](/learn/kinds/) teaches records and refined kinds, [contracts](/learn/contracts/) the clauses, [collections](/learn/collections/) `at`, `set` and `append`, and [loops](/learn/loops/) why the loop of `trie_of` keeps only what the type of `trie` says.

## The program

```una title="program/src/catalog.una" verified="check, run, test" include="program/src/catalog.una"
module catalog

--- One node of a trie: the letter on the edge into it, its first child, the next child of the
--- same parent, and the code that ends here, when one does. The children of a node are a chain
--- in ascending letter order, from `first_child` through each `next_sibling`.
pub kind Node
  letter: Text
  first_child: Option[Int]
  next_sibling: Option[Int]
  code: Option[Text]

--- The nodes of a trie, in one flat list indexed by node. Node 0 is the root, so there is one.
pub kind Trie = List[Node] where it.len > 0

--- A trie that holds no code: the root alone.
pub empty_trie() -> Trie = [Node(letter: "", first_child: None, next_sibling: None, code: None)]

with_first_child(node: Node, child: Int) -> Node = Node(letter: node.letter,
  first_child: Some(child), next_sibling: node.next_sibling, code: node.code
)

with_next_sibling(node: Node, sibling: Int) -> Node = Node(letter: node.letter,
  first_child: node.first_child, next_sibling: Some(sibling), code: node.code
)

with_code(node: Node, code: Text) -> Node = Node(letter: node.letter, first_child: node.first_child,
  next_sibling: node.next_sibling, code: Some(code)
)

--- A new node for `letter`, with no child and no code, followed by `next`. It gives its index.
add_node(edit trie: Trie, letter: Text, next: Option[Int]) -> Int
  ensures result == old(trie).len and trie.len == old(trie).len + 1
=
  const made = trie.len
  trie = trie.append(item: Node(letter, first_child: None, next_sibling: next, code: None))
  made

--- Links a new node for `letter` in as the first child of `parent`, whose node is `above`, ahead
--- of `next`. It gives the new node's index.
link_below(edit trie: Trie, parent: Int, above: Node, letter: Text, next: Option[Int]) -> Int
  requires 0 <= parent and parent < trie.len
  ensures 0 <= result and result < trie.len and trie.len == old(trie).len + 1
=
  const made = add_node(edit trie, letter, next)
  edit trie.set(index: parent, item: with_first_child(above, child: made))
  made

--- Links a new node for `letter` in right after `previous`, whose node is `before`, ahead of
--- `next`. It gives the new node's index.
link_after(edit trie: Trie, previous: Int, before: Node, letter: Text, next: Option[Int]) -> Int
  requires 0 <= previous and previous < trie.len
  ensures 0 <= result and result < trie.len and trie.len == old(trie).len + 1
=
  const made = add_node(edit trie, letter, next)
  edit trie.set(index: previous, item: with_next_sibling(before, sibling: made))
  made

--- The node for `letter` in the chain of children after `previous`, whose letter is below
--- `letter`. When the chain has none, a new node is linked in at its place in letter order.
child_after(edit trie: Trie, previous: Int, letter: Text) -> Int
  requires 0 <= previous and previous < trie.len
  ensures 0 <= result and result < trie.len and trie.len >= old(trie).len and trie.len <= old(trie).len + 1
=
  when trie.at(index: previous)
    is Some(before) ->
      when before.next_sibling
        is Some(following) ->
          when trie.at(index: following)
            is Some(next) ->
              if next.letter == letter
                following
              else if letter < next.letter
                link_after(edit trie, previous, before, letter, next: Some(following))
              else
                child_after(edit trie, previous: following, letter)
            -- Every link names a node made before it, so this arm does not run: were a link to
            -- name no node, the new node would end the chain in its place.
            is None ->
              link_after(edit trie, previous, before, letter, next: None)
        is None ->
          link_after(edit trie, previous, before, letter, next: None)
    -- `requires` keeps `previous` inside the trie, so `at` answers `Some`: the verifier knows this
    -- arm cannot run.
    is None -> previous

--- The child of `parent` for `letter`. When there is none, a new node is linked in at its place
--- in letter order.
child_for(edit trie: Trie, parent: Int, letter: Text) -> Int
  requires 0 <= parent and parent < trie.len
  ensures 0 <= result and result < trie.len and trie.len >= old(trie).len and trie.len <= old(trie).len + 1
=
  when trie.at(index: parent)
    is Some(above) ->
      when above.first_child
        is Some(head) ->
          when trie.at(index: head)
            is Some(first) ->
              if first.letter == letter
                head
              else if letter < first.letter
                link_below(edit trie, parent, above, letter, next: Some(head))
              else
                child_after(edit trie, previous: head, letter)
            -- As in `child_after`, a link always names a node, and this arm does not run.
            is None ->
              link_below(edit trie, parent, above, letter, next: None)
        is None ->
          link_below(edit trie, parent, above, letter, next: None)
    -- `requires` keeps `parent` inside the trie: the verifier knows this arm cannot run.
    is None -> parent

--- Stores `code` below `node`, whose path spells the letters of `code` before `position`.
place(edit trie: Trie, node: Int, letters: List[Text], position: Int, code: Text) -> Unit
  requires 0 <= node and node < trie.len and 0 <= position and position <= letters.len
  ensures trie.len >= old(trie).len and trie.len <= old(trie).len + letters.len - position
=
  when letters.at(index: position)
    is Some(letter) ->
      const child = child_for(edit trie, parent: node, letter)
      place(edit trie, node: child, letters, position: position + 1, code)
    is None ->
      when trie.at(index: node)
        is Some(last) ->
          edit trie.set(index: node, item: with_code(last, code))
        is None -> unit

--- Stores `code`. It adds one node for each letter past the longest prefix already stored.
pub insert(edit trie: Trie, code: Text) -> Unit
  ensures trie.len >= old(trie).len and trie.len <= old(trie).len + code.len
=
  place(edit trie, node: 0, letters: code.chars(), position: 0, code)

--- The node for `letter` in the chain that starts at `link`, which is in ascending letter order.
find_child(trie: Trie, link: Option[Int], letter: Text) -> Option[Int]
=
  when link
    is Some(index) ->
      when trie.at(index)
        is Some(candidate) ->
          if candidate.letter == letter
            Some(index)
          else if candidate.letter < letter
            find_child(trie, link: candidate.next_sibling, letter)
          else
            None
        is None -> None
    is None -> None

--- The node that `letters` from `position` on spell below `node`, when the trie has the path.
reach(trie: Trie, node: Int, letters: List[Text], position: Int) -> Option[Int]
=
  when letters.at(index: position)
    is Some(letter) ->
      when trie.at(index: node)
        is Some(here) ->
          when find_child(trie, link: here.first_child, letter)
            is Some(child) -> reach(trie, node: child, letters, position: position + 1)
            is None -> None
        is None -> None
    is None -> Some(node)

--- Whether `code` is stored, not only a prefix of a stored code.
pub holds(trie: Trie, code: Text) -> Bool
=
  when reach(trie, node: 0, letters: code.chars(), position: 0)
    is Some(node) ->
      when trie.at(index: node)
        is Some(found) -> found.code == Some(code)
        is None -> false
    is None -> false

--- `found`, with `code` after it when there is one.
kept(found: List[Text], code: Option[Text]) -> List[Text]
=
  when code
    is Some(stored) -> found.append(item: stored)
    is None -> found

--- Every code stored in the chain that starts at `link` and below it, in ascending order,
--- added after `found`.
collect(trie: Trie, link: Option[Int], found: List[Text]) -> List[Text]
=
  when link
    is Some(index) ->
      when trie.at(index)
        is Some(node) ->
          const here = kept(found, code: node.code)
          const below = collect(trie, link: node.first_child, found: here)
          collect(trie, link: node.next_sibling, found: below)
        is None -> found
    is None -> found

--- Every stored code that starts with `prefix`, in ascending order.
pub with_prefix(trie: Trie, prefix: Text) -> List[Text]
=
  when reach(trie, node: 0, letters: prefix.chars(), position: 0)
    is Some(node) ->
      when trie.at(index: node)
        is Some(top) -> collect(trie, link: top.first_child, found: kept([], code: top.code))
        is None -> []
    is None -> []

--- `codes`, stored in a new trie.
pub trie_of(codes: List[Text]) -> Trie
=
  var trie: Trie = empty_trie()
  for code in codes
    insert(edit trie, code)
  trie

pub main() -> Unit
  uses @console: Console[print]
=
  const codes = ["BLT-M8-040", "NUT-M8", "BLT-M6-020", "WSH-M8", "BLT-M8-030", "SCR-W4-030",
    "BLT-M10-050", "NUT-M6", "BLT-M6-030", "WSH-M6", "SCR-W4-040", "BLT-M8-060", "NUT-M10",
    "SCR-W5-050", "WSH-M10", "BLT-M10-080", "SCR-W5-060", "PIN-D3-020", "PIN-D4-030", "SCR-W4-025",
    "BLT-M12-100", "NUT-M12", "WSH-M12", "PIN-D3-030"
  ]
  const catalog = trie_of(codes)
  @console.print("{codes.len} codes in {catalog.len} nodes")
  for code in ["BLT-M8-040", "BLT-M8-045", "BLT-M8"]
    @console.print("{code} stored: {holds(catalog, code)}")
  for prefix in ["BLT-M8-", "BLT-M1", "SCR-W4", "PIN", "RVT"]
    @console.print("{prefix}: {with_prefix(catalog, prefix)}")

test "codes come out in ascending order, whatever order they went in"
  do with_prefix(trie_of(["NUT-M8", "NUT-M10", "NUT-M6"]), prefix: "NUT")
  expect result == ["NUT-M10", "NUT-M6", "NUT-M8"]

test "a prefix lists what a filter and the prelude's sort give, a stored prefix first"
  do with_prefix(trie_of(["BLT-M8-040", "BLT-M6-020", "BLT-M8-030", "NUT-M8", "BLT-M8"]),
    prefix: "BLT-M8"
  )
  expect result == sort(["BLT-M8-040", "BLT-M6-020", "BLT-M8-030", "NUT-M8",
      "BLT-M8"
    ].filter(keep: fn(code) -> code.starts_with(prefix: "BLT-M8")))
  expect result == ["BLT-M8", "BLT-M8-030", "BLT-M8-040"]

test "the empty prefix lists every code"
  do with_prefix(trie_of(["WSH-M8", "BLT-M6-020", "NUT-M8"]), prefix: "")
  expect result == ["BLT-M6-020", "NUT-M8", "WSH-M8"]

test "a prefix no code starts with lists nothing"
  do with_prefix(trie_of(["BLT-M6-020", "NUT-M8"]), prefix: "RVT")
  expect result == []

test "a prefix of a stored code is not itself stored"
  do holds(trie_of(["BLT-M8-040"]), code: "BLT-M8")
  expect result == false

test "a stored code is found"
  do holds(trie_of(["BLT-M8-040", "BLT-M8-030"]), code: "BLT-M8-030")
  expect result == true

test "a code past the end of a stored path is not found"
  do holds(trie_of(["NUT-M8"]), code: "NUT-M80")
  expect result == false

test "a code stored twice takes no new node"
  do trie_of(["SCR-W4-030", "SCR-W4-030"]).len
  expect result == trie_of(["SCR-W4-030"]).len

test "two codes that share 8 letters take the root, 8 shared nodes and 2 of their own each"
  do trie_of(["PIN-D3-020", "PIN-D3-030"]).len
  expect result == 13
```

`una run .` prints:

```text include="program/expected/output.txt"
24 codes in 93 nodes
BLT-M8-040 stored: true
BLT-M8-045 stored: false
BLT-M8 stored: false
BLT-M8-: ["BLT-M8-030", "BLT-M8-040", "BLT-M8-060"]
BLT-M1: ["BLT-M10-050", "BLT-M10-080", "BLT-M12-100"]
SCR-W4: ["SCR-W4-025", "SCR-W4-030", "SCR-W4-040"]
PIN: ["PIN-D3-020", "PIN-D3-030", "PIN-D4-030"]
RVT: []
```

Points worth reading in it:

- 24 codes take 93 nodes, against 215 letters in all: the shared starts are stored once.
- `BLT-M8` has a path in the trie, but no code ends there, so `holds` answers `false`. A trie must mark where a key ends; a path alone is only a prefix.
- The codes went in out of order, and every listing comes out ascending, from the order of the sibling chains alone. The order is that of `Text`, by scalar value, the same as `sort` and `Set` use, so `BLT-M10-050` sorts before `BLT-M6-020`: `1` is below `6`.
- `with_prefix` walks down the prefix with `reach`, which only reads, then collects the node's own code and every code below it. `collect` visits a node's children before its next sibling, which is what puts the codes in order.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test catalog "codes come out in ascending order, whatever order they went in" ... ok
test catalog "a prefix lists what a filter and the prelude's sort give, a stored prefix first" ... ok
test catalog "the empty prefix lists every code" ... ok
test catalog "a prefix no code starts with lists nothing" ... ok
test catalog "a prefix of a stored code is not itself stored" ... ok
test catalog "a stored code is found" ... ok
test catalog "a code past the end of a stored path is not found" ... ok
test catalog "a code stored twice takes no new node" ... ok
test catalog "two codes that share 8 letters take the root, 8 shared nodes and 2 of their own each" ... ok

9 tests: 9 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| A trie always has its root | proven | The refinement `it.len > 0` of `Trie`, at `empty_trie` and at every update. |
| Every node the insertion steps to is inside the trie | proven | The `ensures` of `child_for`, `child_after`, `link_below`, `link_after` and `add_node`, and the `requires` of `place` at each recursive call. |
| Every write into the trie is inside it | proven | The precondition of `set`, at its three calls. |
| Storing a code adds at most one node per letter | proven | The `ensures` of `insert`, from those of `place` and `child_for`. So a trie of codes with n letters in all has at most n + 1 nodes. |
| Every link names a node of the trie | by construction | Each link is the index `add_node` gave back, and no node is ever removed. No contract can say it, since a contract cannot speak of the values in a list. |
| Each chain of children is in ascending letter order | by construction | `child_for` and `child_after` link a new node in before the first sibling whose letter is greater. The order of every listing tests it. |
| `holds` answers `true` only for a stored code | by construction | It compares the code with the one stored at the node it reaches, which only `insert` writes. Three tests cover a stored code, a prefix and a longer code. |
| `with_prefix` lists exactly the stored codes with that prefix, in ascending order | tested | Four tests, one against a filter and the prelude's `sort`. An independent check in Python, outside this package, compared the listings, the answers of `holds` and the node count with its own on 20 random sets of 63 to 310 codes, and found no difference. |
| The insertion and the lookups end | not checked | Each recursion moves one letter on, or one sibling along a chain in letter order, but the verifier does not check that a recursion ends. |

Start the insertion at node 1, as if the root were counted from 1, and the package is refused:

```diff include="program..refused/1:src/catalog.una"
--- a/src/catalog.una
+++ b/src/catalog.una
@@ -128,7 +128,7 @@
 pub insert(edit trie: Trie, code: Text) -> Unit
   ensures trie.len >= old(trie).len and trie.len <= old(trie).len + code.len
 =
-  place(edit trie, node: 0, letters: code.chars(), position: 0, code)
+  place(edit trie, node: 1, letters: code.chars(), position: 0, code)
 
 --- The node for `letter` in the chain that starts at `link`, which is in ascending letter order.
 find_child(trie: Trie, link: Option[Int], letter: Text) -> Option[Int]
```

`una check .` answers with [U5001](/docs/errors/U5001/). The counterexample is a new trie, which holds the root alone, so node 1 does not exist:

```text include="refused/1/expected/rendered.txt"
[U5001] Error: precondition `0 <= 1 and 1 < trie.len and 0 <= 0 and 0 <= code.chars().len` of this call is refuted
     ╭─[ src/catalog.una:131:3 ]
     │
 114 │   requires 0 <= node and node < trie.len and 0 <= position and position <= letters.len
     │            ─────────────────────────────────────┬─────────────────────────────────────
     │                                                 ╰─────────────────────────────────────── requires clause
     │
 131 │   place(edit trie, node: 1, letters: code.chars(), position: 0, code)
     │   ─────────────────────────────────┬─────────────────────────────────
     │                                    ╰─────────────────────────────────── precondition `0 <= 1 and 1 < trie.len and 0 <= 0 and 0 <= code.chars().len` of this call is refuted
     │
     │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `0 <= 1 and 1 < trie.len and 0 <= 0 and 0 <= code.chars().len` does not hold
     │
     │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, 0 <= 1 and 1 < trie.len and 0 <= 0 and 0 <= code.chars().len) else fail <Variant>`
     │
     │ Note 1: obligation ob-428a21623937 (precondition) is refuted: 0 <= 1 and 1 < trie.len and 0 <= 0 and 0 <= code.chars().len
     │
     │ Note 2: counterexample: code = Text#0, code.len = 0, trie = List#0, trie.len = 1
     │
     │ Note 3: run `una explain U5001` for an explanation
─────╯
```

Mark the end of each code with an extra letter `$`, a common way to tell a stored code from a prefix, and the promise on the size breaks:

```diff include="program..refused/2:src/catalog.una"
--- a/src/catalog.una
+++ b/src/catalog.una
@@ -128,7 +128,7 @@
 pub insert(edit trie: Trie, code: Text) -> Unit
   ensures trie.len >= old(trie).len and trie.len <= old(trie).len + code.len
 =
-  place(edit trie, node: 0, letters: code.chars(), position: 0, code)
+  place(edit trie, node: 0, letters: "{code}$".chars(), position: 0, code)
 
 --- The node for `letter` in the chain that starts at `link`, which is in ascending letter order.
 find_child(trie: Trie, link: Option[Int], letter: Text) -> Option[Int]
```

`una check .` answers with [U5001](/docs/errors/U5001/): the empty code, of no letters, would add one node. Here the end of a code is marked in the node itself, by its `code` field, and the bound holds.

```text include="refused/2/expected/rendered.txt"
[U5001] Error: postcondition of `insert` is refuted
     ╭─[ src/catalog.una:131:3 ]
     │
 129 │   ensures trie.len >= old(trie).len and trie.len <= old(trie).len + code.len
     │           ─────────────────────────────────┬────────────────────────────────
     │                                            ╰────────────────────────────────── ensures clause
     │
 131 │   place(edit trie, node: 0, letters: "{code}$".chars(), position: 0, code)
     │   ────────────────────────────────────┬───────────────────────────────────
     │                                       ╰───────────────────────────────────── postcondition of `insert` is refuted
     │
     │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `trie.len >= old(trie).len and trie.len <= old(trie).len + code.len` holds
     │
     │ Help 2: repair 2: adjust the `ensures` clause
     │
     │ Note 1: obligation ob-619571dcd099 (postcondition) is refuted: trie.len >= old(trie).len and trie.len <= old(trie).len + code.len
     │
     │ Note 2: counterexample: code = Text#0, code.len = 0, trie = List#0, trie.len = 2
     │
     │ Note 3: run `una explain U5001` for an explanation
─────╯
```

Drop the type from the `var` of `trie_of`, and the loop no longer knows the trie has its root:

```diff include="program..refused/3:src/catalog.una"
--- a/src/catalog.una
+++ b/src/catalog.una
@@ -203,7 +203,7 @@
 --- `codes`, stored in a new trie.
 pub trie_of(codes: List[Text]) -> Trie
 =
-  var trie: Trie = empty_trie()
+  var trie = empty_trie()
   for code in codes
     insert(edit trie, code)
   trie
```

A loop forgets every fact about what it updates, except what the type of the binding states. Without `Trie`, `una check .` cannot prove that the root is still there, and answers with [U5002](/docs/errors/U5002/) at the call of `insert` and at the result:

```text include="refused/3/expected/rendered.txt"
[U5002] Error: refinement `result.len > 0` could not be proven (the loop forgets every fact about the list `trie` but the refinements of its type, and its length when the loop only `set`s its elements, so the counterexample sets `trie` freely; guard the use with an `if`, or move the update into a helper with an `edit` parameter whose `ensures` states what the use needs)
     ╭─[ src/catalog.una:204:5 ]
     │
  13 │ pub kind Trie = List[Node] where it.len > 0
     │                                  ─────┬────
     │                                       ╰────── where clause
     │
 204 │ pub trie_of(codes: List[Text]) -> Trie
     │     ───┬───
     │        ╰───── refinement `result.len > 0` could not be proven (the loop forgets every fact about the list `trie` but the refinements of its type, and its length when the loop only `set`s its elements, so the counterexample sets `trie` freely; guard the use with an `if`, or move the update into a helper with an `edit` parameter whose `ensures` states what the use needs)
     │
     │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `result.len > 0` does not hold
     │
     │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, result.len > 0) else fail <Variant>`
     │
     │ Note 1: obligation ob-a06eae5265c7 (refinement) is unknown: result.len > 0
     │
     │ Note 2: run `una explain U5002` for an explanation
─────╯
[U5002] Error: refinement `trie.len > 0` could not be proven (the loop forgets every fact about the list `trie` but the refinements of its type, and its length when the loop only `set`s its elements, so the counterexample sets `trie` freely; guard the use with an `if`, or move the update into a helper with an `edit` parameter whose `ensures` states what the use needs)
     ╭─[ src/catalog.una:208:17 ]
     │
  13 │ pub kind Trie = List[Node] where it.len > 0
     │                                  ─────┬────
     │                                       ╰────── where clause
     │
 208 │     insert(edit trie, code)
     │                 ──┬─
     │                   ╰─── refinement `trie.len > 0` could not be proven (the loop forgets every fact about the list `trie` but the refinements of its type, and its length when the loop only `set`s its elements, so the counterexample sets `trie` freely; guard the use with an `if`, or move the update into a helper with an `edit` parameter whose `ensures` states what the use needs)
     │
     │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `trie.len > 0` does not hold
     │
     │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, trie.len > 0) else fail <Variant>`
     │
     │ Note 1: obligation ob-5dd6fca0e122 (refinement) is unknown: trie.len > 0
     │
     │ Note 2: run `una explain U5002` for an explanation
─────╯
```

## What it replaces elsewhere

A trie elsewhere is most often a tree of objects, each node with a map or an array of child pointers, and its invariants, that every pointer is valid and that siblings are in order, are comments. Here the nodes are records in one list and a link is an index, so a link out of range is a question the verifier can ask at each write, and every write is proven inside the list. What it cannot ask is what the values in the list are, so the order of siblings and the validity of a stored link stay by construction, and the tests and the random check cover them.

## Limits

- **Cost.** With L the length of a code, P the length of a prefix and σ the most children a node has, an insertion and a lookup take O(L × σ) letter comparisons, and a listing takes O(P × σ + S), where S is the number of nodes below the prefix, at most the letters of the codes listed. For a fixed alphabet, as here (`A` to `Z`, `0` to `9` and `-`, so σ is at most 37), that is O(L) and O(P + S). The space is at most one node per letter stored, which is proven. No contract states the time.
- **Building in una 0.5.5.** Inserting a code changes the list of nodes more than once: it adds a node and rewrites the link to it. In una 0.5.5, a list changed twice in one turn of a loop is copied in full at the second change, an open issue of the engine, so building a trie of n codes costs O(n × nodes) there, not O(n × L). Measured with `una run` on a loaded machine, building took 0.25 s for 1,000 random codes (2,202 nodes), 1.3 s for 4,000 (7,279 nodes) and 13 s for 16,000 (23,233 nodes). Lookups and listings only read, and do not copy.
- **Long chains.** The chain of children costs O(σ) at each letter. For a large alphabet, such as all of Unicode, a `Map[Text, Int]` of children in each node would cost O(log σ) instead; it is not used here because a map held in a list element is copied when it changes in una 0.5.5.
- **Compression.** A listing visits every node below the prefix, about one per letter of each result. A radix tree, which merges a chain of single children into one node, visits at most about two nodes per result, so a listing costs O(P + K) for K results. It also takes less space when codes have long private tails. This entry keeps one letter per node, so that each step stays one comparison.
- **A sorted set is often enough.** For a catalog of a few thousand codes that changes rarely, a `Set[Text]` from `std.collections` answers the same prefix question with `between(low: prefix, high: ...)`, given a `high` just above every code with that prefix, such as the prefix followed by a letter above any the codes use, in O(log n + K). It needs no code of its own. A trie earns its place when the keys share long starts, when the lookups go one letter at a time as a person types, or when the alphabet is small and the set is large.
- **No removal.** This trie only grows. Removing a code would clear its mark, and then free the nodes that lead to no other code, with a list of free nodes to reuse.
- **Termination is not proven,** as for every recursion: the verifier checks no measure for one.
