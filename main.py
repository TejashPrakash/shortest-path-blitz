#!/usr/bin/env python3
"""Fastest-shortest-path solver for blitz11 competition.

I/O format (from kit):
  n m                          # nodes, edges (1-indexed)
  u v w                        # edge lines (undirected)
  q                            # number of queries
  s t                          # query pairs

Output: one distance per query, -1 unreachable, 0 if s==t.

Weights can be huge (up to ~1e12+), sums >2**53 — use Python int (unbounded).
"""

import sys
from collections import defaultdict
import heapq


# ---- packed adjacency: two flat lists (tos, ws) with per-node slices ----
# Built via degree-count then index-filling (E7 flat fused build win).
# Node i's neighbors: tos[start[i]:end[i]], ws[start[i]:end[i]]
# where end[i] = start[i+1] and start[0] = 0.

def build_adjacency(n, edges):
    """Build CSR-like adjacency: return (start, end, tos, ws).

    edges: list of (u,v,w) with 0-based nodes, undirected.
    For each node i: neighbors are tos[start[i]:end[i]] with weights ws[start[i]:end[i]].
    """
    deg = [0] * n
    for u, v, w in edges:
        deg[u] += 1
        deg[v] += 1
    start = [0] * (n + 1)
    for i in range(n):
        start[i + 1] = start[i] + deg[i]
    total = start[n]
    tos = [0] * total
    ws = [0] * total
    cur = list(start)
    for u, v, w in edges:
        tu = cur[u]
        tv = cur[v]
        tos[tu] = v
        ws[tu] = w
        cur[u] = tu + 1
        tos[tv] = u
        ws[tv] = w
        cur[v] = tv + 1
    end = start[1:] + [total]  # exclusive bound for each node
    return start, end, tos, ws


# ---- packed-heap Dijkstra: single int entries dist*BIG+node ----
# BIG = n + 5 ensures natural int comparison preserves dist order.
# Use heapq with packed ints; decode via divmod on pop.

def dijkstra(n, start, start_idx, end, tos, ws, targets=None):
    """Min Dijkstra using packed int heap entries.

    Args:
        n: number of nodes
        start: source node (0-based)
        start_idx: per-node start slice array (from build_adjacency)
        end: per-node end slice array (exclusive bound, from build_adjacency)
        tos: flat neighbor list
        ws: flat weight list
        targets: iterable of target nodes to return, or None for full dist

    Returns:
        If targets is None: list dist where dist[i] = shortest distance from
        start to i, or -1 if unreachable.
        If targets is iterable: dict target->dist for those targets,
        with -1 for unreachable targets.
    """
    BIG = n + 5
    INF = 10**18  # sentinel larger than any possible path weight

    dist = [INF] * n
    dist[start] = 0

    # heap of packed entries: dist * BIG + node
    heap = [start]  # packed: 0 * BIG + start = start

    # Target tracking
    if targets is not None:
        target_set = set(targets)
        remaining = len(target_set)
        settled = set()
        ans = {}
    else:
        remaining = None
        settled = None
        ans = None

    while heap:
        packed = heapq.heappop(heap)
        d_popped, u = divmod(packed, BIG)

        # Skip stale: already found a better distance for u
        if d_popped > dist[u]:
            continue

        # u's shortest distance is final
        if targets is not None and u in target_set and u not in settled:
            settled.add(u)
            remaining -= 1
            ans[u] = dist[u]
            if remaining <= 0:
                # All targets settled; fill -1 for any not yet in ans
                for t in target_set:
                    if t not in ans:
                        ans[t] = -1
                break  # all done; remaining heap entries are irrelevant

        # Relax outgoing edges for node u
        # neighbors of u are tos[start[u]:end[u]]
        strt = start_idx[u]
        endd = end[u]
        for ki in range(strt, endd):
            v = tos[ki]
            w = ws[ki]
            nd = dist[u] + w
            if nd < dist[v]:
                dist[v] = nd
                packed_new = nd * BIG + v
                heapq.heappush(heap, packed_new)

    if targets is not None:
        # Return dict for each requested target
        result = {}
        for t in target_set:
            if t in settled:
                result[t] = ans[t]
            else:
                # target not settled (unreachable or exhausted search)
                result[t] = dist[t] if dist[t] < INF else -1
        return result
    else:
        return [d if d < INF else -1 for d in dist]


def compute(n, edges, queries):
    """Compute shortest distances for given input.

    Args:
        n: number of nodes (1-indexed in edges/queries)
        edges: list of (u, v, w) with 1-indexed nodes, undirected
        queries: list of (s, t) with 1-indexed nodes

    Returns:
        String with one distance per query, newline-separated.
    """
    # Convert to 0-based internally
    edges0 = [(u - 1, v - 1, w) for u, v, w in edges]
    queries0 = [(s - 1, t - 1) for s, t in queries]

    # Build adjacency
    start, end, tos, ws = build_adjacency(n, edges0)

    # Group queries by source
    from collections import defaultdict
    groups = defaultdict(list)  # source -> list of (query_idx, target)
    for idx, (s, t) in enumerate(queries0):
        groups[s].append((idx, t))

    ans = [-1] * len(queries0)

    # Process each source group
    for s, qlist in groups.items():
        # Per-query s==t → 0 without search
        for idx, t in qlist:
            if s == t:
                ans[idx] = 0

        # Collect unique targets for this source (excluding s==t)
        unique_targets = []
        seen = set()
        for idx, t in qlist:
            if s == t:
                continue
            if t not in seen:
                seen.add(t)
                unique_targets.append(t)

        if not unique_targets:
            continue

        # Run Dijkstra from source s with target early-stop
        targets_set = set(unique_targets)
        res = dijkstra(n, s, start, end, tos, ws, targets=targets_set)

        # Answer queries for this source
        for idx, t in qlist:
            if s == t:
                continue  # already set to 0
            if t in res:
                ans[idx] = res[t]
            else:
                ans[idx] = -1

    # Output
    out = '\n'.join(str(x) for x in ans)
    return out


def solve():
    data = sys.stdin.read().strip().split()
    if not data:
        return
    it = iter(data)
    n = int(next(it))
    m = int(next(it))

    edges = []
    for _ in range(m):
        u = int(next(it)) - 1  # convert to 0-based
        v = int(next(it)) - 1
        w = int(next(it))
        edges.append((u, v, w))

    q = int(next(it))
    queries = []
    for _ in range(q):
        s = int(next(it)) - 1
        t = int(next(it)) - 1
        queries.append((s, t))

    out = compute(n, edges, queries)
    sys.stdout.write(out)


if __name__ == '__main__':
    solve()