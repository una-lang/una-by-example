---
pattern: 1
title: Dead-letter queue
summary: A message that keeps failing must not block the queue behind it, and must not be lost either: it is set aside with the reason, after a few tries.
editions: ["0.5"]
codes: [U5001]
---

# Dead-letter queue

A count of tries whose type stops at the last one, and a drain whose refinement type keeps the messages handled and set aside equal in number to those taken.

## The problem

A shop puts one message on a queue for each order: reserve so many units of a product. A consumer takes the messages off in order and asks the stock service to reserve. Most messages go through on the first try. Some fail for a moment, because the stock of a product is locked, and go through on the next try. A few never will: an order for no units is malformed, and a product whose stock stays locked fails every try. If the consumer retries such a message forever, every order behind it waits. If it drops the message, an order is lost and nobody knows. So after a few tries the message is set aside, with the reason and the number of tries, on a list a person reads: the dead-letter queue. Someone reading the consumer should be able to tell how many tries a message gets, and that no message is dropped on the way.

## How it works

A dead-letter queue is where a consumer puts a message it cannot process, after a set number of tries, together with the reason. The messages behind it then go on, and the failed one is kept for a person or a later job to look at, instead of being retried forever or dropped. It separates two kinds of failure: one that may pass on a later try, and one that never will, such as a malformed message. Reach for it on any queue whose consumer takes messages in order and must not stall on one bad message. It does not fit when the messages for one key must be processed strictly in order, since setting one aside lets the next overtake it; and a call that a caller waits on wants its error returned to the caller, with [retry with backoff](/patterns/distributed/retry-with-backoff/) for the failures that pass.

The consumer of this entry tries each order up to 3 times, and every order it takes ends handled or set aside:

```mermaid
flowchart TD
    accTitle: Each order is tried up to 3 times: a reservation that succeeds is handled, a malformed order is set aside at once, a transient failure is tried again until the third try and then set aside, and the drain takes the next order until the queue is empty
    T["Take the next order off the queue: try 1"] --> R["Ask the stock service to reserve, with the number of the try"]
    R -->|reserved| H["Handled: keep its id, one more taken"]
    R -->|Malformed| DM["Dead letter at once: the order, Malformed and the try, one more taken"]
    R -->|Transient| L{"Was it try 3?"}
    L -->|no| N["Try again at once, with the number plus 1"]
    N --> R
    L -->|yes| DT["Dead letter: the order, Transient and try 3, one more taken"]
    H -->|next order| T
    DM -->|next order| T
    DT -->|next order| T
    T -->|the queue is empty| E["The drain ends: the taken count, the handled ids and the dead letters"]
```

Here the tries follow each other with no wait, and the dead letters are a list the drain returns; a broker's dead-letter queue is usually a queue of its own, stored so that it survives a restart, and the consumer waits between tries.

## Una's form

The count of tries is a refined kind: an `Int` from 1 to the last try allowed ([Kinds](/learn/kinds/)). Every try's number is a `Tries`, so a call that would make a fourth try is refused by the verifier, not found in production:

```una include="program/src/reservations.una#Tries"
--- The number of a try, from the first to the last one allowed.
pub kind Tries = Int where it >= 1 and it <= max_tries
```

The tries of one message are a recursive function, as in [Retry with backoff](/patterns/distributed/retry-with-backoff/). The stock service is a capability whose operation fails with a declared kind ([Capabilities](/learn/capabilities/), [Results and failures](/learn/failure/)), and a `when` over the failure decides: `Malformed` is set aside at once, `Transient` is tried again until the last try. Its result is a `Fate`, a value that says where the message ended:

```una include="program/src/reservations.una#fate_of"
--- Tries `order` from try `round` on, until it is handled, fails for good, or has had its
--- last try.
pub fate_of(order: Order, round: Tries) -> Fate
  uses @stock: Stock[reserve]
=
  const outcome = attempt @stock.reserve(order, round: round)
  when outcome
    is Ok(done) -> Handled(tries: round)
    is Err(failure) ->
      when failure
        is Malformed -> DeadLettered(reason: Malformed, tries: round)
        is Transient ->
          if round == max_tries
            DeadLettered(reason: Transient, tries: round)
          else
            fate_of(order, round: round + 1)
```

