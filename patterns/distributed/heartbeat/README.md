---
pattern: 1
title: Heartbeat
summary: A standby must take over when its primary stops, so it checks the primary's heartbeat at a fixed rate and counts the silence.
editions: ["0.5"]
codes: [U3027, U3029, U5001, U7008]
---

# Heartbeat

A standby that the host calls every 500 ms, with no `main`, and a count of silent ticks whose rules the verifier proves: a newer heartbeat resets it, a repeated one or a failed read adds to it, and a takeover is never undone.

## The problem

A shop runs its stock database on two machines. The primary takes every write, and the standby copies it, ready to take over. The primary sends a heartbeat, a number that grows by one each time, and the standby looks at the newest one every half second. If the primary stops, the standby must notice within a couple of seconds and take over, or the tills stop selling. It must not take over because of one lost packet, or because a replayed old heartbeat looked like a fresh one. And once it has taken over, it must not hand the role back on its own when the old primary wakes up: two machines that both take writes corrupt the stock.

## How it works

A heartbeat failure detector checks, at a fixed rate, whether the watched process has shown a sign of life since the last check. Each check with no new sign adds one to a count of silent checks; a sign sets the count back to 0. When the count reaches a limit, the process is presumed dead and the watcher acts, here by taking over. The limit trades speed for false alarms: 3 checks of 500 ms means a takeover about 1.5 s after the last heartbeat, and survives one or two lost ones. Reach for it when one process must act on another's failure and a clock is all there is; when several replicas must agree on who leads, a lease with fencing fits better ([Leader lease](/patterns/distributed/leader-lease/)).

Each tick of this entry's program goes through these steps:

```mermaid
flowchart TD
    accTitle: Every 500 ms the host calls step, which reads the primary's newest heartbeat. A newer one sets the silence to 0, and a repeated one or a failed read adds 1. At 3 the standby takes over, and it stays the primary from then on
    H[the host calls step, every 500 ms] --> R[read the primary's newest heartbeat]
    R --> N{newer than the last one seen}
    N -->|yes| Z[silence back to 0]
    N -->|no, or no answer| A[silence plus 1]
    A --> P{silence at 3}
    P -->|yes| T[the standby takes over, and stays primary]
    P -->|no| W[wait for the next tick]
    Z --> W
    T --> W
    W --> H
```

A real standby would also fence the old primary when it takes over, so that its writes are refused. This program only says so, in its output.

## Una's form

A program that works at a fixed rate does not write its own loop in Una. Its `ita.una` has a `drive` section instead of a `run entry`, and the host runs the loop: it calls `init` once, then `step` once per tick, and `on_stop` when the run is stopped (`spec/26 §2`). The section names the module, the tick period in milliseconds and a budget for one step:

```text include="program/ita.una"
ita standby
  version 0.1.0
  edition 0.5

run
  grants
    console

drive
  module standby
  ticks 500
  budget 100
```

The host keeps the time. Tick `k` is due `k × 500` ms after `init` returns, so the rate does not drift with the time each step takes, and `step` gets a `Tick` with its scheduled time, `at`, and `missed`, the number of due ticks the host skipped because a step was late. The host also stops the run: on Ctrl-C or SIGTERM it calls `on_stop` with the last state, and the run ends with exit code 0.

The state the host hands from one tick to the next is a value of one kind, which `init` returns and `step` takes as an `edit` parameter ([Kinds](/learn/kinds/), [Memory](/learn/memory/)):

```una include="program/src/standby.una#Standby"
--- What the standby knows of its primary: the newest heartbeat it has seen, the ticks in a
--- row since then, whether it has taken over, and the reads that failed.
pub kind Standby
  last: Int
  silent: Nat
  promoted: Bool
  failed_reads: Nat
```

The rules of the count are in two ordinary functions, with contracts the verifier proves ([Contracts](/learn/contracts/)). `step` only reads the heartbeat, calls one of them and prints:

