---
pattern: 1
title: Leader lease with fencing tokens
summary: One node at a time may act as leader, and a leader that stalls past its lease must not overwrite the work of the one after it.
editions: ["0.5"]
codes: [U5001]
---

# Leader lease with fencing tokens

A lease that ends at a set time, a token that grows with every grant, and a storage that refuses a token lower than one it has seen, each stated as a contract the verifier proves (design by contract).

## The problem

Two nodes of a service can both write an account's balance, and only one at a time should. A lock service hands out a lease: the node that holds it leads for three seconds, renews it while it works, and loses it if it stops renewing. Then a node stalls, for a long pause or a slow disk. Its lease ends, the other node takes over and writes, and the first one wakes up still sure that it leads. Its next write would undo the new leader's. The lease alone cannot stop it, since the stalled node cannot know how long it was gone. The storage has to tell the two writes apart.

## How it works

A leader lease lets one node at a time act as leader: a lock service grants the role for a set time, and the holder renews it while it works. A node that stops renewing loses the lease when the time is up, and another node may take it. A lease alone is not enough, since a node that stalls cannot tell that its lease ended while it was gone. So each grant carries a fencing token, a number one above the last, and the storage refuses any write whose token is lower than one it has already seen. Reach for it when a single writer must own a resource and nodes can pause or lose contact; when the storage can check a version on every write by itself, a conditional write on that version may be enough without a leader.

The schedule of this entry plays two nodes, the lock service's lease and the storage in order of time:

```mermaid
sequenceDiagram
    accTitle: Node 1 takes the lease with token 1 and writes, stalls past the end of its lease, node 2 takes the lease with token 2 and writes, and the storage refuses the late write of node 1 with token 1
    participant A as node-1
    participant L as lease
    participant B as node-2
    participant S as storage
    A->>L: acquire at 0 ms
    L-->>A: granted, token 1, until 3000 ms
    B->>L: acquire at 500 ms
    L-->>B: refused, node-1 holds it until 3000 ms
    A->>S: write balance=100 with token 1 at 1000 ms
    S-->>A: stored, fence is now 1
    A->>L: renew at 2000 ms
    L-->>A: renewed, token 1, until 5000 ms
    Note over A: stalls past 5000 ms
    B->>L: acquire at 5500 ms
    L-->>B: granted, token 2, until 8500 ms
    B->>S: write balance=80 with token 2 at 6000 ms
    S-->>B: stored, fence is now 2
    A->>S: write balance=120 with token 1 at 6500 ms
    S-->>A: refused, token 1 is below fence 2
    A->>L: renew at 7000 ms
    L-->>A: refused, node-2 holds it with token 2
    B->>L: renew at 7500 ms
    L-->>B: renewed, token 2, until 10500 ms
```

Here the lease, the storage and both nodes are steps of one loop with one clock, where a real lock service and storage are separate machines reached over a network.

## Una's form

A lease is a value of a kind of its own: its holder, an `Option` that is `None` before the first grant, its token, and the time it ends, a `Moment`: milliseconds, a unit the checker keeps apart from plain numbers. The lease's length, `term`, is a `Delay` in the same unit ([Kinds](/learn/kinds/), and `std.time` in [Loops](/learn/loops/#a-time-limit-for-each-turn-for-ever-within)). Granting it and renewing it are functions that take it as an `edit` parameter, and their contracts say what a grant gives: only after the last lease has ended, with a token one above the last ([Contracts](/learn/contracts/), [Memory](/learn/memory/)):

```una include="program/src/leader.una#acquire"
--- Grants the lease to `holder` at time `now`, if the last one has ended. A grant carries a
--- token one above the last, so above every token granted before it.
pub acquire(holder: Text, now: Moment, edit lease: Lease) -> Bool
  ensures result implies old(lease).expires <= now
  ensures result implies lease.token == old(lease).token + 1
  ensures result implies lease.expires == now + term
  ensures not result implies lease == old(lease)
=
  if now < lease.expires
    false
  else
    lease = Lease(holder: Some(holder), token: lease.token + 1, expires: now + term)
    true
```

The storage keeps the highest token it has seen, its fence. It starts from the opening balance, under token 0, below every grant. Its `write` takes the writer's token, and its contract says the whole rule: the fence never goes down, a write passes exactly when its token is at least the fence, and a write that is refused changes nothing:

