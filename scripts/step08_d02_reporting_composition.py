#!/usr/bin/env python3
"""D02: nominal reporting composition; uses validated D01 identity counts.
No inference of actual transmitted counts, loss, or exact SEND coverage.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import itertools
import json
import math
import statistics
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

TX = tuple('TX'+c for c in 'ABCDEFGHIJKL')
VIEWS = ('rxa','rxb','rxc','union')
WINDOWS = ('W0','W1','W2','W3','W4','SEQ')
GROUPS = (64,32,16,8,4)
MANIFEST = 'traces/run035_reporting_reporting_schedule_manifest.json'
PROTOCOL = 'docs/manuscript/ccece2027/step07_08_claim_discrimination_protocol.md'
PROTOCOL_HASH = '1e883f57d8e3ecda0a0fca68e84f34f5b294c33f60fb4215559ad354c50dd2ec'
D01_COMMIT = 'fd004eb'


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv(path):
    with path.open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def write_csv(path, rows):
    require(bool(rows), f'Empty output: {path}')
    with path.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader(); w.writerows(rows)


def ratio(a,b):
    return a/b if b else None


def shares(counts):
    require(all(x >= 0 for x in counts), 'Negative count')
    total = sum(counts)
    return [x/total for x in counts] if total else None


def tv(a,b):
    if a is None or b is None:
        return None
    require(len(a)==len(b), 'Composition dimension mismatch')
    return .5*sum(abs(x-y) for x,y in zip(a,b))


def pool(counts, rates):
    return [sum(n for n,m in zip(counts,rates) if m==g) for g in GROUPS]


def key(row):
    return tuple(row[k] for k in ('run','condition','window','metadata','status'))


def load_plan(repo):
    manifest=json.loads((repo/MANIFEST).read_text())
    nodes={}; rates={}
    for x in manifest['transmitters']:
        t=x['tx_id']; require(t not in rates, f'Duplicate transmitter {t}')
        rows=read_csv(repo/x['sd_csv'])
        require(len(rows)==64 and [int(r['seq']) for r in rows]==list(range(64)), f'Invalid schedule {t}')
        require(all(r['send'] in ('0','1') for r in rows), f'Invalid SEND flag {t}')
        m=sum(r['send']=='1' for r in rows)
        require(m==x['expected_send_rows'] and 64-m==x['expected_skip_rows'], f'Schedule mismatch {t}')
        nodes[t]=x['node_id']; rates[t]=m
    require(set(rates)==set(TX) and len(set(nodes.values()))==12, 'Invalid manifest identities')
    require([rates[t] for t in TX]==[64,32,16,8,32,16,8,4,16,8,32,4], 'Frozen manifest ladder mismatch')
    return nodes, rates


def compare_view(counts, union, rates):
    p=shares(rates); f=shares(counts); u=shares(union)
    pg=shares(pool(rates,rates)); fg=shares(pool(counts,rates)); ug=shares(pool(union,rates))
    d=tv(f,p); g=tv(fg,pg); du=tv(f,u); gu=tv(fg,ug)
    if d is not None:
        require(g<=d+1e-12, 'Pooling increased nominal TV')
    if du is not None:
        require(gu<=du+1e-12, 'Pooling increased union TV')
    return dict(count=sum(counts),source_tv_nominal=d,role_tv_nominal=g,
                source_tv_union=du,role_tv_union=gu,
                pooling_hidden_tv=d-g if d is not None else None,
                union_source_tv_nominal=tv(u,p),union_role_tv_nominal=tv(ug,pg))


def compare_pair(a,b):
    """Rank reversal is strict; count or distance ties are not reversals."""
    if a['source_tv_nominal'] is None or b['source_tv_nominal'] is None:
        return 'undefined'
    dc=a['count']-b['count']; dd=a['source_tv_nominal']-b['source_tv_nominal']
    if dc==0 or math.isclose(dd,0,abs_tol=1e-12): return 'tie'
    return 'more_count_more_distortion' if dc*dd>0 else 'more_count_less_distortion'


def run_analysis(repo, d01, out):
    nodes,rate_map=load_plan(repo); rates=[rate_map[t] for t in TX]
    protocol=repo/PROTOCOL
    require(protocol.is_file() and sha(protocol)==PROTOCOL_HASH, 'Copy original protocol into repository before D02; hash must match')
    prov=json.loads((d01/'d01_provenance.json').read_text())
    require(prov['table_ii_exact'] and prov['table_iii_rounded_exact'], 'D01 baseline not verified')
    require(prov['protocol_expected_sha256']==PROTOCOL_HASH, 'D01 protocol mismatch')
    for name,digest in prov['inputs_sha256'].items():
        require(sha(repo/name)==digest, f'D01 input hash changed: {name}')
    runrows=read_csv(d01/'d01_window_sensitivity.csv'); source=read_csv(d01/'d01_per_transmitter.csv')
    grouped=defaultdict(dict)
    for row in source:
        k=key(row); t=row['tx']
        require(t in nodes and row['node']==nodes[t] and int(row['send_slots'])==rate_map[t], f'D01 manifest mismatch {k} {t}')
        require(t not in grouped[k], f'Duplicate D01 source {k} {t}')
        grouped[k][t]=row
    expected={(f'{r:03d}', 'ABC'[(r-40)//3],w,m,'ok') for r in range(40,49) for w in WINDOWS for m in (('retained','excluded') if r==46 else ('retained',))}
    # D01 uses a specific exclusion label; determine from the recorded rows.
    modes={r['metadata'] for r in runrows if r['metadata']!='retained'}
    require(len(modes)==1, 'Missing or ambiguous metadata exclusion')
    excluded=next(iter(modes))
    expected={(r,c,w,excluded if m=='excluded' else m,s) for r,c,w,m,s in expected}
    require(len(runrows)==60 and len(source)==720 and {key(r) for r in runrows}==set(grouped)==expected, 'D01 inventory mismatch')
    metrics=[]; details=[]; roles=[]; pairs=[]
    p=shares(rates); pg=shares(pool(rates,rates))
    for row in runrows:
        k=key(row); base=dict(zip(('run','condition','window','metadata','status'),k)); src=grouped[k]
        require(set(src)==set(TX), f'Incomplete D01 source rows {k}')
        counts={v:[int(src[t][v]) for t in TX] for v in VIEWS}; u=counts['union']; us=shares(u)
        for v in VIEWS:
            require(sum(counts[v])==int(row[v]), f'D01 aggregate mismatch {k} {v}')
            require(all(0<=a<=b for a,b in zip(counts[v],u)), f'Invalid union subset {k} {v}')
        byview={}
        for v in VIEWS:
            n=counts[v]; f=shares(n); fg=shares(pool(n,rates)); ug=shares(pool(u,rates))
            record=dict(**base,view=v,**compare_view(n,u,rates)); metrics.append(record); byview[v]=record
            for i,t in enumerate(TX):
                target=rates[i]/rates[0]; observed=ratio(n[i],n[0])
                details.append(dict(**base,view=v,tx=t,node=nodes[t],send_slots=rates[i],count=n[i],union_count=u[i],nominal_share=p[i],observed_share=f[i] if f else None,share_delta_nominal=f[i]-p[i] if f else None,union_share=us[i] if us else None,share_delta_union=f[i]-us[i] if f and us else None,nominal_ratio_txa=target,observed_ratio_txa=observed,ratio_delta_nominal=observed-target if observed is not None else None,union_retention=ratio(n[i],u[i])))
            for i,g in enumerate(GROUPS):
                roles.append(dict(**base,view=v,send_slots_per_source=g,source_count=rates.count(g),count=pool(n,rates)[i],union_count=pool(u,rates)[i],nominal_share=pg[i],observed_share=fg[i] if fg else None,share_delta_nominal=fg[i]-pg[i] if fg else None,union_share=ug[i] if ug else None,share_delta_union=fg[i]-ug[i] if fg and ug else None))
        for a,b in itertools.combinations(VIEWS[:3],2):
            x,y=byview[a],byview[b]
            pairs.append(dict(**base,view_a=a,view_b=b,count_a=x['count'],count_b=y['count'],tv_a=x['source_tv_nominal'],tv_b=y['source_tv_nominal'],ordering=compare_pair(x,y)))
    summary=[]
    for w,c,v in itertools.product(WINDOWS,'ABC',VIEWS):
        subset=[r for r in metrics if r['window']==w and r['condition']==c and r['view']==v and r['metadata']=='retained']
        require(len(subset)==3,'Condition inventory mismatch')
        d=dict(window=w,condition=c,view=v,n_runs=len(subset))
        for metric in ('count','source_tv_nominal','role_tv_nominal','source_tv_union','role_tv_union','pooling_hidden_tv'):
            vals=[r[metric] for r in subset if r[metric] is not None]
            d[metric+'_mean']=statistics.mean(vals) if vals else None
            d[metric+'_sd']=statistics.stdev(vals) if len(vals)>1 else None
        summary.append(d)
    out.mkdir(parents=True,exist_ok=True)
    for name,rows in [('d02_reporting_composition.csv',metrics),('d02_source_details.csv',details),('d02_role_composition.csv',roles),('d02_receiver_pairs.csv',pairs),('d02_condition_summary.csv',summary)]:
        write_csv(out/name,rows)
    try: head=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],stderr=subprocess.DEVNULL,text=True).strip()
    except (OSError,subprocess.CalledProcessError): head=None
    inputs={name:sha(d01/name) for name in ('d01_per_transmitter.csv','d01_window_sensitivity.csv','d01_provenance.json')}
    (out/'d02_provenance.json').write_text(json.dumps(dict(d01_commit_reference=D01_COMMIT,execution_git_head=head,python=sys.version.split()[0],script_sha256=sha(Path(__file__)),protocol_sha256=sha(protocol),manifest_sha256=sha(repo/MANIFEST),d01_input_sha256=inputs,d01_original_input_hashes_verified=len(prov['inputs_sha256']),target='nominal full-period SEND proportions, not actual transmitted set',undefined='blank CSV cell',pair_rule='strict greater count and greater nominal source TV; ties excluded; descriptive, not independent trials'),indent=2)+'\n')
    print(f'Wrote {len(metrics)} view rows, {len(details)} source rows, {len(roles)} role rows, {len(pairs)} receiver pairs; {len(summary)} condition rows.')
    for w in WINDOWS:
        subset=[r for r in pairs if r['window']==w and r['metadata']=='retained']
        print(w, {s:sum(r['ordering']==s for r in subset) for s in ('more_count_more_distortion','more_count_less_distortion','tie','undefined')})
    return metrics,details,roles,pairs,summary


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,default=Path('.'))
    p.add_argument('--d01-dir',type=Path,default=Path('outputs/step08_claim_discrimination'))
    p.add_argument('--out-dir',type=Path,default=Path('outputs/step08_claim_discrimination'))
    a=p.parse_args(); run_analysis(a.repo,a.d01_dir,a.out_dir)

if __name__=='__main__': main()
