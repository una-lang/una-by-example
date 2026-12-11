---
pattern: 1
title: LRU cache
summary: A resolver must answer host names at once from a few cached addresses, and drop the name used least recently when the cache is full.
editions: ["0.5"]
codes: [U5001]
---

# LRU cache

A cache of host addresses that answers a cached name and stores a new one in O(1) list steps each, and drops the name used least recently when it is full, with a proof that it never holds more names than its capacity.

## The problem

A resolver turns host names into addresses. Asking the authoritative server costs a round trip each time, so the resolver keeps the last few answers in memory. Memory is bounded: the resolver holds at most a fixed number of names. When a new name arrives and there is no room, one name must go, and the one to drop is the one nobody has asked for in the longest time. A name asked for again stays. Every query passes through the cache, so a lookup that costs more as the cache grows slows every query.

## How it works

An LRU (least recently used) cache pairs two structures. A map from each cached key to the place where its entry lives answers "is it cached?" in one lookup. A doubly linked list of the entries keeps them in the order of their last use, the most recent first. Each entry knows the entry before it and the one after it, so it can be taken out of the list, and put back at the front, by rewriting a fixed number of links, wherever it is.

- **get** looks the key up in the map. If it is there, its entry moves to the front, and its value is the answer.
- **put** of a key already cached replaces its value and moves it to the front. A new key takes a fresh entry while there is room. When the cache is full, the new key takes over the entry at the back of the list, the least recently used one, and that entry's old key leaves the map.

Reach for it when recent use predicts the next use: name and address caches, pages in front of a slow store, decoded images, compiled queries. It fits less well when one long scan of keys used once would push every useful key out; a scan-resistant policy (two lists, or a frequency count) does better there. When entries expire by age, a time to live is added beside it.

The program keeps the list as a ring with one extra entry, the anchor, at slot 0. The anchor's next entry is the most recently used and its previous entry is the least recently used, so taking an entry out and putting it back never meets an end of the list. What the resolver does with each query:

```mermaid
flowchart TD
    accTitle: How the resolver answers a query. A cached name moves its slot just after the anchor and is answered from the cache. A name the zone does not know is answered no such host. A new name takes a fresh slot while the cache has room, and otherwise takes the slot just before the anchor, the least recently used, whose name leaves the map. Either way the slot moves just after the anchor and the address from the zone is the answer
    query{"query for a name"}
    cached["move its slot just after the anchor"]
    hit["answer: cached address"]
    zone{"does the zone know it?"}
    nohost["answer: no such host"]
    room{"room left?"}
    fresh["append a fresh slot just after the anchor"]
    reuse["take the slot before the anchor and drop its name from the map"]
    front["move that slot just after the anchor"]
    fetched["answer: fetched address"]
    query -->|"in the map"| cached
    cached --> hit
    query -->|"not in the map"| zone
    zone -->|no| nohost
    zone -->|yes| room
    room -->|yes| fresh
    room -->|no| reuse
    reuse --> front
    fresh --> fetched
    front --> fetched
```

The cost, for a cache of capacity c and names of k bytes:

- The list work of a get or a put is O(1): at most four reads, six writes of links, and on a put one write or append of the name and one of the address.
- The map is a `HashMap`, whose lookup, insertion and removal take O(k) expected time to hash and compare the name ([Collections](/learn/collections/)). So a get or a put costs O(k) expected, which is O(1) for names of bounded length. The ordered `Map` would cost O(k log c) instead.
- The cache takes O(c) space: four lists of c + 1 slots, and a map of at most c names.
- The zone that stands for the authoritative server is a list searched from the start, O(z) for z records. It is the slow store the cache is there to avoid, not part of the cache.

## Una's form

The cache is five values held in five `var` bindings: the map `slot_of` from a name to its slot, and four lists indexed by slot, `names`, `addresses`, `next` and `prev`. The slot of the anchor holds an empty name that the map never refers to. A record that held the four lists in its fields would be simpler to pass around, but in una 0.5.5 a list in a record field is copied on every update, which would make every query cost O(c). So the functions take the five parts as `edit` parameters, which receive the caller's values, change them in place, and hand them back ([Memory](/learn/memory/)).

A contract can name the length of a list and whether a map has a key, but not what a list holds ([Contracts](/learn/contracts/)). So what the verifier proves is about sizes and positions. The predicate `fits` states how the parts fit together, and the header of `put` promises to keep it, and to leave the name it stores in the map:

```una include="program/src/resolver.una#fits"
--- Whether the parts of a cache fit together: one slot for each cached name and one for the
--- anchor, four lists of that length, and at most `capacity` names.
predicate reflect fits(slot_of: HashMap[Text, Int], names: List[Text], addresses: List[Text],
  next: List[Int], prev: List[Int], capacity: Int
) -> Bool = names.len == slot_of.len + 1 and addresses.len == names.len and next.len == names.len and prev.len == names.len and slot_of.len <= capacity
```

```una include="program/src/resolver.una#put"
--- Caches `address` for `name` as the most recently used. When the cache is full and `name` is
--- new, the least recently used name gives up its slot, and `put` answers that name.
pub put(edit slot_of: HashMap[Text, Int], edit names: List[Text], edit addresses: List[Text],
  edit next: List[Int], edit prev: List[Int], capacity: Int, name: Text, address: Text
) -> Option[Text]
  requires capacity >= 1
  requires fits(slot_of, names, addresses, next, prev, capacity)
  ensures fits(slot_of, names, addresses, next, prev, capacity)
  ensures slot_of.has(key: name)
=
  when slot_of.get(key: name)
    is Some(slot) ->
      if slot > 0 and is_slot(slot, count: names.len)
        edit addresses.set(index: slot, item: address)
        move_to_front(edit next, edit prev, slot)
        None
      else
        start_over(edit slot_of, edit names, edit addresses, edit next, edit prev, name, address)
        None
    is None ->
      if slot_of.len < capacity
        const slot = names.len
        const first = link(next, slot: 0)
        names = names.append(item: name)
        addresses = addresses.append(item: address)
        next = next.append(item: first)
        prev = prev.append(item: 0)
        write_all(edit next, writes: [Write(index: 0, item: slot)])
        write_all(edit prev, writes: [Write(index: first, item: slot)])
        edit slot_of.set(key: name, value: slot)
        None
      else
        const last = link(prev, slot: 0)
        const old_name = names.at(index: last).or_else(default: "")
        if last > 0 and slot_of.has(key: old_name)
          edit slot_of.remove(key: old_name)
          edit slot_of.set(key: name, value: last)
          edit names.set(index: last, item: name)
          edit addresses.set(index: last, item: address)
          move_to_front(edit next, edit prev, slot: last)
          Some(old_name)
        else
          start_over(edit slot_of, edit names, edit addresses, edit next, edit prev, name, address)
          None
```

The verifier cannot know that a slot read from the map or from a link is inside the lists. `link` checks the link it reads, and answers the anchor for one outside the lists, so every caller may use its result as a slot with no other guard. On a cache this code builds, the check always passes. The same holds for the guard `slot > 0 and is_slot(slot, count: names.len)` on a slot read from the map, and for the guard on the slot `put` takes over: a cache whose parts disagree, which no code here can build, is replaced by `start_over` with a cache holding only the new name, so the header of `put` holds on every path.

```una include="program/src/resolver.una#link..move_to_front"
--- The slot that `links` holds at `slot`, or the anchor 0 for a link outside the lists.
link(links: List[Int], slot: Int) -> Int
  requires links.len > 0
  ensures is_slot(result, count: links.len)
=
  when links.at(index: slot)
    is Some(found) -> if is_slot(found, count: links.len) then found else 0
    is None -> 0

--- Makes the writes of `writes` to `links` in order, one write per turn of the loop.
write_all(edit links: List[Int], writes: List[Write]) -> Unit
  ensures links.len == old(links).len
=
  for write in writes
    if is_slot(write.index, count: links.len)
      edit links.set(index: write.index, item: write.item)

--- Takes `slot` out of the ring and puts it back just after the anchor, as the most recently used.
move_to_front(edit next: List[Int], edit prev: List[Int], slot: Int) -> Unit
  requires is_slot(slot, count: next.len)
  requires prev.len == next.len
  ensures next.len == old(next).len
  ensures prev.len == old(prev).len
=
  const before = link(prev, slot)
  const after = link(next, slot)
  const head = link(next, slot: 0)
  const first = if before == 0 then after else head
  write_all(edit next,
    writes: [Write(index: before, item: after), Write(index: slot, item: first),
      Write(index: 0, item: slot)
    ]
  )
  write_all(edit prev,
    writes: [Write(index: after, item: before), Write(index: slot, item: 0),
      Write(index: first, item: slot)
    ]
  )
```

