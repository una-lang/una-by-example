---
pattern: 1
title: Decorator
summary: A service needs something added around it, such as a log or a limit, without changing the service or the code that calls it.
editions: ["0.5"]
codes: [U3001, U5001]
---

# Decorator

A handler of a capability that uses the same capability: installed inside another handler, it adds its step and hands the call on.

## The problem

A shop keeps its monthly reports in a store. Some days the shop wants a line of log before each save. Some days it wants long reports kept out. Sometimes it wants both, and the order matters: is a report that was kept out still logged? The code that writes the report should not change for any of this, and neither should the store.

## How it works

A decorator adds a step around a service, such as a log, a limit or a cache, and keeps the service's interface, so the code that calls it does not change. Layers stack, and the order of the stack decides what happens: a log in front of a limit sees every request, and a log behind it sees only the requests let through. Reach for it when the added steps are optional, combine in different ways, and do not change what the service means. When the added step is an access check on who may reach the service, rather than a limit on what is sent, a [Proxy](/patterns/design/proxy/) names that intent, and when the interface itself must change, an [Adapter](/patterns/design/adapter/) does.

In the third save of the program, the log is installed in front of the cap, the cap in front of the printed store, and the July report is too long to keep:

```mermaid
sequenceDiagram
    accTitle: In the third save, archive calls save on the log, the log prints a line and hands the save to the cap, and the cap fails with TooLong for the long July report without reaching the printed store
    participant M as main
    participant A as archive
    participant L as logged
    participant C as capped at 30
    participant P as printed
    Note over M,P: archive_capped installs capped(30) over printed, and archive_logged installs logged over capped
    M->>A: archive(july), through archive_capped and archive_logged
    A->>L: save(report-july, the July report of 32 characters)
    L->>L: print the log line for report-july
    L->>C: save(name, body)
    alt body longer than max, as in the July save
        C-->>L: fails TooLong(32, 30)
    else body within max
        C->>P: save(name, body)
        P->>P: print the kept line
        P-->>C: the length of the body
        C-->>L: the length of the body
    end
    L-->>A: the answer or the failure of the cap, passed on
    A-->>M: fails TooLong, which main prints as kept nothing
```

A decorator usually holds the object it wraps in a field; here the inner store is whichever handler of `Store` is in force where the decorator is installed with `with`.

## Una's form

The store is a capability, and the real store is a handler of it. A decorator is one more handler of the same capability, which declares that it uses that capability itself:

```una include="program/src/storage.una#logged"
--- Adds a line of log before each save, then hands the save to the store around it.
handler logged() for Store
  uses @store: Store[save]
  uses @console: Console[print]
  op save(name, body) =
    @console.print("  log: saving {name}")
    @store.save(name, body)
      if error pass
```

Inside `logged`, `@store` is the store that was in force where `logged` was installed. So installing `logged` with `with`, under a function that already has a store, puts the log in front of that store, and the code below sees one store as before:

```una include="program/src/storage.una#archive_logged"
--- The store, with a log in front of it.
pub archive_logged(sales: Sales) -> Int
  uses @store: Store[save]
  uses @console: Console[print]
  fails StoreError
=
  archive(sales) with @store = logged()
    if error pass
```

Decorators stack the same way: each `with` puts one more in front. The [Strategy](/patterns/design/strategy/) page shows a handler made of another rule under another name; here the name is the same, so a decorator can be added or removed without touching any header below it.

What makes the form Una's own is the contract of the capability. `save` promises to answer a count between 0 and the length of the body, or to fail with a `StoreError`, and every handler is proven against it, decorators included. A refusal is a failure, not an answer of 0 characters, so a caller cannot mistake a report kept out for an empty one. A decorator that changes the answer must keep the promise, and one that relies on the store around it gets the promise for free. [Capabilities](/learn/capabilities/) and [contracts](/learn/contracts/) are the chapters behind this page.

## The program