```una include="program/src/standby.una#heard"
--- The standby after a read that gave heartbeat `beat`. Only a newer heartbeat counts: a
--- repeated or older one is silence.
pub heard(state: Standby, beat: Int) -> Standby
  ensures beat > state.last implies result.silent == 0 and result.last == beat
  ensures beat <= state.last implies result.silent == state.silent + 1
  ensures result.last >= state.last
  ensures state.promoted implies result.promoted
  ensures result.promoted == (state.promoted or result.silent >= silence_limit)
=
  if beat > state.last
    Standby(last: beat, silent: 0, promoted: state.promoted, failed_reads: state.failed_reads)
  else
    const silent = state.silent + 1
    Standby(last: state.last, silent: silent, promoted: state.promoted or silent >= silence_limit,
      failed_reads: state.failed_reads
    )
```

Three rules of the host shape the module, and `una check` enforces each:

- `step` has no caller to give a failure to, so it cannot declare `fails`. A read of the link that fails is handled inside it, with `attempt`, and counts as silence ([Results and failures](/learn/failure/)).
- No call of the host establishes a precondition, so none of the three functions has a `requires`. The checks live in the body, and the facts worth proving live in functions such as `heard`, which `step` calls.
- Each call of `step` must end. The host's loop is the only one that runs for ever.

A `requires` is refused on `step`, but an `ensures` is not: it states what every tick does, whatever the host gives it. `step` promises the two facts the standby depends on most, with `old(state)` the state the tick started from:

```una include="program/src/standby.una#step:header"
--- Reads the primary's newest heartbeat once for each tick, and takes over after
--- `silence_limit` ticks of silence.
pub step(edit state: Standby, input: Tick) -> Unit
  ensures old(state).promoted implies state.promoted
  ensures state.last >= old(state).last
  uses @console: Console[print]
```

What makes the form Una's own is that the loop, the clock and the stop belong to the host, so the standby's logic is a few ordinary functions: the verifier proves their contracts, and the tests call them with any state, without a clock or a running loop.

## The program

