---
pattern: 1
title: Prototype
summary: New values are made by copying a configured one and changing a few of its fields, and the copy must never change the original.
editions: ["0.5"]
codes: [U2019, U5001]
---

# Prototype

A value is copied by binding it to a `var`, and changed field by field. The original cannot be changed, and every field of the copy still meets its type.

## The problem

A document has a body style: a font, a size, a weight, an indent, the space above a paragraph. The other styles are the body style with a few changes. A quotation is the body in italics and indented; a heading is the body larger and bold, and the four levels of heading follow a scale. Writing each style out in full repeats the font in every one, and a later change of font must then be made everywhere. Copying the body style and changing what differs is shorter, provided that changing the copy never changes the body, and that a copy never ends up with a size the printer does not accept.

## How it works

A prototype is a configured value that new values are copied from: each copy changes the few fields that differ and keeps the rest. A change to the prototype then reaches every value made from it afterwards, and no copy repeats what it shares. The copy must be independent of the original, or a change meant for one style changes another. Reach for it when many values share most of their fields and differ in a few. When a value is put together in steps and must not be used before it is whole, [Builder](/patterns/design/builder/) fits better.

The program copies the body style into a quotation and four headings, and prints the body again at the end:

```mermaid
flowchart LR
    accTitle: The body style is copied by quotation and by heading for levels 1 to 4, each copy changing a few fields, and the body is the same after the copies as before
    B["body: Source Serif 11pt, weight 400, indent 0pt, 6pt above"]
    B -->|"quotation(body)"| Q["italic, indent 22pt, the rest as body"]
    B -->|"heading(body, level: 1)"| H1["29pt, weight 700, 29pt above"]
    B -->|"heading(body, level: 2)"| H2["23pt, weight 700, 23pt above"]
    B -->|"heading(body, level: 3)"| H3["18pt, weight 700, 18pt above"]
    B -->|"heading(body, level: 4)"| H4["14pt, weight 700, 14pt above"]
    B -->|"printed again after the copies"| A["body, after: 11pt, weight 400, indent 0pt, 6pt above"]
```

The textbook form calls a `clone` method and must choose between a shallow and a deep copy; here a copy is the value bound to a new `var`, and there is no clone to write.

## Una's form

Una's values are immutable and have no identity, so there is no `clone` method and nothing to clone deeply or shallowly: a copy is the value itself, bound to a new name. To change the copy, the name is a [`var`](/learn/memory/), and a field of a `var` can be assigned:

```una include="program/src/styles.una#heading"
--- A heading of a level from 1, the largest, to 4: the style it is given, larger, bold and with
--- space above it as tall as its size.
pub heading(base: Style, level: Int in 1..4) -> Style
=
  var style = base
  style.size = scaled(base.size, steps: 5 - level)
  style.weight = bold
  style.space_before = style.size
  style
```

The prototype is `base`, a parameter that is not marked `edit`, so nothing in `heading` can change it; the caller's body style is the same after the call as before it. The fields keep their types after an assignment, refinements included: `size` is a `Points`, a whole number from 6 to 72, and every assignment to it must be proven to stay in range.

```una include="program/src/styles.una#Points"
--- A type size the printer accepts, in points.
pub kind Points = Int in 6..72
```

[Kinds](/learn/kinds/), [contracts](/learn/contracts/) and [memory](/learn/memory/) are the chapters behind this page.

## The program

