---
pattern: 1
title: Small-cell suppression
summary: A pay-equity report publishes the mean pay of each team, and must never reveal one person's salary, directly or through a team too small to hide it.
editions: ["0.5"]
codes: [U4001, U4003, U4005]
---

# Small-cell suppression

Salaries labeled secret where they are declared, and one way out: a reviewed release, in one trusted module, that publishes a team's mean pay and holds back the mean of a team of fewer than five. The threshold is trusted and kept by review; the checker proves that no salary leaves by any other way.

## The problem

A company publishes a pay-equity report every quarter: the mean pay of each team, so that people can compare teams without seeing one another's pay. A salary must never appear in the report, nor anything computed from salaries other than a team's mean, such as who earns most. A mean is not safe on its own either: the mean of a team of two tells each of them the other's pay, and the mean of a team of one is a salary. So a team that is too small is not reported at all. The report must keep both rules as the code that builds it changes: a new column, a new team, a convenient shortcut.

## How it works

Small-cell suppression is the rule of published statistics that a figure computed from too few people is withheld. Here a figure is a team's mean pay, and too few is fewer than five. The program sums each team's salaries, counts its people, and hands both to one release, which returns either the mean, rounded down to a hundred, or "not reported".

Three things must hold. Every path from a salary to the report goes through the release: that is what the checker proves. The release applies the threshold, and each total it is given is the honest total of one team: that is what review keeps. The label checker does not check labels inside the release's body, and it does not know what a total stands for.

```mermaid
flowchart LR
    accTitle: Each employee's salary is secret Pay. total_of sums the salaries of one team into a Total, whose count of people is public and whose sum is secret. The Total goes through team_mean, in the trusted module release, which returns not reported for a team of fewer than five and the mean otherwise, as public text. report_line prints that text
    E["Employee: salary is secret Pay"] -->|"salary"| T["total_of: Total"]
    E -->|"team"| T
    T -->|"people and secret sum"| M["team_mean, in trusted module release"]
    M -->|"fewer than five: not reported"| L["report_line: public Text"]
    M -->|"five or more: mean, rounded down"| L
    L -->|"print"| C["console"]
```

Reach for this form whenever a figure computed from personal data is published: pay by team, survey answers by office, cases by district. When the figure covers so many people that no one can be singled out, the threshold never fires, but the release still marks the one place where the data leaves.

## Una's form

A label says who may see a value ([information flow](/learn/information-flow/)). The package declares the label `Pay` in its `ita.una`, and an employee's salary carries it:

```una include="program/src/payroll.una#Employee"
--- One person on the payroll. The salary, in cents a year, is secret; the name and the team are
--- not.
pub kind Employee
  name: Text
  team: Text
  salary: secret[Pay] Int
```

A team's total keeps the label on the sum, and not on the count, which the release needs to apply the threshold:

```una include="program/src/release.una#Total"
--- The total pay of a team, with how many people it covers. The total is secret, the count is not.
pub kind Total
  people: Int
  cents: secret[Pay] Int
```

The only way down from `secret[Pay]` is a policy, and a policy may be declared only in a trusted module: one whose header says `trusted module` and that `ita.una` lists under `trusted`. This one turns a team's total into public text, and says why and for whom:

```una include="program/src/release.una#team_mean"
--- Releases a team's mean pay, rounded down to a hundred, and only for a team of five or more:
--- below that, a mean is too close to one person's pay.
pub policy team_mean
  from secret[Pay] Total
  to public Text
  via mean_of
  purpose "publish mean pay per team in the pay-equity report, never one person's pay"
  owner people_ops
```

Its `via` function is where the threshold and the rounding sit:

```una include="program/src/release.una#mean_of"
--- The threshold of five and the rounding are here and nowhere else. The label checker does not
--- check what this body releases: review does.
mean_of(t: secret[Pay] Total) -> Text
=
  if t.people < 5
    "not reported, fewer than five people"
  else
    "mean {t.cents / t.people / 10000 * 100}"
```

`una report` lists the release with its site, its purpose and its owner, beside the trusted module and its size:

```text include="program/expected/commands/report.txt#L11-L12"
information:
  release.team_mean at src/payroll.una:26:23, purpose "publish mean pay per team in the pay-equity report, never one person's pay", owner people_ops
```

