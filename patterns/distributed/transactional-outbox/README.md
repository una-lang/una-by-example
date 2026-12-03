---
pattern: 1
title: Transactional outbox
summary: A change is saved and a message must announce it, and a crash between the two must lose neither one without the other.
editions: ["0.5"]
codes: [U5001]
---

# Transactional outbox

The change and its message are written in one assignment of one value, and a relay counts a message out only once the broker confirms it.

## The problem

A shop saves each order in its database and tells the warehouse and the mail service about it through a message broker. Saving and sending are two calls to two systems. If the order is saved and the process stops before the message goes out, the warehouse never hears of the order. If the message goes out first and the save fails, the warehouse ships an order that does not exist. The fix is to save the message with the order, in the same write, in an outbox kept beside the orders. A relay then reads the outbox and publishes what waits. It must never count a message as sent before the broker confirmed it, and it must never skip one.

## How it works

A transactional outbox saves a change and the message that announces it in the same write, to the same store. A separate relay then reads the messages that wait and publishes them to a broker, and marks each one sent only after the broker confirms it. A crash can then lose neither the change without its message nor the message without its change, at the price of sending a message twice when a confirmation is lost. Reach for it when a service must both update its own data and tell other services, and the store and the broker share no transaction. The receivers must then drop a copy they have seen ([Idempotent receiver](/patterns/distributed/idempotent-receiver/)); when the parties can wait for each other and must agree at once, [Two-phase commit](/patterns/distributed/two-phase-commit/) is the alternative.

The store of this entry holds the orders, the outbox and a count of the messages out, and the relay moves that count only on a confirmation:

```mermaid
sequenceDiagram
    accTitle: place writes the order and its message to the store in one assignment, and the relay publishes the waiting messages in order, counting one out only when the broker confirms it
    participant P as place
    participant S as Store
    participant R as relay
    participant B as Broker
    P->>S: one assignment, the order added to orders and its message to the outbox
    loop until the count of messages out reaches the end of the outbox
        R->>S: take the message at the count
        R->>B: publish(message)
        alt confirmed
            B-->>R: Ok
            R->>S: count plus 1
        else broker down, or confirmation lost
            B-->>R: NoAnswer
            Note over R: stop, the message and those after it wait for the next round
        end
    end
```

Here the store is a value in memory and the one write is one assignment; a real outbox is a table written in the same database transaction as the orders.

## Una's form

The store is a value, a record of the orders, the outbox and a count of the messages out. `place` takes it as an `edit` parameter and writes the order and its message in one assignment ([Memory](/learn/memory/)). Its contract says both lists grow by one ([Contracts](/learn/contracts/)):

```una include="program/src/orders.una#place"
--- Accepts an order. The order and the message that announces it are written in one change
--- of the store, so neither is ever there without the other.
pub place(order: Order, edit store: Store) -> Unit
  ensures store.orders.len == old(store).orders.len + 1
  ensures store.outbox.len == old(store).outbox.len + 1
  ensures store.published == old(store).published
=
  const message = Message(id: store.outbox.len, order: order.key, cents: order.cents)
  store = Store(orders: store.orders.append(item: order),
    outbox: store.outbox.append(item: message), published: store.published
  )
```

The broker is a capability whose `publish` may fail ([Capabilities](/learn/capabilities/), [Results and failures](/learn/failure/)). `deliver_next` publishes the first message that waits, and its contract says when the count may move: by exactly one when the broker confirmed, and not at all otherwise.

```una include="program/src/orders.una#deliver_next"
--- Publishes the first entry that waits, and counts it out only once the broker confirmed
--- it. Gives whether it did.
pub deliver_next(edit store: Store) -> Bool
  ensures result implies store.published == old(store).published + 1
  ensures not result implies store == old(store)
  ensures store.outbox.len == old(store).outbox.len
  ensures store.orders.len == old(store).orders.len
  uses @broker: Broker[publish]
=
  const next = store.outbox.at(index: store.published)
  when next
    is None -> false
    is Some(message) ->
      const sent = attempt @broker.publish(message)
      when sent
        is Err(failure) -> false
        is Ok(done) ->
          store = Store(orders: store.orders, outbox: store.outbox, published: store.published + 1)
          true
```

The relay is a `for until` loop ([Loops](/learn/loops/)). It runs until the count reaches the end of the outbox, and stops at the first message the broker does not confirm. Its measure, the number of messages that wait, lets the verifier prove that it ends.

