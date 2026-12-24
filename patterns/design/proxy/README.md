---
pattern: 1
title: Proxy
summary: Callers must reach a service only through a stand-in that checks each request, and must not be able to go around it.
editions: ["0.5"]
codes: [U3001, U5001]
---

# Proxy

A capability for what callers may see, whose contract carries the check, and one handler of it over the real service, which only the code that installs it names.

## The problem

A town keeps its records in an archive: budgets, minutes, salaries, building plans, each with a level of classification. Its public portal answers requests from anyone, and must hand over only public documents. Staff use the same archive and see everything. The check must sit in one place in front of the archive, the portal must not be able to skip it, and a refusal should not tell the public how secret the document is.

## How it works

A proxy stands in front of a service and takes each request in its place, so it can decide what reaches the service and what comes back. A protection proxy checks access. Elsewhere, proxies also cache answers or count requests, which a Una handler cannot, since it keeps no state between calls, or reach a service that is far away. Reach for it when a check must hold for every caller and no caller may go around it. When the stand-in only adds a step, such as a log, and keeps the service's promises as they are, the form is [Decorator](/patterns/design/decorator/). When it only makes a large service simpler to call, the form is [Facade](/patterns/design/facade/).

In this entry each request goes to the public desk through the proxy, and to the staff desk straight to the archive:

```mermaid
sequenceDiagram
    accTitle: For each id from 0 to 4, public_desk installs screened and asks portal, which requests through screened, which fetches from shelf and hands over only a document of level 0, while staff fetches from shelf with no screen
    participant S as serve
    participant D as public_desk
    participant P as portal
    participant R as screened, handler of Releases
    participant A as shelf, handler of Archive
    participant T as staff
    loop each id from 0 to 4
        S->>D: public_desk(id)
        D->>P: portal(id) with @releases = screened()
        P->>R: request(id)
        R->>A: fetch(id)
        alt no document, id 4
            A-->>R: fail Missing(id)
            R-->>P: Missing, passed on
            P-->>D: no such document
        else a document
            A-->>R: document
            alt releasable, level 0, ids 0 and 3
                R-->>P: document
                P-->>D: its title
            else level 2 or 1, ids 1 and 2
                R-->>P: fail Withheld(id)
                P-->>D: withheld
            end
        end
        D-->>S: what the public sees
        S->>T: staff(id)
        T->>A: fetch(id)
        A-->>T: document, or fail Missing(id)
        T-->>S: title and level, or no such document
    end
```

The common proxy offers the same interface as the service it stands for; this one offers a second capability, `Releases`, whose operation promises more than `fetch` does.

## Una's form

Where the stand-in only adds a step, such as a log, and keeps the service's interface, Una's form is the [Decorator](/patterns/design/decorator/): a handler of a capability that uses the same capability. A protection proxy adds a promise, so in Una it gets an interface of its own. The archive is one capability, and what the public may ask is another, whose operation promises that every document it answers is releasable ([Capabilities](/learn/capabilities/), [Contracts](/learn/contracts/)):

```una include="program/src/records.una#Archive..Releases"
--- The archive itself: every document, whatever its level. Only staff code names it.
pub capability Archive
  op fetch(id: Int) -> Document
    fails RequestError

--- The archive as the public sees it: a document comes back only when it is releasable.
pub capability Releases
  op request(id: Int) -> Document
    ensures releasable(result.level)
    fails RequestError
```

The proxy is the handler of `Releases` over `Archive`. Its own `uses` names the archive, so it can be installed only where an archive is in force:

```una include="program/src/records.una#screened"
--- The proxy: it fetches from the archive, and hands over a document only below the line.
pub handler screened() for Releases
  uses @archive: Archive[fetch]
  op request(id) =
    const document = @archive.fetch(id)
      if error pass
    if releasable(document.level)
      document
    else
      fail Withheld(id)
```

What makes the form Una's own is where the two guarantees come from. That the portal sees only releasable documents is the `ensures` of `request`, which the verifier proves for every handler of `Releases`; a handler that forgets the check is refused. That the portal cannot go around the proxy is its header: `portal` names `Releases` and not `Archive`, and code without `Archive` in its `uses` cannot fetch from it ([Authority](/learn/authority/)).

## The program

