---
pattern: 1
title: Command
summary: Requests must be recorded now and carried out later, listed, replayed or undone, by code that does not know who made them.
editions: ["0.5"]
codes: [U3006, U5001]
---

# Command

A request is a value of a kind, made by code that cannot act, and carried out later by one function that can.

## The problem

A home app has scenes. The evening scene turns the hall light on, dims the lounge to 30%, and turns the kitchen light off. The scene is made when the user saves it, and carried out when the evening comes. The app also shows the scene as a list before it runs, and it offers an undo of the scene. So a request must be something the app can keep, show, compare and reverse, not just a call that has already happened.

## How it works

A command turns a request into a value: what to do and to what, kept until something carries it out. Because it is a value, it can be put in a list, shown, compared, replayed, or turned into its opposite for an undo. Reach for it when requests are made at one time and carried out at another, or must be kept in a history or a queue. When a request is carried out at once and never kept, a direct call is simpler, and when the caller chooses how something is done rather than what is done, [Strategy](/patterns/design/strategy/) fits.

In this entry's program, the commands are made with no authority, and one function carries them out against the `Lights` capability:

```mermaid
flowchart TD
    accTitle: evening builds three commands as plain data with no uses clause, main describes them, perform_all hands each one to perform, the only function that uses the lights, and main maps undo over the recorded commands, from the last back, and hands the opposites to perform_all
    E["evening, with no uses: hall On, lounge Dim(level: 30, was: 100), kitchen Off"] --> L["a List of Command, plain data"]
    L --> D["main: describe each, a recorded line"]
    L --> PA["perform_all, with @lights = printed()"]
    PA -->|"each command, in order"| P{"perform: when command.act"}
    P -->|On| S1["@lights.switch(room, on: true)"]
    P -->|Off| S2["@lights.switch(room, on: false)"]
    P -->|"Dim(level)"| S3["@lights.dim(room, level)"]
    S1 --> H["handler printed: prints a lights line"]
    S2 --> H
    S3 --> H
    L -->|"each recorded command, from the last back"| U{"undo: when command.act"}
    U -->|On| U1["same room, Off"]
    U -->|Off| U2["same room, On"]
    U -->|"Dim(level, was)"| U3["same room, Dim(level: was, was: level)"]
    U1 --> UL["undoing: the List of opposites"]
    U2 --> UL
    U3 --> UL
    UL --> D2["main: describe each, an undo line"]
    UL -->|"perform_all(undoing), with @lights = printed()"| PA
```

A usual command object carries its own `execute` method; here a command has no action inside it, and `perform` is the one function that can act.

## Una's form

A command is data: a record kind that names the room and a sum kind that names the act. A dimming keeps the level it started from, so the data is enough to undo it, and both levels are a `Percent`, from 0 to 100, so a command cannot ask for a level the lights do not have.

```una include="program/src/home.una#Percent..Command"
--- A level of light, in percent of full.
pub kind Percent = Int in 0..100

--- What to do to the lights of one room. A dimming carries the level it starts from, `was`, so
--- it can be undone.
pub kind Act = On | Off | Dim(level: Percent, was: Percent)

--- One command: a room, and what to do to its lights. It is a value: it can be kept in a list,
--- shown, compared and carried out later.
pub kind Command
  room: Text
  act: Act
```

The code that makes commands needs no authority: `evening` builds a list of them and has no `uses` at all. One function, `perform`, interprets a command against a capability, and it is the only one that can touch the lights:

```una include="program/src/home.una#perform"
--- Carries out one command. The only function here that touches the lights.
pub perform(command: Command) -> Unit
  uses @lights: Lights[switch, dim]
=
  when command.act
    is On -> @lights.switch(command.room, on: true)
    is Off -> @lights.switch(command.room, on: false)
    is Dim(level) -> @lights.dim(command.room, level)
```

Undo is a pure function from a command to its opposite. Its `ensures` clauses say what an opposite is, and the verifier proves them for every command:

```una include="program/src/home.una#undo"
--- The command that undoes `command`: the same room, and the opposite act.
pub undo(command: Command) -> Command
  ensures result.room == command.room
  ensures (command.act is On) == (result.act is Off)
  ensures (command.act is Off) == (result.act is On)
  ensures (command.act is Dim) == (result.act is Dim)
=
  const room = command.room
  when command.act
    is On -> Command(room, act: Off)
    is Off -> Command(room, act: On)
    is Dim(level, was) -> Command(room, act: Dim(level: was, was: level))
```

What makes the form Una's own is that a command cannot be an object that carries its own action. A function value that uses a capability is second-class: it can be passed to a call, but not stored in a kind, kept in a list or returned. So the request and the authority to carry it out stay apart, and the header of `perform` is the one place that says what any command can do. [Kinds](/learn/kinds/), [choices](/learn/choices/), [capabilities](/learn/capabilities/) and [contracts](/learn/contracts/) are the chapters behind this page.

