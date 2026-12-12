---
pattern: 1
title: Interpreter
summary: A program must run sentences of a small language, such as a pricing formula, that users write and change without a new release.
editions: ["0.5"]
codes: [U2007, U5001]
---

# Interpreter

The grammar of the language is a sum kind, and running a sentence is one function that decides by `when` and fails, as a value, where the sentence has no meaning.

## The problem

A shop lets its sales team write the formulas that price an order: "the units times the price, plus a fifth of that as tax", or "the units divided by the packs". The formulas change every month, and nobody wants a release of the program for each one. So the program holds a formula as data and runs it against the values of an order. Some formulas have no value: one names a value the order does not have, another divides by a count that is zero. Those must come back as a clear answer to the person who wrote the formula, and must never stop the program.

## How it works

An interpreter runs the sentences of a small language. Each sentence is a tree of the rules of the grammar, and running it walks the tree, giving each node its meaning from the meanings of its branches. Reach for it when the rules of the language are few and stable, and the sentences change often, as formulas, filters and policy rules do. When the same sentences run millions of times, or the language grows large, compiling the tree once into a lower form is the usual next step. When there are only a few fixed sentences, each can be a plain function, and when the caller picks one rule for a call, [Strategy](/patterns/design/strategy/) installs a handler with `with`.

The first formula the run prices is this tree, each node with the value `eval` gives it, and the scopes its names are read from:

```mermaid
flowchart TD
    accTitle: The tree of the first formula, let net be units times price in net plus net times 20 over 100, with the value of each node, and the scope chain the bound part and the body read, the body with net bound in front of the order
    L["Let net: 18000"] -->|bound| T1["Op Times: 15000"]
    T1 -->|left| U1["Ref units: 12"]
    T1 -->|right| P1["Ref price: 1250"]
    L -->|body| PL["Op Plus: 18000"]
    PL -->|left| N1["Ref net: 15000"]
    PL -->|right| OV["Op Over: 3000"]
    OV -->|left| T2["Op Times: 300000"]
    OV -->|right| C100["Num 100"]
    T2 -->|left| N2["Ref net: 15000"]
    T2 -->|right| C20["Num 20"]
    PL -.->|"names from"| S1["Bind net 15000"]
    T1 -.->|"names from"| S2["Bind units 12"]
    S1 -->|outer| S2
    S2 -->|outer| S3["Bind price 1250"]
    S3 -->|outer| S4["Bind packs 0"]
    S4 -->|outer| E["Empty"]
```

The usual form gives each rule of the grammar its own class with an interpret method; here the rules are the variants of one kind, and `eval` is one function that decides by `when`.

## Una's form

Each rule of the grammar is a variant of one sum kind, and a sentence is a tree of them. `Let` names a value for the formula under it, and `Scope` is the list of names in force, newest first. Both kinds refer to themselves, which [Kinds](/learn/kinds/) teaches:

```una include="program/src/formulas.una#Arith..EvalError"
--- The four operations of whole numbers. Division rounds down, as Una's `/` does.
pub kind Arith = Plus | Minus | Times | Over

--- A pricing formula, as a tree: a number, a value of the order read by its name, one
--- operation on two formulas, or `let`, which names a value for the formula under it.
pub kind Formula = Num(value: Int) | Ref(name: Text) | Op(arith: Arith, left: Formula,
  right: Formula
) | Let(name: Text, bound: Formula, body: Formula)

--- The names a formula can read, each bound to a value; the newest binding first.
pub kind Scope = Empty | Bind(name: Text, value: Int, outer: Scope)

--- Why a formula has no value.
pub kind EvalError = Unbound(name: Text) | DividedByZero
```

Running a sentence is the function `eval`, which decides by `when` on the node and calls itself on the branches. It declares `fails EvalError`, so a formula with no value gives a value of that kind, which the caller must handle ([Results and failures](/learn/failure/)). The one place the language can divide is `apply`:

