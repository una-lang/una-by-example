---
pattern: 1
title: Write-ahead log
summary: A process changes data it holds in memory, and a crash at any moment must leave every acknowledged change in place and no half of one.
editions: ["0.5"]
codes: [U5001]
---

# Write-ahead log

Each change is written to a log, and made durable, before the process applies it, and recovery replays the log so that exactly the committed changes come back, in order, once each.

## The problem

A credit desk keeps the credit limit of each branch in memory, and moves limit from one branch to another during the day: 50,000 cents from north to south, then 120,000 cents from south to west. Each move changes two limits, and must happen whole or not at all. The process can crash at any moment, and a crash loses its memory. After a restart, every move the desk was told is done must still be there, a move that was cut in half must not be there at all, and a move must not count twice. Writing the limits themselves to disk after each change does not help: a crash between the two writes of a move leaves one branch changed and the other not.

## How it works

A write-ahead log keeps a log on disk that only grows. To make a change, the process first writes it to the log, one record per part, then writes a commit record, and only once the commit is on disk does it apply the change in memory and answer that it is done. After a crash, the process starts with empty memory and replays the log in order: it applies the records of each transaction whose commit it finds, and skips the records of a transaction that never got its commit. Replay must not apply a transaction twice, so the process keeps a mark, the number of the last transaction it applied, and skips any transaction at or below it. And a restarted process must give its new transactions numbers past every one the log holds, committed or not, or the records of a torn transaction would be taken for those of a new one. Reach for it when state held in memory must survive a crash and each change touches more than one item; databases, file systems and message queues are built on it. When the state is small enough to write whole at each change, writing a new copy and swapping it in is simpler.

In this entry's program a transfer writes its legs, then its commit, each to the disk, and only then applies its legs; recovery reads the commits first, then replays:

```mermaid
sequenceDiagram
    accTitle: put writes each leg and then the commit of a transaction to the disk, and applies the legs only once the commit is written. After a crash, recovery finds the commits in the log and applies the legs of each committed transaction past the applied mark, in log order
    participant P as put
    participant D as Disk
    participant M as limits in memory
    participant R as recovery
    P->>D: write the leg records, one by one
    P->>D: write the commit record
    alt every write returned
        P->>M: apply each leg, then mark the transaction applied
    else a write crashed
        Note over P,M: the process stops, and its memory is lost
    end
    R->>D: read the log, and collect the transactions that have a commit
    loop each record, in log order
        R->>M: a leg of a committed transaction past the mark is applied, a commit moves the mark
    end
```

## Una's form

The disk is a capability ([Capabilities](/learn/capabilities/)) whose `write` may fail, as a crash ([Results and failures](/learn/failure/)). The program cannot touch a disk without it, and a test or a run gives it a stand-in written in Una, which crashes at the write it is told to:

```una include="program/src/limits.una#Disk"
--- The durable log on disk. `write` puts `record` at `position` and returns once it is
--- durable; a crash stops the process before it does.
pub capability Disk
  op write(position: Int, record: Record) -> Unit
    fails DiskError
```

The rule of the pattern is a precondition of `apply` ([Contracts](/learn/contracts/)). A leg of a transaction may be applied only when the transaction is in the set of commits, and only when it is later than the last transaction applied. The set is a `Set` of `std.collections` ([Collections](/learn/collections/)), whose `has` contracts can read:

```una include="program/src/limits.una#apply"
--- Applies one leg of `txn` to the limits. Only a transaction whose commit is on disk, and
--- that is later than the last one applied, may be applied.
pub apply(txn: Txn, leg: Leg, commits: Set[Int], applied: Count,
  edit limits: Map[Text, Int]
) -> Unit
  requires commits.has(item: txn)
  requires txn > applied
  ensures limits.has(key: leg.account)
  ensures limits.len >= old(limits).len
=
  const current = limits.get(key: leg.account)
    if none use 0
  edit limits.set(key: leg.account, value: current + leg.cents)
```

Both callers are held to it. `put`, the write path, adds the transaction to the set only after the disk took its commit record, and applies the legs after that:

