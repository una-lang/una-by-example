---
pattern: 1
title: Capability-scoped audit log
summary: A refund service must write every decision to an audit log, and must not be able to read the log, rewrite it, or hand it to anyone else.
editions: ["0.5"]
codes: [U2002, U3002, U3004, U3005]
---

# Capability-scoped audit log

An audit log reached only through a declared capability: the code that decides refunds may append to it and do nothing else, the code that audits may read it and not write, and no code can keep the log or pass it on.

## The problem

A payment team pays refunds automatically below a limit, and every decision must be in an audit log that the finance team checks against the payments made. The log is only worth something if the code that decides refunds cannot tamper with it: it must write each decision before the decision takes effect, it must not read the log to decide, and it must not keep a handle to the log that some other code, later, could use to write entries of its own. The auditor's code needs the opposite: to read, and never to write.

## How it works

The pattern is least authority: each part of the program gets the narrowest access to the log that its job needs, and no way to widen it.

- The deciding code gets `append` only. It writes the entry before it returns the decision, so a decision the log did not take is never returned: the refund is held instead.
- The auditing code gets `read` only.
- Neither can store the log, return it, or give it to code that was not granted it.
- Which log a function writes to is chosen by its caller, with `with`. Here `main` chooses; any caller of `decide` could choose another handler, so the routing to the real log is a property of the code that calls, not of `decide`.

```mermaid
flowchart LR
    accTitle: main binds the Audit capability with with. run_batch and decide hold Audit with append only, and write one entry per refund to the printed or the full handler. approvals_on_record holds Audit with read only, and reads the entries of the stored handler. Neither can store or return the capability
    M["main: binds @audit with with"] --> B["run_batch: Audit append"]
    B --> D["decide: Audit append"]
    D -->|"append an entry, then return the decision"| L["printed or full handler"]
    M --> R["approvals_on_record: Audit read"]
    R -->|"read"| S["stored handler"]
```

Reach for it whenever a part of a system should be able to cause one kind of effect and no other: a logger, a metrics sink, a payment gateway, a file in one directory. When every part of the program may do everything, the declarations add nothing.

## Una's form

A capability is declared with its operations ([capabilities](/learn/capabilities/)). This one has two:

```una include="program/src/refunds.una#Audit"
--- The audit log: a service of its own, which keeps every entry it takes. A function reaches it
--- only through the operations it declares.
pub capability Audit
  op append(entry: Text) -> Unit
    fails AuditError
  op read() -> List[Text]
```

A function names the capability, and the operations it may use, in `uses`. `decide` declares `Audit[append]`:

```una include="program/src/refunds.una#decide:header"
--- Decides one refund and records the decision. A refund above `limit` cents needs a person, so
--- it is rejected here. The entry is written before the decision is returned: a decision the log
--- did not take is never returned.
pub decide(refund: Refund, limit: Int) -> Decision
  uses @audit: Audit[append]
  fails HoldError
```

and the auditor's function declares `Audit[read]`:

```una include="program/src/refunds.una#approvals_on_record:header"
--- How many approvals the log holds: what an auditor checks against the payments made. It may
--- read the log and cannot write to it.
pub approvals_on_record() -> Int
  uses @audit: Audit[read]
```

A capability is not a value: it cannot be the type of a field, a parameter, a result or an element of a list, and `@audit` cannot be used where a value goes ([authority](/learn/authority/)). It passes only by name, from a function that has it to a function it calls that declares it, and a caller can bind it to a handler with `with` for the calls it makes. A `pub` function declares its `uses`; a private function's are inferred from its body. So the authority of every function is, written or inferred, in its header, and `una report` lists it:

```text include="program/expected/commands/report.txt#L8-L14"
authority:
  refunds.approvals_on_record (pub): @audit: Audit[read]
  refunds.decide (pub): @audit: Audit[append]
  refunds.main (pub): @console: Console[print]
  refunds.run_batch (pub): @audit: Audit[append]
handler authority:
  refunds.printed for refunds.Audit (private): @console: Console[print]
```

These guarantees are rules of the type checker. The report also says that this program has no obligations for the solver:

```text include="program/expected/commands/report.txt#L6-L7"
proven: 0 semantic obligations; security and authority by typing
obligations: 0 proven, 0 refuted, 0 unknown; 0 cached
```

"0 proven" there does not mean that nothing is proven: it means that nothing in this entry needed the solver. Every `proven` row of the table below is a rule of the type checker, or of the build report that lists its result.

What makes the form Una's own is that least authority is not a discipline the code follows: a function cannot use an operation it did not declare, cannot keep the log, and cannot give it away, and the report lists who holds what.

## The program

