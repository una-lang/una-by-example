---
pattern: 1
title: Quorum reads and writes
summary: A value is kept on several replicas, some of them may be down, and a read must still see the latest write.
editions: ["0.5"]
codes: [U5001]
---

# Quorum reads and writes

Sizes of quorums whose rule, R + W > N, is the refinement of a kind, so a cluster with sizes that let a read miss a write is refused before it runs.

## The problem

A shop keeps its prices on five replicas, so that it keeps working when a machine fails. A write cannot wait for all five, since one may be down; a read cannot ask all five either. So a write waits for some of them to acknowledge, and a read asks some of them and keeps the newest answer. The two numbers must be chosen so that every read asks at least one replica that has the latest write. Chosen wrong, say two for a write and three for a read, a read can ask only the three that missed the write, and return an old price while every replica is up.

## How it works

Quorum reads and writes keep a value on N replicas and ask only some of them each time. A write must be acknowledged by W replicas and a read must be answered by R, and the read keeps the copy with the highest version. When R + W is more than N, every read quorum shares at least one replica with every write quorum, so a read sees the latest write that passed, while up to N minus the larger of R and W replicas are down. Reach for it when a store must keep working through the loss of a few machines without a single leader on the path of every read. When every write can go through one leader, a lease on that role gives a simpler order ([Leader lease with fencing tokens](/patterns/distributed/leader-lease/)), and concurrent writers need versions that are ordered, as in [Logical clocks](/patterns/distributed/logical-clocks/).

The run of this entry, on five replicas with a write and a read of three each, writes version 2 with replicas 3 and 4 down, then reads with replicas 0 and 1 down:

```mermaid
sequenceDiagram
    accTitle: A write of version 2 reaches replicas 0, 1 and 2 and passes with 3 of 3 needed, then a read cannot reach 0 or 1, asks 2, 3 and 4, and keeps version 2 from replica 2, and a read that reaches only 3 and 4 fails
    participant C as client
    participant R0 as replica 0
    participant R1 as replica 1
    participant R2 as replica 2
    participant R3 as replica 3
    participant R4 as replica 4
    Note over C,R4: after the first write, every replica holds price=10, version 1
    C->>R0: write price=12, version 2
    C->>R1: write price=12, version 2
    C->>R2: write price=12, version 2
    C-xR3: write, unreachable
    C-xR4: write, unreachable
    Note right of C: 3 acknowledged, at least 3 needed, the write passes
    C-xR0: read, unreachable
    C-xR1: read, unreachable
    C->>R2: read
    R2-->>C: price=12, version 2
    C->>R3: read
    R3-->>C: price=10, version 1
    C->>R4: read
    R4-->>C: price=10, version 1
    Note right of C: 3 answered, the read keeps version 2, the newest
    C-xR0: read, unreachable
    C-xR1: read, unreachable
    C-xR2: read, unreachable
    C->>R3: read
    R3-->>C: price=10, version 1
    C->>R4: read
    R4-->>C: price=10, version 1
    Note right of C: 2 answered, at least 3 needed, the read fails with TooFew
```

The replicas here are one list that the client owns, and the network only decides which of them a call reaches, so a write and a read are loops over that list, not messages between machines.

## Una's form

The sizes are a record, and the sizes that work are a refined kind of it ([Kinds](/learn/kinds/), [Contracts](/learn/contracts/)). Every value of `Quorum` carries the rule, as an obligation where it is built:

```una include="program/src/replicas.una#Sizes..Quorum"
--- The sizes of a replicated store: `n` replicas, a write that `w` of them must acknowledge,
--- and a read that `r` of them must answer.
pub kind Sizes
  n: Int
  w: Int
  r: Int

--- Sizes whose quorums work. A read quorum and a write quorum together hold more replicas than
--- there are, so they share one; two write quorums share one too.
pub kind Quorum = Sizes where it.w <= it.n and it.r <= it.n and it.r + it.w > it.n and 2 * it.w > it.n
```

