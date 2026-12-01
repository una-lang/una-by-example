# Design

The problems the design patterns solve, and the form each solution takes in Una. An entry is named after the pattern that is known for the problem. Its program is often not a translation of that pattern: Una has no inheritance, no global mutable state and no ambient authority, and each entry says what stands in their place.

- [Strategy](/patterns/design/strategy/): a rule you can swap, with a promise it must keep.
- [Template method](/patterns/design/template-method/): a fixed sequence that owns its result, and steps that each keep a promise.
- [Builder](/patterns/design/builder/): a draft you fill in steps, and a finished kind that only whole values can enter.
- [Facade](/patterns/design/facade/): one function in front of three services, with a header that lists everything it may touch.
- [Singleton](/patterns/design/singleton/): one thing for the whole program, installed once where it starts, and named by every function that reads it.
- [Dependency injection](/patterns/design/dependency-injection/): services named in each header, chosen once where the program starts, and never kept in a field.
