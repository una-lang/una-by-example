---
pattern: 1
title: Portfolio covariance
summary: How much does a portfolio's daily return swing, given how each pair of its assets has moved together?
editions: ["0.5"]
codes: [U0101, U5001]
---

# Portfolio covariance

Dense matrices and the numeric kernels of edition `0.5`, with the shape of every product proven before the program runs.

## The problem

A desk holds three assets, equities, bonds and gold, and wants one number for the risk of a mix of them: how far the mix's daily return typically strays from its mean. The answer is not the average of the three risks. Two assets that tend to move in opposite directions cancel part of each other's swings, so the risk of the mix depends on every pair. The standard tool is the covariance matrix of the daily returns, and the variance of the mix is a product of that matrix with the weights, on both sides. Its classic bugs are a matrix and a vector of different sizes, a product taken in the wrong order, and weights that do not add up to the whole portfolio.

## How it works

The returns form a matrix R of T days by n assets. Subtract from each column its mean, which gives the centered matrix X. The sample covariance is C = X'X / (T - 1), an n by n matrix: element (i, j) is the sum of the products of the deviations of assets i and j, over the days, divided by T - 1: positive when they move together and negative when they move apart, and the diagonal holds each asset's own variance. For weights w that add up to 1, the variance of the portfolio's daily return is w'Cw, and its square root is the volatility. Reach for it when a risk figure must account for how the parts move together, as a portfolio, a set of sensors on one machine or the errors of several measurements do. With few days and many assets the sample covariance is a poor estimate, and a shrinkage or factor model is the better tool.

This entry's program computes it with matrix kernels, from 17 days of returns of three assets:

```mermaid
flowchart TD
    accTitle: The program turns 17 days of returns into a covariance matrix with three matrix kernels, then measures two portfolios with a sum and a dot product
    returns["returns: 17 days by 3 assets"] --> means["means: ones' times returns, divided by 17, 1 by 3"]
    means --> centered["centered: returns plus ones times minus means, by add_product"]
    centered --> cov["covariance: centered' times centered, divided by 16, 3 by 3"]
    cov --> each["each asset: its row, and the square root of its diagonal"]
    cov --> check{"the weights add up to 1, by sum?"}
    check -- yes --> var["variance: w dot the product C times w"]
    var --> line["print the variance and the volatility"]
    check -- no --> fail["fail NotFullyInvested with the total"]
```

The textbook writes the centering as a subtraction of a row from every row. Una has no implicit broadcasting, so the program writes it as one product: a column of ones times the row of means.

## Una's form

Edition `0.5` adds three types of dense values: `Array[T]`, of one length; `Matrix[T]`, of rows and columns; and `Tensor[T]`, of a rank from 1 to 8 and a length along each axis. A value has a fixed shape, keeps its elements in one buffer in row-major order, and is immutable as a value: a method that takes it by `edit` updates it in place when one binding holds it, and copies it first otherwise, so no other holder sees the change. The shape is part of the refinement language: `m.rows`, `m.columns` and `a.len` can appear in a `requires` or an `ensures`, and every kernel states the shapes it needs and the shape it returns. This entry needs only rank 2, so it uses `Matrix` and `Array`; a `Tensor` takes the same kernels with the shape as a list literal (`tensor(shape: [2, 3, 4], elements: xs)`).

The covariance is three products, with the shapes in the header:

```una include="program/src/risk.una#covariance"
--- The sample covariance of daily returns, one row per day and one column per asset.
--- Element (i, j) says how assets i and j move together around their means.
pub covariance(returns: Matrix[F64]) -> Matrix[F64]
  requires returns.rows >= 2
  ensures result.rows == returns.columns and result.columns == returns.columns
=
  const days = returns.rows
  const ones = matrix_filled(rows: days, columns: 1, value: 1.0)
  const means = ones.transpose().multiply(by: returns) / days.to_f64()
  var centered = returns
  edit centered.add_product(of: ones, and: -means)
  centered.transpose().multiply(by: centered) / (days - 1).to_f64()
```

