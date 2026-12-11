# Design

The problems the design patterns solve, and the form each solution takes in Una. An entry is named after the pattern that is known for the problem. Its program is often not a translation of that pattern: Una has no inheritance, no global mutable state and no ambient authority, and each entry says what stands in their place.

- [Strategy](/patterns/design/strategy/): a rule you can swap, with a promise it must keep.
- [Template method](/patterns/design/template-method/): a fixed sequence that owns its result, and steps that each keep a promise.
- [Builder](/patterns/design/builder/): a draft you fill in steps, and a finished kind that only whole values can enter.
- [Facade](/patterns/design/facade/): one function in front of three services, with a header that lists everything it may touch.
- [Singleton](/patterns/design/singleton/): one thing for the whole program, installed once where it starts, and named by every function that reads it.
- [Dependency injection](/patterns/design/dependency-injection/): services named in each header, chosen once where the program starts, and never kept in a field.
- [Observer](/patterns/design/observer/): a change announced through a capability, and listeners that are data, not stored callbacks.
- [Decorator](/patterns/design/decorator/): a handler that uses the capability it provides, stacked with `with`, and held to the same promise.
- [Adapter](/patterns/design/adapter/): a handler of one capability over another, proven against the contracts of both.
- [Command](/patterns/design/command/): requests as values of a kind, carried out later by the one function that holds the authority.
- [State](/patterns/design/state/): stages as the variants of a kind, and one total `when` that the checker keeps complete.
- [Typestate](/patterns/design/typestate/): the stage as a type parameter, `Order[Paid]`, so a step taken in the wrong stage does not compile.
- [Visitor](/patterns/design/visitor/): a tree as a sum kind, and each operation one function by `when`.
- [Chain of responsibility](/patterns/design/chain-of-responsibility/): a chain built as data, walked by one function that promises who it finds and declares when nobody takes the request.
- [Factory method](/patterns/design/factory-method/): the step that creates is an operation of a capability, and every handler that makes the value keeps the promise the procedure relies on.
- [Abstract factory](/patterns/design/abstract-factory/): a family as one capability with an operation per part, installed whole by one `with`, and refused when a part is missing.
- [Prototype](/patterns/design/prototype/): a copy bound to a `var` and changed field by field, with the original out of reach and every field still in its type.
- [Bridge](/patterns/design/bridge/): reports as functions and backends as handlers, each side growing without the other, and each report held to the operations its header names.
- [Composite](/patterns/design/composite/): files and directories as one kind, one recursive function for both, and a refinement that holds at every depth.
- [Flyweight](/patterns/design/flyweight/): each distinct value kept once in a table, and an index whose range the function that hands it out promises.
- [Proxy](/patterns/design/proxy/): a stand-in with a capability of its own, whose contract carries the check, and callers whose headers cannot reach around it.
- [Interpreter](/patterns/design/interpreter/): a grammar as a sum kind, run by one function that fails as a value and is proven never to divide by zero.
- [Iterator](/patterns/design/iterator/): a cursor that is a value, refined to stay in its range, with steps proven to move forward and leave no gap.
- [Mediator](/patterns/design/mediator/): parts that send requests as data, and one function that owns the shared state, the only channel back and a proven rule.
- [Memento](/patterns/design/memento/): snapshots that are plain values, in an undo history whose bound is part of its type.
- [Verified component](/patterns/design/verified-component/): one decision proven in Una, built into an executable, and called from Python over HTTP and JSON, with no foreign code.