```una include="program/src/leader.una#write"
--- Writes `value` for a writer that holds `token`, unless the storage has seen a higher one.
pub write(value: Text, token: Nat, edit store: Store) -> Bool
  ensures store.fence >= old(store).fence
  ensures result == (token >= old(store).fence)
  ensures result implies store.fence == token and store.value == value
  ensures not result implies store == old(store)
=
  if token < store.fence
    false
  else
    store = Store(value: value, fence: token)
    true
```

A handler in Una keeps no state between calls ([Capabilities](/learn/capabilities/)), so the lease and the fence cannot hide inside stand-ins for the lock service and the storage. Here one loop plays the lock service, the storage and both nodes, step by step in order of time, and owns their state as values. What makes the form Una's own is that the fencing rule is a postcondition: a storage that takes a stale write is refused by the verifier, with the write that breaks it.

## The program

:::steps
```una title="program/src/leader.una" verified="check, run, test" include="program/src/leader.una"
module leader

import std.time (Millisecond, millisecond)

--- A time of the cluster, in milliseconds from its start.
pub kind Moment = Int of Millisecond where it >= 0

--- A length of time, in milliseconds, of at least zero.
pub kind Delay = Int of Millisecond where it >= 0

--- How long a lease lasts after a grant or a renewal.
const term: Delay = 3000 * millisecond

--- A lease on the leader's role: who holds it, its fencing token, and the time at which it ends.
--- The lease of token 0 is the vacant one, before any grant: no node holds it.
pub kind Lease
  holder: Option[Text]
  token: Nat
  expires: Moment

--- The lease before any node has asked for one.
pub vacant() -> Lease = Lease(holder: None, token: 0, expires: 0 * millisecond)

--- Grants the lease to `holder` at time `now`, if the last one has ended. A grant carries a
--- token one above the last, so above every token granted before it.
pub acquire(holder: Text, now: Moment, edit lease: Lease) -> Bool
  ensures result implies old(lease).expires <= now
  ensures result implies lease.token == old(lease).token + 1
  ensures result implies lease.expires == now + term
  ensures not result implies lease == old(lease)
=
  if now < lease.expires
    false
  else
    lease = Lease(holder: Some(holder), token: lease.token + 1, expires: now + term)
    true

--- Extends the lease of `holder` at time `now`, only while it is still in force. A renewal
--- keeps the token.
pub renew(holder: Text, now: Moment, edit lease: Lease) -> Bool
  ensures result implies now < old(lease).expires
  ensures result implies lease.token == old(lease).token
  ensures result implies lease.expires == now + term
  ensures not result implies lease == old(lease)
=
  if now < lease.expires and lease.holder == Some(holder)
    lease = Lease(holder: Some(holder), token: lease.token, expires: now + term)
    true
  else
    false

--- The storage the leader writes to: the value it holds, and the highest token it has seen.
pub kind Store
  value: Text
  fence: Nat

--- The storage as the cluster starts: the opening balance, under token 0, below every grant.
pub opening() -> Store = Store(value: "balance=0", fence: 0)

--- Writes `value` for a writer that holds `token`, unless the storage has seen a higher one.
pub write(value: Text, token: Nat, edit store: Store) -> Bool
  ensures store.fence >= old(store).fence
  ensures result == (token >= old(store).fence)
  ensures result implies store.fence == token and store.value == value
  ensures not result implies store == old(store)
=
  if token < store.fence
    false
  else
    store = Store(value: value, fence: token)
    true

--- What a node does at one step: asks for the lease, renews it, or writes a value.
pub kind Action = Acquire | Renew | Write(value: Text)

--- One step of the cluster's life: a node, the time, and what it does.
pub kind Step
  node: Text
  at: Moment
  action: Action

--- The cluster: the lock service's lease, the storage, the token each node was last granted,
--- and a line for each step.
pub kind Cluster
  lease: Lease
  store: Store
  held: Map[Text, Nat]
  log: List[Text]

--- Who holds `lease`, and until when, for a line of the log.
holding(lease: Lease) -> Text
=
  when lease.holder
    is Some(holder) -> "{holder} holds the lease with token {lease.token} until {lease.expires}"
    is None -> "no node holds the lease"

--- Why `node` could not renew.
refusal(node: Text, lease: Lease) -> Text
=
  if lease.holder == Some(node)
    "its lease ended at {lease.expires}"
  else
    holding(lease)

--- What `node` does at time `at`, on the cluster's lease, storage and tokens, as a line of the
--- log. A node writes with the token it was last granted, whether or not its lease is still in
--- force: it cannot know that.
act(node: Text, at: Moment, action: Action, edit lease: Lease, edit store: Store,
  edit held: Map[Text, Nat]
) -> Text
=
  when action
    is Acquire ->
      const granted = acquire(node, now: at, edit lease)
      if granted
        edit held.set(key: node, value: lease.token)
        "{at} ms: {node} acquires the lease with token {lease.token}, until {lease.expires}"
      else
        "{at} ms: {node} is refused, {holding(lease)}"
    is Renew ->
      const renewed = renew(node, now: at, edit lease)
      if renewed
        "{at} ms: {node} renews the lease with token {lease.token}, until {lease.expires}"
      else
        "{at} ms: {node} cannot renew, {refusal(node, lease: lease)}"
    is Write(value) ->
      when held.get(key: node)
        is None -> "{at} ms: {node} holds no token, and does not write"
        is Some(token) ->
          const stored = write(value, token: token, edit store)
          if stored
            "{at} ms: {node} writes {value} with token {token}: stored"
          else
            "{at} ms: {node} writes {value} with token {token}: refused, the storage has seen token {store.fence}"

--- The cluster after every step of `steps`, in order.
pub replay(steps: List[Step]) -> Cluster
=
  var lease = vacant()
  var store = opening()
  var held: Map[Text, Nat] = empty_map()
  var log: List[Text] = []
  for step in steps
    const line = act(step.node, at: step.at, action: step.action, edit lease, edit store, edit held)
    log = log.append(item: line)
  Cluster(lease, store, held, log)

--- Node 1 leads, then stalls for 4.5 seconds, long past its lease; node 2 takes over, and
--- node 1 wakes up still sure that it leads.
pub schedule() -> List[Step] = [Step(node: "node-1", at: 0 * millisecond, action: Acquire),
  Step(node: "node-2", at: 500 * millisecond, action: Acquire),
  Step(node: "node-1", at: 1000 * millisecond, action: Write(value: "balance=100")),
  Step(node: "node-1", at: 2000 * millisecond, action: Renew),
  Step(node: "node-2", at: 5500 * millisecond, action: Acquire),
  Step(node: "node-2", at: 6000 * millisecond, action: Write(value: "balance=80")),
  Step(node: "node-1", at: 6500 * millisecond, action: Write(value: "balance=120")),
  Step(node: "node-1", at: 7000 * millisecond, action: Renew),
  Step(node: "node-2", at: 7500 * millisecond, action: Renew)
]

--- Plays the schedule, and prints each step and what the storage holds at the end.
pub main() -> Unit
  uses @console: Console[print]
=
  const cluster = replay(schedule())
  for line in cluster.log
    @console.print(line)
  @console.print("the storage holds {cluster.store.value}, written with token {cluster.store.fence}")

test "a stale leader's write is refused, and the new leader's write stays"
  do replay(schedule()).store
  expect result == Store(value: "balance=80", fence: 2)

test "a lease cannot be taken while it is in force"
  do replay([Step(node: "node-1", at: 0 * millisecond, action: Acquire),
      Step(node: "node-2", at: 2999 * millisecond, action: Acquire)
    ]).lease
  expect result == Lease(holder: Some("node-1"), token: 1, expires: 3000 * millisecond)

test "an ended lease goes to the next node, with a higher token"
  do replay([Step(node: "node-1", at: 0 * millisecond, action: Acquire),
      Step(node: "node-2", at: 3000 * millisecond, action: Acquire)
    ]).lease
  expect result == Lease(holder: Some("node-2"), token: 2, expires: 6000 * millisecond)

test "a renewal keeps the token and moves the end"
  do replay([Step(node: "node-1", at: 0 * millisecond, action: Acquire),
      Step(node: "node-1", at: 1000 * millisecond, action: Renew)
    ]).lease
  expect result == Lease(holder: Some("node-1"), token: 1, expires: 4000 * millisecond)

test "a node with no lease does not write"
  do replay([Step(node: "node-3", at: 0 * millisecond, action: Write(value: "balance=50"))]).store
  expect result == opening()
```

