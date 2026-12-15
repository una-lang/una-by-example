---
pattern: 1
title: IBAN check digits
summary: A payment intake must refuse a mistyped bank account number before a payment goes to the wrong account.
editions: ["0.5"]
codes: [U5001]
---

# IBAN check digits

The ISO 13616 check of an International Bank Account Number, computed one character at a time, with the running remainder proven below 97 at every step, each character's value proven from 0 to 35, and every slice of the number proven inside it.

## The problem

A supplier portal takes each payee's IBAN, the international form of a bank account number, as the payee types it. A mistyped digit sends a payment to another account, or to none, and getting the money back takes days. The intake must refuse a number that cannot be right before any payment is made, and tell the operator why: too short, a character that has no place in an IBAN, or check digits that do not match.

## How it works

An IBAN is a two-letter country code, two check digits, and the account number of that country, up to 34 characters in all. The check, from ISO 13616:

1. Move the first four characters, the country and the check digits, to the end.
2. Replace every letter by two digits: A is 10, B is 11, up to Z, 35.
3. Read the result as one number. It must leave 1 when divided by 97.

The number in step 3 has up to about 70 digits, more than any fixed-width integer holds. It does not have to be built: the remainder of a number divided by 97 can be kept as the number is read, one digit at a time, since appending a digit `d` to a number with remainder `r` gives remainder `(r × 10 + d) mod 97`, and a letter, two digits, gives `(r × 100 + v) mod 97`. The remainder never passes 96, and each step is a small multiplication.

The check catches every change of one digit, since 97 is a prime that does not divide any power of 10, and every swap of two neighboring digits. A swap of a letter and a digit is caught too, except for the pairs 1B, 2M and 3X, and some swaps of the last check digit with an account that starts with a letter: those two characters are not neighbors once the first four move to the end. It does not prove that an account exists: a valid IBAN can still be the wrong account.

```mermaid
flowchart LR
    accTitle: check moves the first four characters to the end, then reads each character, turns it into its value, and feeds it into the remainder modulo 97. A character with no value has its position noted, and the reading goes on. At the end, a noted position gives BadCharacter, a remainder of 1 gives Valid and any other gives BadCheck. A code shorter than five characters gives TooShort
    C["code"] -->|"shorter than 5"| T["TooShort"]
    C -->|"move the first four to the end"| M["each character"]
    M -->|"value 0 to 35"| F["r = feed(r, v)"]
    F --> M
    M -->|"no value: note its position, read on"| M
    M -->|"after the last, a position noted"| B["BadCharacter"]
    F -->|"after the last, r == 1"| V["Valid"]
    F -->|"after the last, r is not 1"| K["BadCheck"]
```

Reach for this whenever an identifier carries its own check: IBANs, card numbers (Luhn), ISBNs, national identifiers. The check is cheap and local, so it belongs where the number is typed, before any service is asked.

## Una's form

The remainder and a character's value are refined kinds ([contracts](/learn/contracts/)):

```una include="program/src/intake.una#Remainder..Value"
--- The remainder modulo 97 that the check keeps as it reads.
pub kind Remainder = Int where 0 <= it and it < 97

--- The value of one character of an IBAN: 0 to 9 for a digit, 10 to 35 for a letter A to Z.
pub kind Value = Int where 0 <= it and it < 36
```

One step of the check returns a `Remainder`, so the verifier must prove that every result is from 0 to 96, on both branches:

```una include="program/src/intake.una#feed"
--- The remainder after one more character: a digit adds one decimal digit to the number, a letter
--- two, since its value is from 10 to 35.
feed(r: Remainder,
  v: Value
) -> Remainder = if v < 10 then (r * 10 + v) mod 97 else (r * 100 + v) mod 97
```

The check keeps the remainder in a `var r: Remainder`. A loop forgets what it learned about a `var`, except the refinement of its declared kind ([loops](/learn/loops/)), so declaring the kind is what lets each turn of the loop pass `r` to `feed`. Nothing here depends on what a list holds: the one fact the loop needs is the kind of a single value.

A character's value is where it is found in the alphabet `0` to `9`, `A` to `Z`. `find`'s contract says a match ends inside the text searched, so for a text of one character the position is at most 35:

```una include="program/src/intake.una#value_of"
--- The value of one character, or none if it is not a digit or an upper-case letter. The value
--- is where the character is found in `alphabet`: `find`'s contract places a match of one
--- character before the end, so the value is from 0 to 35.
value_of(c: Text) -> Option[Value]
=
  if c.len != 1
    None
  else
    const at = alphabet.find(text: c)
    when at
      is Some(i) -> Some(i)
      is None -> None
```

What makes the form Una's own is that the arithmetic bound is the type of the remainder: a step that forgot the modulo would let the number grow without limit, and it is refused before it runs, with the values that break it.

