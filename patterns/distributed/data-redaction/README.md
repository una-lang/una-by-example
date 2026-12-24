---
pattern: 1
title: Data redaction
summary: A help desk sends its closed tickets to an outside analytics vendor, and no customer's address or message may go with them.
editions: ["0.5"]
codes: [U4001, U4003, U4004]
---

# Data redaction

Personal data labeled where it is declared, a vendor that accepts nothing above `internal`, and one release, in one trusted module, that the build report lists with its purpose and its owner.

## The problem

A help desk closes tickets all day. An outside analytics vendor builds its dashboards from them: time spent per product, satisfaction scores, which customer companies call most. A ticket also holds the customer's email address and the message they wrote, and neither may leave the company. The export must send the rest, and must keep sending it correctly as the ticket and the export change: a new field, a filter on the message, a convenient shortcut that puts the address back.

## How it works

Redaction removes or reduces the sensitive parts of a record before it crosses a boundary. Here, a row for the vendor is built from each ticket: the ticket's id, its product, the minutes spent and the score go as they are, the message is dropped, and the address is reduced to its domain, which names the company and not the person.

The hard part is not the reduction but the guarantee: that every path to the vendor goes through it. Reviews and tests catch the shortcut that a reviewer reads or a test exercises. A label checker follows the value on every path of the program.

```mermaid
flowchart LR
    accTitle: A ticket's address goes through the email_domain release, in the trusted module redact, and becomes the company of the row. The id, product, minutes and score go into the row as they are. The row goes to the vendor, which accepts internal data
    T["Ticket: email and body are secret PII"] -->|"email"| P["email_domain, in trusted module redact"]
    P -->|"company: internal"| R["Row"]
    T -->|"id, product, minutes, score"| R
    R -->|"upload, accepts internal"| V["analytics vendor"]
```

Reach for this form whenever data crosses to a party with less right to it than its owner: an outside vendor, a log, a support tool, a test fixture. When the receiving side may see everything, labels add nothing.

## Una's form

A label says who may see a value ([information flow](/learn/information-flow/)). The ticket labels its address and its message `secret[PII]`; every other field is `public`, the default:

```una include="program/src/support.una#Ticket"
--- A closed support ticket, as the help desk keeps it. The address and the message are personal
--- data; the product, the time spent and the score are not.
pub kind Ticket
  id: Text
  email: secret[PII] Text
  body: secret[PII] Text
  product: Text
  minutes: Int
  score: Int
```

The vendor is a capability whose operation declares what it may receive, with `accepts internal`. Every argument of `upload`, everything that argument was computed from, and every condition the call runs under must be at most `internal`:

```una include="program/src/support.una#Vendor"
--- The analytics vendor, a service outside the company. Nothing above `internal` may be sent to
--- it.
pub capability Vendor
  op upload(row: Row) -> Unit
    fails VendorError
    accepts internal
```

The only way down from `secret[PII]` is a policy, and a policy may be declared only in a trusted module: one whose header says `trusted module` and that the package's `ita.una` lists under `trusted`. Here there is one, and it says what it releases, why and for whom:

```una include="program/src/redact.una#email_domain"
--- Releases the domain of an address: which company a ticket came from, not who sent it.
pub policy email_domain
  from secret[PII] Text
  to internal Text
  via domain_of
  purpose "count tickets per customer company for the vendor's dashboards"
  owner support
```

The row calls it by name. That call is the one place where personal data is lowered, and `una report` lists it, with its site, its purpose and its owner, beside the trusted module and its size:

```text include="program/expected/commands/report.txt#L12-L13"
information:
  redact.email_domain at src/support.una:41:59, purpose "count tickets per customer company for the vendor's dashboards", owner support
```

```text include="program/expected/commands/report.txt#L24-L25"
tcb:
  trusted modules: redact (18 lines)
```

