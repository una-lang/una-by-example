---
pattern: 1
title: Bulkhead
summary: One slow remote service can tie up every worker of a server; each service should get a fixed share, and no more.
editions: ["0.5"]
codes: [U5001]
---

# Bulkhead

A pool of slots per remote service, whose count in use a refinement type keeps from 0 to its limit, and a proof that a request to one service never touches the other service's slots.

## The problem

A shop's gateway has 6 workers. Each request needs one of them for as long as its call to a remote service lasts: a payment service, or a catalog service. One evening the payment service stops answering. Its calls hang, every new payment takes another worker, and within a minute all 6 wait on payments. The catalog is healthy, but no worker is left to call it, so the whole shop goes down with one service. The gateway wants a fixed share for each service, 2 workers for payments and 4 for the catalog. A payment that finds its share full is refused at once, and the catalog keeps its 4 whatever payments does.

## How it works

A bulkhead splits a shared resource, such as workers, connections or threads, into fixed shares, one per dependency, so that trouble in one share cannot spread to the others. Each call takes a slot from its own share and gives it back when it ends, and a call that finds its share full is refused or made to wait, while the other shares go on as before. Reach for it when one server calls several remote services and one of them can turn slow, holding a worker for as long as it hangs. A server with a single dependency has nothing to separate, and fixed shares leave slots idle that a busy service could have used. A bulkhead limits what a failing service can hold, not whether it is called: a [circuit breaker](/patterns/distributed/circuit-breaker/) stops the calls, and a [timeout](/patterns/distributed/timeout/) bounds how long each one keeps its slot.

Each event of this entry's gateway goes to its own service's pool, and the other pool is left as it was:

```mermaid
flowchart TD
    accTitle: Each event touches one pool: a request takes a free slot of its own service and starts the call, or is refused at once, and the end of a call gives one slot back to that service's pool
    E["An event, handled by the one loop that owns both pools"] --> K{"Which event, for which service?"}
    K -->|"a request for payments"| P{"Fewer than 2 payment slots in use?"}
    K -->|"a request for the catalog"| C{"Fewer than 4 catalog slots in use?"}
    K -->|"a call to a service answers"| F{"At least 1 slot of that service in use?"}
    P -->|yes| PA["Take a payment slot and begin the call: Admitted"]
    C -->|yes| CA["Take a catalog slot and begin the call: Admitted"]
    P -->|no| R["Refused at once, both pools left as they were"]
    C -->|no| R
    F -->|yes| FR["Give one slot back to that service's pool only: Freed"]
    F -->|no| ST["Nothing to give back, the pools left as they were: Stray"]
```

Here a refused request is answered at once and dropped, and one loop owns the pools; many bulkheads are semaphores or thread pools that workers share under a lock, often with a short queue for calls that wait for a slot.

## Una's form

A pool is a kind with a refinement over its two fields: the calls in flight never go below none or above the pool's limit ([Kinds](/learn/kinds/), [Contracts](/learn/contracts/)). Every place that builds a pool is an obligation that this holds:

```una include="program/src/gateway.una#Limit..Pool"
--- The most calls one dependency may have in flight: at least one.
pub kind Limit = Int where it >= 1

--- One dependency's slots: its limit, and the calls in flight.
pub kind Slots
  limit: Limit
  in_use: Int

--- A compartment: never fewer calls in flight than none, and never more than its limit.
pub kind Pool = Slots where it.in_use >= 0 and it.in_use <= it.limit
```

Taking a slot is a function that changes the pool through an `edit` parameter ([Memory](/learn/memory/)), and says in its `ensures` what it did: one more in use, or, when the pool is full, the pool left as it was:

:::steps
```una include="program/src/gateway.una#acquire"
--- Takes a slot, if one is free. A full pool refuses, and is left as it was.
pub acquire(edit pool: Pool) -> Bool
  ensures result implies pool.in_use == old(pool).in_use + 1
  ensures not result implies pool == old(pool)
  ensures not result implies old(pool).in_use == old(pool).limit
  ensures pool.limit == old(pool).limit
=
  if pool.in_use < pool.limit
    pool = Slots(limit: pool.limit, in_use: pool.in_use + 1)
    true
  else
    false
```

1. **`old(pool)`.** `pool` is an `edit` parameter: `acquire` changes the caller's pool. In an `ensures`, `pool` is the pool after the call and `old(pool)` the pool before it ([the value before the call](/learn/contracts/postconditions-ensures-and-counterexamples/#the-value-before-the-call-old)). A slot taken adds one to `in_use`.
2. **`pool == old(pool)`.** A refusal leaves the pool exactly as it was, and the next line says a refusal happens only when the pool was full. The last line keeps the limit as it was in every case.
:::

