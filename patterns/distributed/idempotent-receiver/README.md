---
pattern: 1
title: Idempotent receiver
summary: A request can arrive twice, because its sender timed out and tried again, and the receiver must do its work once.
editions: ["0.5"]
codes: [U2019, U5001]
---

# Idempotent receiver

A ledger of keys in a hash set that the receiver owns as a value, passed with `edit`, and a contract, proven by the verifier (design by contract), that lets the bank be debited only for a key the ledger does not hold.

## The problem

A payment service receives requests to charge orders. A shop sends "charge order 17, 19.90", waits, hears nothing in time, and sends it again. Both copies arrive. The first was not lost: it was slow. If the service charges both, the customer pays twice. So each request carries a key, the same for every copy, and the service must charge a key once, whatever number of copies arrive. The record of the keys it has charged must be updated with the charge, never forgotten, and someone reading the code should be able to see where that record lives.

## How it works

An idempotent receiver does a request's work once, however many copies of the request arrive. Each request carries a key that every copy shares, and the receiver keeps a record of the keys it has handled. A copy whose key is in the record is answered without doing the work again; a new key is handled and added to the record. Reach for it when senders retry after a timeout, so that delivery is at least once, and the work is not safe to repeat, such as a charge or a transfer. When the work is safe to repeat by nature, such as setting a price rather than adding to a balance, no record is needed.

The receiver of this entry checks each request of the inbox against its ledger of keys:

```mermaid
flowchart TD
    accTitle: Each request of the inbox is checked against the ledger of keys, a new key is debited and added to the ledger, and a key already in the ledger is answered with false and nothing is debited
    I[next request of the inbox] --> Q{key already in the ledger}
    Q -->|no| D[the bank debits the cents]
    D --> A[the key is added to the ledger]
    A --> T[receive answers true]
    Q -->|yes| F[receive answers false, nothing is debited]
    T --> I
    F --> I
    I -->|the inbox is empty| E[the ledger holds each key once]
```

The ledger is a `HashSet[Text]` of `std.collections`. Looking a key up takes O(|k|) expected time and adding it O(|k|) expected, amortized, where |k| is the size of the key's hash encoding, about its length in bytes for a `Text`. So one message costs O(|k|) expected, amortized: the message whose key makes the table grow costs O(n · |k|), and a stream of n messages costs O(n · |k|) expected, with O(n) keys in memory. A `List` with `contains` would cost O(n) per message and O(n²) over the stream. The set places its keys by a keyed hash, SipHash-2-4 under a 128-bit key of its own that no program can read, so where a key lands does not follow from the key alone.

The ledger here lives in memory and grows without end, where a real receiver keeps its keys in a durable store and forgets them after an agreed time.

## Una's form

A handler in Una keeps no state between calls, and a capability is never a value that a field can hold ([Capabilities](/learn/capabilities/)). So the ledger of keys cannot hide inside the bank's client. It is a value, a `HashSet[Text]`, that the receiver takes as an `edit` parameter: the caller passes its ledger in, and gets the updated one back ([Memory](/learn/memory/)). The header of `receive` ties the bank to the ledger ([Contracts](/learn/contracts/)):

- `uses @bank: Bank[debit where not seen.has(item: charge.key)]` grants the bank's `debit` only where the ledger that the caller passed in does not hold the key. The verifier proves that condition at every place in the body where a debit may run.
- The `ensures` say that a key already in the ledger is answered `false`, that the key is in the ledger when `receive` returns, and how the ledger's size changes.

`has` on a set is part of the refinement language ([Collections](/learn/collections/)), so the contract can name the ledger's keys; `contains` on a list is not.

```una include="program/src/payments.una#receive"
--- Handles one request: debits it the first time its key arrives, and only then.
--- `seen` is the receiver's ledger of keys. The bank may be debited only for a key that
--- was not in it, and the key is in it when `receive` returns.
pub receive(charge: Charge, edit seen: HashSet[Text]) -> Bool
  ensures old(seen).has(item: charge.key) implies not result
  ensures seen.has(item: charge.key)
  ensures result implies seen.len == old(seen).len + 1
  ensures not result implies seen.len == old(seen).len
  uses @bank: Bank[debit where not seen.has(item: charge.key)]
=
  if seen.has(item: charge.key)
    false
  else
    @bank.debit(charge.key, cents: charge.cents)
    edit seen.add(item: charge.key)
    true
```