What makes the form Una's own is that the redaction is not a convention the export follows: it is the only path the checker allows. A row that takes anything from the address or the message without going through `email_domain`, or under a branch on either, is refused. The release is not hidden in a helper: it is a declaration a reviewer can find, and a line of every build report.

## The program

```una title="program/src/support.una" verified="check, run, test" include="program/src/support.una"
module support

import redact (email_domain)

--- A closed support ticket, as the help desk keeps it. The address and the message are personal
--- data; the product, the time spent and the score are not.
pub kind Ticket
  id: Text
  email: secret[PII] Text
  body: secret[PII] Text
  product: Text
  minutes: Int
  score: Int

--- What the analytics vendor receives for one ticket: the company in place of the address, and
--- no message.
pub kind Row
  ticket: Text
  company: internal Text
  product: Text
  minutes: Int
  score: Int

--- How the vendor's service can fail.
pub kind VendorError = | Unavailable

--- The analytics vendor, a service outside the company. Nothing above `internal` may be sent to
--- it.
pub capability Vendor
  op upload(row: Row) -> Unit
    fails VendorError
    accepts internal

--- What an export did, for the operator: how many rows went out and how many must be sent again.
pub kind Summary
  sent: Int
  failed: Int
  first_failed: Option[Text]

--- The row for one ticket.
pub row_of(t: Ticket) -> Row = Row(ticket: t.id, company: email_domain(t.email), product: t.product,
  minutes: t.minutes, score: t.score
)

--- Sends one row for every ticket. A failed upload does not stop the export: it is counted, and
--- the first ticket that failed is kept for the operator.
pub export(tickets: List[Ticket]) -> Summary
  uses @vendor: Vendor[upload]
=
  var sent = 0
  var failed = 0
  var first_failed: Option[Text] = None
  for t in tickets
    const outcome = attempt @vendor.upload(row_of(t))
    when outcome
      is Ok(done) ->
        sent = sent + 1
      is Err(problem) ->
        failed = failed + 1
        if first_failed == None
          first_failed = Some(t.id)
  Summary(sent: sent, failed: failed, first_failed: first_failed)

--- A line for the operator's log. A summary holds counts and ticket ids, nothing personal.
pub summary_line(summary: Summary) -> Text
=
  when summary.first_failed
    is None -> "sent {summary.sent} rows, none failed"
    is Some(id) -> "sent {summary.sent} rows, {summary.failed} failed, the first of them {id}"

--- A vendor that accepts every row and keeps none: a stand-in for this run and for tests.
handler accepting() for Vendor
  op upload(row) = unit

--- A vendor whose service does not answer.
handler unavailable() for Vendor
  op upload(row) = fail Unavailable

--- The tickets of this run and of the tests. Every name, address and message is invented, and
--- every domain is under `example`, which is reserved for examples.
pub sample_tickets() -> List[Ticket] = [Ticket(id: "T-4101", email: "r.okafor@tidewater.example",
    body: "The export to CSV drops the last column.", product: "ledger", minutes: 34, score: 4
  ),
  Ticket(id: "T-4102", email: "m.lindqvist@kestrel-labs.example",
    body: "Please call me at 555-0142 about the invoice.", product: "billing", minutes: 12, score: 5
  ),
  Ticket(id: "T-4103", email: "a.haddad@orchard.example", body: "Login fails after the update.",
    product: "accounts", minutes: 58, score: 2
  ),
  Ticket(id: "T-4104", email: "j.mwangi@tidewater.example",
    body: "The invoice shows the wrong tax rate.", product: "billing", minutes: 21, score: 3
  )
]

pub main() -> Unit
  uses @console: Console[print]
=
  const tickets = sample_tickets()
  @console.print("the vendor is up")
  const first = export(tickets) with @vendor = accepting()
  @console.print(summary_line(first))
  @console.print("the vendor is down")
  const second = export(tickets) with @vendor = unavailable()
  @console.print(summary_line(second))

test "a row holds the company, not the address"
  do row_of(Ticket(id: "T-1", email: "s.tanaka@orchard.example", body: "Anything at all.",
      product: "ledger", minutes: 5, score: 4
    )).company
  expect result == "orchard.example"

test "an address without one at sign gives no company"
  do row_of(Ticket(id: "T-2", email: "not an address", body: "", product: "ledger", minutes: 1,
      score: 1
    )).company
  expect result == "(unknown)"

test "an address with two at signs gives no company"
  do row_of(Ticket(id: "T-3", email: "a@b@orchard.example", body: "", product: "ledger", minutes: 1,
      score: 1
    )).company
  expect result == "(unknown)"

test "every ticket is sent when the vendor is up"
  given @vendor = accepting()
  do export(sample_tickets())
  expect result == Summary(sent: 4, failed: 0, first_failed: None)

test "a failed upload is counted, and the export goes on to the next ticket"
  given @vendor = unavailable()
  do export(sample_tickets())
  expect result == Summary(sent: 0, failed: 4, first_failed: Some("T-4101"))
```