```una include="program/src/orders.una#relay"
--- Publishes the waiting entries in order, and stops at the first the broker does not
--- confirm: it waits, with every entry after it, for the next round. Gives how many went out.
pub relay(edit store: Store) -> Int
  uses @broker: Broker[publish]
=
  var count = 0
  for until store.published >= store.outbox.len decreases store.outbox.len - store.published
    const sent = deliver_next(edit store)
    stop when not sent
    count = count + 1
  count
```

What makes the form Una's own is that "one write" is not a promise of a database API here: the store is one value, and a change to it is one assignment. The contract of `place` holds on every path, so code that saves an order without its message is refused before it runs.

## The program

```una title="program/src/orders.una" verified="check, run, test" include="program/src/orders.una"
module orders

--- An order the shop has accepted.
pub kind Order
  key: Text
  cents: Int

--- The message that tells the services downstream about an order. `id` is its place in
--- the outbox, the same in every copy the relay sends.
pub kind Message
  id: Int
  order: Text
  cents: Int

--- A place in the outbox, counted from 0.
pub kind Position = Int where it >= 0

--- The shop's store: its orders, its outbox, and how many outbox entries the broker has
--- taken. The entries before `published` are out; the entries from it on wait.
pub kind Store
  orders: List[Order]
  outbox: List[Message]
  published: Position

--- A store with no orders and no messages.
pub empty() -> Store = Store(orders: [], outbox: [], published: 0)

--- Accepts an order. The order and the message that announces it are written in one change
--- of the store, so neither is ever there without the other.
pub place(order: Order, edit store: Store) -> Unit
  ensures store.orders.len == old(store).orders.len + 1
  ensures store.outbox.len == old(store).outbox.len + 1
  ensures store.published == old(store).published
=
  const message = Message(id: store.outbox.len, order: order.key, cents: order.cents)
  store = Store(orders: store.orders.append(item: order),
    outbox: store.outbox.append(item: message), published: store.published
  )

--- Why the broker did not confirm a message.
pub kind BrokerError = | NoAnswer

--- The message broker the services downstream read from.
pub capability Broker
  op publish(message: Message) -> Unit
    fails BrokerError

--- Publishes the first entry that waits, and counts it out only once the broker confirmed
--- it. Gives whether it did.
pub deliver_next(edit store: Store) -> Bool
  ensures result implies store.published == old(store).published + 1
  ensures not result implies store == old(store)
  ensures store.outbox.len == old(store).outbox.len
  ensures store.orders.len == old(store).orders.len
  uses @broker: Broker[publish]
=
  const next = store.outbox.at(index: store.published)
  when next
    is None -> false
    is Some(message) ->
      const sent = attempt @broker.publish(message)
      when sent
        is Err(failure) -> false
        is Ok(done) ->
          store = Store(orders: store.orders, outbox: store.outbox, published: store.published + 1)
          true

--- Publishes the waiting entries in order, and stops at the first the broker does not
--- confirm: it waits, with every entry after it, for the next round. Gives how many went out.
pub relay(edit store: Store) -> Int
  uses @broker: Broker[publish]
=
  var count = 0
  for until store.published >= store.outbox.len decreases store.outbox.len - store.published
    const sent = deliver_next(edit store)
    stop when not sent
    count = count + 1
  count

--- The state of the network between the relay and the broker. With `AnswerLost`, the broker
--- takes the message, and its confirmation never arrives.
pub kind Network = Up | Down | AnswerLost

--- A message as the broker shows it.
pub shown(message: Message) -> Text = "  broker: message {message.id}, {message.order}, {message.cents} cents"

--- A stand-in for the broker that prints each message it takes.
pub handler printing(network: Network) for Broker
  uses @console: Console[print]
  op publish(message) =
    when network
      is Up -> @console.print(shown(message))
      is Down -> fail NoAnswer
      is AnswerLost ->
        @console.print(shown(message))
        fail NoAnswer

--- A stand-in for the broker that prints nothing.
pub handler quiet(network: Network) for Broker
  op publish(message) =
    if network is Up
      unit
    else
      fail NoAnswer

--- Takes an order, and says how long the outbox is.
pub file_order(order: Order, edit store: Store) -> Unit
  uses @console: Console[print]
=
  place(order, edit store)
  @console.print("{order.key} placed; the outbox holds {store.outbox.len}")

--- One round of the relay over the network given, and what it came to.
pub round(title: Text, network: Network, edit store: Store) -> Unit
  uses @console: Console[print]
=
  @console.print(title)
  const sent = relay(edit store) with @broker = printing(network: network)
  @console.print("  {sent} confirmed; {store.published} of {store.outbox.len} out")

--- Places three orders, runs one quiet round per network state, and says what went out.
pub after(rounds: List[Network]) -> Text
=
  var store = empty()
  for order in [Order(key: "o-1", cents: 1990), Order(key: "o-2", cents: 4500),
    Order(key: "o-3", cents: 990)
  ]
    place(order, edit store)
  var confirmed = 0
  for network in rounds
    const sent = relay(edit store) with @broker = quiet(network: network)
    confirmed = confirmed + sent
  "{confirmed} confirmed; {store.published} of {store.outbox.len} out"

--- Two orders, a round, a third order, then a broker that is down, an answer that is lost,
--- and a broker that is back.
pub main() -> Unit
  uses @console: Console[print]
=
  var store = empty()
  file_order(Order(key: "order-17", cents: 3980), edit store)
  file_order(Order(key: "order-18", cents: 15900), edit store)
  round("round 1, broker up:", network: Up, edit store)
  file_order(Order(key: "order-19", cents: 8900), edit store)
  round("round 2, broker down:", network: Down, edit store)
  round("round 3, answer lost:", network: AnswerLost, edit store)
  round("round 4, broker up:", network: Up, edit store)

test "with the broker up, every message goes out"
  do after([Up])
  expect result == "3 confirmed; 3 of 3 out"

test "a broker that is down leaves every message waiting"
  do after([Down])
  expect result == "0 confirmed; 0 of 3 out"

test "a lost answer leaves the message waiting"
  do after([AnswerLost])
  expect result == "0 confirmed; 0 of 3 out"

test "after an outage and a lost answer, the next round sends everything"
  do after([Down, AnswerLost, Up])
  expect result == "3 confirmed; 3 of 3 out"
```