The shape of `move_to_front` and `resolve` follows from three costs of una 0.5.5, measured for this entry (user CPU of `una run`, on a loaded machine):

| What is measured | n = 5,000 | 10,000 | 20,000 | 40,000 | 80,000 | growth |
| --- | --- | --- | --- | --- | --- | --- |
| n moves to the front of a ring of n slots, six `set`s written in a row | 0.58 s | 2.08 s | 8.15 s | 31.89 s | | quadratic |
| the same, the writes made by `write_all`, one per turn of its loop | | 0.30 s | 0.57 s | 1.15 s | | linear |
| 4n queries, capacity n/2: `resolve` calls `get`, then `put` on a miss | 1.03 s | 2.57 s | 6.93 s | 22.61 s | | quadratic |
| 4n queries, capacity n/2: `resolve` as written, one of `get` or `put` | 0.84 s | 1.66 s | 3.23 s | 6.65 s | 13.23 s | linear |

- A list changed twice in one turn of a loop is copied in full at the second change, in the cases measured here: two `set`s in a row inside an `if`, in a function that takes the list as `edit`, and a call that takes it as `edit` followed by another. One `set` per turn of a loop is done in place. So `move_to_front` does not write its six links in a row: it lists them as data, and `write_all` makes them one per turn of its loop. The order of the writes is the order of the list, so when `slot` is already first, the writes still leave the ring as it was.
- For the same reason, `resolve` calls exactly one of `get` and `put` for a query, after asking the map with `has`.
- A function that declares `fails` leaves the arguments it takes as `edit` as they were when it fails ([Failure](/learn/failure/)). In una 0.5.5 the measured cost of such a call grows with the size of those arguments, as if each were copied, which for `get` and `put` is O(c) per query: 20,000 queries took 1.13 s at capacity 250 and 10.68 s at capacity 16,000 with `fails`, and 0.78 s at capacity 1,000 and 0.53 s at capacity 16,000 without. So neither declares a failure: the cases no code here can reach are handled by `start_over`, or by an answer from the zone.

## The program