```una include="program/src/limits.una#put"
--- Writes one transaction ahead: its legs, then its commit, each durable before the next,
--- and only then applies it. Gives whether it committed; on a crash the process stops.
pub put(legs: List[Leg], edit log: List[Record], edit commits: Set[Int], edit last: Count,
  edit applied: Count, edit limits: Map[Text, Int]
) -> Bool
  uses @disk: Disk[write]
=
  const txn = next_txn(applied, edit last)
  var written = true
  for leg in legs
    stop when not written
    const change = Change(txn, account: leg.account, cents: leg.cents)
    const done = attempt @disk.write(log.len, record: change)
    when done
      is Err(failure) ->
        written = false
      is Ok(nothing) ->
        log = log.append(item: change)
  if not written
    false
  else
    const sealed = attempt @disk.write(log.len, record: Commit(txn))
    when sealed
      is Err(failure) -> false
      is Ok(nothing) ->
        log = log.append(item: Commit(txn))
        commits = commits.with(item: txn)
        for leg in legs
          apply(txn, leg, commits, applied, edit limits)
        mark(txn, edit applied)
        true
```

`replay`, the recovery path, tests both conditions before it calls `apply`, and the verifier refuses it if either test is missing:

```una include="program/src/limits.una#replay"
--- Replays `log` onto the limits, in log order: each leg of a committed transaction later
--- than `applied`, then its commit, which marks it applied. The rest is skipped.
pub replay(log: List[Record], commits: Set[Int], edit applied: Count,
  edit limits: Map[Text, Int]
) -> Unit
=
  for record in log
    when record
      is Change(txn, account, cents) ->
        if commits.has(item: txn) and txn > applied
          apply(txn, leg: Leg(account, cents), commits, applied, edit limits)
      is Commit(txn) ->
        if txn > applied
          mark(txn, edit applied)
```

The log, the set of commits, the limits and the two counters are separate bindings, each passed with `edit` ([Memory](/learn/memory/)), and each loop turn changes each of them once; so the log grows in place, and a day of 128,000 transfers takes about twice as long as one of 64,000. What makes the form Una's own is that the order of the pattern, "durable, then applied", is not a comment beside the code: it is a precondition, and a path that applies first does not check.

## The program

