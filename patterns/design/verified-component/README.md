---
pattern: 1
title: Verified component
summary: A system written in another language needs one decision it can trust, such as a covenant check, without trusting the code around it.
editions: ["0.5"]
codes: [U2014, U4002, U5001, U5002]
---

# Verified component

One decision is written in Una, proven against its rule, built into an executable, and called from Python over HTTP and JSON: two processes, no foreign code, and a boundary that says what crosses it.

## The problem

A fund must keep a subordinated tranche of at least 18.00% of its net assets. A system in Python already reads the figures, files the reports and talks to everyone else. The check itself is a few lines, but it is the one place where a wrong answer is a breach: a rounding of a cent the wrong way, an overflow on a large fund, or a refusal that does not say by how much. The team wants that one decision to be right for every input, and wants to keep the rest of the system as it is.

All figures on this page are hypothetical.

## How it works

A verified component is a small program that makes one decision and proves it, run beside the system that needs it. The system sends it the inputs and gets back a verdict; it does not link to it, share memory with it or load it into its own process. Reach for it when one rule carries most of the risk and the rest of the system is large, old or written in another language. When the whole system can be written in Una, no process boundary is needed: call the function.

In this entry the client does not start the executable. Whoever runs the component, a shell or the check of this entry, starts it with no arguments and waits for its `serving on` line. The client takes only the base URL and sends one request per fund. It passes the executable nothing, and has no say in how it is started:

```mermaid
sequenceDiagram
  accTitle: The shell starts the Una executable with no arguments and runs client.py with the base URL, client.py posts the two figures of each fund and gets a verdict or a refusal, and then the shell stops the executable
  participant S as shell or check
  participant U as covenant_check
  participant P as client.py
  S->>U: start, with no arguments
  U-->>S: serving on 127.0.0.1:8090
  S->>P: run with the base URL only
  P->>U: POST /covenant with net_assets_cents and subordinated_cents
  alt the figures break the boundary
    U-->>P: 400 and the reason
  else the tranche is below the floor
    U-->>P: 422 below_floor and the shortfall in cents
  else the tranche meets the floor
    U-->>P: 200 meets_floor and the headroom in cents
  end
  P-->>S: one line per fund, and the exit code
  S->>U: stop
```

## Una's form

The rule is a function with contracts. The figures are integer cents, and the kind `Cents` bounds them, so every product the rule needs stays inside `I64`:

```una include="program/src/covenant.una#Cents..Verdict"
--- An amount in cents. The cap, 9 trillion currency units, keeps every product below in `I64`.
pub kind Cents = I64 in 0..900000000000000

--- What the check decides. Figures from outside the program are `internal`, and a failure may
--- not depend on them (`spec/07 §3` rule 3), so a refusal is a value of this kind.
pub kind Verdict = MeetsFloor(headroom: internal Cents) | BelowFloor(shortfall: internal Cents)
```

`assess` answers a `Verdict`. Its two `ensures` say that the verdict is the rule, in both directions: the solver proves them for every pair of figures that meets the two `requires`.

```una include="program/src/covenant.una#assess"
--- Accepts a fund whose subordinated tranche meets the floor, with its headroom, and refuses
--- any other with its shortfall.
pub assess(net_assets: internal Cents, subordinated: internal Cents) -> internal Verdict
  requires net_assets > 0
  requires subordinated <= net_assets
  ensures subordinated * 10000 >= 1800 * net_assets implies result is MeetsFloor
  ensures subordinated * 10000 < 1800 * net_assets implies result is BelowFloor
  derived from COVENANT_1
=
  if subordinated * 10000 >= 1800 * net_assets
    MeetsFloor(headroom: headroom(net_assets, subordinated))
  else
    BelowFloor(shortfall: shortfall(net_assets, subordinated))
```

The shortfall and the headroom carry contracts of their own: the shortfall is the fewest cents that meet the floor, and the headroom the most the tranche can fall and still meet it. Both use integer cross-multiplication only, `subordinated * 10000 >= 1800 * net_assets`, with no division of the figures and no floating point.

The component is a `serve` package. The manifest grants one loopback address, at most 16 requests at once, a body of at most 4 KiB and an answer within 5 seconds, and names the module whose `handle` answers each request:

