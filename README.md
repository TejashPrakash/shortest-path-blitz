# Shortest Path Blitz — Fastest Solver

[![make.fun bounty](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![rank](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/TejashPrakash/shortest-path-blitz/rank.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![reward](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/TejashPrakash/shortest-path-blitz/reward.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)

Exact shortest paths for directed graphs with non-negative integer weights
(up to 10^12 per edge; path totals past 2^53 stay exact Python integers).

## Run

Grading: `python3.13 main.py` reads the single case in `/input/<id>.in` and
writes `/output/<id>.out`.

Locally: `python main.py <input.in> <output.out>`

## Algorithm

1. **Parse** — `list(map(int, data.split()))` (both steps C loops), then
   stride slices give flat edge/query arrays with no per-edge tuples.
2. **Group** queries by source (fused with endpoint marking);
   `s == t` answers 0 with no search.
3. **Chain/leaf contraction** — endpoints and branching nodes
   (out-degree ≥ 2) stay; every other node resolves through its sole
   outgoing edge to a kept exit (chains become super-edges), or to
   nothing when its chain ends at a sink or cycles forever with no
   endpoint on it — those are dead ends no shortest path needs.
4. **Grouped Dijkstra** per source with `heapq`, early stop once the
   source's targets settle (fused target marking). Fresh distance
   lists for few sources; stamp lists when many sources span a large
   node set, so no O(N) reset is paid per source there.

Measured-then-dropped alternatives (CSR, packed edges, second
contraction round, reverse pruning, sorted grouping, Counter/dict-zip
build, Dial, bidirectional) are logged with timings in
[NOTES.md](NOTES.md).

## Verification

- All 4 public examples byte-identical to the kit references.
- `python test_fuzz.py` — 403 cases (400 random graphs with 0-weight
  edges/cycles, self-loops, parallel edges, unreachable pairs,
  `s == t`, multi-source groups, plus a >2^53 chain and a
  stamp-path case) checked against an independent plain-`heapq`
  reference: 0 mismatches.

## License

MIT — see [LICENSE](LICENSE) (`# SPDX-License-Identifier: MIT` in
`main.py`).
