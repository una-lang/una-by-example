---
pattern: 1
title: API token confinement
summary: A stock sync sends an access token to a partner's service, and the token must never reach a log or an error message, or decide anything the program does.
editions: ["0.5"]
codes: [U4001, U4003]
---

# API token confinement

An access token labeled secret where it is loaded, and one operation that may take it: the partner's `call`. The token cannot reach a log, an error message or any decision of the program, and the checker proves it by typing, with no release and no trusted code.

## The problem

A shop sends its stock levels to a partner's inventory service every hour. Each request carries an access token, and anyone who holds the token can act as the shop. So the token must go to the partner and nowhere else: not into the operator's log, not into the message that explains a failed sync, and not into anything the program computes, since anything it computes may end up in a log. Logs are kept longer and read by more people than any other output, and a token that reaches one is a token to rotate.

## How it works

The token is confined: it is declared secret where it is loaded, and only one operation accepts it. Everything the program does with the answer, such as the count of items synced, the reason for a refusal and the operator's line, is built from public data only. No code lowers the token's label, so there is no release to review.

```mermaid
flowchart LR
    accTitle: The settings hold the account, which is public, and the token, which is secret Token. sync_stock passes both to the partner's call, which accepts secret Token. The answer, a count or an error, is public. sync_stock builds an outcome from it and the account, line makes the operator's text from the outcome, and main prints it
    S["Settings: token is secret Token"] -->|"token and account"| C["call, accepts secret Token"]
    C -->|"count or ApiError, public"| O["sync_stock: Outcome"]
    S -->|"account"| O
    O --> L["line: public Text"]
    L -->|"print"| M["console"]
```

Reach for this form for any credential a program sends and never reads: an API key, a bearer token, a webhook secret, a database password. When the program must inspect the secret, for example to compare it, it needs a release of its own, as in [small-cell suppression](/patterns/distributed/small-cell-suppression/).

## Una's form

A label says who may see a value ([information flow](/learn/information-flow/)). The package declares the label `Token` in its `ita.una`, and the settings carry it from the moment they are loaded:

```una include="program/src/sync.una#Settings"
--- The settings of one sync, as they are loaded at start. The token is secret from the moment it
--- is read.
pub kind Settings
  account: Text
  token: secret[Token] Text
```

The partner is a capability ([capabilities](/learn/capabilities/)) whose one operation declares, with `accepts secret[Token]`, that its arguments may carry the token:

```una include="program/src/sync.una#Partner"
--- The partner's inventory service, at `partner.example`. The access token may go only to `call`,
--- which sends it in the request's header.
pub capability Partner
  op call(token: secret[Token] Text, path: Text) -> Int
    fails ApiError
    accepts secret[Token]
```

Every other sink in the program keeps its own bound. `Console.print` accepts `public` data only. A field with no label, such as the `reason` of a refusal, is `public`, and so is a function's result unless its type says otherwise. A value computed from the token carries its label, and so does a value chosen under a condition on it. So the token may flow into `call` and into nothing else.

`una report` shows that there is nothing to review on the way: no release, no trusted module, and no obligation for the solver:

```text include="program/expected/commands/report.txt#L6-L7"
proven: 0 semantic obligations; security and authority by typing
obligations: 0 proven, 0 refuted, 0 unknown; 0 cached
```

```text include="program/expected/commands/report.txt#L12-L13"
information:
escapes:
```

```text include="program/expected/commands/report.txt#L23-L24"
tcb:
  trusted modules: 
```

"0 proven" there does not mean that nothing is proven: it means that nothing in this entry needed the solver. Every `proven` row of the table below is a rule of the label checker.

What makes the form Una's own is that keeping a secret out of logs is not a logging convention or a filter on known field names: the label travels with the value through every computation, and every sink states what it accepts.

## The program

