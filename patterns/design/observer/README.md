---
pattern: 1
title: Observer
summary: When something changes, several parts of a program must hear about it, and the code that changes it should not know who they are.
editions: ["0.5"]
codes: [U3016, U5001]
---

# Observer

The code that changes something announces it through a capability, and the listeners are data, a list of a sum kind, handed to the handler that delivers each announcement.

## The problem

A shop sells lamps. Each sale must reach the till. When the stock runs low, the purchasing team must be told to reorder. Later the shop adds a screen in an aisle that shows the stock, and next year something else will want to know. The function that records a sale should not change each time someone new wants to hear about it, and should not be able to do anything to them beyond telling them.

## How it works

An observer setup lets the code that changes something announce the change, while the parts that care about it are named somewhere else. The code that announces does not know who listens or how many listeners there are, and listeners come and go without a change to it. Reach for it when several independent parts react to the same event and new ones keep arriving. When there is one listener that never changes, a direct call is simpler, and when the listeners must also coordinate with each other, a [Mediator](/patterns/design/mediator/) keeps that traffic in one place.

In this entry's program, `sell` announces through the `Changes` capability, and the `to_all` handler hands each change to every listener of the list it was given:

```mermaid
flowchart TD
    accTitle: sell announces Sold after every sale and Low when fewer than floor are left, and the to_all handler hands each change to deliver for every listener of its list, which prints it or ignores it
    M["main: sells twice, the second time with a new list, Shelf(aisle: 3) appended"] -->|"with @changes = to_all(list)"| S["sell: left = stock - count"]
    S --> F{"announcements: fewer than floor left?"}
    F -->|no| L1["Sold(item, left)"]
    F -->|yes| L2["Sold(item, left), then Low(item, left)"]
    L1 --> A["for each change: @changes.announce(change)"]
    L2 --> A
    A --> R["sell returns left"]
    A --> T["handler to_all: for each listener, in list order"]
    T --> D{"deliver: when listener"}
    D -->|Till| DT{"when change"}
    DT -->|Sold| P1["print the sale on the till"]
    DT -->|Low| N1["unit, nothing printed"]
    D -->|"Buyer(name)"| DB{"when change"}
    DB -->|Low| P2["print a reorder to name"]
    DB -->|Sold| N2["unit, nothing printed"]
    D -->|"Shelf(aisle)"| P3["print describe(change) on the aisle display"]
```

The usual subject keeps a list of callbacks; here `sell` keeps nothing, and the list of listeners is plain data that `main` hands to the handler.

## Una's form

The usual form keeps a list of callbacks in the object that changes, and calls each one. Una refuses half of that: a function value that uses a capability, such as one that prints, is second-class, and cannot be kept in a list. So the form has two parts.

The code that changes something announces it through a capability. It names the capability and nothing else, so it cannot tell who listens. What it announces is worked out first, by a plain function that the tests can read:

```una include="program/src/stock.una#announcements"
--- What a sale announces: always the sale, and a warning when fewer than `floor` are left.
pub announcements(item: Text, left: Nat, floor: Nat) -> List[Change]
=
  if left < floor
    [Sold(item, left), Low(item, left)]
  else
    [Sold(item, left)]
```

```una include="program/src/stock.una#sell"
--- Sells `count` of an item and announces what happened, in order.
pub sell(item: Text, stock: Nat, count: Nat, floor: Nat) -> Nat
  requires count <= stock
  ensures result == stock - count
  uses @changes: Changes[announce]
=
  const left = stock - count
  for change in announcements(item, left, floor)
    @changes.announce(change)
  left
```

The listeners are data. A sum kind names the kinds of listener, a list of them is an ordinary value that can be kept, extended and passed around, and one handler hands each announcement to each listener of the list it was given:

```una include="program/src/stock.una#Listener"
--- Who listens. A listener is data, so a list of them can be kept, changed and passed around.
pub kind Listener = Till | Buyer(name: Text) | Shelf(aisle: Int)
```

```una include="program/src/stock.una#to_all"
--- Hands every change to every listener of the list, in order.
handler to_all(listeners: List[Listener]) for Changes
  uses @console: Console[print]
  op announce(change) =
    for listener in listeners
      deliver(listener, change)
```

What makes the form Una's own is where authority sits. `sell` can only announce. The listeners can only print, because `deliver` and `to_all` say so, and a listener cannot smuggle in another authority, since it is a value with no function inside. [Capabilities](/learn/capabilities/), [kinds](/learn/kinds/) and [choices](/learn/choices/) are the chapters behind this page.

## The program