```una title="program/src/redact.una" include="program/src/redact.una"
trusted module redact

--- Releases the domain of an address: which company a ticket came from, not who sent it.
pub policy email_domain
  from secret[PII] Text
  to internal Text
  via domain_of
  purpose "count tickets per customer company for the vendor's dashboards"
  owner support

domain_of(address: secret[PII] Text) -> internal Text
=
  const parts = address.split(on: "@")
  if parts.len != 2
    "(unknown)"
  else
    parts.at(index: 1)
      if none use "(unknown)"
```

`una run .` exports four tickets twice, once to a vendor that accepts every row and once to a vendor that does not answer:

```text include="program/expected/output.txt"
the vendor is up
sent 4 rows, none failed
the vendor is down
sent 0 rows, 4 failed, the first of them T-4101
```

Points worth reading in it:

- `Row` declares its `company` field `internal`. A field without a label is `public`, so `minutes` and `score` must be computed from public data only.
- The summary that `main` prints holds counts and ticket ids, all `public`, so it may go to the console, whose `print` accepts only `public` data.
- The stand-in vendors are handlers. A stand-in that failed on some rows and not others, depending on the row, is refused (U4002): the checker treats the row a handler receives as `internal` as a whole, and a failure that depends on it would reveal it to the public summary. So the stand-in for an outage fails on every row.
- Every name, address and message in the tickets is invented, and every domain is under `example`, which is reserved for examples.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test support "a row holds the company, not the address" ... ok
test support "an address without one at sign gives no company" ... ok
test support "an address with two at signs gives no company" ... ok
test support "every ticket is sent when the vendor is up" ... ok
test support "a failed upload is counted, and the export goes on to the next ticket" ... ok

5 tests: 5 passed, 0 failed
```

## What is proven, tested and assumed

Most of this entry's guarantees are rules of the label checker, which works by typing; one is an obligation the solver discharges; the rest are tested or assumed. The "How" column says which.

| Claim | Status | How |
| --- | --- | --- |
| No `secret[PII]` value reaches the vendor except through `email_domain` | proven | Typing, the label checker: every argument of `upload` is at most `internal`, and only a policy lowers a label. |
| No field of a row depends on the address or the message through a branch | proven | Typing, the label checker raises the label of a value computed under a labeled condition (`refused/2`). |
| A release can only be declared in a trusted module | proven | Typing, the label checker: U4004 (`refused/4`). |
| `split` in `domain_of` is called with a non-empty separator | proven | The solver: the one obligation of `una report`, the precondition of `split`. |
| Every release is listed with its site, purpose and owner | proven | A rule of the build report: `una report`, section `information:`, recorded in `expected/commands/report.txt`. |
| The domain is extracted correctly, and an address without exactly one `@` gives `(unknown)` | tested | Three tests of `row_of`. |
| The export counts failed uploads and goes on | tested | Two tests of `export`; the run. |
| `domain_of`, the `via` function of the policy, releases only the domain | not checked | The body of a policy's `via` function is not label-checked: it is what lowers the label. It is reviewed by hand, and the report counts its module, 18 lines, in `tcb:`. Every other function of a trusted module is label-checked. |
| The vendor's `accepts internal` matches what the real service may receive | assumed | The declaration is the contract; a real deployment states it from the vendor agreement. |

Put the address in the row directly, and the field's label refuses it:

```diff include="program..refused/1:src/support.una"
--- a/src/support.una
+++ b/src/support.una
@@ -38,7 +38,7 @@
   first_failed: Option[Text]
 
 --- The row for one ticket.