```una include="program/ita.una"
ita covenant_check
  version 0.1.0
  edition 0.5

run
  grants
    serve "http://127.0.0.1:8090"
      at most 16 at once
      body at most 4 KiB
      answer within 5 seconds

serve
  module api
```

What makes the form Una's own is that the boundary is checked, not documented. Everything that comes from the host is `internal`, so the figures stay labeled from the request to the reply, and nothing on the way may reveal them by failing ([information flow](/learn/information-flow/)). The checks in `decide` are what the solver uses to prove that every call of `assess` meets its `requires` ([contracts](/learn/contracts/)). The executable has no authority but the one grant: `una report .` lists `HttpServer` as its only host capability ([authority](/learn/authority/)).

## The program

The rule, its contracts and its tests:

```una title="program/src/covenant.una" verified="check, test" include="program/src/covenant.una"
module covenant

requirement COVENANT_1
  text "The subordinated tranche is at least 18.00% of the fund's net assets"
  source policy "Hypothetical fund regulation, subordination clause"
  owner risk
  status active

--- An amount in cents. The cap, 9 trillion currency units, keeps every product below in `I64`.
pub kind Cents = I64 in 0..900000000000000

--- What the check decides. Figures from outside the program are `internal`, and a failure may
--- not depend on them (`spec/07 §3` rule 3), so a refusal is a value of this kind.
pub kind Verdict = MeetsFloor(headroom: internal Cents) | BelowFloor(shortfall: internal Cents)

--- The least subordinated amount that meets the floor of 1800 basis points: the ceiling of
--- 18% of `net_assets`, in integer arithmetic.
required_cents(net_assets: internal Cents) -> internal Cents
  ensures result * 10000 >= 1800 * net_assets
  ensures (result - 1) * 10000 < 1800 * net_assets
  derived from COVENANT_1
=
  (1800 * net_assets + 9999) / 10000

--- The most a tranche that meets the floor can fall and still meet it.
pub headroom(net_assets: internal Cents, subordinated: internal Cents) -> internal Cents
  requires subordinated * 10000 >= 1800 * net_assets
  ensures (subordinated - result) * 10000 >= 1800 * net_assets
  ensures (subordinated - result - 1) * 10000 < 1800 * net_assets
  derived from COVENANT_1
=
  subordinated - required_cents(net_assets)

--- The fewest cents that, added to a tranche below the floor, meet it.
pub shortfall(net_assets: internal Cents, subordinated: internal Cents) -> internal Cents
  requires subordinated * 10000 < 1800 * net_assets
  ensures result > 0
  ensures (subordinated + result) * 10000 >= 1800 * net_assets
  ensures (subordinated + result - 1) * 10000 < 1800 * net_assets
  derived from COVENANT_1
=
  required_cents(net_assets) - subordinated

--- Accepts a fund whose subordinated tranche meets the floor, with its headroom, and refuses
--- any other with its shortfall.
pub assess(net_assets: internal Cents, subordinated: internal Cents) -> internal Verdict
  requires net_assets > 0
  requires subordinated <= net_assets
  ensures subordinated * 10000 >= 1800 * net_assets implies result is MeetsFloor
  ensures subordinated * 10000 < 1800 * net_assets implies result is BelowFloor
  derived from COVENANT_1
=
  if subordinated * 10000 >= 1800 * net_assets
    MeetsFloor(headroom: headroom(net_assets, subordinated))
  else
    BelowFloor(shortfall: shortfall(net_assets, subordinated))

test "a tranche of 16.67% is refused"
  do assess(9600000000, subordinated: 1600000000)
  expect result == BelowFloor(shortfall: 128000000)

test "a tranche exactly at the floor is accepted with no headroom"
  do assess(9600000000, subordinated: 1728000000)
  expect result == MeetsFloor(headroom: 0)

test "one cent below the floor is short by one cent"
  do assess(9600000000, subordinated: 1727999999)
  expect result == BelowFloor(shortfall: 1)

test "one cent above the floor has one cent of headroom"
  do assess(9600000000, subordinated: 1728000001)
  expect result == MeetsFloor(headroom: 1)

test "a floor that falls inside a cent rounds up"
  do assess(1000001, subordinated: 180001)
  expect result == MeetsFloor(headroom: 0)

test "a cent below a rounded floor is short by one cent"
  do assess(1000001, subordinated: 180000)
  expect result == BelowFloor(shortfall: 1)

test "no subordinated tranche is short by the whole floor"
  do assess(9600000000, subordinated: 0)
  expect result == BelowFloor(shortfall: 1728000000)

test "a fund that is all subordinated is accepted"
  do assess(9600000000, subordinated: 9600000000)
  expect result == MeetsFloor(headroom: 7872000000)

test "the smallest fund needs one cent"
  do assess(1, subordinated: 0)
  expect result == BelowFloor(shortfall: 1)

test "the smallest fund with one cent is accepted"
  do assess(1, subordinated: 1)
  expect result == MeetsFloor(headroom: 0)

test "the largest fund is computed without overflow"
  do assess(900000000000000, subordinated: 900000000000000)
  expect result == MeetsFloor(headroom: 738000000000000)
```

