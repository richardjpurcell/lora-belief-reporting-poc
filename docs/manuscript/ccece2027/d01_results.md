# D01 — Recorded-window sensitivity results

Protocol: step07_08_claim_discrimination_protocol.md, SHA-256 1e883f57d8e3ecda0a0fca68e84f34f5b294c33f60fb4215559ad354c50dd2ec. Retrospective analysis; the TXH and TXK candidate findings were already known. The user's approval preceded execution in the conversation, but a local protocol commit has not been independently confirmed.

## Inputs and execution

- Experimental snapshot reference: 67c7c2ff1f91943783c72a3a5d5aea9b6b9e27c1. Executed against the supplied archived repository, not a live Git checkout.
- 27 raw receiver logs, runs 040–048; 12 schedules and manifest; existing parser; archived common-window summaries. Input hashes and execution environment in d01_provenance.json.
- W0 original inclusive common host-time range. W1/W2/W3 trim 5/30/64 seconds from both ends. W4 full individual logs, unequal-window stress only. SEQ uses per-transmitter min/max observed sequence in the W0 union, selecting matching records from full logs; this is an operational clarification of the protocol, not an independent window reference. No synchronized time or unobserved transmission inference.
- Known Run 046 RXB TXI/N121 seq 17 policy e retained in primary results; exclusion sensitivity uses frozen boundaries and removes only that observation.

## Results

All nine W0 counts and all 24 rounded Table III statistics reproduced. All 108 archived source-level agreement partitions reproduced. Six unit tests passed. Output: 54 retained and 6 exclusion run-window rows; 720 source-window rows; 18 retained condition summaries; 108 sequence bounds; 27 raw-log inventory rows; six gate rows. CSV uses LF; undefined ratios are blank. All counts are distinct run-local packet identities, not reception probabilities.

| Window | A mean all-three (%) | B | C |
|---|---:|---:|---:|
| W0 | 97.52 | 96.68 | 60.03 |
| W1 | 97.48 | 96.76 | 59.83 |
| W2 | 97.61 | 96.68 | 58.58 |
| W3 | 97.70 | 96.63 | 58.23 |
| W4 | 97.52 | 96.68 | 59.98 |
| SEQ | 97.52 | 96.68 | 60.03 |

- All windows nonempty. Every C run has lower aggregate all-three/union than every A or B run, for each window variant.
- TXH at RXB absent in each B repeat for each variant, despite nonempty TXH unions. W0 unions: 28,28,29; W3: 20,21,21. Mean B agreement remains 96.63–96.76% over primary windows.
- TXK/TXA at RXB lower than at RXA and RXC for every C run and every variant. W0 RXB ratios: 0.1122,0.2870,0.3608; W3: 0.1093,0.2791,0.3356. Nominal target 0.5 is a full-period schedule ratio, not an exact common-window transmitted ratio.
- W4 adds five receiver-specific identities in total relative to W0: one each RXC in 046/047; one RXB and two RXC in 048. No removals. SEQ has no identity membership additions/removals relative to W0, but its bounds depend on W0.
- Metadata exclusion decreases RXB count and Exactly-Two by one, increases Exactly-One by one, and leaves Union, All-Three and TXK/TXA unchanged for each of six Run 046 variants.

## Decision

D01 gate passed. Proceed to D02 using all runs, transmitters, receivers, and recorded-window variants. The above does not establish novelty: conventional per-source counts and identity agreement can expose these patterns. The analysis does not resolve the underlying timestamp provenance, complete expected SEND set, independent RF loss or latency, or application utility. D02–D05 are not yet executed. No manuscript edits; defer integration until the claim-discrimination gate. Preserve original evidence.

## Reproduction

Copy script to scripts/ and test to tests/; run from repository root:

```sh
python -m unittest discover -s tests -p 'test_step08_d01*.py' -v
python scripts/step08_d01_window_sensitivity.py --repo . --out-dir outputs/step08_claim_discrimination
```

The archived-input run used Python 3.13.5 and pandas 2.2.3; repeat in dcoss-lora-poc Python 3.11.15. Provenance JSON will differ by environment and Git HEAD; compare numerical outputs separately.