Two functions state what the rule buys, and the verifier proves both from the refinement alone, in linear arithmetic: that R + W − N, the least overlap that counting gives, is at least 1, and how many replicas may be down while both quorums are still reached. The counting itself, that two such sets share that many replicas, is not checked; see the table:

```una include="program/src/replicas.una#overlap..tolerated"
--- By counting, the fewest replicas a read quorum shares with a write quorum: r of n and w of n
--- leave at most n - r replicas outside the read, so at least w - (n - r) of the write are in it.
pub overlap(q: Quorum) -> Int
  ensures result >= 1
=
  q.r + q.w - q.n

--- How many replicas may be down while a read and a write still reach their quorums.
pub tolerated(q: Quorum) -> Int
  ensures result >= 0
  ensures result + q.r <= q.n and result + q.w <= q.n
=
  q.n - max(q.r, b: q.w)
```

The network is a capability, and a stand-in for it is a handler written in Una that leaves some replicas out ([Capabilities](/learn/capabilities/)). A read requires a copy for each of the N replicas, as a write does, so a replica missing from the list cannot be counted as an answer: the `None` arm of the read calls `outside`, whose `requires false` the verifier must show is never reached. A write or a read that does not reach its quorum fails, and the caller handles it as any failure ([Failure](/learn/failure/)). What makes the form Una's own is that the sizes cannot be chosen wrong: the arithmetic every quorum system relies on is a type, checked where the sizes are written.

## The program