```text include="program/expected/commands/report.txt#L22-L23"
tcb:
  trusted modules: release (24 lines)
```

What makes the form Una's own is that the release is not a function the report is meant to call: it is the only path the checker allows. A line built from a salary any other way, or under a branch on one, is refused, and the release is a declaration that every build report lists.

## The program

```una title="program/src/payroll.una" verified="check, run, test" include="program/src/payroll.una"
module payroll

import release (Total, team_mean)

--- One person on the payroll. The salary, in cents a year, is secret; the name and the team are
--- not.
pub kind Employee
  name: Text
  team: Text
  salary: secret[Pay] Int

--- The total pay of one team, and how many people it covers.
pub total_of(staff: List[Employee], team: Text) -> Total
=
  var people = 0
  var cents: secret[Pay] Int = 0
  for e in staff
    if e.team == team
      people = people + 1
      cents = cents + e.salary
  Total(people: people, cents: cents)

--- The report's line for one team. The only way from a salary to this text is `team_mean`.
pub report_line(staff: List[Employee],
  team: Text
) -> Text = "{team}: {team_mean(total_of(staff, team: team))}"

--- The staff of this run. Every name is invented, and so is every salary.
pub staff() -> List[Employee] = [Employee(name: "Ines Varga", team: "platform", salary: 9120000),
  Employee(name: "Tomas Reyes", team: "platform", salary: 8450000),
  Employee(name: "Aiko Brandt", team: "platform", salary: 10200000),
  Employee(name: "Femi Lund", team: "platform", salary: 7980000),
  Employee(name: "Noor Castel", team: "platform", salary: 8812345),
  Employee(name: "Ravi Moreau", team: "support", salary: 6400000),
  Employee(name: "Elif Nakamura", team: "support", salary: 6650000),
  Employee(name: "Owen Adeyemi", team: "support", salary: 7100000),
  Employee(name: "Sana Petrov", team: "support", salary: 6900000),
  Employee(name: "Lars Okoye", team: "legal", salary: 11500000),
  Employee(name: "Mira Santos", team: "legal", salary: 9900000)
]

pub main() -> Unit
  uses @console: Console[print]
=
  for team in ["platform", "support", "legal", "design"]
    @console.print(report_line(staff(), team: team))

test "a team of five gets its mean, rounded down to a hundred"
  do report_line(staff(), team: "platform")
  expect result == "platform: mean 89100"

test "a team of four is not reported"
  do report_line(staff(), team: "support")
  expect result == "support: not reported, fewer than five people"

test "a team of two is not reported"
  do report_line(staff(), team: "legal")
  expect result == "legal: not reported, fewer than five people"

test "a team with nobody in it is not reported"
  do report_line(staff(), team: "design")
  expect result == "design: not reported, fewer than five people"
```

```una title="program/src/release.una" include="program/src/release.una"
trusted module release

--- The total pay of a team, with how many people it covers. The total is secret, the count is not.
pub kind Total
  people: Int
  cents: secret[Pay] Int

--- Releases a team's mean pay, rounded down to a hundred, and only for a team of five or more:
--- below that, a mean is too close to one person's pay.
pub policy team_mean
  from secret[Pay] Total
  to public Text
  via mean_of
  purpose "publish mean pay per team in the pay-equity report, never one person's pay"
  owner people_ops

--- The threshold of five and the rounding are here and nowhere else. The label checker does not
--- check what this body releases: review does.
mean_of(t: secret[Pay] Total) -> Text
=
  if t.people < 5
    "not reported, fewer than five people"
  else
    "mean {t.cents / t.people / 10000 * 100}"
```

`una run .` prints the report for four teams: one of five people, one of four, one of two, and one with nobody in it:

```text include="program/expected/output.txt"
platform: mean 89100
support: not reported, fewer than five people
legal: not reported, fewer than five people
design: not reported, fewer than five people
```

Points worth reading in it:

- `total_of` declares its running sum `secret[Pay]`, and counts people in a public variable. The count depends only on the team names, which are public, so it stays public.
- `report_line` returns public `Text`. The only part of it computed from a salary is the call of `team_mean`.
- Salaries are in cents a year, and the release prints whole units of money. The real mean of the platform team is 89124.69; the release rounds it down to a hundred, so the report says 89100.
- Every name and every salary is invented.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test payroll "a team of five gets its mean, rounded down to a hundred" ... ok
test payroll "a team of four is not reported" ... ok
test payroll "a team of two is not reported" ... ok
test payroll "a team with nobody in it is not reported" ... ok

4 tests: 4 passed, 0 failed
```

## What is proven, tested and assumed

Most of this entry's guarantees are rules of the label checker, which works by typing; one is an obligation the solver discharges. The threshold is not among them: it is trusted, and kept by review. The "How" column says which is which.

| Claim | Status | How |
| --- | --- | --- |
| No salary reaches the report except through `team_mean` | proven | Typing, the label checker: `print` accepts only public data (U4003, `refused/1`), and only a policy lowers a label. |
| Outside `team_mean`, nothing a salary decides, such as who earns most, reaches public data | proven | Typing, the label checker: a public variable may not be updated under a condition on labeled data (U4001, `refused/2`). |
| A `via` function cannot carry a `requires` clause, which a policy call would never check | proven | Typing: U4005, `refused/3`. |
| The mean never divides by zero | proven | The solver: the one obligation of `una report`, that `t.people` is not zero where `mean_of` divides by it. |
| Every release is listed with its site, purpose and owner | proven | A rule of the build report: `una report`, section `information:`, recorded in `expected/commands/report.txt`. |
| A team of fewer than five people is not reported | not checked | Trusted, kept by review, not proof. The threshold is the comparison `t.people < 5` in `mean_of`, the `via` function of `team_mean`, in the trusted module `release`, which the report counts in `tcb:`. The label checker does not check what a `via` function releases, so a weaker guard such as `t.people < 1` would still compile. |
| The mean is rounded down to a hundred | not checked | Trusted, kept by review, as the threshold: the expression in `mean_of`. |
| A team of five gets its mean, rounded down | tested | The test of the platform team; the run. |
| A team of four is not reported | tested | The test of the support team; the run. |
| A team of two, and a team with nobody in it, are not reported | tested | The tests of the legal and design teams; the run. |
| Each total given to `team_mean` is the honest total of one team, and no two releases differ by one person | not checked | Nothing checks it: `team_mean` accepts any `Total`. In this program its one call is in `report_line`, on a total from `total_of`; a reviewer finds every call in the report's `information:` section (Limits). |
| A mean over five or more people does not single anyone out | assumed | A choice of disclosure policy, not a fact the program establishes (Limits). |

Print each salary beside its name, and the console refuses it: `print` accepts public data only.

```diff include="program..refused/1:src/payroll.una"
--- a/src/payroll.una
+++ b/src/payroll.una
@@ -44,6 +44,8 @@
 =
   for team in ["platform", "support", "legal", "design"]
     @console.print(report_line(staff(), team: team))
+  for e in staff()
+    @console.print("{e.name}: {e.salary}")
 
 test "a team of five gets its mean, rounded down to a hundred"
   do report_line(staff(), team: "platform")
```

```text include="refused/1/expected/rendered.txt"
[U4003] Error: `@console.print` accepts `public` data, and this argument is `secret[Pay]`
    ╭─[ src/payroll.una:48:20 ]
    │
 48 │     @console.print("{e.name}: {e.salary}")
    │                    ───────────┬──────────
    │                               ╰──────────── `@console.print` accepts `public` data, and this argument is `secret[Pay]`
    │
    │ Help 1: repair 1: send `@console.print` only data labeled `public` or lower, or send this value to an operation that accepts `secret[Pay]`
    │
    │ Help 2: repair 2 (escape: trusted; the guarantee then rests on trusted code, whose labels are not checked: a policy releases the data, or a module joins the trusted base; it is listed in the build report and needs review): declassify the value through a policy of a trusted module
    │
    │ Note: run `una explain U4003` for an explanation
────╯
```

Name the best-paid person of a team, and the update of the name is refused: `name` is public, and it would change under a condition on salaries, which would reveal them.

```diff include="program..refused/2:src/payroll.una"
--- a/src/payroll.una
+++ b/src/payroll.una
@@ -24,6 +24,17 @@
 pub report_line(staff: List[Employee],
   team: Text
 ) -> Text = "{team}: {team_mean(total_of(staff, team: team))}"