The HTTP and JSON boundary: `handle`, the input checks, and their tests:

```una title="program/src/api.una" verified="check, test" include="program/src/api.una"
module api

import covenant (Verdict, assess)
import std.host (Header, Method, Reply, Request, Status)
import std.testing (test_request)

--- `POST /covenant` with `{"net_assets_cents": n, "subordinated_cents": s}` checks one fund.
pub handle(request: internal Request) -> internal Reply
=
  if request.method is Post and request.segments == ["covenant"]
    read_figures(request.body)
  else
    answer(status: 404, body: "\{\"error\": \"not_found\"\}")

--- Reads the two figures of `body`, or says which is missing.
read_figures(body: internal Text) -> internal Reply
=
  const parsed = attempt body.parse_json()
  when parsed
    is Err(failure) -> refused(reason: "the body is not JSON")
    is Ok(json) ->
      when json
        is Object(fields) ->
          const net = whole(fields.get(key: "net_assets_cents"))
          const subordinated = whole(fields.get(key: "subordinated_cents"))
          when net
            is None -> refused(reason: "net_assets_cents is not an integer")
            is Some(n) ->
              when subordinated
                is None -> refused(reason: "subordinated_cents is not an integer")
                is Some(s) -> decide(n, subordinated: s)
        else -> refused(reason: "the body is not a JSON object")

--- The integer that a JSON field holds, if it holds one.
whole(field: internal Option[Json]) -> internal Option[internal Int]
=
  when field
    is Some(value) ->
      when value
        is Number(count) -> Some(count)
        else -> None
    is None -> None

--- Checks the preconditions of `assess` at the boundary, then runs it.
decide(net: internal Int, subordinated: internal Int) -> internal Reply
=
  if net < 1 or net > 900000000000000
    refused(reason: "net_assets_cents is not in 1..900000000000000")
  else if subordinated < 0 or subordinated > net
    refused(reason: "subordinated_cents is not in 0..net_assets_cents")
  else
    const verdict = assess(net.to_i64(), subordinated: subordinated.to_i64())
    when verdict
      is MeetsFloor(headroom) -> answer(status: 200,
        body: "\{\"verdict\": \"meets_floor\", \"headroom_cents\": {headroom}\}"
      )
      is BelowFloor(gap) -> answer(status: 422,
        body: "\{\"verdict\": \"below_floor\", \"shortfall_cents\": {gap}\}"
      )

--- A refusal of input that breaks the boundary's preconditions.
refused(reason: Text) -> internal Reply = answer(status: 400,
  body: "\{\"error\": {reason.quote_json()}\}"
)

--- A JSON reply.
answer(status: Status, body: internal Text) -> internal Reply = Reply(status: status,
  headers: [Header(name: "content-type", value: "application/json")], body: body
)

test "the example fund is refused with its shortfall"
  do handle(test_request(method: Post, target: "/covenant",
      body: "\{\"net_assets_cents\": 9600000000, \"subordinated_cents\": 1600000000\}"
    ))
  expect result.status == 422
  expect result.body == "\{\"verdict\": \"below_floor\", \"shortfall_cents\": 128000000\}"

test "a fund at the floor is accepted"
  do handle(test_request(method: Post, target: "/covenant",
      body: "\{\"net_assets_cents\": 9600000000, \"subordinated_cents\": 1728000000\}"
    ))
  expect result.status == 200
  expect result.body == "\{\"verdict\": \"meets_floor\", \"headroom_cents\": 0\}"

test "zero net assets break the boundary"
  do handle(test_request(method: Post, target: "/covenant",
      body: "\{\"net_assets_cents\": 0, \"subordinated_cents\": 0\}"
    ))
  expect result.status == 400

test "net assets above the cap break the boundary"
  do handle(test_request(method: Post, target: "/covenant",
      body: "\{\"net_assets_cents\": 900000000000001, \"subordinated_cents\": 0\}"
    ))
  expect result.status == 400

test "a tranche larger than the fund breaks the boundary"
  do handle(test_request(method: Post, target: "/covenant",
      body: "\{\"net_assets_cents\": 100, \"subordinated_cents\": 101\}"
    ))
  expect result.status == 400

test "a negative tranche breaks the boundary"
  do handle(test_request(method: Post, target: "/covenant",
      body: "\{\"net_assets_cents\": 100, \"subordinated_cents\": -1\}"
    ))
  expect result.status == 400

test "a figure with a fraction of a cent breaks the boundary"
  do handle(test_request(method: Post, target: "/covenant",
      body: "\{\"net_assets_cents\": 100.5, \"subordinated_cents\": 20\}"
    ))
  expect result.status == 400

test "a missing figure breaks the boundary"
  do handle(test_request(method: Post, target: "/covenant", body: "\{\"net_assets_cents\": 100\}"))
  expect result.status == 400

test "a body that is not JSON breaks the boundary"
  do handle(test_request(method: Post, target: "/covenant", body: "net=100"))
  expect result.status == 400

test "another path is not found"
  do handle(test_request(method: Post, target: "/other", body: ""))
  expect result.status == 404

test "another method is not found"
  do handle(test_request(method: Get, target: "/covenant", body: ""))
  expect result.status == 404
```

