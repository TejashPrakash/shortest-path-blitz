# NOTES — profile-guided experiment log

All measurements are local, on `examples/input/p1-practice.in`
(N=13003, M=27207, Q=10000, 3 source groups) unless stated.

**Machine caveat (load-bearing):** this Windows box is heavily contended.
`python -c pass` startup measured between 172 ms and 729 ms (min of 5)
in different sessions, and identical in-process work drifts 2–3× between
blocks minutes apart. Absolute local milliseconds therefore do **not**
transfer to the grader (whose cpu_us is net of a null entry). Decisions
below use *paired interleaved* runs instead: variants alternate in
rotated order round by round, and the reported statistic is the median
per-round ratio against the round's baseline run, which cancels drift.
Cold-subprocess timings are recorded once (E11) and were *not* used for
decisions. Min-of-5 (or more) is reported alongside.

## Profile shares (baseline shape, interleaved 9 rounds, ms min/median)

| stage | min | median |
|---|---|---|
| tokenize `list(map(int, data.split()))` | 74.8 | 106.5 |
| parse to tuple adjacency (index loop) | 158.3 | 200.0 |
| parse to tuple adjacency (`next(map(...))` iter) | 157.7 | 183.3 |
| group queries by source | 20.6 | 29.3 |
| chain contraction (tuple version) | 102.4 | 121.2 |
| Dijkstra contracted, fresh dist | 267.9 | 344.3 |
| Dijkstra contracted, stamp dist | 271.1 | 405.3 |
| Dijkstra plain (no contraction), fresh | 413.0 | 504.8 |
| encode output | 4.0 | 4.8 |

Contraction pays for itself in Dijkstra (413 → 268) at a build cost of
~102; net keep. Tokenize is pure C and untouchable in stdlib Python.

## Candidate stage shares (final shape, interleaved 9 rounds)

| stage | min | median | share of min-sum |
|---|---|---|---|
| tokenize | 52.4 | 67.8 | 14% |
| stride slices + grouping | 16.6 | 22.6 | 4% |
| degree/sole + resolve + reduced build | 94.1 | 116.8 | 24% |
| Dijkstra (fresh, deg-1 fast path) | 219.7 | 248.3 | 57% |
| encode output | 3.5 | 5.1 | 1% |
| **sum of mins** | **386.2** | | |

Honest miss vs the "<25% each" aim: Dijkstra is still 57% on practice.
With 3 sources and ~3,333 targets each spread over the graph, early
stop saves little and grouped search is already near its work lower
bound; every measured attempt to shrink its work further (E5, E9, E12)
cost more in build time than it saved. Parse-side is now tokenize-bound
(C), build is 24%.

## Experiments

- **E1 parse variants** (sequential bench, ms): `next(map)` 116.8,
  list+index 120.4, zip-of-stride-slices 127.5, tokenize alone 47.5,
  `split` alone 11.9. → keep `list(map(int, data.split()))`; stride
  slices win later *inside* the flat build (E7), not as tuple parse.
- **E2 contraction on/off:** Dijkstra fresh plain min 413.0 vs
  contracted 267.9 (shares table), contract cost 102.4. → **keep**.
  Reduced graph: 21,033 edges (self-loops dropped there), 9,818 kept
  nodes of 13,003.
- **E3 CSR flat Dijkstra** (build excluded): 152.4 vs tuples-fresh
  118.4 sequential; whole-pipe paired mins CSR 474.3/medians 512.6 vs
  contract_fresh 353.5/440.4. → **drop CSR** (range+index loop loses to
  tuple unpack at average degree ~2).
