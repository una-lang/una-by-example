---
pattern: 1
title: Write-ahead log
summary: A process changes data it holds in memory, and a crash at any moment must leave every committed change in place and no half of one.
editions: ["0.5"]
codes: [U5001]
---

# Write-ahead log

Each change is written to a log, and made durable, before the process applies it, and recovery replays the log so that exactly the committed changes come back, in order, once each.

## The problem

A credit desk keeps the credit limit of each branch in memory, and moves limit from one branch to another when a client asks: 50,000 cents from north to south, then 120,000 cents from south to west. Each move changes two limits, and must happen whole or not at all. The process can crash at any moment, and a crash loses its memory. After a restart, every move that was saved must still be there, and a move that was cut in half must not be there at all. A client that had no answer sends its request again, so the desk must also recognize a move it saved before the crash, or the move counts twice. Writing the limits themselves to disk after each change does not help: a crash between the two writes of a move leaves one branch changed and the other not.

## How it works

A write-ahead log keeps a log on disk that only grows. To make a change, the process first writes it to the log, one record per part, then writes a commit record, and only once the commit is on disk does it apply the change in memory and answer that it is done. After a crash, the process starts with empty memory and replays the log in order. It applies the records of each transaction whose commit it finds, and skips the records of a transaction that never got its commit. A restarted process must give its new transactions numbers past every one the log holds, committed or not, or the records of an uncommitted transaction would be taken for those of a new one. The commit record also carries the id the client gave its request. A request whose id the log already commits is answered from the log, with no new write: that is how a request sent again after a lost answer counts once. Replay also keeps a mark, the number of the last transaction it applied, and skips any transaction at or below it, so that a replay onto a state that already holds some transactions applies them once. Reach for a write-ahead log when state held in memory must survive a crash and each change touches more than one item; databases, file systems and message queues are built on it. When the state is small enough to write whole at each change, writing a new copy and swapping it in is simpler.

In this entry's program a request already committed is answered at once. Any other writes its legs, then its commit, each to the disk, and only then applies its legs and answers. Recovery reads the commits first, then replays:

```mermaid
sequenceDiagram
    accTitle: put answers a request the log already commits at once. Otherwise it writes each leg and then the commit to the disk, and applies the legs only once the commit is written. After a crash, recovery finds the commits in the log and applies the legs of each committed transaction past the applied mark, in log order
    participant P as put
    participant D as Disk
    participant M as limits in memory
    participant R as recovery
    alt the request id is already committed
        Note over P: answered, with no write and no change
    else a new request
        P->>D: write the leg records, one by one
        P->>D: write the commit record, with the request id
        P->>M: apply each leg, then mark the transaction applied
    end
    Note over P,M: a crash at any point stops the process, and its memory is lost
    R->>D: read the log, and collect the committed transactions and request ids
    loop each record, in log order
        R->>M: a leg of a committed transaction past the mark is applied, a commit moves the mark
    end
```

## Una's form

The disk and the client are capabilities ([Capabilities](/learn/capabilities/)). The disk's `write` may fail, as a crash before the record is durable; the client's `answer` may fail, as a crash after the work is done and before the client is told ([Results and failures](/learn/failure/)). The program cannot touch either without them, and a test or a run gives them stand-ins written in Una, which crash where they are told to:

```una include="program/src/limits.una#Disk"
--- The durable log on disk. `write` puts `record` at `position` and returns once it is
--- durable; a crash stops the process before it does.
pub capability Disk
  op write(position: Int, record: Record) -> Unit
    fails Crash
```

The rules of replay are the preconditions of `apply` ([Contracts](/learn/contracts/)). A leg of a transaction may be applied only when the transaction is in the set of commits, and only when it is later than the last transaction applied. The set is a `Set` of `std.collections` ([Collections](/learn/collections/)), whose `has` contracts can read:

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

`put`, the write path, hands the writing to `write_ahead`, which writes the legs, then the commit, and answers whether every write returned. Only on `true` does `put` add the transaction to the two sets and call `apply_all`, which applies the legs under the preconditions of `apply`. `put` has no loop of its own, so the verifier keeps every fact about its bindings, and its `ensures` state three things. A request whose id was already committed leaves the log and the limits as they were. A request that is not committed, because a write crashed, leaves the limits and both sets as they were. And a request answered as committed has its id in the set:

```una include="program/src/limits.una#put"
--- Serves one request. A request whose commit is already on disk is answered from the log,
--- with no write and no change. Any other is written ahead, and only once its commit is
--- durable is it applied. Gives whether the request is committed;
--- on a crash the process stops.
pub put(transfer: Transfer, edit log: List[Record], edit commits: Set[Int],
  edit requests: Set[Text], edit last: Count, edit applied: Count, edit limits: Map[Text, Int]
) -> Bool
  ensures old(requests).has(item: transfer.request) implies limits == old(limits)
  ensures old(requests).has(item: transfer.request) implies log == old(log)
  ensures result implies requests.has(item: transfer.request)
  ensures not result implies limits == old(limits)
  ensures not result implies commits == old(commits)
  ensures not result implies requests == old(requests)
  uses @disk: Disk[write]
=
  if requests.has(item: transfer.request)
    true
  else
    const txn = next_txn(applied, edit last)
    const sealed = write_ahead(txn, transfer, edit log)
    if not sealed
      false
    else
      commits = commits.with(item: txn)
      requests = requests.with(item: transfer.request)
      apply_all(txn, legs: transfer.legs, commits, applied, edit limits)
      mark(txn, edit applied)
      true
```

`replay`, the recovery path, tests both conditions of `apply` before it calls it:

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
      is Commit(txn, request) ->
        if txn > applied
          mark(txn, edit applied)