The Python client, 50 lines with the standard library only. It takes the base URL as its only argument, uses no proxy whatever the environment says, and sends six funds; it does not start, wait for or stop any process. A connection that fails, such as one to an executable that is not running, ends the run on the first fund with `the call failed:` and the reason, and exit code 1:

```python include="program/client.py"
"""Calls the Una covenant check over HTTP and JSON. Standard library only."""
import http.client, json, sys, urllib.error, urllib.request

# No proxy: the figures go to the component and nowhere else, whatever the environment says.
DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))

class Refused(Exception):
    """The Una side refused the input at its boundary (HTTP 400)."""

def check(base_url, net_assets_cents, subordinated_cents):
    """Returns ("meets_floor", headroom) or ("below_floor", shortfall), all in cents."""
    body = json.dumps({"net_assets_cents": net_assets_cents,
                       "subordinated_cents": subordinated_cents}).encode()
    request = urllib.request.Request(base_url + "/covenant", data=body, method="POST",
                                     headers={"content-type": "application/json"})
    try:
        with DIRECT.open(request, timeout=5) as reply:
            status, answer = reply.status, json.load(reply)
    except urllib.error.HTTPError as error:  # 4xx and 5xx arrive here
        status, raw = error.code, error.read()
        if status not in (400, 422):
            raise RuntimeError(f"the component answered {status} {raw!r}")
        answer = json.loads(raw)
    if status == 400:
        raise Refused(answer["error"])
    if status == 200 and answer["verdict"] == "meets_floor":
        return "meets_floor", answer["headroom_cents"]
    if status == 422 and answer["verdict"] == "below_floor":
        return "below_floor", answer["shortfall_cents"]
    raise RuntimeError(f"unexpected reply {status} {answer!r}")

def main(base_url):
    cases = [(9_600_000_000, 1_600_000_000), (9_600_000_000, 1_728_000_000),
             (9_600_000_000, 1_727_999_999), (0, 0), (100, 101), (100.5, 20)]
    for net, subordinated in cases:
        try:
            verdict, cents = check(base_url, net, subordinated)
            print(f"{net} {subordinated}: {verdict}, {cents} cents")
        except Refused as reason:
            print(f"{net} {subordinated}: refused at the boundary: {reason}")
        except (RuntimeError, OSError, ValueError, KeyError, TypeError,
                http.client.HTTPException) as failure:
            print(f"{net} {subordinated}: the call failed: {failure}")
            return 1
    return 0

if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python3 -I client.py BASE_URL, such as http://127.0.0.1:8090")
    sys.exit(main(sys.argv[1].rstrip("/")))
```

To run it by hand, `una build .`, then start `target/una/covenant_check` in one terminal and wait for its `serving on` line. In a second terminal, `python3 -I client.py http://127.0.0.1:8090` prints:

```text include="program/expected/client.txt"
9600000000 1600000000: below_floor, 128000000 cents
9600000000 1728000000: meets_floor, 0 cents
9600000000 1727999999: below_floor, 1 cents
0 0: refused at the boundary: net_assets_cents is not in 1..900000000000000
100 101: refused at the boundary: subordinated_cents is not in 0..net_assets_cents
100.5 20: refused at the boundary: net_assets_cents is not an integer
```

Three things to read in it:

- The first fund has net assets of 96,000,000.00 and a tranche of 16,000,000.00, which is 16.67%. It is refused with a shortfall of 1,280,000.00, as 128000000 cents, and the next two lines are the floor exactly and one cent below it.
- A refusal of the figures is not a verdict. Zero net assets, a tranche larger than the fund and a fraction of a cent never reach `assess`: the boundary answers 400 with the reason, and the client raises `Refused`.
- The client handles each reply it may get, and treats any other, a 5xx or a lost connection, as a failed call. No run on this page produced one.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test api "the example fund is refused with its shortfall" ... ok
test api "a fund at the floor is accepted" ... ok
test api "zero net assets break the boundary" ... ok
test api "net assets above the cap break the boundary" ... ok
test api "a tranche larger than the fund breaks the boundary" ... ok
test api "a negative tranche breaks the boundary" ... ok
test api "a figure with a fraction of a cent breaks the boundary" ... ok
test api "a missing figure breaks the boundary" ... ok
test api "a body that is not JSON breaks the boundary" ... ok
test api "another path is not found" ... ok
test api "another method is not found" ... ok
test covenant "a tranche of 16.67% is refused" ... ok
test covenant "a tranche exactly at the floor is accepted with no headroom" ... ok
test covenant "one cent below the floor is short by one cent" ... ok
test covenant "one cent above the floor has one cent of headroom" ... ok
test covenant "a floor that falls inside a cent rounds up" ... ok
test covenant "a cent below a rounded floor is short by one cent" ... ok
test covenant "no subordinated tranche is short by the whole floor" ... ok
test covenant "a fund that is all subordinated is accepted" ... ok
test covenant "the smallest fund needs one cent" ... ok
test covenant "the smallest fund with one cent is accepted" ... ok
test covenant "the largest fund is computed without overflow" ... ok

22 tests: 22 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| `assess` returns `MeetsFloor` exactly when `subordinated * 10000 >= 1800 * net_assets`, and `BelowFloor` otherwise | proven | The two `ensures` of `assess`, for every input that meets its `requires`. |
| The shortfall is positive, meets the floor, and one cent less does not | proven | The three `ensures` of `shortfall`. |
| The headroom keeps the floor, and one cent more does not | proven | The two `ensures` of `headroom`. |
| `required_cents` is the ceiling of 18% of the net assets, exactly | proven | The two `ensures` of `required_cents`. |
| No `I64` operation overflows | proven | The 9 `overflow` obligations: 7 in `covenant`, from the bound of `Cents` (900000000000000 cents, 9 trillion currency units), and the 2 `to_i64()` narrowings in `api`, from the checks in `decide`. |
| Every call of `assess` from the boundary meets its `requires`, and each narrowing of a JSON integer to `I64` and to `Cents` is in range | proven | The checks in `decide`, which the solver uses. |
| The figures and the reply are `internal` from end to end, and nothing is declassified | proven | A rule of the checker. The report lists no `trusted` module and no `checked` escape. |
| The payload of each verdict is the result of `headroom` or `shortfall` | by construction | The three lines of `assess`. In edition `0.5` an `ensures` cannot state a property of a variant's payload, so this link is not an obligation. |
| The rule on the example fund, at the floor, one cent either side of it, a floor inside a cent, zero tranche, a fund all subordinated, the smallest and the largest fund; and at the boundary, two funds it decides, seven inputs it refuses and two requests it does not serve | tested | 22 tests, in the interpreter, for the inputs they name. |
| The executable answers the client over a real socket | tested | The run of `client.py` above, for six inputs. |
| The figures are correct, and 18.00% is the right floor | assumed | Una checks the code against the rule, not the rule against the world. |
| The Python side and the JSON it writes | assumed | `client.py` is ordinary Python, and none of it is verified. |
| The process boundary: the TCP connection, who starts the executable, and with which arguments | assumed | No proof on this page covers how the executable is started. The launcher, a shell or the entry's check, starts it with no arguments and waits for `serving on 127.0.0.1:8090 (granted by the package)` on stderr; the client takes only the URL. A launcher that passes a `--grant` flag widens the component's authority, and the `serving on` line shows it. |
| The host's HTTP server, the native runtime and the solver | assumed | The report lists them as the trusted base. Timing and resource use are outside the model. |
| The executable is the program that was checked | assumed | `una build` compiles the checked package; that is part of the toolchain's trusted base, not of this proof. |