The promise that no message is lost is a refined kind too. A `Drain` counts the messages taken and keeps the ids handled and the letters set aside; an `Accounted` drain is one where the two lists together hold exactly as many as were taken ([Contracts](/learn/contracts/)):

```una include="program/src/reservations.una#Accounted"
--- A drain that has lost no message: each one taken is handled or set aside, once.
pub kind Accounted = Drain where it.handled.len + it.dead.len == it.taken
```

`settle` takes a drain and a message's fate, and returns the next drain. Its result type is `Accounted`, so the verifier checks each arm: a handled message adds one id, a dead letter adds one letter, and each adds one to the count taken. The loop's `var` is an `Accounted` too, and a type's refinement is a fact the loop keeps from one message to the next ([Loops](/learn/loops/)):

```una include="program/src/reservations.una#settle"
--- The drain after `order` met `fate`: one more message taken, and its id or its letter kept.
pub settle(drain: Accounted, order: Order, fate: Fate) -> Accounted
  ensures result.taken == drain.taken + 1
=
  when fate
    is Handled(tries) -> Drain(taken: drain.taken + 1,
      handled: drain.handled.append(item: order.id), dead: drain.dead
    )
    is DeadLettered(reason, tries) -> Drain(taken: drain.taken + 1, handled: drain.handled,
      dead: drain.dead.append(item: Letter(order: order, reason: reason, tries: tries))
    )
```

What makes the form Una's own is where the rules live. Elsewhere the number of tries is a setting of the queue, and "every message ends handled or dead-lettered" is a property of the broker that the consumer trusts. Here the number of tries and the two counts are types of the consumer's own values, and the verifier holds every path to them.

## The program