The promise that makes it a bulkhead is that the shares are separate. `admit` takes both pools, since the gateway holds both, and its two `ensures` state that a request for one service leaves the other service's pool exactly as it was:

```una include="program/src/gateway.una#admit"
--- Takes a slot in the dependency's own pool. The other pool is never touched.
pub admit(dependency: Dependency, edit payments: Pool, edit catalog: Pool) -> Bool
  ensures dependency is Payments implies catalog == old(catalog)
  ensures dependency is Catalog implies payments == old(payments)
=
  when dependency
    is Payments ->
      const taken = acquire(edit payments)
      taken
    is Catalog ->
      const taken = acquire(edit catalog)
      taken
```

A handler in Una keeps no state between calls, and a task cannot change a binding declared outside it ([Capabilities](/learn/capabilities/), [Concurrency](/learn/concurrency/)). So the pools cannot hide in a shared object that workers lock. One loop owns them, a `var` each, sees every request and every end of a call as an event, and passes the pools by name to the function that may change them. What makes the form Una's own is that the limits and the separation are checked on every path, not kept by convention: the verifier finds the path that would take a fifth catalog slot, or a payment slot from the catalog's share.

## The program

```una title="program/src/gateway.una" verified="check, run, test" include="program/src/gateway.una"
module gateway

--- The most calls one dependency may have in flight: at least one.
pub kind Limit = Int where it >= 1

--- One dependency's slots: its limit, and the calls in flight.
pub kind Slots
  limit: Limit
  in_use: Int

--- A compartment: never fewer calls in flight than none, and never more than its limit.
pub kind Pool = Slots where it.in_use >= 0 and it.in_use <= it.limit

--- The slots of the payment service, which can be slow.
const payment_slots: Limit = 2

--- The slots of the catalog service. With the payment slots, 6 workers in all.
const catalog_slots: Limit = 4

--- A pool with every slot free.
pub empty(limit: Limit) -> Pool = Slots(limit: limit, in_use: 0)

--- Takes a slot, if one is free. A full pool refuses, and is left as it was.
pub acquire(edit pool: Pool) -> Bool
  ensures result implies pool.in_use == old(pool).in_use + 1
  ensures not result implies pool == old(pool)
  ensures not result implies old(pool).in_use == old(pool).limit
  ensures pool.limit == old(pool).limit
=
  if pool.in_use < pool.limit
    pool = Slots(limit: pool.limit, in_use: pool.in_use + 1)
    true
  else
    false

--- Gives a slot back when a call ends. With no call in flight, there is nothing to give back.
pub release(edit pool: Pool) -> Bool
  ensures result implies pool.in_use == old(pool).in_use - 1
  ensures not result implies pool == old(pool)
  ensures pool.limit == old(pool).limit
=
  if pool.in_use >= 1
    pool = Slots(limit: pool.limit, in_use: pool.in_use - 1)
    true
  else
    false

--- The services the gateway calls.
pub kind Dependency = Payments | Catalog

--- Takes a slot in the dependency's own pool. The other pool is never touched.
pub admit(dependency: Dependency, edit payments: Pool, edit catalog: Pool) -> Bool
  ensures dependency is Payments implies catalog == old(catalog)
  ensures dependency is Catalog implies payments == old(payments)
=
  when dependency
    is Payments ->
      const taken = acquire(edit payments)
      taken
    is Catalog ->
      const taken = acquire(edit catalog)
      taken

--- Gives a slot back to the dependency's own pool. The other pool is never touched.
pub finish(dependency: Dependency, edit payments: Pool, edit catalog: Pool) -> Bool
  ensures dependency is Payments implies catalog == old(catalog)
  ensures dependency is Catalog implies payments == old(payments)
=
  when dependency
    is Payments ->
      const freed = release(edit payments)
      freed
    is Catalog ->
      const freed = release(edit catalog)
      freed

--- The remote services. A call starts here, and its end comes back later as an event.
pub capability Backend
  op begin(request: Text, target: Dependency) -> Unit

--- What the gateway sees: a request for a service, or a call to a service that ends.
pub kind Event = Arrive(request: Text, target: Dependency) | Finish(target: Dependency)

--- What one event came to.
pub kind Outcome = Admitted | Refused | Freed | Stray

--- Handles one event. A request with a free slot starts its call; one without is refused at
--- once, and never waits for a worker.
pub step(event: Event, edit payments: Pool, edit catalog: Pool) -> Outcome
  uses @backend: Backend[begin]
=
  when event
    is Arrive(request, target) ->
      const admitted = admit(target, edit payments, edit catalog)
      if admitted
        @backend.begin(request, target: target)
        Admitted
      else
        Refused
    is Finish(target) ->
      const freed = finish(target, edit payments, edit catalog)
      if freed then Freed else Stray

--- One letter per event: A admitted, R refused, F a slot freed, S a stray end.
pub letter(outcome: Outcome) -> Text
=
  when outcome
    is Admitted -> "A"
    is Refused -> "R"
    is Freed -> "F"
    is Stray -> "S"

--- The service's name, as a person reads it.
pub name(target: Dependency) -> Text
=
  when target
    is Payments -> "payments"
    is Catalog -> "catalog"

--- The event, in a few words.
pub describe(event: Event) -> Text
=
  when event
    is Arrive(request, target) -> "{request} for {name(target)}"
    is Finish(target) -> "{name(target)} answers"

--- What the outcome means, in a few words.
pub said(outcome: Outcome) -> Text
=
  when outcome
    is Admitted -> "admitted"
    is Refused -> "refused at once"
    is Freed -> "slot freed"
    is Stray -> "no call in flight"

--- Handles the events in order, each pool owned by this loop, and gives one letter per event.
pub serve(events: List[Event]) -> Text
  uses @backend: Backend[begin]
=
  var payments: Pool = empty(payment_slots)
  var catalog: Pool = empty(catalog_slots)
  var letters = ""
  for event in events
    const outcome = step(event, edit payments, edit catalog)
    letters = "{letters}{letter(outcome)}"
  letters

--- A rush hour: the payment service stops answering, while the catalog keeps up.
pub rush() -> List[Event] = [Arrive(request: "order-1", target: Payments),
  Arrive(request: "lamp", target: Catalog), Arrive(request: "order-2", target: Payments),
  Finish(target: Catalog), Arrive(request: "order-3", target: Payments),
  Arrive(request: "desk", target: Catalog), Arrive(request: "order-4", target: Payments),
  Arrive(request: "chair", target: Catalog), Finish(target: Catalog), Finish(target: Payments),
  Arrive(request: "order-5", target: Payments)
]

--- A stand-in for the services that prints each call it starts.
pub handler printing() for Backend
  uses @console: Console[print]
  op begin(request, target) = @console.print("  calls {name(target)} for {request}")

--- A stand-in for the services that does nothing.
pub handler quiet() for Backend
  op begin(request, target) = unit

--- Handles the rush hour, and prints each event and both pools after it.
pub main() -> Unit
  uses @console: Console[print]
=
  var payments: Pool = empty(payment_slots)
  var catalog: Pool = empty(catalog_slots)
  for event in rush()
    const outcome = step(event, edit payments, edit catalog) with @backend = printing()
    @console.print("{describe(event)}: {said(outcome)}; payments {payments.in_use} of {payments.limit}, catalog {catalog.in_use} of {catalog.limit}")

test "a slow payment service fills its own slots, and the catalog keeps its own"
  given @backend = quiet()
  do serve(rush())
  expect result == "AAAFRARAFFA"

test "requests to a stalled service are refused past its limit, and the other service is served"
  given @backend = quiet()
  do serve([Arrive(request: "order-1", target: Payments),
      Arrive(request: "order-2", target: Payments), Arrive(request: "order-3", target: Payments),
      Arrive(request: "order-4", target: Payments), Arrive(request: "lamp", target: Catalog),
      Arrive(request: "desk", target: Catalog), Arrive(request: "chair", target: Catalog),
      Arrive(request: "rug", target: Catalog)
    ])
  expect result == "AARRAAAA"

test "the catalog has a limit of its own too"
  given @backend = quiet()
  do serve([Arrive(request: "lamp", target: Catalog), Arrive(request: "desk", target: Catalog),
      Arrive(request: "chair", target: Catalog), Arrive(request: "rug", target: Catalog),
      Arrive(request: "shelf", target: Catalog), Arrive(request: "order-1", target: Payments)
    ])
  expect result == "AAAARA"

test "an end with no call in flight frees nothing"
  given @backend = quiet()
  do serve([Finish(target: Payments), Arrive(request: "order-1", target: Payments)])
  expect result == "SA"
```