```una title="program/src/limits.una" verified="check, run, test" include="program/src/limits.una"
module limits

import std.collections (Set, empty_set)

--- A transaction's number. The writer gives each transaction the next one, from 1 on.
pub kind Txn = Int where it >= 1

--- A count of transactions: the last one given or applied, 0 before the first.
pub kind Count = Int where it >= 0

--- One leg of a transaction: the credit limit of `account` changes by `cents`.
pub kind Leg
  account: Text
  cents: Int

--- A record of the log: a leg of transaction `txn`, or the commit of `txn`. The legs of a
--- transaction come before its commit, and a leg counts only once its commit is on disk.
pub kind Record = Change(txn: Txn, account: Text, cents: Int) | Commit(txn: Txn)

--- Why a write did not reach the disk.
pub kind DiskError = | Crashed

--- The durable log on disk. `write` puts `record` at `position` and returns once it is
--- durable; a crash stops the process before it does.
pub capability Disk
  op write(position: Int, record: Record) -> Unit
    fails DiskError

--- The next transaction number: past the last one given and the last one applied. `last`
--- moves up to it.
pub next_txn(applied: Count, edit last: Count) -> Txn
  ensures result > old(last)
  ensures result > applied
  ensures last == result
=
  last = if applied > last
    applied + 1
  else
    last + 1
  last

--- Raises `highest` to `txn` when `txn` is larger. Recovery calls it for every record, so
--- the writer never gives again a number the log holds, committed or not.
pub raise(txn: Txn, edit highest: Count) -> Unit
  ensures highest >= txn
  ensures highest >= old(highest)
=
  if txn > highest
    highest = txn

--- Applies one leg of `txn` to the limits. Only a transaction whose commit is on disk, and
--- that is later than the last one applied, may be applied.
pub apply(txn: Txn, leg: Leg, commits: Set[Int], applied: Count,
  edit limits: Map[Text, Int]
) -> Unit
  requires commits.has(item: txn)
  requires txn > applied
  ensures limits.has(key: leg.account)
  ensures limits.len >= old(limits).len
=
  const current = limits.get(key: leg.account)
    if none use 0
  edit limits.set(key: leg.account, value: current + leg.cents)

--- Marks `txn` as applied. The mark only moves forward.
pub mark(txn: Txn, edit applied: Count) -> Unit
  requires txn > applied
  ensures applied == txn
  ensures applied > old(applied)
=
  applied = txn

--- Writes one transaction ahead: its legs, then its commit, each durable before the next,
--- and only then applies it. Gives whether it committed; on a crash the process stops.
pub put(legs: List[Leg], edit log: List[Record], edit commits: Set[Int], edit last: Count,
  edit applied: Count, edit limits: Map[Text, Int]
) -> Bool
  uses @disk: Disk[write]
=
  const txn = next_txn(applied, edit last)
  var written = true
  for leg in legs
    stop when not written
    const change = Change(txn, account: leg.account, cents: leg.cents)
    const done = attempt @disk.write(log.len, record: change)
    when done
      is Err(failure) ->
        written = false
      is Ok(nothing) ->
        log = log.append(item: change)
  if not written
    false
  else
    const sealed = attempt @disk.write(log.len, record: Commit(txn))
    when sealed
      is Err(failure) -> false
      is Ok(nothing) ->
        log = log.append(item: Commit(txn))
        commits = commits.with(item: txn)
        for leg in legs
          apply(txn, leg, commits, applied, edit limits)
        mark(txn, edit applied)
        true

--- The transactions whose commit is in `log`.
pub committed(log: List[Record]) -> Set[Int]
=
  var commits: Set[Int] = empty_set()
  for record in log
    when record
      is Change(txn, account, cents) -> unit
      is Commit(txn) ->
        commits = commits.with(item: txn)
  commits

--- The highest transaction number in `log`, committed or not.
pub highest_in(log: List[Record]) -> Count
=
  var highest: Count = 0
  for record in log
    when record
      is Change(txn, account, cents) ->
        raise(txn, edit highest)
      is Commit(txn) ->
        raise(txn, edit highest)
  highest

--- Replays `log` onto the limits, in log order: each leg of a committed transaction later
--- than `applied`, then its commit, which marks it applied. The rest is skipped.
pub replay(log: List[Record], commits: Set[Int], edit applied: Count,
  edit limits: Map[Text, Int]
) -> Unit
=
  for record in log
    when record
      is Change(txn, account, cents) ->
        if commits.has(item: txn) and txn > applied
          apply(txn, leg: Leg(account, cents), commits, applied, edit limits)
      is Commit(txn) ->
        if txn > applied
          mark(txn, edit applied)

--- A stand-in for the disk, which crashes at the write to `position`, and at every write
--- after it: a process that crashed writes nothing more.
pub handler crashing(position: Int) for Disk
  op write(at, record) =
    if at >= position
      fail Crashed
    else
      unit

--- A process that starts on the log `log` holds on disk: it recovers its limits from the log,
--- then writes `transfers` ahead, one transaction each, until the last or a crash. Gives the
--- limits it holds at the end, which a crash loses.
pub serve(transfers: List[List[Leg]], edit log: List[Record]) -> Map[Text, Int]
  uses @disk: Disk[write]
=
  var commits: Set[Int] = committed(log)
  var last: Count = highest_in(log)
  var applied: Count = 0
  var limits: Map[Text, Int] = empty_map()
  replay(log, commits, edit applied, edit limits)
  for legs in transfers
    const done = put(legs, edit log, edit commits, edit last, edit applied, edit limits)
    stop when not done
  limits

--- The limits a process recovers from `log` after a crash, starting with empty memory.
pub recover(log: List[Record]) -> Map[Text, Int]
=
  var applied: Count = 0
  var limits: Map[Text, Int] = empty_map()
  replay(log, commits: committed(log), edit applied, edit limits)
  limits

--- The credit limits of three branches, in cents, as one line.
pub shown(limits: Map[Text, Int]) -> Text
=
  const north = limits.get(key: "north")
    if none use 0
  const south = limits.get(key: "south")
    if none use 0
  const west = limits.get(key: "west")
    if none use 0
  "north {north}, south {south}, west {west}"

--- A record of the log as one line.
pub line(record: Record) -> Text
=
  when record
    is Change(txn, account, cents) -> "change of {txn}: {account} {cents}"
    is Commit(txn) -> "commit of {txn}"

--- The opening limits of three branches, in cents.
pub opening() -> List[Leg] = [Leg(account: "north", cents: 500000),
  Leg(account: "south", cents: 300000), Leg(account: "west", cents: 200000)
]

--- A move of 50000 cents of limit from north to south.
pub first_move() -> List[Leg] = [Leg(account: "north", cents: -50000),
  Leg(account: "south", cents: 50000)
]

--- A move of 120000 cents of limit from south to west.
pub second_move() -> List[Leg] = [Leg(account: "south", cents: -120000),
  Leg(account: "west", cents: 120000)
]

--- The two moves.
pub moves() -> List[List[Leg]] = [first_move(), second_move()]

--- The day's transactions: the opening, then the two moves.
pub day() -> List[List[Leg]] = [opening(), first_move(), second_move()]

--- The day with a crash at the write to `position`, and what recovery finds on disk.
pub after_crash(position: Int) -> Text
=
  var log: List[Record] = []
  const lost = serve(day(), edit log) with @disk = crashing(position: position)
  const commits = committed(log)
  "{log.len} records, {commits.len} committed; recovered {shown(recover(log))}"

--- The log on disk after the day with a crash at the write to `position`.
pub full(position: Int) -> List[Record]
=
  var log: List[Record] = []
  const lost = serve(day(), edit log) with @disk = crashing(position: position)
  log

--- The limits the process holds at the end of the day with a crash at the write to
--- `position`: those a crash loses.
pub live(position: Int) -> Text
=
  var log: List[Record] = []
  const limits = serve(day(), edit log) with @disk = crashing(position: position)
  shown(limits)

--- Recovers from the log of a crash at `position`, then replays the same log again onto the
--- limits recovered, as a second recovery cut short by a crash would.
pub twice(position: Int) -> Text
=
  const log = full(position)
  const commits = committed(log)
  var applied: Count = 0
  var limits: Map[Text, Int] = empty_map()
  replay(log, commits, edit applied, edit limits)
  replay(log, commits, edit applied, edit limits)
  shown(limits)

--- The log of a crash at write 5, in the first move, after a restart that serves both
--- moves again.
pub restarted() -> List[Record]
=
  var log = full(5)
  const kept = serve(moves(), edit log) with @disk = crashing(position: 100)
  log

--- Runs the day with a crash at each of its ten writes in turn, then with none. Then crashes
--- in the first move, restarts, and serves the two moves again, the client never having
--- had their answer.
pub main() -> Unit
  uses @console: Console[print]
=
  @console.print("limits in cents")
  for position in 0..<10
    @console.print("crash at write {position}: {after_crash(position)}")
  @console.print("no crash: {after_crash(10)}")
  const log = restarted()
  @console.print("crash at write 5, then a restart that serves the two moves again:")
  var position = 0
  for record in log
    @console.print("  {position}: {line(record)}")
    position = position + 1
  @console.print("recovered {shown(recover(log))}")

test "a crash before the first commit leaves no limit"
  do after_crash(3)
  expect result == "3 records, 0 committed; recovered north 0, south 0, west 0"

test "a crash between the legs of a move applies neither leg"
  do after_crash(5)
  expect result == "5 records, 1 committed; recovered north 500000, south 300000, west 200000"

test "a crash just after a commit keeps the transaction"
  do after_crash(7)
  expect result == "7 records, 2 committed; recovered north 450000, south 350000, west 200000"

test "a restart numbers its transactions past one that never committed"
  do highest_in(restarted())
  expect result == 4

test "after the restart, the limits are those of a day with no crash"
  do shown(recover(restarted()))
  expect result == shown(recover(full(10)))

test "with no crash, the limits the process holds are those it recovers from its log"
  do live(10)
  expect result == shown(recover(full(10)))

test "replaying twice gives the limits of replaying once"
  do twice(10)
  expect result == shown(recover(full(10)))
```