The loop that owns the ledger is a `var` in the code that receives the messages: `total_of` in a test, `main` in the program.

What makes the form Una's own is that the state is in plain sight. The header says that `receive` changes `seen`, and that it may debit the bank only for a key the ledger does not hold. The verifier holds every path of the body to it: a debit can run only for a key that the ledger passed in does not hold, the key is recorded before `receive` returns, a debit adds exactly one key, and a request that is not debited leaves the ledger as it was.

## The program

```una title="program/src/payments.una" verified="check, run, test" include="program/src/payments.una"
module payments

import std.collections (HashSet, empty_hash_set)

--- A request to charge an order. Every copy of one request has the same key.
pub kind Charge
  key: Text
  cents: Int

--- The bank behind the receiver: each debit moves money.
pub capability Bank
  op debit(key: Text, cents: Int) -> Unit

--- Handles one request: debits it the first time its key arrives, and only then.
--- `seen` is the receiver's ledger of keys. The bank may be debited only for a key that
--- was not in it, and the key is in it when `receive` returns.
pub receive(charge: Charge, edit seen: HashSet[Text]) -> Bool
  ensures old(seen).has(item: charge.key) implies not result
  ensures seen.has(item: charge.key)
  ensures result implies seen.len == old(seen).len + 1
  ensures not result implies seen.len == old(seen).len
  uses @bank: Bank[debit where not seen.has(item: charge.key)]
=
  if seen.has(item: charge.key)
    false
  else
    @bank.debit(charge.key, cents: charge.cents)
    edit seen.add(item: charge.key)
    true

--- Handles every request of `inbox` in order, and gives the cents debited.
pub total_of(inbox: List[Charge]) -> Int
  uses @bank: Bank[debit]
=
  var seen: HashSet[Text] = empty_hash_set()
  var total = 0
  for charge in inbox
    const charged = receive(charge, edit seen)
    if charged
      total = total + charge.cents
  total

--- What the network delivered: the request for order 17 came twice, since the sender
--- timed out and retried while the first copy was on its way.
pub inbox() -> List[Charge]
=
  const first = Charge(key: "order-17", cents: 1990)
  const second = Charge(key: "order-18", cents: 4500)
  [first, second, first]

--- A stand-in for the bank that prints each debit.
pub handler printing() for Bank
  uses @console: Console[print]
  op debit(key, cents) = @console.print("debit {cents} cents for {key}")

--- A stand-in for the bank that does nothing.
pub handler quiet() for Bank
  op debit(key, cents) = unit

--- Receives the inbox, and says which requests were repeats.
pub main() -> Unit
  uses @console: Console[print]
=
  var seen: HashSet[Text] = empty_hash_set()
  for charge in inbox()
    const charged = receive(charge, edit seen) with @bank = printing()
    if not charged
      @console.print("{charge.key} again: already debited, nothing done")
  @console.print("ledger: {seen}")

test "a request that arrives twice is debited once"
  given @bank = quiet()
  do total_of(inbox())
  expect result == 6490

test "a key already in the ledger is not debited"
  given @bank = quiet()
  do total_of([Charge(key: "order-17", cents: 1990), Charge(key: "order-17", cents: 1990)])
  expect result == 1990
```

`una run .` prints:

```text include="program/expected/output.txt"
debit 1990 cents for order-17
debit 4500 cents for order-18
order-17 again: already debited, nothing done
ledger: {"order-17", "order-18"}
```

Three things to read in it:

- The inbox holds the request for order 17 twice, as a network delivers it after a retry. The bank prints two debits, not three.
- `main` owns the ledger, a `var`, and passes it to `receive` with `edit seen`. Nothing else can change it, and the ledger it prints at the end is the one every call updated. A hash set lists its keys in the order they were first added, so the output is the same on every run.
- The bank is a capability whose stand-ins are handlers written in Una: one prints each debit, one does nothing for the tests. A real bank, and the network between, are not on this page.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test payments "a request that arrives twice is debited once" ... ok
test payments "a key already in the ledger is not debited" ... ok

