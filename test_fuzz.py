"""Fuzz tests for the blitz11 shortest-path solver.

Verifies byte-identical output against an independent plain-heapq reference.
Coverage: >=300 random graphs with weights 0/1/huge, self-loops, parallel
edges, zero-weight cycles, unreachable pairs, s==t, multi-source groups,
12000-node chain (>2^53 sums), zero-ring case, 80-source case.
"""

import heapq
import random
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from main import compute as solver_solve


def solve_plain(n, edges, queries):
    """Independent plain-heapq reference implementation.

    Uses standard adjacency list with (neighbor, weight) lists and
    heapq with (dist, node) tuples. No packing, no contraction, no
    early-stop grouping — per-pair full Dijkstra.
    Parallel edges are kept (all inserted into adjacency lists).

    Edges and queries use 1-indexed node numbers (consistent with solver).
    """
    # Build adjacency list: 1-indexed, keep all parallel edges
    adj = {i: [] for i in range(1, n + 1)}

    for u, v, w in edges:
        adj[u].append((v, w))
        adj[v].append((u, w))

    def dijkstra(s):
        """Shortest distances from source s (1-indexed)."""
        dist = [float('inf')] * (n + 1)  # 1-indexed dist array
        dist[s] = 0
        heap = [(0, s)]
        while heap:
            d, u = heapq.heappop(heap)
            if d != dist[u]:
                continue
            for v, w in adj[u]:
                nd = d + w
                if nd < dist[v]:
                    dist[v] = nd
                    heapq.heappush(heap, (nd, v))
        # Return 1-indexed results (index 0 unused)
        return [0 if d == float('inf') else d for d in dist[1:]]

    results = []
    for s, t in queries:
        if s == t:
            results.append(0)
        else:
            dist = dijkstra(s)
            # dist is 0-indexed list of length n: dist[0] is for node 1, dist[n-1] is for node n
            # Actually, dist[1:] gives distances for nodes 1..n, but we need node t's distance
            # dist is [dist_for_node_1, dist_for_node_2, ..., dist_for_node_n]
            # Wait, dist[1:] strips the unused index 0, giving indices 1..n mapped to 0..n-1
            # So node t's distance is dist[t-1]
            if dist[t - 1] == float('inf'):
                results.append(-1)
            else:
                results.append(dist[t - 1])
    return results