```una title="program/src/reservations.una" verified="check, run, test" include="program/src/reservations.una"
module reservations

--- How reserving stock for an order can fail. `Transient` may pass on a later try;
--- `Malformed` never will.
pub kind ReserveError = Transient | Malformed

--- A message on the queue: reserve `units` of `sku` for the order `id`.
pub kind Order
  id: Text
  sku: Text
  units: Int

--- The most tries one message gets before it is set aside.
const max_tries: Nat = 3

--- The number of a try, from the first to the last one allowed.
pub kind Tries = Int where it >= 1 and it <= max_tries

--- The stock service that reserves stock for each message. Each request carries the
--- number of its try.
pub capability Stock
  op reserve(order: Order, round: Int) -> Unit
    fails ReserveError

--- Where one message ended: handled on some try, or set aside with the failure of its last try.
pub kind Fate = Handled(tries: Tries) | DeadLettered(reason: ReserveError, tries: Tries)

--- A message set aside: the order, why, and after how many tries.
pub kind Letter
  order: Order
  reason: ReserveError
  tries: Tries

--- What a drain has done: the messages it took, the ids it handled, the letters it set aside.
pub kind Drain
  taken: Nat
  handled: List[Text]
  dead: List[Letter]

--- A drain that has lost no message: each one taken is handled or set aside, once.
pub kind Accounted = Drain where it.handled.len + it.dead.len == it.taken

--- Tries `order` from try `round` on, until it is handled, fails for good, or has had its
--- last try.
pub fate_of(order: Order, round: Tries) -> Fate
  uses @stock: Stock[reserve]
=
  const outcome = attempt @stock.reserve(order, round: round)
  when outcome
    is Ok(done) -> Handled(tries: round)
    is Err(failure) ->
      when failure
        is Malformed -> DeadLettered(reason: Malformed, tries: round)
        is Transient ->
          if round == max_tries
            DeadLettered(reason: Transient, tries: round)
          else
            fate_of(order, round: round + 1)

--- The drain after `order` met `fate`: one more message taken, and its id or its letter kept.
pub settle(drain: Accounted, order: Order, fate: Fate) -> Accounted
  ensures result.taken == drain.taken + 1
=
  when fate
    is Handled(tries) -> Drain(taken: drain.taken + 1,
      handled: drain.handled.append(item: order.id), dead: drain.dead
    )
    is DeadLettered(reason, tries) -> Drain(taken: drain.taken + 1, handled: drain.handled,
      dead: drain.dead.append(item: Letter(order: order, reason: reason, tries: tries))
    )

--- Takes every message off `queue`, in order. A message that keeps failing is set aside, so
--- the messages behind it are still handled.
pub drain(queue: List[Order]) -> Accounted
  uses @stock: Stock[reserve]
=
  var state: Accounted = Drain(taken: 0, handled: [], dead: [])
  for order in queue
    const fate = fate_of(order, round: 1)
    state = settle(state, order: order, fate: fate)
  state

--- A stand-in for the stock service that prints each try. Orders for a sku in `down` fail
--- every try for now, orders for a sku in `busy` fail their first try, and an order for no
--- units is malformed.
pub handler warehouse(down: List[Text], busy: List[Text]) for Stock
  uses @console: Console[print]
  op reserve(order, round) =
    if order.units <= 0
      @console.print("  {order.id} try {round}: malformed")
      fail Malformed
    else if down.contains(item: order.sku) or (busy.contains(item: order.sku) and round == 1)
      @console.print("  {order.id} try {round}: transient failure")
      fail Transient
    else
      @console.print("  {order.id} try {round}: reserved")

--- The morning's queue: five orders, one of them for no units.
pub morning() -> List[Order] = [Order(id: "ord-1", sku: "LAMP-01", units: 2),
  Order(id: "ord-2", sku: "DESK-02", units: 1), Order(id: "ord-3", sku: "LAMP-01", units: 0),
  Order(id: "ord-4", sku: "RUG-07", units: 3), Order(id: "ord-5", sku: "CHAIR-09", units: 4)
]

--- Drains the morning's queue while the rug's stock is locked and the desk's is busy.
pub main() -> Unit
  uses @console: Console[print]
=
  const state = drain(morning()) with @stock = warehouse(down: ["RUG-07"], busy: ["DESK-02"])
  @console.print("handled: {state.handled}")
  for letter in state.dead
    @console.print("dead letter {letter.order.id}: {letter.reason} on try {letter.tries}")
  @console.print("{state.taken} taken, {state.handled.len} handled, {state.dead.len} set aside")

--- A console that prints nothing: for tests.
handler quiet() for Console
  op print(line) = unit

test "a message that fails once is handled on its second try"
  given @console = quiet()
  given @stock = warehouse(down: [], busy: ["DESK-02"])
  do fate_of(Order(id: "ord-2", sku: "DESK-02", units: 1), round: 1)
  expect result == Handled(tries: 2)

test "a message that keeps failing is set aside after its last try"
  given @console = quiet()
  given @stock = warehouse(down: ["RUG-07"], busy: [])
  do fate_of(Order(id: "ord-4", sku: "RUG-07", units: 3), round: 1)
  expect result == DeadLettered(reason: Transient, tries: 3)

test "a malformed message is set aside at once"
  given @console = quiet()
  given @stock = warehouse(down: [], busy: [])
  do fate_of(Order(id: "ord-3", sku: "LAMP-01", units: 0), round: 1)
  expect result == DeadLettered(reason: Malformed, tries: 1)

test "the messages behind a dead letter are still handled"
  given @console = quiet()
  given @stock = warehouse(down: ["RUG-07"], busy: ["DESK-02"])
  do drain(morning()).handled
  expect result == ["ord-1", "ord-2", "ord-5"]

test "every message of the queue is taken"
  given @console = quiet()
  given @stock = warehouse(down: ["RUG-07"], busy: ["DESK-02"])
  do drain(morning()).taken
  expect result == 5
```

`una run .` prints:

```text include="program/expected/output.txt"
  ord-1 try 1: reserved
  ord-2 try 1: transient failure
  ord-2 try 2: reserved
  ord-3 try 1: malformed
  ord-4 try 1: transient failure
  ord-4 try 2: transient failure
  ord-4 try 3: transient failure
  ord-5 try 1: reserved
handled: ["ord-1", "ord-2", "ord-5"]
dead letter ord-3: Malformed on try 1
dead letter ord-4: Transient on try 3
5 taken, 3 handled, 2 set aside
```

