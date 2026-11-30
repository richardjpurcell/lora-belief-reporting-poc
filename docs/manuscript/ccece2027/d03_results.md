# D03 — Equal-rate transmitter controls

Status: reference execution, 2026-11-30; local reproduction pending. D02 user-confirmed commit `0bfc103`; protocol commit `8ad6b1e`; experimental snapshot `67c7c2f`. Retrospective, descriptive investigation under the frozen protocol, not a controlled causal contrast or new RF experiment.

## Method and inventory

Use the D01 per-transmitter identity partitions and D02 nominal composition data. Verify the protocol, manifest, all 50 original D01 input hashes, the D01 input hashes recorded by D02, and the generating D02 module. Cross-check all source counts, union counts, node identities, intended rates, nominal share deviations, union fractions and the D02 total pooling contraction. Evaluate all ten unordered equal-rate source pairs (three each in the 32-, 16-, and 8-SEND strata, one in the 4-SEND stratum), all 60 run/window/metadata combinations, and four views (RXA/RXB/RXC/observed union). Exclude singleton TXA from equal-rate pairs. Emit 2,400 pair-view rows, 960 stratum-view rows, 720 condition/pair summary rows (retained records only), and ten schedule-pair rows. All windows and the Run 046 metadata-exclusion variant are represented. Counts are distinct identities, not transmission counts.

Pair metrics include signed count difference, absolute gap, smaller/larger count ratio (undefined if both zero), source-specific All-Three/Union and receiver/Union fractions (undefined if source union empty), nominal share and signed nominal deviations. Union/Union is one for a nonempty source, not delivery probability. Added descriptive diagnostics: identical SEND-slot sets and stratum-specific TV contraction, H_g = (sum_j |d_j| - |sum_j d_j|)/2 for d_j = observed share minus nominal share. Summing H_g across strata recovers D02's source-to-role TV contraction (singleton contributes zero). This follows from the triangle inequality, not new mathematics. Rate strata are not randomized hardware or placement controls.

## Results

All ten pairs have identical nominal SEND-slot indices within their respective 64-slot schedules. This establishes matched intended slot selection, not matched physical timing, radio environment, or realized transmission history.

| Indoor NLOS run (W0) | TXH at RXB / union | TXL at RXB / union | TXH All-Three / union | TXL All-Three / union |
|---|---:|---:|---:|---:|
| 043 | 0/28 | 28/29 | 0/28 | 28/29 |
| 044 | 0/28 | 20/29 | 0/28 | 20/29 |
| 045 | 0/29 | 20/29 | 0/29 | 20/29 |

The zero-versus-positive contrast persists in every window (including W4 and SEQ); TXL has at least 16 observed RXB identities even under the largest trim W3. The high aggregate agreement in these runs therefore coexists with a complete absence of one member of the matched 4-SEND stratum at RXB. Neither reporting rate nor nominal slot selection alone accounts for this difference. No physical cause is established.

| Outdoor run (W0) | TXB union | TXE union | TXK union | TXB at RXA | TXB at RXB |
|---|---:|---:|---:|---:|---:|
| 046 | 222 | 233 | 207 | 3 | 0 |
| 047 | 169 | 230 | 204 | 6 | 3 |
| 048 | 43 | 226 | 202 | 2 | 2 |

TXB union is below TXE in all three outdoor runs in every window, but TXB exceeds TXK in Run 046 in every window. Do not claim TXB is uniformly the least represented 32-SEND source in the collective evidence. The very large TXB deficit relative to both peers in Run 048 is descriptive, not a repeated magnitude across all runs. RXA observes 3, 6, 2 TXB identities; RXB observes 0, 3, 2. The single metadata discrepancy belongs to TXI, so these specific source counts and partitions are unchanged by its exclusion.

## Pooling

Outdoor mean H_g in W0, in TV units (not percentages):

| View | 32 SEND | 16 SEND | 8 SEND | 4 SEND |
|---|---:|---:|---:|---:|
| RXA | 0.039588 | 0.015263 | 0.005392 | 0 |
| RXB | 0.006709 | 0.028613 | 0 | 0.000541 |
| RXC | 0.008219 | 0 | 0 | 0 |
| Union | 0.008811 | 0 | 0 | 0 |

For RXA, nominal composition TV drops by about 0.06024 when pooling; the 32-SEND stratum contributes about 0.03959 of that contraction. Opposite signed deviations cancel within strata. This is a scale-of-analysis issue, not a new statistical property; pooled reporting-rate categories cannot certify individual-source representation. The full outputs preserve every pair, including ties and reversals; no inference across independent trials is made.

## Decision

D03 supports a bounded descriptive claim that identical prescribed reporting rates and SEND-slot selections can coexist with different receiver-side representation. Conventional per-source reception/identity measurements plus known schedule rates already expose these differences; D03 is supporting evidence, not standalone methodological novelty. Preserve the counterexample in Run 046. Proceed to D04, which conditions on source counts and examines annotation composition. No manuscript edits, no RF causal attribution, no absolute coverage or application utility claims. Exact expected SEND sets, deployed binary hashes and full timestamp provenance remain unestablished.

## Reproduction

Reference execution used Python 3.13.5 and existing D01/D02 reference outputs. Eight unit tests passed. All group contractions reconcile with D02; 50 original input hashes verified. LF CSV checks and candidate contrast sensitivity/exclusion checks passed. Provenance records exact input hashes, script hashes, and execution HEAD if available. Local reproduction in Python 3.11.15 remains required. D03 imports the existing D02 module; no package changes required.
