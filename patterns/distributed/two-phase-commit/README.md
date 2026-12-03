---
pattern: 1
title: Two-phase commit
summary: One change spans several databases, and it must take effect in all of them or in none, even when one says no or does not answer.
editions: ["0.5"]
codes: [U3007, U5001]
---

# Two-phase commit

Votes folded into a decision by a step whose contract lets only a yes keep a commit, and a decision log the coordinator owns.

## The problem

An order touches three databases, each owned by another service: the orders, the stock and the billing. The order must be in all three or in none. So a coordinator first asks each database to prepare: to check that it can make the change, hold what it needs, and vote. If every vote is yes, the coordinator decides to commit; if one vote is no, or one database does not answer, it decides to abort. It writes the decision down, then tells every database. A coordinator that commits after a missing vote leaves the three databases disagreeing, and nothing in the code would show it.

## How it works

Two-phase commit makes one change across several databases happen everywhere or nowhere. A coordinator runs it in two rounds. In the first, it asks every participant to prepare: to check that it can make the change, keep what it needs, and vote yes or no. Only if every vote is yes does it decide to commit; a no, or a participant that does not answer, makes it abort. It writes the decision down, and in the second round it tells every participant, who commits or rolls back. Reach for it when a change must stay consistent across stores that each have their own transactions, and the stores can wait for the coordinator; it trades speed and availability for agreement.

The coordinator of this entry asks the participants in turn, and stops asking at the first vote that is not a yes:

```mermaid
sequenceDiagram
    accTitle: The coordinator asks orders, stock and billing to prepare in turn, decides, writes the decision to its log, then tells each of them
    participant C as Coordinator
    participant O as orders
    participant S as stock
    participant B as billing
    Note over C,B: Phase 1, prepare: in order, stopping at the first vote that is not a yes
    C->>O: prepare(txn)
    O-->>C: yes
    C->>S: prepare(txn)
    S-->>C: yes
    C->>B: prepare(txn)
    B-->>C: yes, no, or no answer
    Note right of C: commit only if every vote was yes, else abort, and write the decision to the log
    Note over C,B: Phase 2, decide: every participant is told
    C->>O: apply or roll_back
    C->>S: apply or roll_back
    C->>B: apply or roll_back
```

## Una's form

The databases are reached through a capability ([Capabilities](/learn/capabilities/)). `prepare` may fail, as a call over a network may; `apply` and `roll_back` declare no failure ([Results and failures](/learn/failure/)). The operation that commits is named `apply`, since `commit` is a word reserved for a later edition of Una:

```una include="program/src/coordinator.una#Participants"
--- The participants of a transaction: databases each owned by another service, reached
--- over the network and named in every call. `prepare` asks one to get ready and gives its
--- vote; `apply` and `roll_back` tell it the decision.
pub capability Participants
  op prepare(name: Text, txn: Int) -> Bool
    fails PrepareError
  op apply(name: Text, txn: Int) -> Unit
  op roll_back(name: Text, txn: Int) -> Unit
```

A vote is a value of a sum kind ([Kinds](/learn/kinds/)), and a failed `prepare` becomes the vote `Missing`, at the call:

```una include="program/src/coordinator.una#vote_of"
--- One participant's vote: the yes or no it gave, or `Missing` when its prepare failed.
pub vote_of(name: Text, txn: Int) -> Vote
  uses @participants: Participants[prepare]
=
  const answer = attempt @participants.prepare(name, txn: txn)
  when answer
    is Ok(ready) -> if ready then Yes else No
    is Err(failure) -> Missing
```

The decision is a fold over the votes: it starts at `Commit`, and `combine` takes one more vote into it. Its contract is the rule of the protocol for one step: the result is a commit only when the vote is a yes and the decision so far is a commit ([Contracts](/learn/contracts/)).

```una include="program/src/coordinator.una#combine"
--- Folds one more vote into the decision so far. Only a yes keeps a commit, and nothing
--- turns an abort back into a commit.
pub combine(decision: Decision, vote: Vote) -> Decision
  ensures result is Commit implies vote is Yes
  ensures result is Commit implies decision is Commit
=
  if vote is Yes then decision else Abort
```

The coordinator folds the votes, stops at the first that is not a yes, writes the decision to its log, an `edit` parameter, and then tells every participant ([Loops](/learn/loops/), [Memory](/learn/memory/)):