```una title="program/src/replicas.una" verified="check, run, test" include="program/src/replicas.una"
module replicas

--- The sizes of a replicated store: `n` replicas, a write that `w` of them must acknowledge,
--- and a read that `r` of them must answer.
pub kind Sizes
  n: Int
  w: Int
  r: Int

--- Sizes whose quorums work. A read quorum and a write quorum together hold more replicas than
--- there are, so they share one; two write quorums share one too.
pub kind Quorum = Sizes where it.w <= it.n and it.r <= it.n and it.r + it.w > it.n and 2 * it.w > it.n

--- By counting, the fewest replicas a read quorum shares with a write quorum: r of n and w of n
--- leave at most n - r replicas outside the read, so at least w - (n - r) of the write are in it.
pub overlap(q: Quorum) -> Int
  ensures result >= 1
=
  q.r + q.w - q.n

--- How many replicas may be down while a read and a write still reach their quorums.
pub tolerated(q: Quorum) -> Int
  ensures result >= 0
  ensures result + q.r <= q.n and result + q.w <= q.n
=
  q.n - max(q.r, b: q.w)

--- The cluster of this page: five replicas, three for a write and three for a read.
pub five() -> Quorum
  ensures result.n == 5
=
  Sizes(n: 5, w: 3, r: 3)

--- A value as a replica keeps it, with the version its writer gave it.
pub kind Versioned
  value: Text
  version: Nat

--- What a replica holds before any write.
pub unwritten() -> Versioned = Versioned(value: "", version: 0)

--- The newer of two copies: the one a read keeps.
pub newest(a: Versioned, b: Versioned) -> Versioned
  ensures result.version >= a.version and result.version >= b.version
  ensures result == a or result == b
=
  if b.version > a.version then b else a

--- `count` replicas, none written yet.
copies(count: Nat) -> List[Versioned]
  ensures result.len == count
=
  if count == 0 then [] else copies(count - 1).append(item: unwritten())

--- The replicas of `q`, none written yet.
pub blank(q: Quorum) -> List[Versioned]
  ensures result.len == q.n
=
  copies(q.n)

--- How a call to a replica fails.
pub kind LinkError = | Unreachable

--- The network between the client and the replicas: each call reaches one replica, or fails.
pub capability Links
  op reach(replica: Int) -> Unit
    fails LinkError

--- Why a read or a write did not reach its quorum.
pub kind QuorumError = | TooFew

--- Sends `entry` to every replica the network reaches, and gives how many have it. It passes
--- only when at least `w` do; a replica it cannot reach keeps its older copy.
pub write(entry: Versioned, q: Quorum, edit replicas: List[Versioned]) -> Int
  requires replicas.len == q.n
  ensures result >= q.w
  ensures replicas.len == old(replicas).len
  uses @links: Links[reach]
  fails QuorumError
=
  var acked = 0
  for replica in 0..<q.n
    const reached = attempt @links.reach(replica)
    if reached is Ok
      edit replicas.set(index: replica, item: entry)
      acked = acked + 1
  if acked < q.w
    fail TooFew
  acked

--- A replica outside the list. No call reaches it: `read` requires a copy for each of the `n`
--- replicas and asks only those, so the verifier refutes any index past the end.
outside(replica: Int) -> Versioned
  requires false
=
  unwritten()

--- Asks the replicas the network reaches, in order, until `r` have answered, and keeps the
--- newest copy among their answers. It fails when fewer than `r` answer.
pub read(q: Quorum, replicas: List[Versioned]) -> Versioned
  requires replicas.len == q.n
  uses @links: Links[reach]
  fails QuorumError
=
  var answered = 0
  var kept: Option[Versioned] = None
  for replica in 0..<q.n
    if answered < q.r
      const reached = attempt @links.reach(replica)
      if reached is Ok
        const copy = when replicas.at(index: replica)
          is Some(held) -> held
          is None -> outside(replica)
        kept = when kept
          is Some(earlier) -> Some(newest(earlier, b: copy))
          is None -> Some(copy)
        answered = answered + 1
  if answered < q.r
    fail TooFew
  when kept
    is Some(newer) -> newer
    is None -> fail TooFew

--- A stand-in for the network: the replicas of `down` do not answer, the others do.
pub handler cut(down: List[Int]) for Links
  op reach(replica) =
    if down.contains(item: replica)
      fail Unreachable
    else
      unit

--- Writes `entry` to the five replicas of `five`, none written before, and gives how many
--- acknowledged.
pub first_write(entry: Versioned) -> Int
  uses @links: Links[reach]
  fails QuorumError
=
  const q = five()
  var replicas = blank(q)
  const acked = write(entry, q: q, edit replicas)
    if error pass
  acked

--- Every set of at most two replicas out of `n`: none, each one, and each pair.
pub outages(n: Int) -> List[List[Int]]
=
  var sets: List[List[Int]] = [[]]
  for low in 0..<n
    for high in low..<n
      sets = sets.append(item: if low == high then [low] else [low, high])
  sets

--- One round: a first version written with every replica up, a second with `on_write` down,
--- then a read with `on_read` down. True when the read gives the second version; a write that
--- misses its quorum fails the round.
round(q: Quorum, on_write: List[Int], on_read: List[Int]) -> Bool
  fails QuorumError
=
  const first = Versioned(value: "first", version: 1)
  const second = Versioned(value: "second", version: 2)
  var replicas = blank(q)
  const one = write(first, q: q, edit replicas) with @links = cut(down: [])
    if error pass
  const two = write(second, q: q, edit replicas) with @links = cut(down: on_write)
    if error pass
  const seen = attempt read(q, replicas: replicas) with @links = cut(down: on_read)
  one >= q.w and two >= q.w and seen == Ok(second)

--- How many rounds read the second version, over every outage on write and every outage on
--- read of at most two replicas. A round that fails does not count.
pub rounds_seen(q: Quorum) -> Int
=
  var seen = 0
  for on_write in outages(q.n)
    for on_read in outages(q.n)
      const outcome = attempt round(q, on_write: on_write, on_read: on_read)
      if outcome == Ok(true)
        seen = seen + 1
  seen

--- The versions the replicas hold, in order.
versions(replicas: List[Versioned]) -> List[Int] = replicas.map(each: fn(kept) -> kept.version)

--- What a read came to, in words.
answer(outcome: Result[Versioned, QuorumError]) -> Text
=
  when outcome
    is Ok(kept) -> "{kept.value}, version {kept.version}"
    is Err(failure) -> "fails, too few replicas answered"

--- Two writes and two reads on five replicas, with some of them down, then every round.
pub main() -> Unit
  uses @console: Console[print]
=
  const q = five()
  @console.print("{q.n} replicas, a write needs {q.w}, a read needs {q.r}")
  @console.print("a read meets a write on {overlap(q)} replica at least; {tolerated(q)} may be down")
  var replicas = blank(q)
  const first = write(Versioned(value: "price=10", version: 1), q: q,
    edit replicas
  ) with @links = cut(down: [])
    if error use 0
  @console.print("write price=10, none down: {first} acknowledged, versions {versions(replicas)}")
  const second = write(Versioned(value: "price=12", version: 2), q: q,
    edit replicas
  ) with @links = cut(down: [3, 4])
    if error use 0
  @console.print("write price=12, 3 and 4 down: {second} acknowledged, versions {versions(replicas)}")
  const seen = attempt read(q, replicas: replicas) with @links = cut(down: [0, 1])
  @console.print("read, 0 and 1 down: {answer(seen)}")
  const lost = attempt read(q, replicas: replicas) with @links = cut(down: [0, 1, 2])
  @console.print("read, 0, 1 and 2 down: {answer(lost)}")
  const count = outages(q.n).len
  @console.print("{rounds_seen(q)} of {count * count} rounds with up to 2 down read the newest write")

test "with up to two replicas down on write and on read, every read gives the newest write"
  do rounds_seen(five())
  expect result == 256

test "a read with three of five replicas down fails"
  given @links = cut(down: [0, 1, 2])
  do read(five(), replicas: blank(five()))
  expect fails TooFew

test "a write with three of five replicas down fails"
  given @links = cut(down: [2, 3, 4])
  do first_write(Versioned(value: "price=10", version: 1))
  expect fails TooFew

test "a write with two of five replicas down passes on the other three"
  given @links = cut(down: [0, 4])
  do first_write(Versioned(value: "price=10", version: 1))
  expect result == 3

test "a read keeps the newest copy among those that answer"
  given @links = cut(down: [0])
  do read(five(),
    replicas: [Versioned(value: "price=15", version: 4), Versioned(value: "price=10", version: 1),
      Versioned(value: "price=12", version: 3), Versioned(value: "price=11", version: 2),
      Versioned(value: "price=10", version: 1)
    ]
  )
  expect result == Versioned(value: "price=12", version: 3)
```

