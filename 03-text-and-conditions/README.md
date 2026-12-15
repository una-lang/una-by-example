---
learn: "3"
title: Text and conditions
editions: ["0.5"]
codes: [U0006, U0007, U0101, U2001, U5001]
time: 55
builds: The shelf labels of a store, with cleaned SKUs, names cut to fit, sale prices, prices per kilogram and stock notes
prerequisites: ["1", "2"]
template: 2
nav: ["Text", "Working with text", "Conditions: Bool", "Choosing a value: if", "Day-to-day: shelf labels", "Testing it", "Common mistakes", "Exercises", "Recap and reference"]
---

# 3 Text and conditions

Most of what a store's program shows to people is text: a product name, a SKU, a line on a label, a note that says "sold out". And most of what it decides is a question with a yes or no answer: is this product on sale? Is the shelf empty? Does the name fit on the label? This chapter teaches both. You learn how Una writes and builds text, how to clean, search and cut it, how to ask yes-or-no questions with `Bool`, and how to choose between two values with `if`. You end with a program that prints the shelf labels of a store.

## What you'll build

:::build
The shelf labels of a store. The program cleans each SKU, cuts each name to the width of a label, writes the price, the sale price or the price per kilogram, adds a note when a shelf runs low, and asks for a check when a SKU does not look right:

```text include="day-to-day/expected/output.txt"
LAMP-01 | Desk lamp, brass | 19.90
RUG-07 | Wool rug, 120 by 180 cm, | 45.00, now 38.25 (15% off) | only 2 left
COFFEE-05 | Coffee beans, dark roast | 12.50 (25.00 per kg)
DESK-02 | Oak writing desk | 159.00 | sold out
Tea mug, blue: check the SKU "mug 4"
```

You will learn to:

- write texts, with escapes for the characters that need them, and build texts from values with interpolation;
- clean, search, replace and cut texts with the functions every module has, called with a dot;
- ask yes-or-no questions with comparisons and `Bool`, and join them with `and`, `or` and `not`;
- choose between two values with `if … then … else …`;
- read what the checker says when a cut or a division may go wrong, and guard it.
:::

## Why it works this way

Text and conditions are where many programs make quiet mistakes. In some languages, `+` joins a text and a number into a new text without a word, so that `"Total: " + 1 + 2` gives `Total: 12`, where the reader meant 3. A number or an empty text can stand for "no" in a condition, so a slip that tests the amount instead of the rule still runs, and answers the wrong question. A cut of a text at a position past its end stops the program while a customer waits, or quietly gives back less than the code expected.

Una makes each of these a rule that `una check` enforces before the program runs. A text and a number are different types, and nothing turns one into the other unless the code says so, with interpolation. A condition must be a `Bool`, `true` or `false`, and nothing else is read as one. A cut states what it needs, positions inside the text, and the checker proves that every cut in the program gets them, or points at the one that may not, with an example of the text that would break it. `if` is a choice between two values of one type, so every branch gives a value the rest of the code can use.

> [!KEY]
> In Una, a text is a text, a condition is a `Bool`, and a cut of a text is proved to stay inside it before the program runs.

## 3.1 Text

### What a text is