## The program

```una title="program/src/home.una" verified="check, run, test" include="program/src/home.una"
module home

import std.collections (to_stack)

--- A level of light, in percent of full.
pub kind Percent = Int in 0..100

--- What to do to the lights of one room. A dimming carries the level it starts from, `was`, so
--- it can be undone.
pub kind Act = On | Off | Dim(level: Percent, was: Percent)

--- One command: a room, and what to do to its lights. It is a value: it can be kept in a list,
--- shown, compared and carried out later.
pub kind Command
  room: Text
  act: Act

--- The lights of a house, as the program sees them.
pub capability Lights
  op switch(room: Text, on: Bool) -> Unit
  op dim(room: Text, level: Percent) -> Unit

--- The command that undoes `command`: the same room, and the opposite act.
pub undo(command: Command) -> Command
  ensures result.room == command.room
  ensures (command.act is On) == (result.act is Off)
  ensures (command.act is Off) == (result.act is On)
  ensures (command.act is Dim) == (result.act is Dim)
=
  const room = command.room
  when command.act
    is On -> Command(room, act: Off)
    is Off -> Command(room, act: On)
    is Dim(level, was) -> Command(room, act: Dim(level: was, was: level))

--- Carries out one command. The only function here that touches the lights.
pub perform(command: Command) -> Unit
  uses @lights: Lights[switch, dim]
=
  when command.act
    is On -> @lights.switch(command.room, on: true)
    is Off -> @lights.switch(command.room, on: false)
    is Dim(level) -> @lights.dim(command.room, level)

--- Carries out the commands of a list, in order.
pub perform_all(commands: List[Command]) -> Unit
  uses @lights: Lights[switch, dim]
=
  for command in commands
    perform(command)

--- A command, for a person to read.
pub describe(command: Command) -> Text
=
  when command.act
    is On -> "{command.room} on"
    is Off -> "{command.room} off"
    is Dim(level, was) -> "{command.room} from {was}% to {level}%"

--- Lights that print what they are told to do.
handler printed() for Lights
  uses @console: Console[print]
  op switch(room, on) =
    const state = if on then "on" else "off"
    @console.print("  lights: {room} {state}")
  op dim(room, level) = @console.print("  lights: {room} at {level}%")

--- Lights that do nothing: for tests.
handler unlit() for Lights
  op switch(room, on) = unit
  op dim(room, level) = unit

--- The evening scene: a list of commands, made now and carried out later.
pub evening() -> List[Command]
=
  const hall = Command(room: "hall", act: On)
  const lounge = Command(room: "lounge", act: Dim(level: 30, was: 100))
  const kitchen = Command(room: "kitchen", act: Off)
  [hall, lounge, kitchen]

pub main() -> Unit
  uses @console: Console[print]
=
  const scene = evening()
  for command in scene
    @console.print("recorded: {describe(command)}")
  perform_all(scene) with @lights = printed()
  const undoing = scene.to_stack().items().map(each: fn(command) -> undo(command))
  for command in undoing
    @console.print("undo: {describe(command)}")
  perform_all(undoing) with @lights = printed()

test "undoing a dimming goes back to the level it started from"
  do undo(Command(room: "lounge", act: Dim(level: 30, was: 100)))
  expect result == Command(room: "lounge", act: Dim(level: 100, was: 30))

test "undoing twice gives the command back"
  do undo(undo(Command(room: "hall", act: On)))
  expect result == Command(room: "hall", act: On)

test "carrying out a dimming dims the lights and switches none"
  given @lights = unlit()
  do perform(Command(room: "lounge", act: Dim(level: 30, was: 100)))
  expect performed @lights.dim
  expect not performed @lights.switch
```

