---
pattern: 1
title: Knuth-Morris-Pratt string search
summary: A log scanner must find every place a signature occurs in each request, overlapping ones included, without going back over the text.
editions: ["0.5"]
codes: [U5001, U5002]
---

# Knuth-Morris-Pratt string search

Every match of a pattern in a text, found in one pass over the text: each fallback loop proven to end, every read of the text and of the table proven inside it, and the matches are tested against a plain search.

## The problem

A web server's access log is scanned for requests that try to leave the web root: a parent directory `../`, the same thing percent-encoded, a request for `/etc/passwd`. A scanner reads millions of lines, so the search must be linear in the text. It must also report every match, overlapping ones included, because `../../../` is three climbs, not one. Comparing the pattern at each position in turn is O(n × m) in the worst case: a pattern such as `aaab` against a text of `a`s compares almost the whole pattern at every position.

## How it works

Knuth-Morris-Pratt reads each character of the text once. It keeps `k`, how many characters of the pattern match the text that ends here. When the next character matches, `k` grows by one. When it does not, the search does not go back in the text: it falls back to a shorter `k`, the longest prefix of the pattern that is also a suffix of what matched, called a border. It repeats until the next character matches or `k` is 0.

The borders depend only on the pattern, so they are computed once, into the failure table: entry `i` is the length of the longest border of the first `i + 1` characters. For `ababcabab` the table is `[0, 0, 1, 2, 0, 1, 2, 3, 4]`. The table is built by the same loop, run on the pattern against itself.

Each step of the text adds at most one to `k`, and each fallback takes at least one from it, so the fallbacks over the whole text are at most n. The search is O(n + m) for a text of n characters and a pattern of m, with O(m) of memory for the table. When a full match is found, `k` falls back to the border of the whole pattern, so overlapping matches are found too.

```mermaid
flowchart TD
    accTitle: The search loop. For each character of the text, while k is above 0 and the next pattern character does not match it, k falls back to the border at k. If it matches, k grows by one. If k reaches the pattern's length, a match is recorded at the current position minus k plus one, and k falls back to the border of the whole pattern
    C["next character of the text"] --> M{"pattern[k] matches it?"}
    M -->|"no, and k above 0"| B["k = border at k"]
    B --> M
    M -->|"yes"| G["k = k + 1"]
    M -->|"no, and k = 0"| C
    G --> F{"k == pattern length?"}
    F -->|"yes"| R["record a match, then k = border at k"]
    F -->|"no"| C
    R --> C
```

Reach for it when the pattern is fixed and the texts are many or long, and when the worst case matters, as it does in a scanner that reads input an attacker writes. For many patterns at once, Aho-Corasick extends the same table to a trie; for a single search in a short text, a comparison at each position is simpler.

## Una's form

The fallback is a loop with a measure: `k` must fall at each turn, and must stay at least 0 ([loops](/learn/loops/)). Both facts come from one function, whose contract says that a border is shorter than what matched:

```una include="program/src/scan.una#border_at"
--- How far the pattern still matches after `matched` of its characters matched and the next one
--- did not: the border the table holds for that prefix. The table's builder makes every border
--- shorter than its prefix; the clamp makes that a fact the verifier sees, and never changes a
--- value the builder wrote.
border_at(borders: List[Int], matched: Int) -> Int
  requires 0 < matched and matched <= borders.len
  ensures 0 <= result and result < matched
=
  when borders.at(index: matched - 1)
    is Some(border) -> if 0 <= border and border < matched then border else 0
    is None -> outside(matched - 1)
```

The verifier does not see that every entry of the table is shorter than its prefix: that is a fact about how the table was built, and a loop forgets the contents of a list ([contracts](/learn/contracts/)). So `border_at` checks it. For a table that `failure_table` built, the check always holds, so the value is passed through; that is tested, by comparing the whole search with a plain one, not proven. An entry that failed the check would be replaced by 0: the search would still end, but it could miss a match.

