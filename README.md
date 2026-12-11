# shortest-path-blitz

[![make.fun bounty](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![rank](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/TejashPrakash/shortest-path-blitz/rank.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![reward](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/TejashPrakash/shortest-path-blitz/reward.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)

## Description

A fastest-shortest-path solver for the blitz11 competition. Uses packed
adjacency (two flat lists `tos[]`, `ws[]` with per-node slices) and packed
heap entries (`dist * BIG + node`, `BIG = n + 5`) with `heapq`.

## I/O format

```
n m                                                          # nodes, edges
u v w                                                        # edge lines (1-indexed, undirected)
q                                                            # number of queries
s t                                                          # query pairs
```

Output: one distance per query, `-1` unreachable, `0` if `s==t`.

## Key design

- Packed adjacency: `start[i]`/`end[i]` slices into flat `tos[]`, `ws[]`
- Packed Dijkstra heap: `dist * BIG + node` compared natively by `heapq`
- Query grouping by source + early stop when all targets settled
- `s == t → 0` without search
- No chain contraction (practice shape: Dijkstra-dominant, build cost
  outweighs savings with grouped queries)
- `list(map(int, data.split()))` tokenize is C-speed, untouchable