`una run .` prints:

```text include="program/expected/output.txt"
limits in cents
crash at write 0: 0 records, 0 committed; recovered north 0, south 0, west 0
crash at write 1: 1 records, 0 committed; recovered north 0, south 0, west 0
crash at write 2: 2 records, 0 committed; recovered north 0, south 0, west 0
crash at write 3: 3 records, 0 committed; recovered north 0, south 0, west 0
crash at write 4: 4 records, 1 committed; recovered north 500000, south 300000, west 200000
crash at write 5: 5 records, 1 committed; recovered north 500000, south 300000, west 200000
crash at write 6: 6 records, 1 committed; recovered north 500000, south 300000, west 200000
crash at write 7: 7 records, 2 committed; recovered north 450000, south 350000, west 200000
crash at write 8: 8 records, 2 committed; recovered north 450000, south 350000, west 200000
crash at write 9: 9 records, 2 committed; recovered north 450000, south 350000, west 200000
no crash: 10 records, 3 committed; recovered north 450000, south 230000, west 320000
crash at write 5, then a restart that serves the two moves again:
  0: change of 1: north 500000
  1: change of 1: south 300000
  2: change of 1: west 200000
  3: commit of 1
  4: change of 2: north -50000
  5: change of 3: north -50000
  6: change of 3: south 50000
  7: commit of 3
  8: change of 4: south -120000
  9: change of 4: west 120000
  10: commit of 4
recovered north 450000, south 230000, west 320000
```