```una title="program/src/sync.una" verified="check, run, test" include="program/src/sync.una"
module sync

--- How the partner's service can fail.
pub kind ApiError = Unauthorized | Unavailable

--- The partner's inventory service, at `partner.example`. The access token may go only to `call`,
--- which sends it in the request's header.
pub capability Partner
  op call(token: secret[Token] Text, path: Text) -> Int
    fails ApiError
    accepts secret[Token]

--- The settings of one sync, as they are loaded at start. The token is secret from the moment it
--- is read.
pub kind Settings
  account: Text
  token: secret[Token] Text

--- What one sync did: how many items the partner took, or why it took none.
pub kind Outcome = Synced(count: Int) | Refused(reason: Text)

--- Sends the account's stock to the partner, with the token. A refusal names the account, never
--- the token.
pub sync_stock(settings: Settings) -> Outcome
  uses @partner: Partner[call]
=
  const answer = attempt @partner.call(settings.token, path: "/v2/stock/{settings.account}")
  when answer
    is Ok(count) -> Synced(count: count)
    is Err(problem) ->
      when problem
        is Unauthorized -> Refused(reason: "the partner refused the token for {settings.account}")
        is Unavailable -> Refused(reason: "the partner did not answer")

--- A partner that takes every request, and reports `count` items synced.
handler serving(count: Int) for Partner
  op call(token, path) = count

--- A partner that refuses every token.
handler rejecting() for Partner
  op call(token, path) = fail Unauthorized

--- A partner that does not answer.
handler unavailable() for Partner
  op call(token, path) = fail Unavailable

--- A line for the operator's log.
pub line(o: Outcome) -> Text
=
  when o
    is Synced(count) -> "synced {count} items"
    is Refused(reason) -> "not synced: {reason}"

--- The settings of this run. The account and the token are placeholders, not a real account or a
--- real token.
pub settings() -> Settings = Settings(account: "shop-0001", token: "tok_example_0000")

pub main() -> Unit
  uses @console: Console[print]
=
  const first = sync_stock(settings()) with @partner = serving(412)
  @console.print(line(first))
  const second = sync_stock(settings()) with @partner = rejecting()
  @console.print(line(second))
  const third = sync_stock(settings()) with @partner = unavailable()
  @console.print(line(third))

test "a partner that takes the request syncs the stock"
  given @partner = serving(412)
  do sync_stock(settings())
  expect result == Synced(count: 412)

test "a refused token names the account, not the token"
  given @partner = rejecting()
  do sync_stock(settings())
  expect result == Refused(reason: "the partner refused the token for shop-0001")

test "a partner that does not answer is reported as such"
  given @partner = unavailable()
  do sync_stock(settings())
  expect result == Refused(reason: "the partner did not answer")

test "the operator's line for a refusal"
  do line(Refused(reason: "the partner did not answer"))
  expect result == "not synced: the partner did not answer"
```

`una run .` syncs the stock three times: with a partner that takes the request, one that refuses the token, and one that does not answer:

```text include="program/expected/output.txt"
synced 412 items
not synced: the partner refused the token for shop-0001
not synced: the partner did not answer
```

Points worth reading in it:

- The refusal names the account, which is public, and not the token.
- The handlers stand in for the partner. They ignore the token: a stand-in whose answer depended on the token would be refused (U4001, and U4002 for a failure), because the answer of `call` is `public`. A real partner's answer does depend on the token; that is assumed (Limits).
- The account and the token are placeholders, not a real account or a real token format, and the partner's host is under `example`, which is reserved for examples.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test sync "a partner that takes the request syncs the stock" ... ok
test sync "a refused token names the account, not the token" ... ok
test sync "a partner that does not answer is reported as such" ... ok
test sync "the operator's line for a refusal" ... ok

4 tests: 4 passed, 0 failed
```

## What is proven, tested and assumed

Every `proven` row is a rule of the label checker; this program has no solver obligations, no release and no trusted module.

| Claim | Status | How |
| --- | --- | --- |
| The token cannot reach an error message or any other public field | proven | Typing, the label checker: a field without a label is `public` (U4001, `refused/1`). |
| The token cannot reach a log | proven | Typing, the label checker: `Console.print` accepts `public` data only (U4003, `refused/2`). |
| No result of the program depends on the token | proven | Typing, the label checker: a value chosen under a condition on the token carries its label, and a public result may not (U4001, `refused/3`). |
| The token goes only to `call` | proven | Typing: `call` is the only operation that accepts `secret[Token]`, and no release lowers the label; the report's `information:` section is empty. |
| A sync reports the count, a refusal by account, or an outage | tested | Three tests of `sync_stock`, with the handlers `serving`, `rejecting` and `unavailable`; the run. |
| The operator's line for a refusal | tested | The test of `line`. |
| The token goes in the request's header, not its path | not checked | The checker allows the token in every argument of `call`, `path` included (Limits). |
| The partner keeps the token to itself, and its answer reveals no more than whether the token was accepted | assumed | What the partner does is outside the program. |

Put the token in the reason for a refusal, and the field refuses it:

```diff include="program..refused/1:src/sync.una"
--- a/src/sync.una
+++ b/src/sync.una
@@ -29,7 +29,7 @@
     is Ok(count) -> Synced(count: count)
     is Err(problem) ->
       when problem
-        is Unauthorized -> Refused(reason: "the partner refused the token for {settings.account}")
+        is Unauthorized -> Refused(reason: "the partner refused the token {settings.token}")
         is Unavailable -> Refused(reason: "the partner did not answer")
 
 --- A partner that takes every request, and reports `count` items synced.