```una title="program/src/stock.una" verified="check, run, test" include="program/src/stock.una"
module stock

--- What happened to the stock of an item.
pub kind Change = Sold(item: Text, left: Nat) | Low(item: Text, left: Nat)

--- Whoever wants to hear about a change. The code that sells does not know who that is.
pub capability Changes
  op announce(change: Change) -> Unit

--- What a sale announces: always the sale, and a warning when fewer than `floor` are left.
pub announcements(item: Text, left: Nat, floor: Nat) -> List[Change]
=
  if left < floor
    [Sold(item, left), Low(item, left)]
  else
    [Sold(item, left)]

--- Sells `count` of an item and announces what happened, in order.
pub sell(item: Text, stock: Nat, count: Nat, floor: Nat) -> Nat
  requires count <= stock
  ensures result == stock - count
  uses @changes: Changes[announce]
=
  const left = stock - count
  for change in announcements(item, left, floor)
    @changes.announce(change)
  left

--- Who listens. A listener is data, so a list of them can be kept, changed and passed around.
pub kind Listener = Till | Buyer(name: Text) | Shelf(aisle: Int)

--- What one listener does with a change.
deliver(listener: Listener, change: Change) -> Unit
  uses @console: Console[print]
=
  when listener
    is Till ->
      when change
        is Sold(item, left) -> @console.print("till: sold {item}, {left} left")
        is Low -> unit
    is Buyer(name) ->
      when change
        is Low(item, left) -> @console.print("to {name}: reorder {item}, only {left} left")
        is Sold -> unit
    is Shelf(aisle) -> @console.print("aisle {aisle} display: {describe(change)}")

--- A change, in a few words.
pub describe(change: Change) -> Text
=
  when change
    is Sold(item, left) -> "{item} x{left}"
    is Low(item) -> "{item} low"

--- Hands every change to every listener of the list, in order.
handler to_all(listeners: List[Listener]) for Changes
  uses @console: Console[print]
  op announce(change) =
    for listener in listeners
      deliver(listener, change)

--- Listens to nothing: for tests, and for sales nobody needs to hear about.
handler nobody() for Changes
  op announce(change) = unit

pub main() -> Unit
  uses @console: Console[print]
=
  const listeners = [Till, Buyer(name: "purchasing")]
  const lamps = sell("lamp", stock: 12, count: 4, floor: 5) with @changes = to_all(listeners)
  const more = append(listeners, item: Shelf(aisle: 3))
  const left = sell("lamp", stock: lamps, count: 4, floor: 5) with @changes = to_all(more)
  @console.print("lamps left: {left}")

test "a sale takes the count off the stock and announces it"
  given @changes = nobody()
  do sell("lamp", stock: 12, count: 4, floor: 5)
  expect result == 8
  expect performed @changes.announce

test "a sale that leaves exactly the floor announces the sale and no warning"
  do announcements("lamp", left: 5, floor: 5)
  expect result == [Sold(item: "lamp", left: 5)]

test "a sale that leaves one below the floor announces the sale, then a warning"
  do announcements("lamp", left: 4, floor: 5)
  expect result == [Sold(item: "lamp", left: 4), Low(item: "lamp", left: 4)]

test "a floor of zero never warns, even when nothing is left"
  do announcements("lamp", left: 0, floor: 0)
  expect result == [Sold(item: "lamp", left: 0)]
```

`una run .` prints two sales. The first is heard by the till alone: purchasing listens only for low stock, and the first sale leaves 8, not below the floor. The second is heard by them and by the aisle screen added in between, and it also brings the stock below the floor:

```text include="program/expected/output.txt"
till: sold lamp, 8 left
till: sold lamp, 4 left
aisle 3 display: lamp x4
to purchasing: reorder lamp, only 4 left
aisle 3 display: lamp low
lamps left: 4
```

Three things to read in it:

- `main` subscribes a listener with `append`, as it would add to any list. Neither `sell` nor `to_all` changed to let the aisle screen in.
- `deliver` decides what each listener does with each change, by `when`. A listener that ignores a kind of change says so with `unit`, in an arm the checker makes it write.
- The test installs `nobody`, a handler that hears nothing, and checks only what `sell` returns.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test stock "a sale takes the count off the stock and announces it" ... ok
test stock "a sale that leaves exactly the floor announces the sale and no warning" ... ok
test stock "a sale that leaves one below the floor announces the sale, then a warning" ... ok
test stock "a floor of zero never warns, even when nothing is left" ... ok