```

What the verifier holds, and what it does not, is worth stating exactly. It proves that a leg is applied only when its transaction is in the set of commits and past the mark, on both paths. It proves that `put` changes neither the limits nor the sets when it answers `false`, which is its answer on every path where a write crashed: so a `put` that updates the set or applies the legs before `write_ahead`, and then crashes in it, is refuted, with a counterexample. The verifier knows `apply_all` only by its contract, which does not promise to leave the limits as they were; so it refutes a call of `apply_all` on a path that answers `false` whatever the legs hold, and it is the program's run that shows such a call does change them. It does not prove that `write_ahead` answers `true` only when the commit is on disk, nor that the set of commits holds only transactions whose commit is on disk: `write_ahead` answers `true` only after the commit write returned, `put` adds to the set only on that answer, and `committed` only from a `Commit` record of the log, and that is the shape of the code. The checker does not require this, so when you change `put`, keep it acting only on that answer.

The log, the two sets, the limits and the two counters are separate bindings, each passed with `edit` ([Memory](/learn/memory/)), and each loop turn changes each of them once: `put` passes the log to `write_ahead` and changes it no more in the same turn, so the log grows in place, and a day of 128,000 requests takes about twice as long as one of 64,000. What makes the form Una's own is that the crash points are values a test can name, since the disk and the client are capabilities, and that the order "committed, then applied" is a precondition and a postcondition the verifier holds every path to, rather than a comment beside the code.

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

--- A client's request to move limit: its legs, and the id the client gives it. A client that
--- had no answer sends the request again, with the same id.
pub kind Transfer
  request: Text
  legs: List[Leg]

--- A record of the log: a leg of transaction `txn`, or the commit of `txn` with the id of the
--- request it serves. The legs of a transaction come before its commit, and a leg counts only
--- once its commit is on disk.
pub kind Record = Change(txn: Txn, account: Text, cents: Int) | Commit(txn: Txn, request: Text)

--- Why the process stopped.
pub kind Crash = | Crashed

--- The durable log on disk. `write` puts `record` at `position` and returns once it is
--- durable; a crash stops the process before it does.
pub capability Disk
  op write(position: Int, record: Record) -> Unit
    fails Crash

--- The client of the desk. `answer` tells it that its request is done; a crash before the
--- answer leaves the client without one.
pub capability Client
  op answer(request: Text) -> Unit
    fails Crash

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

--- Writes `transfer` ahead as transaction `txn`: its legs, then its commit with the request
--- id, each durable before the next. Gives whether every write returned, the commit last; on
--- a crash the process stops.
pub write_ahead(txn: Txn, transfer: Transfer, edit log: List[Record]) -> Bool
  uses @disk: Disk[write]
=
  var written = true
  for leg in transfer.legs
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
    const seal = Commit(txn, request: transfer.request)
    const sealed = attempt @disk.write(log.len, record: seal)
    when sealed
      is Err(failure) -> false
      is Ok(nothing) ->
        log = log.append(item: seal)
        true

--- Applies every leg of `txn`, which must be committed and later than the last one applied.
pub apply_all(txn: Txn, legs: List[Leg], commits: Set[Int], applied: Count,
  edit limits: Map[Text, Int]
) -> Unit
  requires commits.has(item: txn)
  requires txn > applied
=
  for leg in legs
    apply(txn, leg, commits, applied, edit limits)

--- Serves one request. A request whose commit is already on disk is answered from the log,
--- with no write and no change. Any other is written ahead, and only once its commit is
--- durable is it applied. Gives whether the request is committed;
--- on a crash the process stops.
pub put(transfer: Transfer, edit log: List[Record], edit commits: Set[Int],
  edit requests: Set[Text], edit last: Count, edit applied: Count, edit limits: Map[Text, Int]
) -> Bool
  ensures old(requests).has(item: transfer.request) implies limits == old(limits)
  ensures old(requests).has(item: transfer.request) implies log == old(log)
  ensures result implies requests.has(item: transfer.request)
  ensures not result implies limits == old(limits)
  ensures not result implies commits == old(commits)
  ensures not result implies requests == old(requests)
  uses @disk: Disk[write]
=
  if requests.has(item: transfer.request)
    true
  else
    const txn = next_txn(applied, edit last)
    const sealed = write_ahead(txn, transfer, edit log)
    if not sealed
      false
    else
      commits = commits.with(item: txn)
      requests = requests.with(item: transfer.request)
      apply_all(txn, legs: transfer.legs, commits, applied, edit limits)
      mark(txn, edit applied)
      true

--- The transactions whose commit is in `log`.
pub committed(log: List[Record]) -> Set[Int]
=
  var commits: Set[Int] = empty_set()
  for record in log
    when record
      is Change(txn, account, cents) -> unit
      is Commit(txn, request) ->
        commits = commits.with(item: txn)
  commits

--- The ids of the requests whose commit is in `log`.
pub requests_in(log: List[Record]) -> Set[Text]
=
  var requests: Set[Text] = empty_set()
  for record in log
    when record
      is Change(txn, account, cents) -> unit
      is Commit(txn, request) ->
        requests = requests.with(item: request)
  requests

--- The highest transaction number in `log`, committed or not.
pub highest_in(log: List[Record]) -> Count
=
  var highest: Count = 0
  for record in log
    when record
      is Change(txn, account, cents) ->
        raise(txn, edit highest)
      is Commit(txn, request) ->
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
      is Commit(txn, request) ->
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

--- A stand-in for the client, which has every answer.
pub handler answering() for Client
  op answer(request) = unit

--- A stand-in for the client, where the process crashes before it answers the request `lost`:
--- its commit is on disk, and the client was never told.
pub handler losing(lost: Text) for Client
  op answer(request) =
    if request == lost
      fail Crashed
    else
      unit

--- A process that starts on the log `log` holds on disk: it recovers its limits from the log,
--- then serves `transfers` in order, and answers each, until the last or a crash. Gives the
--- limits it holds at the end, which a crash loses.
pub serve(transfers: List[Transfer], edit log: List[Record]) -> Map[Text, Int]
  uses @disk: Disk[write]
  uses @client: Client[answer]
=
  var commits: Set[Int] = committed(log)
  var requests: Set[Text] = requests_in(log)
  var last: Count = highest_in(log)
  var applied: Count = 0
  var limits: Map[Text, Int] = empty_map()
  replay(log, commits, edit applied, edit limits)
  for transfer in transfers
    const done = put(transfer, edit log, edit commits, edit requests, edit last, edit applied,
      edit limits
    )
    stop when not done
    const told = attempt @client.answer(transfer.request)
    stop when not told.is_ok()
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
    is Commit(txn, request) -> "commit of {txn}, request {request}"

--- The opening limits of three branches, in cents.
pub opening() -> Transfer = Transfer(request: "opening",
  legs: [Leg(account: "north", cents: 500000), Leg(account: "south", cents: 300000),
    Leg(account: "west", cents: 200000)
  ]
)

--- A move of 50000 cents of limit from north to south.
pub first_move() -> Transfer = Transfer(request: "north-to-south",
  legs: [Leg(account: "north", cents: -50000), Leg(account: "south", cents: 50000)]
)

--- A move of 120000 cents of limit from south to west.
pub second_move() -> Transfer = Transfer(request: "south-to-west",
  legs: [Leg(account: "south", cents: -120000), Leg(account: "west", cents: 120000)]
)

--- The two moves.
pub moves() -> List[Transfer] = [first_move(), second_move()]

--- The day's requests: the opening, then the two moves.
pub day() -> List[Transfer] = [opening(), first_move(), second_move()]

--- The day with a crash at the write to `position`, and what recovery finds on disk.
pub after_crash(position: Int) -> Text
=
  const log = full(position)
  const commits = committed(log)
  "{log.len} records, {commits.len} committed; recovered {shown(recover(log))}"

--- The log on disk after the day with a crash at the write to `position`.
pub full(position: Int) -> List[Record]
=
  var log: List[Record] = []
  const lost = serve(day(),
    edit log
  ) with @disk = crashing(position: position), @client = answering()
  log

--- The limits the process holds at the end of the day with a crash at the write to
--- `position`: those a crash loses.
pub live(position: Int) -> Text
=
  var log: List[Record] = []
  const limits = serve(day(),
    edit log
  ) with @disk = crashing(position: position), @client = answering()
  shown(limits)

--- Recovers from the log of a crash at `position`, then replays the same log again onto the
--- limits and the mark recovered, as a replay onto a state restored with its mark would.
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
  const kept = serve(moves(), edit log) with @disk = crashing(position: 100), @client = answering()
  log

--- The log of a day where the process crashes after the commit of the first move is on disk,
--- before it answers, and of a restart where the client sends both moves again.
pub resent() -> List[Record]
=
  var log: List[Record] = []
  const lost = serve(day(),
    edit log
  ) with @disk = crashing(position: 100), @client = losing(lost: "north-to-south")
  const kept = serve(moves(), edit log) with @disk = crashing(position: 100), @client = answering()
  log

--- Runs the day with a crash at each of its ten writes in turn, then with none. Then crashes
--- in the first move, restarts, and serves the two moves again, the client never having
--- had their answer. Then loses the answer to a move whose commit is on disk, and serves
--- both moves again.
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
  const again = resent()
  @console.print("crash before the answer to north-to-south, then both moves sent again:")
  @console.print("  {again.len} records, {committed(again).len} committed; recovered {shown(recover(again))}")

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

test "a request sent again after its answer was lost is not written again"
  do resent().len
  expect result == 10

test "a request sent again after its answer was lost is applied once"
  do shown(recover(resent()))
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
  3: commit of 1, request opening
  4: change of 2: north -50000
  5: change of 3: north -50000
  6: change of 3: south 50000
  7: commit of 3, request north-to-south
  8: change of 4: south -120000
  9: change of 4: west 120000
  10: commit of 4, request south-to-west
recovered north 450000, south 230000, west 320000
crash before the answer to north-to-south, then both moves sent again:
  10 records, 3 committed; recovered north 450000, south 230000, west 320000
```

