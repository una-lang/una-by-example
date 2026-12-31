# Distributed

The problems of programs that talk to other programs over a network: calls that fail, answers that come late or never, and requests that arrive twice. An entry is named after the pattern that is known for the problem. In Una the network is a capability, so a public function that may call it, or wait, says so in its header, and a program here that calls a remote service stands in for the network with handlers written in Una. Where the parties are only values passed between functions, as in the leader lease and the logical clocks, one program plays every party, and its page says so. What the real network does is assumed, and each entry says so. A real client over the host's `Http` is not a plain swap: its responses and failures are labeled `internal`, and the entries say what that changes.

- [Retry with backoff](/patterns/distributed/retry-with-backoff/): tries that stop, waits that grow, and a longest wait the verifier proves.
- [Timeout](/patterns/distributed/timeout/): a deadline in milliseconds the checker counts, and a time-out handled at the call like any failure.
- [Circuit breaker](/patterns/distributed/circuit-breaker/): a state the calling loop owns, and a proof that an open breaker refuses and keeps its state.
- [Idempotent receiver](/patterns/distributed/idempotent-receiver/): a ledger of keys passed with `edit`, and a contract the verifier proves on how it grows (design by contract).
- [Scatter-gather](/patterns/distributed/scatter-gather/): one task per service, a deadline in each, and replies gathered as values, never through shared state.
- [Saga](/patterns/distributed/saga/): a list of remote steps that may fail, a stack of undos that may not, and a header that lists both.
- [Rate limiter](/patterns/distributed/rate-limiter/): a token bucket the sending loop owns, with a count its refinement type keeps from 0 to the burst on every path.
- [Transactional outbox](/patterns/distributed/transactional-outbox/): a change and the message that announces it written in one step, and a relay that publishes until each is confirmed.
- [Two-phase commit](/patterns/distributed/two-phase-commit/): votes folded into one decision, where a no or a missing answer aborts every participant.
- [Leader lease](/patterns/distributed/leader-lease/): an expiring lease, and a storage whose proven contract refuses a write with a token below the last it accepted.
- [Quorum](/patterns/distributed/quorum/): sizes whose refinement type carries R + W > N, proven to leave R + W - N, the least overlap of the two quorums, at 1 or more.
- [Consistent hashing](/patterns/distributed/consistent-hashing/): keys and virtual nodes on a ring, an owner found by binary search in O(log n), and every position proven in range.
- [Logical clocks](/patterns/distributed/logical-clocks/): Lamport times and vector clocks, with contracts on the order they keep, and conflicts found.
- [Bulkhead](/patterns/distributed/bulkhead/): a pool of slots per dependency, a refinement type that bounds each pool, and a proof that filling one leaves the others unchanged.
- [Backpressure](/patterns/distributed/backpressure/): a buffer, bounded by a refinement type, that tells its producer to slow down, and a rate that halves and recovers.
- [Dead-letter queue](/patterns/distributed/dead-letter-queue/): bounded tries, then the message set aside with its reason, and a refinement type that keeps handled plus set aside equal to taken.
- [Hedged requests](/patterns/distributed/hedged-requests/): a second request after a percentile delay, the first answer taken, and a budget on hedges.
- [Heartbeat](/patterns/distributed/heartbeat/): a standby the host calls every 500 ms, a count of silent ticks with proven rules, and a takeover that is never undone.
- [Write-ahead log](/patterns/distributed/write-ahead-log/): each change in a log before it is applied, and a replay proven to apply only committed legs, never one twice.
- [Anti-entropy with a Merkle tree](/patterns/distributed/merkle-anti-entropy/): two replicas compare trees of hashes from the root down, and exchange only the buckets that differ.
- [Data redaction](/patterns/distributed/data-redaction/): personal data labeled, a vendor that accepts nothing above `internal`, and one release the build report lists.
- [Small-cell suppression](/patterns/distributed/small-cell-suppression/): salaries labeled secret, one reviewed release of a team's mean pay, and a threshold of five that review keeps, not proof.
- [API token confinement](/patterns/distributed/api-token-confinement/): a token labeled secret, one operation that accepts it, and no log, error or decision it can reach.
