---
pattern: 1
title: Memento
summary: An editor must take back changes, which means keeping earlier states that nothing may alter, and not keeping so many that memory grows without end.
editions: ["0.5"]
codes: [U5001]
---

# Memento

A snapshot is the state itself, since a value never changes, and the history of snapshots is a queue whose bound is in its type.

## The problem

A person types a message, erases a word, types another, and wants to go back two steps, then forward one. The editor must keep the states it can return to, exactly as they were, and must not let any other code change one while it waits in the history. It must also stop somewhere: a history that keeps every state of a long session grows until it is a problem, so only the newest few are kept, and the oldest is dropped.

## How it works

A memento is a saved state of one part of a program, kept so that the state can be restored later by code that never looks inside it. Editors use it for undo and redo, and it fits whenever the state is small enough to keep whole a few times over. A bound on how many states are kept is part of the design, or the history grows with the session. When the state is large and each change is small, keeping the changes and their inverses costs less, which is the [Command](/patterns/design/command/) form.

The editor of this entry moves whole drafts between two bounded queues, shown as they stand after the fifth action of the run:

```mermaid
flowchart LR
    accTitle: After the fifth action the past holds revisions 2, 3 and 4, the screen shows revision 5 and the future is empty. make, undo and redo move drafts between them, and remember dropped revisions 0 and 1 when the past would hold 4
    P["past, at most 3, oldest first: r2, r3, r4"]
    D["on screen: r5"]
    F["future, at most 3: empty"]
    X["dropped by remember: r0, r1"]
    D -->|"make: the screen draft goes in at the back, and the future is emptied"| P
    P -->|"undo: pop_back, or nothing changes if it is empty"| D
    D -->|"undo: the screen draft goes in at the back"| F
    F -->|"redo: pop_back, or nothing changes if it is empty"| D
    D -->|"redo: the screen draft goes in at the back"| P
    P -->|"remember: pop at the front when 4 are held"| X
```

The usual form copies the originator's fields into a separate memento object hidden from a caretaker; here the snapshot is the draft value itself, since a kept draft cannot be changed through another name.

## Una's form

The state of the document is a value of a record, `Draft`. In Una a value never changes: a function that "changes" a draft answers a new one, and every other holder of the old one still has it as it was. So the snapshot needs no copy and no protection. It is the draft itself.