## The program

```una title="program/src/intake.una" verified="check, run, test" include="program/src/intake.una"
module intake

--- The remainder modulo 97 that the check keeps as it reads.
pub kind Remainder = Int where 0 <= it and it < 97

--- The value of one character of an IBAN: 0 to 9 for a digit, 10 to 35 for a letter A to Z.
pub kind Value = Int where 0 <= it and it < 36

--- What the check found.
pub kind Verdict = Valid | TooShort | BadCharacter(position: Int) | BadCheck

const alphabet: Text = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"

--- The value of one character, or none if it is not a digit or an upper-case letter. The value
--- is where the character is found in `alphabet`: `find`'s contract places a match of one
--- character before the end, so the value is from 0 to 35.
value_of(c: Text) -> Option[Value]
=
  if c.len != 1
    None
  else
    const at = alphabet.find(text: c)
    when at
      is Some(i) -> Some(i)
      is None -> None

--- The remainder after one more character: a digit adds one decimal digit to the number, a letter
--- two, since its value is from 10 to 35.
feed(r: Remainder,
  v: Value
) -> Remainder = if v < 10 then (r * 10 + v) mod 97 else (r * 100 + v) mod 97

--- Checks an IBAN written without spaces, by ISO 13616: the first four characters, the country
--- and the check digits, move to the end, every letter becomes two digits, and the number must
--- leave 1 when divided by 97. The number is never built: the remainder is kept, one character at a
--- time, so it never passes 96.
pub check(code: Text) -> Verdict
=
  if code.len < 5
    TooShort
  else
    const moved = "{code.slice(start: 4, end: code.len)}{code.slice(start: 0, end: 4)}"
    var r: Remainder = 0
    var bad = -1
    var position = 0
    for c in moved.chars()
      position = position + 1
      when value_of(c)
        is Some(v) ->
          r = feed(r, v: v)
        is None ->
          const typed = (position + 3) mod code.len
          if bad < 0 or typed < bad
            bad = typed
    if bad >= 0
      BadCharacter(position: bad + 1)
    else if r == 1
      Valid
    else
      BadCheck

--- What the intake says of one payee's IBAN.
pub verdict_line(name: Text, code: Text) -> Text
=
  when check(code)
    is Valid -> "{name}: accepted"
    is TooShort -> "{name}: refused, too short to be an IBAN"
    is BadCharacter(position) -> "{name}: refused, character {position} is not a digit or a capital"
    is BadCheck -> "{name}: refused, the check digits do not match; ask the payee again"

--- A payee as the portal holds it.
pub kind Payee
  name: Text
  iban: Text

--- The payees of this run.
pub payees() -> List[Payee] = [Payee(name: "Harbor Lane Studio", iban: "GB82WEST12345698765432"),
  Payee(name: "Ostkamm Werkstatt", iban: "DE66000000000000000042"),
  Payee(name: "Atelier Ruelle", iban: "FR0999999000010000000001X17"),
  Payee(name: "Polder Supplies", iban: "NL51XMPL0000000001"),
  Payee(name: "Polder Supplies", iban: "NL51XMPL0000000010"),
  Payee(name: "Polder Supplies", iban: "NL15XMPL0000000001"),
  Payee(name: "Ostkamm Werkstatt", iban: "de66000000000000000042"),
  Payee(name: "Atelier Ruelle", iban: "FR09")
]

pub main() -> Unit
  uses @console: Console[print]
=
  for payee in payees()
    @console.print(verdict_line(payee.name, code: payee.iban))

--- The IBAN with the character at `position` replaced by `c`.
replaced(code: Text, position: Int, c: Text) -> Text
=
  if 0 <= position and position < code.len
    "{code.slice(start: 0, end: position)}{c}{code.slice(start: position + 1, end: code.len)}"
  else
    code

--- How many of the IBANs made from `code` by changing one digit to another digit `check` refuses.
--- Every such change is a different number, and mod 97 catches every one.
single_digit_errors_caught(code: Text) -> Int
=
  var caught = 0
  for position in 0..code.len - 1
    const here = code.slice(start: position, end: position + 1)
    if position >= 2 and alphabet.slice(start: 0, end: 10).contains_text(part: here)
      for d in 0..9
        const other = "{d}"
        if other != here
          if check(replaced(code, position: position, c: other)) != Valid
            caught = caught + 1
  caught

--- How many digit changes `single_digit_errors_caught` tries on `code`.
single_digit_changes(code: Text) -> Int
=
  var count = 0
  for position in 0..code.len - 1
    const here = code.slice(start: position, end: position + 1)
    if position >= 2 and alphabet.slice(start: 0, end: 10).contains_text(part: here)
      count = count + 9
  count

test "the documentation sample is valid"
  do check("GB82WEST12345698765432")
  expect result == Valid

test "an IBAN made for the example, with computed check digits, is valid"
  do check("FR0999999000010000000001X17")
  expect result == Valid

test "two digits swapped are caught"
  do check("NL51XMPL0000000010")
  expect result == BadCheck

test "a lower-case letter is refused, with its position"
  do check("de66000000000000000042")
  expect result == BadCharacter(position: 1)

test "of several bad characters, the first as typed is reported"
  do check("Gb82WEST1234569876543!")
  expect result == BadCharacter(position: 2)

test "a code shorter than five characters is refused"
  do check("FR09")
  expect result == TooShort

test "every change of one digit to another, at every digit position, is caught"
  do single_digit_errors_caught("GB82WEST12345698765432")
  expect result == 144

test "the sample has 144 changes of one digit to another"
  do single_digit_changes("GB82WEST12345698765432")
  expect result == 144
```

