CATEGORY = "stdlib"
ENTRY = "merge_unique"
PROMPT = """Implement `merge_unique(iterables, key=None)`.

`iterables` is a list of iterables, each already sorted in non-decreasing order of key(item)
(key defaults to the identity). Return an ITERATOR that yields the items of all iterables
merged in sorted order, skipping every item whose key is equal to the key of the item yielded
just before it. Among items with equal keys the one that is yielded must be the one coming
from the iterable with the smallest position in the list (stable merge). The function must be
lazy: the inputs may be infinite generators and nothing may be consumed before it is needed
(do not convert inputs to lists).

Example:
list(merge_unique([[1, 3, 3, 5], [2, 3, 6], []])) -> [1, 2, 3, 5, 6]
"""
REFERENCE = r'''
import heapq

def merge_unique(iterables, key=None):
    k = key or (lambda x: x)
    sentinel = object()
    last = sentinel
    for item in heapq.merge(*iterables, key=k):
        kv = k(item)
        if last is sentinel or kv != last:
            last = kv
            yield item
'''


def check(f):
    import itertools
    import random
    assert list(f([[1, 3, 3, 5], [2, 3, 6], []])) == [1, 2, 3, 5, 6]
    assert list(f([])) == []
    words = list(f([["apple", "cherry"], ["Apple", "banana"]], key=str.lower))
    assert words == ["apple", "banana", "cherry"], words
    pairs = list(f([[(1, "a"), (2, "a")], [(1, "b"), (3, "b")]], key=lambda p: p[0]))
    assert pairs == [(1, "a"), (2, "a"), (3, "b")], pairs
    it = f([itertools.count(0, 2), itertools.count(0, 3)])
    assert iter(it) is it, "must return an iterator"
    assert list(itertools.islice(it, 8)) == [0, 2, 3, 4, 6, 8, 9, 10]
    pulled = []

    def tracked():
        for i in itertools.count():
            pulled.append(i)
            yield i

    g = f([tracked()])
    assert next(g) == 0 and len(pulled) <= 2, "consumes too much input"
    rng = random.Random(24)
    for _ in range(200):
        lists = [sorted(rng.randint(0, 10) for _ in range(rng.randint(0, 6))) for _ in range(rng.randint(1, 4))]
        assert list(f([iter(x) for x in lists])) == sorted(set(itertools.chain(*lists))), lists


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [(([[1, 3, 3, 5], [2, 3, 6], []],), [1, 2, 3, 5, 6])]
EXAMPLE_CMP = "list"  # the function returns an iterator: compare list(result)