The history is a `Queue` from [`std.collections`](/learn/collections/the-collections-module/#s10-6), open at both ends: new drafts go in at the back, undo takes from the back, and the oldest leaves from the front. Its bound is a [refined kind](/learn/contracts/), so it is a type, and every function that answers a `History` must prove it holds:

```una include="program/src/editor.una#depth..Editor"
--- Drafts kept for undo, and for redo, at most.
const depth: Nat = 3

--- Drafts an editor can go back to, the oldest first: never more than `depth`.
pub kind History = Queue[Draft] where it.len <= depth

--- An editor: the draft on screen, the drafts before it, and the drafts an undo left behind.
pub kind Editor
  draft: Draft
  past: History
  future: History
```

`remember` is the one function that adds to a history. It pushes, then drops the oldest when the queue is one too long. The contracts of `push` and `pop` say what each does to the length, and from them the verifier proves the result is a `History`:

```una include="program/src/editor.una#remember"
--- The history with `draft` kept as the newest, and the oldest dropped when there are more
--- than `depth`.
pub remember(history: History, draft: Draft) -> History
=
  var kept = history
  edit kept.push(item: draft)
  if kept.len > depth
    const oldest = edit kept.pop()
    unit
  kept
```

What makes the form Una's own is that both promises of the pattern come from the language. That a snapshot cannot be altered is the meaning of a value. That the history stays small is a proof, for every editor any code can build.

## The program

:::steps
```una title="program/src/editor.una" verified="check, run, test" include="program/src/editor.una"
module editor

import std.collections (Queue, empty_queue)

--- The state of the document: its text, and how many changes made it.
pub kind Draft
  text: Text
  revision: Nat

--- A change a person makes to the text.
pub kind Change = Typed(words: Text) | Erased(count: Nat)

--- Drafts kept for undo, and for redo, at most.
const depth: Nat = 3

--- Drafts an editor can go back to, the oldest first: never more than `depth`.
pub kind History = Queue[Draft] where it.len <= depth

--- An editor: the draft on screen, the drafts before it, and the drafts an undo left behind.
pub kind Editor
  draft: Draft
  past: History
  future: History

--- An editor on an empty text, with nothing to undo or redo.
pub opened() -> Editor = Editor(draft: Draft(text: "", revision: 0), past: empty_queue(),
  future: empty_queue()
)

--- The history with `draft` kept as the newest, and the oldest dropped when there are more
--- than `depth`.
pub remember(history: History, draft: Draft) -> History
=
  var kept = history
  edit kept.push(item: draft)
  if kept.len > depth
    const oldest = edit kept.pop()
    unit
  kept

--- The draft after one change. The text is the originator's own business: the history never
--- looks inside a draft.
pub changed(draft: Draft, change: Change) -> Draft
=
  when change
    is Typed(words) -> Draft(text: "{draft.text}{words}", revision: draft.revision + 1)
    is Erased(count) ->
      const keep = max(draft.text.len - count, b: 0)
      Draft(text: draft.text.slice(start: 0, end: keep), revision: draft.revision + 1)

--- Makes a change: the draft on screen is kept for undo, and nothing is left to redo.
pub make(editor: Editor, change: Change) -> Editor = Editor(draft: changed(editor.draft, change),
  past: remember(editor.past, draft: editor.draft), future: empty_queue()
)

--- Goes back one draft, and keeps the one on screen for redo. With nothing to undo, it
--- changes nothing.
pub undo(editor: Editor) -> Editor
=
  var past = editor.past
  const newest = edit past.pop_back()
  when newest
    is Some(draft) -> Editor(draft, past, future: remember(editor.future, draft: editor.draft))
    is None -> editor

--- Goes forward one draft, the reverse of `undo`.
pub redo(editor: Editor) -> Editor
=
  var future = editor.future
  const newest = edit future.pop_back()
  when newest
    is Some(draft) -> Editor(draft, past: remember(editor.past, draft: editor.draft), future)
    is None -> editor

--- What a person does in the editor.
pub kind Action = Make(change: Change) | Undo | Redo

--- The editor after one action.
pub act(editor: Editor, action: Action) -> Editor
=
  when action
    is Make(change) -> make(editor, change)
    is Undo -> undo(editor)
    is Redo -> redo(editor)

--- The action, in a few words.
pub describe(action: Action) -> Text
=
  when action
    is Make(change) ->
      when change
        is Typed(words) -> "type \"{words}\""
        is Erased(count) -> "erase {count}"
    is Undo -> "undo"
    is Redo -> "redo"

--- The editor in one line: its text, its revision, and what it can undo and redo.
pub status(editor: Editor) -> Text = "\"{editor.draft.text}\" r{editor.draft.revision}, {editor.past.len} to undo, {editor.future.len} to redo"

pub main() -> Unit
  uses @console: Console[print]
=
  const session = [Make(Typed(words: "Dear team,")), Make(Typed(words: " the launch moves")),
    Make(Typed(words: " to May.")), Make(Erased(count: 5)), Make(Typed(words: " June.")), Undo,
    Undo, Redo, Redo, Redo, Undo, Undo, Undo, Undo
  ]
  var editor = opened()
  for action in session
    editor = act(editor, action)
    @console.print("{describe(action)}: {status(editor)}")

--- The editor after each action of `actions`, in order.
pub replay(actions: List[Action]) -> Editor = actions.fold(initial: opened(),
  step: fn(editor, action) -> act(editor, action)
)

test "undo gives back the draft before the change"
  do replay([Make(Typed(words: "Dear")), Make(Typed(words: " team")), Undo]).draft
  expect result == Draft(text: "Dear", revision: 1)

test "redo gives back the draft that undo left"
  do replay([Make(Typed(words: "Dear")), Make(Typed(words: " team")), Undo, Redo]).draft
  expect result == Draft(text: "Dear team", revision: 2)

test "a change after an undo leaves nothing to redo"
  do replay([Make(Typed(words: "Dear")), Undo, Make(Typed(words: ","))]).future.len
  expect result == 0

test "the history keeps only the newest drafts"
  do replay([Make(Typed(words: "Dear")), Make(Typed(words: " team")), Make(Typed(words: ",")),
      Make(Typed(words: " hello")), Make(Typed(words: "."))
    ]).past.len
  expect result == 3

test "undo with nothing to undo changes nothing"
  do replay([Undo]) == opened()
  expect result == true
```

1. **`fn(editor, action) -> act(editor, action)`.** [`fold`](/learn/collections/functions-over-lists-map-filter-and-fold/) calls the lambda once for each action, in order. Its first parameter, `editor`, is the accumulator: `opened()` at the start, then what the lambda gave for the action before. The second, `action`, is the action at hand. So `replay` gives the editor after the last action, as the loop of `main` does one action at a time.
:::

`una run .` plays a session of fourteen actions, and prints the editor after each:

```text include="program/expected/output.txt"
type "Dear team,": "Dear team," r1, 1 to undo, 0 to redo
type " the launch moves": "Dear team, the launch moves" r2, 2 to undo, 0 to redo
type " to May.": "Dear team, the launch moves to May." r3, 3 to undo, 0 to redo
erase 5: "Dear team, the launch moves to" r4, 3 to undo, 0 to redo
type " June.": "Dear team, the launch moves to June." r5, 3 to undo, 0 to redo
undo: "Dear team, the launch moves to" r4, 2 to undo, 1 to redo
undo: "Dear team, the launch moves to May." r3, 1 to undo, 2 to redo
redo: "Dear team, the launch moves to" r4, 2 to undo, 1 to redo
redo: "Dear team, the launch moves to June." r5, 3 to undo, 0 to redo
redo: "Dear team, the launch moves to June." r5, 3 to undo, 0 to redo
undo: "Dear team, the launch moves to" r4, 2 to undo, 1 to redo
undo: "Dear team, the launch moves to May." r3, 1 to undo, 2 to redo
undo: "Dear team, the launch moves" r2, 0 to undo, 3 to redo
undo: "Dear team, the launch moves" r2, 0 to undo, 3 to redo
```

Three things to read in it:

- From the third change on, the history holds 3 drafts and stays at 3: at each later change, `remember` drops the oldest. That is why undo goes back no further than revision 2, and the last undo changes nothing.
- `undo` keeps the draft on screen for `redo`, and a new change empties `future`, as editors do. The third `redo` finds nothing and changes nothing.
- `changed` is the only function that reads the text. `remember`, `undo` and `redo` move drafts without looking inside them, which is the caretaker's part in the classic pattern.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test editor "undo gives back the draft before the change" ... ok
test editor "redo gives back the draft that undo left" ... ok
test editor "a change after an undo leaves nothing to redo" ... ok
test editor "the history keeps only the newest drafts" ... ok
test editor "undo with nothing to undo changes nothing" ... ok

5 tests: 5 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| No history holds more than 3 drafts, the undo and the redo history alike | proven | The refinement of `History`, `it.len <= depth`, for every value that `remember`, `undo`, `redo` and `opened` answer. |
| A draft kept in the history is never altered | proven | A rule of the checker: a value does not change, and a function that changes a draft answers a new one. |
| Erasing never cuts the text at a position outside it | proven | The precondition of `slice`, `0 <= keep and keep <= draft.text.len`, discharged in `changed` by the `max`. |
| Undo gives back the draft before the change, and redo the draft undo left | tested | Two tests. |
| A change after an undo leaves nothing to redo, and an undo with nothing to undo changes nothing | tested | Two tests. |
| The history keeps the newest drafts | tested | One test, after five changes; no contract says which drafts stay. |

Push without dropping the oldest:

```diff include="program..refused/1:src/editor.una"
--- a/src/editor.una
+++ b/src/editor.una
@@ -33,9 +33,6 @@
 =
   var kept = history
   edit kept.push(item: draft)
-  if kept.len > depth
-    const oldest = edit kept.pop()
-    unit
   kept
 
 --- The draft after one change. The text is the originator's own business: the history never
```

`una check .` answers with [U5001](/docs/errors/U5001/). The counterexample is the solver's model, not a run: a full history of 3, and one more draft makes 4.

```text include="refused/1/expected/rendered.txt"
[U5001] Error: refinement `result.len <= 3` is refuted
    ╭─[ src/editor.una:36:3 ]
    │
 17 │ pub kind History = Queue[Draft] where it.len <= depth
    │                                       ───────┬───────
    │                                              ╰───────── where clause
    │
 36 │   kept
    │   ──┬─
    │     ╰─── refinement `result.len <= 3` is refuted
    │
    │ Help 1: repair 1: add a guard (`if` or a `when` arm) that handles the values where `result.len <= 3` does not hold
    │
    │ Help 2: repair 2 (escape: checked; a runtime test replaces the static proof: the program fails at run time where the proof would have rejected it; it counts against `checked per module` in the `escapes` section of ita.una and is listed in the build report): check the value with `checked(value, result.len <= 3) else fail <Variant>`
    │
    │ Note 1: obligation ob-204f2805e1c9 (refinement) is refuted: result.len <= 3
    │
    │ Note 2: counterexample: draft = Draft#1, history = Queue#0, history.len = 3, kept.len = 4, result = Queue#1, result.len = 4
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

The Memento pattern is usually three classes. The originator, here the editor, writes its private fields into a memento object; the caretaker, here the history, holds mementos without reading them; and the memento's fields are hidden from the caretaker by visibility rules, so that only the originator can read them back. The copy into the memento is needed because the originator's fields change in place.

In Una nothing changes in place, so there is no copy to make and nothing to hide it from: the snapshot is the state, and holding it cannot harm it. The visibility the classic pattern sets up is here a choice of which functions read the text. The bound on the history, which elsewhere is a check in the code that adds to it, is part of the history's type.

## Limits

- `Draft`'s fields are public, so any code can read a snapshot. Nothing can change one, but nothing hides it either; the classic pattern's rule that only the originator reads it is not enforced here.
- Which drafts stay in the history, the newest, is tested, not proven. The contracts of the queue speak of its length, and of the item at each end, not of every item.
- A history of whole drafts costs a draft per step. For a long text, a history of changes and their inverses is smaller, and is the [Command](/patterns/design/command/) form; its correctness, that each inverse undoes its change, would then need its own proof.
- `depth` is a constant of the module. An editor that lets a person choose the depth needs the bound as a field, and a refinement that reads it.