```una title="program/src/resolver.una" verified="check, run, test" include="program/src/resolver.una"
module resolver

import std.collections (HashMap, empty_hash_map)

--- A record of the authoritative zone: a host name and its address.
pub kind Record
  name: Text
  address: Text

--- How a query was answered: from the cache, from upstream (with the name it pushed out of a full
--- cache, if any), or not at all, for a name upstream does not know.
pub kind Answer = Hit(address: Text) | Fetched(address: Text, evicted: Option[Text]) | NoSuchHost

--- One query and its answer.
pub kind Reply
  name: Text
  answer: Answer

--- What a run of queries leaves: the replies, and the cached names from the most recently used to
--- the least.
pub kind Day
  replies: List[Reply]
  cached: List[Text]

--- One write of a link: `item` goes to position `index`.
kind Write
  index: Int
  item: Int

--- Whether `slot` is one of the `count` slots of the cache's lists, the anchor at 0 included.
predicate reflect is_slot(slot: Int, count: Int) -> Bool = 0 <= slot and slot < count

--- Whether the parts of a cache fit together: one slot for each cached name and one for the
--- anchor, four lists of that length, and at most `capacity` names.
predicate reflect fits(slot_of: HashMap[Text, Int], names: List[Text], addresses: List[Text],
  next: List[Int], prev: List[Int], capacity: Int
) -> Bool = names.len == slot_of.len + 1 and addresses.len == names.len and next.len == names.len and prev.len == names.len and slot_of.len <= capacity

--- The slot that `links` holds at `slot`, or the anchor 0 for a link outside the lists.
link(links: List[Int], slot: Int) -> Int
  requires links.len > 0
  ensures is_slot(result, count: links.len)
=
  when links.at(index: slot)
    is Some(found) -> if is_slot(found, count: links.len) then found else 0
    is None -> 0

--- Makes the writes of `writes` to `links` in order, one write per turn of the loop.
write_all(edit links: List[Int], writes: List[Write]) -> Unit
  ensures links.len == old(links).len
=
  for write in writes
    if is_slot(write.index, count: links.len)
      edit links.set(index: write.index, item: write.item)

--- Takes `slot` out of the ring and puts it back just after the anchor, as the most recently used.
move_to_front(edit next: List[Int], edit prev: List[Int], slot: Int) -> Unit
  requires is_slot(slot, count: next.len)
  requires prev.len == next.len
  ensures next.len == old(next).len
  ensures prev.len == old(prev).len
=
  const before = link(prev, slot)
  const after = link(next, slot)
  const head = link(next, slot: 0)
  const first = if before == 0 then after else head
  write_all(edit next,
    writes: [Write(index: before, item: after), Write(index: slot, item: first),
      Write(index: 0, item: slot)
    ]
  )
  write_all(edit prev,
    writes: [Write(index: after, item: before), Write(index: slot, item: 0),
      Write(index: first, item: slot)
    ]
  )

--- Replaces the cache by one that holds only `name`: what `put` does with a cache whose map and
--- ring disagree, which no code of this module makes.
start_over(edit slot_of: HashMap[Text, Int], edit names: List[Text], edit addresses: List[Text],
  edit next: List[Int], edit prev: List[Int], name: Text, address: Text
) -> Unit
  ensures fits(slot_of, names, addresses, next, prev, capacity: 1)
  ensures slot_of.has(key: name)
=
  slot_of = empty_hash_map()
  edit slot_of.set(key: name, value: 1)
  names = ["", name]
  addresses = ["", address]
  next = [1, 0]
  prev = [1, 0]

--- The address cached for `name`, which becomes the most recently used; `None` when the cache
--- does not hold `name`.
pub get(edit next: List[Int], edit prev: List[Int], slot_of: HashMap[Text, Int],
  addresses: List[Text], name: Text
) -> Option[Text]
  requires prev.len == next.len
  requires addresses.len == next.len
  ensures next.len == old(next).len
  ensures prev.len == old(prev).len
  ensures result is None or slot_of.has(key: name)
=
  when slot_of.get(key: name)
    is Some(slot) ->
      if slot > 0 and is_slot(slot, count: next.len)
        move_to_front(edit next, edit prev, slot)
        addresses.at(index: slot)
      else
        None
    is None -> None

--- Caches `address` for `name` as the most recently used. When the cache is full and `name` is
--- new, the least recently used name gives up its slot, and `put` answers that name.
pub put(edit slot_of: HashMap[Text, Int], edit names: List[Text], edit addresses: List[Text],
  edit next: List[Int], edit prev: List[Int], capacity: Int, name: Text, address: Text
) -> Option[Text]
  requires capacity >= 1
  requires fits(slot_of, names, addresses, next, prev, capacity)
  ensures fits(slot_of, names, addresses, next, prev, capacity)
  ensures slot_of.has(key: name)
=
  when slot_of.get(key: name)
    is Some(slot) ->
      if slot > 0 and is_slot(slot, count: names.len)
        edit addresses.set(index: slot, item: address)
        move_to_front(edit next, edit prev, slot)
        None
      else
        start_over(edit slot_of, edit names, edit addresses, edit next, edit prev, name, address)
        None
    is None ->
      if slot_of.len < capacity
        const slot = names.len
        const first = link(next, slot: 0)
        names = names.append(item: name)
        addresses = addresses.append(item: address)
        next = next.append(item: first)
        prev = prev.append(item: 0)
        write_all(edit next, writes: [Write(index: 0, item: slot)])
        write_all(edit prev, writes: [Write(index: first, item: slot)])
        edit slot_of.set(key: name, value: slot)
        None
      else
        const last = link(prev, slot: 0)
        const old_name = names.at(index: last).or_else(default: "")
        if last > 0 and slot_of.has(key: old_name)
          edit slot_of.remove(key: old_name)
          edit slot_of.set(key: name, value: last)
          edit names.set(index: last, item: name)
          edit addresses.set(index: last, item: address)
          move_to_front(edit next, edit prev, slot: last)
          Some(old_name)
        else
          start_over(edit slot_of, edit names, edit addresses, edit next, edit prev, name, address)
          None

--- The address the authoritative zone gives `name`: the slow store the cache stands in front of.
upstream(zone: List[Record], name: Text) -> Option[Text]
=
  var found: Option[Text] = None
  for record in zone
    if record.name == name
      found = Some(record.address)
  found

--- The answer of `zone` for `name`, not cached: what `resolve` gives for a cached name whose slot
--- the cache cannot read, which no code of this module makes.
from_upstream(zone: List[Record], name: Text) -> Answer
=
  when upstream(zone, name)
    is Some(address) -> Fetched(address, evicted: None)
    is None -> NoSuchHost

--- Answers `name` from the cache, or else from `zone`, caching what `zone` answers.
resolve(edit slot_of: HashMap[Text, Int], edit names: List[Text], edit addresses: List[Text],
  edit next: List[Int], edit prev: List[Int], zone: List[Record], capacity: Int, name: Text
) -> Answer
  requires capacity >= 1
  requires fits(slot_of, names, addresses, next, prev, capacity)
  ensures fits(slot_of, names, addresses, next, prev, capacity)
=
  if slot_of.has(key: name)
    const cached = get(edit next, edit prev, slot_of, addresses, name)
    when cached
      is Some(address) -> Hit(address)
      is None -> from_upstream(zone, name)
  else
    when upstream(zone, name)
      is Some(address) ->
        const evicted = put(edit slot_of, edit names, edit addresses, edit next, edit prev,
          capacity, name, address
        )
        Fetched(address, evicted)
      is None -> NoSuchHost

--- The cached records, from the most recently used to the least: the ring read from the anchor.
listing(names: List[Text], addresses: List[Text], next: List[Int]) -> List[Record]
=
  var listed: List[Record] = []
  if next.len > 0
    var here = link(next, slot: 0)
    for step in 1..<next.len
      const name = names.at(index: here).or_else(default: "")
      const address = addresses.at(index: here).or_else(default: "")
      listed = listed.append(item: Record(name, address))
      here = link(next, slot: here)
  listed

--- Answers each query in turn through a cache of `capacity` names in front of `zone`.
pub serve(zone: List[Record], capacity: Int, queries: List[Text]) -> Day
  requires capacity >= 1
=
  var slot_of: HashMap[Text, Int] = empty_hash_map()
  var names: List[Text] = [""]
  var addresses: List[Text] = [""]
  var next: List[Int] = [0]
  var prev: List[Int] = [0]
  var replies: List[Reply] = []
  for name in queries
    if fits(slot_of, names, addresses, next, prev, capacity)
      const answer = resolve(edit slot_of, edit names, edit addresses, edit next, edit prev, zone,
        capacity, name
      )
      replies = replies.append(item: Reply(name, answer))
  const cached = listing(names, addresses, next).map(each: fn(record) -> record.name)
  Day(replies, cached)

--- What a run of puts leaves: the names evicted, in order, and the cached records from the most
--- recently used to the least.
pub kind Kept
  evicted: List[Text]
  records: List[Record]

--- Puts each record of `records` in turn into a cache of `capacity` names.
pub store(capacity: Int, records: List[Record]) -> Kept
  requires capacity >= 1
=
  var slot_of: HashMap[Text, Int] = empty_hash_map()
  var names: List[Text] = [""]
  var addresses: List[Text] = [""]
  var next: List[Int] = [0]
  var prev: List[Int] = [0]
  var evicted: List[Text] = []
  for record in records
    if fits(slot_of, names, addresses, next, prev, capacity)
      const gone = put(edit slot_of, edit names, edit addresses, edit next, edit prev, capacity,
        name: record.name, address: record.address
      )
      when gone
        is Some(name) ->
          evicted = evicted.append(item: name)
        is None -> unit
  Kept(evicted, records: listing(names, addresses, next))

--- One line of the resolver's log.
describe(reply: Reply) -> Text
=
  when reply.answer
    is Hit(address) -> "{reply.name}: cached {address}"
    is Fetched(address, evicted) ->
      when evicted
        is Some(gone) -> "{reply.name}: fetched {address}, evicts {gone}"
        is None -> "{reply.name}: fetched {address}"
    is NoSuchHost -> "{reply.name}: no such host"

--- The authoritative zone in `main`.
const zone: List[Record] = [Record(name: "api.example.com", address: "192.0.2.10"),
  Record(name: "docs.example.com", address: "192.0.2.24"),
  Record(name: "mail.example.org", address: "198.51.100.7"),
  Record(name: "cdn.example.net", address: "203.0.113.5"),
  Record(name: "status.example.com", address: "192.0.2.80")
]

--- The queries of `main`, in the order they arrive.
const queries: List[Text] = ["api.example.com", "mail.example.org", "api.example.com",
  "cdn.example.net", "docs.example.com", "api.example.com", "nowhere.example", "mail.example.org",
  "docs.example.com"
]

pub main() -> Unit
  uses @console: Console[print]
=
  const day = serve(zone, capacity: 3, queries)
  for reply in day.replies
    @console.print(describe(reply))
  const held = day.cached.join(separator: ", ")
  @console.print("cached, most recent first: {held}")

test "the day ends with the three names used last, most recent first"
  do serve(zone, capacity: 3, queries).cached
  expect result == ["docs.example.com", "mail.example.org", "api.example.com"]

test "a name used again is saved from eviction, and the one left alone goes"
  do serve(zone, capacity: 2,
    queries: ["api.example.com", "mail.example.org", "api.example.com", "cdn.example.net"]
  )
  expect result.cached == ["cdn.example.net", "api.example.com"]
  expect result.replies.map(each: fn(reply) -> reply.answer).at(index: 3) == Some(Fetched(address: "203.0.113.5",
      evicted: Some("mail.example.org")
    ))

test "a cache of one name evicts it at every new name"
  do serve(zone, capacity: 1, queries: ["api.example.com", "mail.example.org", "mail.example.org"])
  expect result.replies.map(each: fn(reply) -> reply.answer) == [Fetched(address: "192.0.2.10",
      evicted: None
    ), Fetched(address: "198.51.100.7", evicted: Some("api.example.com")),
    Hit(address: "198.51.100.7")
  ]
  expect result.cached == ["mail.example.org"]

test "a name upstream does not know is answered and not cached"
  do serve(zone, capacity: 2, queries: ["nowhere.example", "nowhere.example"])
  expect result.replies.map(each: fn(reply) -> reply.answer) == [NoSuchHost, NoSuchHost]
  expect result.cached == []

test "a put of a cached name replaces its address and moves it first, without growing the cache"
  do store(2,
    records: [Record(name: "api.example.com", address: "192.0.2.10"),
      Record(name: "docs.example.com", address: "192.0.2.24"),
      Record(name: "api.example.com", address: "192.0.2.11")
    ]
  )
  expect result.records == [Record(name: "api.example.com", address: "192.0.2.11"),
    Record(name: "docs.example.com", address: "192.0.2.24")
  ]
```

