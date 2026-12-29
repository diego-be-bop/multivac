CATEGORY = "algo"
ENTRY = "redundant_links"
PROMPT = """Implement `redundant_links(n: int, links: list[tuple[int, int]]) -> tuple[int, list[int]]`.

A network has n nodes numbered 0..n-1 and no links at first. Links (undirected) are added
one at a time in the given order. A link is redundant if, at the moment it is added, its two
endpoints are already connected (directly or indirectly); this includes self-links (a, a).
Return a tuple (components, redundant) where `components` is the number of connected
components after all links are added and `redundant` is the list of the 0-based positions of
the redundant links, in increasing order. Must be fast for n = 200 000 and 300 000 links.

Example:
redundant_links(5, [(0, 1), (1, 2), (2, 0), (3, 4), (4, 3)]) -> (2, [2, 4])
"""
REFERENCE = r'''
def redundant_links(n, links):
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    comps = n
    red = []
    for i, (a, b) in enumerate(links):
        ra, rb = find(a), find(b)
        if ra == rb:
            red.append(i)
        else:
            parent[ra] = rb
            comps -= 1
    return comps, red
'''


def check(f):
    import random
    import time
    assert tuple(f(5, [(0, 1), (1, 2), (2, 0), (3, 4), (4, 3)])) == (2, [2, 4])
    assert tuple(f(3, [])) == (3, [])
    assert tuple(f(2, [(1, 1), (0, 1)])) == (1, [0])

    def brute(n, links):
        adj = {i: set() for i in range(n)}
        red = []

        def connected(a, b):
            seen, st = {a}, [a]
            while st:
                x = st.pop()
                if x == b:
                    return True
                for y in adj[x] - seen:
                    seen.add(y)
                    st.append(y)
            return False

        for i, (a, b) in enumerate(links):
            if connected(a, b):
                red.append(i)
            adj[a].add(b)
            adj[b].add(a)
        seen, comps = set(), 0
        for s in range(n):
            if s not in seen:
                comps += 1
                st = [s]
                seen.add(s)
                while st:
                    x = st.pop()
                    for y in adj[x] - seen:
                        seen.add(y)
                        st.append(y)
        return comps, red

    rng = random.Random(17)
    for _ in range(300):
        n = rng.randint(1, 8)
        links = [(rng.randrange(n), rng.randrange(n)) for _ in range(rng.randint(0, 10))]
        assert tuple(f(n, list(links))) == brute(n, links), (n, links)
    n = 200000
    links = [(rng.randrange(n), rng.randrange(n)) for _ in range(300000)]
    t0 = time.time()
    f(n, links)
    assert time.time() - t0 < 8, "too slow"


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [((5, [(0, 1), (1, 2), (2, 0), (3, 4), (4, 3)]), (2, [2, 4]))]
