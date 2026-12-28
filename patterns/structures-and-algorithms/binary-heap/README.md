---
pattern: 1
title: Binary heap
summary: A dispatcher must always hand out the waiting call with the earliest deadline, while new calls keep arriving.
editions: ["0.5"]
codes: [U5001]
---

# Binary heap

A priority queue built by hand on one flat list, with its index formulas proven and every loop proven to end.

## The problem

A repair firm runs crews from one dispatch desk. Each call has a deadline by which a crew must be on site, and when a crew comes free it takes the call that is due first. Calls keep arriving all day, and an urgent one, such as a gas leak, must jump ahead of everything already waiting. Sorting the whole list again for every new call costs O(n log n) each time, and a list kept sorted by insertion costs O(n) per call. The desk needs the earliest deadline in O(1) and each arrival or departure in O(log n).

## How it works

A binary heap is a tree kept in a list, level by level: the root in slot 0, and the children of slot `p` in slots `2p + 1` and `2p + 2`, so the parent of slot `c` is `(c - 1) / 2`. Its one rule, the heap property, is that every parent goes out before its children. The root is then the call that goes out first, and the tree is about log2 n levels deep.

- **Push** puts the new call at the end and moves it up while it goes out before its parent: at most one step per level, O(log n).
- **Pop** takes the root, moves the last call into its place, and moves it down past the child that goes out first, while that child goes out before it: O(log n).
- **Peek** reads slot 0, O(1).
- **Heapify** arranges a whole list at once by moving each parent down, from the last parent up to the root, in O(n): most parents sit near the bottom, where the way down is short.

Each move here leaves a hole that the moving call fills at the end, so each step writes one slot, not two.

