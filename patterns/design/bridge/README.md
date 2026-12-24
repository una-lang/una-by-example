---
pattern: 1
title: Bridge
summary: Two things vary independently, such as what is reported and where it is sent, and every pair of them should not need code of its own.
editions: ["0.5"]
codes: [U3002]
---

# Bridge

What is reported is plain functions, and where it goes is the handlers of one capability. Either side grows without touching the other.

## The problem

A service reports metrics: the percentiles of its latency, and how many requests it served and how many failed. Today they go to a StatsD agent; another team reads them from Prometheus; tomorrow there will be a third backend, and more kinds of report. Writing each report once per backend makes the code grow as reports times backends. Each report should be written once, against what every backend can do, and each backend once, without knowing the reports.

## How it works

A bridge splits something that varies in two ways into two sides, and lets one side use the other only through a small interface. Each side then grows on its own: a new item on one side works with every item on the other, and the code grows as the sum of the two sides, not their product. Reach for it when two things change independently, such as what is reported and where it is sent. When only one side varies, it is [Strategy](/patterns/design/strategy/) or [Dependency injection](/patterns/design/dependency-injection/), and a bridge adds nothing.

The program sends the same two reports to two backends, with one `Sink` handler in force each time:

```mermaid
flowchart LR
    accTitle: main runs report twice, once with the statsd handler and once with the prometheus handler. report calls report_latency, which sends three gauges, and report_errors, which sends two counts, and the handler in force prints each one in its own format
    M["main"] -->|"with @sink = statsd(), then prometheus()"| R["report(checkout, millis, statuses)"]
    R --> L["report_latency: p50, p95, p99"]
    R --> E["report_errors: requests and errors"]
    L -->|"@sink.gauge, 3 times"| S{"Sink handler in force"}
    E -->|"@sink.count, 2 times"| S
    S -->|"statsd()"| SD["checkout.latency.p95:240 with g, checkout.errors:2 with c"]
    S -->|"prometheus()"| P["checkout_latency_p95 240, checkout_errors_total 2"]
```

The textbook form keeps a reference to the implementation object inside the abstraction object; here the reports are plain functions, and the backend is the handler installed by `with` for the duration of the call.

## Una's form

The side that varies by backend is a capability, with the few operations every backend offers:

```una include="program/src/metrics.una#Sink"
--- Where measurements go. Each backend that stores them is one handler of it.
pub capability Sink
  --- A value as it is now, such as a latency.
  op gauge(name: Text, value: Int) -> Unit
  --- A number of events to add to a running total, such as requests served.
  op count(name: Text, events: Nat) -> Unit
```

Each backend is a handler of it, and each report is a function that declares the operations it uses. A report names no backend, and a backend names no report:

```una include="program/src/metrics.una#report_errors"
--- Reports the requests of a system and how many of them failed on the server's side (a status
--- of 500 to 599), as counts.
pub report_errors(system: Text, statuses: List[Int]) -> Unit
  uses @sink: Sink[count]
=
  var failed: Nat = 0
  for status in statuses
    if status / 100 == 5
      failed = failed + 1
  @sink.count("{system}.requests", events: statuses.len)
  @sink.count("{system}.errors", events: failed)
```

This is the form of the [Dependency injection](/patterns/design/dependency-injection/) and [Strategy](/patterns/design/strategy/) pages, applied to two sides at once, and this page stays short. One thing is Una's own: the header of each report lists the operations it may use, so a report that only counts cannot start sending gauges without its header saying so. [Capabilities](/learn/capabilities/) is the chapter behind this page.

## The program

