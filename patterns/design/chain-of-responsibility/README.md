---
pattern: 1
title: Chain of responsibility
summary: A request goes to a series of approvers in turn until one takes it, and the series changes without changing the code that sends it.
editions: ["0.5"]
codes: [U3008, U3009, U5001]
---

# Chain of responsibility

The chain is data, a list of approvers built as a value, and one function walks it, with a contract the verifier proves on the one it finds (design by contract) and a declared failure when nobody takes the request.

## The problem

A shop approves purchases. A clerk may approve up to 100.00, a manager up to 1,000.00, the director up to 10,000.00. A purchase goes to the clerk first and moves up until someone's limit covers it. When the clerk is away, the chain is the same staff without the clerk: the manager, then the director. When nobody's limit is high enough, the purchase must be refused, not lost. The code that asks for an approval should not know who is in the chain today.

## How it works

A chain of responsibility passes a request along a series of approvers, and each one either takes it or hands it to the next. Here the approvers are plain records in a list. The sender knows only the start of the chain, so approvers can be added, removed or reordered without touching the code that sends. A request that reaches the end with no taker needs a planned outcome, or it is silently lost. Reach for it when several approvers might take a request, the order of asking matters, and the series changes over time. When exactly one rule is chosen up front and the request never moves on, [Strategy](/patterns/design/strategy/) is simpler.

The chain of this entry is the value `shop()` builds, and one function walks it, stopping at the first limit that covers the amount:

```mermaid
flowchart TD
    accTitle: decide calls approver_for, which fails with NoApprovers on an empty chain and otherwise walks the shop's chain from the clerk to the manager to the director, stopping at the first limit that covers the amount, and failing with TooLarge at the end
    D["decide(chain, amount)"] --> A["approver_for(chain, amount)"]
    A -->|"chain is End"| NA["fail NoApprovers, printed as the chain is empty"]
    A -->|"otherwise, walk(chain, amount)"| C{"clerk, limit 10000"}
    C -->|"amount at most 10000, such as 2500"| CY["approved by the clerk"]
    C -->|"above it, walk(rest, amount)"| M{"manager, limit 100000"}
    M -->|"amount at most 100000, such as 45000"| MY["approved by the manager"]
    M -->|"above it, walk(rest, amount)"| R{"director, limit 1000000"}
    R -->|"amount at most 1000000, such as 300000"| RY["approved by the director"]
    R -->|"above it, walk(rest, amount)"| E["End: fail TooLarge(amount), such as 5000000"]
    E --> NO["printed as nobody may approve it"]
```

The textbook form makes each handler an object with a link to the next and its own code to decide; here the approvers are data, a title and a limit, and the one function `walk` decides for all of them.

## Una's form

An approver is a record, and the chain is a sum kind that refers to itself: the end, or an approver followed by the rest. Because a chain is a value, it can be built from a table, changed for a day, or passed to a test.

```una include="program/src/approvals.una#Approver..Unapproved"
--- Someone who may approve a purchase, up to a limit in cents.
pub kind Approver
  title: Text
  limit: Nat

--- The approvers a purchase goes through, the first to be asked first.
pub kind Chain = End | Next(approver: Approver, rest: Chain)

--- Why a purchase was not approved: the chain has nobody in it, or the amount is above every limit.
pub kind Unapproved = NoApprovers | TooLarge(amount: Nat)
```

One function walks the chain. Its header carries the two things that matter: whoever it returns can approve the amount, and when nobody can, it fails with a reason the caller must handle.

```una include="program/src/approvals.una#approver_for..walk"
--- The first approver of the chain whose limit covers the amount.
pub approver_for(chain: Chain, amount: Nat) -> Approver
  ensures amount <= result.limit
  fails Unapproved
=
  if chain is End
    fail NoApprovers
  else
    walk(chain, amount)
      if error pass

--- Asks each approver in turn, and passes the purchase on when it is above their limit.
walk(chain: Chain, amount: Nat) -> Approver
  ensures amount <= result.limit
  fails Unapproved
=
  when chain
    is End -> fail TooLarge(amount)
    is Next(approver, rest) ->
      if amount <= approver.limit
        approver
      else
        walk(rest, amount)
          if error pass
```

What makes the form Una's own is that both ends of the chain are in the header. The `ensures` says that the approver found has a high enough limit, and the verifier proves it for every chain. The `fails` says that the walk can end with nobody, so a caller cannot forget that case: it turns the failure into a value with `attempt`, or passes it on and declares it in its own header. [Kinds](/learn/kinds/), [contracts](/learn/contracts/) and [failure](/learn/failure/) are the chapters behind this page.

The chain is not nested by hand: `chain_of` links a list of approvers, the first of the list asked first. The shop's chain is its staff in order, and the chain of a day without the clerk is the same list with the clerk filtered out:

```una include="program/src/approvals.una#chain_of..link"
--- Links a list of approvers into a chain, the first of the list asked first.
pub chain_of(approvers: List[Approver]) -> Chain = link(approvers, position: 0)

--- The chain of the approvers from `position` on: past the last one, the end.
link(approvers: List[Approver], position: Nat) -> Chain
=
  when approvers.at(index: position)
    is None -> End
    is Some(approver) -> Next(approver, rest: link(approvers, position: position + 1))
```