`una check --tier 1 .` discharges 95 obligations: 95 proven, 0 refuted, 0 unknown.

A contract that callers rely on cannot be weakened without them noticing. Here `required_cents` loses its second `ensures`. The code is unchanged and still correct, but `headroom`, `shortfall` and the bound of `Cents` can no longer be proven from what is left:

```diff include="program..refused/1:src/covenant.una"
--- a/src/covenant.una
+++ b/src/covenant.una
@@ -17,7 +17,6 @@
 --- 18% of `net_assets`, in integer arithmetic.
 required_cents(net_assets: internal Cents) -> internal Cents
   ensures result * 10000 >= 1800 * net_assets
-  ensures (result - 1) * 10000 < 1800 * net_assets
   derived from COVENANT_1
 =
   (1800 * net_assets + 9999) / 10000
```

`una check .` answers with [U5001](/docs/errors/U5001/), three times, each with a counterexample:

```text include="refused/1/expected/rendered.txt"
[U5001] Error: refinement `result in 0..900000000000000` is refuted
    ╭─[ src/covenant.una:31:3 ]
    │
 10 │ pub kind Cents = I64 in 0..900000000000000
    │                         ─────────┬────────
    │                                  ╰────────── range
    │
 31 │   subordinated - required_cents(net_assets)
    │   ────────────────────┬────────────────────
    │                       ╰────────────────────── refinement `result in 0..900000000000000` is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `result in 0..900000000000000` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, result in 0..900000000000000) else fail <Variant>`
    │
    │ Note 1: obligation ob-3e43eb8d87bd (refinement) is refuted: result in 0..900000000000000
    │
    │ Note 2: counterexample: net_assets = 0, result = -1, subordinated = 0
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
[U5001] Error: postcondition of `headroom` is refuted
    ╭─[ src/covenant.una:31:3 ]
    │
 28 │   ensures (subordinated - result - 1) * 10000 < 1800 * net_assets
    │           ───────────────────────────┬───────────────────────────
    │                                      ╰───────────────────────────── ensures clause
    │
 31 │   subordinated - required_cents(net_assets)
    │   ────────────────────┬────────────────────
    │                       ╰────────────────────── postcondition of `headroom` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `(subordinated - result - 1) * 10000 < 1800 * net_assets` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-759ff973c939 (postcondition) is refuted: (subordinated - result - 1) * 10000 < 1800 * net_assets
    │
    │ Note 2: counterexample: net_assets = 0, result = 0, subordinated = 1
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
[U5001] Error: postcondition of `shortfall` is refuted
    ╭─[ src/covenant.una:41:3 ]
    │
 38 │   ensures (subordinated + result - 1) * 10000 < 1800 * net_assets
    │           ───────────────────────────┬───────────────────────────
    │                                      ╰───────────────────────────── ensures clause
    │
 41 │   required_cents(net_assets) - subordinated
    │   ────────────────────┬────────────────────
    │                       ╰────────────────────── postcondition of `shortfall` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `(subordinated + result - 1) * 10000 < 1800 * net_assets` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-81c67caae060 (postcondition) is refuted: (subordinated + result - 1) * 10000 < 1800 * net_assets
    │
    │ Note 2: counterexample: net_assets = 39, result = 2, subordinated = 7
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

A bug is caught by the contract it breaks, for every input the function accepts. Here `shortfall` asks for one cent too many:

```diff include="program..refused/2:src/covenant.una"
--- a/src/covenant.una
+++ b/src/covenant.una
@@ -39,7 +39,7 @@
   ensures (subordinated + result - 1) * 10000 < 1800 * net_assets
   derived from COVENANT_1
 =
-  required_cents(net_assets) - subordinated
+  required_cents(net_assets) - subordinated + 1
 
 --- Accepts a fund whose subordinated tranche meets the floor, with its headroom, and refuses
 --- any other with its shortfall.
```