```una title="program/src/standby.una" verified="check, run, test" include="program/src/standby.una"
module standby

import std.drive (Tick)
import std.time (Millisecond, millisecond)

--- The ticks in a row without a newer heartbeat after which the standby takes over.
const silence_limit: Nat = 3

--- The period of the ticks: the same 500 ms as `ticks` in the `drive` section of ita.una.
const period: Int of Millisecond = 500 * millisecond

--- What the standby knows of its primary: the newest heartbeat it has seen, the ticks in a
--- row since then, whether it has taken over, and the reads that failed.
pub kind Standby
  last: Int
  silent: Nat
  promoted: Bool
  failed_reads: Nat

--- The link to the primary, which reports the sequence number of its newest heartbeat.
pub capability Heartbeats
  op latest() -> Int
    fails LinkDown

--- The link did not answer.
pub kind LinkDown = | NoAnswer

--- The standby before its first tick: no heartbeat seen yet.
pub init() -> Standby = Standby(last: 0, silent: 0, promoted: false, failed_reads: 0)

--- The standby after a read that gave heartbeat `beat`. Only a newer heartbeat counts: a
--- repeated or older one is silence.
pub heard(state: Standby, beat: Int) -> Standby
  ensures beat > state.last implies result.silent == 0 and result.last == beat
  ensures beat <= state.last implies result.silent == state.silent + 1
  ensures result.last >= state.last
  ensures state.promoted implies result.promoted
  ensures result.promoted == (state.promoted or result.silent >= silence_limit)
=
  if beat > state.last
    Standby(last: beat, silent: 0, promoted: state.promoted, failed_reads: state.failed_reads)
  else
    const silent = state.silent + 1
    Standby(last: state.last, silent: silent, promoted: state.promoted or silent >= silence_limit,
      failed_reads: state.failed_reads
    )

--- The standby after a read that failed: one more tick of silence.
pub unheard(state: Standby) -> Standby
  ensures result.silent == state.silent + 1
  ensures result.last == state.last
  ensures state.promoted implies result.promoted
  ensures result.promoted == (state.promoted or result.silent >= silence_limit)
=
  const silent = state.silent + 1
  Standby(last: state.last, silent: silent, promoted: state.promoted or silent >= silence_limit,
    failed_reads: state.failed_reads + 1
  )

--- A stand-in for the link: the primary's heartbeats as recorded at each tick of `period`, with
--- `None` where the link did not answer. Past the end of the recording, it does not answer.
pub handler recorded(at: Int of Millisecond, trace: List[Option[Int]]) for Heartbeats
  op latest() =
    when trace.at(index: at / period)
      is Some(entry) ->
        when entry
          is Some(beat) -> beat
          is None -> fail NoAnswer
      is None -> fail NoAnswer

--- A primary that beats, loses its link, falls silent, then comes back.
pub morning() -> List[Option[Int]] = [Some(41), None, Some(41), Some(41), Some(42)]

--- What one tick did, in a line: `before` and `after` are the standby on each side of it.
pub report(before: Standby, after: Standby) -> Text
=
  if after.failed_reads > before.failed_reads
    "no answer, silent {after.silent} of {silence_limit}"
  else if after.silent > 0
    "nothing newer than heartbeat {after.last}, silent {after.silent} of {silence_limit}"
  else if before.promoted
    "heartbeat {after.last}: the old primary is back and must be fenced"
  else
    "heartbeat {after.last}, primary alive"

--- Reads the primary's newest heartbeat once for each tick, and takes over after
--- `silence_limit` ticks of silence.
pub step(edit state: Standby, input: Tick) -> Unit
  ensures old(state).promoted implies state.promoted
  ensures state.last >= old(state).last
  uses @console: Console[print]
=
  const before = state
  const reading = attempt @beats.latest() with @beats = recorded(at: input.at, trace: morning())
  state = when reading
    is Ok(beat) -> heard(before, beat: beat)
    is Err -> unheard(before)
  @console.print("{input.at} ms: {report(before, after: state)}")
  if state.promoted and not before.promoted
    @console.print("{input.at} ms: primary silent too long, the standby takes over")

--- Says where the standby stopped.
pub on_stop(state: Standby) -> Unit
  uses @console: Console[print]
=
  const role = if state.promoted then "primary" else "standby"
  @console.print("stopped as {role} after heartbeat {state.last}; reads that failed: {state.failed_reads}")

test "a newer heartbeat ends the silence"
  do heard(Standby(last: 41, silent: 2, promoted: false, failed_reads: 1), beat: 42)
  expect result.silent == 0 and result.last == 42

test "a repeated or older heartbeat is silence"
  do heard(heard(Standby(last: 41, silent: 0, promoted: false, failed_reads: 0), beat: 41),
    beat: 40
  )
  expect result.silent == 2 and result.last == 41

test "a failed read is silence too, and is counted"
  do unheard(init())
  expect result.silent == 1 and result.failed_reads == 1

test "the third silent tick promotes the standby, and a heartbeat after it does not demote it"
  do heard(unheard(heard(heard(heard(init(), beat: 7), beat: 7), beat: 7)), beat: 8)
  expect result.promoted and result.silent == 0

test "two silent ticks do not promote it"
  do unheard(unheard(heard(init(), beat: 7)))
  expect not result.promoted

test "the recorded link has no answer at 500 ms"
  given @beats = recorded(at: 500 * millisecond, trace: morning())
  do @beats.latest()
  expect fails NoAnswer

test "the line of a tick says what happened"
  do report(Standby(last: 41, silent: 2, promoted: false, failed_reads: 1),
    after: Standby(last: 41, silent: 3, promoted: true, failed_reads: 1)
  )
  expect result == "nothing newer than heartbeat 41, silent 3 of 3"
```

The check runs it as `una run . --virtual-time --stop-after-iterations 5`: five ticks on a clock that starts at 0 and never waits, then `on_stop`. It prints:

```text include="program/expected/output.txt"
0 ms: heartbeat 41, primary alive
500 ms: no answer, silent 1 of 3
1000 ms: nothing newer than heartbeat 41, silent 2 of 3
1500 ms: nothing newer than heartbeat 41, silent 3 of 3
1500 ms: primary silent too long, the standby takes over
2000 ms: heartbeat 42: the old primary is back and must be fenced
stopped as primary after heartbeat 42; reads that failed: 1
```