`una run .` prints:

```text include="program/expected/output.txt"
5 replicas, a write needs 3, a read needs 3
a read meets a write on 1 replica at least; 2 may be down
write price=10, none down: 5 acknowledged, versions [1, 1, 1, 1, 1]
write price=12, 3 and 4 down: 3 acknowledged, versions [2, 2, 2, 1, 1]
read, 0 and 1 down: price=12, version 2
read, 0, 1 and 2 down: fails, too few replicas answered
256 of 256 rounds with up to 2 down read the newest write
```

Three things to read in it:

- The second write reaches only replicas 0, 1 and 2, the quorum, and 3 and 4 keep the first price. The read then cannot reach 0 or 1, and asks 2, 3 and 4. Two of them answer with the old price, and replica 2, the one the two quorums share, gives the new one; the read keeps the newest.
- With three replicas down, a read fails rather than answer with what fewer than three replicas hold.
- The last line plays every round: each outage of at most two replicas on the write, against each outage of at most two on the read. Every round reads the newest write.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test replicas "with up to two replicas down on write and on read, every read gives the newest write" ... ok
test replicas "a read with three of five replicas down fails" ... ok
test replicas "a write with three of five replicas down fails" ... ok
test replicas "a write with two of five replicas down passes on the other three" ... ok
test replicas "a read keeps the newest copy among those that answer" ... ok