`link` is a right fold written as recursion: it reads the list at `position`, and `at` answers `None` exactly when `position` is past the last approver, which is where the chain ends.

## The program

```una title="program/src/approvals.una" verified="check, run, test" include="program/src/approvals.una"
module approvals

--- Someone who may approve a purchase, up to a limit in cents.
pub kind Approver
  title: Text
  limit: Nat

--- The approvers a purchase goes through, the first to be asked first.
pub kind Chain = End | Next(approver: Approver, rest: Chain)

--- Why a purchase was not approved: the chain has nobody in it, or the amount is above every limit.
pub kind Unapproved = NoApprovers | TooLarge(amount: Nat)

--- The first approver of the chain whose limit covers the amount.
pub approver_for(chain: Chain, amount: Nat) -> Approver
  ensures amount <= result.limit
  fails Unapproved
=
  if chain is End
    fail NoApprovers
  else
    walk(chain, amount)
      if error pass

--- Asks each approver in turn, and passes the purchase on when it is above their limit.
walk(chain: Chain, amount: Nat) -> Approver
  ensures amount <= result.limit
  fails Unapproved
=
  when chain
    is End -> fail TooLarge(amount)
    is Next(approver, rest) ->
      if amount <= approver.limit
        approver
      else
        walk(rest, amount)
          if error pass

--- Links a list of approvers into a chain, the first of the list asked first.
pub chain_of(approvers: List[Approver]) -> Chain = link(approvers, position: 0)

--- The chain of the approvers from `position` on: past the last one, the end.
link(approvers: List[Approver], position: Nat) -> Chain
=
  when approvers.at(index: position)
    is None -> End
    is Some(approver) -> Next(approver, rest: link(approvers, position: position + 1))

--- The shop's approvers, in the order a purchase goes to them.
pub staff() -> List[Approver]
=
  const clerk = Approver(title: "clerk", limit: 10000)
  const manager = Approver(title: "manager", limit: 100000)
  const director = Approver(title: "director", limit: 1000000)
  [clerk, manager, director]

--- The shop's chain: a clerk, then a manager, then the director.
pub shop() -> Chain = chain_of(staff())

--- The chain of a day when the clerk is away: the manager, then the director.
pub away() -> Chain = chain_of(staff().filter(keep: fn(approver) -> approver.title != "clerk"))

--- What happens to a purchase, in one line.
pub decide(chain: Chain, amount: Nat) -> Text
=
  const found = attempt approver_for(chain, amount)
  when found
    is Ok(approver) -> "{amount}: approved by the {approver.title}"
    is Err(problem) ->
      when problem
        is NoApprovers -> "{amount}: the chain is empty"
        is TooLarge -> "{amount}: nobody may approve it"

pub main() -> Unit
  uses @console: Console[print]
=
  const chain = shop()
  const amounts: List[Nat] = [2500, 45000, 300000, 5000000]
  for amount in amounts
    @console.print(decide(chain, amount))
  @console.print("-- the clerk is away --")
  @console.print(decide(away(), amount: 2500))

test "a small purchase stops at the clerk"
  do decide(shop(), amount: 2500)
  expect result == "2500: approved by the clerk"

test "a purchase above every limit is not approved"
  do decide(shop(), amount: 5000000)
  expect result == "5000000: nobody may approve it"

test "an empty chain approves nothing"
  do decide(End, amount: 1)
  expect result == "1: the chain is empty"

test "an amount at a limit is approved there"
  do decide(shop(), amount: 100000)
  expect result == "100000: approved by the manager"

test "a purchase above the manager's limit reaches the director"
  do decide(shop(), amount: 300000)
  expect result == "300000: approved by the director"

test "without the clerk the chain starts at the manager"
  do decide(away(), amount: 2500)
  expect result == "2500: approved by the manager"

test "without the clerk the chain still ends at the director"
  do decide(away(), amount: 300000)
  expect result == "300000: approved by the director"

test "a chain built from no approvers is empty"
  do decide(chain_of([]), amount: 1)
  expect result == "1: the chain is empty"
```

`una run .` prints four purchases through the shop's chain, then one through a chain without the clerk:

```text include="program/expected/output.txt"
2500: approved by the clerk
45000: approved by the manager
300000: approved by the director
5000000: nobody may approve it
-- the clerk is away --
2500: approved by the manager
```

Three things to read in it:

- `decide` handles both reasons a purchase is not approved, by `when`. The failure is a value of `Unapproved`, and the checker makes the match name both variants.
- `approver_for` is pure. The chain holds people's titles and limits, not code, so walking it can do nothing but compare numbers.
- The second chain in `main` is `away()`, the shop's staff without the clerk, linked by the same `chain_of`. A chain from a settings file, or one per department, is built the same way.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test approvals "a small purchase stops at the clerk" ... ok
test approvals "a purchase above every limit is not approved" ... ok
test approvals "an empty chain approves nothing" ... ok
test approvals "an amount at a limit is approved there" ... ok
test approvals "a purchase above the manager's limit reaches the director" ... ok
test approvals "without the clerk the chain starts at the manager" ... ok
test approvals "without the clerk the chain still ends at the director" ... ok
test approvals "a chain built from no approvers is empty" ... ok