```una title="program/src/refunds.una" verified="check, run, test" include="program/src/refunds.una"
module refunds

--- How the audit log can fail to take an entry.
pub kind AuditError = | Full

--- The audit log: a service of its own, which keeps every entry it takes. A function reaches it
--- only through the operations it declares.
pub capability Audit
  op append(entry: Text) -> Unit
    fails AuditError
  op read() -> List[Text]

--- A refund a customer asked for.
pub kind Refund
  order: Text
  cents: Int

--- What the service decided, and why.
pub kind Decision = Approved(order: Text) | Rejected(order: Text, reason: Text)

--- Why a refund was not decided: the log did not take its entry.
pub kind HoldError = | Unlogged

--- Decides one refund and records the decision. A refund above `limit` cents needs a person, so
--- it is rejected here. The entry is written before the decision is returned: a decision the log
--- did not take is never returned.
pub decide(refund: Refund, limit: Int) -> Decision
  uses @audit: Audit[append]
  fails HoldError
=
  if refund.cents <= limit
    @audit.append("approved {refund.order} {refund.cents}")
      if error fail Unlogged
    Approved(order: refund.order)
  else
    @audit.append("rejected {refund.order} {refund.cents} above {limit}")
      if error fail Unlogged
    Rejected(order: refund.order, reason: "above the limit of {limit}")

--- What a batch of refunds came to.
pub kind Tally
  approved: Int
  rejected: Int
  held: Int

--- Decides every refund of a batch. A refund whose entry the log did not take is held, not paid,
--- and the batch goes on.
pub run_batch(refunds: List[Refund], limit: Int) -> Tally
  uses @audit: Audit[append]
=
  var approved = 0
  var rejected = 0
  var held = 0
  for refund in refunds
    const outcome = attempt decide(refund, limit: limit)
    when outcome
      is Ok(decision) ->
        when decision
          is Approved(order) ->
            approved = approved + 1
          is Rejected(order, reason) ->
            rejected = rejected + 1
      is Err(problem) ->
        held = held + 1
  Tally(approved: approved, rejected: rejected, held: held)

--- How many approvals the log holds: what an auditor checks against the payments made. It may
--- read the log and cannot write to it.
pub approvals_on_record() -> Int
  uses @audit: Audit[read]
=
  const entries = @audit.read()
  entries.filter(keep: fn(entry) -> entry.starts_with(prefix: "approved ")).len

--- A log that prints each entry it takes, for this run.
handler printed() for Audit
  uses @console: Console[print]
  op append(entry) = @console.print("  audit: {entry}")
  op read() = []

--- A log that takes every entry and shows none, for the tests.
handler accepting() for Audit
  op append(entry) = unit
  op read() = []

--- A log whose storage is full: it takes no entry.
handler full() for Audit
  op append(entry) = fail Full
  op read() = []

--- A log that already holds `entries`, as an auditor finds it.
handler stored(entries: List[Text]) for Audit
  op append(entry) = fail Full
  op read() = entries

--- The refunds of one afternoon. Every order number is invented.
pub afternoon() -> List[Refund] = [Refund(order: "R-2201", cents: 1250),
  Refund(order: "R-2202", cents: 48000), Refund(order: "R-2203", cents: 899)
]

--- A line for the operator.
summary(t: Tally) -> Text = "approved {t.approved}, rejected {t.rejected}, held {t.held}"

pub main() -> Unit
  uses @console: Console[print]
=
  @console.print("the log is up")
  const first = run_batch(afternoon(), limit: 20000) with @audit = printed()
  @console.print(summary(first))
  @console.print("the log is full")
  const second = run_batch(afternoon(), limit: 20000) with @audit = full()
  @console.print(summary(second))
  const record = ["approved R-2201 1250", "rejected R-2202 48000 above 20000",
    "approved R-2203 899"
  ]
  const count = approvals_on_record() with @audit = stored(record)
  @console.print("the auditor finds {count} approvals on record")

test "a refund within the limit is approved"
  given @audit = accepting()
  do decide(Refund(order: "R-1", cents: 500), limit: 1000)
  expect result == Approved(order: "R-1")

test "a refund above the limit is rejected, with the reason"
  given @audit = accepting()
  do decide(Refund(order: "R-2", cents: 5000), limit: 1000)
  expect result == Rejected(order: "R-2", reason: "above the limit of 1000")

test "a refund the log cannot record is not decided"
  given @audit = full()
  do decide(Refund(order: "R-3", cents: 500), limit: 1000)
  expect fails Unlogged

test "when the log is full, every refund of a batch is held"
  given @audit = full()
  do run_batch(afternoon(), limit: 20000)
  expect result == Tally(approved: 0, rejected: 0, held: 3)

test "the auditor counts only the approvals"
  given @audit = stored(["approved A 1", "rejected B 2 above 1", "approved C 3"])
  do approvals_on_record()
  expect result == 2
```