5 tests: 5 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| Every quorum's sizes satisfy R + W > N and 2W > N, with W and R at most N | proven | The refinement of `Quorum`, an obligation where `five` builds one. |
| R + W - N, the replicas a read quorum and a write quorum share at least, is 1 or more | proven | The `ensures` of `overlap`. |
| Two sets of R and W replicas out of N share at least R + W - N of them | not checked | Counting over sets, which the program relies on and no tool states. The rounds below test it for five replicas. |
| Up to N - max(R, W) replicas may be down, and both quorums are still reached | proven | The `ensures` of `tolerated`. |
| A write that passes reached at least W replicas, and keeps their number | proven | The `ensures` of `write`. |
| A read takes every answer from a replica in the list, never a default for one the list lacks | proven | The `requires` of `read`, a copy for each of the N replicas, which the length `ensures` of `write` carries to every read after a write. The `None` arm calls `outside`, whose `requires false` is refuted for any index past the end, as `refused/3` shows. |
| Of two copies, `newest` keeps the one with the higher version | proven | The `ensures` of `newest`. |
| A read keeps the newest copy among the answers | by construction | The loop of `read` passes each answer through `newest`. A read with no answer would fail on its last `None` arm, which R of at least 1 keeps from running; that is not proven, since the loop's count is not tied to `kept`. |
| With at most two of five replicas down on write and on read, every read gives the newest write | tested | All 256 rounds of `rounds_seen`, and four more tests. |
| Versions grow with each write | assumed | One writer gives them here. Several writers need versions that are ordered: each reads the highest version from a read quorum, which R + W > N lets it find, and writes the next one, with ties broken by the writer. 2W > N keeps two conflicting writes from both reaching a quorum, but only when the replica they share refuses the second. |
| A replica that acknowledged a write keeps it | assumed | A fact about the replicas' disks. |

Sizes that break the rule are refused where they are written. Here a write waits for two replicas instead of three:

```diff include="program..refused/1:src/replicas.una"
--- a/src/replicas.una
+++ b/src/replicas.una
@@ -29,7 +29,7 @@
 pub five() -> Quorum
   ensures result.n == 5
 =
-  Sizes(n: 5, w: 3, r: 3)
+  Sizes(n: 5, w: 2, r: 3)
 
 --- A value as a replica keeps it, with the version its writer gave it.
 pub kind Versioned
```

`una check .` answers with [U5001](/docs/errors/U5001/): with N = 5, W = 2 and R = 3, a read of three can miss both replicas of a write.

```text include="refused/1/expected/rendered.txt"
[U5001] Error: refinement `result.w <= result.n and result.r <= result.n and result.r + result.w > result.n and 2 * result.w > result.n` is refuted
    ╭─[ src/replicas.una:32:3 ]
    │
 12 │ pub kind Quorum = Sizes where it.w <= it.n and it.r <= it.n and it.r + it.w > it.n and 2 * it.w > it.n
    │                               ────────────────────────────────────┬───────────────────────────────────
    │                                                                   ╰───────────────────────────────────── where clause
    │
 32 │   Sizes(n: 5, w: 2, r: 3)
    │   ───────────┬───────────
    │              ╰───────────── refinement `result.w <= result.n and result.r <= result.n and result.r + result.w > result.n and 2 * result.w > result.n` is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `result.w <= result.n and result.r <= result.n and result.r + result.w > result.n and 2 * result.w > result.n` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, result.w <= result.n and result.r <= result.n and result.r + result.w > result.n and 2 * result.w > result.n) else fail <Variant>`
    │
    │ Note 1: obligation ob-9106f6a8b9d4 (refinement) is refuted: result.w <= result.n and result.r <= result.n and result.r + result.w > result.n and 2 * result.w > result.n
    │
    │ Note 2: counterexample: result = Sizes#0, result.n = 5, result.r = 3, result.w = 2
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