```una include="program/src/formulas.una#apply"
--- One operation on two values. Dividing by zero is a failure, never a crash.
pub apply(arith: Arith, left: Int, right: Int) -> Int
  fails EvalError
=
  when arith
    is Plus -> left + right
    is Minus -> left - right
    is Times -> left * right
    is Over -> if right == 0 then fail DividedByZero else left / right
```

What makes the form Una's own is that `/` carries an obligation, `right != 0`, which the verifier must prove at every division. Here the `if` in front of it proves it. Take the `if` away and `una check` refuses the interpreter, so a formula that divides by zero is a failure the code handles, not a crash in front of a customer. The other half is the same as [Visitor](/patterns/design/visitor/): a `when` with no `else` must name every rule of the grammar, so a new rule is reported in every function that does not know it yet ([Choices](/learn/choices/)).

## The program

:::steps
```una title="program/src/formulas.una" verified="check, run, test" include="program/src/formulas.una"
module formulas

--- The four operations of whole numbers. Division rounds down, as Una's `/` does.
pub kind Arith = Plus | Minus | Times | Over

--- A pricing formula, as a tree: a number, a value of the order read by its name, one
--- operation on two formulas, or `let`, which names a value for the formula under it.
pub kind Formula = Num(value: Int) | Ref(name: Text) | Op(arith: Arith, left: Formula,
  right: Formula
) | Let(name: Text, bound: Formula, body: Formula)

--- The names a formula can read, each bound to a value; the newest binding first.
pub kind Scope = Empty | Bind(name: Text, value: Int, outer: Scope)

--- Why a formula has no value.
pub kind EvalError = Unbound(name: Text) | DividedByZero

--- The value bound to `name`, from the newest binding outwards.
pub lookup(scope: Scope, name: Text) -> Int
  fails EvalError
=
  when scope
    is Empty -> fail Unbound(name)
    is Bind(name: bound, value, outer) ->
      if bound == name
        value
      else
        lookup(outer, name)
          if error pass

--- One operation on two values. Dividing by zero is a failure, never a crash.
pub apply(arith: Arith, left: Int, right: Int) -> Int
  fails EvalError
=
  when arith
    is Plus -> left + right
    is Minus -> left - right
    is Times -> left * right
    is Over -> if right == 0 then fail DividedByZero else left / right

--- The value of `formula`, with the names of `scope` in force.
pub eval(formula: Formula, scope: Scope) -> Int
  fails EvalError
=
  when formula
    is Num(value) -> value
    is Ref(name) ->
      lookup(scope, name)
        if error pass
    is Op(arith, left, right) ->
      const left_value = eval(left, scope)
        if error pass
      const right_value = eval(right, scope)
        if error pass
      apply(arith, left: left_value, right: right_value)
        if error pass
    is Let(name, bound, body) ->
      const value = eval(bound, scope)
        if error pass
      eval(body, scope: Bind(name, value, outer: scope))
        if error pass

--- The formula as a person writes it, with every operation in brackets.
pub show(formula: Formula) -> Text
=
  when formula
    is Num(value) -> "{value}"
    is Ref(name) -> name
    is Op(arith, left, right) -> "({show(left)} {symbol(arith)} {show(right)})"
    is Let(name, bound, body) -> "let {name} = {show(bound)} in {show(body)}"

--- The sign of an operation.
pub symbol(arith: Arith) -> Text
=
  when arith
    is Plus -> "+"
    is Minus -> "-"
    is Times -> "*"
    is Over -> "/"

--- The formula's value, or what stopped it, in one line.
pub report(formula: Formula, scope: Scope) -> Text
=
  const outcome = attempt eval(formula, scope)
  when outcome
    is Ok(value) -> "{show(formula)} = {value}"
    is Err(problem) ->
      when problem
        is Unbound(name) -> "{show(formula)}: `{name}` is not a value of the order"
        is DividedByZero -> "{show(formula)}: divided by zero"

pub main() -> Unit
  uses @console: Console[print]
=
  const order = Bind(name: "units", value: 12,
    outer: Bind(name: "price", value: 1250, outer: Bind(name: "packs", value: 0, outer: Empty))
  )
  const net = Op(arith: Times, left: Ref(name: "units"), right: Ref(name: "price"))
  const tax = Op(arith: Over, left: Op(arith: Times, left: Ref(name: "net"), right: Num(value: 20)),
    right: Num(value: 100)
  )
  const gross = Let(name: "net", bound: net,
    body: Op(arith: Plus, left: Ref(name: "net"), right: tax)
  )
  const per_pack = Op(arith: Over, left: Ref(name: "units"), right: Ref(name: "packs"))
  const coupon = Op(arith: Minus, left: net, right: Ref(name: "coupon"))
  const formulas = [gross, per_pack, coupon]
  for formula in formulas
    @console.print(report(formula, scope: order))

test "a `let` hides an outer name of the same name"
  do report(Let(name: "price", bound: Num(value: 1000), body: Ref(name: "price")),
    scope: Bind(name: "price", value: 1250, outer: Empty)
  )
  expect result == "let price = 1000 in price = 1000"

test "division rounds down"
  do report(Op(arith: Over, left: Num(value: -7), right: Num(value: 2)), scope: Empty)
  expect result == "(-7 / 2) = -4"

test "a division by a value that is zero is a failure"
  do report(Op(arith: Over, left: Num(value: 5),
      right: Op(arith: Minus, left: Num(value: 3), right: Num(value: 3))
    ), scope: Empty)
  expect result == "(5 / (3 - 3)): divided by zero"

test "a name the scope does not bind is a failure"
  do report(Ref(name: "discount"), scope: Empty)
  expect result == "discount: `discount` is not a value of the order"
```