`una run .` prints:

```text include="program/expected/output.txt"
  calls payments for order-1
order-1 for payments: admitted; payments 1 of 2, catalog 0 of 4
  calls catalog for lamp
lamp for catalog: admitted; payments 1 of 2, catalog 1 of 4
  calls payments for order-2
order-2 for payments: admitted; payments 2 of 2, catalog 1 of 4
catalog answers: slot freed; payments 2 of 2, catalog 0 of 4
order-3 for payments: refused at once; payments 2 of 2, catalog 0 of 4
  calls catalog for desk
desk for catalog: admitted; payments 2 of 2, catalog 1 of 4
order-4 for payments: refused at once; payments 2 of 2, catalog 1 of 4
  calls catalog for chair
chair for catalog: admitted; payments 2 of 2, catalog 2 of 4
catalog answers: slot freed; payments 2 of 2, catalog 1 of 4
payments answers: slot freed; payments 1 of 2, catalog 1 of 4
  calls payments for order-5
order-5 for payments: admitted; payments 2 of 2, catalog 1 of 4
```

Four things to read in it:

- Two payments take the payment service's 2 slots, and its calls do not end. The third and the fourth payment are refused at once, without a call and without a worker. Meanwhile the catalog takes and frees its own slots, and its 4 slots stay its own.
- When one payment call ends, its slot comes back, and the next payment is admitted.
- The pools are declared `var payments: Pool`, not left to inference. The verifier forgets what a loop did to a variable, but not the refinement of its declared type, so each pass of the loop starts from a pool within its limit.
- The events come from a fixed list, so the run is the same every time. In a real gateway they come from the network: requests from clients, and the ends of calls from the services. The services are a capability whose stand-ins are handlers written in Una; the real services, and how long they take, are assumed.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test gateway "a slow payment service fills its own slots, and the catalog keeps its own" ... ok
test gateway "requests to a stalled service are refused past its limit, and the other service is served" ... ok
test gateway "the catalog has a limit of its own too" ... ok
test gateway "an end with no call in flight frees nothing" ... ok