Four things to read in it:

- Each of the day's ten writes is a place where the process can crash before the write is durable, and the lines from `crash at write 0` to `crash at write 9` crash at each in turn. Writes 0 to 3 are the opening, writes 4 to 6 the first move, writes 7 to 9 the second. A crash at write 5 or 6 leaves the first leg of the first move, or both, on disk without a commit, and recovery applies neither leg.
- After the crash at write 5, the restarted process numbers its transactions from 3, past the 2 of the record at position 4, a whole record of a transaction that never committed. Recovery skips that record, since transaction 2 has no commit, and the limits end as in a day with no crash.
- A crash after the commit of a move is on disk and before the desk answers leaves the disk as a crash at the next write does, and leaves the client without its answer. The last lines show it: the answer to `north-to-south` is lost, and the client sends both moves again. The log already commits `north-to-south`, so `put` answers it with no write. The log ends with 10 records, as in a day with no crash, not 13, and the limits are those of a day with no crash.
- A crash during recovery is harmless: recovery writes nothing to the disk, so the next recovery reads the same log and computes the same limits.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test limits "a crash before the first commit leaves no limit" ... ok
test limits "a crash between the legs of a move applies neither leg" ... ok
test limits "a crash just after a commit keeps the transaction" ... ok
test limits "a restart numbers its transactions past one that never committed" ... ok
test limits "after the restart, the limits are those of a day with no crash" ... ok
test limits "a request sent again after its answer was lost is not written again" ... ok
test limits "a request sent again after its answer was lost is applied once" ... ok
test limits "with no crash, the limits the process holds are those it recovers from its log" ... ok
test limits "replaying twice gives the limits of replaying once" ... ok