`una run .` prints the resolver's log for a cache of three names, then what the cache holds at the end:

```text include="program/expected/output.txt"
api.example.com: fetched 192.0.2.10
mail.example.org: fetched 198.51.100.7
api.example.com: cached 192.0.2.10
cdn.example.net: fetched 203.0.113.5
docs.example.com: fetched 192.0.2.24, evicts mail.example.org
api.example.com: cached 192.0.2.10
nowhere.example: no such host
mail.example.org: fetched 198.51.100.7, evicts cdn.example.net
docs.example.com: cached 192.0.2.24
cached, most recent first: docs.example.com, mail.example.org, api.example.com
```

Points worth reading in it:

- The fifth query finds the cache full with `cdn.example.net`, `api.example.com` and `mail.example.org`, used in that order from the most recent. `api.example.com` was asked for again at the third query, so `mail.example.org` is the least recently used, and it goes.
- `serve` and `store` check `fits` before each call, since a loop keeps no fact about a list or a map it updates from one turn to the next. `put` and `resolve` promise `fits` back, so on a cache this code builds the check always passes; it costs O(1).
- `start_over` and `from_upstream` are the paths for a cache whose parts disagree. No code of the module reaches them, and no test does.
- The tests read what a run leaves: the three names used last, a name saved from eviction by a second query, a cache of one name, a name the zone does not know, and a second `put` of a cached name, which replaces its address without growing the cache.