Three things to read in it:

- At 0 ms the primary is alive. At 500 ms the link does not answer, which counts as silence. At 1000 and 1500 ms the link answers with heartbeat 41 again: the primary is up but stuck, and a repeated heartbeat is silence too. The third silent tick, at 1500 ms, makes the standby take over. At 2000 ms heartbeat 42 arrives; the silence ends, but the standby stays the primary and says the old one must be fenced.
- `step` ignores `missed`. Ticks the host skipped are a pause of the standby, not news about the primary, so they never count as silence: a standby that was late takes over later, never sooner. Under `--virtual-time` no step is late, and `missed` is always 0.
- The link is a capability, `Heartbeats`, and the run's link is a handler written in Una that replays a recording, installed by `step` with `with`. It finds the tick in the recording from the constant `period`, which must equal `ticks` in `ita.una`: una does not connect the two. The `uses` of the three functions are checked against the grants of `ita.una`, as those of `main` are, so `step` installs the stand-in itself. A real standby would read its primary over a host capability the package grants, such as `Http`.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test standby "a newer heartbeat ends the silence" ... ok
test standby "a repeated or older heartbeat is silence" ... ok
test standby "a failed read is silence too, and is counted" ... ok
test standby "the third silent tick promotes the standby, and a heartbeat after it does not demote it" ... ok
test standby "two silent ticks do not promote it" ... ok
test standby "the recorded link has no answer at 500 ms" ... ok
test standby "the line of a tick says what happened" ... ok

7 tests: 7 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| A heartbeat newer than the last one seen sets the silence to 0 and becomes the last one seen | proven | The first `ensures` of `heard`. |
| A repeated or older heartbeat adds one tick of silence | proven | The second `ensures` of `heard`. |
| A failed read adds one tick of silence and keeps the last heartbeat seen | proven | The first two `ensures` of `unheard`. |
| `step` gives a heartbeat to `heard` and a failed read to `unheard` | by construction | The two arms of the `when` in `step`; the run's output shows both. |
| The last heartbeat seen never goes back, in a tick | proven | The second `ensures` of `step`, which the third `ensures` of `heard` and the second of `unheard` prove. |
| The standby has taken over exactly when it had already, or the silence has reached 3 | proven | The last `ensures` of `heard` and of `unheard`. |
| A takeover is never undone by a later tick | proven | The first `ensures` of `step`, with `old(state)` the state the tick started from, which the fourth `ensures` of `heard` and the third of `unheard` prove. |
| `step` declares no failure, no precondition and no divergence | proven | Rules of the checker for a driven module (`spec/26 §2`, §5); the overlays below show each. |
| `init`, `step` and `on_stop` agree on the type of the state | tested | `una run` and `una build` refuse a module whose shapes differ, with exit code 2 (`spec/26 §2` rule 2); the check's run of the program shows these shapes pass. |
| Ticks skipped by the host never count as silence | by construction | `step` does not read `missed`. |
| A step ends within its budget of 100 ms | not checked | una 0.6.0 records the budget and does not stop a step that exceeds it (`spec/26 §2` rule 4). |
| The counts after a stuck primary, a failed read, and a return after a takeover; the replayed link has no answer at 500 ms | tested | Seven tests, for the states they name. |
| The primary beats at least once per tick of 500 ms, its number grows with each beat, and the link reports the newest | assumed | A fact about the primary and the link. A primary that beats every 1 s looks silent on every other tick, and one that beats every 1.5 s or slower is taken over while alive. |
| The primary's numbers start above 0 and never start again | assumed | `init` starts from 0. A primary that restarts and counts from 1 again is silent until it passes its old number; a real detector pairs the number with an epoch that each restart raises. |
| 1.5 s of silence means the primary is down, not slow | assumed | The limit is a choice of the operator; a primary paused longer than that is taken over while alive, which is why the old primary must be fenced. |