A count of the failures tolerated that takes the smaller quorum is refused too:

```diff include="program..refused/2:src/replicas.una"
--- a/src/replicas.una
+++ b/src/replicas.una
@@ -23,7 +23,7 @@
   ensures result >= 0
   ensures result + q.r <= q.n and result + q.w <= q.n
 =
-  q.n - max(q.r, b: q.w)
+  q.n - min(q.r, b: q.w)
 
 --- The cluster of this page: five replicas, three for a write and three for a read.
 pub five() -> Quorum
```

`una check .` answers with [U5001](/docs/errors/U5001/): with three replicas, a read of three and a write of two, it would allow one replica down, and then no read could reach three.

```text include="refused/2/expected/rendered.txt"
[U5001] Error: postcondition of `tolerated` is refuted
    ╭─[ src/replicas.una:26:3 ]
    │
 24 │   ensures result + q.r <= q.n and result + q.w <= q.n
    │           ─────────────────────┬─────────────────────
    │                                ╰─────────────────────── ensures clause
    │
 26 │   q.n - min(q.r, b: q.w)
    │   ───────────┬──────────
    │              ╰──────────── postcondition of `tolerated` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `result + q.r <= q.n and result + q.w <= q.n` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-59fb80eee181 (postcondition) is refuted: result + q.r <= q.n and result + q.w <= q.n
    │
    │ Note 2: counterexample: q = Sizes#0, q.n = 3, q.r = 3, q.w = 2, result = 1
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

A read that takes its copies one place too far along the list is refused too:

```diff include="program..refused/3:src/replicas.una"
--- a/src/replicas.una
+++ b/src/replicas.una
@@ -108,7 +108,7 @@
     if answered < q.r
       const reached = attempt @links.reach(replica)
       if reached is Ok
-        const copy = when replicas.at(index: replica)
+        const copy = when replicas.at(index: replica + 1)
           is Some(held) -> held
           is None -> outside(replica)
         kept = when kept
```

`una check .` answers with [U5001](/docs/errors/U5001/): the last replica a read asks has no copy after it, so the `None` arm, and the call to `outside`, can be reached.

```text include="refused/3/expected/rendered.txt"
[U5001] Error: precondition `false` of this call is refuted
     ╭─[ src/replicas.una:113:22 ]
     │
  94 │   requires false
     │            ──┬──
     │              ╰──── requires clause
     │
 113 │           is None -> outside(replica)
     │                      ────────┬───────
     │                              ╰───────── precondition `false` of this call is refuted
     │
     │ Note 1: obligation ob-eee4ddd31560 (precondition) is refuted: false
     │
     │ Note 2: run `una explain U5001` for an explanation
─────╯
```

## What it replaces elsewhere

Elsewhere R, W and N are settings of a replicated store, often per request, and the rule R + W > N is in the store's documentation. A setting that breaks it is accepted, and shows up as a stale read under load, or never.

In Una the sizes are a value of a refined kind, so sizes that break the rule are a compile-time error with the sizes that show it. A store that takes them from a file would check them once, with `checked`, where they are read ([Failure](/learn/failure/)), and every function after that receives a `Quorum` and needs no check.

## Limits

- The verifier proves the arithmetic of the sizes. That a read quorum shares a replica with a write quorum is counting over sets, and the program relies on it without a proof.
- A write that fails here leaves every replica as it was, since a failed call leaves its `edit` argument unchanged. A real write that reaches fewer than W replicas leaves the new value on some of them, and a later read may or may not see it.
- One writer gives the versions. Concurrent writers, repair of stale replicas and sloppy quorums are not shown.
- The replicas live in one list that one loop owns, and the network only decides which of them answer. A real replica is another machine, and what it stores is assumed.
- The rounds cover five replicas with at most two down. Other sizes rely on the proof of the sizes and on counting, not on a test.