```una title="program/src/records.una" verified="check, run, test" include="program/src/records.una"
module records

--- A document of the archive, with its classification: 0 is public, and a higher level is
--- more restricted.
pub kind Document
  title: Text
  level: Nat

--- The highest level the public may read.
const public_level: Nat = 0

--- Whether a document may leave the archive for the public.
pub predicate reflect releasable(level: Nat) -> Bool = level <= public_level

--- Why a document was not handed over. A withheld document does not say its level.
pub kind RequestError = Missing(id: Int) | Withheld(id: Int)

--- The archive itself: every document, whatever its level. Only staff code names it.
pub capability Archive
  op fetch(id: Int) -> Document
    fails RequestError

--- The archive as the public sees it: a document comes back only when it is releasable.
pub capability Releases
  op request(id: Int) -> Document
    ensures releasable(result.level)
    fails RequestError

--- The proxy: it fetches from the archive, and hands over a document only below the line.
pub handler screened() for Releases
  uses @archive: Archive[fetch]
  op request(id) =
    const document = @archive.fetch(id)
      if error pass
    if releasable(document.level)
      document
    else
      fail Withheld(id)

--- A stand-in for the archive: the documents of a list, each found by its position.
pub handler shelf(documents: List[Document]) for Archive
  op fetch(id) =
    const found = documents.at(index: id)
    when found
      is Some(document) -> document
      is None -> fail Missing(id)

--- What the public portal shows for a request. It knows only `Releases`.
pub portal(id: Int) -> Text
  uses @releases: Releases[request]
=
  const outcome = attempt @releases.request(id)
  when outcome
    is Ok(document) -> document.title
    is Err(problem) ->
      when problem
        is Missing -> "no such document"
        is Withheld -> "withheld"

--- The archive's documents.
pub holdings() -> List[Document] = [Document(title: "Annual budget", level: 0),
  Document(title: "Staff salaries", level: 2), Document(title: "Building plans", level: 1),
  Document(title: "Council minutes", level: 0)
]

--- What staff see for a request: the archive itself, with no screen.
pub staff(id: Int) -> Text
  uses @archive: Archive[fetch]
=
  const outcome = attempt @archive.fetch(id)
  when outcome
    is Ok(document) -> "{document.title}, level {document.level}"
    is Err -> "no such document"

--- The public desk: the portal, with the screen installed over the archive.
pub public_desk(id: Int) -> Text
  uses @archive: Archive[fetch]
=
  portal(id) with @releases = screened()

--- Answers each request twice: through the portal, and at the staff desk.
pub serve(last: Int) -> Unit
  uses @archive: Archive[fetch]
  uses @console: Console[print]
=
  for id in 0..last
    const seen = public_desk(id)
    const kept = staff(id)
    @console.print("#{id}  public: {seen}  staff: {kept}")

pub main() -> Unit
  uses @console: Console[print]
=
  serve(last: 4) with @archive = shelf(holdings())

--- An archive of one document at `level`: for tests.
handler single(level: Nat) for Archive
  op fetch(id) = Document(title: "report", level)

test "a public document goes through"
  given @archive = single(level: 0)
  do public_desk(7)
  expect result == "report"

test "a restricted document is withheld"
  given @archive = single(level: 3)
  do public_desk(7)
  expect result == "withheld"
```

`una run .` answers five requests twice, at the public desk and at the staff desk:

```text include="program/expected/output.txt"
#0  public: Annual budget  staff: Annual budget, level 0
#1  public: withheld  staff: Staff salaries, level 2
#2  public: withheld  staff: Building plans, level 1
#3  public: Council minutes  staff: Council minutes, level 0
#4  public: no such document  staff: no such document
```

Three things to read in it:

- `portal` and `staff` are the two clients. Their headers say what each may reach: one names `Releases`, the other `Archive`.
- `public_desk` installs the proxy. Its header names `Archive`, since `screened` needs one in scope, and `main` installs the archive around it.
- `Withheld` carries the number of the document and not its level, so the public learns that a document exists and is withheld, and nothing more. Staff see the level.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test records "a public document goes through" ... ok
test records "a restricted document is withheld" ... ok