4 tests: 4 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| A pool never has fewer calls in flight than none, or more than its limit | proven | The refinement of `Pool`, an obligation at each `Slots(...)` in `empty`, `acquire` and `release`. |
| A full pool refuses and is left as it was; a pool with a free slot gives one | proven | The `ensures` of `acquire`. |
| A slot given back is one taken; with no call in flight, nothing is given back | proven | The `ensures` of `release`, and the refinement at its subtraction. |
| A request or an end for one service never changes the other service's pool | proven | The `ensures` of `admit` and of `finish`. |
| A refused request starts no call | by construction | The only call of `@backend.begin` is in the branch where `admit` gave `true`. |
| The two shares add up to the 6 workers | not checked | The constants `payment_slots` and `catalog_slots`; nothing states their sum. |
| A stalled service is refused past its limit while the other is served; the catalog has its own limit; a stray end frees nothing | tested | Four tests, for the events they name. |
| Every call that starts ends with an event, so its slot comes back | assumed | A fact about the services and the network, or about a deadline the gateway would add. |

A pool that hands out slots it does not have is refused. Here `acquire` loses its guard:

```diff include="program..refused/1:src/gateway.una"
--- a/src/gateway.una
+++ b/src/gateway.una
@@ -27,11 +27,8 @@
   ensures not result implies old(pool).in_use == old(pool).limit
   ensures pool.limit == old(pool).limit
 =
-  if pool.in_use < pool.limit
-    pool = Slots(limit: pool.limit, in_use: pool.in_use + 1)
-    true
-  else
-    false
+  pool = Slots(limit: pool.limit, in_use: pool.in_use + 1)
+  true
 
 --- Gives a slot back when a call ends. With no call in flight, there is nothing to give back.
 pub release(edit pool: Pool) -> Bool
```

`una check .` answers with [U5001](/docs/errors/U5001/): from a full pool, the count in use would pass the limit.