8 tests: 8 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| The approver found can approve the amount | proven | The `ensures` of `approver_for` and `walk`, for every chain and every amount. |
| A purchase nobody can approve is reported, not dropped | proven | A rule of the checker: `fails Unapproved` is in the header, and a caller handles it or declares it. |
| Both reasons for a refusal are handled | proven | A rule of the checker: the `when` over `Unapproved` names every variant. |
| The first approver whose limit covers the amount is the one chosen | by construction | `walk` asks in order and stops at the first. No contract states "first". |
| `chain_of` keeps the order of its list, and an empty list is an empty chain | tested | Four tests: the shop's chain reaches the director, the chain without the clerk starts at the manager and ends at the director, and no approvers is `End`. |
| The shop's chain gives the decisions shown | tested | Five tests, for the amounts they name. |
| The limits are the shop's real ones | assumed | They are written in `staff`. |

Give each approver a small grace above their limit, and the promise is broken:

```diff include="program..refused/1:src/approvals.una"
--- a/src/approvals.una
+++ b/src/approvals.una
@@ -30,7 +30,7 @@
   when chain
     is End -> fail TooLarge(amount)
     is Next(approver, rest) ->
-      if amount <= approver.limit
+      if amount <= approver.limit + 500
         approver
       else
         walk(rest, amount)
```

`una check .` answers with [U5001](/docs/errors/U5001/). The counterexample is a chain of one approver with a limit of 0, asked for 1:

```text include="refused/1/expected/diagnostics.txt"
error U5001 at src/approvals.una:34:9: postcondition of `walk` is refuted
  counterexample: amount = 1, approver.limit = 0, chain = "Next", chain.approver = "Approver#1", chain.rest = "End", result = "Approver#1", result.limit = 0
```

Remove the `fails` line, as if a walk that finds nobody could stay silent:

```diff include="program..refused/2:src/approvals.una"
--- a/src/approvals.una
+++ b/src/approvals.una
@@ -14,7 +14,6 @@
 --- The first approver of the chain whose limit covers the amount.
 pub approver_for(chain: Chain, amount: Nat) -> Approver
   ensures amount <= result.limit
-  fails Unapproved
 =
   if chain is End
     fail NoApprovers
```

`una check .` answers with [U3009](/docs/errors/U3009/) for the `fail` and [U3008](/docs/errors/U3008/) for the failure passed up from `walk`:

```text include="refused/2/expected/rendered.txt"
[U3009] Error: this code declares no error kind, so it cannot fail with `NoApprovers`; declare `fails` in its header
    ╭─[ src/approvals.una:19:10 ]
    │
 19 │     fail NoApprovers
    │          ─────┬─────
    │               ╰─────── this code declares no error kind, so it cannot fail with `NoApprovers`; declare `fails` in its header
    │
    │ Help: repair 1: declare `fails Unapproved` in the header; edit src/approvals.una:16:33..16:33 to "\n  fails Unapproved"
    │
    │ Note: run `una explain U3009` for an explanation
────╯
[U3008] Error: `if error pass` passes a `Unapproved` failure, and this code declares no error kind; declare `fails Unapproved`, or handle the failure
    ╭─[ src/approvals.una:22:7 ]
    │
 22 │       if error pass
    │       ──────┬──────
    │             ╰──────── `if error pass` passes a `Unapproved` failure, and this code declares no error kind; declare `fails Unapproved`, or handle the failure
    │
    │ Help: repair 1: declare `fails Unapproved` in the header; edit src/approvals.una:16:33..16:33 to "\n  fails Unapproved"
    │
    │ Note: run `una explain U3008` for an explanation
────╯
2 of 2 diagnostics have an edit that `una fix` applies (`una fix --dry-run` lists them)
```

## What it replaces elsewhere

The Chain of responsibility is usually a set of handler objects, each holding a reference to the next, with a method that either handles the request or passes it on. Whether the request was handled at all is often a null or a flag at the end of the chain, and what each handler may do is whatever its code does.

In Una the links are a field of a data kind, not of an object with behavior, and the walk is one function. The case "nobody took it" is a declared failure, and the promise about who took it is a contract. Where each link must run code of its own, such as a check that calls a service, the [Strategy](/patterns/design/strategy/) page shows a handler that hands on to another handler of the same capability.

## Limits

- A link here carries no code. Each kind of link is a field or a variant that `walk` knows how to read; a new rule for passing a request on is a change to `walk`.
- The contract says the approver found can approve the amount. It does not say that it is the first such approver; that follows from the order of the code, and the tests check it for the amounts they name.
- The walk calls itself once for each approver, and so does `link` when it builds the chain. That is fine for a chain of a few links, and it is the shape of the kind.
- The verifier proves `walk` assuming that the call on the rest of the chain keeps the promise. That the chain ends is not stated; it follows from the chain being a finite value.