```

```text include="refused/1/expected/rendered.txt"
[U4001] Error: field `reason` of `Refused` is `Text`, and this value is `secret[Token] Text`: a flow from `secret[Token]` to `public`
    ╭─[ src/sync.una:32:44 ]
    │
 32 │         is Unauthorized -> Refused(reason: "the partner refused the token {settings.token}")
    │                                            ────────────────────────┬───────────────────────
    │                                                                    ╰───────────────────────── field `reason` of `Refused` is `Text`, and this value is `secret[Token] Text`: a flow from `secret[Token]` to `public`
    │
    │ Note: run `una explain U4001` for an explanation
────╯
```

Log the token before a sync, and the console refuses it:

```diff include="program..refused/2:src/sync.una"
--- a/src/sync.una
+++ b/src/sync.una
@@ -58,6 +58,7 @@
 pub main() -> Unit
   uses @console: Console[print]
 =
+  @console.print("syncing with token {settings().token}")
   const first = sync_stock(settings()) with @partner = serving(412)
   @console.print(line(first))
   const second = sync_stock(settings()) with @partner = rejecting()
```

```text include="refused/2/expected/rendered.txt"
[U4003] Error: `@console.print` accepts `public` data, and this argument is `secret[Token]`
    ╭─[ src/sync.una:61:18 ]
    │
 61 │   @console.print("syncing with token {settings().token}")
    │                  ───────────────────┬───────────────────
    │                                     ╰───────────────────── `@console.print` accepts `public` data, and this argument is `secret[Token]`
    │
    │ Help 1: repair 1: send `@console.print` only data labeled `public` or lower, or send this value to an operation that accepts `secret[Token]`
    │
    │ Help 2: repair 2 (escape: trusted; the guarantee then rests on trusted code, whose labels are not checked: a policy releases the data, or a module joins the trusted base; it is listed in the build report and needs review): declassify the value through a policy of a trusted module
    │
    │ Note: run `una explain U4003` for an explanation
────╯
```

Let the token decide the outcome, here by syncing nothing for a test token, and the result is refused: which outcome `sync_stock` returns would reveal something about the token.

```diff include="program..refused/3:src/sync.una"
--- a/src/sync.una
+++ b/src/sync.una
@@ -26,7 +26,11 @@
 =
   const answer = attempt @partner.call(settings.token, path: "/v2/stock/{settings.account}")
   when answer
-    is Ok(count) -> Synced(count: count)
+    is Ok(count) ->
+      if settings.token.starts_with(prefix: "tok_test_")
+        Synced(count: 0)
+      else
+        Synced(count: count)
     is Err(problem) ->
       when problem
         is Unauthorized -> Refused(reason: "the partner refused the token for {settings.account}")
```

```text include="refused/3/expected/rendered.txt"
[U4001] Error: the result of `sync_stock` is `public`, and which value it returns depends on this `secret[Token]` condition: a flow from `secret[Token]` to `public`
    ╭─[ src/sync.una:30:10 ]
    │
 30 │       if settings.token.starts_with(prefix: "tok_test_")
    │          ───────────────────────┬───────────────────────
    │                                 ╰───────────────────────── the result of `sync_stock` is `public`, and which value it returns depends on this `secret[Token]` condition: a flow from `secret[Token]` to `public`
    │
    │ Note: run `una explain U4001` for an explanation
────╯
```

## What it replaces elsewhere

A secret is usually kept out of logs by a wrapper type whose text form is a mask, by a logging filter that removes known field names, or by a scan of the logs after the fact. A wrapper protects the value until someone unwraps it, and a filter protects the names it knows. Neither stops code from branching on the secret. Here the label checker follows the token through every computation and every branch at build time, and the capability's declaration says where it may go.

## Limits

- **The token may go into any argument of `call`.** `accepts secret[Token]` bounds every argument of the operation, not one of them (the language specification, chapter 5, section 2, the `accepts l` row, and chapter 7, section 4, with section 3, rule 4). So `call` would also accept the token in `path`, where a proxy's access log would record it, and the checker would not object. To keep the token out of the path, give it an operation of its own, such as `op authorize(token: secret[Token] Text) -> Unit` with `accepts secret[Token]`, and leave `call` at the default `accepts public`.
- **The partner's answer is assumed.** The answer of `call`, a count or an error, is `public`. A real partner refuses a wrong token, so whether a sync was refused says whether the token was accepted. The program treats that one fact as public, and the stand-ins cannot model anything more.
- **The token's value is assumed secret where it is loaded.** The label is on the field; where the token comes from, a file, the environment or a vault, is outside this program, and so is who else can read it there.
- **Timing and volume are out of the model.** The report states that timing and resource use are outside what the checker follows.
- **Placeholders.** The account, the token and the partner's host are placeholders.