- `a.multiply(by: b)` is the matrix product. It requires `a.columns == b.rows` and ensures `a.rows` by `b.columns`. There is no `*` between two matrices: for two square matrices the shapes cannot tell the matrix product from the element-wise one, so the program names the one it means (`multiply_elements` is the other).
- `edit c.add_product(of: a, and: b)` adds the product of `a` and `b` to `c` in place. Here it adds a column of ones times the row of minus the means, which subtracts each column's mean from every day. `-means` and the division by a scalar apply to each element and keep the shape.
- `transpose()` is a view, O(1). A kernel given a view that is not in row-major order copies it first, O(size), within the memory budget.

The variance is a sum and a dot product:

```una include="program/src/risk.una#variance"
--- The variance of a portfolio's daily return, w'Cw, for weights that add up to one.
pub variance(covariance: Matrix[F64], weights: Array[F64]) -> F64
  requires covariance.rows == weights.len and covariance.columns == weights.len
  fails Allocation
=
  const total = weights.sum()
  if (total - 1.0).abs() > 1.0e-9
    fail NotFullyInvested(total: total)
  weights.dot(with: covariance.multiply_array(by: weights))
```

`m.multiply_array(by: v)` requires `m.columns == v.len` and returns an array of `m.rows`; `a.dot(with: b)` requires `a.len == b.len`. The `requires` of `variance` gives the verifier both facts.

**`with:` and `and:` are labels.** In edition `0.5`, the words `with` and `and` right before a `:` in a call are argument labels, as in `weights.dot(with: ...)` and `centered.add_product(of: ..., and: ...)`. Everywhere else they stay keywords, so a function cannot name its own parameter `with` (the second refusal below shows it). In editions `0.1` to `0.4` such a call is a syntax error.

**The order of the sums is fixed, and not settled yet.** A sum of floats depends on the order of its terms. In binary64, `(0.2 + 0.1) + 0.7` is `1.0`, but `(0.2 + 0.7) + 0.1` is `0.9999999999999999`. So every kernel fixes its order, and every engine, the interpreter and native code on every target, must give the same bits ([numerics, section 17](/docs/spec/29-numerics/)):

- `sum` adds the elements into 32 lanes, element k into lane k mod 32, then combines the lanes in a fixed tree. Its last digits can differ from those of a loop from left to right: for `array([0.2, 0.1, 0.7])` the tree adds `(0.2 + 0.7) + 0.1`, and 0.5.5 gives `0.9999999999999999` where the loop gives `1.0`. A program that needs the order of the loop writes `fold`.
- `dot`, `multiply`, `multiply_array` and `add_product` cut each inner product into blocks of 64 terms, run each block as one chain of fused multiply-adds, and add the blocks in order.

Edition `0.5` is a preview. The lane width (32) and the block size (64) are the unsettled points of these kernels' chains; every other part of the chains is settled. Until the edition is stable, the two numbers may still change, without a change of syntax ([edition](/docs/configure/package/edition/)). Other constructs of the edition have unsettled points of their own, which the edition's page lists. `una report` lists them for this package, on its `edition:` line:

```text include="program/expected/commands/report.txt#L4"
edition: 0.5 (preview): Array, Matrix and Tensor (ADR 0120, 32 sites), dot (ADR 0120, 1 site; unsettled: the accumulation order of 0120's kernels (L, KB)), matrix kernels (ADR 0120, 4 sites; unsettled: the accumulation order of 0120's kernels (L, KB)), sum (ADR 0120, 1 site; unsettled: the accumulation order of 0120's kernels (L, KB)), with: and and: labels (ADR 0120, 2 sites), ita.lock (ADR 0122, 1 site), ita.una (ADR 0122, 1 site), const and var (ADR 0137, 11 sites)
```

That is why `variance` compares the total of the weights with a tolerance, not with `==`: the weights `[0.2, 0.1, 0.7]` mean the whole portfolio, and their `sum` misses 1 by one unit in the last place. A test shows that `variance` accepts them; with `total != 1.0` in place of the tolerance, that test fails. [Numbers](/learn/numbers/), [contracts](/learn/contracts/), [functions](/learn/functions/) (labeled arguments) and [failure](/learn/failure/) teach the parts.