Three things to read in it:

- The order for no units, `ord-3`, is set aside after one try: a malformed message will not pass on a second. The rug's order, `ord-4`, fails three times and is set aside on its last try. The order behind both, `ord-5`, is still handled.
- The stand-in for the stock service is a handler written in Una. It keeps no state, so it learns which try it serves from the request, which carries the number of its try, and prints each one.
- The letters keep the whole order, the reason and the tries. A person, or a later program, can send them again once the cause is fixed; see Limits.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test reservations "a message that fails once is handled on its second try" ... ok
test reservations "a message that keeps failing is set aside after its last try" ... ok
test reservations "a malformed message is set aside at once" ... ok
test reservations "the messages behind a dead letter are still handled" ... ok
test reservations "every message of the queue is taken" ... ok

5 tests: 5 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| No message is tried before the first try or after the third | proven | Every try's number is a `Tries`; the recursive call's `round + 1` is checked against it, so it is made only below the last try. |
| The ids handled and the letters set aside together number exactly the messages taken | proven | The refinement of `Accounted`, checked at each arm of `settle`, and kept by the loop's `var`. |
| Each message taken ends either handled or set aside, once | by construction | Each arm of `settle` adds the message's id or its letter, and the loop calls `settle` once per message. The count above does not tie an id to its message. |
| Each call of `settle` takes exactly one message | proven | The `ensures` of `settle`. |
| A message set aside carries the failure of its last try and the number of tries it had | by construction | `fate_of` builds the `DeadLettered` from the failure it has just matched and the try it has just made. |
| A malformed message is not tried again | by construction | Its arm returns at once; no tool states it as a claim. |
| A message that fails once is handled on its second try; one that keeps failing is set aside on its third; a malformed one on its first; the messages behind a dead letter are still handled, and every message of the queue is taken | tested | Five tests, for the messages they name. |
| `fate_of` returns for every try | by construction | `round` goes up by one and stops at the last try. Una does not check that a recursion ends. |
| A failure called `Transient` may pass and one called `Malformed` will not | assumed | A fact about the stock service. The consumer can only trust what its failure says. |
| The queue delivers each message to this consumer once, in order | assumed | A fact about the broker. A message delivered twice is the problem of [Idempotent receiver](/patterns/distributed/idempotent-receiver/). |

A drain that forgets a dead letter is refused. Here the arm for a dead letter counts the message as taken but keeps no letter:

```diff include="program..refused/1:src/reservations.una"
--- a/src/reservations.una
+++ b/src/reservations.una
@@ -66,7 +66,7 @@
       handled: drain.handled.append(item: order.id), dead: drain.dead
     )
     is DeadLettered(reason, tries) -> Drain(taken: drain.taken + 1, handled: drain.handled,
-      dead: drain.dead.append(item: Letter(order: order, reason: reason, tries: tries))
+      dead: drain.dead
     )
 
 --- Takes every message off `queue`, in order. A message that keeps failing is set aside, so
```

`una check .` answers with [U5001](/docs/errors/U5001/) and the drain that breaks it: a message taken, no id added, no letter added.

```text include="refused/1/expected/rendered.txt"
[U5001] Error: refinement `result.handled.len + result.dead.len == result.taken` is refuted
    ╭─[ src/reservations.una:68:39 ]
    │
 41 │     pub kind Accounted = Drain where it.handled.len + it.dead.len == it.taken
    │                                      ────────────────────┬───────────────────
    │                                                          ╰───────────────────── where clause
    │
 68 │ ╭─▶     is DeadLettered(reason, tries) -> Drain(taken: drain.taken + 1, handled: drain.handled,
    ┆ ┆
 70 │ ├─▶     )
    │ │
    │ ╰─────────── refinement `result.handled.len + result.dead.len == result.taken` is refuted
    │
    │     Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `result.handled.len + result.dead.len == result.taken` does not hold
    │
    │     Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, result.handled.len + result.dead.len == result.taken) else fail <Variant>`
    │
    │     Note 1: obligation ob-bed666eaf315 (refinement) is refuted: result.handled.len + result.dead.len == result.taken
    │
    │     Note 2: counterexample: drain = Drain#0, drain.dead = List#1, drain.dead.len = 0, drain.handled = List#3, drain.handled.len = 1, drain.taken = 1, fate = DeadLettered, fate.reason = Transient, fate.tries = 1, order = Order#0, order.id = Text#0, result = Drain#1, result.dead = List#1, result.dead.len = 0, result.handled = List#3, result.handled.len = 1, result.taken = 2
    │
    │     Note 3: run `una explain U5001` for an explanation