`una run .` decides one afternoon's three refunds with a log that prints each entry, again with a log that is full, and then lets the auditor count the approvals in a stored log:

```text include="program/expected/output.txt"
the log is up
  audit: approved R-2201 1250
  audit: rejected R-2202 48000 above 20000
  audit: approved R-2203 899
approved 2, rejected 1, held 0
the log is full
approved 0, rejected 0, held 3
the auditor finds 2 approvals on record
```

Points worth reading in it:

- `decide` appends before it returns. When the log fails, `if error fail Unlogged` ends the call, so no decision leaves `decide` without its entry. `run_batch` counts such a refund as held, and goes on.
- The handlers are where the log is: `printed` prints, `full` fails, `stored` holds the entries an auditor finds. `printed` uses the console, and the report lists that under `handler authority:`.
- The tests use `accepting`, `full` and `stored`, handlers with no host capability: a test cannot use a host capability such as the console (U3014), so `printed` is for the run only.
- A handler keeps no state between calls, so the auditor's log, `stored`, is given the entries an earlier run wrote; it does not read back what `printed` printed.
- Every order number is invented.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test refunds "a refund within the limit is approved" ... ok
test refunds "a refund above the limit is rejected, with the reason" ... ok
test refunds "a refund the log cannot record is not decided" ... ok
test refunds "when the log is full, every refund of a batch is held" ... ok
test refunds "the auditor counts only the approvals" ... ok

5 tests: 5 passed, 0 failed
```

## What is proven, tested and assumed

Every `proven` row is a rule of the type checker or of the build report; this program has no solver obligations.

| Claim | Status | How |
| --- | --- | --- |
| The capability cannot be stored in a field or a list, or returned | proven | Typing: a capability is not a type (U2002) and not a value (U3005); `refused/1` and `refused/2`. |
| A `pub` function that declares no `uses` cannot reach the log | proven | Typing: U3004; `refused/3`. A private function may omit `uses`; they are inferred from its body, and the build report marks them as inferred (the language specification, chapter 4, section 5, rule 3). |
| `decide` and `run_batch` can append and cannot read | proven | Typing: U3002; `refused/4`. |
| `approvals_on_record` can read and cannot append | proven | Typing: its `uses` lists `read` only, by the same rule. |
| Who holds which operations is listed | proven | A rule of the build report: `authority:` and `handler authority:`, recorded in `expected/commands/report.txt`. |
| A decision is returned only after its entry is taken | tested | The test of a full log, and the run's second batch. |
| One entry is written per refund | tested | The run's first batch prints three entries for three refunds. |
| The batch counts approvals, rejections and held refunds | tested | The tests of `run_batch`; the run. |
| The real log service keeps what it takes and does not let it be rewritten | assumed | The program asks only `append` and `read` of it; what the service behind the handler does is outside the program. |

Give a clerk a field that holds the log, to write to it later, and the field is refused: a capability is not a type.

```diff include="program..refused/1:src/refunds.una"
--- a/src/refunds.una
+++ b/src/refunds.una
@@ -36,6 +36,11 @@
     @audit.append("rejected {refund.order} {refund.cents} above {limit}")
       if error fail Unlogged
     Rejected(order: refund.order, reason: "above the limit of {limit}")
+
+--- A clerk who keeps the log, to write to it later.
+pub kind Clerk
+  name: Text
+  log: Audit
 
 --- What a batch of refunds came to.
 pub kind Tally
```

```text include="refused/1/expected/rendered.txt"
[U2002] Error: `Audit` is a capability, not a type; capabilities are not values
    ╭─[ src/refunds.una:43:8 ]
    │
 43 │   log: Audit
    │        ──┬──
    │          ╰──── `Audit` is a capability, not a type; capabilities are not values
    │
    │ Note: run `una explain U2002` for an explanation
────╯
```

Return the log from a function that has it, and both the result type and the use of `@audit` as a value are refused:

```diff include="program..refused/2:src/refunds.una"
--- a/src/refunds.una
+++ b/src/refunds.una
@@ -36,6 +36,12 @@
     @audit.append("rejected {refund.order} {refund.cents} above {limit}")
       if error fail Unlogged
     Rejected(order: refund.order, reason: "above the limit of {limit}")
+
+--- Hands the log to whoever asks, to write to it later.
+pub hand_over() -> Audit
+  uses @audit: Audit[append]
+=
+  @audit
 
 --- What a batch of refunds came to.
 pub kind Tally
```

```text include="refused/2/expected/rendered.txt"
[U2002] Error: `Audit` is a capability, not a type; capabilities are not values
    ╭─[ src/refunds.una:41:20 ]
    │
 41 │ pub hand_over() -> Audit
    │                    ──┬──
    │                      ╰──── `Audit` is a capability, not a type; capabilities are not values
    │
    │ Note: run `una explain U2002` for an explanation