`una run .` checks the IBANs of one afternoon's payees:

```text include="program/expected/output.txt"
Harbor Lane Studio: accepted
Ostkamm Werkstatt: accepted
Atelier Ruelle: accepted
Polder Supplies: accepted
Polder Supplies: refused, the check digits do not match; ask the payee again
Polder Supplies: refused, the check digits do not match; ask the payee again
Ostkamm Werkstatt: refused, character 1 is not a digit or a capital
Atelier Ruelle: refused, too short to be an IBAN
```

Every name and every IBAN here is made for the example. `GB82WEST12345698765432` is the documentation sample of ISO 13616; the others have invented bank codes and accounts, all zeros or an obviously made-up code, with check digits computed for them. None is a real account.

Points worth reading in it:

- The second `NL` line has two digits of the account swapped, and the third has the two check digits swapped. Both are refused by the check.
- The lower-case `de` is refused at its first character. An intake that wanted to be lenient would convert to capitals first; this one tells the operator.
- `BadCharacter` reports the first bad character as typed, counted from 1: the loop reads the moved text, maps each position back, and keeps the smallest.
- The last test changes every digit of the sample, at every position after the country code, to each other digit, 9 changes per position, and checks that `check` refuses all 144; a second test pins that count, so the first cannot pass by trying nothing.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test intake "the documentation sample is valid" ... ok
test intake "an IBAN made for the example, with computed check digits, is valid" ... ok
test intake "two digits swapped are caught" ... ok
test intake "a lower-case letter is refused, with its position" ... ok
test intake "of several bad characters, the first as typed is reported" ... ok
test intake "a code shorter than five characters is refused" ... ok
test intake "every change of one digit to another, at every digit position, is caught" ... ok
test intake "the sample has 144 changes of one digit to another" ... ok

8 tests: 8 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| The running remainder is from 0 to 96 after every character | proven | The refinement of `Remainder`, an obligation at the result of `feed`, on both branches. |
| A character's value is from 0 to 35 | proven | The refinement of `Value`, from `find`'s contract and the one-character guard. |
| Every slice of the code is inside it | proven | The precondition of `slice` at each call: in `check`, from the `code.len < 5` guard; in `replaced`, from its `0 <= position and position < code.len` guard; in the tests' loops, from their ranges over the code. |
| A valid IBAN is accepted, and the three kinds of refusal are reported | tested | The tests and the run. |
| Every change of one digit to another is caught | tested | The last test, on the documentation sample: every digit position, every other digit. It follows from 97 being prime and not dividing 10, which the page states and no tool checks. |
| The country's length and format are right | not checked | The per-country table of ISO 13616 is out of scope. |
| The input is the IBAN without spaces | assumed | The intake's form strips them; the program does not. |

Leave out the modulo on the letter branch, and the remainder of a letter can be in the thousands:

```diff include="program..refused/1:src/intake.una"
--- a/src/intake.una
+++ b/src/intake.una
@@ -26,9 +26,7 @@
 
 --- The remainder after one more character: a digit adds one decimal digit to the number, a letter
 --- two, since its value is from 10 to 35.
-feed(r: Remainder,
-  v: Value
-) -> Remainder = if v < 10 then (r * 10 + v) mod 97 else (r * 100 + v) mod 97
+feed(r: Remainder, v: Value) -> Remainder = if v < 10 then (r * 10 + v) mod 97 else r * 100 + v
 
 --- Checks an IBAN written without spaces, by ISO 13616: the first four characters, the country
 --- and the check digits, move to the end, every letter becomes two digits, and the number must
```