4 tests: 4 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| `sell` can announce, and do nothing else outside itself | proven | Its header declares `Changes[announce]` and no other capability. |
| No listener holds an authority the program cannot see | proven | A rule of the checker: a function type with `uses` cannot be an element of a list, so a listener is data, and what it may do is in the headers of `deliver` and `to_all`. |
| `sell` is never asked to sell more than is in stock, and returns what is left | proven | The `requires` of `sell`, at every call, and its `ensures`. |
| Every listener of the list hears every announcement, in list order | by construction | The `for` loop of `to_all`. |
| A sale announces a warning exactly when fewer than `floor` are left, after the sale | tested | Three tests of `announcements`: at the floor, one below it, and a floor of zero. |
| Each listener prints the lines shown | tested | By `una run .`, for the two sales of `main`; the check compares its output with the page. |
| A real till or a real mail server receives the line | not checked | This page prints; a real listener would be a handler over a service of the host. |

Try the usual form: a list of callbacks that print.

```diff include="program..refused/1:src/stock.una"
--- a/src/stock.una
+++ b/src/stock.una
@@ -51,6 +51,13 @@
     is Sold(item, left) -> "{item} x{left}"
     is Low(item) -> "{item} low"
 
+--- Listeners as callbacks, kept in a list as a subject would keep them.
+handler to_callbacks(callbacks: List[fn(Change) -> Unit uses @console: Console[print]]) for Changes
+  uses @console: Console[print]
+  op announce(change) =
+    for callback in callbacks
+      callback(change)
+
 --- Hands every change to every listener of the list, in order.
 handler to_all(listeners: List[Listener]) for Changes
   uses @console: Console[print]
```

`una check .` answers with [U3016](/docs/errors/U3016/): a function that uses a capability cannot be put in a list.

```text include="refused/1/expected/rendered.txt"
[U3016] Error: this type argument is, or holds, a function type with `uses` or `fails`, which is second-class, so it cannot instantiate a type parameter; take the function as a parameter of function type instead
    ╭─[ src/stock.una:55:38 ]
    │
 55 │ handler to_callbacks(callbacks: List[fn(Change) -> Unit uses @console: Console[print]]) for Changes
    │                                      ────────────────────────┬───────────────────────
    │                                                              ╰───────────────────────── this type argument is, or holds, a function type with `uses` or `fails`, which is second-class, so it cannot instantiate a type parameter; take the function as a parameter of function type instead
    │
    │ Note: run `una explain U3016` for an explanation
────╯
```

Sell more lamps than there are, and the precondition of `sell` is refuted at the call:

```diff include="program..refused/2:src/stock.una"
--- a/src/stock.una
+++ b/src/stock.una
@@ -68,7 +68,7 @@
   const listeners = [Till, Buyer(name: "purchasing")]
   const lamps = sell("lamp", stock: 12, count: 4, floor: 5) with @changes = to_all(listeners)
   const more = append(listeners, item: Shelf(aisle: 3))
-  const left = sell("lamp", stock: lamps, count: 4, floor: 5) with @changes = to_all(more)
+  const left = sell("lamp", stock: lamps, count: 10, floor: 5) with @changes = to_all(more)
   @console.print("lamps left: {left}")
 
 test "a sale takes the count off the stock and announces it"
```

`una check .` answers with [U5001](/docs/errors/U5001/). The verifier knows that 8 lamps are left after the first sale, from the `ensures` of `sell`:

```text include="refused/2/expected/diagnostics.txt"
error U5001 at src/stock.una:71:16: precondition `10 <= lamps` of this call is refuted
  counterexample: lamps = 8, listeners = "List#0", listeners.len = 2, more = "List#1", more.len = 3
```

## What it replaces elsewhere

The Observer pattern is usually a subject that holds a list of listener objects or callbacks, with methods to subscribe and unsubscribe, and a notify method that calls each one. The subject holds references to code it does not know, and each callback may do anything its closure can reach. Event buses and reactive streams are larger versions of the same idea.

In Una the subject holds nothing: it announces through a capability, and whoever installs the handler decides who hears. The list of listeners is a value in the caller, and what a listener can do is one `when` in one function, under one `uses` clause. Adding a kind of listener is one variant and one arm.

## Limits

- A listener cannot be arbitrary code. Each kind of listener is a variant, and what it does is written in `deliver`. A plugin from outside the module cannot add a kind of its own.
- The list is fixed for one `with`. A listener added to a new list between two calls is heard from the next `with` on, as the second sale shows. Nothing is told about a change made before it was in the list.
- A handler holds no state between calls, so `to_all` cannot count or remember announcements. A listener that must keep a total needs a value its caller owns.
- Delivery is synchronous and in order. A slow listener slows the sale.
