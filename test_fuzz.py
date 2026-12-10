# SPDX-License-Identifier: MIT
"""Fuzz main.solve against an independent plain-heapq reference.

400 random graphs (0-weight edges/cycles, self-loops, parallel edges,
unreachable pairs, s == t, multi-source groups) plus structured cases:
a >2^53 chain, a zero-weight ring, and a many-source case that forces
the stamp Dijkstra path. Exits nonzero on any mismatch.
"""
import os
import random
import sys
import tempfile
from heapq import heappop, heappush

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from main import solve


def reference(n, edges, queries):
    adj = [[] for _ in range(n)]
    for u, v, w in edges:
        adj[u].append((v, w))
    ans = []
    cache = {}
    for s, t in queries:
        if s == t:
            ans.append(0)
            continue
        if s not in cache:
            dist = [None] * n
            dist[s] = 0
            heap = [(0, s)]
            while heap:
                d, u = heappop(heap)
                if dist[u] is not None and d != dist[u]:
                    continue
                for v, w in adj[u]:
                    nd = d + w
                    if dist[v] is None or nd < dist[v]:
                        dist[v] = nd
                        heappush(heap, (nd, v))
            cache[s] = dist
        d = cache[s][t]
        ans.append(-1 if d is None else d)
    return ans


def run_case(n, edges, queries, label, tmp):
    inp = os.path.join(tmp, "in.txt")
    outp = os.path.join(tmp, "out.txt")
    with open(inp, "w") as f:
        f.write(f"{n} {len(edges)} {len(queries)}\n")
        for u, v, w in edges:
            f.write(f"{u} {v} {w}\n")
        for s, t in queries:
            f.write(f"{s} {t}\n")
    solve(inp, outp)
    got = [int(x) for x in open(outp).read().split()]
    exp = reference(n, edges, queries)
    if got != exp:
        print(f"MISMATCH {label}\n got={got}\n exp={exp}")
        return False
    return True


def main():
    rng = random.Random(20261210)
    tmp = tempfile.mkdtemp()
    ok = total = 0
    for case in range(400):
        n = rng.randint(1, 40)
        style = case % 5
        edges = []
        for _ in range(rng.randint(0, 120)):
            u = rng.randrange(n)
            v = rng.randrange(n)
            if style == 0:
                w = rng.choice([0, 0, 1])
            elif style == 1:
                w = rng.randint(0, 3)
            elif style == 2:
                w = rng.randint(0, 10 ** 12)
            elif style == 3:
                w = rng.choice([0, 1, 2, 10 ** 11, 10 ** 12])
            else:
                w = rng.randint(0, 1000)
            edges.append((u, v, w))
            if rng.random() < 0.15:
                edges.append((u, v, rng.randint(0, 5)))
            if rng.random() < 0.10:
                edges.append((u, u, rng.choice([0, 7])))
        if n >= 3 and case % 7 == 0:
            a, b, c = rng.sample(range(n), 3)
            edges += [(a, b, 0), (b, c, 0), (c, a, 0)]
        if case % 11 == 0:
            chain = [(i, i + 1, rng.choice([0, 5, 10 ** 12]))
                     for i in range(n - 1)]
            edges = chain + edges[:5]
        queries = []
        for _ in range(rng.randint(1, 60)):
            s = rng.randrange(n)
            t = rng.randrange(n)
            if rng.random() < 0.2:
                t = s
            queries.append((s, t))
        if not any(s == t for s, t in queries):
            queries.append((0, 0))
        total += 1
        ok += run_case(n, edges, queries, f"random{case}", tmp)

    n = 12000  # path total ~1.2e16 > 2^53
    total += 1
    ok += run_case(n, [(i, i + 1, 10 ** 12) for i in range(n - 1)],
                   [(0, n - 1), (n - 1, 0), (5, 5)], "bigchain", tmp)

    total += 1
    ok += run_case(6, [(0, 1, 0), (1, 2, 0), (2, 0, 0), (2, 3, 4),
                       (3, 3, 0), (4, 4, 9)],
                   [(0, 3), (3, 0), (4, 4), (5, 1), (2, 2)],
                   "zeroring", tmp)

    n = 7000  # 80 sources x n > 500000: forces the stamp path
    edges = [(rng.randrange(n), rng.randrange(n),
              rng.choice([0, 1, 2, 10 ** 9])) for _ in range(10000)]
    queries = []
    for s in rng.sample(range(n), 80):
        for _ in range(3):
            queries.append((s, rng.randrange(n)))
    queries.append((queries[0][0], queries[0][0]))
    total += 1
    ok += run_case(n, edges, queries, "stamp_big", tmp)

    print(f"FUZZ: {ok}/{total} ok, mismatches={total - ok}")
    sys.exit(0 if ok == total else 1)


if __name__ == "__main__":
    main()