```text include="refused/1/expected/rendered.txt"
[U5001] Error: refinement `0 <= result and result < 97` is refuted
    ╭─[ src/intake.una:29:85 ]
    │
  4 │ pub kind Remainder = Int where 0 <= it and it < 97
    │                                ─────────┬─────────
    │                                         ╰─────────── where clause
    │
 29 │ feed(r: Remainder, v: Value) -> Remainder = if v < 10 then (r * 10 + v) mod 97 else r * 100 + v
    │                                                                                     ─────┬─────
    │                                                                                          ╰─────── refinement `0 <= result and result < 97` is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `0 <= result and result < 97` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, 0 <= result and result < 97) else fail <Variant>`
    │
    │ Note 1: obligation ob-f0e82b1d6ba7 (refinement) is refuted: 0 <= result and result < 97
    │
    │ Note 2: counterexample: r = 28, result = 2810, v = 10
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

Weaken the length guard to 3, and moving the first four characters slices past the end of a code of three:

```diff include="program..refused/2:src/intake.una"
--- a/src/intake.una
+++ b/src/intake.una
@@ -36,7 +36,7 @@
 --- time, so it never passes 96.
 pub check(code: Text) -> Verdict
 =
-  if code.len < 5
+  if code.len < 3
     TooShort
   else
     const moved = "{code.slice(start: 4, end: code.len)}{code.slice(start: 0, end: 4)}"
```

```text include="refused/2/expected/rendered.txt"
[U5001] Error: precondition `0 <= 4 and 4 <= code.len and code.len <= code.len` of this call is refuted
    ╭─[ src/intake.una:42:21 ]
    │
 42 │     const moved = "{code.slice(start: 4, end: code.len)}{code.slice(start: 0, end: 4)}"
    │                     ─────────────────┬─────────────────
    │                                      ╰─────────────────── precondition `0 <= 4 and 4 <= code.len and code.len <= code.len` of this call is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `0 <= 4 and 4 <= code.len and code.len <= code.len` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, 0 <= 4 and 4 <= code.len and code.len <= code.len) else fail <Variant>`
    │
    │ Note 1: obligation ob-59bbad92b02d (precondition) is refuted: 0 <= 4 and 4 <= code.len and code.len <= code.len
    │
    │ Note 2: counterexample: code = Text#0, code.len = 3
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

Drop the one-character guard of `value_of`, and the verifier finds the case the guard was for: an empty text is found at position 0, and `find`'s contract allows a match of an empty text at the very end, position 36, which is not a value:

```diff include="program..refused/3:src/intake.una"
--- a/src/intake.una
+++ b/src/intake.una
@@ -16,13 +16,10 @@
 --- character before the end, so the value is from 0 to 35.
 value_of(c: Text) -> Option[Value]
 =
-  if c.len != 1
-    None
-  else
-    const at = alphabet.find(text: c)
-    when at
-      is Some(i) -> Some(i)
-      is None -> None
+  const at = alphabet.find(text: c)
+  when at
+    is Some(i) -> Some(i)
+    is None -> None
 
 --- The remainder after one more character: a digit adds one decimal digit to the number, a letter
 --- two, since its value is from 10 to 35.
```

```text include="refused/3/expected/rendered.txt"
[U5001] Error: refinement `0 <= i and i < 36` is refuted
    ╭─[ src/intake.una:21:24 ]
    │
  7 │ pub kind Value = Int where 0 <= it and it < 36
    │                            ─────────┬─────────
    │                                     ╰─────────── where clause
    │
 21 │     is Some(i) -> Some(i)
    │                        ┬
    │                        ╰── refinement `0 <= i and i < 36` is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `0 <= i and i < 36` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, 0 <= i and i < 36) else fail <Variant>`
    │
    │ Note 1: obligation ob-bd872c4f8e42 (refinement) is refuted: 0 <= i and i < 36
    │
    │ Note 2: counterexample: at = Some, at.value = 36, c = Text#1, c.len = 0, i = 36
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

The counterexample of the third is a value the contract allows and the implementation never returns, since `find` returns 0 for an empty text. The guard is what lets the verifier rely on the contract alone.

## What it replaces elsewhere

IBAN validation is usually a library call, or the remainder of a big-integer conversion. The step-by-step remainder is the classic way to avoid the big integer, and its bugs are a missing modulo on one branch or a slice of a short input; in most languages the first overflows on long inputs and the second throws. Here both are refused programs, with counterexamples, and the bound of the remainder is a type a reader sees in the signature.

## Limits

- **Valid is not right.** A valid IBAN can be another payee's account; only a confirmation of the payee's name with the bank catches that.
- **No country table.** Each country fixes the length and format of its account numbers. This entry checks only the mod-97 rule.
- **Some errors pass.** The rule catches every single-digit change and every swap of neighboring digits; the swaps of 1B, 2M and 3X, some swaps of the last check digit with a first letter of the account, and some multiple errors, leave the remainder at 1. Those are not tested here.
- **Spaces and case.** The program takes the compact upper-case form. The printed form, in groups of four, needs its spaces removed first.
