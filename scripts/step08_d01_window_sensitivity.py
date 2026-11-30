#!/usr/bin/env python3
"""D01: recorded-window sensitivity of manifest-bound LoRa identity evidence.

No reconstruction of unseen transmissions, RF loss, or synchronized clocks.
Run from the repository root; original inputs are read-only.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import statistics
import subprocess
import sys
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

RX = ('RXA', 'RXB', 'RXC')
RX_ARCHIVE = ('RXA_LORA32', 'RXB_TBEAM', 'RXC_TBEAM')
TX = tuple('TX' + c for c in 'ABCDEFGHIJKL')
RUNS = tuple(range(40, 49))
TRIMS = {'W0': 0, 'W1': 5, 'W2': 30, 'W3': 64}
SOURCE_COMMIT = '67c7c2ff1f91943783c72a3a5d5aea9b6b9e27c1'
PROTOCOL_SHA256 = '1e883f57d8e3ecda0a0fca68e84f34f5b294c33f60fb4215559ad354c50dd2ec'
TABLE_II = {
    40: (1744,1765,1763,1773,1728,43,2),
    41: (1606,1622,1617,1628,1589,39,0),
    42: (1650,1673,1675,1680,1638,42,0),
    43: (1667,1647,1654,1680,1628,32,20),
    44: (1667,1624,1655,1670,1617,42,11),
    45: (1672,1636,1675,1682,1620,61,1),
    46: (1403,1047,1722,1726,977,492,257),
    47: (1373,1118,1629,1645,1038,399,208),
    48: (1310,997,1487,1502,907,478,117),
}
TABLE_III = {'A': (97.52,.07,2.44,.05,.04,.07,.67,.16),
             'B': (96.68,.32,2.68,.87,.64,.57,1.09,.41),
             'C': (60.03,3.26,28.19,3.79,11.77,3.63,20.84,3.03)}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def condition(run):
    return 'ABC'[(run-40)//3]


def divide(a, b):
    return a/b if b else None


def key(row):
    return row['tx_id'], row['node_id'], row['seq']


def identity_sets(logs):
    return tuple({key(row) for row in rows} for rows in logs)


def common_window(logs):
    require(all(logs), 'Empty valid receiver log')
    return max(min(r['time'] for r in a) for a in logs), min(max(r['time'] for r in a) for a in logs)


def clip(logs, start, stop):
    return tuple([r for r in a if start <= r['time'] <= stop] for a in logs)


def envelope(sets):
    union = set.union(*sets)
    result = {}
    for tx, node, q in union:
        pair = tx, node
        lo, hi = result.get(pair, (q,q))
        result[pair] = min(lo,q), max(hi,q)
    return result


def sequence_clip(logs, bounds):
    return tuple([r for r in a if key(r)[:2] in bounds and
                  bounds[key(r)[:2]][0] <= r['seq'] <= bounds[key(r)[:2]][1]] for a in logs)


def summarize(sets):
    a,b,c = sets
    u = a|b|c
    hist = Counter(Counter(k for s in sets for k in s).values())
    counts = list(map(len,sets)); n3,n2,n1 = (hist[i] for i in (3,2,1))
    require(len(u)==n3+n2+n1 and sum(counts)==3*n3+2*n2+n1, 'Identity accounting failure')
    d = dict(zip(('rxa','rxb','rxc','union','all_three','exactly_two','exactly_one'),
                 (*counts,len(u),n3,n2,n1)))
    d.update(all_three_pct=divide(100*n3,len(u)), exactly_two_pct=divide(100*n2,len(u)),
             exactly_one_pct=divide(100*n1,len(u)), count_cv_pct=divide(100*statistics.stdev(counts),statistics.mean(counts)))
    d.update(ab_intersection=len(a&b), ac_intersection=len(a&c), bc_intersection=len(b&c),
             ab_only=len((a&b)-c), ac_only=len((a&c)-b), bc_only=len((b&c)-a),
             a_only=len(a-b-c), b_only=len(b-a-c), c_only=len(c-a-b))
    for label,x,y in [('ab',a,b),('ac',a,c),('bc',b,c)]:
        d[label+'_jaccard']=divide(len(x&y),len(x|y))
    return d


def exclude_metadata(logs):
    # Exclude only the known inconsistent observation, not the identity at RXC.
    return (logs[0], [r for r in logs[1] if not (key(r)==('TXI','N121',17) and r['policy']=='e')], logs[2])


def csv_write(path, rows):
    require(bool(rows), f'No output rows for {path.name}')
    with path.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader(); w.writerows(rows)


def run_analysis(repo, out):
    repo, out = repo.resolve(), out.resolve()
    inputs = {}
    def track(p):
        inputs[p.relative_to(repo).as_posix()] = sha(p)
        return p
    parser_path = track(repo/'scripts/parse_receiver_log.py')
    spec = importlib.util.spec_from_file_location('existing_receiver_parser', parser_path)
    parser = importlib.util.module_from_spec(spec)
    old_bytecode = sys.dont_write_bytecode
    try:
        sys.dont_write_bytecode = True
        spec.loader.exec_module(parser)
    finally:
        sys.dont_write_bytecode = old_bytecode
    manifest = json.loads(track(repo/'traces/run035_reporting_reporting_schedule_manifest.json').read_text())
    nodes={}; send={}
    for tx in manifest['transmitters']:
        t=tx['tx_id']; nodes[t]=tx['node_id']
        with track(repo/tx['sd_csv']).open(newline='') as f:
            rows=list(csv.DictReader(f))
        send[t]=sum(r['send']=='1' for r in rows)
        require(len(rows)==64 and send[t]==tx['expected_send_rows'], f'Invalid schedule: {t}')
    require(set(nodes)==set(TX) and sum(send.values())==240, 'Manifest differs from protocol')
    runrows=[]; perrows=[]; boundrows=[]; inventory=[]
    for run in RUNS:
        logs=[]
        for rx in RX:
            files=list(repo.glob(f'logs/rx_run_{run:03d}_*_{rx.lower()}_*.csv'))
            require(len(files)==1,f'Expected one raw log: {run} {rx}')
            path=track(files[0]); good=[]; rejected=0
            with path.open(newline='',encoding='utf-8') as f:
                for raw in csv.DictReader(f):
                    r=parser.parse_raw_line(raw['raw_line'])
                    if not r['parse_ok']:
                        rejected+=1; continue
                    require(nodes.get(r['tx_id'])==r['node_id'] and r['seq']>=0, f'Unexpected identity {path.name}: {key(r)}')
                    r['time']=datetime.fromisoformat(raw['wall_time_utc'])
                    require(r['time'].tzinfo is not None,f'Naive timestamp: {path.name}')
                    good.append(r)
            require(bool(good),f'Empty log: {path.name}')
            logs.append(good)
            inventory.append(dict(run=f'{run:03d}',receiver=rx,file=path.relative_to(repo).as_posix(),valid_records=len(good),parser_rejects=rejected,first_valid=min(r['time'] for r in good).isoformat(),last_valid=max(r['time'] for r in good).isoformat(),duplicate_records=len(good)-len({key(r) for r in good})))
        logs=tuple(logs)
        start,stop=common_window(logs)
        require(start<=stop,f'No baseline common window: {run}')
        archived=list(repo.glob(f'outputs/run{run:03d}*common_window*json'))
        require(len(archived)==1,f'Missing/ambiguous archived summary: {run}')
        j=json.loads(track(archived[0]).read_text())
        require((start,stop)==tuple(datetime.fromisoformat(j[k]) for k in ('common_wall_time_start','common_wall_time_stop')),f'Baseline window mismatch {run}')
        base=identity_sets(clip(logs,start,stop)); bounds=envelope(base)
        for t in TX:
            lo,hi=bounds.get((t,nodes[t]),(None,None))
            boundrows.append(dict(run=f'{run:03d}',tx=t,node=nodes[t],w0_union_min_seq=lo,w0_union_max_seq=hi))
        variants=[]
        for w,seconds in TRIMS.items():
            s,e=start+timedelta(seconds=seconds),stop-timedelta(seconds=seconds)
            variants.append((w,s,e,seconds,'ok' if s<=e else 'empty_window'))
        variants.extend([('W4',None,None,None,'ok'),('SEQ',None,None,None,'ok')])
        modes=[('retained',logs)]
        if run==46:
            excluded=exclude_metadata(logs)
            require(len(logs[1])-len(excluded[1])==1,'Known metadata mismatch not found exactly once')
            modes.append(('excluded',excluded))
        for mode,source in modes:
            for w,s,e,seconds,status in variants:
                if w=='W4': selected=source
                elif w=='SEQ': selected=sequence_clip(source,bounds)
                elif status=='ok': selected=clip(source,s,e)
                else: selected=([],[],[])
                sets=identity_sets(selected)
                agg=summarize(sets)
                if not agg['union'] and status=='ok': status='no_observations'
                if w=='W0' and mode=='retained':
                    observed=tuple(agg[k] for k in ('rxa','rxb','rxc','union','all_three','exactly_two','exactly_one'))
                    expected=tuple(j['unique_packet_identities'][k] for k in RX_ARCHIVE)+tuple(j[k] for k in ('union_packet_identities','all_three_packet_identities','exactly_two_packet_identities','exactly_one_packet_identities'))
                    require(observed==expected==TABLE_II[run],f'W0 count mismatch {run}: {observed}')
                common=dict(run=f'{run:03d}',condition=condition(run),window=w,metadata=mode,status=status)
                per={}
                for t in TX:
                    ss=tuple({k for k in a if k[0]==t} for a in sets)
                    d=summarize(ss); per[t]=d
                    if w=='W0' and mode=='retained':
                        old=next(x for x in j['per_transmitter_summary'] if x['tx_id']==t)
                        require(tuple(d[k] for k in ('union','all_three','exactly_two','exactly_one'))==tuple(old[k] for k in ('union_packet_identities','all_three','exactly_two','exactly_one')),f'W0 source mismatch {run} {t}')
                    perrows.append(dict(**common,tx=t,node=nodes[t],send_slots=send[t],**d,
                                        rxa_union_fraction=divide(d['rxa'],d['union']),rxb_union_fraction=divide(d['rxb'],d['union']),rxc_union_fraction=divide(d['rxc'],d['union'])))
                require(sum(d['union'] for d in per.values())==agg['union'],'Per-source partition failure')
                row=dict(**common,trim_seconds_each_end=seconds,start=s.isoformat() if s else None,stop=e.isoformat() if e else None,
                         duration_seconds=(e-s).total_seconds() if s and e and s<=e else None,
                         rxa_records=len(selected[0]),rxb_records=len(selected[1]),rxc_records=len(selected[2]),**agg)
                for i, rx in enumerate(('rxa','rxb','rxc')):
                    row[f'{rx}_added_vs_w0'] = len(sets[i]-base[i])
                    row[f'{rx}_removed_vs_w0'] = len(base[i]-sets[i])
                row.update(txh_union=per['TXH']['union'],txh_all_three=per['TXH']['all_three'],txh_all_three_pct=per['TXH']['all_three_pct'])
                for r in ('rxa','rxb','rxc'):
                    row.update({f'txh_{r}':per['TXH'][r],f'txl_{r}':per['TXL'][r],f'txk_txa_{r}':divide(per['TXK'][r],per['TXA'][r])})
                runrows.append(row)
    summaries=[]
    for w in (*TRIMS,'W4','SEQ'):
        for c in 'ABC':
            subset=[r for r in runrows if r['window']==w and r['condition']==c and r['metadata']=='retained' and r['status']=='ok']
            d=dict(window=w,condition=c,n_runs=len(subset))
            for metric in ('all_three_pct','exactly_two_pct','exactly_one_pct','count_cv_pct'):
                vals=[r[metric] for r in subset if r[metric] is not None]
                d[metric+'_mean']=statistics.mean(vals) if vals else None
                d[metric+'_sd']=statistics.stdev(vals) if len(vals)>1 else None
            if w=='W0':
                require(tuple(round(v,2) for k,v in d.items() if k.endswith(('_mean','_sd')))==TABLE_III[c],f'Table III mismatch {c}')
            summaries.append(d)
    gate=[]
    for w in (*TRIMS,'W4','SEQ'):
        subset=[r for r in runrows if r['window']==w and r['metadata']=='retained']
        b=[r for r in subset if r['condition']=='B']; c=[r for r in subset if r['condition']=='C']; ab=[r for r in subset if r['condition']!='C']
        valid=all(r['status']=='ok' for r in subset)
        h=valid and all(r['txh_union']>0 and r['txh_rxb']==0 and r['txh_all_three']==0 for r in b)
        k=valid and all(all(r[f'txk_txa_{x}'] is not None for x in ('rxa','rxb','rxc')) and r['txk_txa_rxb']<min(r['txk_txa_rxa'],r['txk_txa_rxc']) for r in c)
        order=valid and max(r['all_three_pct'] for r in c)<min(r['all_three_pct'] for r in ab)
        gate.append(dict(window=w,primary_or_trim=w in TRIMS,all_runs_nonempty=valid,txh_rxb_absent_all_B=h,txk_ratio_rxb_lower_all_C=k,all_C_agreement_below_all_A_B=order, min_B_agreement_pct=min((r['all_three_pct'] for r in b if r['all_three_pct'] is not None),default=None)))
    out.mkdir(parents=True,exist_ok=True)
    for name,rows in [('d01_window_sensitivity.csv',runrows),('d01_per_transmitter.csv',perrows),('d01_condition_summary.csv',summaries),('d01_sequence_bounds.csv',boundrows),('d01_input_inventory.csv',inventory),('d01_gate.csv',gate)]:
        csv_write(out/name,rows)
    try:
        head=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],stderr=subprocess.DEVNULL,text=True).strip()
    except (OSError,subprocess.CalledProcessError): head=None
    protocol=repo/'docs/manuscript/ccece2027/step07_08_claim_discrimination_protocol.md'
    prov=dict(experimental_snapshot_reference=SOURCE_COMMIT,execution_git_head=head,python=sys.version.split()[0],parser_dependency_pandas=parser.pd.__version__,script_sha256=sha(Path(__file__)),protocol_expected_sha256=PROTOCOL_SHA256,protocol_local_sha256=sha(protocol) if protocol.exists() else None,inputs_sha256=dict(sorted(inputs.items())),windows={'W0':'inclusive intersection of valid host timestamp ranges','W1':'W0 trim 5s each end','W2':'W0 trim 30s each end','W3':'W0 trim 64s each end','W4':'full individual logs, unequal-window stress only','SEQ':'per-transmitter min/max sequence in W0 observed union; select matching sequence range from full logs; not synchronized'},metadata_exclusion='Run 046 RXB TXI/N121 seq 17 policy e; frozen window and sequence bounds',undefined='blank CSV cell; no denominator',table_ii_exact=True,table_iii_rounded_exact=True)
    (out/'d01_provenance.json').write_text(json.dumps(prov,indent=2)+'\n',encoding='utf-8')
    for g in gate: print(g)
    print(f'Wrote {len(runrows)} run-window rows and {len(perrows)} source-window rows; Tables II/III reproduced.')
    return gate


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,default=Path('.'))
    p.add_argument('--out-dir',type=Path,default=Path('outputs/step08_claim_discrimination'))
    a=p.parse_args(); run_analysis(a.repo,a.out_dir)

if __name__=='__main__': main()