Each proven row was checked by a mutation: each of twelve one-line changes to `heard` and `unheard` (a `>=` for a `>`, a count left unchanged, a takeover forgotten, `>` for `>=` at the limit, and the others), and each of three changes to `step` (a demotion after the call, `last` set back to 0, a failed read that starts over from `init`), makes `una check` refuse the package with U5001. A `step` that keeps the state as it was on a failed read still checks: that it calls `unheard` is by construction, and the table says so.

A step that assumes the host is on time is refused. Here `step` requires that no tick was skipped:

```diff include="program..refused/1:src/standby.una"
--- a/src/standby.una
+++ b/src/standby.una
@@ -86,6 +86,7 @@
 --- Reads the primary's newest heartbeat once for each tick, and takes over after
 --- `silence_limit` ticks of silence.
 pub step(edit state: Standby, input: Tick) -> Unit
+  requires input.missed == 0
   ensures old(state).promoted implies state.promoted
   ensures state.last >= old(state).last
   uses @console: Console[print]
```

`una check .` answers with [U7008](/docs/errors/U7008/), at the `drive` section of `ita.una`: the host calls `step` with whatever tick is due, and nothing would prove the condition.

```text include="refused/1/expected/rendered.txt"
[U7008] Error: the `drive` section's module `standby` declares `requires` on `step`, which no call of the host establishes, so nothing would prove it
    ╭─[ ita.una:10:10 ]
    │
 10 │   module standby
    │          ───┬───
    │             ╰───── the `drive` section's module `standby` declares `requires` on `step`, which no call of the host establishes, so nothing would prove it
    │
    ├─[ src/standby.una:89:3 ]
    │
 89 │   requires input.missed == 0
    │   ─────────────┬────────────
    │                ╰────────────── the `requires` clause
    │
    │ Help: repair 1: remove the `requires` clause from `step` and check the condition in its body
    │
    │ Note: run `una explain U7008` for an explanation
────╯
```

A step that lets the link's failure escape is refused. Here `step` declares `fails LinkDown` and passes the failure on:

```diff include="program..refused/2:src/standby.una"
--- a/src/standby.una
+++ b/src/standby.una
@@ -89,12 +89,12 @@
   ensures old(state).promoted implies state.promoted
   ensures state.last >= old(state).last
   uses @console: Console[print]
+  fails LinkDown
 =
   const before = state
-  const reading = attempt @beats.latest() with @beats = recorded(at: input.at, trace: morning())
-  state = when reading
-    is Ok(beat) -> heard(before, beat: beat)
-    is Err -> unheard(before)
+  const beat = @beats.latest() with @beats = recorded(at: input.at, trace: morning())
+    if error pass
+  state = heard(before, beat: beat)
   @console.print("{input.at} ms: {report(before, after: state)}")
   if state.promoted and not before.promoted
     @console.print("{input.at} ms: primary silent too long, the standby takes over")
```

`una check .` answers with [U3029](/docs/errors/U3029/): the host has no caller to give the failure to. A standby whose read fails must count the silence, not stop.

```text include="refused/2/expected/rendered.txt"
[U3029] Error: `step` of the driven module `standby` declares `fails`, but the host has no caller to give a failure to
    ╭─[ src/standby.una:92:3 ]
    │
 92 │   fails LinkDown
    │   ───────┬──────
    │          ╰──────── `step` of the driven module `standby` declares `fails`, but the host has no caller to give a failure to
    │
    │ Help: repair 1: handle each failure inside `step`, with `if error use` or `attempt`, and remove the `fails` clause
    │
    │ Note: run `una explain U3029` for an explanation
────╯
```

A replayed heartbeat that counts as a sign of life is refused. Here `heard` takes a heartbeat equal to the last one seen as a new one:

```diff include="program..refused/3:src/standby.una"
--- a/src/standby.una
+++ b/src/standby.una
@@ -37,7 +37,7 @@
   ensures state.promoted implies result.promoted
   ensures result.promoted == (state.promoted or result.silent >= silence_limit)
 =
-  if beat > state.last
+  if beat >= state.last
     Standby(last: beat, silent: 0, promoted: state.promoted, failed_reads: state.failed_reads)
   else
     const silent = state.silent + 1
```