+
+--- The best-paid person of a team, for a line of the report.
+pub top_earner(staff: List[Employee], team: Text) -> Text
+=
+  var name = "nobody"
+  var best: secret[Pay] Int = 0
+  for e in staff
+    if e.team == team and e.salary > best
+      name = e.name
+      best = e.salary
+  name
 
 --- The staff of this run. Every name is invented, and so is every salary.
 pub staff() -> List[Employee] = [Employee(name: "Ines Varga", team: "platform", salary: 9120000),
```

```text include="refused/2/expected/rendered.txt"
[U4001] Error: `name` is labeled `public`, and this update runs under a `secret[Pay]` condition, which it would reveal
    ╭─[ src/payroll.una:35:14 ]
    │
 35 │       name = e.name
    │              ───┬──
    │                 ╰──── `name` is labeled `public`, and this update runs under a `secret[Pay]` condition, which it would reveal
    │
    │ Note: run `una explain U4001` for an explanation
────╯
```

Move the threshold from the body of `mean_of` into a `requires`, so that the solver would check it at every call, and the release is refused: a policy call never checks a `requires`, so a `via` function may not have one, and must handle every total it is given.

```diff include="program..refused/3:src/release.una"
--- a/src/release.una
+++ b/src/release.una
@@ -17,8 +17,6 @@
 --- The threshold of five and the rounding are here and nowhere else. The label checker does not
 --- check what this body releases: review does.
 mean_of(t: secret[Pay] Total) -> Text
+  requires t.people >= 5
 =
-  if t.people < 5
-    "not reported, fewer than five people"
-  else
-    "mean {t.cents / t.people / 10000 * 100}"
+  "mean {t.cents / t.people / 10000 * 100}"
```

```text include="refused/3/expected/rendered.txt"
[U4005] Error: `via` function `mean_of` of policy `team_mean` has a `requires` clause, which a policy call never checks; remove it and handle every value of the `from` type
    ╭─[ src/release.una:20:3 ]
    │
 20 │   requires t.people >= 5
    │   ───────────┬──────────
    │              ╰──────────── `via` function `mean_of` of policy `team_mean` has a `requires` clause, which a policy call never checks; remove it and handle every value of the `from` type
    │
    │ Note: run `una explain U4005` for an explanation
────╯
```

## What it replaces elsewhere

A threshold for small groups is usually a rule in a reporting tool or a query, a code review that checks the report uses it, and an audit of what was published. Access control keeps salaries away from people, not from the values computed from them: once the report's code may read a salary, nothing stops it from printing one, or the name of whoever earns most. Here the checker follows every value computed from a salary at build time, including through branches, within its model (timing and resource use are outside it), and the one place where pay becomes public is a declaration with a purpose and an owner that the build report lists. The threshold itself is code, as elsewhere, and is reviewed as elsewhere.

## Limits

- **The threshold is trusted.** The checker proves that pay leaves only through `team_mean`. It does not check what `team_mean` releases: a guard of `t.people < 1` would still compile, and so would a body that returns the sum. The threshold is kept by review of `mean_of`, which is why the module is small and why the report counts its lines.
- **The count is trusted too.** `team_mean` accepts any `Total`, and trusts the `people` it carries. Code that built a `Total` with `people: 5` and `cents: 5 * e.salary` would check, and release that salary. What catches it is the report's list of call sites, which a reviewer reads with the policy's purpose.
- **Means can be subtracted.** Any code may call `team_mean` on a team of six and on the same team less one person. Both pass the threshold with honest counts, and the difference of the two means gives that person's pay, to within the rounding. The checker does not see it; the report's list of call sites is where a reviewer does.
- **Five is a policy choice.** That a mean over five or more people singles nobody out is assumed. It does not hold when the five earn the same, or when a reader knows four of the salaries.
- **Reports can be compared.** The same subtraction works across reports: two quarters' means of the same team, one with a person more, give that person's salary. Suppression of one figure does not protect against differences between figures; that needs rules across figures and reports, which this program does not have.
- **Timing and volume are out of the model.** The report states that timing and resource use are outside what the checker follows.
- **Synthetic data.** Every name and salary in the program is invented.