Three things to read in it:

- Each of the day's ten writes is a place where the process can crash, and the lines from `crash at write 0` to `crash at write 9` crash at each in turn. Writes 0 to 3 are the opening, writes 4 to 6 the first move, writes 7 to 9 the second. A crash at write 5 or 6 leaves the first leg of the first move, or both, on disk without a commit, and recovery applies neither leg.
- A crash between two writes, or after the last write of a transaction and before the answer, loses only memory, so it recovers like the crash at the next write. The ten crashes cover every state the disk can be in.
- After the crash at write 5, the restarted process numbers its transactions from 3, past the 2 of the torn record at position 4. Recovery then skips that record, since transaction 2 has no commit, and the limits end as in a day with no crash.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test limits "a crash before the first commit leaves no limit" ... ok
test limits "a crash between the legs of a move applies neither leg" ... ok
test limits "a crash just after a commit keeps the transaction" ... ok
test limits "a restart numbers its transactions past one that never committed" ... ok
test limits "after the restart, the limits are those of a day with no crash" ... ok
test limits "with no crash, the limits the process holds are those it recovers from its log" ... ok
test limits "replaying twice gives the limits of replaying once" ... ok

7 tests: 7 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| A leg is applied only when its transaction is in the set of commits | proven | The first `requires` of `apply`, discharged at its two calls: in `put` after `commits.with(item: txn)`, in `replay` under the `has` test. |
| A leg is applied only when its transaction is later than the last one applied | proven | The second `requires` of `apply`. In `put` it follows from the `ensures result > applied` of `next_txn`, in `replay` from the test. |
| The applied mark only moves forward, to the transaction just applied | proven | The `requires` and the two `ensures` of `mark`, and the test before its call in `replay`. |
| Transaction numbers only go up, and a new one is past the applied mark | proven | The three `ensures` of `next_txn`. |
| Each record recovery reads raises the highest number to at least its own | proven | The two `ensures` of `raise`. |
| Applying a leg leaves its account in the limits, and never lowers the number of accounts | proven | The two `ensures` of `apply`. |
| Transaction numbers are at least 1, and the counters never negative | proven | The kinds `Txn` and `Count`, refinements checked at each write. |
| The set of commits holds exactly the transactions that have a commit record on disk | by construction | `put` adds a number only after the disk took its commit record, and `committed` only for a `Commit` record of the log. The contracts cannot read the records of a list. |
| A restarted process numbers its transactions past every number in the log, committed or not | by construction | `highest_in` calls `raise` for every record, of either kind; that it does so for every record is the shape of its loop. Tested too: with the `Change` arm left out, the independent check below finds the old legs of a torn transaction applied under a reused number. |
| Replay reads every record once, in log order, and stays inside the log | by construction | `for record in log`: there is no index to go out of the log. |
| The limits recovered are those of the transactions that were acknowledged, and no others | tested | The tests, the output of `una run .`, and an independent check in Python, described below. |
| Replaying the log twice gives the limits of replaying it once | tested | A test. The second pass applies nothing, since every transaction is at or below the mark. |
| A write that returned is on disk, whole, and stays there | assumed | The stand-in disk keeps every write that returned. A real disk keeps the promise only after a flush, `fsync`, and a record can be torn by a crash in the middle of it. |