9 tests: 9 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| A leg is applied only when its transaction is in the set of commits | proven | The first `requires` of `apply`, discharged in `apply_all`, whose own `requires` is discharged in `put` after `commits.with(item: txn)`, and in `replay` under the `has` test. |
| A `put` that does not commit, because a write crashed, changes neither the limits nor the two sets | proven | The `ensures` of `put` on a `false` result. `refused/1` below refutes them. |
| A request whose id is already committed is answered with no write and no change to the limits | proven | The first two `ensures` of `put`. |
| A request answered as committed has its id in the set of requests | proven | The third `ensures` of `put`. |
| A leg is applied only when its transaction is later than the last one applied | proven | The second `requires` of `apply` and of `apply_all`. In `put` it follows from the `ensures result > applied` of `next_txn`, in `replay` from the test. |
| The applied mark only moves forward, to the transaction just applied | proven | The `requires` and the two `ensures` of `mark`, and the test before its call in `replay`. |
| Transaction numbers only go up, and a new one is past the applied mark | proven | The three `ensures` of `next_txn`. |
| Each record recovery reads raises the highest number to at least its own | proven | The two `ensures` of `raise`. |
| Applying a leg leaves its account in the limits, and never lowers the number of accounts | proven | The two `ensures` of `apply`. |
| Transaction numbers are at least 1, and the counters never negative | proven | The kinds `Txn` and `Count`, refinements checked at each write. |
| `write_ahead` answers `true` only when every write of the request returned, the commit last | by construction | The order of its statements: it answers `true` only in the `Ok` arm of the commit write. Its contract states nothing, and a `put` that ignored its answer would check clean. |
| The set of commits, and the set of requests, hold exactly what has a commit record on disk | by construction | `put` adds to them only when `write_ahead` answers `true`, and `committed` and `requests_in` only from a `Commit` record of the log. The contracts cannot read the records of a list. |
| A restarted process numbers its transactions past every number in the log, committed or not | by construction | `highest_in` calls `raise` for every record, of either kind; that it does so for every record is the shape of its loop. Tested too: with the `Change` arm left out, the independent check below finds the legs of an uncommitted transaction applied under a reused number. |
| A restarted process knows every request the log commits | by construction | `serve` starts its set of requests from `requests_in(log)`. Tested too: started from an empty set, the independent check finds every request sent again after a lost answer counted twice. |
| Replay reads every record once, in log order, and stays inside the log | by construction | `for record in log`: there is no index to go out of the log. |
| The limits recovered are those of the requests that committed, each once | tested | The tests, the output of `una run .`, and an independent check in Python, described below. |
| Replaying the log twice gives the limits of replaying it once | tested | A test. The second pass applies nothing, since every transaction is at or below the mark. |
| A write that returned is on disk, whole, and stays there | assumed | The stand-in disk keeps every write that returned. A real disk keeps the promise only after a flush, `fsync`, and a crash in the middle of a write can leave a record half written. |
| A client sends a request again with the same id, and never gives one id to two different requests | assumed | The id is the client's. A different move sent under an id already committed is answered as done and never applied. |