`una run .` prints:

```text include="program/expected/output.txt"
order-17 placed; the outbox holds 1
order-18 placed; the outbox holds 2
round 1, broker up:
  broker: message 0, order-17, 3980 cents
  broker: message 1, order-18, 15900 cents
  2 confirmed; 2 of 2 out
order-19 placed; the outbox holds 3
round 2, broker down:
  0 confirmed; 2 of 3 out
round 3, answer lost:
  broker: message 2, order-19, 8900 cents
  0 confirmed; 2 of 3 out
round 4, broker up:
  broker: message 2, order-19, 8900 cents
  1 confirmed; 3 of 3 out
```

Three things to read in it:

- Round 2 finds the broker down. Message 2 stays in the outbox, and the count stays at 2 of 3.
- Round 3 is the hard case. The broker takes message 2, and its confirmation is lost on the way back. The relay cannot tell this from a broker that is down, so message 2 still waits, and round 4 sends it again. The broker sees message 2 twice, with the same `id`. This is at-least-once delivery: the receiving side drops the copy, as an [Idempotent receiver](/patterns/distributed/idempotent-receiver/) does with its ledger of keys.
- The broker is a stand-in written in Una, with a switch for the state of the network. A real broker, and the network between, are assumed.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test orders "with the broker up, every message goes out" ... ok
test orders "a broker that is down leaves every message waiting" ... ok
test orders "a lost answer leaves the message waiting" ... ok
test orders "after an outage and a lost answer, the next round sends everything" ... ok

4 tests: 4 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| Placing an order adds exactly one order and exactly one message | proven | The first two `ensures` of `place`, on every path of its body. |
| Placing an order does not change what counts as out | proven | The third `ensures` of `place`. |
| A message is counted out only when the broker confirmed it | proven | The first two `ensures` of `deliver_next`: the count moves by one with a `true` result, and the store is unchanged with a `false` one. |
| Delivering never drops or adds a message or an order | proven | The last two `ensures` of `deliver_next`. |
| The count of messages out is never negative | proven | Its kind, `Position`, a refinement checked at each write. |
| The relay ends | proven | The `decreases` measure of its `for until`: at least 0 where the loop goes on, and smaller after each confirmed message. |
| The relay publishes in outbox order, and the messages after an unconfirmed one wait with it | by construction | The relay always publishes the entry at the count, and stops at the first failure. The contracts speak of the count, not of which message is at it. |
| A message the broker took, whose confirmation was lost, is sent again | tested | Round 3 and round 4 in the output of `una run .`, and the tests, for the rounds they name. |
| An outage leaves every message waiting, and a later round sends them all | tested | Four tests, for the rounds they name. |
| A real store writes the order and the message together, or neither | assumed | Here the store is a value in memory. A database keeps the promise with a transaction over both tables. |
| The receivers drop a copy they have seen | assumed | A fact about the services downstream. The `id` gives them what they need. |

Code that saves the order and forgets its message is refused. Here `place` writes the order only:

```diff include="program..refused/1:src/orders.una"
--- a/src/orders.una
+++ b/src/orders.una
@@ -32,9 +32,8 @@
   ensures store.outbox.len == old(store).outbox.len + 1
   ensures store.published == old(store).published
 =
-  const message = Message(id: store.outbox.len, order: order.key, cents: order.cents)
-  store = Store(orders: store.orders.append(item: order),
-    outbox: store.outbox.append(item: message), published: store.published
+  store = Store(orders: store.orders.append(item: order), outbox: store.outbox,
+    published: store.published
   )
 
 --- Why the broker did not confirm a message.
```

`una check .` answers with [U5001](/docs/errors/U5001/), and the counterexample is an outbox that did not grow:

```text include="refused/1/expected/rendered.txt"
[U5001] Error: postcondition of `place` is refuted
    ╭─[ src/orders.una:35:3 ]
    │
 32 │       ensures store.outbox.len == old(store).outbox.len + 1
    │               ──────────────────────┬──────────────────────
    │                                     ╰──────────────────────── ensures clause
    │
 35 │ ╭─▶   store = Store(orders: store.orders.append(item: order), outbox: store.outbox,
    ┆ ┆
 37 │ ├─▶   )
    │ │
    │ ╰───────── postcondition of `place` is refuted
    │
    │     Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `store.outbox.len == old(store).outbox.len + 1` holds
    │
    │     Help 2: repair 2: adjust the `ensures` clause
    │
    │     Note 1: obligation ob-dcc733b66384 (postcondition) is refuted: store.outbox.len == old(store).outbox.len + 1
    │
    │     Note 2: counterexample: store = Store#0, store.orders = List#1, store.outbox = List#0, store.outbox.len = 0, store.published = 0
    │
    │     Note 3: run `una explain U5001` for an explanation
────╯
```

A relay that counts a message out before the broker confirmed it is refused too. Here the count moves first, and the failure is handled after:

```diff include="program..refused/2:src/orders.una"
--- a/src/orders.una
+++ b/src/orders.una
@@ -58,12 +58,11 @@
   when next
     is None -> false
     is Some(message) ->
+      store = Store(orders: store.orders, outbox: store.outbox, published: store.published + 1)
       const sent = attempt @broker.publish(message)
       when sent
         is Err(failure) -> false
-        is Ok(done) ->
-          store = Store(orders: store.orders, outbox: store.outbox, published: store.published + 1)
-          true
+        is Ok(done) -> true
 
 --- Publishes the waiting entries in order, and stops at the first the broker does not
 --- confirm: it waits, with every entry after it, for the next round. Gives how many went out.
```

`una check .` answers with [U5001](/docs/errors/U5001/): on the path where `publish` fails, the result is `false` and the store has changed.

```text include="refused/2/expected/rendered.txt"
[U5001] Error: postcondition of `deliver_next` is refuted
    ╭─[ src/orders.una:64:28 ]
    │
 52 │   ensures not result implies store == old(store)
    │           ───────────────────┬──────────────────
    │                              ╰──────────────────── ensures clause
    │
 64 │         is Err(failure) -> false
    │                            ──┬──
    │                              ╰──── postcondition of `deliver_next` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `not result implies store == old(store)` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-52cbbdfaa570 (postcondition) is refuted: not result implies store == old(store)
    │
    │ Note 2: counterexample: next.value = Unknown#0, sent.failure = Unknown#0, sent.value = Unknown#0, store = Store#0, store.orders = List#0, store.outbox = List#0, store.published = 1
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

Elsewhere an outbox is a second table in the same database as the orders, written in the same transaction, and a separate process polls it or reads the database's change log. That the two inserts belong together, and that the poller marks a row sent only after the broker's acknowledgment, are conventions of the code around them, checked by review and by tests.

In Una the shape is the same, and the two rules become contracts. `place` states that the order and its message are written together, `deliver_next` states that the count moves only with a confirmation, and the verifier holds every path of both to them.

## Limits

- The store lives in memory, so a restart loses it. In a real service it is a database reached through a capability, and the atomic write is a transaction of that database: assumed here, not proven.
- Delivery is at least once, never exactly once. A lost confirmation means a second copy, and only the receiver can drop it.
- The relay stops at the first message that fails, so one message the broker keeps refusing holds back every message after it. A real relay sets such a message aside after a number of tries.
- The outbox grows without end. A real one deletes or archives the entries before the count.
- The contracts state how the lists grow and how the count moves. That the message at a place is the one for the order at the same place rests on the code: the refinement language cannot read an element of a list.
- `relay` has no contract of its own: a loop forgets the facts of the bindings it updates, so what one round keeps is stated by `deliver_next`, one message at a time.