-pub row_of(t: Ticket) -> Row = Row(ticket: t.id, company: email_domain(t.email), product: t.product,
+pub row_of(t: Ticket) -> Row = Row(ticket: t.id, company: t.email, product: t.product,
   minutes: t.minutes, score: t.score
 )
 
```

```text include="refused/1/expected/rendered.txt"
[U4001] Error: field `company` of `Row` is `internal Text`, and this value is `secret[PII] Text`: a flow from `secret[PII]` to `internal`
    ╭─[ src/support.una:41:59 ]
    │
 41 │ pub row_of(t: Ticket) -> Row = Row(ticket: t.id, company: t.email, product: t.product,
    │                                                           ───┬───
    │                                                              ╰───── field `company` of `Row` is `internal Text`, and this value is `secret[PII] Text`: a flow from `secret[PII]` to `internal`
    │
    │ Note: run `una explain U4001` for an explanation
────╯
```

Leave the address out but let the message decide a field, here by zeroing the minutes of a long message, and the field is refused as well: a branch on `secret[PII]` data makes its result `secret[PII]`:

```diff include="program..refused/2:src/support.una"
--- a/src/support.una
+++ b/src/support.una
@@ -39,7 +39,7 @@
 
 --- The row for one ticket.
 pub row_of(t: Ticket) -> Row = Row(ticket: t.id, company: email_domain(t.email), product: t.product,
-  minutes: t.minutes, score: t.score
+  minutes: if t.body.len > 2000 then 0 else t.minutes, score: t.score
 )
 
 --- Sends one row for every ticket. A failed upload does not stop the export: it is counted, and
```

```text include="refused/2/expected/rendered.txt"
[U4001] Error: field `minutes` of `Row` is `Int`, and this value is `secret[PII] Int`: a flow from `secret[PII]` to `public`
    ╭─[ src/support.una:42:12 ]
    │
 42 │   minutes: if t.body.len > 2000 then 0 else t.minutes, score: t.score
    │            ─────────────────────┬────────────────────
    │                                 ╰────────────────────── field `minutes` of `Row` is `Int`, and this value is `secret[PII] Int`: a flow from `secret[PII]` to `public`
    │
    │ Note: run `una explain U4001` for an explanation
────╯
```

Add the message to the row, as a field labeled `secret[PII]`, and the row is legal but the vendor is not: `upload` accepts `internal` data only:

```diff include="program..refused/3:src/support.una"
--- a/src/support.una
+++ b/src/support.una
@@ -17,6 +17,7 @@
 pub kind Row
   ticket: Text
   company: internal Text
+  note: secret[PII] Text
   product: Text
   minutes: Int
   score: Int
@@ -38,8 +39,8 @@
   first_failed: Option[Text]
 
 --- The row for one ticket.
-pub row_of(t: Ticket) -> Row = Row(ticket: t.id, company: email_domain(t.email), product: t.product,
-  minutes: t.minutes, score: t.score
+pub row_of(t: Ticket) -> Row = Row(ticket: t.id, company: email_domain(t.email), note: t.body,
+  product: t.product, minutes: t.minutes, score: t.score
 )
 
 --- Sends one row for every ticket. A failed upload does not stop the export: it is counted, and
```

```text include="refused/3/expected/rendered.txt"
[U4003] Error: `@vendor.upload` accepts `internal` data, and this argument is `secret[PII]`
    ╭─[ src/support.una:55:44 ]
    │
 55 │     const outcome = attempt @vendor.upload(row_of(t))
    │                                            ────┬────
    │                                                ╰────── `@vendor.upload` accepts `internal` data, and this argument is `secret[PII]`
    │
    │ Help 1: repair 1: send `@vendor.upload` only data labeled `internal` or lower, or send this value to an operation that accepts `secret[PII]`
    │
    │ Help 2: repair 2 (escape: trusted; the guarantee then rests on trusted code, whose labels are not checked: a policy releases the data, or a module joins the trusted base; it is listed in the build report and needs review): declassify the value through a policy of a trusted module
    │
    │ Note: run `una explain U4003` for an explanation
────╯
```

Declare the policy in `support`, a module that is not trusted, and the release is refused:

```diff include="program..refused/4:src/support.una"
--- a/src/support.una
+++ b/src/support.una
@@ -1,6 +1,21 @@
 module support
 
-import redact (email_domain)
+--- Releases the domain of an address: which company a ticket came from, not who sent it.
+pub policy email_domain
+  from secret[PII] Text
+  to internal Text
+  via domain_of
+  purpose "count tickets per customer company for the vendor's dashboards"
+  owner support
+
+domain_of(address: secret[PII] Text) -> internal Text
+=
+  const parts = address.split(on: "@")
+  if parts.len != 2
+    "(unknown)"
+  else
+    parts.at(index: 1)
+      if none use "(unknown)"
 
 --- A closed support ticket, as the help desk keeps it. The address and the message are personal
 --- data; the product, the time spent and the score are not.
```

```text include="refused/4/expected/rendered.txt"
[U4004] Error: policy `email_domain` is declared in module `support`, which is not trusted
   ╭─[ src/support.una:4:12 ]
   │
 4 │ pub policy email_domain
   │            ──────┬─────
   │                  ╰─────── policy `email_domain` is declared in module `support`, which is not trusted
   │
   │ Help 1: repair 1: move the policy and its `via` function into a module that is already trusted: `redact`
   │
   │ Help 2: repair 2 (escape: trusted; the guarantee then rests on trusted code, whose labels are not checked: a policy releases the data, or a module joins the trusted base; it is listed in the build report and needs review): declare `trusted module support` in its header and list `support` under `trusted` in `ita.una`
   │
   │ Note: run `una explain U4004` for an explanation
───╯
```

## What it replaces elsewhere

Redaction is usually a function that the export is meant to call, a code review that checks it does, and a scan of the vendor's data after the fact. Some systems tag fields as sensitive in a schema and filter them at serialization, which protects the fields it knows about and not values computed from them. A taint tracker in a test run finds the flows that the tests exercise. Here, the checker follows every value on every path at build time, including through branches, and the one place that lowers a label is a declaration with a purpose and an owner that the build report lists.

## Limits

- **The release itself is trusted.** The checker proves that personal data goes to the vendor only through `email_domain`. It does not check what `email_domain` releases: its `via` function could return the whole address. That is why it is small, why it is reviewed, and why the report counts its lines.
- **The policy is not tied to a field.** `email_domain` accepts any `secret[PII] Text`, so a call on another field, such as `email_domain(t.body)`, is a release too. The report lists every call site: review that list with the policy's purpose.
- **A domain can identify a person.** For a company with one customer contact, or a personal domain, the domain is personal data. The policy's purpose and owner are where that decision is recorded; the checker does not make it.
- **Timing and volume are out of the model.** The report states that timing and resource use are outside what the checker follows. How many rows are sent, and when, is visible to the vendor.
- **The vendor's side is assumed.** `accepts internal` is what this program promises to send, not what the vendor does with it.
- **One release.** A real export might need more, such as a score band or a keyed hash of the customer for counting repeat callers (`Keys.hmac`, [information flow](/learn/information-flow/)). Each would be its own policy, and its own line in the report.