## The program

```una title="program/src/risk.una" verified="check, run, test" include="program/src/risk.una"
module risk

--- Why a portfolio's risk cannot be measured.
pub kind Allocation = | NotFullyInvested(total: F64)

--- The sample covariance of daily returns, one row per day and one column per asset.
--- Element (i, j) says how assets i and j move together around their means.
pub covariance(returns: Matrix[F64]) -> Matrix[F64]
  requires returns.rows >= 2
  ensures result.rows == returns.columns and result.columns == returns.columns
=
  const days = returns.rows
  const ones = matrix_filled(rows: days, columns: 1, value: 1.0)
  const means = ones.transpose().multiply(by: returns) / days.to_f64()
  var centered = returns
  edit centered.add_product(of: ones, and: -means)
  centered.transpose().multiply(by: centered) / (days - 1).to_f64()

--- The variance of a portfolio's daily return, w'Cw, for weights that add up to one.
pub variance(covariance: Matrix[F64], weights: Array[F64]) -> F64
  requires covariance.rows == weights.len and covariance.columns == weights.len
  fails Allocation
=
  const total = weights.sum()
  if (total - 1.0).abs() > 1.0e-9
    fail NotFullyInvested(total: total)
  weights.dot(with: covariance.multiply_array(by: weights))

--- One line about a portfolio: its variance and its volatility, or why it has none.
report(name: Text, measured: Result[F64, Allocation]) -> Text
=
  when measured
    is Ok(v) -> "{name}: variance {v}, volatility {v.sqrt()}"
    is Err(problem) ->
      when problem
        is NotFullyInvested(total) -> "{name}: the weights add up to {total}, not 1"

pub main() -> Unit
  uses @console: Console[print]
=
  const assets = ["equities", "bonds", "gold"]
  const returns = matrix(rows: 17, columns: 3,
    elements: [-8.0, -29.0, -8.0, 27.0, -30.0, -1.0, -6.0, -15.0, 21.0, -10.0, -7.0, 9.0, -38.0,
      6.0, -11.0, -6.0, 0.0, -27.0, 54.0, 10.0, -14.0, 23.0, -10.0, 39.0, 51.0, 6.0, -22.0, 15.0,
      8.0, 9.0, 22.0, -11.0, 15.0, 12.0, 31.0, -43.0, -71.0, 11.0, 3.0, 42.0, 22.0, 41.0, 27.0,
      -10.0, -58.0, 26.0, -12.0, -8.0, -92.0, 47.0, 89.0
    ]
  )
  const c = covariance(returns)
  for i in 0..<c.rows
    const name = assets.at(index: i).or_else(default: "?")
    @console.print("{name}: {c.row(index: i)}, volatility {c.get(row: i, column: i).sqrt()}")
  const balanced = attempt variance(c, weights: array([0.5, 0.25, 0.25]))
  @console.print(report("50/25/25", measured: balanced))
  const overweight = attempt variance(c, weights: array([0.5, 0.25, 0.5]))
  @console.print(report("50/25/50", measured: overweight))

test "two assets that move together"
  do covariance(matrix(rows: 3, columns: 2, elements: [1.0, 2.0, 3.0, 6.0, 5.0, 10.0]))
  expect result == matrix(rows: 2, columns: 2, elements: [4.0, 8.0, 8.0, 16.0])

test "one asset alone keeps its own variance"
  do variance(matrix(rows: 2, columns: 2, elements: [4.0, 8.0, 8.0, 16.0]),
    weights: array([1.0, 0.0])
  )
  expect result == 4.0

test "two assets that move against each other cancel out"
  do variance(matrix(rows: 2, columns: 2, elements: [4.0, -4.0, -4.0, 4.0]),
    weights: array([0.5, 0.5])
  )
  expect result.is_zero()

test "weights that miss one by a rounding error are accepted"
  do variance(matrix(rows: 3, columns: 3, elements: [1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0]),
    weights: array([0.2, 0.1, 0.7])
  )
  expect result.ieee_gt(other: 0.0)

test "weights that add up to more than one fail"
  do variance(matrix(rows: 2, columns: 2, elements: [4.0, 8.0, 8.0, 16.0]),
    weights: array([1.0, 0.5])
  )
  expect fails NotFullyInvested
```

