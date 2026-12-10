import os
import sys
from heapq import heappop, heappush


def solve(inp, outp):
    with open(inp, "rb") as f:
        data = f.read()
    it = iter(map(int, data.split()))
    n = next(it)
    m = next(it)
    q = next(it)

    adj = [[] for _ in range(n)]
    for _ in range(m):
        u = next(it)
        v = next(it)
        w = next(it)
        if u != v:
            adj[u].append((v, w))

    queries = []  # (s, t) per query index
    for _ in range(q):
        queries.append((next(it), next(it)))

    ans = [-1] * q

    # Group queries by source; s == t answers 0 without a search.
    groups = {}
    protected = bytearray(n)
    for idx, (s, t) in enumerate(queries):
        protected[s] = 1
        protected[t] = 1
        if s == t:
            ans[idx] = 0
        else:
            groups.setdefault(s, []).append((idx, t))
    if not groups:
        with open(outp, "wb") as f:
            f.write(("\n".join(map(str, ans)) + "\n").encode())
        return

    # A node is kept if it is a query endpoint or branches (outdeg >= 2).
    # Other nodes resolve through their single edge (chain), or not at all
    # (outdeg 0, or a chain ending in a cycle: a dead end for our queries).
    keep = bytearray(n)
    for u in range(n):
        if protected[u] or len(adj[u]) >= 2:
            keep[u] = 1

    # esc[u] for non-kept u: (exit_node, weight_from_u) or None.
    esc = [None] * n
    state = bytearray(n)  # 0 unvisited, 1 in stack, 2 done (non-kept only)
    for start in range(n):
        if keep[start] or state[start]:
            continue
        path = []
        u = start
        result = None
        while True:
            if keep[u]:
                result = esc[u] if False else result  # placeholder, set below
                break
            if state[u] == 2:
                result = esc[u]
                break
            if state[u] == 1:
                result = None  # cycle among chain nodes
                break
            if not adj[u]:
                state[u] = 2
                esc[u] = None
                result = None
                break
            state[u] = 1
            path.append(u)
            u = adj[u][0][0]
        # u is kept, done, or cyclic. Walk path backwards accumulating.
        if keep[u]:
            cur_node, cur_w = u, 0
            for node in reversed(path):
                cur_w += adj[node][0][1]
                esc[node] = (cur_node, cur_w)
                state[node] = 2
        elif result is not None:
            cur_node, cur_w = result
            for node in reversed(path):
                cur_w += adj[node][0][1]
                esc[node] = (cur_node, cur_w)
                state[node] = 2
        else:
            for node in path:
                esc[node] = None
                state[node] = 2

    # Reduced graph on kept nodes (same ids, sparse).
    radj = [[] for _ in range(n)]
    for u in range(n):
        if not keep[u]:
            continue
        lst = radj[u]
        for v, w in adj[u]:
            if keep[v]:
                lst.append((v, w))
            else:
                e = esc[v]
                if e is not None:
                    lst.append((e[0], w + e[1]))
    adj = None

    dist = [0] * n
    stamp = [0] * n
    is_target = [0] * n
    target_ans = [-1] * n
    cur_stamp = 0
    cur_target = 0

    for s, qs in groups.items():
        cur_stamp += 1
        cur_target += 1
        # Distinct targets for this source.
        remaining = 0
        for _, t in qs:
            if is_target[t] != cur_target:
                is_target[t] = cur_target
                target_ans[t] = -1
                remaining += 1
        stamp[s] = cur_stamp
        dist[s] = 0
        heap = [(0, s)]
        while heap and remaining:
            d, u = heappop(heap)
            if stamp[u] != cur_stamp or d != dist[u]:
                continue
            if is_target[u] == cur_target:
                target_ans[u] = d
                remaining -= 1
                if not remaining:
                    break
            for v, w in radj[u]:
                nd = d + w
                if stamp[v] != cur_stamp:
                    stamp[v] = cur_stamp
                    dist[v] = nd
                    heappush(heap, (nd, v))
                elif nd < dist[v]:
                    dist[v] = nd
                    heappush(heap, (nd, v))
        for idx, t in qs:
            ans[idx] = target_ans[t]

    with open(outp, "wb") as f:
        f.write(("\n".join(map(str, ans)) + "\n").encode())


def main():
    argv = sys.argv
    if len(argv) >= 3:
        solve(argv[1], argv[2])
        return
    if os.path.isdir("/input"):
        names = os.listdir("/input")
        if names:
            name = names[0]
            os.makedirs("/output", exist_ok=True)
            solve(os.path.join("/input", name),
                  os.path.join("/output", name.rsplit(".", 1)[0] + ".out"))
            return
    if len(argv) == 2:
        solve(argv[1], argv[1].rsplit(".", 1)[0] + ".out")
        return


if __name__ == "__main__":
    main()
