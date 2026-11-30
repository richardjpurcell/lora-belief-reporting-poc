# LoRa Belief-Reporting Proof of Concept

This repository contains a small-scale ESP32/LilyGO LoRa proof of concept for studying **receiver-side report preservation** under constrained point-to-point LoRa replay.

Synthetic sensing packets carry communication metadata and synthetic usefulness/priority annotations. Physical LoRa receivers provide receiver-side evidence: packet identities, packet counts, RSSI, SNR, recorded inter-arrival timing, and observed sequence gaps. The manifest provides an explicit reference for interpreting reporting composition.

The central research motivation is:

> Agreement with collectively available evidence does not necessarily establish agreement with intended reporting composition.

The current focus of the repository is a **manifest-bound physical LoRa replay testbed**. A replay manifest specifies the intended transmitter identities, reporting schedules, SEND/SKIP structure, and synthetic metadata. Receiver logs are then parsed and compared against that manifest.

This is a laboratory proof of concept. It is not a LoRaWAN system, not an operational adaptive reporting policy, not a live belief-maintenance controller, and not an operational wildfire system.

## Current validated state

The manuscript, **Manifest-Bound LoRa Physical Replay for Measuring Receiver-Side Report Preservation**, is supported by three fixed research milestones:

| Milestone | Commit |
|---|---|
| Original experimental snapshot (`v5.35-readme-final-three-receiver-update`) | [`67c7c2f`](https://github.com/richardjpurcell/lora-belief-reporting-poc/commit/67c7c2ff1f91943783c72a3a5d5aea9b6b9e27c1) |
| Supplementary raw-log audit | [`96b3f25`](https://github.com/richardjpurcell/lora-belief-reporting-poc/commit/96b3f25) |
| D01–D05 composition analyses and claim ledger | [`5776007`](https://github.com/richardjpurcell/lora-belief-reporting-poc/commit/577600772b1874852419b0991ae0012fbdd855ee) |

[Reproduce the manuscript analysis](#reproducing-the-manuscript-analysis) from the archived logs without hardware. This is analytical reproduction, not independent physical replication.

The original experimental synthesis (`v5.34-three-receiver-final-condition-synthesis`) covers three physical conditions:

| Condition | Runs | Description |
|---|---|---|
| A | 040--042 | Close indoor bench |
| B | 043--045 | Indoor residential no-line-of-sight, approximately 30 ft |
| C | 046--048 | Outdoor residential/treed path, approximately 300--500 m, possible line of sight |

The synthesis note is:

- `docs/development/run040_048_three_receiver_final_condition_synthesis.md`

All 27 final receiver bundles passed 321 consistency checks per bundle. The supplementary raw-log audit independently reproduces the recorded identity counts; these checks do not certify individual SEND events or every metadata field.

## Physical setup images

The following images document the physical replay setup and receiver/transmitter context for the final three-receiver work.

<img src="figures/readme/IMG_0921.jpeg" alt="Physical LoRa replay setup image 1" width="650">

<img src="figures/readme/IMG_0922.jpeg" alt="Physical LoRa replay setup image 2" width="650">

<img src="figures/readme/IMG_0924.jpeg" alt="Physical LoRa replay setup image 3" width="650">

<img src="figures/readme/IMG_0926.jpeg" alt="Physical LoRa replay setup image 4" width="650">

## Final three-receiver result

The final experiment compares three receiver-side observations of the same fixed twelve-transmitter manifest replay.

Receivers:

| Receiver | Hardware |
|---|---|
| RXA | LilyGO LoRa32 |
| RXB | LilyGO T-Beam |
| RXC | LilyGO T-Beam |

Matching key:

    tx_id, node_id, seq

The comparison is packet-identity based. It asks whether a manifest-relative packet identity was observed by all receivers, exactly two receivers, or exactly one receiver.

### Common-window three-receiver summary

| Condition | Run | RXA valid | RXB valid | RXC valid | Union | All three | Exactly two | Exactly one |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| A close indoor bench | 040 | 1744 | 1765 | 1763 | 1773 | 1728 | 43 | 2 |
| A close indoor bench | 041 | 1606 | 1622 | 1617 | 1628 | 1589 | 39 | 0 |
| A close indoor bench | 042 | 1650 | 1673 | 1675 | 1680 | 1638 | 42 | 0 |
| B indoor residential NLOS | 043 | 1667 | 1647 | 1654 | 1680 | 1628 | 32 | 20 |
| B indoor residential NLOS | 044 | 1667 | 1624 | 1655 | 1670 | 1617 | 42 | 11 |
| B indoor residential NLOS | 045 | 1672 | 1636 | 1675 | 1682 | 1620 | 61 | 1 |
| C outdoor residential/treed | 046 | 1403 | 1047 | 1722 | 1726 | 977 | 492 | 257 |
| C outdoor residential/treed | 047 | 1373 | 1118 | 1629 | 1645 | 1038 | 399 | 208 |
| C outdoor residential/treed | 048 | 1310 | 997 | 1487 | 1502 | 907 | 478 | 117 |

### Receiver-specific-only packet identities

| Condition | Run | RXA-only | RXB-only | RXC-only |
|---|---|---:|---:|---:|
| A close indoor bench | 040 | 0 | 0 | 2 |
| A close indoor bench | 041 | 0 | 0 | 0 |
| A close indoor bench | 042 | 0 | 0 | 0 |
| B indoor residential NLOS | 043 | 18 | 0 | 2 |
| B indoor residential NLOS | 044 | 11 | 0 | 0 |
| B indoor residential NLOS | 045 | 0 | 0 | 1 |
| C outdoor residential/treed | 046 | 2 | 1 | 254 |
| C outdoor residential/treed | 047 | 5 | 6 | 197 |
| C outdoor residential/treed | 048 | 2 | 6 | 109 |

## Interpretation

The final three-receiver experiment shows increasing receiver-side divergence across the three physical conditions.

| Condition | Runs | Exactly-one range | Main receiver-specific pattern |
|---|---|---:|---|
| A close indoor bench | 040--042 | 0--2 | Almost no receiver-specific-only packet identities |
| B indoor residential NLOS | 043--045 | 1--20 | Small receiver-specific-only counts; TXH/N106 repeatedly has zero all-three identities |
| C outdoor residential/treed | 046--048 | 117--257 | Large exactly-one counts dominated by RXC-only identities; RXB records fewer packets |

The main result is not that a particular physical mechanism has been identified. The result is that observed identity agreement differs across the tested conditions. A separate manifest-relative composition comparison assesses how the observed evidence represents nominal reporting proportions.

## Reporting composition: nominal plan versus observed union

The 64-slot schedules prescribe 240 SEND and 528 SKIP opportunities across twelve transmitters per full period. Let `m_j` denote the nominal SEND count and `n_j(V)` the distinct observed identities from source `j` in evidence view `V` (one receiver or the observed union). The nominal proportion is `p_j = m_j / 240`; the observed proportion is `f_j(V) = n_j(V) / sum_i n_i(V)`. Total variation (TV) is half the sum of absolute differences between source proportions.

The original common recorded-time window (W0) yields the following mean nominal TV distances across three runs per condition:

| Condition | RXA | RXB | RXC | Union |
|---|---:|---:|---:|---:|
| A | 0.0224 | 0.0152 | 0.0144 | 0.0142 |
| B | 0.0143 | 0.0305 | 0.0191 | 0.0139 |
| C | 0.1534 | 0.2578 | 0.0555 | 0.0543 |

The outdoor reference comparisons distinguish representation of available collective evidence from representation of the nominal plan:

| Run | RXC–Union TV | Union–Plan TV | RXC–Plan TV |
|---|---:|---:|---:|
| 046 | 0.00109 | 0.01812 | 0.01812 |
| 047 | 0.00486 | 0.03992 | 0.04322 |
| 048 | 0.00444 | 0.10470 | 0.10527 |

In Run 048, RXC observes 1,487 of 1,502 collectively observed identities. TXB contributes 43 of 1,502 union identities (2.86%), versus 32 of 240 nominal SEND opportunities (13.33%). The union-to-plan TV remains 0.10470–0.11031 across all six observation-window variants. This is a nominal representation deficit, not measured packet loss or exact transmission coverage. The distances are separate, nonadditive comparisons. Full-period nominal proportions need not equal finite-window transmission proportions.

Across the 27 within-run receiver-pair comparisons, 25 associate more observed identities with lower nominal TV; only two small reversals occur. Counts and composition generally align in this experiment, but are not equivalent objectives.

### Equal reporting intent and annotation limits

All ten pairs of equal-rate transmitters have identical nominal SEND-slot selections. In all three indoor NLOS runs, RXB observes no TXH identities but 28, 20 and 20 TXL identities, despite both having four prescribed SEND slots per period. This is a matched-intent comparison, not a randomized hardware or propagation control.

Across nine outdoor receiver views, the mean absolute synthetic usefulness difference from the nominal global mean is 0.020626. The corresponding difference after nominal source-count conditioning is 0.001516, and after observed-union source conditioning is 0.000712. These distances are not additive. Much of the observed mean difference is associated with source composition; conventional observed-label stratification reproduces the principal union-conditioned annotation results. Five sources have constant usefulness and priority; freshness and policy are constant within each source. No operational equivalence threshold is established.

The engineering contribution is retaining the reporting reference throughout physical replay and analysis, not a new statistic or demonstrated superiority over conventional schedule-aware methods.

## Manifest-bound replay

In this repository, **manifest-bound** means that replay execution, receiver logs, parsed evidence, analysis outputs, summaries, validation, and interpretation boundaries are tied to an explicit replay manifest.

The current twelve-transmitter manifest is:

- `traces/run035_reporting_reporting_schedule_manifest.json`

The SD-facing schedule schema is:

    seq,region,event,priority,usefulness,stale_after,policy,send

where `send=1` means transmit and `send=0` means remain silent for that schedule slot.

The current replay path is:

1. generate analysis-facing SEND/SKIP schedule CSVs;
2. generate all-slot SD schedule CSVs;
3. copy `/schedule.csv` to each transmitter microSD card;
4. transmitter firmware loads schedule rows at startup;
5. `SEND` rows transmit LoRa packets;
6. `SKIP` rows remain silent;
7. receiver logs are captured;
8. receiver logs are parsed;
9. manifest-bound analysis compares scheduled and observed receiver-side proportions;
10. bundle validation checks manifest, schedules, parsed logs, summaries, and interpretation-boundary metadata.

SEND-only compact CSVs are not SD replay schedules because they omit skipped slots.

## Key artifacts

Final three-receiver synthesis:

- `docs/development/run040_048_three_receiver_final_condition_synthesis.md`

Condition summaries:

- `docs/development/run043_045_three_receiver_indoor_nlos_summary.md`
- `docs/development/run046_048_three_receiver_outdoor_summary.md`

Representative earlier synthesis:

- `docs/development/run036_038_dual_receiver_synthesis.md`

Current manifest:

- `traces/run035_reporting_reporting_schedule_manifest.json`

Final-condition raw receiver logs:

- `logs/rx_run_040_close_repeat1_rxa_lora32.csv`
- `logs/rx_run_040_close_repeat1_rxb_tbeam.csv`
- `logs/rx_run_040_close_repeat1_rxc_tbeam.csv`
- `logs/rx_run_041_close_repeat2_rxa_lora32.csv`
- `logs/rx_run_041_close_repeat2_rxb_tbeam.csv`
- `logs/rx_run_041_close_repeat2_rxc_tbeam.csv`
- `logs/rx_run_042_close_repeat3_rxa_lora32.csv`
- `logs/rx_run_042_close_repeat3_rxb_tbeam.csv`
- `logs/rx_run_042_close_repeat3_rxc_tbeam.csv`
- `logs/rx_run_043_indoor_nlos_repeat1_rxa_lora32.csv`
- `logs/rx_run_043_indoor_nlos_repeat1_rxb_tbeam.csv`
- `logs/rx_run_043_indoor_nlos_repeat1_rxc_tbeam.csv`
- `logs/rx_run_044_indoor_nlos_repeat2_rxa_lora32.csv`
- `logs/rx_run_044_indoor_nlos_repeat2_rxb_tbeam.csv`
- `logs/rx_run_044_indoor_nlos_repeat2_rxc_tbeam.csv`
- `logs/rx_run_045_indoor_nlos_repeat3_rxa_lora32.csv`
- `logs/rx_run_045_indoor_nlos_repeat3_rxb_tbeam.csv`
- `logs/rx_run_045_indoor_nlos_repeat3_rxc_tbeam.csv`
- `logs/rx_run_046_outdoor_repeat1_rxa_lora32.csv`
- `logs/rx_run_046_outdoor_repeat1_rxb_tbeam.csv`
- `logs/rx_run_046_outdoor_repeat1_rxc_tbeam.csv`
- `logs/rx_run_047_outdoor_repeat2_rxa_lora32.csv`
- `logs/rx_run_047_outdoor_repeat2_rxb_tbeam.csv`
- `logs/rx_run_047_outdoor_repeat2_rxc_tbeam.csv`
- `logs/rx_run_048_outdoor_repeat3_rxa_lora32.csv`
- `logs/rx_run_048_outdoor_repeat3_rxb_tbeam.csv`
- `logs/rx_run_048_outdoor_repeat3_rxc_tbeam.csv`

## Reproducing the manuscript analysis

Use a fresh clone and the dedicated [analysis environment](environment-manuscript.yml). It is separate from the historical hardware/development environment; the historical `requirements.txt` is not needed for this workflow. No serial devices, wildfire simulator, firmware compilation or live controller are required.

```bash
git clone https://github.com/richardjpurcell/lora-belief-reporting-poc.git
cd lora-belief-reporting-poc
conda env create -f environment-manuscript.yml
conda activate lora-manuscript
python --version
python -c 'import pandas; print(pandas.__version__)'
python scripts/reproduce_manuscript_analysis.py --out-dir scratch/manuscript-reproduction
```

Use a new output directory for every execution; the helper refuses to overwrite an existing directory. The [reproduction helper](scripts/reproduce_manuscript_analysis.py) runs the 32 research unit tests, reprocesses the raw logs, executes D01–D04 in dependency order, verifies the 50 original input SHA-256 hashes against committed D01 provenance, and compares all 24 generated CSVs (two audit and 22 D01–D04) with the corresponding committed CSVs. Headers, row ordering, identifiers, integer counts and text must match; floating-point values (including values in JSON distributions) may differ only within absolute/relative tolerance `1e-12`. Differences within that tolerance are counted and reported. New provenance JSON files record the actual execution environment, script hashes and current commit; historical provenance JSON is not expected to be byte-identical to a new execution. D05 is a qualitative decision ledger, not another executable experiment.

The helper runs these stages without changing the archived outputs:

| Stage | Script | Evidence / interpretation |
|---|---|---|
| Raw-log audit | [`step05_verify_receiver_evidence.py`](scripts/step05_verify_receiver_evidence.py) | [Methodological audit](docs/manuscript/ccece2027/step05_methodological_audit.md) |
| D01 | [`step08_d01_window_sensitivity.py`](scripts/step08_d01_window_sensitivity.py) | [Window sensitivity](docs/manuscript/ccece2027/d01_results.md) |
| D02 | [`step08_d02_reporting_composition.py`](scripts/step08_d02_reporting_composition.py) | [Composition preservation](docs/manuscript/ccece2027/d02_results.md) |
| D03 | [`step08_d03_equal_rate_controls.py`](scripts/step08_d03_equal_rate_controls.py) | [Equal-rate comparisons](docs/manuscript/ccece2027/d03_results.md) |
| D04 | [`step08_d04_annotation_preservation.py`](scripts/step08_d04_annotation_preservation.py) | [Annotation residuals](docs/manuscript/ccece2027/d04_results.md) |
| D05 | Not executable | [Final claim ledger](docs/manuscript/ccece2027/d05_claim_ledger.md) and [provenance](docs/manuscript/ccece2027/d05_provenance.json) |

The [retrospective protocol](docs/manuscript/ccece2027/step07_08_claim_discrimination_protocol.md) is retained unchanged. Its delayed commit does not constitute prospective preregistration. The ledgers retain historical execution-status statements; the corresponding local reproduction commits are included in `5776007`. The original D04 execution is preserved in `6ce2d6a`; `06154b5` changes only trailing whitespace in that script. Fresh provenance therefore records the current script hash rather than replacing the historical one.

Canonical artifacts: [raw-log audit outputs](outputs/step05_audit/) and [D01–D04 outputs](outputs/step08_claim_discrimination/). D01–D04 were locally executed in Python 3.11.15; the reference executions used Python 3.13.5 (pandas 2.2.3 for parser-based stages). The separate Conda specification is intended for archived-log analysis, not a frozen, platform-specific lockfile.

## Reproducing individual receiver bundles (original workflow)

The preferred tools for N-transmitter manifest analysis are:

- `scripts/analyze_scheduled_replay_manifest_multi.py`
- `scripts/validate_manifest_replay_bundle_multi.py`

Example for one receiver-side bundle:

    python scripts/analyze_scheduled_replay_manifest_multi.py \
      --manifest traces/run035_reporting_reporting_schedule_manifest.json \
      --parsed logs/parsed_run_048_outdoor_repeat3_rxc_tbeam.csv \
      --out-json outputs/run048_outdoor_repeat3_rxc_manifest_replay_summary.json \
      --out-csv outputs/run048_outdoor_repeat3_rxc_manifest_replay_summary.csv

    python scripts/validate_manifest_replay_bundle_multi.py \
      --manifest traces/run035_reporting_reporting_schedule_manifest.json \
      --summary-json outputs/run048_outdoor_repeat3_rxc_manifest_replay_summary.json \
      --summary-csv outputs/run048_outdoor_repeat3_rxc_manifest_replay_summary.csv \
      --parsed logs/parsed_run_048_outdoor_repeat3_rxc_tbeam.csv \
      --out-json outputs/run048_outdoor_repeat3_rxc_manifest_replay_validation.json

Example three-receiver comparison outputs:

- `outputs/run048_outdoor_repeat3_three_receiver_comparison_summary.csv`
- `outputs/run048_outdoor_repeat3_three_receiver_comparison_summary.json`
- `outputs/run048_outdoor_repeat3_three_receiver_common_window_comparison_summary.csv`
- `outputs/run048_outdoor_repeat3_three_receiver_common_window_comparison_summary.json`

## Repository structure

| Path | Purpose |
|---|---|
| `docs/development/` | Development notes, run documentation, design notes, and milestone history |
| `docs/manuscript/ccece2027/` | Supplementary audit, protocol, results ledgers and contribution decision |
| `tests/` | D01–D04 analysis unit tests |
| `firmware/` | Arduino sketches for RX and TX boards |
| `logs/` | Raw and parsed receiver logs |
| `outputs/` | Analysis summaries and validation outputs |
| `scripts/` | Python logging, parsing, schedule, analysis, and validation scripts |
| `traces/` | Demand traces, reporting schedules, SD schedules, and manifests |
| `figures/` | Figures for notes, README images, and papers |
| `notes/` | Scratch notes and early pitch material |

## Scope boundaries

The project supports bounded receiver-side replay analysis.

The analysis may report:

- valid and malformed receiver rows;
- receiver-side packet counts;
- observed sequence gaps;
- RSSI and SNR summaries;
- receiver inter-arrival timing;
- synthetic delivered usefulness and priority summaries;
- receiver-side packet proportions relative to scheduled SEND ratios;
- packet-identity overlap across receivers.

The analysis does not infer:

- exact physical transmitted-packet counts;
- confirmed RF collisions or absence of RF collisions;
- synchronized packet latency;
- LoRaWAN behavior;
- airtime or energy optimization;
- live-controller behavior;
- operational wildfire or deployment behaviour;
- physical cause of receiver-specific packet identities.

The exact finite-window expected SEND sets, deployed firmware binary hashes, effective spreading factor, bandwidth, coding rate and library version are not established by the archived records. Receiver calibration is unavailable. Of 12,742 all-three identities, 11,164 share identical millisecond host timestamps; the provenance of this equality and independence of timestamp assignment remain unresolved. The common windows are recorded-time comparisons, not synchronized RF captures.

The audit of 28 logs finds one policy mismatch (Run 046 RXB, TXI/N121, sequence 17: `e` rather than planned `U`) among 43,738 structurally valid records and five malformed records. The original validator accepted the discrepant row. Retaining versus excluding it leaves the main findings unchanged. Bundle validation is not exhaustive metadata verification.

Missing sequence numbers should not be overinterpreted as collisions. A missing sequence means that a packet was not received or not logged within the observed sequence range. Possible causes include LoRa loss, packet overlap, receiver timing, power or USB issues, or logger-side effects.

The usefulness and priority fields are synthetic metadata. They are not generated by a live belief-maintenance controller.

The setup uses point-to-point LoRa at 915 MHz. It is not a LoRaWAN system.

`recv_ms` and `tx_ms` are measured on different boards and should not be interpreted as synchronized packet-latency measurements.

## Milestone history

The former long README milestone history has been moved to:

- `docs/development/project_milestone_history.md`

That file preserves the chronological development record from early heartbeat tests through the multi-transmitter SD replay milestones.
