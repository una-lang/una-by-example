# Structures and algorithms

The classic algorithms and data structures, and the form each takes in Una. The algorithm is often the same as everywhere else. What changes is what its header promises: the bounds of every index, the size of every result, a loop whose number of turns is fixed. Each entry says which of those the verifier proves, which the tests show, and which nothing checks.

- [Binary search](/patterns/structures-and-algorithms/binary-search/): halve a sorted range, with every index proven inside the list.
- [Merge sort](/patterns/structures-and-algorithms/merge-sort/): split, sort, merge, with the length of every step proven.
- [Binary search tree](/patterns/structures-and-algorithms/binary-search-tree/): a recursive kind you write, and the ordered `Set` whose membership the verifier knows.
- [Breadth-first search](/patterns/structures-and-algorithms/breadth-first-search/): hops across a network in waves, with every write proven inside the table and a loop that always ends.
- [Dijkstra's shortest paths](/patterns/structures-and-algorithms/dijkstra/): a priority queue of towns, and road lengths that a refinement type keeps from being negative.
- [Kruskal's minimum spanning tree](/patterns/structures-and-algorithms/kruskal/): the cheapest cables first, and a union-find table proven never to be written outside itself.
- [Prim's minimum spanning tree](/patterns/structures-and-algorithms/prim/): one tree grown from a start site through a priority queue, with each cable proven to bring in a new site.
- [Binary heap](/patterns/structures-and-algorithms/binary-heap/): a priority queue on one flat list, with its index formulas proven and every move proven to end.
- [Union-find](/patterns/structures-and-algorithms/union-find/): groups that only merge, kept shallow by union by rank and path compression, with every write proven inside its table.
- [Floyd-Warshall, all-pairs shortest paths](/patterns/structures-and-algorithms/floyd-warshall/): a table of travel times between all depots, "no route" as a value, and no negative time let in.
- [Topological sort](/patterns/structures-and-algorithms/topological-sort/): steps in an order that respects what each waits for, and a cycle as a declared failure.
- [Longest common subsequence](/patterns/structures-and-algorithms/longest-common-subsequence/): dynamic programming over two rows, with every write proven inside its row.
- [0/1 knapsack](/patterns/structures-and-algorithms/knapsack/): parcels for one van, from one row filled from the largest room down, with the weight of the load proven within the van.
- [Bloom filter](/patterns/structures-and-algorithms/bloom-filter/): "certainly not" or "maybe" from an array of bits, with each bit position proven inside it and false positives measured.
- [Trie](/patterns/structures-and-algorithms/trie/): every product code that starts with what a clerk typed, in order, with every node the insertion steps to proven inside the trie.
- [Fenwick tree](/patterns/structures-and-algorithms/fenwick-tree/): takings to any day and refunds on past days, both in O(log n), with every place the loops touch proven inside the list.
- [Portfolio covariance](/patterns/structures-and-algorithms/portfolio-covariance/): the risk of a mix of assets from matrix kernels, with the shape of every product proven and the order of every sum fixed.
- [LRU cache](/patterns/structures-and-algorithms/lru-cache/): a map and a ring of slots, O(1) list steps per get and put, and a proof that the cache never exceeds its capacity.
- [Sweep line over intervals](/patterns/structures-and-algorithms/sweep-line/): the most meeting rooms in use at once, from events sorted once and walked once, with every read proven inside the list.
- [Ring buffer](/patterns/structures-and-algorithms/ring-buffer/): fixed cells used again and again, with every slot and the count kept in range by refinement types.
- [Knuth-Morris-Pratt string search](/patterns/structures-and-algorithms/knuth-morris-pratt/): every match in one pass over the text, with each fallback loop proven to end.
- [LSD radix sort](/patterns/structures-and-algorithms/radix-sort/): five stable passes by postal-code digit, with every digit and every bucket index proven in range.
- [IBAN check digits](/patterns/structures-and-algorithms/iban-check-digits/): the mod-97 check one character at a time, with the remainder proven below 97 at every step.
- [Billing dates](/patterns/structures-and-algorithms/billing-dates/): monthly due dates from an anchor day, with every date proven to exist, leap years included.