`una check .` answers with [U5001](/docs/errors/U5001/): with heartbeat 0 seen and heartbeat 0 read again, the silence would be 0 where the contract says one more tick.

```text include="refused/3/expected/rendered.txt"
[U5001] Error: postcondition of `heard` is refuted
    ╭─[ src/standby.una:41:5 ]
    │
 35 │   ensures beat <= state.last implies result.silent == state.silent + 1
    │           ──────────────────────────────┬─────────────────────────────
    │                                         ╰─────────────────────────────── ensures clause
    │
 41 │     Standby(last: beat, silent: 0, promoted: state.promoted, failed_reads: state.failed_reads)
    │     ─────────────────────────────────────────────┬────────────────────────────────────────────
    │                                                  ╰────────────────────────────────────────────── postcondition of `heard` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `beat <= state.last implies result.silent == state.silent + 1` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-07eb73602354 (postcondition) is refuted: beat <= state.last implies result.silent == state.silent + 1
    │
    │ Note 2: counterexample: beat = 0, result = Standby#1, result.silent = 0, state = Standby#0, state.failed_reads = 0, state.last = 0, state.promoted = false, state.silent = 0
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

A step that may wait for ever, for the link to answer, is refused. Here `step` says `diverges`, as a function with a `for ever` loop must:

```diff include="program..refused/4:src/standby.una"
--- a/src/standby.una
+++ b/src/standby.una
@@ -89,6 +89,7 @@
   ensures old(state).promoted implies state.promoted
   ensures state.last >= old(state).last
   uses @console: Console[print]
+  diverges
 =
   const before = state
   const reading = attempt @beats.latest() with @beats = recorded(at: input.at, trace: morning())
```

`una check .` answers with [U3027](/docs/errors/U3027/): each call of `step` must end, since the host's loop is the only one that runs for ever.

```text include="refused/4/expected/rendered.txt"
[U3027] Error: `step` of the driven module `standby` says `diverges`, but the host's loop is the only one that runs forever: each call of `step` must end
    ╭─[ src/standby.una:92:3 ]
    │
 92 │   diverges
    │   ────┬───
    │       ╰───── `step` of the driven module `standby` says `diverges`, but the host's loop is the only one that runs forever: each call of `step` must end
    │
    │ Note: run `una explain U3027` for an explanation
────╯
```

## What it replaces elsewhere

Elsewhere a heartbeat monitor is often a thread that sleeps for the period, wakes, checks a timestamp and sleeps again, with its count in a field that a timer callback updates. Its rate drifts with the time each check takes, a test either waits for real time or replaces the clock through a hook, and stopping it cleanly is code of its own.

In Una the host owns the loop and the clock: the rate does not drift, a late tick is reported in `missed` instead of piling up, a stop runs `on_stop`, and `--virtual-time` gives a run that prints the same on every machine. The count is a value with proven rules, and its functions are tested like any others.

## Limits

- The program watches one primary. Watching several would keep a count per node, in a `Map` the state holds; the rules per node are the same.
- The limit of 3 silent ticks is fixed. A detector that adapts its limit to the observed spread of arrival times, such as a phi accrual detector, takes over sooner on a steady network and later on a noisy one; it is not shown.
- Taking over and fencing are only printed here. Fencing, so that the old primary's writes are refused, is what makes a takeover safe ([Leader lease](/patterns/distributed/leader-lease/)), and it needs the storage's help.
- The budget of 100 ms is recorded, and does not stop a step in una 0.6.0. A step that takes longer makes the host skip ticks, which `missed` reports.
- The verifier proves the rules of the count. It does not prove that 1.5 s of silence means a dead primary: a failure detector over a network that can delay messages can always be wrong, and the fencing covers that case.
- A driven program has no `main`, so `una run .` runs until it is stopped. The check stops it after five ticks.