The independent check is a model in Python of the rule itself, with no transaction numbers in it: after any sequence of runs, the limits recovered are the sums of the legs of the transfers the process acknowledged. It generated 80 workloads of 1 to 6 transfers of 1 to 3 legs over five accounts, and ran each with a crash at every one of its writes, and with none, each followed by a restart that served the transfers not acknowledged: 938 cases. It also ran 500 workloads of 1 to 4 runs each, 1,217 runs in all, each run with a crash at a random write or none, and a restart after it. The Una program and the model agreed on the length of the log and on every limit, in every case. With `highest_in` changed to skip the `Change` records, the same check finds 135 differences in the first 228 of those 938 cases.

Applying a transfer before it is logged is refused. Here `put` applies the legs as soon as it has a number for the transaction:

```diff include="program..refused/1:src/limits.una"
--- a/src/limits.una
+++ b/src/limits.una
@@ -78,6 +78,8 @@
   uses @disk: Disk[write]
 =
   const txn = next_txn(applied, edit last)
+  for leg in legs
+    apply(txn, leg, commits, applied, edit limits)
   var written = true
   for leg in legs
     stop when not written
@@ -97,8 +99,6 @@
       is Ok(nothing) ->
         log = log.append(item: Commit(txn))
         commits = commits.with(item: txn)
-        for leg in legs
-          apply(txn, leg, commits, applied, edit limits)
         mark(txn, edit applied)
         true
 
```

`una check .` answers with [U5001](/docs/errors/U5001/): before the commit is written, nothing has put the transaction in the set.

```text include="refused/1/expected/rendered.txt"
[U5001] Error: precondition `commits.has(item: txn)` of this call is refuted
    ╭─[ src/limits.una:82:5 ]
    │
 56 │   requires commits.has(item: txn)
    │            ───────────┬──────────
    │                       ╰──────────── requires clause
    │
 82 │     apply(txn, leg, commits, applied, edit limits)
    │     ───────────────────────┬──────────────────────
    │                            ╰──────────────────────── precondition `commits.has(item: txn)` of this call is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `commits.has(item: txn)` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, commits.has(item: txn)) else fail <Variant>`
    │
    │ Note 1: obligation ob-984cf6d179b5 (precondition) is refuted: commits.has(item: txn)
    │
    │ Note 2: counterexample: applied = 0, commits = Set#0, commits.len = 0, last = 1, legs = List#0, legs.len = 1, txn = 1
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

Replaying a leg without its commit record is refused too. Here `replay` tests only the mark:

```diff include="program..refused/2:src/limits.una"
--- a/src/limits.una
+++ b/src/limits.una
@@ -134,7 +134,7 @@
   for record in log
     when record
       is Change(txn, account, cents) ->
-        if commits.has(item: txn) and txn > applied
+        if txn > applied
           apply(txn, leg: Leg(account, cents), commits, applied, edit limits)
       is Commit(txn) ->
         if txn > applied
```

`una check .` answers with [U5001](/docs/errors/U5001/), and the counterexample is a log of one `Change` record with an empty set of commits: a torn transaction.

```text include="refused/2/expected/rendered.txt"
[U5001] Error: precondition `commits.has(item: txn)` of this call is refuted
     ╭─[ src/limits.una:138:11 ]
     │
  56 │   requires commits.has(item: txn)
     │            ───────────┬──────────
     │                       ╰──────────── requires clause
     │
 138 │           apply(txn, leg: Leg(account, cents), commits, applied, edit limits)
     │           ─────────────────────────────────┬─────────────────────────────────
     │                                            ╰─────────────────────────────────── precondition `commits.has(item: txn)` of this call is refuted
     │
     │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `commits.has(item: txn)` does not hold
     │
     │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, commits.has(item: txn)) else fail <Variant>`
     │
     │ Note 1: obligation ob-d6788dee27cf (precondition) is refuted: commits.has(item: txn)
     │
     │ Note 2: counterexample: account = Text#0, applied = 0, cents = 2, commits = Set#0, commits.len = 0, log = List#0, log.len = 1, record = Change, record.account = Text#0, record.cents = 2, record.txn = 1, txn = 1
     │
     │ Note 3: run `una explain U5001` for an explanation