The independent check is a model in Python of the rule itself, with no transaction numbers and no log records in it: after any sequence of runs, the limits recovered are the sums of the legs of each request whose every write returned, each request once, and a request already committed makes no write. It generated 80 workloads of 1 to 6 requests of 1 to 3 legs over five accounts, and ran each with a crash before every one of its writes, with a lost answer for every one of its requests, and with no crash, each followed by a restart where the client sent again every request it had no answer for: 1,223 cases, 285 of them with a lost answer. It also ran 500 workloads of 1 to 4 runs each, 1,208 runs in all, where each run sends new requests and some sent before, in a shuffled order, with a crash at a random write, a lost answer, or neither: 325 of the runs lose an answer. The Una program and the model agreed on the length of the log and on every limit, in every case. Two changes the verifier accepts are found by the check, in the first 301 of the 1,223 cases: with `put` not testing the request id (its first two `ensures` taken out with it), 73 differences, every one of the 73 lost answers among them; with `highest_in` skipping the `Change` records, 135.

Applying a transfer before its commit is on disk is refused. Here `put` adds the transaction to the set of commits and applies the legs before it calls `write_ahead`:

```diff include="program..refused/1:src/limits.una"
--- a/src/limits.una
+++ b/src/limits.una
@@ -139,13 +139,13 @@
     true
   else
     const txn = next_txn(applied, edit last)
+    commits = commits.with(item: txn)
+    apply_all(txn, legs: transfer.legs, commits, applied, edit limits)
     const sealed = write_ahead(txn, transfer, edit log)
     if not sealed
       false
     else
-      commits = commits.with(item: txn)
       requests = requests.with(item: transfer.request)
-      apply_all(txn, legs: transfer.legs, commits, applied, edit limits)
       mark(txn, edit applied)
       true
 
```

`una check .` answers with [U5001](/docs/errors/U5001/), twice: when `write_ahead` answers `false`, after a crash at any of its writes, `put` answers `false` with the limits and the set of commits changed. The counterexample gives `put` a set of commits that has grown by one and limits other than those it was given.

```text include="refused/1/expected/rendered.txt"
[U5001] Error: postcondition of `put` is refuted
     ╭─[ src/limits.una:146:7 ]
     │
 133 │   ensures not result implies limits == old(limits)
     │           ────────────────────┬───────────────────
     │                               ╰───────────────────── ensures clause
     │
 146 │       false
     │       ──┬──
     │         ╰──── postcondition of `put` is refuted
     │
     │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `not result implies limits == old(limits)` holds
     │
     │ Help 2: repair 2: adjust the `ensures` clause
     │
     │ Note 1: obligation ob-80e8c67ab4b6 (postcondition) is refuted: not result implies limits == old(limits)
     │
     │ Note 2: counterexample: applied = 0, commits = Set#0, commits.len = 1, last = 2437, limits = Map#1, log = List#0, requests = Set#1, requests.len = 0, transfer = Transfer#0, transfer.legs = List#0, transfer.request = Text#1
     │
     │ Note 3: run `una explain U5001` for an explanation
─────╯
[U5001] Error: postcondition of `put` is refuted
     ╭─[ src/limits.una:146:7 ]
     │
 134 │   ensures not result implies commits == old(commits)
     │           ─────────────────────┬────────────────────
     │                                ╰────────────────────── ensures clause
     │
 146 │       false
     │       ──┬──
     │         ╰──── postcondition of `put` is refuted
     │
     │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `not result implies commits == old(commits)` holds
     │
     │ Help 2: repair 2: adjust the `ensures` clause
     │
     │ Note 1: obligation ob-9732ad4bc9b5 (postcondition) is refuted: not result implies commits == old(commits)
     │
     │ Note 2: counterexample: applied = 0, commits = Set#0, commits.len = 1, last = 2437, limits = Map#0, log = List#0, requests = Set#1, requests.len = 0, transfer = Transfer#0, transfer.legs = List#0, transfer.request = Text#1
     │
     │ Note 3: run `una explain U5001` for an explanation
─────╯
```

Replaying a leg without its commit record is refused too. Here `replay` tests only the mark:

