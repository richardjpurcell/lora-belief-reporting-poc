#!/usr/bin/env python3
"""D03: matched nominal reporting-rate strata, descriptive only."""
from __future__ import annotations
import argparse
import itertools
import json
import math
import statistics
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

from step08_d02_reporting_composition import (
    TX, VIEWS, WINDOWS, MANIFEST, PROTOCOL, PROTOCOL_HASH,
    require, sha, read_csv, write_csv, load_plan, key, ratio,
)

D02_COMMIT = '0bfc103'
STRATA = (32, 16, 8, 4)
BASE = ('run', 'condition', 'window', 'metadata', 'status')


def equal_rate_pairs(rates):
    return [(g,a,b) for g in STRATA for a,b in itertools.combinations(
        [t for t in TX if rates[t] == g], 2)]


def hidden_tv(deltas):
    """Contribution to source-to-group TV contraction, not a novel metric."""
    if any(d is None for d in deltas):
        return None
    return (sum(abs(d) for d in deltas) - abs(sum(deltas))) / 2


def fmtfloat(v):
    return float(v) if v != '' else None


def near(a,b):
    return (a is None and b is None) or (a is not None and b is not None and math.isclose(a,b,rel_tol=1e-12,abs_tol=1e-12))


def compare(a,b,view):
    na,nb=int(a[view]),int(b[view]); ua,ub=int(a['union']),int(b['union'])
    fa,fb=ratio(na,ua),ratio(nb,ub)
    aa,ab=ratio(int(a['all_three']),ua),ratio(int(b['all_three']),ub)
    return dict(count_a=na,count_b=nb,count_delta_a_minus_b=na-nb,
                absolute_count_gap=abs(na-nb),min_max_count_ratio=ratio(min(na,nb),max(na,nb)),
                union_a=ua,union_b=ub,retention_a=fa,retention_b=fb,
                retention_delta_a_minus_b=fa-fb if fa is not None and fb is not None else None,
                all_three_a=int(a['all_three']),all_three_b=int(b['all_three']),
                all_three_union_a=aa,all_three_union_b=ab)


