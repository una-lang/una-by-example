# Patterns

Each entry here takes one known problem, a data structure, an algorithm or a design pattern, and shows the form its solution takes in Una. The form is often not the one other languages use: where another language reaches for an interface, a singleton or a mocking library, Una has capabilities, handlers, contracts and labels, and the entry says what each of them buys.

Every entry has the same six parts: the problem, Una's form, the program, what is proven, tested and assumed, what it replaces elsewhere, and its limits. Every program is a package that `una check` accepts, `una run` runs and `una test` passes, and every refusal shown is one `una check` gives.

The groups:

- [Structures and algorithms](/patterns/structures-and-algorithms/): searches, sorts, trees and graphs, with the bounds and sizes their headers promise.
- [Design](/patterns/design/): the problems of the classic design patterns and of more recent ones.
- [Distributed](/patterns/distributed/): calls over a network that fail, come late or arrive twice, and the forms Una gives their answers.