```una include="program/src/coordinator.una#run"
--- Runs transaction `txn` over the participants `names`. Phase 1 asks each to prepare,
--- and stops at the first vote that is not a yes. The decision is written to the log, and
--- only then, in phase 2, is every participant told it. Gives the decision.
pub run(txn: Int, names: List[Text], edit log: List[Logged]) -> Decision
  ensures log.len == old(log).len + 1
  uses @participants: Participants[prepare, apply, roll_back]
=
  var decision = Commit
  for name in names
    const vote = vote_of(name, txn: txn)
    decision = combine(decision, vote: vote)
    stop when decision is Abort
  log = log.append(item: Logged(txn: txn, decision: decision))
  for name in names
    when decision
      is Commit -> @participants.apply(name, txn: txn)
      is Abort -> @participants.roll_back(name, txn: txn)
  decision
```

What makes the form Una's own is that the two ways a vote can be lost are both in view. A `no` is a value that `combine` must fold, and its contract refuses a fold that lets it through. A participant that does not answer is a failure of `prepare`, which the checker makes the coordinator handle at the call.

## The program

```una title="program/src/coordinator.una" verified="check, run, test" include="program/src/coordinator.una"
module coordinator

--- Why a participant gave no vote: it did not answer.
pub kind PrepareError = | NoAnswer

--- A participant's vote: ready to commit, not ready, or no answer at all.
pub kind Vote = Yes | No | Missing

--- What the coordinator decides for a transaction.
pub kind Decision = Commit | Abort

--- The participants of a transaction: databases each owned by another service, reached
--- over the network and named in every call. `prepare` asks one to get ready and gives its
--- vote; `apply` and `roll_back` tell it the decision.
pub capability Participants
  op prepare(name: Text, txn: Int) -> Bool
    fails PrepareError
  op apply(name: Text, txn: Int) -> Unit
  op roll_back(name: Text, txn: Int) -> Unit

--- A line of the coordinator's decision log.
pub kind Logged
  txn: Int
  decision: Decision

--- One participant's vote: the yes or no it gave, or `Missing` when its prepare failed.
pub vote_of(name: Text, txn: Int) -> Vote
  uses @participants: Participants[prepare]
=
  const answer = attempt @participants.prepare(name, txn: txn)
  when answer
    is Ok(ready) -> if ready then Yes else No
    is Err(failure) -> Missing

--- Folds one more vote into the decision so far. Only a yes keeps a commit, and nothing
--- turns an abort back into a commit.
pub combine(decision: Decision, vote: Vote) -> Decision
  ensures result is Commit implies vote is Yes
  ensures result is Commit implies decision is Commit
=
  if vote is Yes then decision else Abort

--- Runs transaction `txn` over the participants `names`. Phase 1 asks each to prepare,
--- and stops at the first vote that is not a yes. The decision is written to the log, and
--- only then, in phase 2, is every participant told it. Gives the decision.
pub run(txn: Int, names: List[Text], edit log: List[Logged]) -> Decision
  ensures log.len == old(log).len + 1
  uses @participants: Participants[prepare, apply, roll_back]
=
  var decision = Commit
  for name in names
    const vote = vote_of(name, txn: txn)
    decision = combine(decision, vote: vote)
    stop when decision is Abort
  log = log.append(item: Logged(txn: txn, decision: decision))
  for name in names
    when decision
      is Commit -> @participants.apply(name, txn: txn)
      is Abort -> @participants.roll_back(name, txn: txn)
  decision

--- A decision as a word.
pub word(decision: Decision) -> Text
=
  when decision
    is Commit -> "commit"
    is Abort -> "abort"

--- Where the stand-ins say what the participants did.
pub capability Log
  op line(text: Text) -> Unit

--- A stand-in for the participants: those in `refusing` vote no, those in `down` do not
--- answer, and every other one votes yes.
pub handler cluster(refusing: List[Text], down: List[Text]) for Participants
  uses @log: Log[line]
  op prepare(name, txn) =
    if down.contains(item: name)
      @log.line("  {name}: no answer")
      fail NoAnswer
    else
      const ready = not refusing.contains(item: name)
      @log.line("  {name}: prepared {txn}, ready {ready}")
      ready
  op apply(name, txn) = @log.line("  {name}: committed {txn}")
  op roll_back(name, txn) = @log.line("  {name}: rolled back {txn}")

--- A log that prints.
pub handler printed() for Log
  uses @console: Console[print]
  op line(text) = @console.print(text)

--- A log that keeps nothing.
pub handler silent() for Log
  op line(text) = unit

--- The three databases an order touches.
pub databases() -> List[Text] = ["orders", "stock", "billing"]

--- Runs transaction `txn` with the participants in the states given, and logs its decision.
pub transact(txn: Int, refusing: List[Text], down: List[Text], edit log: List[Logged]) -> Decision
  uses @log: Log[line]
=
  const decided = run(txn, names: databases(),
    edit log
  ) with @participants = cluster(refusing: refusing, down: down)
  decided

--- One transaction on a fresh log: its decision, and the length of the log after it.
pub outcome(refusing: List[Text], down: List[Text]) -> Text
  uses @log: Log[line]
=
  var log: List[Logged] = []
  const decided = transact(1, refusing: refusing, down: down, edit log)
  "{word(decided)}, {log.len} logged"

--- One transaction with the participants installed by the caller, as a word.
pub decide(names: List[Text]) -> Text
  uses @participants: Participants[prepare, apply, roll_back]
=
  var log: List[Logged] = []
  const decided = run(1, names: names, edit log)
  word(decided)

--- Three transactions: every participant ready, one that votes no, one that does not
--- answer. Then the coordinator's log.
pub main() -> Unit
  uses @console: Console[print]
=
  var log: List[Logged] = []
  const first = transact(1, refusing: [], down: [], edit log) with @log = printed()
  @console.print("txn 1: {word(first)}")
  const second = transact(2, refusing: ["stock"], down: [], edit log) with @log = printed()
  @console.print("txn 2: {word(second)}")
  const third = transact(3, refusing: [], down: ["billing"], edit log) with @log = printed()
  @console.print("txn 3: {word(third)}")
  for entry in log
    @console.print("log: txn {entry.txn} {word(entry.decision)}")

test "every participant ready commits"
  given @log = silent()
  do outcome(refusing: [], down: [])
  expect result == "commit, 1 logged"

test "one no vote aborts"
  given @log = silent()
  do outcome(refusing: ["billing"], down: [])
  expect result == "abort, 1 logged"

test "one participant that does not answer aborts"
  given @log = silent()
  do outcome(refusing: [], down: ["orders"])
  expect result == "abort, 1 logged"

test "after a no vote, the participants are told to roll back"
  given @log = silent()
  given @participants = cluster(refusing: ["stock"], down: [])
  do decide(databases())
  expect result == "abort"
  expect performed @participants.roll_back
```