```una title="program/src/styles.una" verified="check, run, test" include="program/src/styles.una"
module styles

--- A type size the printer accepts, in points.
pub kind Points = Int in 6..72

--- A font weight, from thin to black.
pub kind Weight = Int in 100..900

--- How a paragraph is set.
pub kind Style
  font: Text
  size: Points
  weight: Weight
  italic: Bool
  indent: Nat
  space_before: Nat

--- The style every other style of the document starts from.
const body: Style = Style(font: "Source Serif", size: 11, weight: 400, italic: false, indent: 0,
  space_before: 6
)

--- The largest size the printer accepts.
const largest: Points = 72

--- Bold, for headings.
const bold: Weight = 700

--- A size `steps` steps up a scale whose sizes grow by a quarter at each step (the major
--- third, 5:4), rounded to the nearest point and kept within what the printer accepts.
pub scaled(size: Points, steps: Nat) -> Points
=
  if steps == 0
    size
  else
    const next = min((size * 5 + 2) / 4, b: largest)
    scaled(next, steps: steps - 1)

--- A heading of a level from 1, the largest, to 4: the style it is given, larger, bold and with
--- space above it as tall as its size.
pub heading(base: Style, level: Int in 1..4) -> Style
=
  var style = base
  style.size = scaled(base.size, steps: 5 - level)
  style.weight = bold
  style.space_before = style.size
  style

--- A block quotation: the style it is given, in italics and indented.
pub quotation(base: Style) -> Style
=
  var style = base
  style.italic = true
  style.indent = base.size * 2
  style

--- A style in one line, for a person to read.
pub describe(name: Text, style: Style) -> Text
=
  const slant = if style.italic then " italic" else ""
  "{name}: {style.font} {style.size}pt, weight {style.weight}{slant}, indent {style.indent}pt, {style.space_before}pt above"

pub main() -> Unit
  uses @console: Console[print]
=
  @console.print(describe("body", style: body))
  @console.print(describe("quotation", style: quotation(body)))
  for level in 1..4
    @console.print(describe("heading {level}", style: heading(body, level)))
  @console.print(describe("body, after", style: body))

test "the smallest heading is one step above the body"
  do heading(body, level: 4).size
  expect result == 14

test "a size near the top of the scale stops at the largest the printer accepts"
  do scaled(60, steps: 3)
  expect result == 72

test "a copy that is changed leaves the prototype as it was"
  do [heading(body, level: 1).size, body.size]
  expect result == [29, 11]

test "a quotation keeps the size of the style it starts from"
  do quotation(heading(body, level: 2)).size
  expect result == 23
```

`una run .` prints the body style, a quotation and the four headings made from it, and the body style again at the end:

```text include="program/expected/output.txt"
body: Source Serif 11pt, weight 400, indent 0pt, 6pt above
quotation: Source Serif 11pt, weight 400 italic, indent 22pt, 6pt above
heading 1: Source Serif 29pt, weight 700, indent 0pt, 29pt above
heading 2: Source Serif 23pt, weight 700, indent 0pt, 23pt above
heading 3: Source Serif 18pt, weight 700, indent 0pt, 18pt above
heading 4: Source Serif 14pt, weight 700, indent 0pt, 14pt above
body, after: Source Serif 11pt, weight 400, indent 0pt, 6pt above
```

Three things to read in it:

- The sizes of the headings come from a recurrence, not from a table: each step up the scale multiplies by 5/4 and rounds to the nearest point, so 11 becomes 14, 18, 23 and 29. `scaled` stops at the largest size the printer accepts.
- `quotation(heading(body, level: 2))` copies a copy. Each step starts from the value it is given, and no step can tell whether that value was itself made by copying.
- The last line is the body style after every other style was made from it, and it is unchanged.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test styles "the smallest heading is one step above the body" ... ok
test styles "a size near the top of the scale stops at the largest the printer accepts" ... ok
test styles "a copy that is changed leaves the prototype as it was" ... ok
test styles "a quotation keeps the size of the style it starts from" ... ok

4 tests: 4 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| Changing a copy never changes the prototype | proven | A rule of the checker: only a `var` binding or an `edit` parameter can be assigned, and `base` is neither. |
| Every style made has a size the printer accepts, and a valid weight | proven | The refinements of `Points` and `Weight`, at each assignment and at each step of `scaled`, with the recursive call assumed to keep them. |
| `scaled` ends | not checked | Termination is not checked. It does end: `steps` is a `Nat` and goes down by one at each call. |
| The scale gives the sizes expected for the body size of 11 points | tested | Two tests, and the output. |
| The prototype is unchanged after a copy is changed | tested | One test, besides the rule above. |
| The sizes look right on a page | not checked | A scale of 5:4 is a common choice of typographers, not a fact a tool can check. |