`una test .` prints:

```text include="program/expected/commands/test.txt"
$ una test .
test resolver "the day ends with the three names used last, most recent first" ... ok
test resolver "a name used again is saved from eviction, and the one left alone goes" ... ok
test resolver "a cache of one name evicts it at every new name" ... ok
test resolver "a name upstream does not know is answered and not cached" ... ok
test resolver "a put of a cached name replaces its address and moves it first, without growing the cache" ... ok

5 tests: 5 passed, 0 failed
```

## What is proven, tested and assumed

| Claim | Status | How |
| --- | --- | --- |
| Every write into `next` and `prev` is inside the list | proven | The precondition of `set` in `write_all`, met by its guard `is_slot`. |
| Every slot that `link` answers is a slot of the lists | proven | The `ensures` of `link`. |
| Every write into `names` and `addresses` is inside the list | proven | The precondition of `set` in `put`, met by the guards on the slot. |
| The cache never holds more names than its capacity | proven | `slot_of.len <= capacity` in `fits`, the `ensures` of `put`, `resolve` and `start_over`. |
| The map has one entry per slot other than the anchor, and the four lists have the same length | proven | The rest of `fits`, kept by the same `ensures`, and by `move_to_front` and `write_all`, which keep the lengths of the lists. |
| After a `put`, its name is in the map | proven | `ensures slot_of.has(key: name)` of `put` and `start_over`. |
| `get` answers only a name the map holds | proven | `ensures result is None or slot_of.has(key: name)` of `get`. |
| The links form one ring through the anchor and every cached slot, and the map points each name at the slot that holds it | by construction | `move_to_front` takes a slot out and puts it back after the anchor; a fresh slot is linked after the anchor. A contract cannot read the entries of a list, so no tool states it. A broken ring would show as a wrong answer or a wrong eviction in the independent check below, which finds none. |
| A get or a put moves its name first, and a full cache drops the least recently used name | tested | The tests, and an independent check: 300 random runs of `serve` and 300 of `store`, capacities 1 to 5, up to 25 queries over 8 names (2 unknown to the zone), repeated names and repeated puts included, each compared with a model built on Python's `OrderedDict`. 0 differences. |
| A get or a put costs O(1) list steps and O(k) expected for the map, and the cache O(c) space | by construction | The code takes a fixed number of steps per call, and the costs the standard library states for `at`, `set`, `append` and `HashMap`. The table in Una's form measures the whole run growing linearly with the number of queries. |
| The zone answers each name with its address | assumed | It stands for the authoritative server, outside the program. |