```una title="program/src/storage.una" verified="check, run, test" include="program/src/storage.una"
module storage

--- Why a store did not keep a text.
pub kind StoreError = | TooLong(length: Nat, max: Nat)

--- A place to keep text under a name. It answers how many characters it kept, or fails with why
--- it kept none.
pub capability Store
  op save(name: Text, body: Text) -> Int
    ensures 0 <= result and result <= body.len
    fails StoreError

--- One month of sales: what a report is made from.
pub kind Sales
  month: Text
  orders: Nat
  cents: Nat

--- The month's report, as it is kept.
pub report(sales: Sales) -> Text = "{sales.month}: {sales.orders} orders, {sales.cents} cents"

--- Keeps the month's report. It knows only that a store is there.
pub archive(sales: Sales) -> Int
  uses @store: Store[save]
  fails StoreError
=
  @store.save("report-{sales.month}", body: report(sales))
    if error pass

--- The store itself: here it prints what it keeps.
handler printed() for Store
  uses @console: Console[print]
  op save(name, body) =
    @console.print("  kept {name}: {body}")
    body.len

--- Adds a line of log before each save, then hands the save to the store around it.
handler logged() for Store
  uses @store: Store[save]
  uses @console: Console[print]
  op save(name, body) =
    @console.print("  log: saving {name}")
    @store.save(name, body)
      if error pass

--- Refuses a text longer than `max` characters, and hands the rest to the store around it.
handler capped(max: Nat) for Store
  uses @store: Store[save]
  op save(name, body) =
    if body.len > max
      fail TooLong(length: body.len, max: max)
    else
      @store.save(name, body)
        if error pass

--- The store, with a log in front of it.
pub archive_logged(sales: Sales) -> Int
  uses @store: Store[save]
  uses @console: Console[print]
  fails StoreError
=
  archive(sales) with @store = logged()
    if error pass

--- The store, with a cap in front of it, and a log in front of the cap.
pub archive_capped(sales: Sales, max: Nat) -> Int
  uses @store: Store[save]
  uses @console: Console[print]
  fails StoreError
=
  archive_logged(sales) with @store = capped(max)
    if error pass

--- Why a store kept nothing, for a person to read.
pub reason(problem: StoreError) -> Text
=
  when problem
    is TooLong(length, max) -> "{length} characters, over the cap of {max}"

--- The sales of May.
pub may() -> Sales = Sales(month: "may", orders: 412, cents: 1834950)

--- The sales of June.
pub june() -> Sales = Sales(month: "june", orders: 388, cents: 1702310)

--- The sales of July.
pub july() -> Sales = Sales(month: "july", orders: 1287, cents: 5512040)

pub main() -> Unit
  uses @console: Console[print]
=
  @console.print("plain:")
  const kept_may = attempt archive(may()) with @store = printed()
  @console.print("logged:")
  const kept_june = attempt archive_logged(june()) with @store = printed()
  @console.print("logged, then capped at 30:")
  const kept_july = attempt archive_capped(july(), max: 30) with @store = printed()
  for kept in [kept_may, kept_june, kept_july]
    when kept
      is Ok(characters) -> @console.print("kept {characters} characters")
      is Err(problem) -> @console.print("kept nothing: {reason(problem)}")

--- A store that keeps nothing and says nothing: for tests.
handler counted() for Store
  op save(name, body) = body.len

--- A console that prints nothing: for tests.
handler quiet() for Console
  op print(line) = unit

test "a log in front changes nothing that is kept"
  given @store = counted()
  given @console = quiet()
  do archive_logged(june())
  expect result == 31

test "a cap in front keeps a long report out"
  given @store = counted()
  given @console = quiet()
  do archive_capped(july(), max: 30)
  expect fails TooLong

test "a cap lets a report of exactly its size through"
  given @store = counted()
  given @console = quiet()
  do archive_capped(may(), max: 30)
  expect result == 30
```

`una run .` prints three saves of the same report function. The first goes to the store directly, the second through the log, and the third through the log and then the cap, which keeps the report out. `main` keeps each outcome with `attempt` and prints what was kept, or why nothing was:

```text include="program/expected/output.txt"
plain:
  kept report-may: may: 412 orders, 1834950 cents
logged:
  log: saving report-june
  kept report-june: june: 388 orders, 1702310 cents
logged, then capped at 30:
  log: saving report-july
kept 30 characters
kept 31 characters
kept nothing: 32 characters, over the cap of 30
```

Three things to read in it:

- `archive` is the same in all three. It does not know a log or a cap is there.
- The order is in the code. `archive_capped` installs the cap, and `archive_logged` inside it installs the log, so the call meets the log first and the cap second. That is why the July report is logged and then kept out. Each layer passes a failure on with `if error pass`, so the cap's `TooLong` reaches `main` unchanged.
- The tests use `counted`, a store that keeps nothing, and `quiet`, a console that prints nothing. A test can install a handler of `Console` like any other.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test storage "a log in front changes nothing that is kept" ... ok
test storage "a cap in front keeps a long report out" ... ok
test storage "a cap lets a report of exactly its size through" ... ok

