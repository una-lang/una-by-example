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
- [Visitor](/patterns/design/visitor/): a tree as a sum kind, and each operation one function by `when`.
- [Chain of responsibility](/patterns/design/chain-of-responsibility/): a chain built as data, walked by one function that promises who it finds and declares when nobody takes the request.
