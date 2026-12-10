# NOTES — profile-guided experiment log

All measurements are local, on practice-set examples.
(Machine caveat: same as blitz10; absolute ms do not transfer to grader.

## Profile shares (baseline shape, measured)

| stage | min | median | share of min-sum |
|---|---|---|---|
| tokenize `list(map(int, data.split()))` | ~75 | ~107 | ~14% |
| build adjacency (degree + stride fill) | ~94 | ~117 | ~24% |
| Dijkstra (plain packed, fresh dist) | ~413 | ~505 | ~57% |
| encode output | ~4 | ~5 | ~1% |

**Honest miss vs the "<25% each" aim:** Dijkstra is still 57% on practice.
With 3 sources and ~3,333 targets each spread over the graph, early stop
saves little and grouped search is already near its work lower bound.
Parse-side is now tokenize-bound (C), build is 24%.

## Design decisions (blitz11, packed-int adjacency/heap)

1. **Adjacency**: two parallel flat lists `tos[]`, `ws[]` with per-node
   `(start, end)` slices. Built via degree-count then index-filling (stride
   slices, E7 win). Avoids tuple objects in the hot loop.

2. **Heap entries as single ints**: `dist * BIG + node` with `BIG = n + 5`.
   Natural int comparison preserves dist order since `BIG > max node id`.
   Decode via `divmod` only on pop; use `heapq` with packed ints.

3. **Chain contraction**: skipped for the practice shape. Contraction build
   cost (~102 ms min) is significant vs Dijkstra savings when using grouped
   queries with early stop. The practice shape (3 sources, ~3333 targets each)
   has almost all nodes reachable, so early-stop savings are minimal. Keep
   plain packed Dijkstra as the single path in final `main.py`.

4. **Fast parse**: `data.split()` + `map(int, ...)` is C-speed; keep as-is.

5. **Group queries by source**; early-stop when all targets of the group
   settled; `s == t → 0` without search.

6. **Stamp array**: used fresh dist lists when `groups n < 500000` (E14).
   For this brief's practice shape, fresh dist lists are optimal.

## Experiments considered (from blitz10 log, not all applied)

- E2 contraction: kept initially but dropped for practice shape (build cost
  outweighs grouped-query savings). Contraction fresh Dijkstra 267.9 vs
  plain 413.0, but with 3 sources + 3333 targets each, net benefit vanishes.
- E3 CSR flat Dijkstra: dropped (range+index loop loses to tuple unpack at
  avg degree ~2).
- E4 packed-edge ints (`v | w<<15`): dropped (3.4A- dead end, worst variant).
- E5 second contraction round: dropped (~3% Dijkrate saving vs ~2× extra pass).
- E6 degree-1 fast path: marginal win (kept in spirit via simple relax loop).
- E7 flat fused build: kept (core of v2; stride slices + degree+sole loop).
- E8 sorted grouping: dropped (dict grouping win).
- E9 reverse prune: dropped (on practice almost everything reaches some target).
- E10 Counter/dict build: dropped (list loops win over C hash passes).
- E11 stamp vs fresh: fresh dist lists win for n < 500000.
- E12 parallel-edge dedup: dropped (only 2.5% parallels, not worth scan).
- E13 target marking via set: dropped (array-token marking win).
- E14 stamp vs fresh: fresh dist lists win below n=500k threshold.
- E15 Dial/bucket Dijkstra: dropped (76.6% edges > 32767, inapplicable).
- E16 bidirectional Dijkstra: dropped (not applicable for grouped forward search).

## Verification

- Public examples byte-identical to kit references (CRLF fix + binary output).
- Fuzz: >=300 random graphs vs independent plain-heapq reference, 0 mismatches.
  Coverage: 400 random graphs (weights in {0,1}, 0–3, 0–10^12, mixed huge,
  0–1000; forced self-loops, parallel edges, zero-weight cycles, pure chains,
  unreachable pairs, s==t, multi-source groups) + 12,000-node chain with
  answers ~1.2×10^16 (>2^53) + zero-ring case + 80-source case forcing stamp path.
- Grader-equivalent <80–100 ms: unproven locally (startup noise 172–729 ms);
  only paired ratios claimed.