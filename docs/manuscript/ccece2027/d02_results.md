# D02 — Nominal reporting-ratio and composition preservation

Status: reference execution complete; local reproduction pending. Retrospective analysis under the unchanged Steps 07–08 protocol (SHA-256 `1e883f57d8e3ecda0a0fca68e84f34f5b294c33f60fb4215559ad354c50dd2ec`). D01 commit reference `fd004eb`. The protocol was prepared before D01/D02 but was not yet tracked in the user's repository as of the supplied Git output. The original protocol is included unchanged for preservation; this is not preregistration.

## Definitions and inputs

Use D01's validated distinct identity counts for all twelve transmitters, nine runs, three receivers and observed union. Verify all original input hashes recorded in D01 provenance, manifest SEND counts from the twelve SD schedules, identities, row completeness and aggregate sums. Let m_j be nominal SEND slots (sum 240), n_j observed distinct identities, p_j=m_j/240, f_j=n_j/sum(n_j). Source-level TV = 0.5 sum |f_j-p_j|. Pool by SEND-count strata (64,32,16,8,4) for role-level TV. Also compare each receiver's composition with the observed union, and report union versus nominal separately. Record ratios to TXA and source-level union-conditioned retention; undefined denominators are blank. No actual transmission-set reconstruction or phase alignment is assumed. Nominal full-period composition is not necessarily the exact target for a finite capture window. No inference of physical loss, application utility or complete coverage.

Strict within-run receiver pair ranking: more count and greater nominal source TV is a reversal of the lower-TV preference; equal counts or TV ties are separate. This is descriptive, not 27 independent trials. TV is an established statistic and deterministic given counts and targets.

## Results (W0; retained metadata)

Mean TV across three runs per condition:

| Condition | RXA | RXB | RXC | Observed union |
|---|---:|---:|---:|---:|
| A | 0.02240 | 0.01518 | 0.01443 | 0.01419 |
| B | 0.01427 | 0.03045 | 0.01912 | 0.01386 |
| C | 0.15335 | 0.25780 | 0.05553 | 0.05425 |

Of 27 receiver-pair comparisons, 25 have more count and lower TV; two reverse: Run 041 RXB (1622, 0.016276) vs RXC (1617, 0.013605); Run 045 RXC (1675, 0.014726) vs RXA (1672, 0.013995). Run 041 persists across all variants; Run 045 has no reversal in W2 (count tie). Neither repeats across an entire condition. W0/W1/W3/W4/SEQ each have 25 aligned and 2 reversed pairs; W2 has 25 aligned, 1 reversed and 1 tie. Do not claim general divergence of reception quantity and composition fidelity.

Outdoor nominal TV for RXB exceeds RXA and RXC in all three runs across all six variants. In W0 RXC is nearly identical to the union composition (TV to union 0.00109, 0.00486, 0.00444 for 046–048). Yet the union itself departs from nominal (0.01812, 0.03992, 0.10470). In Run 048 union TXB contributes 43/1502=2.86% versus 32/240=13.33% nominal, accounting for the full negative mass of source TV; all other source shares exceed nominal. This is a nominal representation deficit, not a measured physical loss probability. Union TV for 048 remains 0.10470–0.11031 across all variants. Union pooling by rates reduces source TV to 0.08642 in W0 048, masking some within-group imbalance. In W0 outdoor RXA, pooling reduces mean source TV from 0.15335 to 0.09310. The reduction is mathematical cancellation, not evidence of a different reception process.

Removing the Run 046 RXB metadata-discrepant observation changes nominal source TV at most 0.001051 across the six variants and four views. No changes in the pair ranking outcomes for Run 046. Union unaffected. D01 window limitations remain.

## Interpretation and decision

D02 establishes descriptive nominal-composition mismatch and separation of receiver-to-union differences from union-to-plan differences. It provides a useful benchmark that cannot be inferred from observed counts alone without a target, but the calculation is fully reproducible from ordinary source counts plus known scheduled rates. It is not new mathematics or evidence that schedule-aware conventional analysis is inferior. Most count rankings agree with nominal TV rankings; the two small exceptions do not meet the three-repeat criterion for a stronger empirical claim. Continue to D03 and D04 as defined, not new threshold searches or new experiments. D04 should test annotation composition after accounting for source counts. No manuscript changes yet.

## Reproduction

Eight unit tests passed in reference execution. The reference uses Python 3.13.5, standard library only. Output: 240 view rows, 2880 source rows, 1200 rate-stratum rows, 180 receiver-pair rows, 72 condition summary rows, provenance JSON. All CSV output uses LF. D02 consumes D01 outputs and verifies recorded original input hashes; it does not independently reparse raw logs. Canonical artifacts should be generated locally using the committed D01 outputs. Source and artifact hashes are recorded in D02 provenance. The original protocol is a required input and its hash is verified. Do not commit the reference_outputs directory.