`una run .` prints:

```text include="program/expected/output.txt"
equities: array([1606.875, -288.1875, -576.25]), volatility 40.08584538212959
bonds: array([-288.1875, 404.625, 218.125]), volatility 20.11529268989144
gold: array([-576.25, 218.125, 1172.75]), volatility 34.24543765233553
50/25/25: variance 311.4609375, volatility 17.64825593366098
50/25/50: the weights add up to 1.25, not 1
```

Points worth reading in it:

- The returns are in basis points, one hundredth of a percent, and each asset's 17 returns add up to a multiple of 17, so every mean is a whole number. Each centered return is then a whole number, each product and each partial sum is an exact integer, and the division by 16 is exact in binary. Weights in halves and quarters keep the variance exact too. So every digit printed above is the same whatever order the kernels add in: the output does not depend on the unsettled points. The square roots are correctly rounded by IEEE, from exact inputs.
- The mix is less risky than its parts: a volatility of about 17.6 basis points a day, where the assets alone have 40.1, 20.1 and 34.2. The negative covariances of equities with bonds and with gold do that.
- `c.row(index: i)` is a view of one row, and prints as the call that rebuilds it, `array([...])`. `c.get(row: i, column: i)` needs `i` below both `c.rows` and `c.columns`; the loop gives the first, and the `ensures` of `covariance` gives the second.
- `attempt` turns the failure into a `Result`, which `report` reads. A portfolio of 125 percent is refused, not measured.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test risk "two assets that move together" ... ok
test risk "one asset alone keeps its own variance" ... ok
test risk "two assets that move against each other cancel out" ... ok
test risk "weights that miss one by a rounding error are accepted" ... ok
test risk "weights that add up to more than one fail" ... ok

5 tests: 5 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| Every product, update and dot product gets operands of the shapes it needs | proven | The preconditions of `multiply`, `add_product`, `multiply_array` and `dot`, at each call. |
| `covariance` returns an n by n matrix for n assets | proven | Its `ensures`. |
| Every `get` in `main` is inside the matrix | proven | Its precondition, from the loop's range and the `ensures` of `covariance`. |
| The kernels return the shapes their contracts state | assumed | The prelude's contracts are trusted, not verified; each kernel checks the shape it ensures before it returns, and a violation is an internal abort. |
| The covariance and the variance have the right values | tested | The run and the tests, for the matrices they name. |
| The printed digits do not depend on the order of the sums | by construction | Whole-number returns and means, a divisor of 16 and weights in quarters make every partial sum exact. |
| A mix whose weights miss 1 by more than 10^-9 is refused | tested | The run and the last test. |
| A mix whose weights miss 1 only by a rounding error is accepted | tested | The fourth test, with weights whose `sum` is `0.9999999999999999` in 0.5.5. |
| The interpreter and native code print the same bits | not checked | The kernels' rules require it; this entry runs only `una run`. |
| The covariance is symmetric, and its variances are never negative | not checked | It follows from X'X, but no contract can state a fact about every element. |

Check that the weights match the columns but not the rows, and the package is refused:

```diff include="program..refused/1:src/risk.una"
--- a/src/risk.una
+++ b/src/risk.una
@@ -18,7 +18,7 @@
 
 --- The variance of a portfolio's daily return, w'Cw, for weights that add up to one.
 pub variance(covariance: Matrix[F64], weights: Array[F64]) -> F64
-  requires covariance.rows == weights.len and covariance.columns == weights.len
+  requires covariance.columns == weights.len
   fails Allocation
 =
   const total = weights.sum()
```

`una check .` answers with [U5001](/docs/errors/U5001/): `multiply_array` returns an array of `covariance.rows`, and nothing now says that it has as many elements as the weights. The counterexample gives one weight and leaves the matrix free, so any number of rows but one refutes the call:

```text include="refused/1/expected/rendered.txt"
[U5001] Error: precondition `weights.len == covariance.multiply_array(by: weights).len` of this call is refuted
    ╭─[ src/risk.una:27:3 ]
    │
 27 │   weights.dot(with: covariance.multiply_array(by: weights))
    │   ────────────────────────────┬────────────────────────────
    │                               ╰────────────────────────────── precondition `weights.len == covariance.multiply_array(by: weights).len` of this call is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `weights.len == covariance.multiply_array(by: weights).len` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, weights.len == covariance.multiply_array(by: weights).len) else fail <Variant>`
    │
    │ Note 1: obligation ob-5568a60170c2 (precondition) is refuted: weights.len == covariance.multiply_array(by: weights).len
    │
    │ Note 2: counterexample: _ = Unit#0, covariance = Matrix#0, weights = Array#1, weights.len = 1
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

Copy the kernel's style and name the weights `with`, so that a caller writes `variance(c, with: w)`, and every call site with it:

```una include="refused/2/src/risk.una#variance"
--- The variance of a portfolio's daily return, w'Cw, for weights that add up to one.
pub variance(covariance: Matrix[F64], with: Array[F64]) -> F64
  requires covariance.rows == with.len and covariance.columns == with.len
  fails Allocation
=
  const total = with.sum()
  if (total - 1.0).abs() > 1.0e-9
    fail NotFullyInvested(total: total)
  with.dot(with: covariance.multiply_array(by: with))
```

`una check .` answers with [U0101](/docs/errors/U0101/). `with` is a label only in a call; a parameter is a binding, and there it is still a keyword:

```text include="refused/2/expected/rendered.txt"
[U0101] Error: `with` is a reserved keyword, so it cannot name a binding
    ╭─[ src/risk.una:20:39 ]
    │
 20 │ pub variance(covariance: Matrix[F64], with: Array[F64]) -> F64
    │                                       ──┬─
    │                                         ╰─── `with` is a reserved keyword, so it cannot name a binding
    │
    │ Help: repair 1: choose another name, such as `with_value`
    │
    │ Note: run `una explain U0101` for an explanation
────╯
```

## What it replaces elsewhere

The usual form is an array library: a matrix type whose shape is checked when the product runs, and a mismatch is an exception at run time, often far from the line that built the wrong matrix. Some libraries also broadcast, so a row of means of the wrong length, or a column where a row was meant, gives a result of an unexpected shape instead of an error. Here the shapes are terms the verifier knows: a product of the wrong shapes is refused before the program runs, with the shapes that break it, and there is no broadcasting to guess at. A library is also free to add a sum in any order, so the last digits of a result can change with the machine, the number of threads or the version; here the order is part of the definition of each kernel, the same on every engine.

## Limits

- The values are not proven. A contract can speak of a matrix's shape, not of its elements: an `F64` element in a clause is refused, and a fact about every element would need a quantifier. The covariance's values, its symmetry and the sign of a variance are tested, not stated.
- The order of the sums is fixed but not yet settled. While edition `0.5` is a preview, the lane width of `sum` and the block size of the inner products may change, and with them the last digits of a result that is not exact. This entry's data is chosen so that every result is exact. A program whose last digits matter should not depend on them until the edition is stable.
- The tolerance `1.0e-9` is a choice. It accepts weights that a rounding error keeps from 1, and it also accepts a mix that is off by less than a billionth.
- The sample covariance needs more days than assets to be a good estimate. With 17 days and three assets it is a rough one, and a real desk uses years of returns or a model.
- The cost: the means take O(Tn), the covariance O(Tn^2) for T days and n assets, and the variance O(n^2), in memory of the size of the returns and of the n by n matrix. The kernels use no Strassen-type product.
- `Matrix[T]` and `Tensor[T]` take `F64` and the integer types `I8` to `U64`. The products, `dot` and `sum` of this entry are defined on `F64` elements; integer elements have `sum_exact` and `dot_exact` instead, exact and with no order to settle. `F32` and complex elements are not implemented yet.