`una run .` prints:

```text include="program/expected/output.txt"
  orders: prepared 1, ready true
  stock: prepared 1, ready true
  billing: prepared 1, ready true
  orders: committed 1
  stock: committed 1
  billing: committed 1
txn 1: commit
  orders: prepared 2, ready true
  stock: prepared 2, ready false
  orders: rolled back 2
  stock: rolled back 2
  billing: rolled back 2
txn 2: abort
  orders: prepared 3, ready true
  stock: prepared 3, ready true
  billing: no answer
  orders: rolled back 3
  stock: rolled back 3
  billing: rolled back 3
txn 3: abort
log: txn 1 commit
log: txn 2 abort
log: txn 3 abort
```

Three things to read in it:

- Transaction 2 stops asking at the stock's no: billing is never asked to prepare, and all three are told to roll back. Once the decision is an abort, no later vote can change it, so asking further would only make billing hold what it does not need.
- Transaction 3 asks all three, and billing does not answer. Its missing vote aborts the transaction like a no.
- The participants are a stand-in written in Una, with lists of the databases that vote no and those that do not answer. Real databases, and the network between, are assumed.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test coordinator "every participant ready commits" ... ok
test coordinator "one no vote aborts" ... ok
test coordinator "one participant that does not answer aborts" ... ok
test coordinator "after a no vote, the participants are told to roll back" ... ok

4 tests: 4 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| One fold step keeps a commit only for a yes | proven | The first `ensures` of `combine`. |
| Once the decision is an abort, no later vote turns it back into a commit | proven | The second `ensures` of `combine`: a commit after the step needs a commit before it. |
| The decision is a commit only when every vote folded was a yes | by construction | It follows from the two `ensures` of `combine` by induction over the loop, which no tool states: the refinement language has no quantifier over the votes. Stopping at the first abort is sound because of the second `ensures`. |
| A participant that does not answer is handled at the call | proven | A rule of the checker: `prepare` declares a failure, so its call is wrapped in `attempt`, and the failure becomes `Missing`. |
| Telling a participant the decision cannot fail | proven | `apply` and `roll_back` declare no failure. |
| Each transaction adds exactly one line to the decision log | proven | The `ensures` of `run`. |
| The decision is logged before any participant is told it | by construction | The order of the statements in `run`. |
| All yes commits; one no aborts; one missing answer aborts | tested | Three tests, and the output of `una run .`, for the participants they name. |
| After a no vote, the participants are told to roll back | tested | A test with `expect performed`. It does not check the count or the order. |
| A participant that voted yes can commit later, whatever happens to it in between | assumed | The promise of `prepare`: a real database writes what it holds to its own log before it votes. |
| A participant told the decision applies it | assumed | `apply` and `roll_back` cannot fail as declared; a real client keeps that promise by retrying until the participant confirms. |