────╯
[U3005] Error: capability `@audit` is used as a value; capabilities pass by name, through `uses` and `with`
    ╭─[ src/refunds.una:44:3 ]
    │
 44 │   @audit
    │   ───┬──
    │      ╰──── capability `@audit` is used as a value; capabilities pass by name, through `uses` and `with`
    │
    │ Note: run `una explain U3005` for an explanation
────╯
```

Leave `uses` out of `decide`, and each call of `append` is refused: the function is pure, and a pure function reaches nothing.

```diff include="program..refused/3:src/refunds.una"
--- a/src/refunds.una
+++ b/src/refunds.una
@@ -25,7 +25,6 @@
 --- it is rejected here. The entry is written before the decision is returned: a decision the log
 --- did not take is never returned.
 pub decide(refund: Refund, limit: Int) -> Decision
-  uses @audit: Audit[append]
   fails HoldError
 =
   if refund.cents <= limit
```

```text include="refused/3/expected/rendered.txt"
[U3004] Error: `@audit` is used here, but this code declares no `uses`, so it is pure
    ╭─[ src/refunds.una:31:5 ]
    │
 31 │     @audit.append("approved {refund.order} {refund.cents}")
    │     ───┬──
    │        ╰──── `@audit` is used here, but this code declares no `uses`, so it is pure
    │
    │ Help: repair 1 (widens authority: the function then holds this authority, and every caller must hold it too: check that the operation belongs to this function's job): declare `uses @audit: ...` in the header, with the capability and the operations used
    │
    │ Note: run `una explain U3004` for an explanation
────╯
[U3004] Error: `@audit` is used here, but this code declares no `uses`, so it is pure
    ╭─[ src/refunds.una:35:5 ]
    │
 35 │     @audit.append("rejected {refund.order} {refund.cents} above {limit}")
    │     ───┬──
    │        ╰──── `@audit` is used here, but this code declares no `uses`, so it is pure
    │
    │ Help: repair 1 (widens authority: the function then holds this authority, and every caller must hold it too: check that the operation belongs to this function's job): declare `uses @audit: ...` in the header, with the capability and the operations used
    │
    │ Note: run `una explain U3004` for an explanation
────╯
```

Let `decide` read the log before it decides, with only `append` declared, and the read is refused:

```diff include="program..refused/4:src/refunds.una"
--- a/src/refunds.una
+++ b/src/refunds.una
@@ -28,6 +28,7 @@
   uses @audit: Audit[append]
   fails HoldError
 =
+  const before = @audit.read()
   if refund.cents <= limit
     @audit.append("approved {refund.order} {refund.cents}")
       if error fail Unlogged
```

```text include="refused/4/expected/rendered.txt"
[U3002] Error: `@audit` permits `append`, not `read`
    ╭─[ src/refunds.una:31:25 ]
    │
 31 │   const before = @audit.read()
    │                         ──┬─
    │                           ╰─── `@audit` permits `append`, not `read`
    │
    │ Help: repair 1 (widens authority: the function then holds this authority, and every caller must hold it too: check that the operation belongs to this function's job): add `read` to the `uses` clause of `@audit`; this is an authority change of the public header of `decide`, which every caller in every module must then hold; edit src/refunds.una:28:3..28:29 to "uses @audit: Audit[append, read]"
    │
    │ Note: run `una explain U3002` for an explanation
────╯
```

## What it replaces elsewhere

A logger is usually an object that any code with a reference may use for anything it offers, and references travel: into fields, into closures, into a registry. Read access and write access are often the same object. Least authority is then kept by convention, by wrapping the logger in a narrower interface, or by a framework that injects it. Object-capability languages make references the only authority and so get the same rule; here, the capability is also second-class, so it cannot be kept at all, and every function's authority is in its header and in the build report.

## Limits

- **The handler is trusted.** The checker controls who may call `append` and `read`. What a handler does with an entry, and whether a real log service keeps it, is outside the program.
- **Append-only is the service's promise.** `Audit` has no operation to delete or rewrite, so no code here can do either; a real service must keep that promise on its side.
- **Order is tested.** That `decide` writes its entry before returning is the order of its code, shown by the tests, not a property a tool states.
- **The caller picks the log.** A capability cannot be kept, but any caller of `decide` may bind `@audit` to a handler of its own with `with`, and get a decision written to that handler. That this program's decisions reach the real log rests on `main`, by construction; code review of every caller is what keeps it so.
- **Which operations, not how often.** `uses` says that `decide` may append, not how many times. One entry per refund is the order of its code, tested.
- **No solver here.** This entry's guarantees are all from typing. An entry such as [data redaction](/patterns/distributed/data-redaction/) adds labels on the data itself.
