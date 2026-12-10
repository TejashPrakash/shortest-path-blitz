# SPDX-License-Identifier: MIT
import os
import sys
from heapq import heappop, heappush

INF = 10 ** 30


def solve(inp, outp):
    with open(inp, "rb") as f:
        data = f.read()
    ints = list(map(int, data.split()))
    n, m, q = ints[0], ints[1], ints[2]
    eend = 3 + 3 * m
    us = ints[3:eend:3]
    vs = ints[4:eend:3]
    ws = ints[5:eend:3]
    qs = ints[eend:]

    # Group queries by source, mark endpoints; s == t answers 0.
    ans = [-1] * q
    groups = {}
    protected = bytearray(n)
    i = 0
    for idx in range(q):
        s = qs[i]
        t = qs[i + 1]
        i += 2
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

    # Outdegree and sole successor per node. Self-loops stay in the
    # degree count: a lone self-loop resolves as a dead cycle below,
    # and a self-loop beside a real edge just keeps that node, whose
    # self-loop relaxes to nothing in Dijkstra (weights are >= 0).
    deg = [0] * n
    sole_v = [-1] * n
    sole_w = [0] * n
    for u, v, w in zip(us, vs, ws):
        deg[u] += 1
        sole_v[u] = v
        sole_w[u] = w

    # Keep endpoints and branching nodes (deg >= 2). Every other node
    # resolves through its sole edge to a kept exit, or to nothing if
    # its chain ends at a sink or cycles forever (a dead end here:
    # no query endpoint sits on it, so no shortest path needs it).
    keep = bytearray(n)
    esc_node = [-1] * n
    esc_w = [0] * n
    state = bytearray(n)
    for start in range(n):
        if protected[start] or deg[start] >= 2:
            keep[start] = 1
            continue
        if state[start] or deg[start] == 0:
            state[start] = 2
            continue
        path = []
        u = start
        rn = -1
        rw = 0
        term = False
        while True:
            if protected[u] or deg[u] >= 2:
                keep[u] = 1
                term = True
                break
            if state[u] == 2:
                rn = esc_node[u]
                rw = esc_w[u]
                break
            if state[u] == 1 or deg[u] == 0:
                if deg[u] == 0:
                    state[u] = 2
                rn = -1
                break
            state[u] = 1
            path.append(u)
            u = sole_v[u]
        if term:
            cn, cw = u, 0
            for node in reversed(path):
                cw += sole_w[node]
                esc_node[node] = cn
                esc_w[node] = cw
                state[node] = 2
        elif rn >= 0:
            cn, cw = rn, rw
            for node in reversed(path):
                cw += sole_w[node]
                esc_node[node] = cn
                esc_w[node] = cw
                state[node] = 2
        else:
            for node in path:
                esc_node[node] = -1
                state[node] = 2

    # Reduced graph: kept nodes only, chains spliced into super-edges.
    radj = [[] for _ in range(n)]
    for u, v, w in zip(us, vs, ws):
        if not keep[u]:
            continue
        if keep[v]:
            radj[u].append((v, w))
        else:
            e = esc_node[v]
            if e >= 0:
                radj[u].append((e, w + esc_w[v]))

    # Dijkstra per source group, stopping when its targets settle.
    # Fresh distance lists (C-speed fill) for few sources; stamp lists
    # when there are many sources over a large node set.
    push = heappush
    pop = heappop
    is_t = [0] * n
    tans = [-1] * n
    ct = 0
    if len(groups) * n <= 500000:
        for s, qlist in groups.items():
            ct += 1
            rem = 0
            for _, t in qlist:
                if is_t[t] != ct:
                    is_t[t] = ct
                    tans[t] = -1
                    rem += 1
            dist = [INF] * n
            dist[s] = 0
            heap = [(0, s)]
            while heap and rem:
                d, u = pop(heap)
                if d != dist[u]:
                    continue
                if is_t[u] == ct:
                    tans[u] = d
                    rem -= 1
                    if not rem:
                        break
                au = radj[u]
                if len(au) == 1:
                    v, w = au[0]
                    nd = d + w
                    if nd < dist[v]:
                        dist[v] = nd
                        push(heap, (nd, v))
                else:
                    for v, w in au:
                        nd = d + w
                        if nd < dist[v]:
                            dist[v] = nd
                            push(heap, (nd, v))
            for idx, t in qlist:
                ans[idx] = tans[t]
    else:
        dist = [0] * n
        stamp = [0] * n
        cs = 0
        for s, qlist in groups.items():
            ct += 1
            cs += 1
            rem = 0
            for _, t in qlist:
                if is_t[t] != ct:
                    is_t[t] = ct
                    tans[t] = -1
                    rem += 1
            stamp[s] = cs
            dist[s] = 0
            heap = [(0, s)]
            while heap and rem:
                d, u = pop(heap)
                if stamp[u] != cs or d != dist[u]:
                    continue
                if is_t[u] == ct:
                    tans[u] = d
                    rem -= 1
                    if not rem:
                        break
                au = radj[u]
                if len(au) == 1:
                    v, w = au[0]
                    nd = d + w
                    if stamp[v] != cs:
                        stamp[v] = cs
                        dist[v] = nd
                        push(heap, (nd, v))
                    elif nd < dist[v]:
                        dist[v] = nd
                        push(heap, (nd, v))
                else:
                    for v, w in au:
                        nd = d + w
                        if stamp[v] != cs:
                            stamp[v] = cs
                            dist[v] = nd
                            push(heap, (nd, v))
                        elif nd < dist[v]:
                            dist[v] = nd
                            push(heap, (nd, v))
            for idx, t in qlist:
                ans[idx] = tans[t]

    with open(outp, "wb") as f:
        f.write(("\n".join(map(str, ans)) + "\n").encode())


def main():
    argv = sys.argv
    if len(argv) >= 3:
        solve(argv[1], argv[2])
        return
    if os.path.isdir("/input"):
        names = sorted(os.listdir("/input"))
        if names:
            name = names[0]
            os.makedirs("/output", exist_ok=True)
            solve(os.path.join("/input", name),
                  os.path.join("/output", name.rsplit(".", 1)[0] + ".out"))
            return
    if len(argv) == 2:
        solve(argv[1], argv[1].rsplit(".", 1)[0] + ".out")


if __name__ == "__main__":
    main()