Each `refused/N` changes one line of the program. Let a new name take a fresh slot when the cache already holds `capacity` names, the classic off-by-one, and the package is refused:

```diff include="program..refused/1:src/resolver.una"
--- a/src/resolver.una
+++ b/src/resolver.una
@@ -130,7 +130,7 @@
         start_over(edit slot_of, edit names, edit addresses, edit next, edit prev, name, address)
         None
     is None ->
-      if slot_of.len < capacity
+      if slot_of.len <= capacity
         const slot = names.len
         const first = link(next, slot: 0)
         names = names.append(item: name)
```

`una check .` answers with [U5001](/docs/errors/U5001/). The counterexample is a cache of capacity 1 that ends with three slots, the anchor and two names:

```text include="refused/1/expected/rendered.txt"
[U5001] Error: postcondition of `put` is refuted
     ╭─[ src/resolver.una:143:9 ]
     │
 120 │   ensures fits(slot_of, names, addresses, next, prev, capacity)
     │           ──────────────────────────┬──────────────────────────
     │                                     ╰──────────────────────────── ensures clause
     │
 143 │         None
     │         ──┬─
     │           ╰─── postcondition of `put` is refuted
     │
     │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `fits(slot_of, names, addresses, next, prev, capacity)` holds
     │
     │ Help 2: repair 2: adjust the `ensures` clause
     │
     │ Note 1: obligation ob-52df7c5c8f56 (postcondition) is refuted: fits(slot_of, names, addresses, next, prev, capacity)
     │
     │ Note 2: counterexample: addresses = List#6, addresses.len = 3, capacity = 1, name = Text#1, names = List#5, names.len = 3, next = List#0, next.len = 3, prev = List#9, prev.len = 3, slot_of = HashMap#1, slot_of.len = 1
     │
     │ Note 3: run `una explain U5001` for an explanation
─────╯
```

Take over the least recently used slot without checking that its name is in the map, and the package is refused again. If the name had already gone, `remove` would remove nothing, `set` would add the new name, and the cache would grow past its capacity:

```diff include="program..refused/2:src/resolver.una"
--- a/src/resolver.una
+++ b/src/resolver.una
@@ -144,7 +144,7 @@
       else
         const last = link(prev, slot: 0)
         const old_name = names.at(index: last).or_else(default: "")
-        if last > 0 and slot_of.has(key: old_name)
+        if last > 0
           edit slot_of.remove(key: old_name)
           edit slot_of.set(key: name, value: last)
           edit names.set(index: last, item: name)
```