2 tests: 2 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| Every document that `Releases` answers is releasable | proven | The `ensures releasable(result.level)` of `request`, against `screened`. |
| The portal can reach the archive only through the proxy | proven | A rule of the checker: `portal` declares `Releases[request]` and no `Archive`, and code may use only the capabilities in its `uses`. |
| The proxy is installed only where an archive is in force | proven | A rule of the checker: a handler's own `uses` must be in scope at its `with`. |
| A refusal does not say the document's level | by construction | `Withheld` has no level field; no contract states it. |
| A public document goes through and a restricted one is withheld | tested | Two tests, for the levels they name. |
| A document's level is right | assumed | The archive says it; the proxy trusts the field it reads. |

Let the proxy hand over whatever the archive gives:

```diff include="program..refused/1:src/records.una"
--- a/src/records.una
+++ b/src/records.una
@@ -32,10 +32,7 @@
   op request(id) =
     const document = @archive.fetch(id)
       if error pass
-    if releasable(document.level)
-      document
-    else
-      fail Withheld(id)
+    document
 
 --- A stand-in for the archive: the documents of a list, each found by its position.
 pub handler shelf(documents: List[Document]) for Archive
```

`una check .` answers with [U5001](/docs/errors/U5001/). The counterexample is the solver's model, not a run: a document of level 1, above the public level 0.

```text include="refused/1/expected/rendered.txt"
[U5001] Error: postcondition of `request` is refuted
    ╭─[ src/records.una:35:5 ]
    │
 26 │     ensures releasable(result.level)
    │             ────────────┬───────────
    │                         ╰───────────── ensures clause
    │
 35 │     document
    │     ────┬───
    │         ╰───── postcondition of `request` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `releasable(result.level)` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-49cd286121e3 (postcondition) is refuted: releasable(result.level)
    │
    │ Note 2: counterexample: result = Document#0, result.level = 1
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

Let the portal fetch from the archive itself, around the proxy:

```diff include="program..refused/2:src/records.una"
--- a/src/records.una
+++ b/src/records.una
@@ -49,7 +49,7 @@
 pub portal(id: Int) -> Text
   uses @releases: Releases[request]
 =
-  const outcome = attempt @releases.request(id)
+  const outcome = attempt @archive.fetch(id)
   when outcome
     is Ok(document) -> document.title
     is Err(problem) ->
```

`una check .` answers with [U3001](/docs/errors/U3001/). Its repair would declare `Archive` in the header of `portal`, and it says that this widens authority, for `portal` and for every caller of it:

```text include="refused/2/expected/rendered.txt"
[U3001] Error: `@archive` is not in scope
    ╭─[ src/records.una:52:27 ]
    │
 52 │   const outcome = attempt @archive.fetch(id)
    │                           ────┬───
    │                               ╰───── `@archive` is not in scope
    │
    │ Help: repair 1 (widens authority: the function then holds this authority, and every caller must hold it too: check that the operation belongs to this function's job): declare `uses @archive: ...` in the header, with the capability and the operations used; this is an authority change of the public header of `portal`, which every caller in every module must then hold
    │
    │ Note: run `una explain U3001` for an explanation
────╯
```

## What it replaces elsewhere

The Proxy pattern is usually a class that implements the service's interface and holds a reference to the real service. Callers are given the proxy instead of the service, and nothing stops a caller that can reach the real service another way from using it. The check the proxy makes is code in its method, and the promise it keeps is a comment.

In Una the promise is the contract of the operation, and a client whose header does not declare `Archive`, such as `portal`, has no other way: a function reaches a service only through a capability its header declares. The cost is a second capability where the classic pattern reuses one interface, since the proxy promises more than the archive does.

## Limits

- The level that decides is the one the archive gives. The proof is about that level: a document the archive marks too low is released, and the proof still holds. Keep the archive's levels right.
- The public level is a constant of the module. A proxy whose line depends on who asks needs that person in the request, and a contract that compares with it; this one serves one audience.
- A handler keeps no state between calls, so a caching proxy, or one that counts requests, cannot keep its cache or its count in the handler. The state must be a value its caller owns.
- The refusal hides the level, but whether a number exists in the archive still shows: "no such document" and "withheld" differ. [Information flow](/learn/information-flow/) is the tool for proving what a public answer may depend on, and this entry does not use it.