Reach for a hand-built heap when you need what a library queue does not give: a priority you can lower in place (decrease-key), a layout you control, or the structure itself to teach. For a plain priority queue in Una, use `PriorityQueue` from `std.collections`, as [Dijkstra's shortest paths](/patterns/structures-and-algorithms/dijkstra/) does. `## Limits` says how the two differ.

The heap that `heap_of` builds from the six calls waiting overnight in this entry's program:

```mermaid
flowchart TD
    accTitle: The six overnight calls as a heap, slot by slot. Slot 0 holds call 4, due 08:15. Its children, slots 1 and 2, hold call 2, due 09:00, and call 6, due 10:00. The children of slot 1, slots 3 and 4, hold call 1, due 11:00, and call 5, due 09:00. The child of slot 2, slot 5, holds call 3, due 12:00. Every parent goes out before its children
    S0["slot 0: call 4, due 08:15"]
    S1["slot 1: call 2, due 09:00"]
    S2["slot 2: call 6, due 10:00"]
    S3["slot 3: call 1, due 11:00"]
    S4["slot 4: call 5, due 09:00"]
    S5["slot 5: call 3, due 12:00"]
    S0 --> S1
    S0 --> S2
    S1 --> S3
    S1 --> S4
    S2 --> S5
```

Calls 2 and 5 are both due at 09:00. Call 2 sits above call 5 because, on equal deadlines, the lower ticket goes out first.

## Una's form

The heap is two values: `slots`, a `List[Call]`, and `count`, a `Nat`, the number of slots in use. The operations take both as `edit` parameters, which pass a value in and give the changed value back to the caller ([memory](/learn/memory/)). `Nat` is an `Int` that cannot be negative, a refined type taught in [contracts](/learn/contracts/).

The index formula is a function with a contract, and the verifier proves it for every slot, not for the slots a test tries:

```una include="program/src/dispatch.una#parent_of"
--- The slot of the parent of slot `child`. The heap keeps its calls level by level in one
--- list: the root in slot 0, and the children of slot `p` in slots `2p + 1` and `2p + 2`.
parent_of(child: Int) -> Int
  requires child > 0
  ensures 0 <= result and result < child
  ensures child == 2 * result + 1 or child == 2 * result + 2
=
  (child - 1) / 2
```

The first `ensures` says the parent comes before the child in the list, the second that the child is one of the parent's two slots: the formulas for the parent and for the children agree.

Each move is a `for until c decreases m` loop ([loops](/learn/loops/)). The loop ends when `c` holds, and the verifier proves that the measure `m` is at least 0 and goes down on every turn that does not stop, so the loop ends. Moving down, the hole goes to a child, so the measure is the distance to `count`:

```una include="program/src/dispatch.una#sift_down"
--- Puts `call` in the hole at `slot` and moves the hole down, within the first `count`
--- slots: the child that goes out first moves up into it, while that child goes out before `call`.
sift_down(edit slots: List[Call], call: Call, slot: Nat, count: Nat) -> Unit
  requires slot < count
  ensures slots.len == old(slots).len
=
  var hole: Nat = slot
  for until 2 * hole + 1 >= count decreases count - hole
    const child = earlier_child(slots, left: 2 * hole + 1, count)
    when slots.at(index: child)
      is None ->
        stop
      is Some(below) ->
        stop when not before(below, other: call)
        edit slots.set(index: hole, item: below)
        hole = child
  if hole < slots.len
    edit slots.set(index: hole, item: call)
```

`earlier_child` promises a slot below `count`. A slot past `count` is free: it still holds a call that went out earlier, and the heap must never read it again. `refused/2` shows the check that keeps it out.

Pushing grows the list only when every slot is in use, and a pop leaves its slot for the next push:

```una include="program/src/dispatch.una#enqueue"
--- Adds `call` to the heap held in the first `count` slots of `slots`. A slot freed by an
--- earlier call of `dispatch_next` is used again before the list grows.
pub enqueue(edit slots: List[Call], edit count: Nat, call: Call) -> Unit
  requires count <= slots.len
  ensures count == old(count) + 1
  ensures count <= slots.len
=
  const hole = count
  count = count + 1
  if hole == slots.len
    slots = slots.append(item: call)
    sift_up(edit slots, call, slot: hole)
  else
    sift_up(edit slots, call, slot: hole)
```

The two branches end with the same call to `sift_up`. Written once after the `if`, it would make una 0.5.7 and earlier copy the whole list on every push, since they copy a list that an `if` updates and a later line updates again; una 0.6.0 updates it in place (una#3026). With one chain of updates in each branch, pushing is O(log n) in both.

## The program

```una title="program/src/dispatch.una" verified="check, run, test" include="program/src/dispatch.una"
module dispatch

--- A repair call that waits for a crew: its ticket, numbered in the order calls arrive, the
--- minute of the day by which a crew must be on site, and the site.
pub kind Call
  ticket: Nat
  due: Nat
  site: Text

--- Whether `call` goes out before `other`: the earlier deadline, and on equal deadlines the
--- earlier ticket.
pub before(call: Call, other: Call) -> Bool
=
  const same_due = call.due == other.due
  call.due < other.due or (same_due and call.ticket < other.ticket)

--- The slot of the parent of slot `child`. The heap keeps its calls level by level in one
--- list: the root in slot 0, and the children of slot `p` in slots `2p + 1` and `2p + 2`.
parent_of(child: Int) -> Int
  requires child > 0
  ensures 0 <= result and result < child
  ensures child == 2 * result + 1 or child == 2 * result + 2
=
  (child - 1) / 2

--- Of the two children of one parent, the slot of the one that goes out first: `left`, or the
--- slot after it when that slot is in the heap and its call goes out first.
earlier_child(slots: List[Call], left: Int, count: Int) -> Int
  requires 0 <= left and left < count
  ensures result == left or result == left + 1
  ensures result < count
=
  const right = left + 1
  if right >= count
    left
  else
    when slots.at(index: right)
      is None -> left
      is Some(right_call) ->
        when slots.at(index: left)
          is None -> left
          is Some(left_call) -> if before(right_call, other: left_call) then right else left

--- Puts `call` in the hole at `slot` and moves the hole up: each parent that `call` goes
--- out before moves down into it.
sift_up(edit slots: List[Call], call: Call, slot: Nat) -> Unit
  requires slot < slots.len
  ensures slots.len == old(slots).len
=
  var hole: Nat = slot
  for until hole == 0 or hole >= slots.len decreases hole
    const parent = parent_of(hole)
    when slots.at(index: parent)
      is None ->
        stop
      is Some(above) ->
        stop when not before(call, other: above)
        edit slots.set(index: hole, item: above)
        hole = parent
  if hole < slots.len
    edit slots.set(index: hole, item: call)

--- Puts `call` in the hole at `slot` and moves the hole down, within the first `count`
--- slots: the child that goes out first moves up into it, while that child goes out before `call`.
sift_down(edit slots: List[Call], call: Call, slot: Nat, count: Nat) -> Unit
  requires slot < count
  ensures slots.len == old(slots).len
=
  var hole: Nat = slot
  for until 2 * hole + 1 >= count decreases count - hole
    const child = earlier_child(slots, left: 2 * hole + 1, count)
    when slots.at(index: child)
      is None ->
        stop
      is Some(below) ->
        stop when not before(below, other: call)
        edit slots.set(index: hole, item: below)
        hole = child
  if hole < slots.len
    edit slots.set(index: hole, item: call)

--- Adds `call` to the heap held in the first `count` slots of `slots`. A slot freed by an
--- earlier call of `dispatch_next` is used again before the list grows.
pub enqueue(edit slots: List[Call], edit count: Nat, call: Call) -> Unit
  requires count <= slots.len
  ensures count == old(count) + 1
  ensures count <= slots.len
=
  const hole = count
  count = count + 1
  if hole == slots.len
    slots = slots.append(item: call)
    sift_up(edit slots, call, slot: hole)
  else
    sift_up(edit slots, call, slot: hole)

--- The call that goes out next, left in the heap, or `None` when no call waits.
pub next_due(slots: List[Call], count: Nat) -> Option[Call]
  requires count <= slots.len
  ensures (result is None) == (count == 0)
=
  if count == 0 then None else slots.at(index: 0)

--- Takes the call that goes out next out of the heap, or gives `None` when no call waits. The
--- freed slot stays in `slots`, past the first `count`, for the next `enqueue`.
pub dispatch_next(edit slots: List[Call], edit count: Nat) -> Option[Call]
  requires count <= slots.len
  ensures (result is None) == (old(count) == 0)
  ensures old(count) > 0 implies count == old(count) - 1
  ensures old(count) == 0 implies count == 0
  ensures count <= slots.len
  ensures slots.len == old(slots).len
=
  if count == 0
    None
  else
    when slots.at(index: 0)
      is None -> None
      is Some(first_out) ->
        when slots.at(index: count - 1)
          is None -> None
          is Some(last) ->
            count = count - 1
            if count > 0
              sift_down(edit slots, call: last, slot: 0, count)
            Some(first_out)

--- `calls` arranged as a heap, in O(n): each parent, from the last one up to the root, moves
--- down past the children that go out before it.
pub heap_of(calls: List[Call]) -> List[Call]
  ensures result.len == calls.len
=
  const total = calls.len
  var slots = calls
  const parents = total / 2
  for step in 0..<parents
    const parent = parents - 1 - step
    when slots.at(index: parent)
      is None -> unit
      is Some(call) ->
        sift_down(edit slots, call, slot: parent, count: total)
  slots

--- A minute of the day as a 24-hour clock reading: 545 is "09:05".
pub clock(minute: Nat) -> Text = "{two_digits(minute / 60)}:{two_digits(minute mod 60)}"

--- `number` with a leading zero when it has one digit.
two_digits(number: Nat) -> Text = if number < 10 then "0{number}" else "{number}"

--- One line of the dispatch board for `call`.
pub describe(call: Call) -> Text = "#{call.ticket} {call.site}, due {clock(call.due)}"

--- Sends the call that goes out next to a crew, and prints it on the dispatch board.
send_crew(edit slots: List[Call], edit count: Nat) -> Unit
  requires count <= slots.len
  ensures old(count) > 0 implies count == old(count) - 1
  ensures count <= slots.len
  uses @console: Console[print]
=
  const next = dispatch_next(edit slots, edit count)
  when next
    is Some(call) -> @console.print("crew out: {describe(call)}")
    is None -> @console.print("no call waits")

pub main() -> Unit
  uses @console: Console[print]
=
  const overnight = [Call(ticket: 1, due: 660, site: "Harbor pump station"),
    Call(ticket: 2, due: 540, site: "Mill Road signal box"),
    Call(ticket: 3, due: 720, site: "Elm Street substation"),
    Call(ticket: 4, due: 495, site: "Riverside water main"),
    Call(ticket: 5, due: 540, site: "Depot lift 2"),
    Call(ticket: 6, due: 600, site: "School boiler")
  ]
  var slots = heap_of(overnight)
  var count: Nat = overnight.len
  @console.print("07:00, {count} calls waiting")
  send_crew(edit slots, edit count)
  send_crew(edit slots, edit count)
  const leak = Call(ticket: 7, due: 480, site: "North Gate gas leak")
  const barrier = Call(ticket: 8, due: 540, site: "Canal bridge barrier")
  enqueue(edit slots, edit count, call: leak)
  enqueue(edit slots, edit count, call: barrier)
  @console.print("07:20, in: {describe(leak)}; {describe(barrier)}")
  for until count == 0 or count > slots.len decreases count
    send_crew(edit slots, edit count)

--- The next state of a linear congruential generator, with the constants of the C standard's
--- example `rand`.
next_seed(seed: Nat) -> Nat = (seed * 1103515245 + 12345) mod 2147483648

--- `total` calls with tickets 1 up and pseudo-random deadlines from 06:00 to 17:59.
random_calls(total: Nat, seed: Nat) -> List[Call]
=
  var calls: List[Call] = []
  var state: Nat = seed
  for ticket in 1..total
    state = next_seed(state)
    calls = calls.append(item: Call(ticket, due: 360 + state mod 720, site: "test site"))
  calls

--- The deadlines of the first `count` slots of `heap`, in the order the heap gives them out.
drain(heap: List[Call], count: Nat) -> List[Int]
=
  var slots = heap
  var left: Nat = count
  var dues: List[Int] = []
  for until left == 0 or left > slots.len decreases left
    const next = dispatch_next(edit slots, count: edit left)
    when next
      is Some(call) ->
        dues = dues.append(item: call.due)
      is None -> unit
  dues

--- The deadlines of `calls` in the order the heap gives them out, after one `enqueue` each.
pushed_one_by_one(calls: List[Call]) -> List[Int]
=
  var slots: List[Call] = []
  var count: Nat = 0
  for call in calls
    stop when count > slots.len
    enqueue(edit slots, edit count, call)
  drain(slots, count)

--- The deadlines of `calls` in the order the heap gives them out, after `heap_of`.
arranged_at_once(calls: List[Call]) -> List[Int] = drain(heap_of(calls), count: calls.len)

--- The deadlines of `calls`.
dues_of(calls: List[Call]) -> List[Int] = calls.map(each: fn(call) -> call.due)

--- The deadline of `call` on the clock, or "none".
shown(call: Option[Call]) -> Text
=
  when call
    is Some(out) -> clock(out.due)
    is None -> "none"

--- Three calls in and out, then two more: what the heap gives out each time, and how many
--- slots its list holds at the end.
second_round() -> Text
=
  var slots: List[Call] = []
  var count: Nat = 0
  enqueue(edit slots, edit count, call: Call(ticket: 1, due: 600, site: "Depot lift 1"))
  enqueue(edit slots, edit count, call: Call(ticket: 2, due: 540, site: "Depot lift 2"))
  enqueue(edit slots, edit count, call: Call(ticket: 3, due: 720, site: "Depot lift 3"))
  const first = dispatch_next(edit slots, edit count)
  const second = dispatch_next(edit slots, edit count)
  const third = dispatch_next(edit slots, edit count)
  enqueue(edit slots, edit count, call: Call(ticket: 4, due: 900, site: "Depot lift 4"))
  enqueue(edit slots, edit count, call: Call(ticket: 5, due: 840, site: "Depot lift 5"))
  const before_refill = "{shown(first)} {shown(second)} {shown(third)}"
  "{before_refill}, then {drain(slots, count)} from {slots.len} slots"

test "three hundred random deadlines, pushed one by one, come out in order"
  do pushed_one_by_one(random_calls(total: 300, seed: 2026))
  expect result == sort(dues_of(random_calls(total: 300, seed: 2026)))

test "three hundred random deadlines, arranged at once, come out in order"
  do arranged_at_once(random_calls(total: 300, seed: 7))
  expect result == sort(dues_of(random_calls(total: 300, seed: 7)))

test "equal deadlines go out in ticket order"
  do heap_of([Call(ticket: 9, due: 540, site: "Canal bridge barrier"),
      Call(ticket: 3, due: 540, site: "Mill Road signal box")
    ])
  expect next_due(result, count: 2) == Some(Call(ticket: 3, due: 540, site: "Mill Road signal box"))

test "a freed slot is used again, and its old call never comes back"
  do second_round()
  expect result == "09:00 10:00 12:00, then [840, 900] from 3 slots"

test "an empty heap has no call due"
  do next_due([], count: 0)
  expect result == None
```

`una run .` prints the dispatch board for one morning. Two crews go out at 07:00, two calls arrive at 07:20, and the gas leak, due at 08:00, goes out next, ahead of calls that waited all night:

```text include="program/expected/output.txt"
07:00, 6 calls waiting
crew out: #4 Riverside water main, due 08:15
crew out: #2 Mill Road signal box, due 09:00
07:20, in: #7 North Gate gas leak, due 08:00; #8 Canal bridge barrier, due 09:00
crew out: #7 North Gate gas leak, due 08:00
crew out: #5 Depot lift 2, due 09:00
crew out: #8 Canal bridge barrier, due 09:00
crew out: #6 School boiler, due 10:00
crew out: #1 Harbor pump station, due 11:00
crew out: #3 Elm Street substation, due 12:00
```

Points worth reading in it:

- The loops in `main`, `drain` and `pushed_one_by_one` end on `count > slots.len`, or stop on it. That never happens: every operation keeps `count <= slots.len`, and its contract says so. But una 0.6.0 has no loop invariant, and a loop forgets every fact about the values it updates, beyond their types. The condition gives the fact back to the verifier at the start of each turn, so the next call's `requires` is proven there.
- In the same way, `if hole < slots.len` after each move is always true, and the `is None` arms of `slots.at` in the moves never run. `at` gives an `Option`, and the guards cost one comparison each.
- `next_due` and `dispatch_next` look at `count`, not at `slots.len`: once calls have gone out, the list is longer than the heap.
- The tests build 300 calls with deadlines from a linear congruential generator, push them one by one or arrange them with `heap_of`, take every call out, and compare the deadlines with the prelude's `sort`.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test dispatch "three hundred random deadlines, pushed one by one, come out in order" ... ok
test dispatch "three hundred random deadlines, arranged at once, come out in order" ... ok
test dispatch "equal deadlines go out in ticket order" ... ok
test dispatch "a freed slot is used again, and its old call never comes back" ... ok
test dispatch "an empty heap has no call due" ... ok

5 tests: 5 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| The parent of a slot comes before it, and the slot is one of its parent's two children | proven | The two `ensures` of `parent_of`, for every slot above 0. |
| A move down picks one of the two children, and never a free slot past `count` | proven | The `ensures` of `earlier_child`. |
| Every write into `slots` is inside the list | proven | The precondition of `set` at each call, from the loop conditions and the guards. |
| Every loop of a move, and the dispatch loop of `main`, ends | proven | The `decreases_bound` and `decreases_step` obligations of each `for until`. |
| A push raises `count` by one, a pop of a waiting call lowers it by one, and `count` never passes `slots.len` | proven | The `ensures` of `enqueue` and `dispatch_next`. |
| `next_due` and `dispatch_next` give `None` exactly when no call waits | proven | Their `ensures`. |
| `heap_of` gives a list as long as its input | proven | Its `ensures` on the length. |
| Calls go out by deadline, and on equal deadlines by ticket | tested | Two runs of 300 pseudo-random calls, one test of a tie, and the run. |
| A call that went out never comes back | tested | The test of a freed slot. |
| A pushed call is stored in the heap, and `heap_of` loses no call | tested | The two runs of 300 calls compare everything that comes out with the prelude's `sort` of what went in. |
| Every parent goes out before its children after each operation | not checked | A contract cannot read the elements of a list, so the heap property is stated here and shown only by the order the tests see. |
| A push or a pop takes O(log n) comparisons, `heap_of` O(n) | by construction | Each turn of a move goes one level up or down, and the tree has about log2 n levels. |
| The guards on `count > slots.len` and `hole < slots.len`, and the `None` arms, never change the result | by construction | Every operation keeps `count <= slots.len`, and a hole stays inside the list. |

Write the parent's slot as `child / 2`, the formula of a heap whose root is slot 1, and the package is refused:

```diff include="program..refused/1:src/dispatch.una"
--- a/src/dispatch.una
+++ b/src/dispatch.una
@@ -21,7 +21,7 @@
   ensures 0 <= result and result < child
   ensures child == 2 * result + 1 or child == 2 * result + 2
 =
-  (child - 1) / 2
+  child / 2
 
 --- Of the two children of one parent, the slot of the one that goes out first: `left`, or the
 --- slot after it when that slot is in the heap and its call goes out first.
```

`una check .` answers with [U5001](/docs/errors/U5001/): slot 2 is the right child of slot 0, and `2 / 2` names slot 1.

```text include="refused/1/expected/rendered.txt"
[U5001] Error: postcondition of `parent_of` is refuted
    ╭─[ src/dispatch.una:24:3 ]
    │
 22 │   ensures child == 2 * result + 1 or child == 2 * result + 2
    │           ─────────────────────────┬────────────────────────
    │                                    ╰────────────────────────── ensures clause
    │
 24 │   child / 2
    │   ────┬────
    │       ╰────── postcondition of `parent_of` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `child == 2 * result + 1 or child == 2 * result + 2` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-adbe98ef1a67 (postcondition) is refuted: child == 2 * result + 1 or child == 2 * result + 2
    │
    │ Note 2: counterexample: child = 2, result = 1
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

Compare the right child with the length of the list, where the heap ends at `count`:

```diff include="program..refused/2:src/dispatch.una"
--- a/src/dispatch.una
+++ b/src/dispatch.una
@@ -31,7 +31,7 @@
   ensures result < count
 =
   const right = left + 1
-  if right >= count
+  if right >= slots.len
     left
   else
     when slots.at(index: right)
```

The counterexample is a heap of one call in a list of two slots. Slot 1 holds a call that already went out, and the move down would bring it back:

```text include="refused/2/expected/rendered.txt"
[U5001] Error: postcondition of `earlier_child` is refuted
    ╭─[ src/dispatch.una:42:78 ]
    │
 31 │   ensures result < count
    │           ───────┬──────
    │                  ╰──────── ensures clause
    │
 42 │           is Some(left_call) -> if before(right_call, other: left_call) then right else left
    │                                                                              ──┬──
    │                                                                                ╰──── postcondition of `earlier_child` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `result < count` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-e50fb7031ea3 (postcondition) is refuted: result < count
    │
    │ Note 2: counterexample: count = 1, left = 0, result = 1, slots = List#0, slots.len = 2
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

Copy the measure of the move up into the move down, where the hole goes the other way:

```diff include="program..refused/3:src/dispatch.una"
--- a/src/dispatch.una
+++ b/src/dispatch.una
@@ -67,7 +67,7 @@
   ensures slots.len == old(slots).len
 =
   var hole: Nat = slot
-  for until 2 * hole + 1 >= count decreases count - hole
+  for until 2 * hole + 1 >= count decreases hole
     const child = earlier_child(slots, left: 2 * hole + 1, count)
     when slots.at(index: child)
       is None ->
```

The verifier finds a turn where `hole` grows, so nothing shows that the loop ends:

```text include="refused/3/expected/rendered.txt"
[U5001] Error: the measure `hole` may not decrease in this iteration
    ╭─[ src/dispatch.una:70:35 ]
    │
 70 │   for until 2 * hole + 1 >= count decreases hole
    │                                   ────┬────
    │                                       ╰────── the measure `hole` may not decrease in this iteration
    │
    │ Help 1: repair 1: make every iteration that goes on decrease `hole`, or end it with `stop`
    │
    │ Help 2: repair 2: choose a measure that each iteration decreases
    │
    │ Note 1: obligation ob-15fd686e20b1 (decreases_step) is refuted: hole
    │
    │ Note 2: counterexample: count = 2, hole = 0, slot = 0, slots = List#0, slots.len = 2
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

The binary heap is the same in every language: a flat array, the index formulas `2p + 1`, `2p + 2` and `(c - 1) / 2`, a move up and a move down. Most libraries ship it ready-made. The index arithmetic is usually trusted to a comment and to tests, and an off-by-one in it corrupts the order without an error. Here each formula has a contract that the verifier proves for every slot, each loop carries a measure that shows it ends, and the boundary between the heap and the free slots is a postcondition. What stays outside the proof is the heap property itself, as it would be in any language without quantifiers over a list.

## Limits

- **Use the standard library's queue.** `PriorityQueue` from `std.collections` is the queue for real code, and in una 0.5.5 it is much faster: 160,000 calls pushed and taken out took 0.59 s of user time with it, and 19 s with this heap, both under `una run` on the same machine. This entry exists to show the structure.
- **Stability.** `PriorityQueue` is stable: among equal priorities, the item pushed first comes out first, by a counter of pushes it keeps inside. This heap has no such counter. It breaks ties by the `ticket` field, so it gives arrival order only because the desk numbers tickets in arrival order. Two calls with the same deadline and the same ticket come out in an order that is the same on every run of the same operations, but that no rule of this heap states.
- **Decrease-key.** Neither has one. `PriorityQueue` cannot lower a waiting item's priority, so Dijkstra pushes a town again and skips the stale entry. A hand-built heap can add the operation with a table from ticket to slot, updated on every move, and then move the call up. This one does not.
- **Shape.** `PriorityQueue` is a 4-ary heap, generic over its item and priority, lowest or highest first. This one is binary, holds `Call` only, and orders by `before`.
- **Memory.** `PriorityQueue` shrinks its buffer by half when fewer than a quarter of its slots are in use. In una 0.6.0 no operation removes the last element of a `List`, so this heap keeps a list as long as the most calls that ever waited at once, and space is O(that peak).
- **Two values that must agree.** `slots` and `count` travel separately, and each operation requires `count <= slots.len`. A loop forgets that fact after each turn, so a caller that loops must state it again, as the loops in the program do. A record holding both could carry it in a refined type, but in una 0.6.0 a `set` on a list held in a record field copies the list, which would make a push O(n); `append` to such a list is in place (una#3065).
- **Not proven.** The heap property and the order of what comes out are tested, not proven. The contracts can speak of the length of `slots`, not of the calls in it.
- **Time.** The bounds are counts of comparisons and moves. Doubling the number of calls in a test run doubled the time of pushing them, about doubled the time of `heap_of`, and a little more than doubled the time of taking them all out, as O(log n) per pop predicts.
