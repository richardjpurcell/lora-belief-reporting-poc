#!/usr/bin/env python3
"""Reproduce manuscript CSVs in a new directory and compare archived results."""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
AUDIT = ('step05_per_transmitter.csv', 'step05_run_checks.csv')
ANALYSIS = (
    'd01_condition_summary.csv', 'd01_gate.csv', 'd01_input_inventory.csv',
    'd01_per_transmitter.csv', 'd01_sequence_bounds.csv', 'd01_window_sensitivity.csv',
    'd02_condition_summary.csv', 'd02_receiver_pairs.csv',
    'd02_reporting_composition.csv', 'd02_role_composition.csv', 'd02_source_details.csv',
    'd03_condition_summary.csv', 'd03_equal_rate_controls.csv',
    'd03_group_pooling.csv', 'd03_schedule_pairs.csv',
    'd04_annotation_residuals.csv', 'd04_condition_summary.csv', 'd04_input_audit.csv',
    'd04_label_conflicts.csv', 'd04_mapping_discrepancies.csv',
    'd04_schedule_variability.csv', 'd04_source_annotation_residuals.csv',
)
FLOAT = re.compile(r'[+-]?(?:\d+\.\d*|\.\d+)(?:[eE][+-]?\d+)?|[+-]?\d+[eE][+-]?\d+')
TOL = 1e-12


def json_equal(a, b):
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(json_equal(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(json_equal(x, y) for x, y in zip(a, b))
    if type(a) is float and type(b) is float:
        return math.isclose(a, b, abs_tol=TOL, rel_tol=TOL)
    return type(a) is type(b) and a == b


def cell_equal(a: str, b: str) -> bool:
    if a == b:
        return True
    if FLOAT.fullmatch(a) and FLOAT.fullmatch(b):
        return math.isclose(float(a), float(b), abs_tol=TOL, rel_tol=TOL)
    if a.startswith('{') and b.startswith('{'):
        return json_equal(json.loads(a), json.loads(b))
    return False


def compare_csv(expected: Path, actual: Path) -> tuple[int, int]:
    with expected.open(newline='', encoding='utf-8') as f:
        left = list(csv.reader(f))
    with actual.open(newline='', encoding='utf-8') as f:
        right = list(csv.reader(f))
    if not left or not right or left[0] != right[0] or len(left) != len(right):
        raise ValueError(f'{expected.name}: header or row count mismatch')
    tolerated = 0
    for i, (a, b) in enumerate(zip(left[1:], right[1:]), start=2):
        if len(a) != len(left[0]) or len(b) != len(left[0]):
            raise ValueError(f'{expected.name}:{i}: field count mismatch')
        for j, (x, y) in enumerate(zip(a, b)):
            if x != y:
                if not cell_equal(x, y):
                    raise ValueError(f'{expected.name}:{i}:{left[0][j]}: {x!r} != {y!r}')
                tolerated += 1
    return len(left) - 1, tolerated


def execute(repo: Path, out: Path):
    # Refuse to overwrite even an empty existing directory. Canonical outputs
    # remain inputs to the comparison, not destinations for new analysis.
    out.mkdir(parents=True, exist_ok=False)
    audit_out = out / 'step05_audit'
    analysis_out = out / 'step08_claim_discrimination'
    audit_ref = repo / 'outputs/step05_audit'
    analysis_ref = repo / 'outputs/step08_claim_discrimination'
    for base, names in ((audit_ref, AUDIT), (analysis_ref, ANALYSIS)):
        for name in names:
            if not (base / name).is_file():
                raise FileNotFoundError(base / name)
    def run(*args):
        subprocess.run([sys.executable, *map(str, args)], cwd=repo, check=True)
    run('-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_step08_d0[1-4]*.py', '-v')
    run('scripts/step05_verify_receiver_evidence.py', '--repo', repo, '--out-dir', audit_out)
    run('scripts/step08_d01_window_sensitivity.py', '--repo', repo, '--out-dir', analysis_out)
    run('scripts/step08_d02_reporting_composition.py', '--repo', repo, '--d01-dir', analysis_out, '--out-dir', analysis_out)
    for script in ('step08_d03_equal_rate_controls.py', 'step08_d04_annotation_preservation.py'):
        run(f'scripts/{script}', '--repo', repo, '--input-dir', analysis_out, '--out-dir', analysis_out)
    # D01 records the exact original files used in the analysis. Compare the
    # freshly calculated inventory to the committed one, not just to itself.
    old = json.loads((analysis_ref / 'd01_provenance.json').read_text())
    new = json.loads((analysis_out / 'd01_provenance.json').read_text())
    if len(old['inputs_sha256']) != 50 or old['inputs_sha256'] != new['inputs_sha256']:
        raise ValueError('D01 original input hash inventory mismatch')
    print('Original input SHA-256 inventory: 50 matches')
    total = 0
    tolerated = 0
    for ref, actual, names in ((audit_ref, audit_out, AUDIT), (analysis_ref, analysis_out, ANALYSIS)):
        for name in names:
            rows, n = compare_csv(ref / name, actual / name)
            total += rows
            tolerated += n
            print(f'PASS {name}: {rows} rows; {n} numerically equivalent nonidentical cells')
    print(f'PASS: {len(AUDIT) + len(ANALYSIS)} CSVs; {total} data rows; {tolerated} numerically equivalent nonidentical cells')
    print(f'New provenance JSON files retained in {analysis_out}')
    print('Historical D05 ledger is interpretive documentation, not an executable analysis.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out-dir', type=Path, required=True, help='New directory (must not already exist)')
    args = parser.parse_args()
    execute(REPO, args.out_dir.resolve())


if __name__ == '__main__':
    main()