The read of the table has no default to hide behind. Its `None` arm calls `outside`, a function that `requires false`, so the verifier must prove that the arm is never taken, from the `requires` of `border_at`. The reads of the text and of the pattern at `i` do the same with `skip`. The same idiom guards the reads of [Dijkstra's shortest paths](/patterns/structures-and-algorithms/dijkstra/).

`k` is declared `Nat`, so a loop keeps the fact that it is at least 0. The fallback loop ends when `k` is 0, or when `k` is above the table's length, which never happens, but which lets the verifier prove the precondition of `border_at`, and so the read of the table, from the loop's condition alone:

```una include="program/src/scan.una#find_all:header"
--- Every position of `text` where `pattern` starts, in order, overlapping ones included. Each
--- character of `text` is read once, and the matched length only falls back along the table:
--- O(n + m) for a text of n characters and a pattern of m.
pub find_all(text: List[Text], pattern: List[Text]) -> List[Int]
  requires pattern.len > 0
```

What makes the form Una's own is that the loop that makes KMP fast is the loop whose end must be proven. A table entry that is not shorter than its prefix sends a hand-written KMP into a loop that never ends; here, the contract of `border_at` is what proves the measure falls, and without it the program is refused. A loop that reads one character past the pattern is refused too.

## The program

```una title="program/src/scan.una" verified="check, run, test" include="program/src/scan.una"
module scan

--- What a read outside a list would give. `requires false` holds at no call, so the verifier
--- must prove every arm that calls it unreachable.
outside(index: Int) -> Int
  requires false
=
  index

--- How far the pattern still matches after `matched` of its characters matched and the next one
--- did not: the border the table holds for that prefix. The table's builder makes every border
--- shorter than its prefix; the clamp makes that a fact the verifier sees, and never changes a
--- value the builder wrote.
border_at(borders: List[Int], matched: Int) -> Int
  requires 0 < matched and matched <= borders.len
  ensures 0 <= result and result < matched
=
  when borders.at(index: matched - 1)
    is Some(border) -> if 0 <= border and border < matched then border else 0
    is None -> outside(matched - 1)

--- What a read outside the text or the pattern would do: `requires false`, so the verifier must
--- prove that such a read never happens.
skip(index: Int) -> Unit
  requires false
=
  unit

--- The failure table of `pattern`: for each prefix, the length of its longest border, the
--- longest proper prefix of it that is also a suffix of it.
pub failure_table(pattern: List[Text]) -> List[Int]
  ensures result.len == pattern.len
=
  var borders: List[Int] = pattern.map(each: fn(c) -> 0)
  var k: Nat = 0
  for i in 1..pattern.len - 1
    when pattern.at(index: i)
      is None -> skip(i)
      is Some(here) ->
        for until k == 0 or k > borders.len decreases k
          stop when pattern.at(index: k) == Some(here)
          k = border_at(borders, matched: k)
        if pattern.at(index: k) == Some(here)
          k = k + 1
        edit borders.set(index: i, item: k)
  borders

--- Every position of `text` where `pattern` starts, in order, overlapping ones included. Each
--- character of `text` is read once, and the matched length only falls back along the table:
--- O(n + m) for a text of n characters and a pattern of m.
pub find_all(text: List[Text], pattern: List[Text]) -> List[Int]
  requires pattern.len > 0
=
  const borders = failure_table(pattern)
  var found: List[Int] = []
  var k: Nat = 0
  for i in 0..text.len - 1
    when text.at(index: i)
      is None -> skip(i)
      is Some(here) ->
        for until k == 0 or k > borders.len decreases k
          stop when pattern.at(index: k) == Some(here)
          k = border_at(borders, matched: k)
        if pattern.at(index: k) == Some(here)
          k = k + 1
        if k == pattern.len
          found = found.append(item: i + 1 - k)
          k = border_at(borders, matched: k)
  found

--- One signature the scanner looks for, and what it means.
pub kind Signature
  name: Text
  token: Text

--- The signatures of a request that tries to leave the web root: a parent directory, written
--- plainly or percent-encoded, and a file no request should name.
pub signatures() -> List[Signature] = [Signature(name: "parent directory", token: "../"),
  Signature(name: "encoded parent directory", token: "%2e%2e%2f"),
  Signature(name: "password file", token: "/etc/passwd")
]

--- What the scanner says of one line: each signature found in it, with the columns where it
--- starts, counted from 1.
pub report(number: Int, line: Text) -> List[Text]
=
  const chars = line.chars()
  var out: List[Text] = []
  for signature in signatures()
    const token = signature.token.chars()
    if token.len > 0
      const at = find_all(chars, pattern: token)
      if at.len > 0
        const columns = at.map(each: fn(p) -> p + 1)
        out = out.append(item: "line {number}: {signature.name} at columns {columns}")
  out

--- Requests from one access log.
pub morning_log() -> List[Text] = ["GET /index.html HTTP/1.1",
  "GET /static/../../../etc/passwd HTTP/1.1", "GET /files?name=%2e%2e%2f%2e%2e%2fboot.ini HTTP/1.1",
  "GET /docs/release-notes.html HTTP/1.1", "GET /a/..%2f../b HTTP/1.1"
]

pub main() -> Unit
  uses @console: Console[print]
=
  var number = 0
  var flagged = 0
  const lines = morning_log()
  for line in lines
    number = number + 1
    const said = report(number, line)
    if said.len > 0
      flagged = flagged + 1
    for each in said
      @console.print(each)
  @console.print("{flagged} of {lines.len} requests flagged")

--- Every position where `pattern` starts in `text`, found by comparing at each position in
--- turn: O(n * m), the reference the tests hold `find_all` to.
naive_find(text: List[Text], pattern: List[Text]) -> List[Int]
=
  var found: List[Int] = []
  for start in 0..text.len - pattern.len
    var same = true
    for j in 0..pattern.len - 1
      if text.at(index: start + j) != pattern.at(index: j)
        same = false
    if same
      found = found.append(item: start)
  found

--- The next state of a linear congruential generator, with the constants of the C standard's
--- example `rand`.
next_seed(seed: Nat) -> Nat = (seed * 1103515245 + 12345) mod 2147483648

--- `length` characters, each `a` or `b`, from the generator started at `seed`.
random_text(length: Nat, seed: Nat) -> List[Text]
=
  var out: List[Text] = []
  var state: Nat = seed
  for k in 1..length
    state = next_seed(state)
    out = out.append(item: if (state / 65536) mod 2 == 0 then "a" else "b")
  out

--- How many of `rounds` random texts and patterns `find_all` and `naive_find` agree on.
agreements(rounds: Nat) -> Int
=
  var agreed = 0
  for round in 1..rounds
    const text = random_text(length: 60, seed: round)
    const pattern = random_text(length: 1 + round mod 5, seed: round + 7919)
    if pattern.len > 0
      if find_all(text, pattern) == naive_find(text, pattern)
        agreed = agreed + 1
  agreed

test "the failure table of a pattern with repeats"
  do failure_table("ababcabab".chars())
  expect result == [0, 0, 1, 2, 0, 1, 2, 3, 4]

test "overlapping matches are all found"
  do find_all("aaaaaa".chars(), pattern: "aaa".chars())
  expect result == [0, 1, 2, 3]

test "a pattern longer than the text is found nowhere"
  do find_all("ab".chars(), pattern: "abc".chars())
  expect result == []

test "two hundred random texts give the positions a comparison at each position gives"
  do agreements(rounds: 200)
  expect result == 200

test "a line with no signature says nothing"
  do report(number: 1, line: "GET /index.html HTTP/1.1")
  expect result == []
```

`una run .` scans five requests of one access log:

```text include="program/expected/output.txt"
line 2: parent directory at columns [13, 16, 19]
line 2: password file at columns [21]
line 3: encoded parent directory at columns [17, 26]
line 5: parent directory at columns [13]
3 of 5 requests flagged
```

Points worth reading in it:

- `failure_table` and `find_all` are the same loop: the table is the pattern searched against itself, starting one character in.
- After a full match, `k` falls back to the border of the whole pattern, not to 0, so the three climbs of `../../../` are three matches.
- The text is a `List[Text]` of one character each, from `chars`, so a column is a character, not a byte.
- The fifth request, `/a/..%2f../b`, mixes the two spellings, and the scanner finds only the plain one. A scanner for real traffic decodes a request before it searches it; that step is outside this entry.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test scan "the failure table of a pattern with repeats" ... ok
test scan "overlapping matches are all found" ... ok
test scan "a pattern longer than the text is found nowhere" ... ok
test scan "two hundred random texts give the positions a comparison at each position gives" ... ok
test scan "a line with no signature says nothing" ... ok

5 tests: 5 passed, 0 failed
```

The fourth test draws 200 texts of 60 characters from `a` and `b`, and patterns of one to five characters from the same letters, so matches overlap often, and compares `find_all` with `naive_find`, which compares the pattern at every position.

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| Every fallback loop ends | proven | The `decreases k` measure, from the `ensures` of `border_at` and `k: Nat`. |
| Every read of the table is inside it | proven | The `None` arm calls `outside`; the `requires` of `border_at` holds, from the fallback loop's condition, the `if k == pattern.len` test and `requires pattern.len > 0`. |
| Every read of the text, and of the pattern at `i`, in `find_all` and `failure_table` is inside it | proven | The `None` arms call `skip`, whose `requires false` the verifier proves unreachable. |
| The read of the pattern at `k` is inside it | not checked | It is compared as an `Option`; a read past the end would give `None` and not match. |
| The guard `k > borders.len` never stops a loop | by construction | `k` never passes the pattern's length; it is there for the proof. |
| The table has one entry per pattern character | proven | The `ensures` of `failure_table`. |
| `find_all` finds every match, overlapping ones included, and nothing else | tested | 200 random texts and patterns against `naive_find`; the overlapping test; the run. |
| The table holds the longest borders | tested | The test of `ababcabab`, and through the random test. |
| Each table entry is below its position, so the clamp never changes it | tested | The table test, and the random test's agreement with `naive_find`. |
| The search reads each text character once and is O(n + m) | by construction | Each character adds at most one to `k`, and each fallback takes at least one. Not measured here. |
| The log lines are what a server wrote | assumed | The program holds them; a real scanner reads a file. |

Pass a border through unchecked, and `border_at` no longer proves what the loops need:

```diff include="program..refused/1:src/scan.una"
--- a/src/scan.una
+++ b/src/scan.una
@@ -16,7 +16,7 @@
   ensures 0 <= result and result < matched
 =
   when borders.at(index: matched - 1)
-    is Some(border) -> if 0 <= border and border < matched then border else 0
+    is Some(border) -> border
     is None -> outside(matched - 1)
 
 --- What a read outside the text or the pattern would do: `requires false`, so the verifier must
```

```text include="refused/1/expected/rendered.txt"
[U5001] Error: postcondition of `border_at` is refuted
    ╭─[ src/scan.una:19:24 ]
    │
 16 │   ensures 0 <= result and result < matched
    │           ────────────────┬───────────────
    │                           ╰───────────────── ensures clause
    │
 19 │     is Some(border) -> border
    │                        ───┬──
    │                           ╰──── postcondition of `border_at` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `0 <= result and result < matched` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-3b7f2fb720e1 (postcondition) is refuted: 0 <= result and result < matched
    │
    │ Note 2: counterexample: borders = List#0, borders.len = 1, matched = 1, result = -1
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

Weaken the contract to `result <= matched`, which a border of a whole prefix would meet, and the fallback may not shorten `k`: both loops are refused, because neither measure must fall.

```diff include="program..refused/2:src/scan.una"
--- a/src/scan.una
+++ b/src/scan.una
@@ -13,7 +13,7 @@
 --- value the builder wrote.
 border_at(borders: List[Int], matched: Int) -> Int
   requires 0 < matched and matched <= borders.len
-  ensures 0 <= result and result < matched
+  ensures 0 <= result and result <= matched
 =
   when borders.at(index: matched - 1)
     is Some(border) -> if 0 <= border and border < matched then border else 0
```

```text include="refused/2/expected/rendered.txt"
[U5002] Error: the measure `k` may not decrease in this iteration (the loop forgets every fact about the list `borders` and `k` but the refinements of their types, and the length of `borders` when the loop only `set`s its elements, so the counterexample sets `borders` and `k` freely; guard the use with an `if`, or move the update into a helper with an `edit` parameter whose `ensures` states what the use needs)
    ╭─[ src/scan.una:40:45 ]
    │
 40 │         for until k == 0 or k > borders.len decreases k
    │                                             ────┬────
    │                                                 ╰────── the measure `k` may not decrease in this iteration (the loop forgets every fact about the list `borders` and `k` but the refinements of their types, and the length of `borders` when the loop only `set`s its elements, so the counterexample sets `borders` and `k` freely; guard the use with an `if`, or move the update into a helper with an `edit` parameter whose `ensures` states what the use needs)
    │
    │ Help 1: repair 1: make every iteration that goes on decrease `k`, or end it with `stop`
    │
    │ Help 2: repair 2: choose a measure that each iteration decreases
    │
    │ Note 1: obligation ob-bbede3e523e0 (decreases_step) is unknown: k
    │
    │ Note 2: run `una explain U5002` for an explanation
────╯
[U5002] Error: the measure `k` may not decrease in this iteration (the loop forgets every fact about `k` but the refinements of its type, so the counterexample sets `k` freely; guard the use with an `if`, or move the update into a helper with an `edit` parameter whose `ensures` states what the use needs)
    ╭─[ src/scan.una:61:45 ]
    │
 61 │         for until k == 0 or k > borders.len decreases k
    │                                             ────┬────
    │                                                 ╰────── the measure `k` may not decrease in this iteration (the loop forgets every fact about `k` but the refinements of its type, so the counterexample sets `k` freely; guard the use with an `if`, or move the update into a helper with an `edit` parameter whose `ensures` states what the use needs)
    │
    │ Help 1: repair 1: make every iteration that goes on decrease `k`, or end it with `stop`
    │
    │ Help 2: repair 2: choose a measure that each iteration decreases
    │
    │ Note 1: obligation ob-ff87dd654d21 (decreases_step) is unknown: k
    │
    │ Note 2: run `una explain U5002` for an explanation
────╯
```

Drop `requires pattern.len > 0`, and an empty pattern matches at once with `k` at 0, so the fallback after the match asks for the border of an empty prefix:

```diff include="program..refused/3:src/scan.una"
--- a/src/scan.una
+++ b/src/scan.una
@@ -49,7 +49,6 @@
 --- character of `text` is read once, and the matched length only falls back along the table:
 --- O(n + m) for a text of n characters and a pattern of m.
 pub find_all(text: List[Text], pattern: List[Text]) -> List[Int]
-  requires pattern.len > 0
 =
   const borders = failure_table(pattern)
   var found: List[Int] = []
```

```text include="refused/3/expected/rendered.txt"
[U5002] Error: precondition `0 < k and k <= borders.len` of this call could not be proven (the loop forgets every fact about the list `found` and `k` but the refinements of their types, and the length of `found` when the loop only `set`s its elements, so the counterexample sets `found` and `k` freely; guard the use with an `if`, or move the update into a helper with an `edit` parameter whose `ensures` states what the use needs)
    ╭─[ src/scan.una:67:15 ]
    │
 15 │   requires 0 < matched and matched <= borders.len
    │            ───────────────────┬──────────────────
    │                               ╰──────────────────── requires clause
    │
 67 │           k = border_at(borders, matched: k)
    │               ───────────────┬──────────────
    │                              ╰──────────────── precondition `0 < k and k <= borders.len` of this call could not be proven (the loop forgets every fact about the list `found` and `k` but the refinements of their types, and the length of `found` when the loop only `set`s its elements, so the counterexample sets `found` and `k` freely; guard the use with an `if`, or move the update into a helper with an `edit` parameter whose `ensures` states what the use needs)
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `0 < k and k <= borders.len` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, 0 < k and k <= borders.len) else fail <Variant>`
    │
    │ Note 1: obligation ob-36488b53ee67 (precondition) is unknown: 0 < k and k <= borders.len
    │
    │ Note 2: run `una explain U5002` for an explanation
────╯
```

Build the table one character past the pattern, with `1..pattern.len`, and the read of the pattern at the last `i` has nothing to read:

```diff include="program..refused/4:src/scan.una"
--- a/src/scan.una
+++ b/src/scan.una
@@ -33,7 +33,7 @@
 =
   var borders: List[Int] = pattern.map(each: fn(c) -> 0)
   var k: Nat = 0
-  for i in 1..pattern.len - 1
+  for i in 1..pattern.len
     when pattern.at(index: i)
       is None -> skip(i)
       is Some(here) ->
```

```text include="refused/4/expected/rendered.txt"
[U5001] Error: precondition `false` of this call is refuted
    ╭─[ src/scan.una:38:18 ]
    │
 25 │   requires false
    │            ──┬──
    │              ╰──── requires clause
    │
 38 │       is None -> skip(i)
    │                  ───┬───
    │                     ╰───── precondition `false` of this call is refuted
    │
    │ Note 1: obligation ob-936c505a7e31 (precondition) is refuted: false
    │
    │ Note 2: run `una explain U5001` for an explanation
────╯
```

The second and third are refused as obligations the verifier could not prove (U5002), not as refuted ones with a counterexample: a loop forgets the facts the proof would need, so the verifier cannot tell whether the program is wrong or only unproven. Una refuses both, since an unproven obligation is never passed.

## What it replaces elsewhere

KMP is a classic of textbooks and of bugs. A version written from memory is easily off by one in the table: whether entry `i` is the border of `i` characters or of `i + 1`. A wrong entry need not crash: it makes the fallback stop shortening, and the search hangs on some inputs and not on others, which is a denial of service in a scanner that reads what an attacker writes. Most languages leave that to tests. Here, the end of the loop is an obligation. The table entries themselves are not proven, but `border_at` checks each where it is read: a wrong entry is replaced by 0, so the search still ends, though it could miss a match, which the random test would show.

## Limits

- **Matches are tested, not proven.** The contracts prove that the search ends and reads the table inside its bounds. That the positions it returns are exactly the matches is shown by the random test against `naive_find`, not proven.
- **The clamp.** `border_at` checks that a border is shorter than its prefix, because the verifier cannot see it in a list. For a table that `failure_table` built the check always holds; that is tested, not proven. A list in `una` 0.5.7 keeps no fact about its contents through a loop, so each entry being below its position is not a proof here, and a wrong entry would be replaced by 0, not refused.
- **One read unproven.** The read of the pattern at `k` is compared as an `Option`, so it is safe, but that it is inside the pattern is not proven.
- **One pattern at a time.** The scanner runs the search once per signature. Many signatures call for Aho-Corasick, which this entry does not show.
- **Characters, not bytes.** A `List[Text]` of one character each is simple to read and to report columns in, and costs a list per line. A scanner for raw traffic would search bytes.
- **No decoding.** The scanner searches the request as written. Mixed or double encodings, as in the fifth request, need the request decoded first.