`una check .` answers with [U5001](/docs/errors/U5001/) and a counterexample that no test of the suite contains:

```text include="refused/2/expected/rendered.txt"
[U5001] Error: postcondition of `shortfall` is refuted
    ╭─[ src/covenant.una:42:3 ]
    │
 39 │   ensures (subordinated + result - 1) * 10000 < 1800 * net_assets
    │           ───────────────────────────┬───────────────────────────
    │                                      ╰───────────────────────────── ensures clause
    │
 42 │   required_cents(net_assets) - subordinated + 1
    │   ──────────────────────┬──────────────────────
    │                         ╰──────────────────────── postcondition of `shortfall` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `(subordinated + result - 1) * 10000 < 1800 * net_assets` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-81c67caae060 (postcondition) is refuted: (subordinated + result - 1) * 10000 < 1800 * net_assets
    │
    │ Note 2: counterexample: net_assets = 39, result = 2, subordinated = 7
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

The same bug under a contract without its last line, the one that says one cent less does not meet the floor, checks clean: a weaker claim that is still true still proves. Then only the tests catch it, on the inputs they try. A contract is worth what it states.

A refusal that fails, as a caller in another language might expect, is refused. Here `require_floor` fails with the shortfall instead of returning it:

```diff include="program..refused/3:src/covenant.una"
--- a/src/covenant.una
+++ b/src/covenant.una
@@ -55,6 +55,21 @@
   else
     BelowFloor(shortfall: shortfall(net_assets, subordinated))
 
+--- What a caller in another language may expect: a refusal as a failure, not as a value.
+pub kind Breach = | Short(shortfall: internal Cents)
+
+--- Answers the headroom of a fund that meets the floor, and fails with the shortfall of any other.
+pub require_floor(net_assets: internal Cents, subordinated: internal Cents) -> internal Cents
+  requires net_assets > 0
+  requires subordinated <= net_assets
+  fails Breach
+  derived from COVENANT_1
+=
+  if subordinated * 10000 >= 1800 * net_assets
+    headroom(net_assets, subordinated)
+  else
+    fail Short(shortfall: shortfall(net_assets, subordinated))
+
 test "a tranche of 16.67% is refused"
   do assess(9600000000, subordinated: 1600000000)
   expect result == BelowFloor(shortfall: 128000000)
```

`una check .` answers with [U4002](/docs/errors/U4002/): the failure would reveal `internal` figures by whether it happens.

```text include="refused/3/expected/rendered.txt"
[U4002] Error: this `fail` depends on `internal` data, so its failure would reveal it; return a labeled value instead of failing
    ╭─[ src/covenant.una:71:5 ]
    │
 68 │   if subordinated * 10000 >= 1800 * net_assets
    │      ────────────────────┬────────────────────
    │                          ╰────────────────────── the labeled condition
    │
 71 │     fail Short(shortfall: shortfall(net_assets, subordinated))
    │     ─────────────────────────────┬────────────────────────────
    │                                  ╰────────────────────────────── this `fail` depends on `internal` data, so its failure would reveal it; return a labeled value instead of failing
    │
    │ Note: run `una explain U4002` for an explanation
────╯
```

A floor given as an input is refused in the contract and in the code. With the floor in the contract, the product of two variables is outside the refinement language:

```diff include="program..refused/4:src/covenant.una"
--- a/src/covenant.una
+++ b/src/covenant.una
@@ -55,6 +55,18 @@
   else
     BelowFloor(shortfall: shortfall(net_assets, subordinated))
 
+--- A floor of the covenant, in basis points.
+pub kind BasisPoints = I64 in 0..10000
+
+--- The rule with the floor as an input instead of a term of the covenant.
+pub meets(net_assets: internal Cents, subordinated: internal Cents,
+  floor_bps: BasisPoints
+) -> internal Bool
+  ensures result == (subordinated * 10000 >= floor_bps * net_assets)
+  derived from COVENANT_1
+=
+  subordinated * 10000 >= floor_bps * net_assets
+
 test "a tranche of 16.67% is refused"
   do assess(9600000000, subordinated: 1600000000)
   expect result == BelowFloor(shortfall: 128000000)