Take away the limit at the top of the scale:

```diff include="program..refused/1:src/styles.una"
--- a/src/styles.una
+++ b/src/styles.una
@@ -33,7 +33,7 @@
   if steps == 0
     size
   else
-    const next = min((size * 5 + 2) / 4, b: largest)
+    const next = (size * 5 + 2) / 4
     scaled(next, steps: steps - 1)
 
 --- A heading of a level from 1, the largest, to 4: the style it is given, larger, bold and with
```

`una check .` answers with [U5001](/docs/errors/U5001/). The counterexample is a size of 58 one step from the end: 58 times 5/4 is 73, which the printer does not accept. The values are the solver's, not those of a run:

```text include="refused/1/expected/rendered.txt"
[U5001] Error: refinement `next in 6..72` is refuted
    ╭─[ src/styles.una:37:12 ]
    │
  4 │ pub kind Points = Int in 6..72
    │                          ──┬──
    │                            ╰──── range
    │
 37 │     scaled(next, steps: steps - 1)
    │            ──┬─
    │              ╰─── refinement `next in 6..72` is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `next in 6..72` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, next in 6..72) else fail <Variant>`
    │
    │ Note 1: obligation ob-0c524125b57f (refinement) is refuted: next in 6..72
    │
    │ Note 2: counterexample: next = 73, size = 58, steps = 1
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

Change the prototype instead of a copy:

```diff include="program..refused/2:src/styles.una"
--- a/src/styles.una
+++ b/src/styles.una
@@ -40,11 +40,10 @@
 --- space above it as tall as its size.
 pub heading(base: Style, level: Int in 1..4) -> Style
 =
-  var style = base
-  style.size = scaled(base.size, steps: 5 - level)
-  style.weight = bold
-  style.space_before = style.size
-  style
+  base.size = scaled(base.size, steps: 5 - level)
+  base.weight = bold
+  base.space_before = base.size
+  base
 
 --- A block quotation: the style it is given, in italics and indented.
 pub quotation(base: Style) -> Style
```

`una check .` answers with [U2019](/docs/errors/U2019/), at each assignment. Its message names the two ways out: a `var` copy, or a parameter marked `edit`, whose every caller would then write `edit` at the call and see that its value changes:

```text include="refused/2/expected/diagnostics.txt"
error U2019 at src/styles.una:43:3: `base` is not editable; declare it `var base`, or the parameter `edit base`
error U2019 at src/styles.una:44:3: `base` is not editable; declare it `var base`, or the parameter `edit base`
error U2019 at src/styles.una:45:3: `base` is not editable; declare it `var base`, or the parameter `edit base`
```

## What it replaces elsewhere

In a language with mutable objects, Prototype is a `clone` method that each class implements, often with a registry of configured instances to clone from. The hard parts are the depth of the copy, since a shallow copy shares the nested objects it should not, and the classes that forget to override `clone`.

In Una neither part exists. A value has no identity, so a copy shares nothing that can change, at any depth, and every kind can be copied without a method. What a copy must satisfy is in the types of its fields, and the verifier checks each change against them.

## Limits

- There is no syntax for a copy with some fields changed in one expression. The copy is a `var` and an assignment per field, so a function that makes a variant of a style is a few lines.
- A refinement can bound each field by itself. A rule that ties two fields together, such as space above a heading being at least its size, would be a `where` clause on the whole kind; this page states none.
- Copies are cheap to write, not necessarily free to run. Whether the backend copies the style at the `var` or only when a field changes is its own choice, and the program's results are the same either way.
