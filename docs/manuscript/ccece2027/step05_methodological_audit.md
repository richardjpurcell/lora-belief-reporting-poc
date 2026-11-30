# Step 05 — Methodological audit (2026-11-30)

## Baseline

- Repository archive: `lora-belief-reporting-poc-step05.zip`
- Archive SHA-256: `5c5e450ed23b89398dd61ce41e61456d278e1387434a02783aafe56c25ec8f35`
- User-reported HEAD: `67c7c2ff1f91943783c72a3a5d5aea9b6b9e27c1`, tag `v5.35-readme-final-three-receiver-update`, clean working tree.
- User environment: `dcoss-lora-poc`, Python 3.11.15. Archive environment.yml specifies Python 3.11; exact active package export not supplied. Audit executed in Python 3.13.5 / pandas 2.2.3, not the user's original environment.

## MQ01 — reporting-plan provenance

`docs/development/run029_longer_sd_schedule_prep.md` and `traces/run029_longer_adapter_input.csv` establish the synthetic 64-row input (alternating high/low usefulness). Run 029 uses `scripts/make_reporting_schedule.py` with 0.50 threshold. The Run 035 preparation uses Run 034 fixed-all schedule derived through Runs 031–034 from Run 029; `scripts/prepare_run035_twelve_tx_schedules.py` ranks usefulness descending, breaks ties by sequence, selects prescribed SEND counts and writes remaining rows as SKIP. The 12 SD schedules contain 64 rows each, 240 SEND and 528 SKIP per complete period. No wildfire simulation or physical-layer simulator is required for this particular experiment; the final design excludes AWSRT input and a live controller. The synthetic usefulness annotations are not validated application utility.

## MQ02 — receiver non-observation

Inspected all three final receiver sketches, `scripts/receiver_logger.py`, `scripts/parse_receiver_log.py`, and `docs/development/run039_three_receiver_final_experiment_design.md`. No deliberate software packet-loss injection found in these paths. Physical condition varies; missing observations are not independently verified physical packet losses. Parser accepts 15-field records with convertible numeric fields and RX role; malformed lines are rejected. No complete independent transmitter-side event log for the reported runs was established.

## Configuration and identity

- All 12 checked-in TX sketches: 915 MHz, nominal 1000 ms slot interval, TX power setting 10 dBm, CRC enabled; actual RF defaults/library version and deployed binary hashes not established. RXA LoRa32, RXB/RXC T-Beam; not calibrated equivalent devices.
- Phase-plan script uses 10,000 ms slots, not the firmware's 1000 ms. TXK/TXL planned offsets 14950/12950 ms, actual documented alternate firmware offsets 133/271 ms. Final design explicitly fixes the alternate configuration. Do not claim original phase-plan validation or collision-free scheduling.
- `schedule_index` advances on every slot, `packet_seq` on SEND execution only. Schedule rows repeat modulo loaded schedule length; packet sequence starts at zero. Map a packet sequence to the SEND-only ordered list modulo its length, conditional on continuous firmware execution without resets or schedule changes. The identity tuple is run-local, not a global unique ID. Firmware increments after `endPacket`, without independently proving RF delivery.

## Reproduction

`step05_verify_receiver_evidence.py` uses repository parser function on the raw CSV records; independently builds per-receiver distinct identity sets and the inclusive common window from first/last valid logged host timestamps, checks archived parsed key/time/tx_ms fields, and compares archived agreement counts and per-TX results. It also checks six metadata fields against the repeating SEND schedule (numeric tolerance 0.00500001 for firmware decimal formatting). Run it from any location with `--repo` and `--out-dir`. Tested in audit environment; no changes to source archive.

- 28 logs: Run 035 plus 27 logs from Runs 040–048. 43,738 syntactically valid rows, 5 parser rejects, 1 metadata mismatch. Run 035: 1,635 valid rows, 0 rejects, 0 metadata mismatches.
- All nine common-window sets/counts, per-transmitter agreement summaries and stored time bounds reproduced. Outputs: `step05_run_checks.csv`, `step05_per_transmitter.csv`.
- Existing `validate_manifest_replay_bundle_multi.validate()` rerun on all 28 archived summary/parsed bundles: 321/321 per bundle. These checks establish manifest/schedule and summary consistency, not packet-by-packet payload verification or independent transmission truth.
- TXH (four SEND slots/period): Runs 043–045 union 28, 28, 29; all-three 0, 0, 0; exactly-two 9,17,28; exactly-one 19,11,1. Aggregate All-Three shares 96.90%, 96.83%, 96.31%. Sparse-role agreement can be hidden by global agreement; TXH also has imperfect agreement in close condition. Not evidence of a causal effect of sparsity.
- TXK/TXA nominal 0.5. Common-window ratios for RXA/RXB/RXC: Run 046 .4386/.1122/.4355; 047 .4221/.2870/.4215; 048 .4178/.3608/.4301. Ratios are observed distinct-count ratios versus nominal full-period target, not reception probabilities; boundary effects and TXA reception matter.

## Anomalies and boundaries

- Run 046 RXB TXI/N121 seq 17, tx_ms 77483: observed policy `e`, expected `U` (schedule slot 6); RXC has the matching identity and `U`; RXA lacks it. The existing parser accepted the record and bundle validation passed. Retain identity for identity-only reproduction, flag metadata mismatch; if excluding RXB observation, its count decreases by 1 (1047→1046), union and All-Three remain 1726 and 977, Exactly-Two 492→491, Exactly-One 257→258. Document both definitions; do not silently edit original data. For metadata-class analyses use manifest label via verified mapping, or explicit exclusion/sensitivity policy as appropriate.
- Host wall time: 11,164/12,742 all-three identities have exactly equal millisecond wall timestamps across all three receiver records. All 12,742 agree in transmitter timestamp. Separate logger sessions and shared host timing are documented; exact equality is not proof of hardware clock synchronization. Confirm capture/timestamp provenance with experimenter before treating host times as independent timing evidence. Identity results use run-local keys; time window is recorded host time only. Outdoor logs recovered after capture per notes. No causal attribution of reception differences.
- Existing validator does not validate each record against exact scheduled metadata. The new audit is a separate supplementary check, not a retrofit of the original 321 checks.

## Decisions / next step

MQ01 and MQ02 technically answered for documented setup; original detailed coauthor comment still missing. Revise manuscript Sections III–VII to distinguish schedule and packet identities, state synthetic provenance and actual configuration, and qualify validation. Keep quantitative identity results as originally defined, report the one metadata discrepancy transparently. Do not infer full expected SEND set in common window until start phase, reset behavior, and window provenance are established. Further novelty work should prespecify comparisons including count-only, per-transmitter and manifest-relative baselines, not merely demonstrate differences already revealed by conventional per-source analysis. No manuscript or repository changes made in this audit.