3 tests: 3 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| Every store and every decorator answers a count between 0 and the length of the body, or fails with a `StoreError` | proven | The `ensures` and `fails` of `save`, against each handler. |
| A decorator is installed only where a store is already in force | proven | A rule of the checker: a handler's own `uses` must be in scope at its `with`. |
| `archive` can only save, whatever is stacked around the store | proven | Its header declares `Store[save]` and nothing else. |
| The log comes before the cap in `archive_capped` | by construction | The order of the two `with`; no contract states it. |
| A log does not change what is kept, and the cap fails with `TooLong` for a report longer than it and lets one of exactly its size through | tested | Three tests, for the inputs they name. |
| The real store keeps the text | not checked | `printed` stands in for it; a real store would be a handler over a service of the host. |

A decorator that changes the answer must keep the promise. This one counts a character it did not keep:

```diff include="program..refused/1:src/storage.una"
--- a/src/storage.una
+++ b/src/storage.una
@@ -52,6 +52,14 @@
     else
       @store.save(name, body)
         if error pass
+
+--- Adds a line break at the end of each body it hands on, and counts it as kept.
+handler terminated() for Store
+  uses @store: Store[save]
+  op save(name, body) =
+    const kept = @store.save(name, body)
+      if error pass
+    kept + 1
 
 --- The store, with a log in front of it.
 pub archive_logged(sales: Sales) -> Int
```

`una check .` answers with [U5001](/docs/errors/U5001/). The counterexample is an empty body, for which the decorator answers 1:

```text include="refused/1/expected/rendered.txt"
[U5001] Error: postcondition of `save` is refuted
    ╭─[ src/storage.una:62:5 ]
    │
 10 │     ensures 0 <= result and result <= body.len
    │             ─────────────────┬────────────────
    │                              ╰────────────────── ensures clause
    │
 62 │     kept + 1
    │     ────┬───
    │         ╰───── postcondition of `save` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `0 <= result and result <= body.len` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-c76100152da9 (postcondition) is refuted: 0 <= result and result <= body.len
    │
    │ Note 2: counterexample: body = Text#0, body.len = 0, result = 1
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

A decorator needs something to decorate. Install the log where no store is in force:

```diff include="program..refused/2:src/storage.una"
--- a/src/storage.una
+++ b/src/storage.una
@@ -90,7 +90,7 @@
   uses @console: Console[print]
 =
   @console.print("plain:")
-  const kept_may = attempt archive(may()) with @store = printed()
+  const kept_may = attempt archive(may()) with @store = logged()
   @console.print("logged:")
   const kept_june = attempt archive_logged(june()) with @store = printed()
   @console.print("logged, then capped at 30:")
```

`una check .` answers with [U3001](/docs/errors/U3001/). Its repair would make `main` need a store from its own caller, and it says that this widens authority:

```text include="refused/2/expected/rendered.txt"
[U3001] Error: handler `logged` needs `@store: Store[save]`, which is not in scope here
    ╭─[ src/storage.una:93:57 ]
    │
 93 │   const kept_may = attempt archive(may()) with @store = logged()
    │                                                         ────┬───
    │                                                             ╰───── handler `logged` needs `@store: Store[save]`, which is not in scope here
    │
    │ Help: repair 1 (widens authority: the function then holds this authority, and every caller must hold it too: check that the operation belongs to this function's job): declare `uses @store: Store[save]` in the header; this is an authority change of the public header of `main`, which every caller in every module must then hold; edit src/storage.una:90:32..90:32 to "\n  uses @store: Store[save]"
    │
    │ Note: run `una explain U3001` for an explanation
────╯
```

## What it replaces elsewhere

The Decorator pattern is usually a class that implements an interface and holds another object of the same interface in a field, passed to its constructor. Each method does its own step and calls the one inside. Stacking is building objects inside objects, and what each layer must keep is a comment on the interface. Functional code often does the same with a function that takes a function and returns a wrapped one.

In Una there is no field and no wrapped value: the layer is a handler, the thing inside it is whatever handler was in force, and the stack is the nesting of `with`. The interface's promise is an `ensures` and a `fails` that every layer is proven against.

## Limits

- A decorator cannot be built as a value and passed around, as a wrapped object can. Each layer is one `with`, so a stack chosen at run time is a branch with one `with` in each arm.
- Here each layer is installed in a function of its own, such as `archive_logged`, because a decorator needs the store of the layer outside it in scope. A deep stack means several small functions.
- A handler holds no state between calls. A decorator that caches or counts across saves cannot be written this way; the count must be a value its caller owns.
- The contract says what every store answers, not what it does. Nothing here states that a log line is printed for every save; that is shown by the output, not proven.