A **text** is a piece of writing that a program holds as a value: a product name, a SKU, a line of a label, a greeting. A text is a sequence of **characters**, in order: letters, digits, spaces, punctuation and symbols. You met texts in [chapter 1](/learn/hello/#s1-4), between double quotes, and the type of a text is `Text`.

Think of a text as the letters on a strip of paper. You can read them, count them, compare two strips, or write a new strip from parts of old ones. But a strip is not a number, even when it shows digits: "02134" on a parcel is a postal code, and nobody adds two postal codes.

A text can hold the characters of any language, `é`, `ü` and `×` included, since Una texts are **Unicode**: the standard that gives a number to every character of every writing system.

### Why a text is not a number

Some values are written in digits but are not amounts: a postal code, a phone number, the digits of a SKU. You never add them, and every character counts, a leading zero included. Keep a postal code as an `Int`, with `const postal_code = 02134`, and `una check .` refuses it:

```text include="steps/01-postal-number/expected/rendered.txt#L1"
[U0007] Error: malformed integer literal `02134`
```

This is the error of [A number with a leading zero](/learn/numbers/#a-number-with-a-leading-zero-u0007) in chapter 2: an `Int` literal never starts with a zero. What this section adds is the way out. A code whose zeros matter is a `Text`, and a text keeps every character:

```una include="steps/02-postal-text/src/delivery.una#main" title="src/delivery.una" verified="check, run"
--- Prints where a parcel goes, with the postal code as a text.
pub main() -> Unit
  uses @console: Console[print]
=
  const postal_code = "02134"
  @console.print("Deliver to {postal_code}")
```

```text include="steps/02-postal-text/expected/output.txt"
Deliver to 02134
```

The rule of thumb: if you compute with it, it is a number; if you only show it, compare it or take it apart, it is a text.

### How to write a text

#### A text literal

A **literal** is a value written out in the code ([section 2.1](/learn/numbers/#s2-1)). A text literal is the characters of the text between double quotes, `"Desk lamp, brass"`, on one line. The quotes are not part of the text: `"LAMP-01"` holds seven characters, from `L` to `1`. Two quotes with nothing between them, `""`, are the **empty text**: a text with no characters at all, as a strip of paper with nothing written on it.

#### Escapes

A few characters cannot be typed between the quotes as they are. A double quote would end the text, and a brace starts an interpolation, as the next part shows. For these, you write an **escape**: a backslash, `\`, followed by one more character, which together stand for one character of the text.

| Write | For |
| --- | --- |
| `\"` | a double quote |
| `\\` | a backslash |
| `\{` and `\}` | a brace |
| `\n` | a new line: what follows starts a new line when the text is printed |
| `\t` | a tab, a wide space that lines up columns |
| `\u{e9}` | the character whose Unicode number is written between the braces, in hexadecimal (base 16), here `é` |

This module prints one text of each form:

```una include="steps/03-literals/src/texts.una" title="src/texts.una" verified="check, run"
module texts

--- Prints one text of each form: plain, empty, and with each escape.
pub main() -> Unit
  uses @console: Console[print]
=
  @console.print("Desk lamp, brass")
  @console.print("Café table, 2 × 1 m")
  @console.print("")
  @console.print("The sign says \"SALE\"")
  @console.print("A backslash: \\")
  @console.print("Braces: \{ and \}")
  @console.print("Aisle 4\nAisle 5")
  @console.print("LAMP-01\t19.90")
  @console.print("Caf\u{e9} table")
```

`una run .` prints:

```text include="steps/03-literals/expected/output.txt"
Desk lamp, brass
Café table, 2 × 1 m

The sign says "SALE"
A backslash: \
Braces: { and }
Aisle 4
Aisle 5
LAMP-01	19.90
Café table
```

Each `print` gives one line of output, except the seventh: `"Aisle 4\nAisle 5"` is one text with a new line inside it, so it prints as two lines. The empty text prints as an empty line. `\u{e9}` gives the same `é` as the one typed in the second line.

#### Putting values into a text: interpolation

You met interpolation in [section 2.1](/learn/numbers/#s2-1): a name or a computation in braces, inside a text, puts its value into the text, as in `"{units} x {sku}"`. Here is the rest of what the braces can hold:

```una include="steps/04-interpolation/src/receipt.una" title="src/receipt.una" verified="check, run"
module receipt

--- The SKU of the desk lamp.
lamp_sku() -> Text = "LAMP-01"

--- Prints the lines of a receipt, each built with interpolation.
pub main() -> Unit
  uses @console: Console[print]
=
  const units = 3
  const unit_cents = 1_990
  const sku = lamp_sku()
  const gift = true
  const copies: U8 = 2
  @console.print("{units} x {sku}")
  @console.print("{units} x {unit_cents} cents = {units * unit_cents} cents")
  @console.print("SKU: {lamp_sku()}")
  @console.print("Gift wrap: {gift}")
  @console.print("Receipts to print: {copies}")
  @console.print("{sku}{sku}")
```

```text include="steps/04-interpolation/expected/output.txt"
3 x LAMP-01
3 x 1990 cents = 5970 cents
SKU: LAMP-01
Gift wrap: true
Receipts to print: 2
LAMP-01LAMP-01
```

Besides a name and a computation, such as `{units * unit_cents}`, the braces can hold:

- a call, such as `{lamp_sku()}`, whose result goes into the text;
- a value of other types than `Int`: a fixed-width type such as `U8` ([section 2.3](/learn/numbers/#s2-3)), which goes in as its decimal digits, as an `Int` does; a `Bool`, as `true` or `false`; and a `Text`, as its characters.

The braces add nothing of their own: `"{sku}{sku}"` is the two texts side by side, with no space between them. A brace you want printed is escaped, `\{` and `\}`, and a text literal cannot stand between the braces, as [How text behaves](#how-text-behaves) says.

#### Joining texts

Interpolation is also how you join texts. To put a SKU, a bar and a name in one text, write `"{sku} | {name}"`. Una has no operator that joins texts: `+` adds numbers only, and `sku + " | "` does not check, as [Joining texts with `+`](#joining-texts-with-u2001) shows.

### The length of a text, and comparing texts

`.len`, written right after a text or a name that holds one, gives the text's **length**: how many characters it has. It is built into the language, and written without parentheses. It has no other form: `sku.len()` and `len(sku)` are both U1001, since neither names a function. `==` asks whether two values are equal, and gives `true` or `false`, which [section 3.3](#s3-3) covers.

```una include="steps/05-lengths/src/lengths.una#main" title="src/lengths.una" verified="check, run"
--- Prints the length of four texts, and compares texts.
pub main() -> Unit
  uses @console: Console[print]
=
  const sku = "LAMP-01"
  const cafe = "Café"
  const empty = ""
  const space = " "
  @console.print("{sku.len} {cafe.len} {empty.len} {space.len}")
  const typed = "lamp-01"
  const escaped = "Caf\u{e9}"
  @console.print("{sku == typed} {cafe == escaped}")
```

```text include="steps/05-lengths/expected/output.txt"
7 4 0 1
false true
```

`"LAMP-01"` has 7 characters, `"Café"` has 4, the empty text has 0, and a text of one space has 1: a space is a character like any other. `"LAMP-01" == "lamp-01"` is `false`, since a capital letter and a small letter are different characters. `"Café" == "Caf\u{e9}"` is `true`: the escape and the typed `é` are the same character, so the two texts are equal.

### How text behaves

- **A text never changes.** Once a text exists, its characters stay as they are. The functions of [section 3.2](#s3-2) that clean or change a text give back a new text, and leave the old one as it was.
- **Lengths count characters, not bytes.** Una stores `é` in two bytes, small units of storage, and `A` in one, but counts each as one character. A few symbols that look like one character on the screen, such as some emoji, are made of several Unicode characters, and count as that many.
- **Equality is exact.** Two texts are equal when they have the same characters in the same order: case, spaces and punctuation all count.
- **A text literal is one line.** A text that is not closed by `"` on its own line is U0004. For a text of several lines, write `\n` where each new line starts.
- **An unknown escape is refused.** `\q` is not an escape, and `una check` reports U0005; a backslash itself is written `\\`.
- **A brace in a text is an interpolation, or escaped.** A `{` that cannot start an interpolation, such as one followed by a quote, and a `}` outside an interpolation, are U0007, with a repair that writes `\{` or `\}`.
- **No text literal inside braces.** The quotes of a literal would end the outer text, so `una check` refuses a literal between the braces of an interpolation. Name the text with `const` first, then put the name in the braces, as [A text inside an interpolation](#a-text-inside-an-interpolation-u0006) shows.

### When to use a text

:::decide
**Which to use:**

| You want to… | Use |
| --- | --- |
| Show words, codes or labels to people | a `Text` |
| Hold digits you never compute with, such as a postal code or a phone number | a `Text`, which keeps every character, leading zeros included |
| Count or compute, such as units or cents | an `Int` ([section 2.2](/learn/numbers/#s2-2)) |
| Build a text from values | interpolation, `"{units} x {sku}"` |
| Put a quote, a backslash, a brace, a new line or a tab in a text | an escape: `\"`, `\\`, `\{`, `\}`, `\n`, `\t` |
:::

### Check yourself: text

A gift receipt is printed by this `main`:

```una include="steps/06-text-check/src/receipt.una#main" title="src/receipt.una"
--- Prints a line of a gift receipt, and two more lines.
pub main() -> Unit
  uses @console: Console[print]
=
  const sku = "RUG-07"
  const units = 2
  const empty = ""
  @console.print("{units} x {sku} \{gift\}")
  @console.print("[{empty}] has {empty.len} characters, {sku} has {sku.len}")
  @console.print("Thank you\nCome again")
```

What does `una run .` print?

:::answer Show the answer
```text include="steps/06-text-check/expected/output.txt"
2 x RUG-07 {gift}
[] has 0 characters, RUG-07 has 6
Thank you
Come again
```

The first line puts `units` and `sku` into the text, and `\{gift\}` writes the braces themselves, so `gift` is printed as a word, not looked up as a name. The second line puts the empty text between the brackets, with nothing in it, and gives the lengths 0 and 6. The third `print` is one text with `\n` inside, so it prints as two lines.
:::

## 3.2 Working with text: the prelude's functions and method calls

### What the prelude's text functions are

Una comes with functions that every module can call without writing them: the **prelude**. Among them are the functions that work on text: remove the spaces around a text, change its letters to capitals, search it, replace a part of it, or cut a piece out of it. Think of the tools on a workbench that every workshop has: you do not make a ruler or scissors yourself, you pick them up.

You call most of them with a dot after the text, as `typed.trim`: that is the same call as `trim(typed)`, written so that it reads from left to right. This way of writing a call is **method syntax**.

### Why programs clean and search text

Texts come from people and from other systems, and they are messy. A SKU typed at the till arrives with a stray space and in small letters, and it does not equal the SKU of the catalog:

```una include="steps/07-messy-sku/src/till.una#main" title="src/till.una" verified="check, run"
--- Compares the SKU typed at the till with the SKU of the catalog.
pub main() -> Unit
  uses @console: Console[print]
=
  const typed = " lamp-01"
  const catalog = "LAMP-01"
  @console.print("[{typed}] and [{catalog}]")
  @console.print("the same SKU: {typed == catalog}")
```

```text include="steps/07-messy-sku/expected/output.txt"
[ lamp-01] and [LAMP-01]
the same SKU: false
```

The brackets show the space at the front of the typed SKU. To a reader both are the lamp; to `==` they are different texts. Before a program can compare such a value, it must clean it: remove the spaces around it and write it in one case. Before it can print a long name on a small label, it must cut it. The prelude's functions do this.

### How to call a function with a dot

Here the same functions are called in each form a call can take:

```una include="steps/08-method-syntax/src/till.una" title="src/till.una" verified="check, run"
module till

--- The SKU as labels print it: without the white space around it, in capital letters.
clean_sku(raw: Text) -> Text = raw.trim.to_upper

--- Calls the same functions in each form a call can take.
pub main() -> Unit
  uses @console: Console[print]
=
  const typed = " lamp-01"
  @console.print("[{trim(typed)}]")
  @console.print("[{typed.trim()}]")
  @console.print("[{typed.trim}]")
  @console.print("[{to_upper(trim(typed))}]")
  @console.print("[{typed.trim.to_upper}]")
  @console.print("[{clean_sku(typed)}] [{typed.clean_sku}]")
  const catalog = "LAMP-01"
  @console.print("the same SKU: {typed.clean_sku == catalog}")
```

```text include="steps/08-method-syntax/expected/output.txt"
[lamp-01]
[lamp-01]
[lamp-01]
[LAMP-01]
[LAMP-01]
[LAMP-01] [LAMP-01]
the same SKU: true
```

#### The plain form: `trim(typed)`

The function's name, then its arguments in parentheses, as in [chapter 1](/learn/hello/#s1-4). `trim` takes one text and gives back the text without the spaces around it.

#### Method syntax: `typed.trim()`

The first argument goes in front, followed by a dot and the function's name; the other arguments, if any, go in the parentheses. `typed.trim()` is exactly the call `trim(typed)`, and `una check` treats the two alike.

#### Without parentheses: `typed.trim`

When the value before the dot is the only argument, you may leave out the empty parentheses. `typed.trim` is the same call again, and this is how the book writes such calls. The methods of the fixed-width integers must keep their parentheses, as `to_int()` does in [section 2.3](/learn/numbers/#s2-3). Without them, `copies.to_int` names the prelude's `to_int` for texts, and the check refuses it.

#### A chain: `typed.trim.to_upper`

Calls written with a dot can follow each other. `typed.trim.to_upper` first trims `typed`, then writes the result in capital letters. A chain reads in the order the work is done; the plain form, `to_upper(trim(typed))`, gives the same text, but is read from the inside out.

#### Your own functions: `typed.clean_sku`

Method syntax works for every function, the ones you write included. `clean_sku` takes a text, so `typed.clean_sku` is the call `clean_sku(typed)`. [Section 6.1](/learn/functions/#s6-1) covers calls in depth.

A call with more arguments keeps their labels inside the parentheses: `sku.starts_with(prefix: "LAMP-")` is `starts_with(sku, prefix: "LAMP-")`, with the value before the dot as the first argument.

### Trimming: `trim`, `trim_start` and `trim_end`

`trim` removes the **white space**, the characters that print as blank space, such as spaces, tabs and new lines, at both ends of a text. `trim_start` removes it at the start only, and `trim_end` at the end only:

```una include="steps/09-trim/src/trimming.una#main" title="src/trimming.una" verified="check, run"
--- Prints what the three trimming functions leave of a few texts.
pub main() -> Unit
  uses @console: Console[print]
=
  const padded = "  oak desk  "
  @console.print("[{padded}]")
  @console.print("[{padded.trim}]")
  @console.print("[{padded.trim_start}]")
  @console.print("[{padded.trim_end}]")
  const typed = "\t RUG-07 \n"
  @console.print("[{typed.trim}]")
  const blank = "   "
  @console.print("[{blank.trim}] has {blank.trim.len} characters")
```

```text include="steps/09-trim/expected/output.txt"
[  oak desk  ]
[oak desk]
[oak desk  ]
[  oak desk]
[RUG-07]
[] has 0 characters
```

The space between `oak` and `desk` stays: trimming touches the ends only. The tab and the new line around `RUG-07` go, as spaces do. A text of spaces alone trims to the empty text, of length 0.

### Changing case: `to_upper` and `to_lower`

`to_upper` writes the letters `a` to `z` as `A` to `Z`, and `to_lower` does the reverse:

```una include="steps/10-case/src/case.una#main" title="src/case.una" verified="check, run"
--- Prints texts written in capital and in small letters.
pub main() -> Unit
  uses @console: Console[print]
=
  const typed = "lamp-01"
  @console.print(typed.to_upper)
  const shouted = "WOOL RUG, Natural"
  @console.print(shouted.to_lower)
  const cafe = "Café crème"
  @console.print("{cafe.to_upper}: {cafe.len} characters, then {cafe.to_upper.len}")
```

```text include="steps/10-case/expected/output.txt"
LAMP-01
wool rug, natural
CAFé CRèME: 10 characters, then 10
```

Only the 26 letters of the English alphabet change: `é` and `è` stay as they are. The rule is the same on every computer, whatever its language settings, and the length of the text never changes.

### Searching: `starts_with`, `ends_with`, `contains_text` and `is_digits`

These four answer a question about a text, with `true` or `false`:

- `t.starts_with(prefix: p)`: whether `t` begins with `p`;
- `t.ends_with(suffix: s)`: whether `t` ends with `s`;
- `t.contains_text(part: p)`: whether `p` appears anywhere in `t`;
- `t.is_digits`: whether every character of `t` is a digit from `0` to `9`.

```una include="steps/11-search/src/search.una#main" title="src/search.una" verified="check, run"
--- Prints what the search functions answer about a SKU and a few typed texts.
pub main() -> Unit
  uses @console: Console[print]
=
  const sku = "COFFEE-05"
  const in_family = sku.starts_with(prefix: "COFFEE-")
  const fifth = sku.ends_with(suffix: "-05")
  const dash = sku.contains_text(part: "-")
  @console.print("starts with COFFEE-: {in_family}, ends with -05: {fifth}, has a dash: {dash}")
  const lower = sku.starts_with(prefix: "coffee-")
  @console.print("starts with coffee-: {lower}")
  const quantity = "0042"
  const typed = "42 "
  const empty = ""
  @console.print("only digits: {quantity.is_digits}, {typed.is_digits}, {empty.is_digits}")
```

```text include="steps/11-search/expected/output.txt"
starts with COFFEE-: true, ends with -05: true, has a dash: true
starts with coffee-: false
only digits: true, false, true
```

The search is exact: `"coffee-"` is not found at the start of `"COFFEE-05"`, since the case differs. `"42 "` is not all digits, because of its space. `is_digits` of the empty text is `true`: it has no character that is not a digit.

Each answer is named with `const` before it is printed, such as `const in_family = sku.starts_with(prefix: "COFFEE-")`, which asks whether the SKU belongs to the coffee family. `fifth` reads the number after the dash: `-05` is the family's fifth product. The call holds a text literal, `"COFFEE-"`, and a text literal cannot stand inside the braces of an interpolation; the name can.

### Replacing: `replace`

`t.replace(pattern: p, by: r)` gives back `t` with every place where `p` appears replaced by `r`, from left to right:

```una include="steps/12-replace/src/names.una#main" title="src/names.una" verified="check, run"
--- Prints a product name and a SKU with parts replaced.
pub main() -> Unit
  uses @console: Console[print]
=
  const name = "Oak desk, oak legs"
  @console.print(name.replace(pattern: "oak", by: "walnut"))
  @console.print(name.replace(pattern: "Oak", by: "Walnut"))
  @console.print(name.replace(pattern: "pine", by: "walnut"))
  const typed = "lamp 01"
  @console.print(typed.replace(pattern: " ", by: "-"))
  const draft = "RUG-07 (draft)"
  @console.print(draft.replace(pattern: " (draft)", by: ""))
```

```text include="steps/12-replace/expected/output.txt"
Oak desk, walnut legs
Walnut desk, oak legs
Oak desk, oak legs
lamp-01
RUG-07
```

The search for the pattern is exact, as for `contains_text`: `"oak"` replaces the small `oak`, and `"Oak"` the capital one. A pattern that does not appear leaves the text as it was. Replacing with the empty text, `by: ""`, removes the pattern.

#### The pattern must not be empty

An empty pattern would appear between every two characters, so `replace` **requires** a pattern of at least one character. A literal pattern, as here, shows its length to the checker. A pattern that comes from a parameter does not, and `una check` refuses the call:

```una include="steps/13-empty-pattern/src/names.una#dashed" title="src/names.una"
--- A name with every `part` replaced by a dash.
dashed(name: Text, part: Text) -> Text = name.replace(pattern: part, by: "-")
```

```text include="steps/13-empty-pattern/expected/rendered.txt#L1-L6,L18"
[U5001] Error: precondition `part.len > 0` of this call is refuted
   ╭─[ src/names.una:4:42 ]
   │
 4 │ dashed(name: Text, part: Text) -> Text = name.replace(pattern: part, by: "-")
   │                                          ──────────────────┬─────────────────
   │                                                            ╰─────────────────── precondition `part.len > 0` of this call is refuted
   │ Note 2: counterexample: part = Text#0, part.len = 0
```

The message names what the call needs, `part.len > 0`, and says that the checker found a case where it does not hold: the call is **refuted**. The **counterexample** on the last line is that case: `part` is a text whose length is 0. `Text#0` stands for "some text"; the checker names it, and the facts after it, here its length, are the ones that matter. The repairs come in [section 3.4](#s3-4), which guards a call with `if`, and in [chapter 5](/learn/contracts/#s5-1), which passes the need on to the callers with `requires`.

### Cutting: `slice`

`t.slice(start: a, end: b)` gives back the characters of `t` from position `a` up to, but not including, position `b`. Positions count characters from 0: in `"COFFEE-05"`, `C` is at position 0, the dash at 6, and the last `5` at 8.

```una include="steps/14-slice/src/cuts.una#main" title="src/cuts.una" verified="check, run"
--- Prints the parts of a SKU, cut out with `slice`.
pub main() -> Unit
  uses @console: Console[print]
=
  const sku = "COFFEE-05"
  @console.print(sku.slice(start: 0, end: 6))
  @console.print(sku.slice(start: 7, end: 9))
  @console.print(sku.slice(start: 7, end: sku.len))
  @console.print("[{sku.slice(start: 3, end: 3)}]")
  @console.print(sku.slice(start: 0, end: sku.len))
```

```text include="steps/14-slice/expected/output.txt"
COFFEE
05
05
[]
COFFEE-05
```

Read the cuts as fences between characters: `start: 0, end: 6` takes the six characters before fence 6, `COFFEE`. `start: 7, end: sku.len` takes everything from position 7 to the end. Equal positions take nothing, the empty text. `start: 0, end: sku.len` takes the whole text. The length of a piece is always `end - start`.

#### A cut must stay inside the text

`slice` requires `0 <= start`, `start <= end` and `end <= t.len`: a cut cannot start before the text, end before it starts, or end past the last character. The checker proves this at every call, before the program runs. Here it can, since `sku` names a literal, whose length the checker knows. For a parameter it cannot, and a label that cuts every name to its first 24 characters does not check:

```una include="steps/15-cut-name/src/labels.una#fit_name" title="src/labels.una"
--- A product name cut to the 24 characters a label has room for.
pub fit_name(name: Text) -> Text = name.slice(start: 0, end: 24)
```

```text include="steps/15-cut-name/expected/rendered.txt#L1-L6,L16"
[U5001] Error: precondition `0 <= 0 and 0 <= 24 and 24 <= name.len` of this call is refuted
   ╭─[ src/labels.una:4:36 ]
   │
 4 │ pub fit_name(name: Text) -> Text = name.slice(start: 0, end: 24)
   │                                    ──────────────┬──────────────
   │                                                  ╰──────────────── precondition `0 <= 0 and 0 <= 24 and 24 <= name.len` of this call is refuted
   │ Note 2: counterexample: name = Text#0, name.len = 0
```

The message writes out what `slice` needs, with the call's own values in place of `start` and `end`: `0 <= 0 and 0 <= 24 and 24 <= name.len`. The counterexample is an empty name, whose length is 0: no 24 characters can be cut from it, and neither from any name shorter than 24. Another language might stop the program here while it runs, or cut less without a word; Una refuses the program and shows the input that would break it. [Section 3.4](#s3-4) fixes `fit_name` with an `if`.

### The text functions at a glance

| Function | Gives | What it needs |
| --- | --- | --- |
| `t.len`, built in, with no parentheses | `Int`, the number of characters | nothing |
| `t.trim`, `t.trim_start`, `t.trim_end` | `Text` without the white space at both ends, the start or the end | nothing |
| `t.to_upper`, `t.to_lower` | `Text` with the letters `a` to `z` changed | nothing |
| `t.starts_with(prefix: p)`, `t.ends_with(suffix: s)`, `t.contains_text(part: p)` | `Bool` | nothing |
| `t.is_digits` | `Bool`, whether every character is a digit | nothing |
| `t.replace(pattern: p, by: r)` | `Text` | `p` is not empty |
| `t.slice(start: a, end: b)` | `Text`, the characters from `a` up to `b` | `0 <= a`, `a <= b`, `b <= t.len` |

The prelude has a few more text functions, whose results are values of later chapters. `split`, `chars` and `bytes` give a **list**, a sequence of values ([chapter 10](/learn/collections/#s10-1)). `find` and `to_int` give an `Option`, a value that may be missing, as when a text holds no number ([chapter 7](/learn/failure/#s7-1)). Every text function of this section is in edition `0.5`, the edition of this chapter's packages.

### A search box

The search box of a store's website matches what a customer types against product names. Customers type in any case, with stray spaces, so the search cleans what they typed and compares in small letters. The module also writes the last part of a product's web address from its name:

```una include="steps/16-search-box/src/search_box.una" title="src/search_box.una" verified="check, run"
module search_box

-- The search box of the store's website: what a customer types, and the product names.

--- What the customer typed, as the search compares it: trimmed, in small letters.
pub tidy(typed: Text) -> Text = typed.trim.to_lower

--- Whether a product name holds what the customer typed, whatever the case of its letters.
pub matches(name: Text, typed: Text) -> Bool = name.to_lower.contains_text(part: tidy(typed))

--- The last part of a product's web address: the name in small letters, without its comma,
--- with a dash for each space.
pub web_name(name: Text) -> Text = name.trim.to_lower.replace(pattern: ",",
  by: ""
).replace(pattern: " ", by: "-")

--- The line the search shows for one product and one search.
pub search_line(name: Text,
  typed: Text
) -> Text = "[{typed}] in {name}: {matches(name, typed: typed)}"

--- Prints four searches, and the web address of a product.
pub main() -> Unit
  uses @console: Console[print]
=
  const lamp = "Desk lamp, Brass"
  const rug = "Wool rug, natural"
  @console.print(search_line(lamp, typed: "LAMP "))
  @console.print(search_line(rug, typed: "LAMP "))
  @console.print(search_line(rug, typed: " wool"))
  @console.print(search_line(lamp, typed: "brass"))
  @console.print("example.invalid/products/{web_name(lamp)}")
```

```text include="steps/16-search-box/expected/output.txt"
[LAMP ] in Desk lamp, Brass: true
[LAMP ] in Wool rug, natural: false
[ wool] in Wool rug, natural: true
[brass] in Desk lamp, Brass: true
example.invalid/products/desk-lamp-brass
```

- **`tidy`** trims what was typed and writes it in small letters, so that `"LAMP "` becomes `"lamp"`.
- **`matches`** writes the name in small letters too, then searches it for the tidied text. Both sides are in one case, so `"brass"` finds `"Brass"`.
- **`web_name`** is a chain of four calls: trim, small letters, remove the comma, then a dash for each space. `"Desk lamp, Brass"` becomes `desk-lamp-brass`.
- **`search_line`** puts the typed text, the name and the answer into one line. The brackets show the stray spaces of what was typed.

Each function does one step, and its name says which, so a reader can check each one alone.

### Which text function to use

:::decide
**Which to use:**

| You want to… | Use |
| --- | --- |
| Remove the stray spaces around a typed value | `trim`, or `trim_start` or `trim_end` for one end |
| Compare texts whatever the case of their letters | `to_lower` (or `to_upper`) on both sides, then `==` |
| Ask whether a text begins, ends with or holds another | `starts_with`, `ends_with`, `contains_text` |
| Change every place where a part appears | `replace`, with a pattern that is not empty |
| Take a piece at known positions | `slice`, with positions the checker can prove |
| Do several of these in a row | a chain: `typed.trim.to_upper` |
:::

### Check yourself: text functions

A product name is typed with stray spaces:

```una include="steps/17-chain-check/src/chains.una#main" title="src/chains.una"
--- Prints a typed product name after a chain of text functions, and two facts about it.
pub main() -> Unit
  uses @console: Console[print]
=
  const typed = "  Wool Rug "
  @console.print(typed.trim.to_lower.replace(pattern: " ", by: "-"))
  const code = typed.trim.to_upper
  const wool = code.starts_with(prefix: "WOOL")
  @console.print("{code.len} {wool}")
```

What does `una run .` print?

:::answer Show the answer
```text include="steps/17-chain-check/expected/output.txt"
wool-rug
8 true
```

The chain runs left to right: `trim` gives `Wool Rug`, `to_lower` gives `wool rug`, and `replace` puts a dash in place of the space. In the second line, `code` is `WOOL RUG`, 8 characters with its inner space, and it starts with `WOOL`.
:::

## 3.3 Conditions: `Bool`

### What a condition is

A **condition** is a question whose answer is yes or no. Is the order over 100.00? Is the address in the country? Does the SKU start with `LAMP-`? Una's type for such answers is `Bool`, and it has exactly two values: `true` for yes, and `false` for no.

Think of a checklist at the packing station: each line is a question, and each gets a tick or a cross, nothing in between. A program asks such questions all the time, and decides what to do from the answers: which price to print, which note to add, whether a parcel ships for free.

You have seen `Bool` values already: `==` gave them in [section 3.1](#s3-1), and `starts_with` in [section 3.2](#s3-2). This section shows how to write conditions, how to join them, and the rules the checker holds them to.

### Why a condition has its own type

In some languages a number can stand for yes or no: 0 means no, and any other number means yes. Then a slip, such as writing the amount where the rule belongs, still runs, and quietly answers the wrong question. In Una a condition must be a `Bool`. Here the rule for free shipping forgets its comparison:

```una include="steps/18-amount-as-condition/src/shipping.una#ships_free" title="src/shipping.una"
--- Whether an order ships for free: 10000 cents of goods or more, to a domestic address.
pub ships_free(cents: Int, domestic: Bool) -> Bool = cents and domestic
```

```text include="steps/18-amount-as-condition/expected/rendered.txt#L1-L6"
[U2001] Error: an operand of `and` must be `Bool`, found `Int`
   ╭─[ src/shipping.una:4:54 ]
   │
 4 │ pub ships_free(cents: Int, domestic: Bool) -> Bool = cents and domestic
   │                                                      ──┬──
   │                                                        ╰──── an operand of `and` must be `Bool`, found `Int`
```

`and` joins two conditions, as this section shows, and `cents` is an `Int`, an amount. The rule meant `cents >= 10_000`, an amount of at least 10000 cents, and the checker says so before the program runs.

### How to write conditions

This module tries each form:

```una include="steps/19-comparisons/src/stock.una" title="src/stock.una" verified="check, run"
module stock

--- Whether a shelf holds any units.
pub in_stock(units: Int) -> Bool = units > 0

--- Prints what comparisons and the operators on `Bool` give.
pub main() -> Unit
  uses @console: Console[print]
=
  const units = 3
  const low = 3
  const domestic = true
  const gift = false
  @console.print("{units == low} {units != low} {units < low} {units <= low} {units > low} {units >= low}")
  @console.print("{domestic and units > 0} {domestic and gift} {gift and units > 5}")
  @console.print("{domestic or gift} {gift or units > 5}")
  @console.print("{not domestic} {not gift}")
  @console.print("{in_stock(units)} {in_stock(0)} {not in_stock(0)}")
  const few = units < 5
  @console.print("few left: {few}")
  @console.print("{units > 1 and units < 5} {units < 1 or units > 5}")
```

```text include="steps/19-comparisons/expected/output.txt"
true false false true false true
true false false
true false
false true
true false true
few left: true
true false
```

#### `true` and `false`

The two values of `Bool` are written `true` and `false`, in small letters. In an interpolation they print as those words.

#### Comparisons

A **comparison** compares two values and gives a `Bool`:

| Operator | True when |
| --- | --- |
| `==` | the two values are equal |
| `!=` | they are not equal |
| `<` | the left one is smaller |
| `<=` | the left one is smaller, or equal |
| `>` | the left one is larger |
| `>=` | the left one is larger, or equal |

`low` is the stock at which the store orders more. With `units` at that mark, 3, the first line of output gives each comparison with `low` in turn: equal, not unequal, not smaller, smaller or equal, not larger, larger or equal.

#### `and`, `or` and `not`

Three operators join conditions into larger ones:

- `a and b` is `true` when both `a` and `b` are `true`;
- `a or b` is `true` when at least one of them is `true`;
- `not a` is `true` when `a` is `false`, and `false` when `a` is `true`.

In the second to fourth lines, `domestic` says that a parcel goes to an address in the country, and `gift` that it is wrapped as a gift: `domestic and gift` is `false`, since the parcel is not a gift, and `domestic or gift` is `true`. `units > 1 and units < 5` asks whether `units` lies between the two: 3 does, so it is `true`. `units < 1 or units > 5` asks whether it lies outside them, and gives `false`. Una has one more such operator, `implies`, used mostly in the contracts of [chapter 5](/learn/contracts/).

#### A function that answers a question

`in_stock(units: Int) -> Bool = units > 0` is a function whose result is a `Bool`. A call of it, `in_stock(0)`, is a condition like any other, and `not in_stock(0)` asks the opposite question. Naming a condition this way, after the question it answers, is how a program keeps a rule in one place.

#### Naming a condition with `const`

`const few = units < 5` names a condition, as `const` names any value ([section 2.1](/learn/numbers/#s2-1)). `few` is a `Bool`, and you can use it wherever a condition goes.

#### The order of operations

When a condition mixes operators, Una works it out in this order: arithmetic first (`*`, `/`, `mod`, then `+` and `-`), then comparisons, then `not`, then `and`, then `or`. So `not units > 5` means `not (units > 5)`, and `a or b and c` means `a or (b and c)`. Parentheses make any order explicit, and a mixed rule is easier to read with them, even where the order would give the same answer.

### Comparing texts

`==` and `!=` work on two values of any one type, texts included. `<` and the other orderings work on `Int`, on the fixed-width types, and on `Text`. Texts are ordered character by character, by each character's Unicode number, which is not quite the order of a dictionary:

```una include="steps/20-text-order/src/order.una#main" title="src/order.una" verified="check, run"
--- Prints how texts compare and order.
pub main() -> Unit
  uses @console: Console[print]
=
  const lamp = "LAMP-01"
  const rug = "RUG-07"
  @console.print("{lamp < rug} {rug < lamp}")
  const small = "lamp-01"
  @console.print("{lamp == small} {lamp < small}")
  const ten = "10"
  const nine = "9"
  @console.print("{ten < nine} {10 < 9}")
  const short = "LAMP"
  const empty = ""
  @console.print("{short < lamp} {empty < short}")
```

```text include="steps/20-text-order/expected/output.txt"
true false
false true
true false
true true
```

- `"LAMP-01" < "RUG-07"` is `true`: the first characters differ, and `L` comes before `R`.
- `"LAMP-01" < "lamp-01"` is `true`: the capital letters `A` to `Z` come before the small letters `a` to `z`.
- `"10" < "9"` is `true`, though 10 is larger than 9: as texts, `1` comes before `9`, and the rest does not matter. Compare amounts as `Int`, never as texts.
- A text that is the start of another comes first, so `"LAMP" < "LAMP-01"`, and the empty text comes before every other text.

### Store rules that give a `Bool`

The rules of a store are full of conditions, so they make good functions. The module `shipping` holds three:

```una include="steps/21-shipping-rules/src/shipping.una" title="src/shipping.una" verified="check, run"
module shipping

--- Whether an order ships for free: 10000 cents of goods or more, to a domestic address.
pub ships_free(cents: Int, domestic: Bool) -> Bool = cents >= 10_000 and domestic

--- Whether the carrier must get a signature: an order over 50000 cents, or a gift over 20000.
pub needs_signature(cents: Int, gift: Bool) -> Bool = cents > 50_000 or (gift and cents > 20_000)

--- Whether a typed SKU looks like one of the store's: a dash, and four characters at least.
pub looks_like_sku(typed: Text) -> Bool = typed.trim.len >= 4 and typed.contains_text(part: "-")

--- Prints the shipping rules for a few orders, and checks two typed SKUs.
pub main() -> Unit
  uses @console: Console[print]
=
  const large = 12_000
  const home = ships_free(large, domestic: true)
  const abroad = ships_free(large, domestic: false)
  @console.print("{large} cents: free at home {home}, free abroad {abroad}")
  const valuable = 30_000
  const gift = needs_signature(valuable, gift: true)
  const plain = needs_signature(valuable, gift: false)
  @console.print("{valuable} cents: a signature as a gift {gift}, otherwise {plain}")
  const small = 2_500
  const pays = not ships_free(small, domestic: true)
  @console.print("{small} cents pays for shipping: {pays}")
  const typed = " lamp-01"
  const word = "lamp"
  @console.print("{looks_like_sku(typed)} {looks_like_sku(word)}")
```

```text include="steps/21-shipping-rules/expected/output.txt"
12000 cents: free at home true, free abroad false
30000 cents: a signature as a gift true, otherwise false
2500 cents pays for shipping: true
true false
```

1. **`cents >= 10_000 and domestic`.** Both parts must hold. `domestic` is already a `Bool`, so it needs no comparison: write `domestic`, not `domestic == true`.
2. **`cents > 50_000 or (gift and cents > 20_000)`.** `and` comes before `or` anyway, but the parentheses make the rule readable at a glance.
3. **`typed.trim.len >= 4 and typed.contains_text(part: "-")`.** A condition on a text, built from the functions of [section 3.2](#s3-2).
4. **`not ships_free(small, domestic: true)`.** `not` turns the answer of a call around: a small order pays for shipping. Each amount is named once, as `small` is, and the printed line reads it from the name, so the text and the call cannot disagree.

Each rule lives in one function, with a name that says which question it answers. When the threshold for free shipping changes, one line changes.

### How conditions behave

#### Comparisons do not chain

In school, `1 <= percent <= 90` means that `percent` lies between 1 and 90. In Una it does not check:

```una include="steps/22-chained/src/shipping.una#fair_discount" title="src/shipping.una"
--- Whether a discount is one the store runs: from 1 to 90 percent off.
pub fair_discount(percent: Int) -> Bool = 1 <= percent <= 90
```

```text include="steps/22-chained/expected/rendered.txt#L1"
[U0101] Error: comparisons cannot be chained; join them with `and`, as in `a < b and b < c`
```

The message gives the repair: two comparisons joined with `and`, `percent >= 1 and percent <= 90`, which no reader can misread.

#### Only values of one type compare

`==` needs two values of the same type. Comparing an `Int` with a `Text`, such as `units == code`, is U2001, "`==` needs operands of one type", never a quiet `false`. The orderings work on numbers and texts only: `true < false` is U2001 too, since a `Bool` has no order.

#### The right side runs only when it is needed

`a and b` works out `a` first. When `a` is `false`, the answer is `false` whatever `b` is, so `b` is not worked out at all. In the same way, `a or b` skips `b` when `a` is `true`. Una relies on this: on the right side of `and`, the checker knows that the left side holds. Here a division by `units` is safe, because it only runs when `units > 0`:

```una include="steps/23-short-circuit/src/packs.una" title="src/packs.una" verified="check, run"
module packs

--- Whether each unit of a pack costs less than 500 cents. An empty pack has no unit, and is
--- not cheap.
pub cheap_each(cents: Int, units: Int) -> Bool = units > 0 and cents / units < 500

--- Prints the answer for three packs.
pub main() -> Unit
  uses @console: Console[print]
=
  @console.print("{cheap_each(900, units: 6)} {cheap_each(900, units: 1)} {cheap_each(900, units: 0)}")
```

```text include="steps/23-short-circuit/expected/output.txt"
true false false
```

For the empty pack, `units > 0` is `false`, so the division never runs, and the answer is `false`. Swap the two sides, and the division comes first, with nothing to say that `units` is not zero:

```text include="steps/24-division-first/expected/rendered.txt#L1-L6,L12"
[U5001] Error: division obligation `units != 0` is refuted
   ╭─[ src/packs.una:5:50 ]
   │
 5 │ pub cheap_each(cents: Int, units: Int) -> Bool = cents / units < 500 and units > 0
   │                                                  ──────┬──────
   │                                                        ╰──────── division obligation `units != 0` is refuted
   │ Note 2: counterexample: units = 0
```

This is the division obligation of [section 2.2](/learn/numbers/#s2-2): the checker must prove that the divisor is not zero, and the counterexample is `units = 0`. Order the parts of a condition so that each one is safe given the ones before it.

### When to use a `Bool`

:::decide
**Which to use:**

| You want to… | Use |
| --- | --- |
| Answer a yes-or-no question | a `Bool`, `true` or `false` |
| Name a rule of the store | a function that gives a `Bool`, named after the question: `ships_free` |
| Require two things at once | `and` |
| Accept either of two things | `or` |
| Ask the opposite question | `not` |
| Test a range | two comparisons joined with `and`, never a chain |
| Guard a step that needs the first part to hold | `and`, with the guarding part on the left |
:::

### Check yourself: conditions

`units` is 3 and `gift` is `true`:

```una include="steps/25-conditions-check/src/rules.una#main" title="src/rules.una"
--- Prints three conditions on the same two values.
pub main() -> Unit
  uses @console: Console[print]
=
  const units = 3
  const gift = true
  @console.print("{not units > 5}")
  @console.print("{not gift or units > 5}")
  @console.print("{units < 2 or units < 5 and gift}")
```

What do the three lines print?

:::answer Show the answer
```text include="steps/25-conditions-check/expected/output.txt"
true
false
true
```

`not` comes after comparisons, so `not units > 5` is `not (units > 5)`: 3 > 5 is `false`, and `not false` is `true`. In the second line `not` applies to `gift` alone: `not gift` is `false`, `units > 5` is `false`, and `false or false` is `false`. In the third, `and` comes before `or`: `units < 5 and gift` is `true`, so the whole is `true`, whatever `units < 2` gives.
:::

## 3.4 Choosing between two values: `if`

### What `if` is

`if` chooses between two values by a condition. Think of a sign at the till: "orders of 100.00 or more ship free; otherwise shipping is 4.90". The clerk checks one fact, and the answer is one of two prices. `if` writes that rule: `if goods >= 10_000 then 0 else 490`.

Two words name its parts:

- the **condition**, after `if`: a `Bool`;
- the **branches**: the value after `then`, which is the answer when the condition is `true`, and the value after `else`, which is the answer when it is `false`.

Only the branch the condition picks is worked out. The other is skipped. An `if` is an **expression**: a piece of code that gives a value, as `2 + 3` or a call does. So an `if` can stand wherever a value goes: as the body of a function, after `const`, as an argument, or as part of a larger expression.

### Why a program chooses

A function without a choice answers every input the same way. Here is a product page that says how many units are left, with one sentence for every case:

```una include="steps/26-no-if/src/shelf.una" title="src/shelf.una" verified="check, run"
module shelf

--- What a product page says about the stock of a product: one sentence for every case.
availability(on_hand: Int) -> Text = "only {on_hand} units left"

--- Prints what the product page says for four stock levels.
pub main() -> Unit
  uses @console: Console[print]
=
  @console.print(availability(0))
  @console.print(availability(1))
  @console.print(availability(3))
  @console.print(availability(40))
```

```text include="steps/26-no-if/expected/output.txt"
only 0 units left
only 1 units left
only 3 units left
only 40 units left
```

Only one line in four reads well. "only 0 units left" should say that the product is out of stock, "only 1 units left" is bad English, and "only 40 units left" makes a full shelf sound scarce. The right sentence depends on the number, and a single text cannot say so. `if` can.

### How to write `if`

The module `choices` has an `if` in each place it can stand, and `main` prints one line for each:

```una include="steps/27-if-forms/src/choices.una" title="src/choices.una" verified="check, run"
module choices

--- Whether a parcel counts as heavy: an `if` as a function's whole body.
weight_class(grams: Int) -> Text = if grams > 2_000 then "heavy" else "light"

--- How soon a parcel arrives, by how far it travels: an `else if` chain.
delivery_time(km: Int) -> Text = if km <= 10 then "same day" else if km <= 300 then "next day" else "three days"

--- The handling fee of an order: a base fee, and a small-order fee below `free_from` cents of
--- goods. An `if` in parentheses, as one part of a sum.
handling(goods: Int) -> Int
=
  const base = 190
  const small_order = 300
  const free_from = 10_000
  base + (if goods >= free_from then 0 else small_order)

--- The box a parcel needs: an `if` over several lines, with a block in each branch.
box_for(grams: Int) -> Text
=
  if grams <= 1_000
    "small box"
  else if grams <= 5_000
    const kilos = (grams + 999) / 1_000
    "medium box for {kilos} kg"
  else
    "large box"

--- Prints one line for each place an `if` can stand.
pub main() -> Unit
  uses @console: Console[print]
=
  @console.print("{weight_class(2_300)}, {weight_class(800)}")
  @console.print("{delivery_time(4)}, {delivery_time(120)}, {delivery_time(900)}")
  @console.print("{handling(4_500)}, {handling(12_000)}")
  @console.print("{box_for(800)}; {box_for(3_200)}; {box_for(9_000)}")
  const units = 1
  const word = if units == 1 then "unit" else "units"
  @console.print("{units} {word}")
  @console.print(if units > 10 then "a bulk order" else "a regular order")
```

```text include="steps/27-if-forms/expected/output.txt"
heavy, light
same day, next day, three days
490, 190
small box; medium box for 4 kg; large box
1 unit
a regular order
```

#### `if … then … else …`

`if grams > 2_000 then "heavy" else "light"` is the whole form: the keyword `if`, the condition, `then` and the value for `true`, `else` and the value for `false`, all on one line. 2300 grams is above 2000, so `weight_class(2_300)` is `"heavy"`; 800 is not, so `weight_class(800)` is `"light"`.

#### More than two cases: `else if`

The value after `else` may be another `if`. `if km <= 10 then "same day" else if km <= 300 then "next day" else "three days"` tries the conditions in order, and the first that holds gives the value. The last `else` takes every case that no condition took, here every distance above 300 km. A chain fits thresholds in order, as here, where each condition takes the distances the one before it left. To pick a name or a number for each of many codes, a table fits better than a chain: [chapter 10](/learn/collections/) shows one.

#### As part of a larger expression: in parentheses

`base + (if goods >= free_from then 0 else small_order)` adds the result of the `if` to the base fee, 190: orders under `free_from`, 10000 cents, pay the small-order fee too. The parentheses are required when an `if` is one part of a larger expression, so that the reader and the checker see where it ends. An order of 4500 cents pays 190 plus 300, and one of 12000 cents pays 190 plus 0.

#### After `const`, and as an argument

`const word = if units == 1 then "unit" else "units"` names the value an `if` gives. `@console.print(if units > 10 then "a bulk order" else "a regular order")` passes it to a call. In both places the `if` is the whole value, so it needs no parentheses.

#### Over several lines: a block in each branch

When a branch needs a step of its own before its value, write the `if` over several lines. `box_for` chooses a box by weight:

```una include="steps/27-if-forms/src/choices.una#box_for" title="src/choices.una"
--- The box a parcel needs: an `if` over several lines, with a block in each branch.
box_for(grams: Int) -> Text
=
  if grams <= 1_000
    "small box"
  else if grams <= 5_000
    const kilos = (grams + 999) / 1_000
    "medium box for {kilos} kg"
  else
    "large box"
```

The form has four rules:

1. **The condition goes on the `if` line, with no `then`.** `if grams <= 1_000` ends the line.
2. **Each branch is indented two spaces** under its `if`, `else if` or `else`, which each stand on a line of their own.
3. **A branch may hold several lines, a block.** Its lines run in order, from the top, and its value is its last line: the lines before it are steps, such as a `const`. The middle branch names `kilos` with `const`, then gives the text. A function's body of several lines works the same way, as [section 6.2](/learn/functions/#s6-2) shows in full.
4. **The whole `if` still gives one value**, so it still has its `else`, and every branch gives the same type.

A `then` at the end of the `if` line, against rule 1, is U0101:

```text include="steps/35-then-at-line-end/expected/rendered.txt#L1"
[U0101] Error: unexpected end of line, expected an expression
```

Remove the `then`, so that the condition ends the line. The diagnostic's repair makes the same edit, and `una fix .` applies it.

Leave out the last `else`, against rule 4, and the check reports U0101 where the `if` ends, at the next declaration:

```text include="steps/36-block-without-else/expected/rendered.txt#L1"
[U0101] Error: unexpected end of block, expected `else`
```

`main` prints the box for 800, 3200 and 9000 grams:

```text include="steps/27-if-forms/expected/output.txt#L4"
small box; medium box for 4 kg; large box
```

3200 grams is above 1000 and not above 5000, so the middle branch runs: it rounds the weight up to 4 started kilograms. `/` drops the fraction ([section 2.2](/learn/numbers/#s2-2)), so adding 999 grams before dividing counts every started kilogram: 3200 plus 999 is 4199, and 4199 / 1000 is 4. Use this form when a branch needs a `const` or would make one line hard to read. Both forms are canonical: `una fmt .` keeps whichever one you wrote.

Una has one more form of `if`, over several lines and with no `else`, which runs its lines only when the condition holds, and `when`, which chooses by the shape of a value. [Chapter 8](/learn/choices/#s8-1) covers every form of `if`, and [section 4.3](/learn/kinds/#s4-3) introduces `when`.

### How `if` behaves

#### Every `if` on one line has its `else`

An `if` gives a value, so it needs one for each answer of its condition. Leave out the `else`:

```text include="steps/28-no-else/expected/rendered.txt#L1-L8"
[U0101] Error: unexpected end of line, expected `else`
   ╭─[ src/choices.una:4:65 ]
   │
 4 │ weight_class(grams: Int) -> Text = if grams > 2_000 then "heavy"
   │                                                                 ┬
   │                                                                 ╰── unexpected end of line, expected `else`
   │
   │ Help: repair 1: an `if` with `then` needs `else`; to fail early, make the rest of the body its `else` branch, as in `if x < 0 then fail Broke else x`, or use the block form, whose `else` block holds the rest
```

The marks point at the end of the line, where `una check` expected `else`. Without it, `weight_class(800)` would have no text to give back. The `Help` line also mentions `fail`, which comes in [chapter 7](/learn/failure/#s7-2), and the block form of [Over several lines](#over-several-lines-a-block-in-each-branch); for an `if` on one line, the repair is the missing `else` and its value.

#### Parentheses around an `if` inside a larger expression

Without its parentheses, the `if` in `handling` does not check:

```text include="steps/29-no-parentheses/expected/rendered.txt#L1-L6"
[U0101] Error: unexpected keyword `if`, expected an expression
    ╭─[ src/choices.una:16:10 ]
    │
 16 │   base + if goods >= free_from then 0 else small_order
    │          ─┬
    │           ╰── unexpected keyword `if`, expected an expression
```

After `base +`, the checker expected a value, and an `if` may only start one in parentheses.

#### Both branches give the same type

The two branches are two possible values of one expression, so they must have one type. A branch that gives a number where the other gives a text is refused:

```text include="steps/30-two-types/expected/rendered.txt#L1-L6"
[U2001] Error: expected `Text`, found `Int`
    ╭─[ src/choices.una:26:47 ]
    │
 26 │   const word = if units == 1 then "unit" else 2
    │                                               ┬
    │                                               ╰── expected `Text`, found `Int`
```

The `then` branch is a `Text`, so the checker expects a `Text` from the `else` branch too, and reports the `Int` it found there. A choice between `"unit"` and `"units"` is a choice between two texts.

#### The condition is a `Bool`

The condition of an `if` follows the rule of [section 3.3](#s3-3): an `Int` or a `Text` is not a condition. `if percent then …` is U2001, as [A number as a condition](#a-number-as-a-condition-u2001) shows.

#### Only the chosen branch runs, and it knows why

The branch that the condition does not pick is never worked out. And inside the branch it picks, the checker knows that the condition holds, as it knew the left side of `and` in [section 3.3](#s3-3). So an `if` can guard a step that would not be safe for every value:

```una include="steps/31-per-unit/src/packs.una#per_unit" title="src/packs.una" verified="check"
--- The price of one unit of a pack, in cents, rounded down, as a shelf label shows it. An empty
--- pack has no unit, so it has no unit price.
per_unit(cents: Int, units: Int) -> Text = if units > 0 then "{cents / units} each" else "no unit"
```

```text include="steps/31-per-unit/expected/output.txt"
150 each, 333 each, no unit
```

In the `then` branch, `units > 0` holds, so the division by `units` is proved safe. For an empty pack, the `else` branch says that there is no unit price, and the division never runs. It does not make up a price: a 0 on a label would read as a free unit.

This repairs the cut of [section 3.2](#s3-2). `fit_name` cuts a name only when it is longer than 24 characters, and gives the name itself otherwise:

```diff include="steps/15-cut-name..steps/32-fit-name:src/labels.una" title="src/labels.una"
--- a/src/labels.una
+++ b/src/labels.una
@@ -1,7 +1,7 @@
 module labels
 
 --- A product name cut to the 24 characters a label has room for.
-pub fit_name(name: Text) -> Text = name.slice(start: 0, end: 24)
+pub fit_name(name: Text) -> Text = if name.len > 24 then name.slice(start: 0, end: 24) else name
 
 --- Prints two names as a label shows them.
 pub main() -> Unit
```

```text include="steps/32-fit-name/expected/output.txt"
[Desk lamp, brass]
[Wool rug, 120 by 180 cm,]
```

In the `then` branch, `name.len > 24`, so `24 <= name.len` holds and the cut is proved. A short name never reaches the cut. [Section 8.3](/learn/choices/#s8-3) shows what else a branch proves.

### Stock messages with `if`

Back to the product page. The module `stock` gives each stock level its own sentence:

:::steps
```una include="steps/33-stock/src/stock.una" title="src/stock.una" verified="check, run"
module stock

--- "unit" or "units", whichever goes with `count`.
pub units_word(count: Int) -> Text = if count == 1 then "unit" else "units"

--- What a product page says about the stock of a product.
pub availability(on_hand: Int) -> Text
=
  const few = "only {on_hand} {units_word(on_hand)} left"
  if on_hand <= 0 then "out of stock" else if on_hand < 5 then few else "in stock"

--- Prints what the product page says for four stock levels.
pub main() -> Unit
  uses @console: Console[print]
=
  @console.print(availability(0))
  @console.print(availability(1))
  @console.print(availability(3))
  @console.print(availability(40))
```

1. **`if count == 1 then "unit" else "units"`.** The one-line form as a function's whole body: the word that goes with a count.
2. **`const few = "only {on_hand} {units_word(on_hand)} left"`.** The long form of a function may name values with `const` before its last line, and the last line is the function's result ([section 6.2](/learn/functions/#s6-2)). Naming the sentence keeps the `if` short.
3. **`if on_hand <= 0 then "out of stock" else if on_hand < 5 then few else "in stock"`.** Three cases, tried in order: an empty shelf, then a shelf with a few units, then every other.
:::

`una run .` prints:

```text include="steps/33-stock/expected/output.txt"
out of stock
only 1 unit left
only 3 units left
in stock
```

Each stock level now gets the sentence that fits it, and the rule for each case is written once, where a reader looks for it.

### When to use `if`

:::decide
**Which to use:**

| You want to… | Use |
| --- | --- |
| Pick one of two values by a condition | `if … then … else …` |
| Pick one of several values, tried in order | `else if`, with a last `else` for the rest |
| Use the choice inside a sum or a comparison | the `if` in parentheses |
| Make a step safe that needs a condition, such as a cut or a division | an `if` whose `then` branch holds the step |
| Answer a yes-or-no question, not choose a value | a `Bool` expression, without `if`: write `units > 0`, not `if units > 0 then true else false` |
| Choose by the variant of a kind | `when` ([section 4.3](/learn/kinds/#s4-3)) |
:::

### Check yourself: `if`

`wrap_fee` prices gift wrapping, and caps the fee with `min` ([section 2.2](/learn/numbers/#s2-2)):

```una include="steps/34-if-check/src/wrapping.una#wrap_fee" title="src/wrapping.una"
--- The gift-wrapping fee of an order: nothing without a gift, 150 cents a unit, 500 at most.
wrap_fee(units: Int, gift: Bool) -> Int = if gift then min(150 * units, b: 500) else 0
```

`main` prints `wrap_fee(2, gift: true)`, `wrap_fee(5, gift: true)` and `wrap_fee(5, gift: false)`, separated by commas. Predict the line.

:::answer Show the answer
```text include="steps/34-if-check/expected/output.txt"
300, 500, 0
```

2 units as a gift cost 150 × 2 = 300, below the cap, so `min` gives 300. 5 units as a gift would cost 750, and `min` caps them at 500. Without a gift, the condition is `false`, the `else` branch gives 0, and the `then` branch is never worked out.
:::

## 3.5 Day-to-day: shelf labels

### What the program must do

Every product on a shelf has a label: its SKU, its name and its price. The labels change every week, as prices change and sales start and end, so the store prints them from its catalog. The data is messy in the usual ways. SKUs arrive with stray spaces and in small letters, some names are longer than the label, and some SKUs are typed wrong. A product sold by weight shows its price per kilogram too, and a shelf that runs low gets a note.

Every section of this chapter has its part:

- the text functions of [section 3.2](#s3-2) clean SKUs and cut names;
- interpolation, from [section 3.1](#s3-1), builds each line;
- `Bool` rules, from [section 3.3](#s3-3), say when a discount is a sale and when a SKU looks right;
- `if`, from [section 3.4](#s3-4), chooses the price, the note and the line, and guards the cut and the division.

The program is one module, `labels`, in a package whose `ita.una` names it as the entry, as in [chapter 1](/learn/hello/#making-the-package).

### Cleaning and checking the SKU

```una include="day-to-day/src/labels.una#clean_sku..valid_sku" title="day-to-day/src/labels.una" caption="the SKU"
--- The SKU as labels print it: without the white space around it, in capital letters.
pub clean_sku(raw: Text) -> Text = raw.trim.to_upper

--- Whether a cleaned SKU looks like one of the store's: at least `shortest` characters, with a
--- dash that is neither the first character nor the last, as in "LAMP-01".
pub valid_sku(sku: Text) -> Bool
=
  const shortest = 4
  const dash = "-"
  const inside = not sku.starts_with(prefix: dash) and not sku.ends_with(suffix: dash)
  sku.len >= shortest and sku.contains_text(part: dash) and inside
```

`clean_sku` is a chain: trim, then capitals. `valid_sku` is the store's rule for a SKU, made of conditions: at least four characters, a dash, and the dash neither first nor last. It names the shortest length and the dash once each, and names the condition on the dash's place, `inside`, so that the last line reads as the rule. `on_sale` names its cap, `most`, the same way.

### The name and the price

```una include="day-to-day/src/labels.una#fit_name..sale_cents" title="day-to-day/src/labels.una" caption="the name and the amounts"
--- A product name cut to the `room` characters a label has for it.
pub fit_name(name: Text) -> Text
=
  const room = 24
  if name.len > room then name.slice(start: 0, end: room) else name

--- Cents as an amount with two decimals: 1990 is "19.90", and a refund of -150 is "-1.50".
pub money(cents: Int) -> Text
=
  const size = if cents < 0 then -cents else cents
  const digits = "{size / 100}.{size mod 100 / 10}{size mod 10}"
  if cents < 0 then "-{digits}" else digits

--- Whether a discount is one the store runs: from 1 percent off up to `most`.
pub on_sale(percent: Int) -> Bool
=
  const most = 90
  percent >= 1 and percent <= most

--- The price after `percent` off, rounded down to a whole cent.
pub sale_cents(cents: Int, percent: Int) -> Int
  requires percent >= 0 and percent <= 100
=
  cents * (100 - percent) / 100
```

`fit_name` is the guarded cut of [section 3.4](#s3-4), with the room on a label named once, `room`, so that the guard and the cut cannot disagree. `money` is the `amount` of [chapter 2's exercise 3](/learn/numbers/#exercise-3-amounts-with-two-decimals). It writes cents with two decimals, using `/` and `mod` from [section 2.2](/learn/numbers/#s2-2): 1205 cents is 12, a point, then the two digits 0 and 5, so `12.05` and never `12.5`. `/` rounds down, toward the smaller number, so those digits are wrong for an amount below zero: -150 / 100 is -2. So `money` takes the digits of the amount without its sign, `size`, and writes a `-` before them for a refund: -150 cents is `-1.50`. Every `Int` gets its right text, so `money` asks nothing of its callers. `on_sale` is the store's rule for a discount, and `sale_cents` takes the discount off, multiplying before it divides, so that 15 percent off 1999 cents gives 1699, rounded down. Its `requires` is a precondition, as on `copies` in [section 2.3](/learn/numbers/#s2-3): a percent runs from 0 to 100, and outside that range the formula gives a price above the regular one, or one below zero.

### The price part of the label

```una include="day-to-day/src/labels.una#per_kilo..price_text" title="day-to-day/src/labels.una" caption="the price part"
--- The price of one kilogram, in cents, rounded down, for a pack of `grams` grams. Only a
--- product sold by weight has one: a product that is not has 0 grams.
pub per_kilo(cents: Int, grams: Int) -> Int
  requires grams > 0
=
  cents * 1000 / grams

--- The price part of a label: the old and the new price during a sale, the price and the price
--- of a kilogram for a product sold by weight, or else the price alone.
pub price_text(cents: Int, percent: Int, grams: Int) -> Text
  requires percent >= 0 and percent <= 100
=
  const regular = money(cents)
  const sale = "{regular}, now {money(sale_cents(cents, percent: percent))} ({percent}% off)"
  if on_sale(percent)
    sale
  else if grams > 0
    "{regular} ({money(per_kilo(cents, grams: grams))} per kg)"
  else
    regular
```

`per_kilo` divides by `grams`, so it requires `grams > 0`, a precondition. Only a product sold by weight has a price per kilogram: a product that is not has 0 grams, and a label that printed 0.00 per kg for it would read as a price.

`price_text` chooses the text of a price with an `else if` chain in the block form of [section 3.4](#s3-4): the sale text when `on_sale(percent)` holds, the price of a kilogram when the product has a weight, and the regular price otherwise. It calls `per_kilo` only in the branch where `grams > 0` holds, and the verifier proves the precondition from that condition, as it proves the cut of `fit_name`. A discount of 95 percent is more likely a typing mistake than a sale, so `on_sale` is `false` for it, and the label shows the regular price. `price_text` hands its percent to `sale_cents`, so it states the same `requires`, and so does `shelf_label`, which hands it on in turn. `una check` proves it where the percent is written: in `main` and in the tests.

### The stock note and the whole label

```una include="day-to-day/src/labels.una#stock_note..shelf_label" title="day-to-day/src/labels.una" caption="the label"
--- A note on the stock left, for a shelf that runs low.
pub stock_note(units: Int) -> Text = if units <= 0 then "sold out" else "only {units} left"

--- The label of one product. A SKU that does not look right gives a line that asks for a check,
--- and a shelf with fewer than `low` units gets a note on its stock.
pub shelf_label(raw: Text, name: Text, cents: Int, percent: Int, grams: Int, units: Int) -> Text
  requires percent >= 0 and percent <= 100
=
  const low = 5
  const sku = clean_sku(raw)
  const line = "{sku} | {fit_name(name)} | {price_text(cents, percent: percent, grams: grams)}"
  const noted = if units < low then "{line} | {stock_note(units)}" else line
  if valid_sku(sku) then noted else "{name}: check the SKU \"{raw}\""
```

`stock_note` gives one of two notes. `shelf_label` names the stock limit once, `low`, and builds the line in three steps: the SKU, the name and the price joined with bars; then the line with its stock note, when fewer than `low` units are left; then a choice between that line and a line that asks for a check, when the SKU does not look right. That last line quotes the SKU as it was typed, with `\"` around it.

### `main`

```una include="day-to-day/src/labels.una#main" title="day-to-day/src/labels.una" verified="check, run"
--- Prints the labels of five products.
pub main() -> Unit
  uses @console: Console[print]
=
  @console.print(shelf_label(" lamp-01", name: "Desk lamp, brass", cents: 1990, percent: 0,
      grams: 0, units: 12
    ))
  @console.print(shelf_label("rug-07 ", name: "Wool rug, 120 by 180 cm, natural", cents: 4500,
      percent: 15, grams: 0, units: 2
    ))
  @console.print(shelf_label("coffee-05", name: "Coffee beans, dark roast", cents: 1250, percent: 0,
      grams: 500, units: 30
    ))
  @console.print(shelf_label("DESK-02", name: "Oak writing desk", cents: 15900, percent: 0,
      grams: 0, units: 0
    ))
  @console.print(shelf_label("mug 4", name: "Tea mug, blue", cents: 650, percent: 0, grams: 0,
      units: 8
    ))
```

Each step prints one label. Every value of a label is an argument of `shelf_label`, labeled after the first, as in [chapter 1](/learn/hello/#parameters-and-labels-at-the-call), so a reader sees which number is the price and which the discount.

### Running it

In the `day-to-day` directory:

```sh
una check .
una run .
```

`una check .` prints nothing: every cut and every division is proved. `una run .` prints the labels shown in [What you'll build](#what-youll-build). The SKUs come out clean, the rug's name is cut to 24 characters, which ends it on a comma, the coffee shows 25.00 per kilogram for a 500 g pack at 12.50, the rug and the desk get their stock notes, and the mug's SKU, `mug 4`, has no dash, so its line asks for a check.

> [!TIP]
> When a function cuts a text at a computed position, or divides by a parameter, write the guard first, then the step inside it. `una check .` tells you at once whether the guard is enough.

### The whole program

The whole file, to read in one piece or to copy:

```una include="day-to-day/src/labels.una" title="day-to-day/src/labels.una" caption="the whole program" verified="check, run, test"
module labels

-- Shelf labels: one line for each product, as the label printer prints it.

--- The SKU as labels print it: without the white space around it, in capital letters.
pub clean_sku(raw: Text) -> Text = raw.trim.to_upper

--- Whether a cleaned SKU looks like one of the store's: at least `shortest` characters, with a
--- dash that is neither the first character nor the last, as in "LAMP-01".
pub valid_sku(sku: Text) -> Bool
=
  const shortest = 4
  const dash = "-"
  const inside = not sku.starts_with(prefix: dash) and not sku.ends_with(suffix: dash)
  sku.len >= shortest and sku.contains_text(part: dash) and inside

--- A product name cut to the `room` characters a label has for it.
pub fit_name(name: Text) -> Text
=
  const room = 24
  if name.len > room then name.slice(start: 0, end: room) else name

--- Cents as an amount with two decimals: 1990 is "19.90", and a refund of -150 is "-1.50".
pub money(cents: Int) -> Text
=
  const size = if cents < 0 then -cents else cents
  const digits = "{size / 100}.{size mod 100 / 10}{size mod 10}"
  if cents < 0 then "-{digits}" else digits

--- Whether a discount is one the store runs: from 1 percent off up to `most`.
pub on_sale(percent: Int) -> Bool
=
  const most = 90
  percent >= 1 and percent <= most

--- The price after `percent` off, rounded down to a whole cent.
pub sale_cents(cents: Int, percent: Int) -> Int
  requires percent >= 0 and percent <= 100
=
  cents * (100 - percent) / 100

--- The price of one kilogram, in cents, rounded down, for a pack of `grams` grams. Only a
--- product sold by weight has one: a product that is not has 0 grams.
pub per_kilo(cents: Int, grams: Int) -> Int
  requires grams > 0
=
  cents * 1000 / grams

--- The price part of a label: the old and the new price during a sale, the price and the price
--- of a kilogram for a product sold by weight, or else the price alone.
pub price_text(cents: Int, percent: Int, grams: Int) -> Text
  requires percent >= 0 and percent <= 100
=
  const regular = money(cents)
  const sale = "{regular}, now {money(sale_cents(cents, percent: percent))} ({percent}% off)"
  if on_sale(percent)
    sale
  else if grams > 0
    "{regular} ({money(per_kilo(cents, grams: grams))} per kg)"
  else
    regular

--- A note on the stock left, for a shelf that runs low.
pub stock_note(units: Int) -> Text = if units <= 0 then "sold out" else "only {units} left"

--- The label of one product. A SKU that does not look right gives a line that asks for a check,
--- and a shelf with fewer than `low` units gets a note on its stock.
pub shelf_label(raw: Text, name: Text, cents: Int, percent: Int, grams: Int, units: Int) -> Text
  requires percent >= 0 and percent <= 100
=
  const low = 5
  const sku = clean_sku(raw)
  const line = "{sku} | {fit_name(name)} | {price_text(cents, percent: percent, grams: grams)}"
  const noted = if units < low then "{line} | {stock_note(units)}" else line
  if valid_sku(sku) then noted else "{name}: check the SKU \"{raw}\""

--- Prints the labels of five products.
pub main() -> Unit
  uses @console: Console[print]
=
  @console.print(shelf_label(" lamp-01", name: "Desk lamp, brass", cents: 1990, percent: 0,
      grams: 0, units: 12
    ))
  @console.print(shelf_label("rug-07 ", name: "Wool rug, 120 by 180 cm, natural", cents: 4500,
      percent: 15, grams: 0, units: 2
    ))
  @console.print(shelf_label("coffee-05", name: "Coffee beans, dark roast", cents: 1250, percent: 0,
      grams: 500, units: 30
    ))
  @console.print(shelf_label("DESK-02", name: "Oak writing desk", cents: 15900, percent: 0,
      grams: 0, units: 0
    ))
  @console.print(shelf_label("mug 4", name: "Tea mug, blue", cents: 650, percent: 0, grams: 0,
      units: 8
    ))

test "a SKU loses its spaces and is written in capitals"
  do clean_sku("  lamp-01 ")
  expect result == "LAMP-01"

test "a SKU with a dash inside it looks right"
  do valid_sku("RUG-07")
  expect result

test "a SKU without a dash does not"
  do valid_sku("MUG 4")
  expect not result

test "a SKU that ends with its dash does not either"
  do valid_sku("LAMP-")
  expect not result

test "a SKU that starts with its dash does not either"
  do valid_sku("-LAMP01")
  expect not result

test "a SKU shorter than four characters does not either"
  do valid_sku("A-1")
  expect not result

test "a long name is cut to 24 characters"
  do fit_name("Wool rug, 120 by 180 cm, natural")
  expect result.len == 24

test "a short name is kept as it is"
  do fit_name("Desk lamp, brass")
  expect result == "Desk lamp, brass"

test "an amount keeps the zero of its cents"
  do money(1205)
  expect result == "12.05"

test "a refund keeps its sign and its cents"
  do money(-150)
  expect result == "-1.50"

test "a discount over 90 percent is not a sale"
  do on_sale(95)
  expect not result

test "a discount rounds down to a whole cent"
  do sale_cents(1999, percent: 15)
  expect result == 1699

test "a product not sold by weight shows its price alone"
  do price_text(1990, percent: 0, grams: 0)
  expect result == "19.90"

test "a product sold by weight shows the price of a kilogram"
  do price_text(1250, percent: 0, grams: 500)
  expect result == "12.50 (25.00 per kg)"

test "a sale shows the old and the new price"
  do price_text(4500, percent: 15, grams: 0)
  expect result == "45.00, now 38.25 (15% off)"

test "an empty shelf is sold out"
  do stock_note(0)
  expect result == "sold out"

test "a SKU that does not look right asks for a check"
  do shelf_label("mug 4", name: "Tea mug", cents: 650, percent: 0, grams: 0, units: 8)
  expect result == "Tea mug: check the SKU \"mug 4\""
```

## 3.6 Testing it

### Tests for each rule

Every function of the program but `main` gives back a value and prints nothing, so each one can have tests, in the form of [section 1.7](/learn/hello/#s1-7): `do` a call, then `expect` what must hold. The tests aim at the edges, where values go wrong:

```una include="day-to-day/src/labels.una#L97-L119" title="day-to-day/src/labels.una" caption="the first six tests"
test "a SKU loses its spaces and is written in capitals"
  do clean_sku("  lamp-01 ")
  expect result == "LAMP-01"

test "a SKU with a dash inside it looks right"
  do valid_sku("RUG-07")
  expect result

test "a SKU without a dash does not"
  do valid_sku("MUG 4")
  expect not result

test "a SKU that ends with its dash does not either"
  do valid_sku("LAMP-")
  expect not result

test "a SKU that starts with its dash does not either"
  do valid_sku("-LAMP01")
  expect not result

test "a SKU shorter than four characters does not either"
  do valid_sku("A-1")
  expect not result
```

- "a SKU loses its spaces and is written in capitals" gives `clean_sku` a value with spaces at both ends.
- The five tests of `valid_sku` cover a right SKU and four wrong ones, one for each way the rule can fail: no dash, a dash at the end, a dash at the start, and fewer than four characters.
- "a long name is cut to 24 characters" checks the length of the result, `result.len`, not its text: the width is what matters.

The other tests cover the rest: a price whose cents are under ten, a refund, a discount over 90 percent, the rounding of a sale, a product not sold by weight and one that is, a sale's price text, an empty shelf, and a label for a SKU that does not look right.

### `expect` takes a condition

The line after `expect` is a condition, a `Bool`, and the test passes when it is `true`. `expect result == "LAMP-01"` is a comparison, as in [chapter 1](/learn/hello/#s1-7). When the function itself gives a `Bool`, the result is already the condition: `expect result` says that `valid_sku("RUG-07")` must be `true`, and `expect not result` that `valid_sku("MUG 4")` must be `false`. Write them this way, not `expect result == true`, as you write `domestic` and not `domestic == true`.

### Running the tests

In the `day-to-day` directory, `una test .` prints:

```text include="day-to-day/expected/commands/test.txt#L2-L20"
test labels "a SKU loses its spaces and is written in capitals" ... ok
test labels "a SKU with a dash inside it looks right" ... ok
test labels "a SKU without a dash does not" ... ok
test labels "a SKU that ends with its dash does not either" ... ok
test labels "a SKU that starts with its dash does not either" ... ok
test labels "a SKU shorter than four characters does not either" ... ok
test labels "a long name is cut to 24 characters" ... ok
test labels "a short name is kept as it is" ... ok
test labels "an amount keeps the zero of its cents" ... ok
test labels "a refund keeps its sign and its cents" ... ok
test labels "a discount over 90 percent is not a sale" ... ok
test labels "a discount rounds down to a whole cent" ... ok
test labels "a product not sold by weight shows its price alone" ... ok
test labels "a product sold by weight shows the price of a kilogram" ... ok
test labels "a sale shows the old and the new price" ... ok
test labels "an empty shelf is sold out" ... ok
test labels "a SKU that does not look right asks for a check" ... ok

17 tests: 17 passed, 0 failed
```

## 3.7 Common mistakes

Each mistake is a small change to `day-to-day/src/labels.una`, followed by what `una check .` reports.

### Joining texts with `+` (U2001)

:::mistake
Build the start of the label with `+`, as some languages allow:

```diff include="day-to-day..mistakes/1:src/labels.una" context="1"
--- a/src/labels.una
+++ b/src/labels.una
@@ -72,3 +72,3 @@
   const sku = clean_sku(raw)
-  const line = "{sku} | {fit_name(name)} | {price_text(cents, percent: percent, grams: grams)}"
+  const line = sku + " | " + fit_name(name)
   const noted = if units < low then "{line} | {stock_note(units)}" else line
```

```text include="mistakes/1/expected/rendered.txt#L1-L9"
[U2001] Error: an operand of `+` must be `Int`, found `Text`
    ╭─[ src/labels.una:73:16 ]
    │
 73 │   const line = sku + " | " + fit_name(name)
    │                ─┬─
    │                 ╰─── an operand of `+` must be `Int`, found `Text`
    │
    │ Note: run `una explain U2001` for an explanation
────╯
```

*Why:* `+` adds numbers, and a text is not a number; Una turns neither into the other. The check reports each text that `+` is given, three times here, and a fourth diagnostic follows from them: `+` gives an `Int`, so `line` is an `Int`, and the `if` on the next line cannot choose between a text and it. One mistake, four diagnostics, and one fix removes them all.

*Fix:* join texts with interpolation, `"{sku} | {fit_name(name)} | …"`. See [U2001](/docs/errors/U2001/).
:::

### A text inside an interpolation (U0006)

:::mistake
Print a label through an interpolation, with its arguments written in place:

```diff include="day-to-day..mistakes/2:src/labels.una" context="1"
--- a/src/labels.una
+++ b/src/labels.una
@@ -89,5 +89,3 @@
     ))
-  @console.print(shelf_label("DESK-02", name: "Oak writing desk", cents: 15900, percent: 0,
-      grams: 0, units: 0
-    ))
+  @console.print("{shelf_label("DESK-02", name: "Oak writing desk", cents: 15900, percent: 0, grams: 0, units: 0)}")
   @console.print(shelf_label("mug 4", name: "Tea mug, blue", cents: 650, percent: 0, grams: 0,
```

```text include="mistakes/2/expected/rendered.txt#L1-L9"
[U0006] Error: text literal inside interpolation; bind it with `const` and interpolate the name
    ╭─[ src/labels.una:90:32 ]
    │
 90 │   @console.print("{shelf_label("DESK-02", name: "Oak writing desk", cents: 15900, percent: 0, grams: 0, units: 0)}")
    │                                ────┬────
    │                                    ╰────── text literal inside interpolation; bind it with `const` and interpolate the name
    │
    │ Note: run `una explain U0006` for an explanation
────╯
```

*Why:* the braces of an interpolation cannot hold a text literal, since its quotes would end the outer text. The check reports each of the two literals, `"DESK-02"` and `"Oak writing desk"`, and the message says how to repair it.

*Fix:* the braces add nothing here, so print the label itself, `@console.print(shelf_label("DESK-02", …))`. Where a text must go into braces, name it with `const` first and put the name there. See [U0006](/docs/errors/U0006/).
:::

### A number as a condition (U2001)

:::mistake
Test the discount itself, as if a number could be true:

```diff include="day-to-day..mistakes/3:src/labels.una" context="1"
--- a/src/labels.una
+++ b/src/labels.una
@@ -55,3 +55,3 @@
   const sale = "{regular}, now {money(sale_cents(cents, percent: percent))} ({percent}% off)"
-  if on_sale(percent)
+  if percent
     sale
```

```text include="mistakes/3/expected/rendered.txt#L1-L6"
[U2001] Error: the condition of `if` must be `Bool`, found `Int`
    ╭─[ src/labels.una:56:6 ]
    │
 56 │   if percent
    │      ───┬───
    │         ╰───── the condition of `if` must be `Bool`, found `Int`
```

*Why:* the condition of an `if` must be a `Bool`. An `Int` is never true or false in Una, not even 0. The message names the place, the condition of `if`, the type it needs, and the type it found.

*Fix:* say the rule: `if on_sale(percent)`, or `if percent > 0` for any discount at all. See [U2001](/docs/errors/U2001/).
:::

### A chained comparison (U0101)

:::mistake
Write the store's rule for a discount as a chain, as in school:

```diff include="day-to-day..mistakes/4:src/labels.una" context="1"
--- a/src/labels.una
+++ b/src/labels.una
@@ -33,3 +33,3 @@
   const most = 90
-  percent >= 1 and percent <= most
+  1 <= percent <= most
 
```

```text include="mistakes/4/expected/rendered.txt#L1-L6"
[U0101] Error: comparisons cannot be chained; join them with `and`, as in `a < b and b < c`
    ╭─[ src/labels.una:34:16 ]
    │
 34 │   1 <= percent <= most
    │                ─┬
    │                 ╰── comparisons cannot be chained; join them with `and`, as in `a < b and b < c`
```

*Why:* comparisons in Una do not chain. `1 <= percent` is a `Bool`, and comparing a `Bool` with 90 has no meaning, so the language refuses the form outright, and the message says what to write instead.

*Fix:* two comparisons joined with `and`: `percent >= 1 and percent <= most`. See [U0101](/docs/errors/U0101/).
:::

### Cutting a text without a guard (U5001)

:::mistake
Cut every name to `room` characters, without the `if`:

```diff include="day-to-day..mistakes/5:src/labels.una" context="1"
--- a/src/labels.una
+++ b/src/labels.una
@@ -20,3 +20,3 @@
   const room = 24
-  if name.len > room then name.slice(start: 0, end: room) else name
+  name.slice(start: 0, end: room)
 
```

```text include="mistakes/5/expected/rendered.txt#L1-L6,L10,L16"
[U5001] Error: precondition `0 <= 0 and 0 <= room and room <= name.len` of this call is refuted
    ╭─[ src/labels.una:21:3 ]
    │
 21 │   name.slice(start: 0, end: room)
    │   ───────────────┬───────────────
    │                  ╰───────────────── precondition `0 <= 0 and 0 <= room and room <= name.len` of this call is refuted
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, 0 <= 0 and 0 <= room and room <= name.len) else fail <Variant>`
    │ Note 3: run `una explain U5001` for an explanation
```

*Why:* `slice` requires `room <= name.len`, and nothing says that a name has `room` characters. The counterexample is an empty name, of length 0, with `room` at 24: no 24 characters can be cut from it. The checker refuses the program rather than let it stop on a short name.

*Fix:* put the `if` back, so that only a name longer than `room` characters is cut, as the second repair of the diagnostic suggests. See [U5001](/docs/errors/U5001/).
:::

### An `if` without `else` (U0101)

:::mistake
Leave out the `else` of the stock note, as if a shelf with units needed no note:

```diff include="day-to-day..mistakes/6:src/labels.una" context="1"
--- a/src/labels.una
+++ b/src/labels.una
@@ -63,3 +63,3 @@
 --- A note on the stock left, for a shelf that runs low.
-pub stock_note(units: Int) -> Text = if units <= 0 then "sold out" else "only {units} left"
+pub stock_note(units: Int) -> Text = if units <= 0 then "sold out"
 
```

```text include="mistakes/6/expected/rendered.txt#L1-L6"
[U0101] Error: unexpected end of line, expected `else`
    ╭─[ src/labels.una:64:67 ]
    │
 64 │ pub stock_note(units: Int) -> Text = if units <= 0 then "sold out"
    │                                                                   ┬
    │                                                                   ╰── unexpected end of line, expected `else`
```

*Why:* an `if` on one line gives a value, so it needs a value for each answer of its condition. Without `else`, `stock_note(2)` would have no text to give back. The marks point at the end of the line, where `else` was expected.

*Fix:* give the `if` its `else` and the value for `false`, here `else "only {units} left"`. See [U0101](/docs/errors/U0101/).
:::

## 3.8 Exercises

The exercises come with the chapter's download, `03-text-and-conditions.tar.gz`. Each starts from `exercises/N/start`: the day-to-day program with the exercise's tests added, and, when the exercise asks for a new function, a **stub** of it, whose body is a **placeholder** value. `una test .` fails there until the exercise is done. Work as in [chapter 1](/learn/hello/#s1-9):

1. Read the tests: they say what the function must give back.
2. Change the code.
3. Run `una check .`. When it refutes a cut or a division, read the counterexample: it is the input your code does not handle yet.
4. Run `una test .` until every test passes, then `una run .` to see the labels.

### Exercise 1: food or not

::::exercise
The store keeps food on its own shelves. Write `is_food(sku)`, which is `true` when the SKU starts with `COFFEE-` or with `TEA-`. The start package ends with:

```una include="exercises/1/start/src/labels.una#L165-L178" title="exercises/1/start/src/labels.una"
--- Whether a SKU is one of the store's foods: its SKU starts with "COFFEE-" or "TEA-".
pub is_food(sku: Text) -> Bool = false

test "coffee is a food"
  do is_food("COFFEE-05")
  expect result

test "tea is a food"
  do is_food("TEA-02")
  expect result

test "a lamp is not"
  do is_food("LAMP-01")
  expect not result
```

:::hint
*Hint:* the body is one condition: two calls of `starts_with`, joined by the operator that accepts either.
:::

Check your answer with `una test .`. On the start package it reports:

```text include="exercises/1/start/expected/commands/test.txt#L19-L27"
test labels "coffee is a food" ... FAILED
  src/labels.una:170: expect result
  it is false, with `result` = `false`
test labels "tea is a food" ... FAILED
  src/labels.una:174: expect result
  it is false, with `result` = `false`
test labels "a lamp is not" ... ok

20 tests: 18 passed, 2 failed
```

:::answer Answer (*check, run, test*; `exercises/1/answer`).
Give `is_food` its condition:

```diff include="exercises/1/start..exercises/1/answer:src/labels.una" context="1" title="src/labels.una"
--- a/src/labels.una
+++ b/src/labels.una
@@ -165,3 +165,3 @@
 --- Whether a SKU is one of the store's foods: its SKU starts with "COFFEE-" or "TEA-".
-pub is_food(sku: Text) -> Bool = false
+pub is_food(sku: Text) -> Bool = sku.starts_with(prefix: "COFFEE-") or sku.starts_with(prefix: "TEA-")
 
```

The placeholder `false` passes the test for the lamp, but not the two for coffee and tea. With `or`, a SKU that starts with either prefix is a food.
:::
::::

### Exercise 2: the last unit

::::exercise
When one unit is left on a shelf, the label should say `last one`, not `only 1 left`. Change `stock_note`, then print the label of a brass bookend in `main`, after the mug: SKU `book-11`, 2400 cents, no discount, no weight, one unit. The start package has a new test after the one for an empty shelf:

```una include="exercises/2/start/src/labels.una#L161-L163" title="exercises/2/start/src/labels.una"
test "a shelf with one unit left says so"
  do stock_note(1)
  expect result == "last one"
```

:::hint
*Hint:* a third case goes between the two that `stock_note` has: an `else if` for `units == 1`.
:::

Check your answer with `una test .`, then `una run .` for the new label.

:::answer Answer (*check, run, test*; `exercises/2/answer`).
Add the case to `stock_note`, and the label to `main`:

```diff include="exercises/2/start..exercises/2/answer:src/labels.una" context="1" title="src/labels.una"
--- a/src/labels.una
+++ b/src/labels.una
@@ -63,3 +63,3 @@
 --- A note on the stock left, for a shelf that runs low.
-pub stock_note(units: Int) -> Text = if units <= 0 then "sold out" else "only {units} left"
+pub stock_note(units: Int) -> Text = if units <= 0 then "sold out" else if units == 1 then "last one" else "only {units} left"
 
@@ -94,2 +94,5 @@
       units: 8
+    ))
+  @console.print(shelf_label("book-11", name: "Brass bookend", cents: 2400, percent: 0, grams: 0,
+      units: 1
     ))
```

The new label ends with `last one`. The conditions are tried in order, so an empty shelf is still sold out, and two units or more still say how many are left.
:::
::::

### Exercise 3: three dots for a cut name

::::exercise
A cut name should show that it was cut. When a name is longer than `room`, keep its first `room - 3` characters, remove the spaces at their end, and add `...`, so that the label never grows past `room`, 24 characters. The start package has two new tests in place of the one for long names:

```una include="exercises/3/start/src/labels.una#L121-L127" title="exercises/3/start/src/labels.una"
test "a long name ends with three dots"
  do fit_name("Wool rug, 120 by 180 cm, natural")
  expect result == "Wool rug, 120 by 180..."

test "a cut name still fits the label"
  do fit_name("Coffee beans, dark roast, whole")
  expect result.len <= 24
```

:::hint
*Hint:* in the `then` branch, build a text with interpolation: the cut piece, trimmed at its end, then the three dots. A call that holds no text literal may stand inside the braces. Is a cut of `room - 3` characters proved where the name has more than `room`?
:::

Check your answer with `una test .`, then `una run .`.

:::answer Answer (*check, run, test*; `exercises/3/answer`).
Change the `then` branch of `fit_name`:

```diff include="exercises/3/start..exercises/3/answer:src/labels.una" context="1" title="src/labels.una"
--- a/src/labels.una
+++ b/src/labels.una
@@ -20,3 +20,3 @@
   const room = 24
-  if name.len > room then name.slice(start: 0, end: room) else name
+  if name.len > room then "{name.slice(start: 0, end: room - 3).trim_end}..." else name
 
```

The cut keeps `room - 3` characters, so the dots take the last three places of the room and the cut follows `room` if it changes. The first 21 characters of the rug's name end with a space, `Wool rug, 120 by 180 `, so `trim_end` removes it before the dots. The cut is proved, since a name longer than `room` is longer than `room - 3` too. The rug's label now shows `Wool rug, 120 by 180...`.
:::
::::

## 3.9 Recap and reference

### With your agent

:::agents
The loop for this chapter: `una --json check .`, then `una fix .`, then `una test .`. U0007 carries an exact edit, which `una fix` applies, and so does the U0101 of a `then` at the end of a line ([section 3.4](#s3-4)). The other U0101s, U0006 and U2001 are repaired by hand, since the right form is the author's choice. A refuted obligation, U5001, carries its `obligation`, a `counterexample` and repairs that are descriptions only.

A rule to paste into the agent's instructions: *join texts with interpolation, never `+`; a condition is a `Bool`, and comparisons do not chain; a one-line `if` has `else` and branches of one type; guard a `slice` or a division with `if` or `and`.*

Not for the agent to decide alone: two of the repairs U5001 offers in [Cutting a text without a guard](#cutting-a-text-without-a-guard-u5001). A refined parameter type changes the header, so every caller must then prove it. `checked(...) else fail` is an escape, which the build report lists and the escape budget counts ([chapter 7](/learn/failure/#s7-5)).

What you review: guards against the counterexample, and any changed header or `checked`, which `una report .` lists under `escapes`. The diagnostic, as the agent reads it:

```json include="mistakes/5/expected/commands/json.txt#L2"
{"schema":"una.diagnostics/1","diagnostics":[{"schema":"una.diagnostic/1","code":"U5001","severity":"error","domain":"verification","message":"precondition `0 <= 0 and 0 <= room and room <= name.len` of this call is refuted","primary":{"file":"src/labels.una","start":{"line":21,"col":3},"end":{"line":21,"col":34}},"related":[],"obligation":{"id":"ob-85a50be4ab23","kind":"precondition","goal":"0 <= 0 and 0 <= room and room <= name.len","status":"refuted"},"counterexample":{"bindings":[{"name":"name","value":"Text#0"},{"name":"name.len","value":0},{"name":"room","value":24}]},"repairs":[{"rank":1,"escape_cost":0,"description":"add a guard (`if` or a `when` arm) that handles the values where `0 <= 0 and 0 <= room and room <= name.len` does not hold","edit":null},{"rank":2,"escape_cost":1,"escape":{"kind":"checked","cost":"a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report"},"description":"check the value with `checked(value, 0 <= 0 and 0 <= room and room <= name.len) else fail <Variant>`","edit":null}],"explain":"una explain U5001"}],"fixable":0}
```
:::

### Recap

:::recap
- A text is written between double quotes on one line; `\"`, `\\`, `\{`, `\}`, `\n`, `\t` and `\u{…}` are its escapes.
- Build a text from values with interpolation, `"{units} x {sku}"`; there is no `+` for texts, and no text literal inside the braces.
- `.len` counts characters, and `==` compares texts exactly, case and spaces included.
- For a prelude function `f`, or your own, `t.f(args)` is the call `f(t, args)`; chain such calls: `typed.trim.to_upper`.
- `slice` needs positions inside the text, and `replace` a pattern that is not empty: the checker proves both at every call.
- A condition is a `Bool`: compare, then join with `and`, `or` and `not`; the right side of `and` runs, and is proved, only when the left side holds.
- `if c then a else b` chooses a value: both branches have one type, `else` is required, and the `then` branch knows that `c` holds.
:::

### Reference

:::reference
- Construct pages: [literals and operators](/docs/language/lexical-structure/), [built-in types](/docs/language/types/), [`const` and `if`](/docs/language/control-flow/), [`test`](/docs/language/examples/test/)
- Guides: [work with text](/docs/guides/text/)
- Standard library: [the prelude](/docs/std/) (`Text`, `Bool`, `trim`, `starts_with`, `is_digits`), [text](/docs/std/text/) (`slice`, `replace`, `contains_text`, `ends_with`, `to_upper`, `to_lower`, `trim_start`, `trim_end`), [the built-in methods](/docs/std/builtin/) (`.len`)
- Diagnostics: [U0004](/docs/errors/U0004/), [U0005](/docs/errors/U0005/), [U0006](/docs/errors/U0006/), [U0007](/docs/errors/U0007/), [U0101](/docs/errors/U0101/), [U2001](/docs/errors/U2001/), [U5001](/docs/errors/U5001/)
- Specification: [lexical structure](/docs/spec/01-lexical-structure/), [grammar](/docs/spec/02-grammar/), [types](/docs/spec/03-types/), [core IR](/docs/spec/09-core-ir/), [verification](/docs/spec/12-verification/), [the standard library](/docs/spec/14-standard-library/), [text](/docs/spec/22-text/)
:::