1. **`is Bind(name: bound, value, outer)`.** `value` and `outer` are bound under their own names. The field `name` is bound as `bound`, since `lookup` already has a parameter `name`, the name it looks for, and a name an arm binds is new: binding `name` again fails the check with U1002 ([a bound name is new](/learn/choices/when-in-full/#a-bound-name-is-new)). So `bound == name` compares the binding's name with the one looked for. This `bound` is a local of the arm, not the field `bound` of `Let`.
2. **`Bind(name, value, outer: scope)`.** A constructor of two or more fields labels every field, the first one too, so a bare name there is short for the field of that name: `name` is `name: name` and `value` is `value: value`, the name the `let` binds and the value just computed ([Building a value](/learn/kinds/records/#building-a-value)). `outer: scope` keeps the scope around it.
:::

`una run .` runs three formulas against an order of 12 units at 1250 cents, packed in 0 packs:

```text include="program/expected/output.txt"
let net = (units * price) in (net + ((net * 20) / 100)) = 18000
(units / packs): divided by zero
((units * price) - coupon): `coupon` is not a value of the order
```

Three things to read in it:

- The sentence is a value, built in `main`. A parser from text would build the same tree; this page leaves the parser out, since the pattern starts once the tree exists.
- `lookup` walks `Scope` from the newest binding out, so a `let` hides an outer name of the same name. A test shows it.
- `report` uses `attempt` to turn the failure into a value, and a `when` names both variants of `EvalError`, so each formula gets its own line, and the third formula's error names the value it could not find.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test formulas "a `let` hides an outer name of the same name" ... ok
test formulas "division rounds down" ... ok
test formulas "a division by a value that is zero is a failure" ... ok
test formulas "a name the scope does not bind is a failure" ... ok

4 tests: 4 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| The interpreter never divides by zero, whatever the formula | proven | The division obligation `right != 0` in `apply`, discharged under its `if`. |
| A formula with no value gives an `EvalError`, and every caller handles it | proven | A rule of the checker: `eval` declares `fails EvalError`, and a call of it passes the failure on or catches it with `attempt`. |
| `eval`, `show` and `apply` handle every rule of the grammar | proven | A rule of the checker: each `when` over `Formula` and `Arith` has no `else` and names every variant. |
| The interpreter only reads and computes | proven | `eval` is public and declares no `uses`. |
| A `let` hides an outer name, division rounds down, and the two failures are reported | tested | Four tests, for the formulas they name. |
| The walk ends | not checked | Termination is not checked. It does end: each call of `eval` is on a branch of the node, and a value of a kind is a finite tree. |

Divide without looking at the divisor:

```diff include="program..refused/1:src/formulas.una"
--- a/src/formulas.una
+++ b/src/formulas.una
@@ -36,7 +36,7 @@
     is Plus -> left + right
     is Minus -> left - right
     is Times -> left * right
-    is Over -> if right == 0 then fail DividedByZero else left / right
+    is Over -> left / right
 
 --- The value of `formula`, with the names of `scope` in force.
 pub eval(formula: Formula, scope: Scope) -> Int
```

`una check .` answers with [U5001](/docs/errors/U5001/). The counterexample is the solver's model, not a run: an `Over` node whose divisor is 0.

```text include="refused/1/expected/rendered.txt"
[U5001] Error: division obligation `right != 0` is refuted
    ╭─[ src/formulas.una:39:16 ]
    │
 39 │     is Over -> left / right
    │                ──────┬─────
    │                      ╰─────── division obligation `right != 0` is refuted
    │
    │ Help: repair 1: guard the division with `if right != 0`
    │
    │ Note 1: obligation ob-03627632d0a2 (division) is refuted: right != 0
    │
    │ Note 2: counterexample: arith = Over, right = 0
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

Add a rule to the grammar, the remainder of a division:

```diff include="program..refused/2:src/formulas.una"
--- a/src/formulas.una
+++ b/src/formulas.una
@@ -1,7 +1,8 @@
 module formulas
 
---- The four operations of whole numbers. Division rounds down, as Una's `/` does.
-pub kind Arith = Plus | Minus | Times | Over
+--- The four operations of whole numbers, and the remainder of a division. Division rounds
+--- down, as Una's `/` does.
+pub kind Arith = Plus | Minus | Times | Over | Rest
 
 --- A pricing formula, as a tree: a number, a value of the order read by its name, one
 --- operation on two formulas, or `let`, which names a value for the formula under it.
```

`una check .` answers with [U2007](/docs/errors/U2007/), once in `apply`, which does not know how to compute it, and once in `symbol`, which does not know how to show it. `eval` needs no change, since it hands every operation to `apply`:

```text include="refused/2/expected/diagnostics.txt"
error U2007 at src/formulas.una:36:3: `when` does not match variant `Rest` of `Arith`
error U2007 at src/formulas.una:76:3: `when` does not match variant `Rest` of `Arith`
```

## What it replaces elsewhere

The Interpreter pattern is usually an abstract class for an expression, with one subclass per rule of the grammar, each with an `interpret(context)` method. The context is a mutable object of variables. A division by zero is an exception, or a wrong value, decided by whichever subclass divides.

In Una the rules are the variants of one kind and the interpreter is one function, so the meaning of the whole language reads in one place. The context is an immutable `Scope` passed down, and a `let` makes a new one rather than changing it. A failure is a value of a kind that the header names, and the division that could crash has a proof that it does not.

## Limits

- Termination is not checked. `eval` and `lookup` are recursive, and the checker does not prove that they end; they do, since every call is on a smaller tree.
- The interpreter has no contract on its value. A contract about `Times` would multiply two unknown values, of which the verifier knows at most the sign, so an obligation about the value would be [U5002](/docs/errors/U5002/), an error, and not a proof.
- Numbers are `Int`, which has no upper limit, so a formula cannot overflow; it can grow large and slow. Nothing bounds the size of a formula or of its values.
- The grammar is closed. A new rule is a change to the module, which the checker then walks through, but no other module can add one.
- There is no parser. Reading a formula from text, with its errors, is a second program, and nothing here proves it builds the tree the user meant.