`una run .` prints the scene as it was recorded, then what the lights are told when it runs, then the undo of the scene. `main` takes the recorded commands from the last back, with `to_stack` and `items` of `std.collections` ([section 10.6](/learn/collections/the-collections-module/#s10-6)), turns each into its opposite with `undo`, and carries the opposites out the same way:

```text include="program/expected/output.txt"
recorded: hall on
recorded: lounge from 100% to 30%
recorded: kitchen off
  lights: hall on
  lights: lounge at 30%
  lights: kitchen off
undo: kitchen on
undo: lounge from 30% to 100%
undo: hall off
  lights: kitchen on
  lights: lounge at 100%
  lights: hall off
```

Three things to read in it:

- `evening` returns a `List[Command]`. A list of commands can be kept, shown and run as many times as needed, because it is plain data.
- `describe` and `perform` read the same command in two ways. A third reading, such as saving a scene to a file, would be one more function by `when`, and no change to `Command`.
- Two tests run no lights at all. A command is compared with `==`, so `undo` is tested like any other pure function. The third installs `unlit`, lights that do nothing, and reads which operations `perform` asked for.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test home "undoing a dimming goes back to the level it started from" ... ok
test home "undoing twice gives the command back" ... ok
test home "carrying out a dimming dims the lights and switches none" ... ok

3 tests: 3 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| Only `perform` and the functions that call it can touch the lights | proven | The `uses` clauses: `evening`, `undo` and `describe` are public and declare none. |
| No command carries authority of its own | proven | A rule of the checker: a function type with `uses` cannot be stored in a kind. |
| Undo keeps the room, turns on into off and off into on, and a dimming into a dimming | proven | The four `ensures` of `undo`, for every command. |
| Every act is handled by `undo`, `perform` and `describe` | proven | A rule of the checker: a `when` over a sum kind with no `else` names every variant. |
| Undoing a dimming restores the level, and undoing twice gives the command back | tested | Two tests, for the inputs they name. The `ensures` do not state the swap of the two levels. |
| The undo runs from the last command back | tested | `una run .` prints the undo lines in that order, as `expected/output.txt` holds them. |
| `perform` dims the lights for a dimming and switches none | tested | One test, with `expect performed` and `expect not performed` on a stand-in that does nothing. |
| The house's lights do what they are told | assumed | `printed` stands in for them here; real lights would be a handler over a service of the host. |

Try to make a command that carries its own action, as an object with an execute method would:

```diff include="program..refused/1:src/home.una"
--- a/src/home.una
+++ b/src/home.una
@@ -14,6 +14,11 @@
 pub kind Command
   room: Text
   act: Act
+
+--- A command that carries its own action, as an object with an execute method would.
+pub kind Task
+  name: Text
+  run: fn() -> Unit uses @lights: Lights[switch, dim]
 
 --- The lights of a house, as the program sees them.
 pub capability Lights
```

`una check .` answers with [U3006](/docs/errors/U3006/):

```text include="refused/1/expected/rendered.txt"
[U3006] Error: field `run` of `Task` has a function type with `uses` or `fails`, which a kind cannot store
    ╭─[ src/home.una:21:8 ]
    │
 21 │   run: fn() -> Unit uses @lights: Lights[switch, dim]
    │        ───────────────────────┬──────────────────────
    │                               ╰──────────────────────── field `run` of `Task` has a function type with `uses` or `fails`, which a kind cannot store
    │
    │ Note: run `una explain U3006` for an explanation
────╯
```

Get the undo of `Off` wrong, and two promises of `undo` are broken at once:

```diff include="program..refused/2:src/home.una"
--- a/src/home.una
+++ b/src/home.una
@@ -30,7 +30,7 @@
   const room = command.room
   when command.act
     is On -> Command(room, act: Off)
-    is Off -> Command(room, act: On)
+    is Off -> Command(room, act: Off)
     is Dim(level, was) -> Command(room, act: Dim(level: was, was: level))
 
 --- Carries out one command. The only function here that touches the lights.
```

`una check .` answers with [U5001](/docs/errors/U5001/) twice, with the same counterexample: an `Off` command whose undo is `Off` again.

```text include="refused/2/expected/diagnostics.txt"
error U5001 at src/home.una:33:15: postcondition of `undo` is refuted
  counterexample: command = "Command#0", command.act = "Off", command.room = "Text#0", result = "Command#1", result.act = "Off"
error U5001 at src/home.una:33:15: postcondition of `undo` is refuted
  counterexample: command = "Command#0", command.act = "Off", command.room = "Text#0", result = "Command#1", result.act = "Off"
```

## What it replaces elsewhere

The Command pattern is often written as an interface with an `execute` method, and one class per kind of request, each holding a reference to the thing it acts on. A queue or a history holds the objects, and undo is a second method on each class. That makes a command a closed box: it can be run, but not shown or compared, and what it may touch is decided by the reference it holds. Where a language has sum types, requests are often plain data already, as here.

In Una the request is open data, and the action is one interpreter with a `uses` clause. A new reading of the commands is a new function, and a new act is one new variant, which the checker then asks every `when` to handle.

## Limits

- A command cannot capture what it needs to run. Everything it needs is in its fields, or in the handler installed where it is performed.
- The verifier does not run `undo` inside a contract: a clause may call only predicates. So "undo twice gives the command back" is tested, not proven, and the `ensures` state only the shape of the opposite.
- `undo` trusts `was`. A dimming recorded with the wrong starting level is undone to the wrong level; nothing reads the lights to check it.
- A handler holds no state between calls, so the history for undo is a value the program keeps and passes, not something the lights remember.
- The undo takes back the whole scene, never one command of it. A history of many scenes, undone one scene at a time, would be a `Stack` of scenes the program keeps, as the [saga](/patterns/distributed/saga/) entry keeps its compensations.