────╯
```

A consumer that retries past the last try is refused too. Here the test for the last try becomes `round > max_tries`, which never holds, so a message that keeps failing would be tried forever:

```diff include="program..refused/2:src/reservations.una"
--- a/src/reservations.una
+++ b/src/reservations.una
@@ -52,7 +52,7 @@
       when failure
         is Malformed -> DeadLettered(reason: Malformed, tries: round)
         is Transient ->
-          if round == max_tries
+          if round > max_tries
             DeadLettered(reason: Transient, tries: round)
           else
             fate_of(order, round: round + 1)
```

`una check .` answers with [U5001](/docs/errors/U5001/) at the next try's number, with the try that breaks it: from the third try, a fourth.

```text include="refused/2/expected/rendered.txt"
[U5001] Error: refinement `(round + 1) >= 1 and (round + 1) <= 3` is refuted
    ╭─[ src/reservations.una:58:35 ]
    │
 17 │ pub kind Tries = Int where it >= 1 and it <= max_tries
    │                            ─────────────┬─────────────
    │                                         ╰─────────────── where clause
    │
 58 │             fate_of(order, round: round + 1)
    │                                   ────┬────
    │                                       ╰────── refinement `(round + 1) >= 1 and (round + 1) <= 3` is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `(round + 1) >= 1 and (round + 1) <= 3` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, (round + 1) >= 1 and (round + 1) <= 3) else fail <Variant>`
    │
    │ Note 1: obligation ob-56f1c791b44f (refinement) is refuted: (round + 1) >= 1 and (round + 1) <= 3
    │
    │ Note 2: counterexample: failure = Transient, outcome = Err, outcome.failure = Unknown#0, round = 3
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

Elsewhere a dead-letter queue is usually a feature of the broker: a queue gets a "maximum receive count" and a second queue, and a message received that many times without an acknowledgement moves there on its own. The consumer throws, the broker counts. That the consumer never drops a message without an acknowledgement, and that a malformed message is not retried, are conventions of the consumer's code that a reviewer checks.

In Una the count is the consumer's value, with a type that stops at the last try, and the record of where each message ended is a value whose type keeps handled plus set aside equal to taken. Which failures are worth another try is a `when` over a declared kind, so a new kind of failure is a decision the consumer must make before it compiles.

## Limits

- The tries of one message follow each other with no wait between them. A real consumer waits between tries, with a schedule like the one of [Retry with backoff](/patterns/distributed/retry-with-backoff/), or puts the message back on the queue with a delay.
- The dead letters live in a list that the drain owns. A real dead-letter queue is a store that survives a restart; that store would be a capability, and whether it keeps the letter before the message is acknowledged is a property of the store, assumed here.
- The refinement counts the messages; it does not say that the id kept is the message's own, or that a message is not both handled and set aside. Those follow from the code of `settle`, which takes one message and adds it once.
- The program does not send the dead letters again. A redrive would filter the letters whose reason is `Transient`, and drain them as a new queue once the stock is unlocked.
- The verifier does not prove that the loop takes every message of the queue: a loop forgets how many times it ran. That `taken` equals the queue's length is tested, for the queue the test names, not proven.
- Over the host's `Http`, a response and every failure are labeled `internal`, and a stock service reached that way would return `internal` failures; see [Retry with backoff](/patterns/distributed/retry-with-backoff/).
