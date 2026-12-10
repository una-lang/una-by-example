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
  accTitle: The shell starts the Una executable with no arguments, then runs client.py with the base URL; client.py posts the two figures of a fund and gets a verdict or a refusal; the shell stops the executable
  participant S as shell or check
  participant U as covenant_check
  participant P as client.py
  S->>U: start, with no arguments
  U-->>S: serving on 127.0.0.1:8090
  S->>P: run with http://127.0.0.1:8090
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
```

`assess` answers a `Verdict`. Its two `ensures` say that the verdict is the rule, in both directions: the solver proves them for every pair of figures that meets the two `requires`.

```una include="program/src/covenant.una#assess"
```

The shortfall and the headroom carry contracts of their own: the shortfall is the fewest cents that meet the floor, and the headroom the most the tranche can fall and still meet it. Both use integer cross-multiplication only, `subordinated * 10000 >= 1800 * net_assets`, with no division of the figures and no floating point.

The component is a `serve` package. The manifest grants one loopback address, at most 16 requests at once, a body of at most 4 KiB and an answer within 5 seconds, and names the module whose `handle` answers each request:

```una include="program/ita.una"
```

What makes the form Una's own is that the boundary is checked, not documented. Everything that comes from the host is `internal`, so the figures stay labeled from the request to the reply, and nothing on the way may reveal them by failing ([information flow](/learn/information-flow/)). The checks in `decide` are what the solver uses to prove that every call of `assess` meets its `requires` ([contracts](/learn/contracts/)). The executable has no authority but the one grant: `una report .` lists `HttpServer` as its only host capability ([authority](/learn/authority/)).

## The program

The rule, its contracts and its tests:

```una title="program/src/covenant.una" verified="check, test" include="program/src/covenant.una"
```

The HTTP and JSON boundary: `handle`, the input checks, and their tests:

```una title="program/src/api.una" verified="check, test" include="program/src/api.una"
```

The Python client, 46 lines with the standard library only. It takes the base URL as its only argument and sends six funds; it does not start, wait for or stop any process. A connection that fails, such as one to an executable that is not running, ends the run on the first fund with `the call failed:` and the reason, and exit code 1:

```python include="program/client.py"
```

To run it by hand, `una build .`, then start `target/una/covenant_check` in one terminal and wait for its `serving on` line. In a second terminal, `python3 -I client.py http://127.0.0.1:8090` prints:

```text include="program/expected/client.txt"
```

Three things to read in it:

- The first fund has net assets of 96,000,000.00 and a tranche of 16,000,000.00, which is 16.67%. It is refused with a shortfall of 1,280,000.00, as 128000000 cents, and the next two lines are the floor exactly and one cent below it.
- A refusal of the figures is not a verdict. Zero net assets, a tranche larger than the fund and a fraction of a cent never reach `assess`: the boundary answers 400 with the reason, and the client raises `Refused`.
- The client handles each reply it may get, and treats any other, a 5xx or a lost connection, as a failed call. No run on this page produced one.

`una test .` prints:

```text include="program/expected/commands/test.txt"
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| `assess` returns `MeetsFloor` exactly when `subordinated * 10000 >= 1800 * net_assets`, and `BelowFloor` otherwise | proven | The two `ensures` of `assess`, for every input that meets its `requires`. |
| The shortfall is positive, meets the floor, and one cent less does not | proven | The three `ensures` of `shortfall`. |
| The headroom keeps the floor, and one cent more does not | proven | The two `ensures` of `headroom`. |
| `required_cents` is the ceiling of 18% of the net assets, exactly | proven | The two `ensures` of `required_cents`. |
| No `I64` operation overflows | proven | The 9 `overflow` obligations, from the bound of `Cents`: 900000000000000 cents, 9 trillion currency units. |
| Every call of `assess` from the boundary meets its `requires`, and each narrowing of a JSON integer to `I64` and to `Cents` is in range | proven | The checks in `decide`, which the solver uses. |
| The figures and the reply are `internal` from end to end, and nothing is declassified | proven | A rule of the checker. The report lists no `trusted` module, no `checked` escape and no policy. |
| The payload of each verdict is the result of `headroom` or `shortfall` | by construction | The three lines of `assess`. An `ensures` cannot state a property of a variant's payload in 0.5.5, so this link is not an obligation. |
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
```

`una check .` answers with [U5001](/docs/errors/U5001/), three times, each with a counterexample:

```text include="refused/1/expected/rendered.txt"
```

A bug is caught by the contract it breaks, for every input. Here `shortfall` asks for one cent too many:

```diff include="program..refused/2:src/covenant.una"
```

`una check .` answers with [U5001](/docs/errors/U5001/) and a counterexample that no test of the suite contains:

```text include="refused/2/expected/rendered.txt"
```

The same bug under a contract without its last line, the one that says one cent less does not meet the floor, checks clean: a weaker claim that is still true still proves. Then only the tests catch it, on the inputs they try. A contract is worth what it states.

A refusal that fails, as a caller in another language might expect, is refused. Here `require_floor` fails with the shortfall instead of returning it:

```diff include="program..refused/3:src/covenant.una"
```

`una check .` answers with [U4002](/docs/errors/U4002/): the failure would reveal `internal` figures by whether it happens.

```text include="refused/3/expected/rendered.txt"
```

A floor given as an input is refused in the contract and in the code. With the floor in the contract, the product of two variables is outside the refinement language:

```diff include="program..refused/4:src/covenant.una"
```

`una check .` answers with [U2014](/docs/errors/U2014/):

```text include="refused/4/expected/rendered.txt"
```

Without the contract, the same product cannot be proven not to overflow:

```diff include="program..refused/5:src/covenant.una"
```

`una check .` answers with [U5002](/docs/errors/U5002/):

```text include="refused/5/expected/rendered.txt"
```

## What it replaces elsewhere

The usual way to give a system a check it can trust is to write it in the system's own language, with a review and a set of tests, or to call a library through a foreign-function interface. The tests cover the inputs they name. A library loaded into the process shares its memory and its authority, and a comment states what it promises.

Here the check is a separate process with one grant, and its promises are `ensures` that the solver proves for every input. The price is a process boundary: a request costs a round trip over a loopback socket, something other than the client must start and stop the executable, and the figures cross as JSON, which the boundary checks again before the rule sees them. The client stays ordinary code, and what it does with a verdict is not proven.

## Limits

- The floor is fixed in the contract at 1800 basis points. In 0.5.5 the product of two variables is outside the refinement language ([U2014](/docs/errors/U2014/)), and its overflow cannot be proven in code ([U5002](/docs/errors/U5002/)). A different floor is a different covenant: edit the literal 1800 in `src/covenant.una`, in the contracts and in the code, and the solver proves every clause again. A test of a floor of 0 or of 10000 has no equivalent here.
- A refusal of outside input is a returned verdict, not a failure. Every figure from the host is `internal`, and a failure may not depend on `internal` data ([U4002](/docs/errors/U4002/)). `BelowFloor` still carries the shortfall in cents, and the boundary maps it to status 422, so a refusal is typed and never silent.
- Nothing about the Python side is proven: the figures it sends, what it does with the verdict, and whether it checks the status at all.
- A weaker contract that is still true still proves. The guarantee is what the `ensures` state, and a reader has to read them.
- Each request pays for a process boundary. For one decision per filing that is nothing; for a hot loop of millions of checks, it is the wrong shape.