1. **`Cluster(lease, store, held, log)`.** A constructor of two or more fields labels every field, the first one too, so a bare name there is short for the field of that name: `lease` is `lease: lease`, and the same for `store`, `held` and `log`, each a local named like the field it fills ([Building a value](/learn/kinds/records/#building-a-value)).
:::

`una run .` prints:

```text include="program/expected/output.txt"
0 ms: node-1 acquires the lease with token 1, until 3000
500 ms: node-2 is refused, node-1 holds the lease with token 1 until 3000
1000 ms: node-1 writes balance=100 with token 1: stored
2000 ms: node-1 renews the lease with token 1, until 5000
5500 ms: node-2 acquires the lease with token 2, until 8500
6000 ms: node-2 writes balance=80 with token 2: stored
6500 ms: node-1 writes balance=120 with token 1: refused, the storage has seen token 2
7000 ms: node-1 cannot renew, node-2 holds the lease with token 2 until 8500
7500 ms: node-2 renews the lease with token 2, until 10500
the storage holds balance=80, written with token 2
```

Three things to read in it:

- Node 1 takes the lease at 0 ms with token 1, and node 2 is refused while it is in force. At 2000 ms node 1 renews it, so it runs to 5000 ms, and the token stays 1.
- Then node 1 stalls. At 5500 ms its lease has ended, and node 2 takes it with token 2 and writes. At 6500 ms node 1 wakes up and writes with token 1, which it still holds: the storage has seen token 2 and refuses it. The balance stays node 2's.
- The times are values of a fixed schedule, so the run is the same every time. A real node would read them from the `Clock` capability.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test leader "a stale leader's write is refused, and the new leader's write stays" ... ok
test leader "a lease cannot be taken while it is in force" ... ok
test leader "an ended lease goes to the next node, with a higher token" ... ok
test leader "a renewal keeps the token and moves the end" ... ok
test leader "a node with no lease does not write" ... ok

5 tests: 5 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| A lease is granted only once the last one has ended | proven | The first `ensures` of `acquire`. |
| A grant's token is one above the last, and a renewal keeps it | proven | The `ensures` of `acquire` and `renew`. |
| Every grant's token is above every earlier one | by construction | The lease passes from step to step only through `acquire` and `renew`, so the step above holds at each grant. |
| A lease is renewed only while it is in force, and ends `term`, 3000 ms, after its grant or renewal | proven | The `ensures` of `renew` and `acquire`. |
| The storage's fence never goes down, a write passes exactly when its token is at least the fence, and a refused write changes nothing | proven | The four `ensures` of `write`. |
| A node writes with the token it was last granted | by construction | The `Write` arm of `act` reads it from `held`, which only a grant sets. |
| A stale leader's write is refused, and the new leader's value stays | tested | A test of the schedule, and four more on grants, renewals and a node with no lease. |
| The lock service and the nodes agree on time, within a bound much smaller than the lease | assumed | Clocks of different machines drift. A lease is only as good as that bound; the fencing token is what keeps the storage safe when the bound is broken. |
| The storage checks the token with the write, as one step | assumed | Here both happen in one call of one loop. A real storage needs a conditional write that does both atomically. |
| Messages arrive in the order of the schedule | assumed | One loop plays every party. A real network delays and reorders them. |

A lock service that grants a lease still in force is refused. Here `acquire` loses its check of the time:

```diff include="program..refused/1:src/leader.una"
--- a/src/leader.una
+++ b/src/leader.una
@@ -29,11 +29,8 @@
   ensures result implies lease.expires == now + term
   ensures not result implies lease == old(lease)
 =
-  if now < lease.expires
-    false
-  else
-    lease = Lease(holder: Some(holder), token: lease.token + 1, expires: now + term)
-    true
+  lease = Lease(holder: Some(holder), token: lease.token + 1, expires: now + term)
+  true
 
 --- Extends the lease of `holder` at time `now`, only while it is still in force. A renewal
 --- keeps the token.
```

`una check .` answers with [U5001](/docs/errors/U5001/): a lease still in force at 0 ms would be granted again, and two nodes would lead at once.

```text include="refused/1/expected/rendered.txt"
[U5001] Error: postcondition of `acquire` is refuted
    ╭─[ src/leader.una:33:3 ]
    │
 27 │   ensures result implies old(lease).expires <= now
    │           ────────────────────┬───────────────────
    │                               ╰───────────────────── ensures clause
    │
 33 │   true
    │   ──┬─
    │     ╰─── postcondition of `acquire` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `result implies old(lease).expires <= now` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-2cb957419b7c (postcondition) is refuted: result implies old(lease).expires <= now
    │
    │ Note 2: counterexample: holder = Text#0, lease = Lease#0, lease.expires = 3000, lease.holder = Some, lease.token = 1, now = 0
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

A storage that trusts every writer is refused too. Here `write` takes any token:

```diff include="program..refused/2:src/leader.una"
--- a/src/leader.una
+++ b/src/leader.una
@@ -64,11 +64,8 @@
   ensures result implies store.fence == token and store.value == value
   ensures not result implies store == old(store)
 =
-  if token < store.fence
-    false
-  else
-    store = Store(value: value, fence: token)
-    true
+  store = Store(value: value, fence: token)
+  true
 
 --- What a node does at one step: asks for the lease, renews it, or writes a value.
 pub kind Action = Acquire | Renew | Write(value: Text)
```

`una check .` answers with [U5001](/docs/errors/U5001/), twice: the fence could go down, and a write below it would pass. That is how a stalled leader's write would land.

```text include="refused/2/expected/rendered.txt"
[U5001] Error: postcondition of `write` is refuted
    ╭─[ src/leader.una:68:3 ]
    │
 62 │   ensures store.fence >= old(store).fence
    │           ───────────────┬───────────────
    │                          ╰───────────────── ensures clause
    │
 68 │   true
    │   ──┬─
    │     ╰─── postcondition of `write` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `store.fence >= old(store).fence` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-0be99ccde812 (postcondition) is refuted: store.fence >= old(store).fence
    │
    │ Note 2: counterexample: store = Store#0, store.fence = 0, store.value = Text#0, token = 0, value = Text#0
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
[U5001] Error: postcondition of `write` is refuted
    ╭─[ src/leader.una:68:3 ]
    │
 63 │   ensures result == (token >= old(store).fence)
    │           ──────────────────┬──────────────────
    │                             ╰──────────────────── ensures clause
    │
 68 │   true
    │   ──┬─
    │     ╰─── postcondition of `write` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `result == (token >= old(store).fence)` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-6a1b387a1fdd (postcondition) is refuted: result == (token >= old(store).fence)
    │
    │ Note 2: counterexample: store = Store#0, store.fence = 0, store.value = Text#0, token = 0, value = Text#0
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

Elsewhere a leader lease usually comes from a coordination service, and the client library calls back when the lease is lost. The fencing token is a number in the lease's metadata, and the rule that the storage must check it lives in a design document; much code that takes a lease never passes the token on. A stalled leader is found in production, as a lost update.

In Una the token is a field of the lease, the storage's check is a function with a contract, and the verifier refuses a storage that would accept a lower token, with the write that shows it. The lease's end is a contract too, but what it relies on, clocks that agree, is outside the program, and the page says so.

## Limits

- The lease is safe only while clocks agree within a bound. The verifier proves the arithmetic of the lease's end, not that a node's clock reads the same time as the lock service's.
- The storage refuses a stale write only once it has seen the newer token. A stale leader that writes after the new grant, but before the new leader's first write, is still stored, and the new leader's first write then replaces it. Fencing keeps the storage's order of leaders, not the lock service's.
- The fencing token protects only a storage that checks it. A write to anything else, an email or a payment, has no fence, and a stalled leader can still make it.
- One loop plays every party, so the program shows the rules, not a protocol over a network. The lock service itself must be one consistent store, usually a consensus group, which is not shown.
- A node with no token does not write here. A real node would ask for a lease first, and retry as in [Retry with backoff](/patterns/distributed/retry-with-backoff/).
- The tokens of one lock service grow from 1. Two lock services, or one that loses its state, would hand out the same token twice; the storage cannot tell, and the verifier does not see it.