```text include="refused/1/expected/rendered.txt"
[U5001] Error: refinement `Slots(limit: pool.limit, in_use: pool.in_use + 1).in_use >= 0 and Slots(limit: pool.limit, in_use: pool.in_use + 1).in_use <= Slots(limit: pool.limit, in_use: pool.in_use + 1).limit` is refuted
    ╭─[ src/gateway.una:30:10 ]
    │
 12 │ pub kind Pool = Slots where it.in_use >= 0 and it.in_use <= it.limit
    │                             ────────────────────┬───────────────────
    │                                                 ╰───────────────────── where clause
    │
 30 │   pool = Slots(limit: pool.limit, in_use: pool.in_use + 1)
    │          ────────────────────────┬────────────────────────
    │                                  ╰────────────────────────── refinement `Slots(limit: pool.limit, in_use: pool.in_use + 1).in_use >= 0 and Slots(limit: pool.limit, in_use: pool.in_use + 1).in_use <= Slots(limit: pool.limit, in_use: pool.in_use + 1).limit` is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `Slots(limit: pool.limit, in_use: pool.in_use + 1).in_use >= 0 and Slots(limit: pool.limit, in_use: pool.in_use + 1).in_use <= Slots(limit: pool.limit, in_use: pool.in_use + 1).limit` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, Slots(limit: pool.limit, in_use: pool.in_use + 1).in_use >= 0 and Slots(limit: pool.limit, in_use: pool.in_use + 1).in_use <= Slots(limit: pool.limit, in_use: pool.in_use + 1).limit) else fail <Variant>`
    │
    │ Note 1: obligation ob-909b28b7c68e (refinement) is refuted: Slots(limit: pool.limit, in_use: pool.in_use + 1).in_use >= 0 and Slots(limit: pool.limit, in_use: pool.in_use + 1).in_use <= Slots(limit: pool.limit, in_use: pool.in_use + 1).limit
    │
    │ Note 2: counterexample: pool = Slots#1, pool (assigned) = Slots#0, pool.in_use = 2, pool.limit = 1
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

A gateway that takes a payment's slot from the catalog's share is refused too. Here one arm of `admit` names the wrong pool, so a stalled payment service would drain the catalog's slots:

```diff include="program..refused/2:src/gateway.una"
--- a/src/gateway.una
+++ b/src/gateway.una
@@ -55,7 +55,7 @@
 =
   when dependency
     is Payments ->
-      const taken = acquire(edit payments)
+      const taken = acquire(edit catalog)
       taken
     is Catalog ->
       const taken = acquire(edit catalog)
```

`una check .` answers with [U5001](/docs/errors/U5001/): a payment request with a free catalog slot changes the catalog's pool.

```text include="refused/2/expected/rendered.txt"
[U5001] Error: postcondition of `admit` is refuted
    ╭─[ src/gateway.una:59:7 ]
    │
 53 │   ensures dependency is Payments implies catalog == old(catalog)
    │           ───────────────────────────┬──────────────────────────
    │                                      ╰──────────────────────────── ensures clause
    │
 59 │       taken
    │       ──┬──
    │         ╰──── postcondition of `admit` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `dependency is Payments implies catalog == old(catalog)` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-46748d9504c0 (postcondition) is refuted: dependency is Payments implies catalog == old(catalog)
    │
    │ Note 2: counterexample: catalog = Slots#0, catalog.in_use = 0, catalog.limit = 1, dependency = Payments, payments = Slots#3, payments.in_use = 0, payments.limit = 1
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

Elsewhere a bulkhead is often a thread pool or a semaphore per dependency, from a resilience library, shared by every request handler, with its size in configuration. The separation between the pools rests on each call site picking the right one, and a test of it usually runs real threads against a slow stub.

In Una the pools are values with typed bounds, owned by one loop, and which pool a request may change is a postcondition. Una's runtime also has bulkheads of its own, below every handler. An `http` grant in `ita.una` can carry `at most 8 at once`, so the requests to one host never hold more than 8 slots, whatever the program does; and `tasks at most 100 at once` bounds the tasks one statement runs ([Concurrency](/learn/concurrency/)). Those bounds are enforced by the runtime, not proven, and a request over a grant's limit waits in a queue rather than being refused at once. The [rate limiter](/patterns/distributed/rate-limiter/) has the same form as this page for a different bound: calls per second, not calls at once.

## Limits

- One loop owns the pools, so it sees every request and every end in order. Tasks that call the services side by side cannot share a pool; each would get its own, or a loop that serves them owns them.
- A call that never ends never gives its slot back. The bulkhead keeps the damage to one share, but a real gateway also puts a deadline on each call, with `within`, as the [timeout](/patterns/distributed/timeout/) does, and a [circuit breaker](/patterns/distributed/circuit-breaker/) stops calling a service that keeps failing.
- A refused request is answered at once and dropped here. A gateway that keeps it waiting for a slot needs a bounded queue, which is the [backpressure](/patterns/distributed/backpressure/) problem.
- `admit` and `finish` name two pools. A gateway with more services passes more pools, or a map of them, and the separation would then be stated per key.
- The verifier proves the bounds and the separation. It does not prove that 2 and 4 are the right shares, or that they add up to the workers there are: that is measurement and configuration.