- **E4 packed-edge ints** (`v | w<<15`, decode per relax): whole-pipe
  min 519.6, median 534.8 — worst variant. → **drop** (agrees with the
  known 3.4× dead end from the brief's context).
- **E5 second contraction round:** edges 21,033 → 20,462 (−2.7%),
  kept nodes 9,818 → 9,283, but whole-pipe min 416.8/median 577.5 vs
  contract_fresh 353.5/440.4. → **drop**; the extra O(N+M) pass costs
  more than the ~3% Dijkstra saving on practice.
- **E6 degree-1 specialization in the relax loop:** paired Dijkstra
  median ratio 0.962, mean 0.973 vs plain fresh (9 rounds). Small but
  consistent win; 3,246 kept nodes on practice have degree 1. → **keep**
  (marginal; noted as the weakest kept win).
- **E7 flat fused build** (stride slices, degree+sole loop, fused
  keep/resolve scan, reduced build by zip; no first tuple adjacency):
  paired whole-pipe median ratio 0.882 / mean 0.896 vs tuple baseline
  (11 rounds). Final `solve()` re-measured paired: baseline min 631.5,
  v2 min 549.8, median/ms 700.7 vs 631.7, median ratio **0.913**.
  → **keep** (core of v2).
- **E8 sorted grouping** (`sorted(range(q), key=ss.__getitem__)` +
  `bisect` segments): paired median ratios 0.983 (flat) and 1.031
  (tuple) vs dict grouping. → **drop**; keep dict grouping fused with
  endpoint marking.
- **E9 reverse prune** (keep only nodes that can reach a target;
  reverse-adjacency + stack + filter): paired Dijkstra median ratio
  1.443, mean 1.504 vs fresh. → **drop**; on practice almost everything
  reaches some target, so the two extra edge passes buy ~nothing.
- **E10 Counter + `dict(zip(...))` build:** paired build-stage median
  ratio 1.116, min 145.7 vs current 116.2 (15 rounds). Three C hash
  passes over 27k edges + two big dicts lose to plain list loops.
  → **drop**.
- **E11 cold subprocess (min-of-5 era, practice):** baseline cold min
  520.5 ms, v2 cold min 534.8 ms, paired median ratio 1.035 (7 rounds),
  with null-entry startup min 172.3 ms in the same session and spikes
  to 717 ms. → **not decision-grade** on this box (startup/AV noise ≫
  the ~10% work difference); recorded for honesty, superseded by E7's
  in-process paired measurement.
- **E12 parallel-edge dedup:** measured on the reduced graph —
  only 524 of 21,191 edges (2.5%) are extra parallels, so dedup can
  save at most ~1.4% of total time while adding a scan to every build
  insertion. → **drop** (statistically bounded, not prototyped).
- **E13 target marking via set:** paired median ratio 0.972 but mean
  1.016 vs array-token marking. → **drop**; keep fused array marking.
- **E14 stamp vs fresh Dijkstra:** on practice (3 sources) stamp is
  paired-slower, median ratio 1.138. → fresh dist lists when
  `groups × n ≤ 500000`; stamp lists above that (many-source tests
  where a fresh O(N) list per source is the known proportionate loss).
  The stamp path is fuzz-covered (see Verification); the threshold is a
  cost-model choice, not directly measured on a many-source example
  (none is public).
- **E15 Dial / bucket Dijkstra:** **drop, not implemented.** Practice
  reduced edges: max weight 5.38×10^12, 76.6% of edges > 32767,
  90.7% > 64. A bucket structure sized to the weight range is
  inapplicable/incorrect there (the brief's context already records
  plain Dial as a measured dead end on practice).
- **E16 bidirectional Dijkstra:** **drop, not implemented.** Practice
  groups are 3 sources × ~3,333 targets: grouped forward search reuses
  one search per source, while per-pair bidirectional would repeat
  searches and needs a reverse graph. It could only apply to
  single-target groups (the many-source test), where components are
  ≤200 nodes and a full search is already trivial.

## Verification

- Public examples: ex1-brief, ex2-edges, ex3-single, p1-practice all
  **byte-identical** to kit references (checked after the CRLF fix —
  output is written binary — and again for v2).
- Fuzz (`test_fuzz.py` in repo): **403/403 cases, 0 mismatches** vs an
  independent plain-`heapq` reference (full search per source, no
  contraction, no stamps). Coverage: 400 random graphs (weights in
  {0,0,1}, 0–3, 0–10^12, mixed huge, 0–1000; forced self-loops,
  parallel edges, zero-weight cycles, pure chains, unreachable pairs,
  `s == t`, multi-source groups) + a 12,000-node chain with answers
  ~1.2×10^16 (> 2^53) + a zero-ring case + an 80-source × 7,000-node
  case forcing the stamp path.
- Grader-equivalent <80–100 ms: **unproven locally** — this box's
  startup noise alone (172–729 ms) exceeds the whole grader budget,
  so only paired ratios (E6–E10) are claimed, not absolute times.