─────╯
```

A replay that ignores the mark is refused as well. Here `replay` tests only the commit:

```diff include="program..refused/3:src/limits.una"
--- a/src/limits.una
+++ b/src/limits.una
@@ -134,7 +134,7 @@
   for record in log
     when record
       is Change(txn, account, cents) ->
-        if commits.has(item: txn) and txn > applied
+        if commits.has(item: txn)
           apply(txn, leg: Leg(account, cents), commits, applied, edit limits)
       is Commit(txn) ->
         if txn > applied
```

`una check .` answers with [U5001](/docs/errors/U5001/): the counterexample replays a leg of transaction 1 onto limits where transaction 1 is already applied, and a move would count twice.

```text include="refused/3/expected/rendered.txt"
[U5001] Error: precondition `txn > applied` of this call is refuted
     ╭─[ src/limits.una:138:11 ]
     │
  57 │   requires txn > applied
     │            ──────┬──────
     │                  ╰──────── requires clause
     │
 138 │           apply(txn, leg: Leg(account, cents), commits, applied, edit limits)
     │           ─────────────────────────────────┬─────────────────────────────────
     │                                            ╰─────────────────────────────────── precondition `txn > applied` of this call is refuted
     │
     │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `txn > applied` does not hold
     │
     │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, txn > applied) else fail <Variant>`
     │
     │ Note 1: obligation ob-96ff60aea7d2 (precondition) is refuted: txn > applied
     │
     │ Note 2: counterexample: account = Text#0, applied = 1, cents = 2, commits = Set#0, commits.len = 1, log = List#0, log.len = 1, record = Change, record.account = Text#0, record.cents = 2, record.txn = 1, txn = 1
     │
     │ Note 3: run `una explain U5001` for an explanation
─────╯
```

## What it replaces elsewhere

Elsewhere a write-ahead log is part of a database or a storage library, and its rules live in that code: a page is written back only after the log records that changed it are flushed, recovery redoes a change only when the page's log sequence number is older than the record's, and a transaction's changes count only once its commit record is flushed. These rules are kept by careful code, by review, and by tests that kill the process at chosen points.

In Una the two rules of replay, "committed" and "not yet applied", are the preconditions of the one function that changes the state, and the verifier holds both the write path and the recovery path to them. The crash points are still found by tests, as elsewhere: here the disk is a capability, so a test hands the program a disk that crashes at the write it names.

## Limits

- One process writes the log, and one recovers it. Concurrent writers, group commit and replication are not shown.
- The disk is a stand-in. A real write is durable only after a flush, and a crash can leave a record torn, half written; a real log puts a checksum on each record and stops replay at the first one that does not match. Not shown, and assumed here.
- The log grows without end, and recovery replays it from the start. A real one writes a checkpoint, a copy of the state with its applied mark, and replays only the records after it, then drops the records before it. Not shown.
- The changes are deltas, so the mark is what keeps a replay from counting a move twice. With the mark in memory, as here, it starts at 0 on every recovery; a real store keeps a mark beside each page it writes to disk.
- The contracts speak of the set of commits and the two counters, not of the records: the refinement language cannot read an element of a list. That the set holds exactly the committed transactions, and that the limits recovered equal the acknowledged transfers, rest on the code's shape and on the tests.
- Recovery costs O(R log T) for R records and T transactions: each record is one step of a `for` loop, with one `has` on the set of commits and at most one `get` and `set` on the limits, each O(log n). Writing a transfer of L legs costs O(L log n) in the same way, and the log grows in place. Measured: a day of 16,000, 32,000, 64,000 and 128,000 transfers of two legs, written then recovered, ran in about 0.9, 1.5, 2.6 and 4.9 seconds of user time.