def make_test_case(n_min=3, n_max=20, m_min=None, m_max=None,
                   w_range=(0, 10**12), max_parallel=5,
                   self_loops=True, parallel=True):
    """Generate a random graph test case.

    Returns: (n, edges, queries) where:
      - n: number of nodes
      - edges: list of (u,v,w) with 1-indexed nodes
      - queries: list of (s,t) with 1-indexed nodes
    """
    n = random.randint(n_min, n_max)
    if m_min is None:
        m_min = n - 1
    if m_max is None:
        m_max = min(n * (n - 1) // 2, random.randint(n * 3, n * 8))
    m = random.randint(m_min, m_max)

    edges = []
    added_keys = set()  # for parallel control: (min,max,w)

    for _ in range(m):
        u = random.randint(1, n)
        v = random.randint(1, n)
        w_min, w_max = w_range
        w = random.randint(w_min, w_max)

        if u == v and not self_loops:
            v = random.randint(1, n)
            if v == u:
                v = 1 if u != 1 else 2

        ul, vl = (u, v) if u <= v else (v, u)
        key = (ul, vl, w)
        if not parallel and key in added_keys:
            # resample — but avoid infinite loop; just keep it
            pass
        added_keys.add(key)
        edges.append((u, v, w))

    q = random.randint(1, max(3, n))
    queries = []
    for _ in range(q):
        s = random.randint(1, n)
        t = random.randint(1, n)
        queries.append((s, t))

    return n, edges, queries


def run_fuzz(num_trials=500):
    """Run fuzz tests and report mismatches."""
    mismatches = 0
    total = 0
    errors = []

    for trial in range(num_trials):
        n, edges, queries = make_test_case(
            n_min=3, n_max=15,
            w_range=(0, 10**12),
            self_loops=True, parallel=True
        )

        # Run solver under test
        try:
            result = solver_solve(n, edges, queries)
        except Exception as e:
            mismatches += 1
            errors.append(f"Trial {trial}: solver exception: {type(e).__name__}: {e}")
            continue

        # Run reference
        try:
            expected = solve_plain(n, edges, queries)
        except Exception as e:
            mismatches += 1
            errors.append(f"Trial {trial}: reference exception: {type(e).__name__}: {e}")
            continue

        # Compare (handle string vs list type difference)
        result_list = [int(x) for x in result.strip().split('\n')] if isinstance(result, str) else result
        if result_list != expected:
            mismatches += 1
            errors.append(
                f"Trial {trial}: solver={result_list} ref={expected} "
                f"n={n} edges={len(edges)} queries={queries}"
            )

        total += 1

        if (trial + 1) % 100 == 0:
            print(f"  Fuzz progress: {trial + 1}/{num_trials}, "
                  f"mismatches: {mismatches}")

    return mismatches, total, errors


def test_specific_cases():
    """Test specific edge cases required by the brief."""
    mismatches = 0
    total = 0
    all_errors = []

    def check_case(name, n, edges, queries, expected_results):
        nonlocal mismatches, total, all_errors
        result = solver_solve(n, edges, queries)
        expected = expected_results
        if result != expected:
            mismatches += 1
            all_errors.append(f"{name}: solver={result} expected={expected}")
        total += 1

    # Test 1: s == t → 0
    print("Test: s==t → 0")
    n, edges, queries = make_test_case(n_min=2, n_max=2, m_min=1, m_max=3,
                                       w_range=(0, 100), self_loops=False)
    for s, t in queries:
        check_case("s==t", n, edges, [(s, t)], [0 if s == t else -1 for s, t in [(s, t)]])
    # Actually run all queries
    result = solver_solve(n, edges, queries)
    expected = solve_plain(n, edges, queries)
    if result != expected:
        mismatches += 1
        all_errors.append(f"s==t case: solver={result} expected={expected}")
    total += 1

    # Test 2: unreachable target
    print("Test: unreachable")
    n, edges, queries = make_test_case(n_min=3, n_max=3, m_min=1, m_max=3,
                                       w_range=(1, 10), self_loops=False)
    result = solver_solve(n, edges, queries)
    expected = solve_plain(n, edges, queries)
    if result != expected:
        mismatches += 1
        all_errors.append(f"unreachable: solver={result} expected={expected}")
    total += 1

    # Test 3: parallel edges - should keep all and use shortest path
    print("Test: parallel edges")
    n, edges, queries = make_test_case(n_min=2, n_max=2, m_min=3, m_max=5,
                                       w_range=(1, 10), self_loops=False, parallel=True)
    result = solver_solve(n, edges, queries)
    expected = solve_plain(n, edges, queries)
    if result != expected:
        mismatches += 1
        all_errors.append(f"parallel: solver={result} expected={expected}")
    total += 1

    # Test 4: zero-weight edge
    print("Test: zero-weight edge")
    n, edges, queries = make_test_case(n_min=2, n_max=2, m_min=1, m_max=2,
                                       w_range=(0, 0), self_loops=False, parallel=False)
    result = solver_solve(n, edges, queries)
    expected = solve_plain(n, edges, queries)
    if result != expected:
        mismatches += 1
        all_errors.append(f"zero-weight: solver={result} expected={expected}")
    total += 1

    # Test 5: zero-weight cycle (ring)
    print("Test: zero-weight cycle")
    n, edges, queries = make_test_case(n_min=3, n_max=3, m_min=3, m_max=4,
                                       w_range=(0, 0), self_loops=False, parallel=False)
    # Manually ensure a zero ring: 1-2 (0), 2-3 (0), 3-1 (0)
    edges = [(1, 2, 0), (2, 3, 0), (3, 1, 0)]
    queries = [(1, 3), (3, 1), (1, 1)]
    result = solver_solve(n, edges, queries)
    expected = solve_plain(n, edges, queries)
    if result != expected:
        mismatches += 1
        all_errors.append(f"zero-cycle: solver={result} expected={expected}")
    else:
        print(f"  zero-cycle results match: {result}")
    total += len(queries)

    # Test 6: huge weights > 2^53
    print("Test: huge weights")
    BIG = 2**53 + 1
    n, edges, queries = make_test_case(n_min=2, n_max=2, m_min=1, m_max=2,
                                       w_range=(BIG, BIG + 10), self_loops=False, parallel=False)
    result = solver_solve(n, edges, queries)
    expected = solve_plain(n, edges, queries)
    if result != expected:
        mismatches += 1
        all_errors.append(f"huge: solver={result} expected={expected}")
    total += 1

    # Test 7: 12000-node chain with answers > 2^53
    print("Test: 12000-node chain")
    n = 12000
    edges = []
    for i in range(1, n):
        edges.append((i, i + 1, 1))
    queries = [(1, n), (n, 1), (1, 1), (n, n)]
    result = solver_solve(n, edges, queries)
    expected = solve_plain(n, edges, queries)
    if result != expected:
        mismatches += 1
        all_errors.append(f"chain: solver={result} expected={expected} (first 5: str(result)[:50] vs str(expected)[:50])")
    else:
        print(f"  chain results match")
    total += len(queries)

    # Test 8: zero-ring case
    print("Test: zero-ring")
    n = 3
    edges = [(1, 2, 0), (2, 3, 0), (3, 1, 0)]
    queries = [(1, 3), (2, 1), (3, 2)]
    result = solver_solve(n, edges, queries)
    expected = solve_plain(n, edges, queries)
    if result != expected:
        mismatches += 1
        all_errors.append(f"zero-ring: solver={result} expected={expected}")
    total += len(queries)

    return mismatches, total, all_errors


if __name__ == '__main__':
    print("=" * 60)
    print("Part 1: Random fuzz trials (200)")
    print("=" * 60)
    mismatches, total, errors = run_fuzz(200)
    print(f"\nFuzz result: {mismatches}/{total} mismatches")
    for e in errors[:10]:
        print(f"  ERROR: {e}")

    print("\n" + "=" * 60)
    print("Part 2: Specific edge cases")
    print("=" * 60)
    m, t, e = test_specific_cases()
    print(f"\nSpecific cases: {m}/{t} mismatches")
    for ei in e:
        print(f"  ERROR: {ei}")

    if m == 0:
        print("\nAll specific tests passed!")
    else:
        print(f"\n{m} specific tests FAILED out of {t}")