2 tests: 2 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| The bank is debited only for a key that the ledger passed to `receive` does not hold | proven | The condition `where not seen.has(item: charge.key)` on `debit` in the header of `receive`: the verifier proves it at every place in the body where a debit may run, an `effect_condition` obligation. The first refused change below breaks it. |
| A request whose key is already in the ledger is answered `false` | proven | The first `ensures` of `receive`. |
| When `receive` returns, the request's key is in the ledger | proven | The second `ensures` of `receive`, on every path of its body. The second refused change below breaks it. |
| A request that is debited adds exactly one key to the ledger; one that is not leaves its size unchanged | proven | The last two `ensures` of `receive`. |
| Only `receive`'s caller and `receive` change the ledger | proven | A rule of the checker: a value changes only through a `var` or an `edit` parameter, and a handler's parameters cannot be changed. The third refused change below tries. |
| A key in the ledger stays in it from one call of `receive` to the next | by construction | The body only adds to the ledger. No clause can state it: it speaks of every key of `old(seen)`, and the refinement language has no quantifier over the items of a set. |
| A key is debited at most once over a stream of requests | by construction | Each call debits only a key the ledger lacks and leaves the key in it (proven, the rows above). That the ledger keeps its keys between calls is the row above this one (by construction). |
| `receive` performs at most one debit per call | by construction | The body holds one `debit`, on the branch for a new key. The condition is of the ledger passed in, so it would not refuse a second debit in the same call. |
| A request that arrives twice is debited once; two copies of one key give one debit | tested | Two tests, and the output of `una run`, for the inboxes they name. |
| Every copy of one request carries the same key, and two requests never share one | assumed | A fact about the senders. The receiver can only trust the key it is given. |
| The debit and the key are recorded together | assumed | In this program both happen in one call of one process. A service that stores its ledger elsewhere needs that store to record the key with the charge. |

A receiver that debits first and looks at the ledger afterwards is refused. Here the debit has moved above the `if`:

```diff include="program..refused/1:src/payments.una"
--- a/src/payments.una
+++ b/src/payments.una
@@ -21,10 +21,10 @@
   ensures not result implies seen.len == old(seen).len
   uses @bank: Bank[debit where not seen.has(item: charge.key)]
 =
+  @bank.debit(charge.key, cents: charge.cents)
   if seen.has(item: charge.key)
     false
   else
-    @bank.debit(charge.key, cents: charge.cents)
     edit seen.add(item: charge.key)
     true
 
```

`una check .` answers with [U5001](/docs/errors/U5001/) and a counterexample: a ledger that holds one key, the request's own, and a debit that runs anyway.

```text include="refused/1/expected/rendered.txt"
[U5001] Error: `@bank.debit` may run where `not seen.has(item: charge.key)` is not proven
    ╭─[ src/payments.una:24:3 ]
    │
 22 │   uses @bank: Bank[debit where not seen.has(item: charge.key)]
    │                                ───────────────┬──────────────
    │                                               ╰──────────────── condition
    │
 24 │   @bank.debit(charge.key, cents: charge.cents)
    │   ──────────────────────┬─────────────────────
    │                         ╰─────────────────────── `@bank.debit` may run where `not seen.has(item: charge.key)` is not proven
    │
    │ Help 1: repair 1: guard the operation with `if not seen.has(item: charge.key)`
    │
    │ Help 2: repair 2: add `requires not seen.has(item: charge.key)` to the enclosing function; its callers then prove it
    │
    │ Note 1: obligation ob-3b0601b6a9ae (effect_condition) is refuted: not seen.has(item: charge.key)
    │
    │ Note 2: counterexample: charge = Charge#0, charge.cents = 0, charge.key = Text#0, seen = HashSet#0, seen.len = 1
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

A receiver that debits and forgets is refused too. Here the line that records the key is gone:

```diff include="program..refused/2:src/payments.una"
--- a/src/payments.una
+++ b/src/payments.una
@@ -25,7 +25,6 @@
     false
   else
     @bank.debit(charge.key, cents: charge.cents)
-    edit seen.add(item: charge.key)
     true
 
 --- Handles every request of `inbox` in order, and gives the cents debited.