`una check .` reports [U5001](/docs/errors/U5001/) at the eviction, with a counterexample of capacity 2 whose map ends with three names:

```text include="refused/2/expected/rendered.txt"
[U5001] Error: postcondition of `put` is refuted
     ╭─[ src/resolver.una:153:11 ]
     │
 120 │   ensures fits(slot_of, names, addresses, next, prev, capacity)
     │           ──────────────────────────┬──────────────────────────
     │                                     ╰──────────────────────────── ensures clause
     │
 153 │           Some(old_name)
     │           ───────┬──────
     │                  ╰──────── postcondition of `put` is refuted
     │
     │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `fits(slot_of, names, addresses, next, prev, capacity)` holds
     │
     │ Help 2: repair 2: adjust the `ensures` clause
     │
     │ Note 1: obligation ob-52df7c5c8f56 (postcondition) is refuted: fits(slot_of, names, addresses, next, prev, capacity)
     │
     │ Note 2: counterexample: addresses = List#6, addresses.len = 5, capacity = 2, name = Text#1, names = List#5, names.len = 2, next = List#0, next.len = 5, prev = List#9, prev.len = 5, slot_of = HashMap#1, slot_of.len = 3
     │
     │ Note 3: run `una explain U5001` for an explanation
─────╯
```

Trust the links, and let `link` answer whatever it reads, and the package is refused a third time:

```diff include="program..refused/3:src/resolver.una"
--- a/src/resolver.una
+++ b/src/resolver.una
@@ -42,7 +42,7 @@
   ensures is_slot(result, count: links.len)
 =
   when links.at(index: slot)
-    is Some(found) -> if is_slot(found, count: links.len) then found else 0
+    is Some(found) -> found
     is None -> 0
 
 --- Makes the writes of `writes` to `links` in order, one write per turn of the loop.
```

`una check .` reports [U5001](/docs/errors/U5001/): a list of one slot whose link points to -1, a slot that does not exist:

```text include="refused/3/expected/rendered.txt"
[U5001] Error: postcondition of `link` is refuted
    ╭─[ src/resolver.una:45:23 ]
    │
 42 │   ensures is_slot(result, count: links.len)
    │           ────────────────┬────────────────
    │                           ╰────────────────── ensures clause
    │
 45 │     is Some(found) -> found
    │                       ──┬──
    │                         ╰──── postcondition of `link` is refuted
    │
    │ Help 1: repair 1: add a guard or an arm so that the failing path returns a value for which `is_slot(result, count: links.len)` holds
    │
    │ Help 2: repair 2: adjust the `ensures` clause
    │
    │ Note 1: obligation ob-b5c9c98704bc (postcondition) is refuted: is_slot(result, count: links.len)
    │
    │ Note 2: counterexample: links = List#0, links.len = 1, result = -1, slot = 0
    │
    │ Note 3: run `una explain U5001` for an explanation
────╯
```

## What it replaces elsewhere

An LRU cache is usually a hash map whose values are pointers to the nodes of a doubly linked list, or a library type that bundles the two, such as an ordered dictionary with a "move to end" operation. The pointers are trusted: a node removed from the list but left in the map, or a map that grows past the capacity because an eviction removed the wrong key, is a bug that shows only as wrong answers or growing memory. Here the nodes are slots of lists, every link read is checked once where it is read, and the verifier proves that every write stays inside the lists, that the map and the lists keep their sizes in step, and that the cache never exceeds its capacity. Una's standard library has no LRU type, so the entry writes it out.

## Limits

- The facts of LRU order are about the contents of the lists, which contracts cannot read. That the links form one ring, and that the slot dropped is the least recently used, are tested and argued, not proven.
- The checks of a slot read from the map or from a link are tests at run time that the verifier cannot remove. On a cache only this code builds, they always pass, and `start_over` and `from_upstream` never run.
- The shape of `move_to_front` and `resolve`, and the absence of `fails` on `get` and `put`, work around the costs of una 0.5.5 described in Una's form. Written with six `set`s in a row, or with `get` then `put` for one query, or with `fails`, the same code is still correct, but each query copies the cache.
- `HashMap` runs in the interpreter; in una 0.5.5 native code reports it as not supported, so the program runs with `una run`, not as a native build.
- The timings are user CPU of the interpreter on a loaded machine, one run each. They show the growth, not the speed of a production resolver.
- There is no time to live: a cached address stays until it is evicted or replaced by a `put`.