def run_analysis(repo, inputs, out):
    nodes,rates=load_plan(repo)
    require(sha(repo/PROTOCOL)==PROTOCOL_HASH,'Protocol hash mismatch')
    p1=json.loads((inputs/'d01_provenance.json').read_text())
    p2=json.loads((inputs/'d02_provenance.json').read_text())
    require(p1['table_ii_exact'] and p1['table_iii_rounded_exact'],'D01 baseline mismatch')
    require(p2['protocol_sha256']==PROTOCOL_HASH and p2['manifest_sha256']==sha(repo/MANIFEST),'D02 reference mismatch')
    require(p1['protocol_expected_sha256']==PROTOCOL_HASH,'D01 protocol mismatch')
    require(p2['script_sha256']==sha(Path(sys.modules[load_plan.__module__].__file__)),'D02 module differs from generating script')
    for name,digest in p1['inputs_sha256'].items():
        require(sha(repo/name)==digest,f'Original input changed: {name}')
    for name,digest in p2['d01_input_sha256'].items():
        require(sha(inputs/name)==digest,f'D01 input changed since D02: {name}')
    src=read_csv(inputs/'d01_per_transmitter.csv'); details=read_csv(inputs/'d02_source_details.csv'); metrics=read_csv(inputs/'d02_reporting_composition.csv')
    s=defaultdict(dict); d=defaultdict(dict); m={}
    for row in src:
        k=key(row); t=row['tx']; require(t not in s[k] and t in nodes and row['node']==nodes[t] and int(row['send_slots'])==rates[t],'D01 source mismatch')
        require(int(row['union'])==sum(int(row[c]) for c in ('all_three','exactly_two','exactly_one')),'Invalid identity partition')
        s[k][t]=row
    for row in details:
        k=key(row)+(row['view'],); t=row['tx']; require(t not in d[k],'Duplicate D02 source'); d[k][t]=row
    for row in metrics:
        k=key(row)+(row['view'],); require(k not in m,'Duplicate D02 view'); m[k]=row
    modes={k[3] for k in s if k[3]!='retained'}; require(len(modes)==1,'Missing exclusion mode')
    expected={(f'{r:03d}','ABC'[(r-40)//3],w,mode,'ok') for r in range(40,49) for w in WINDOWS for mode in (('retained',*modes) if r==46 else ('retained',))}
    require(set(s)==expected and len(src)==720 and len(details)==2880 and len(metrics)==240,'Input inventory mismatch')
    require(set(d)==set(m)=={k+(v,) for k in s for v in VIEWS},'View inventory mismatch')
    pairs=[]; groups=[]
    for k,ss in sorted(s.items()):
        require(set(ss)==set(TX),'Incomplete D01 sources')
        for v in VIEWS:
            dd=d[k+(v,)]; mm=m[k+(v,)]; require(set(dd)==set(TX),'Incomplete D02 sources')
            total=sum(int(ss[t][v]) for t in TX); require(total==int(mm['count']),'Count mismatch')
            for t in TX:
                r=dd[t]; n=int(ss[t][v]); u=int(ss[t]['union']); require(0<=n<=u and n==int(r['count']) and u==int(r['union_count']) and int(r['send_slots'])==rates[t] and r['node']==nodes[t],'D01/D02 source mismatch')
                require(near(fmtfloat(r['share_delta_nominal']), n/total-rates[t]/240 if total else None),'D02 nominal delta mismatch')
                require(near(fmtfloat(r['union_retention']),ratio(n,u)),'D02 retention mismatch')
            base=dict(zip(BASE,k),view=v)
            for g,a,b in equal_rate_pairs(rates):
                da,db=fmtfloat(dd[a]['share_delta_nominal']),fmtfloat(dd[b]['share_delta_nominal'])
                pairs.append(dict(**base,send_slots=g,tx_a=a,tx_b=b,**compare(ss[a],ss[b],v),nominal_share_each=g/240,nominal_delta_a=da,nominal_delta_b=db))
            contraction=[]
            for g in STRATA:
                ts=[t for t in TX if rates[t]==g]; counts=[int(ss[t][v]) for t in ts]; deltas=[fmtfloat(dd[t]['share_delta_nominal']) for t in ts]
                h=hidden_tv(deltas); contraction.append(h)
                groups.append(dict(**base,send_slots=g,sources=';'.join(ts),group_count=sum(counts),min_count=min(counts),max_count=max(counts),count_range=max(counts)-min(counts),min_max_count_ratio=ratio(min(counts),max(counts)),zero_sources=sum(n==0 for n in counts),nominal_group_share=g*len(ts)/240,observed_group_share=ratio(sum(counts),total),group_delta=sum(deltas) if h is not None else None,hidden_nominal_tv=h))
            require(near(sum(contraction) if all(x is not None for x in contraction) else None,fmtfloat(mm['pooling_hidden_tv'])),'Group contraction does not reconcile with D02')
    summary=[]
    for w,c,v,g,a,b in ((w,c,v,g,a,b) for w in WINDOWS for c in 'ABC' for v in VIEWS for g,a,b in equal_rate_pairs(rates)):
        rows=[r for r in pairs if r['window']==w and r['condition']==c and r['view']==v and r['tx_a']==a and r['tx_b']==b and r['metadata']=='retained']; require(len(rows)==3,'Missing repeats')
        delta=[r['count_delta_a_minus_b'] for r in rows]
        summary.append(dict(window=w,condition=c,view=v,send_slots=g,tx_a=a,tx_b=b,n_runs=3,a_lower_runs=sum(x<0 for x in delta),a_higher_runs=sum(x>0 for x in delta),tie_runs=sum(x==0 for x in delta),mean_absolute_count_gap=statistics.mean(abs(x) for x in delta),min_max_ratio_mean=statistics.mean([r['min_max_count_ratio'] for r in rows if r['min_max_count_ratio'] is not None]) if any(r['min_max_count_ratio'] is not None for r in rows) else None))
    # Check whether equal-rate sources have identical nominal SEND slots, not physical equivalence.
    plan=json.loads((repo/MANIFEST).read_text()); slots={x['tx_id']:{int(r['seq']) for r in read_csv(repo/x['sd_csv']) if r['send']=='1'} for x in plan['transmitters']}
    schedule=[dict(send_slots=g,tx_a=a,tx_b=b,identical_send_slots=slots[a]==slots[b],shared_send_slots=len(slots[a]&slots[b])) for g,a,b in equal_rate_pairs(rates)]
    out.mkdir(parents=True,exist_ok=True)
    for name,rows in [('d03_equal_rate_controls.csv',pairs),('d03_group_pooling.csv',groups),('d03_condition_summary.csv',summary),('d03_schedule_pairs.csv',schedule)]: write_csv(out/name,rows)
    try: head=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],stderr=subprocess.DEVNULL,text=True).strip()
    except (OSError,subprocess.CalledProcessError): head=None
    files=['d01_per_transmitter.csv','d01_provenance.json','d01_window_sensitivity.csv','d02_source_details.csv','d02_reporting_composition.csv','d02_provenance.json']
    (out/'d03_provenance.json').write_text(json.dumps(dict(d02_commit_reference=D02_COMMIT,execution_git_head=head,python=sys.version.split()[0],script_sha256=sha(Path(__file__)),d02_module_sha256=sha(Path(sys.modules[load_plan.__module__].__file__)),protocol_sha256=sha(repo/PROTOCOL),manifest_sha256=sha(repo/MANIFEST),input_sha256={n:sha(inputs/n) for n in files},original_input_hashes_verified=len(p1['inputs_sha256']),interpretation='nominal equal-rate strata; union fractions conditional on observed identities; no causal controls or transmission denominators'),indent=2)+'\n')
    print(f'Wrote {len(pairs)} pair-view rows, {len(groups)} group-view rows, {len(summary)} condition-pair rows, {len(schedule)} schedule-pair rows.')
    for w in WINDOWS:
        a=[r for r in pairs if r['window']==w and r['metadata']=='retained' and r['condition']=='B' and r['view']=='rxb' and (r['tx_a'],r['tx_b'])==('TXH','TXL')]
        b=[r for r in pairs if r['window']==w and r['metadata']=='retained' and r['condition']=='C' and r['view']=='union' and r['tx_a']=='TXB']
        print(w,'B RXB H/L',[(r['count_a'],r['count_b']) for r in a], 'C union B/E,K',[(r['run'],r['tx_b'],r['count_a'],r['count_b']) for r in b])
    return pairs,groups,summary,schedule


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--repo',type=Path,default=Path('.')); p.add_argument('--input-dir',type=Path,default=Path('outputs/step08_claim_discrimination')); p.add_argument('--out-dir',type=Path,default=Path('outputs/step08_claim_discrimination')); a=p.parse_args(); run_analysis(a.repo,a.input_dir,a.out_dir)

if __name__=='__main__': main()
