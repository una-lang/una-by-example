# Distributed

The problems of programs that talk to other programs over a network: calls that fail, answers that come late or never, and requests that arrive twice. An entry is named after the pattern that is known for the problem. In Una the network is a capability, so a public function that may call it, or wait, says so in its header, and each program here stands in for the network with handlers written in Una. What the real network does is assumed, and each entry says so. A real client over the host's `Http` is not a plain swap: its responses and failures are labeled `internal`, and the entries say what that changes.

- [Retry with backoff](/patterns/distributed/retry-with-backoff/): tries that stop, waits that grow, and a longest wait the verifier proves.
- [Timeout](/patterns/distributed/timeout/): a deadline in milliseconds the checker counts, and a time-out handled at the call like any failure.
- [Circuit breaker](/patterns/distributed/circuit-breaker/): a state the calling loop owns, and a proof that an open breaker refuses and keeps its state.
- [Idempotent receiver](/patterns/distributed/idempotent-receiver/): a ledger of keys passed with `edit`, and a contract on how it grows.
- [Scatter-gather](/patterns/distributed/scatter-gather/): one task per service, a deadline in each, and replies gathered as values, never through shared state.
- [Saga](/patterns/distributed/saga/): remote steps that may fail, undo steps that may not, and a header that lists both.
- [Rate limiter](/patterns/distributed/rate-limiter/): a token bucket the sending loop owns, with a count its type keeps from 0 to the burst.