```

`una check .` answers with [U5001](/docs/errors/U5001/) twice, with a counterexample each: from an empty ledger, a debit that leaves the key out of it and the ledger's size unchanged.

```text include="refused/2/expected/rendered.txt"
[U5001] Error: postcondition of `receive` is refuted
    ╭─[ src/payments.una:28:5 ]
    │
 19 │   ensures seen.has(item: charge.key)
    │           ─────────────┬────────────
    │                        ╰────────────── ensures clause
    │
 28 │     true
    │     ──┬─
    │       ╰─── postcondition of `receive` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `seen.has(item: charge.key)` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-e3beeca73cdb (postcondition) is refuted: seen.has(item: charge.key)
    │
    │ Note 2: counterexample: charge = Charge#0, charge.cents = 0, charge.key = Text#0, seen = HashSet#0, seen.len = 0
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
[U5001] Error: postcondition of `receive` is refuted
    ╭─[ src/payments.una:28:5 ]
    │
 20 │   ensures result implies seen.len == old(seen).len + 1
    │           ──────────────────────┬─────────────────────
    │                                 ╰─────────────────────── ensures clause
    │
 28 │     true
    │     ──┬─
    │       ╰─── postcondition of `receive` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `result implies seen.len == old(seen).len + 1` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-fd370b5227b5 (postcondition) is refuted: result implies seen.len == old(seen).len + 1
    │
    │ Note 2: counterexample: charge = Charge#0, charge.cents = 0, charge.key = Text#0, seen = HashSet#0, seen.len = 0
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

The ledger cannot be hidden in a handler either. Here a bank tries to keep it in its parameter, as an object would keep it in a field:

```diff include="program..refused/3:src/payments.una"
--- a/src/payments.una
+++ b/src/payments.una
@@ -53,6 +53,11 @@
   uses @console: Console[print]
   op debit(key, cents) = @console.print("debit {cents} cents for {key}")
 
+--- A bank that keeps its own ledger, as an object would keep it in a field.
+pub handler remembering(seen: HashSet[Text]) for Bank
+  op debit(key, cents) =
+    edit seen.add(item: key)
+
 --- A stand-in for the bank that does nothing.
 pub handler quiet() for Bank
   op debit(key, cents) = unit
```

`una check .` answers with [U2019](/docs/errors/U2019/): a handler's parameter is fixed when the handler is installed.

```text include="refused/3/expected/rendered.txt"
[U2019] Error: `seen` is not editable; declare it `var seen`, or the parameter `edit seen`
    ╭─[ src/payments.una:59:10 ]
    │
 59 │     edit seen.add(item: key)
    │          ──┬─
    │            ╰─── `seen` is not editable; declare it `var seen`, or the parameter `edit seen`
    │
    │ Note: run `una explain U2019` for an explanation
────╯
```

## What it replaces elsewhere

Elsewhere an idempotent receiver usually keeps the keys it has seen in a field of a service object, or in a table that a middleware looks at before the handler runs. The rule "record the key with the work" lives in a comment or in a transaction, and a reader learns which code touches the record by searching for the field.

In Una the record is a value that one loop owns and passes on with `edit`. The function that may change it says so in its header, and the same header grants the bank's `debit` only for a key the record did not hold when the call began. So a receiver that debits a key the ledger already held when the call began, or records no key, is refused by the verifier rather than found in a duplicate charge. A second debit later in the same call is not refused; the table above says so.

## Limits

- The ledger lives as long as the loop that owns it. A real service keeps its keys in a store that survives a restart; that store would be a capability, and whether it records the key with the charge is a property of the store, assumed here.
- The ledger grows without end. A real one forgets keys after a time the senders agree on; this page does not.
- Each call is proven to debit only a key the ledger lacks, and to leave the key in it. That the ledger keeps its earlier keys from one call to the next rests on the code: stating it needs a quantifier over the set's items, which the refinement language does not have. So "at most once over a stream" is proven call by call and joined by construction.
- The condition on `debit` is of the ledger as the caller passed it, so it does not count debits within one call; that `receive` debits at most once per call rests on the code.
- The set costs O(|k|) expected, amortized, per message, not O(|k|) in the worst case, for two reasons: the bound rests on the keyed hash spreading the keys, and the message whose key makes the table grow costs O(n · |k|).
- One loop owns the ledger, so requests are handled one at a time. Tasks that handled them side by side could not share it: a task cannot change a binding declared outside it.