```una title="program/src/metrics.una" verified="check, run, test" include="program/src/metrics.una"
module metrics

--- Where measurements go. Each backend that stores them is one handler of it.
pub capability Sink
  --- A value as it is now, such as a latency.
  op gauge(name: Text, value: Int) -> Unit
  --- A number of events to add to a running total, such as requests served.
  op count(name: Text, events: Nat) -> Unit

--- A percentile: from 1 to 100.
pub kind Percent = Int where it >= 1 and it <= 100

--- The percentiles a latency report gives.
const percentiles: List[Percent] = [50, 95, 99]

--- The value at a percentile of a sorted sample, by the nearest-rank method: the smallest value
--- with at least `percent`% of the sample at or below it. An empty sample has no percentile.
pub nearest_rank(sorted: List[Int], percent: Percent) -> Option[Int]
=
  const rank = (percent * sorted.len + 99) / 100
  sorted.at(index: rank - 1)

--- Reports the latencies of a system: its median, 95th and 99th percentiles, as gauges. An empty
--- sample sends no gauge, since no latency was measured.
pub report_latency(system: Text, millis: List[Int]) -> Unit
  uses @sink: Sink[gauge]
=
  const sorted = millis.sort()
  for percent in percentiles
    when nearest_rank(sorted, percent)
      is Some(value) -> @sink.gauge("{system}.latency.p{percent}", value)
      is None -> unit

--- Reports the requests of a system and how many of them failed on the server's side (a status
--- of 500 to 599), as counts.
pub report_errors(system: Text, statuses: List[Int]) -> Unit
  uses @sink: Sink[count]
=
  var failed: Nat = 0
  for status in statuses
    if status / 100 == 5
      failed = failed + 1
  @sink.count("{system}.requests", events: statuses.len)
  @sink.count("{system}.errors", events: failed)

--- The StatsD line protocol: `name:value|g` for a gauge and `name:value|c` for a count.
handler statsd() for Sink
  uses @console: Console[print]
  op gauge(name, value) = @console.print("{name}:{value}|g")
  op count(name, events) = @console.print("{name}:{events}|c")

--- A name as the Prometheus text format spells it: with underscores where the dots are.
underscored(name: Text) -> Text = name.replace(pattern: ".", by: "_")

--- The Prometheus text format: `name value`, and counters ending in `_total`.
handler prometheus() for Sink
  uses @console: Console[print]
  op gauge(name, value) = @console.print("{underscored(name)} {value}")
  op count(name, events) = @console.print("{underscored(name)}_total {events}")

--- Both reports of one system, to whichever sink is in force.
pub report(system: Text, millis: List[Int], statuses: List[Int]) -> Unit
  uses @sink: Sink[gauge, count]
=
  report_latency(system, millis)
  report_errors(system, statuses)

pub main() -> Unit
  uses @console: Console[print]
=
  const millis = [12, 15, 11, 240, 18, 14, 13, 16, 19, 17, 12, 15, 980, 14, 13, 18, 16, 12, 15, 21]
  const statuses = [200, 200, 404, 200, 503, 200, 200, 500, 200, 201]
  @console.print("-- statsd --")
  report("checkout", millis, statuses) with @sink = statsd()
  @console.print("-- prometheus --")
  report("checkout", millis, statuses) with @sink = prometheus()

--- A sink that keeps nothing: for tests.
handler discard() for Sink
  op gauge(name, value) = unit
  op count(name, events) = unit

test "the median of ten values is the fifth"
  do nearest_rank([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], percent: 50)
  expect result == Some(5)

test "the 95th percentile of ten values is the largest"
  do nearest_rank([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], percent: 95)
  expect result == Some(10)

test "an empty sample has no percentile"
  do nearest_rank([], percent: 99)
  expect result == None

test "an empty latency report sends no gauge"
  given @sink = discard()
  do report_latency("checkout", millis: [])
  expect not performed @sink.gauge

test "a latency report sends gauges and no counts"
  given @sink = discard()
  do report_latency("checkout", millis: [30, 10, 20])
  expect performed @sink.gauge
  expect not performed @sink.count
```

`una run .` sends the same two reports to the two backends:

```text include="program/expected/output.txt"
-- statsd --
checkout.latency.p50:15|g
checkout.latency.p95:240|g
checkout.latency.p99:980|g
checkout.requests:10|c
checkout.errors:2|c
-- prometheus --
checkout_latency_p50 15
checkout_latency_p95 240
checkout_latency_p99 980
checkout_requests_total 10
checkout_errors_total 2
```

Three things to read in it:

- Two reports and two backends take four pieces of code, not four combinations. A third backend is one more handler, and a third report one more function.
- `nearest_rank` computes a percentile by a formula: the value at position ⌈p·n/100⌉ of the sorted sample. Of twenty latencies, the 95th percentile is the 19th, 240 ms, and one slow request of 980 ms is the 99th. An empty sample has no percentile, so `nearest_rank` returns an `Option` and the report sends nothing for it: a latency of 0 ms would be a measurement nobody made.
- `statsd` and `prometheus` print. A real backend would be a Una handler that uses a capability of the host, such as `Http`, to send the lines. A Prometheus push over `Http` can be written this way; una 0.5.7 has no UDP capability, so StatsD over UDP needs a relay that speaks HTTP.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test metrics "the median of ten values is the fifth" ... ok
test metrics "the 95th percentile of ten values is the largest" ... ok
test metrics "an empty sample has no percentile" ... ok
test metrics "an empty latency report sends no gauge" ... ok
test metrics "a latency report sends gauges and no counts" ... ok

5 tests: 5 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| A report uses only the operations its header names | proven | A rule of the checker: a call of an operation the `uses` clause does not permit is refused. |
| A count is never negative, whichever report sends it | proven | The parameter `events` of `count` is a `Nat`, and each call proves it. |
| The latency report sends gauges and no counts | tested | One test, with `performed` and `not performed`. |
| A percentile asked of `nearest_rank` is from 1 to 100 | proven | `percent` is a `Percent`, a refinement of `Int`, and each call proves it. |
| The percentiles are those of the nearest-rank method | tested | Three tests, for the samples they name. |
| An empty sample sends no gauge, rather than a latency of 0 ms | tested | `nearest_rank` returns `None` for it, and one test checks that `report_latency` then performs no `gauge`. |
| The lines are what StatsD and Prometheus accept | assumed | They follow the line formats of the two tools; no tool here reads them. |

A report that counts errors also starts sending a ratio as a gauge:

```diff include="program..refused/1:src/metrics.una"
--- a/src/metrics.una
+++ b/src/metrics.una
@@ -42,6 +42,7 @@
       failed = failed + 1
   @sink.count("{system}.requests", events: statuses.len)
   @sink.count("{system}.errors", events: failed)
+  @sink.gauge("{system}.errors_per_thousand", value: failed * 1000 / max(statuses.len, b: 1))
 
 --- The StatsD line protocol: `name:value|g` for a gauge and `name:value|c` for a count.
 handler statsd() for Sink
```

`una check .` answers with [U3002](/docs/errors/U3002/). Its repair would widen the header of `report_errors`, and it says so:

```text include="refused/1/expected/rendered.txt"
[U3002] Error: `@sink` permits `count`, not `gauge`
    ╭─[ src/metrics.una:45:9 ]
    │
 45 │   @sink.gauge("{system}.errors_per_thousand", value: failed * 1000 / max(statuses.len, b: 1))
    │         ──┬──
    │           ╰──── `@sink` permits `count`, not `gauge`
    │
    │ Help: repair 1 (widens authority: the function then holds this authority, and every caller must hold it too: check that the operation belongs to this function's job): add `gauge` to the `uses` clause of `@sink`; this is an authority change of the public header of `report_errors`, which every caller in every module must then hold; edit src/metrics.una:37:3..37:26 to "uses @sink: Sink[gauge, count]"
    │
    │ Note: run `una explain U3002` for an explanation
────╯
```

## What it replaces elsewhere

In a language with classes, Bridge is two hierarchies: an abstraction class that holds a reference to an implementor interface, with refined abstractions as subclasses, and concrete implementors as classes of the other hierarchy. The reference in the field is the bridge.

In Una there is no field and no reference. The abstraction is any function that declares the capability, and the implementor in force is whichever handler the caller installed. What is gone is the choice made once in a constructor: the backend is chosen at each call, by `with`.

## Limits

- A handler holds no state. A Prometheus exporter keeps the running total of each counter between scrapes; `prometheus` here prints the count of one report as the total, and a real exporter would keep the totals outside the handler.
- The capability holds what every backend can do. An operation that only one backend has, such as a histogram, either goes into the capability for all of them or stays out of the reports.
- Choosing a backend from configuration is a branch with one `with` in each arm, since a handler is not a value.