```

`una check .` answers with [U2014](/docs/errors/U2014/):

```text include="refused/4/expected/rendered.txt"
[U2014] Error: `*` of two operands that are not literals is outside the refinement language
    ╭─[ src/covenant.una:65:46 ]
    │
 65 │   ensures result == (subordinated * 10000 >= floor_bps * net_assets)
    │                                              ───────────┬──────────
    │                                                         ╰──────────── `*` of two operands that are not literals is outside the refinement language
    │
    │ Note: run `una explain U2014` for an explanation
────╯
```

Without the contract, the same product cannot be proven not to overflow:

```diff include="program..refused/5:src/covenant.una"
--- a/src/covenant.una
+++ b/src/covenant.una
@@ -55,6 +55,17 @@
   else
     BelowFloor(shortfall: shortfall(net_assets, subordinated))
 
+--- A floor of the covenant, in basis points.
+pub kind BasisPoints = I64 in 0..10000
+
+--- The rule with the floor as an input instead of a term of the covenant.
+pub meets(net_assets: internal Cents, subordinated: internal Cents,
+  floor_bps: BasisPoints
+) -> internal Bool
+  derived from COVENANT_1
+=
+  subordinated * 10000 >= floor_bps * net_assets
+
 test "a tranche of 16.67% is refused"
   do assess(9600000000, subordinated: 1600000000)
   expect result == BelowFloor(shortfall: 128000000)
```

`una check .` answers with [U5002](/docs/errors/U5002/):

```text include="refused/5/expected/rendered.txt"
[U5002] Error: overflow obligation `floor_bps * net_assets in -9223372036854775808..9223372036854775807` could not be proven (the refutation depends on a product, quotient or remainder of two values, which the encoding of `spec/12 §2` leaves uninterpreted)
    ╭─[ src/covenant.una:67:27 ]
    │
 67 │   subordinated * 10000 >= floor_bps * net_assets
    │                           ───────────┬──────────
    │                                      ╰──────────── overflow obligation `floor_bps * net_assets in -9223372036854775808..9223372036854775807` could not be proven (the refutation depends on a product, quotient or remainder of two values, which the encoding of `spec/12 §2` leaves uninterpreted)
    │
    │ Help 1: repair 1: guard the operation with `if floor_bps.to_int() * net_assets.to_int() in -9223372036854775808..9223372036854775807`
    │
    │ Help 2: repair 2: give the values a wider type, converting them explicitly
    │
    │ Help 3: repair 3: if wrapping or saturating is meant, use `wrapping_add`, `saturating_add` or their siblings
    │
    │ Note 1: obligation ob-720c8d52cae7 (overflow) is unknown: floor_bps * net_assets in -9223372036854775808..9223372036854775807
    │
    │ Note 2: run `una explain U5002` for an explanation
────╯
```

## What it replaces elsewhere

The usual way to give a system a check it can trust is to write it in the system's own language, with a review and a set of tests, or to call a library through a foreign-function interface. The tests cover the inputs they name. A library loaded into the process shares its memory and its authority, and a comment states what it promises.

Here the check is a separate process with one grant, and its promises are `ensures` that the solver proves for every input that meets the `requires`. The price is a process boundary: a request costs a round trip over a loopback socket, something other than the client must start and stop the executable, and the figures cross as JSON, which the boundary checks again before the rule sees them. The client stays ordinary code, and what it does with a verdict is not proven.

## Limits

- The floor is fixed in the contract at 1800 basis points. In 0.6.1 the product of two variables is outside the refinement language ([U2014](/docs/errors/U2014/)), and its overflow cannot be proven in code ([U5002](/docs/errors/U5002/)). A different floor is a different covenant: edit the literal 1800 in `src/covenant.una`, in the contracts and in the code, and the solver proves every clause again.
- A refusal of outside input is a returned verdict, not a failure. Every figure from the host is `internal`, and a failure may not depend on `internal` data ([U4002](/docs/errors/U4002/)). `BelowFloor` still carries the shortfall in cents, and the boundary maps it to status 422, so a refusal is typed and never silent.
- Nothing about the Python side is proven: the figures it sends, what it does with the verdict, and whether it checks the status at all.
- A weaker contract that is still true still proves. The guarantee is what the `ensures` state, and a reader has to read them.
- Correctness is partial: an `ensures` holds whenever the function returns. That it returns is not proven, and `una report .` lists termination as out of model.
- Each request pays for a process boundary. For one decision per filing that is nothing; for a hot loop of millions of checks, it is the wrong shape.