A fold that lets a missing vote through is refused. Here `combine` aborts on a `No` only:

```diff include="program..refused/1:src/coordinator.una"
--- a/src/coordinator.una
+++ b/src/coordinator.una
@@ -38,7 +38,7 @@
   ensures result is Commit implies vote is Yes
   ensures result is Commit implies decision is Commit
 =
-  if vote is Yes then decision else Abort
+  if vote is No then Abort else decision
 
 --- Runs transaction `txn` over the participants `names`. Phase 1 asks each to prepare,
 --- and stops at the first vote that is not a yes. The decision is written to the log, and
```

`una check .` answers with [U5001](/docs/errors/U5001/), and the counterexample is a `Missing` vote folded into a commit:

```text include="refused/1/expected/rendered.txt"
[U5001] Error: postcondition of `combine` is refuted
    ╭─[ src/coordinator.una:41:33 ]
    │
 38 │   ensures result is Commit implies vote is Yes
    │           ──────────────────┬─────────────────
    │                             ╰─────────────────── ensures clause
    │
 41 │   if vote is No then Abort else decision
    │                                 ────┬───
    │                                     ╰───── postcondition of `combine` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `result is Commit implies vote is Yes` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-9a12e88a61df (postcondition) is refuted: result is Commit implies vote is Yes
    │
    │ Note 2: counterexample: decision = Commit, result = Commit, vote = Missing
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

A coordinator that assumes every participant answers is refused too. Here `vote_of` calls `prepare` without handling its failure:

```diff include="program..refused/2:src/coordinator.una"
--- a/src/coordinator.una
+++ b/src/coordinator.una
@@ -27,10 +27,8 @@
 pub vote_of(name: Text, txn: Int) -> Vote
   uses @participants: Participants[prepare]
 =
-  const answer = attempt @participants.prepare(name, txn: txn)
-  when answer
-    is Ok(ready) -> if ready then Yes else No
-    is Err(failure) -> Missing
+  const ready = @participants.prepare(name, txn: txn)
+  if ready then Yes else No
 
 --- Folds one more vote into the decision so far. Only a yes keeps a commit, and nothing
 --- turns an abort back into a commit.
```

`una check .` answers with [U3007](/docs/errors/U3007/), at the call:

```text include="refused/2/expected/rendered.txt"
[U3007] Error: `@participants.prepare` can fail with `PrepareError`; handle the failure with an `if error` clause, or wrap the call in `attempt`
    ╭─[ src/coordinator.una:30:17 ]
    │
 30 │   const ready = @participants.prepare(name, txn: txn)
    │                 ──────────────────┬──────────────────
    │                                   ╰──────────────────── `@participants.prepare` can fail with `PrepareError`; handle the failure with an `if error` clause, or wrap the call in `attempt`
    │
    │ Note: run `una explain U3007` for an explanation
────╯
```

## What it replaces elsewhere

Elsewhere two-phase commit is usually built into a transaction manager, or into the databases themselves, through a protocol such as XA. The rule "commit only on every yes" lives in that manager, and a timeout on a vote is a setting of it.

In Una the same coordinator is a function. The rule is the contract of its fold step, a lost answer is a failure the checker makes it handle, and the operations it may perform on the participants are listed in its header. Where a step can be undone after the fact, a [Saga](/patterns/distributed/saga/) avoids holding the participants at all: each one commits at once, and a later failure is answered with an undo. Two-phase commit holds every participant until the decision, and in exchange every participant ends with the same outcome, and none has to undo a change the others kept. The decision reaches the participants one at a time, so a reader of two of them can still see it applied in one and not yet in the other.

## Limits

- The coordinator blocks the participants. Between its vote and the decision, a participant that voted yes holds what it prepared, and cannot commit or abort on its own. If the coordinator crashes in that window, they wait until it comes back and reads its log. This program keeps the log in memory, so a crash loses it: a real coordinator writes it to a store that survives. Not checked here.
- A participant that does not answer fails here at once. A real one hangs, so a real coordinator puts a deadline on each `prepare`, with `within`, as in [Timeout](/patterns/distributed/timeout/), and counts a vote past its deadline as a no.
- Recovery is not shown: reading the log after a restart and telling the participants again.
- A participant's promise to commit after a yes vote is assumed, and so is the durability of its own log.
- The verifier proves each fold step, not the whole fold. "Every vote was a yes" is a claim over the list, which the refinement language cannot state, so it rests on the induction above and on the tests.
- An empty list of participants commits: the fold starts at `Commit` and no vote changes it. A real coordinator refuses a transaction with no participants.
- `roll_back` is sent to every participant, those never asked included. A real participant treats a rollback of a transaction it does not know as done.