```diff include="program..refused/2:src/limits.una"
--- a/src/limits.una
+++ b/src/limits.una
@@ -192,7 +192,7 @@
   for record in log
     when record
       is Change(txn, account, cents) ->
-        if commits.has(item: txn) and txn > applied
+        if txn > applied
           apply(txn, leg: Leg(account, cents), commits, applied, edit limits)
       is Commit(txn, request) ->
         if txn > applied
```

`una check .` answers with [U5001](/docs/errors/U5001/), and the counterexample is a log of one `Change` record with an empty set of commits: a transaction that never committed.

```text include="refused/2/expected/rendered.txt"
[U5001] Error: precondition `commits.has(item: txn)` of this call is refuted
     ╭─[ src/limits.una:196:11 ]
     │
  69 │   requires commits.has(item: txn)
     │            ───────────┬──────────
     │                       ╰──────────── requires clause
     │
 196 │           apply(txn, leg: Leg(account, cents), commits, applied, edit limits)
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
@@ -192,7 +192,7 @@
   for record in log
     when record
       is Change(txn, account, cents) ->
-        if commits.has(item: txn) and txn > applied
+        if commits.has(item: txn)
           apply(txn, leg: Leg(account, cents), commits, applied, edit limits)
       is Commit(txn, request) ->
         if txn > applied
```

`una check .` answers with [U5001](/docs/errors/U5001/): the counterexample replays a leg of transaction 1 onto limits where transaction 1 is already applied, and the move would count twice. In this program recovery always starts from empty memory with the mark at 0, so the mark never skips a record of a recovery; it guards a replay onto a state that already holds applied transactions, as `twice` builds, and as a real store's recovery from a checkpoint does.

```text include="refused/3/expected/rendered.txt"
[U5001] Error: precondition `txn > applied` of this call is refuted
     ╭─[ src/limits.una:196:11 ]
     │
  70 │   requires txn > applied
     │            ──────┬──────
     │                  ╰──────── requires clause
     │
 196 │           apply(txn, leg: Leg(account, cents), commits, applied, edit limits)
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

Elsewhere a write-ahead log is part of a database or a storage library, and its rules live in that code: a page is written back only after the log records that changed it are flushed, recovery redoes a change only when the page's log sequence number is older than the record's, and a transaction's changes count only once its commit record is flushed. A service on top keeps a table of request ids, written in the same transaction, to answer a request it has seen. These rules are kept by careful code, by review, and by tests that kill the process at chosen points.

In Una the two rules of replay, "committed" and "not yet applied", are the preconditions of the one function that changes the state, and the write path states that a request that does not commit changes nothing; the verifier refutes a path that breaks either. That `write_ahead` answers `true` only once the commit is on disk, and that the set of commits matches the disk, is still the shape of the code, and the crash points are still found by tests, as elsewhere: here the disk and the client are capabilities, so a test hands the program a disk that crashes at the write it names, or a client whose answer is lost.

## Limits

- One process writes the log, and one recovers it. Concurrent writers, group commit and replication are not shown.
- The disk is a stand-in. A real write is durable only after a flush, and a crash in the middle of a write can leave a record half written; a real log puts a checksum on each record and stops replay at the first one that does not match. Not shown, and assumed here.
- The log grows without end, and recovery replays it from the start. A real one writes a checkpoint, a copy of the state with its applied mark, and replays only the records after it, then drops the records before it. Not shown; with a checkpoint, the mark is what keeps a transaction already in the copy from being applied again.
- The set of request ids grows with the log. A real service keeps the ids for a time, or per client, and answers an older request from elsewhere.
- The contracts speak of the two sets and the two counters, not of the records: the refinement language cannot read an element of a list. That the sets hold exactly what the log commits, and that the limits recovered equal the committed requests, rest on the code's shape and on the tests.
- Recovery costs O(R log T) for R records and T transactions: each record is one step of a `for` loop, with one `has` on the set of commits and at most one `get` and `set` on the limits, each O(log n), and the set of request ids adds O(log T) per commit. Writing a request of L legs costs O(L log n) in the same way, and the log grows in place. Measured: a day of 16,000, 32,000, 64,000 and 128,000 requests of two legs, written then recovered, ran in about 0.9, 1.5, 2.8 and 5.5 seconds of user time.
