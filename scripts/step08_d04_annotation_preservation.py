#!/usr/bin/env python3
"""D04: manifest annotation contrasts conditional on source representation.
Read original logs; reproduce D01 selection. Sequence envelopes are descriptive
references, not verified transmission histories. No inferential RF-loss model.
"""
from __future__ import annotations
import argparse, csv, importlib.util, json, math, statistics, subprocess, sys
from collections import defaultdict, Counter
from datetime import datetime
from pathlib import Path
import step08_d01_window_sensitivity as d1
import step08_d02_reporting_composition as d2

FIELDS=('event','usefulness','priority','stale_after','region','policy')
METRICS=FIELDS+('schedule_slot',)
SCALAR=set(FIELDS[:4])
VIEWS=d2.VIEWS

def annotation(row):
    return dict(event=int(row['event']),usefulness=float(row['usefulness']),priority=float(row['priority']),stale_after=float(row['stale_after']),region=row['region'],policy=row['policy'])

def mapped(plan,q):
    d1.require(q>=0 and bool(plan),'Invalid SEND mapping')
    return plan[q%len(plan)]

def summary(vals,metric):
    if not vals or any(v is None for v in vals): return None
    if metric in SCALAR: return math.fsum(vals)/len(vals)
    c=Counter(vals); return {k:n/len(vals) for k,n in sorted(c.items())}

def combine(summaries,weights,metric):
    n=sum(weights)
    if not n or any(w and s is None for s,w in zip(summaries,weights)): return None
    if metric in SCALAR: return math.fsum(w*s for s,w in zip(summaries,weights) if w)/n
    c=defaultdict(float)
    for s,w in zip(summaries,weights):
        if w:
            for k,v in s.items(): c[k]+=w*v/n
    return dict(sorted(c.items()))

def distance(a,b,metric):
    if a is None or b is None: return None
    if metric in SCALAR: return abs(a-b)
    return .5*math.fsum(abs(a.get(k,0)-b.get(k,0)) for k in sorted(set(a)|set(b)))

def signed(a,b,metric):
    return a-b if metric in SCALAR and a is not None and b is not None else None

def encode(x):
    return json.dumps(x,sort_keys=True,separators=(',',':')) if isinstance(x,dict) else x

def label_index(logs):
    """Collect ALL labels per identity and per field; conflicts never chosen."""
    idx=defaultdict(lambda: defaultdict(set))
    for row in logs:
        for field,val in annotation(row).items(): idx[d1.key(row)][field].add(val)
    return idx

def observed_value(idx,k,f):
    v=idx[k][f]
    return next(iter(v)) if len(v)==1 else None

def seq_reference(plan,keys,metric):
    if not keys: return None
    lo=min(k[2] for k in keys); hi=max(k[2] for k in keys)
    return summary([mapped(plan,q)[metric] for q in range(lo,hi+1)],metric)

def load_schedule(repo):
    nodes,rates=d2.load_plan(repo)
    m=json.loads((repo/d2.MANIFEST).read_text()); plans={}
    for tx in m['transmitters']:
        plans[tx['tx_id']]=[dict(**annotation(r),schedule_slot=int(r['seq'])) for r in d2.read_csv(repo/tx['sd_csv']) if r['send']=='1']
    return nodes,rates,plans

def run_analysis(repo,indir,out):
    d1.require(d1.sha(repo/d2.PROTOCOL)==d2.PROTOCOL_HASH,'Frozen protocol mismatch')
    prov=json.loads((indir/'d01_provenance.json').read_text())
    d1.require(prov['table_ii_exact'] and prov['table_iii_rounded_exact'],'Unverified D01')
    for name,h in prov['inputs_sha256'].items(): d1.require(d1.sha(repo/name)==h,f'Original input changed: {name}')
    nodes,rates,plans=load_schedule(repo)
    # Confirm earlier derived-file hashes using locally generated provenance, not a foreign runtime hash.
    d3=json.loads((indir/'d03_provenance.json').read_text())
    for name,h in d3['input_sha256'].items(): d1.require(d1.sha(indir/name)==h,f'D03 input changed: {name}')
    spec=importlib.util.spec_from_file_location('original_parser',repo/'scripts/parse_receiver_log.py'); parser=importlib.util.module_from_spec(spec); 
    old_bytecode=sys.dont_write_bytecode
    try:
        sys.dont_write_bytecode=True
        spec.loader.exec_module(parser)
    finally:
        sys.dont_write_bytecode=old_bytecode
    runrows=d2.read_csv(indir/'d01_window_sensitivity.csv'); per=d2.read_csv(indir/'d01_per_transmitter.csv')
    ref={(r['run'],r['window'],r['metadata'],r['tx']):r for r in per}
    bounds={(r['run'],r['tx']):(int(r['w0_union_min_seq']),int(r['w0_union_max_seq'])) for r in d2.read_csv(indir/'d01_sequence_bounds.csv')}
    d1.require(len(runrows)==60 and len(ref)==720,'Unexpected D01 inventory')
    nominal={t:{f:summary([p[f] for p in plans[t]],f) for f in METRICS} for t in d1.TX}
    variability=[dict(tx=t,send_slots=rates[t],**{f+'_distinct':len({p[f] for p in plans[t]}) for f in METRICS}) for t in d1.TX]
    source=[]; aggregate=[]; conflicts=[]; raw_mismatch=[]; audit=[]
    for run in d1.RUNS:
        rid=f'{run:03d}'; logs=[]; rejects=0
        for rx in d1.RX:
            files=list(repo.glob(f'logs/rx_run_{rid}_*_{rx.lower()}_*.csv')); d1.require(len(files)==1,'Raw log inventory mismatch')
            rows=[]
            for raw in d2.read_csv(files[0]):
                r=parser.parse_raw_line(raw['raw_line'])
                if not r['parse_ok']: rejects+=1; continue
                r['time']=datetime.fromisoformat(raw['wall_time_utc']); t=r['tx_id']; q=r['seq']
                d1.require(nodes.get(t)==r['node_id'] and q>=0,'Unsupported key')
                p=mapped(plans[t],q)
                for f,v in annotation(r).items():
                    if v!=p[f]: raw_mismatch.append(dict(run=rid,receiver=rx,tx=t,node=r['node_id'],seq=q,field=f,observed=v,planned=p[f]))
                rows.append(r)
            logs.append(rows)
        logs=tuple(logs); bs={(t,nodes[t]):bounds[rid,t] for t in d1.TX}
        audit.append(dict(run=rid,valid_records=sum(map(len,logs)),parser_rejects=rejects,**{rx.lower()+'_duplicate_records':len(rows)-len({d1.key(r) for r in rows}) for rx,rows in zip(d1.RX,logs)}))
        for rr in (r for r in runrows if r['run']==rid):
            w,mode=rr['window'],rr['metadata']; base={k:rr[k] for k in ('run','condition','window','metadata','status')}
            chosen=d1.exclude_metadata(logs) if mode=='excluded' else logs
            if w=='W4': sel=chosen
            elif w=='SEQ': sel=d1.sequence_clip(chosen,bs)
            else: sel=d1.clip(chosen,datetime.fromisoformat(rr['start']),datetime.fromisoformat(rr['stop']))
            sets=d1.identity_sets(sel)
            partition=d1.summarize(sets)
            for k in ('rxa','rxb','rxc','union','all_three','exactly_two','exactly_one'):
                d1.require(partition[k]==int(rr[k]),f'D01 partition mismatch {base} {k}')
            if w=='W0' and mode=='retained': d1.require(d1.envelope(sets)==bs,f'D01 sequence bounds mismatch {rid}')
            sets=(*sets,set.union(*sets)); indexes=[label_index(a) for a in sel]+[label_index([r for a in sel for r in a])]
            for v,ss,idx in zip(VIEWS,sets,indexes):
                d1.require(len(ss)==int(rr[v]),f'D01 view mismatch {base} {v}')
                for k in sorted(ss):
                    for f in FIELDS:
                        if len(idx[k][f])!=1: conflicts.append(dict(**base,view=v,tx=k[0],node=k[1],seq=k[2],field=f,values=json.dumps(sorted(idx[k][f]))))
            bysrc={v:{t:sorted(k for k in ss if k[0]==t) for t in d1.TX} for v,ss in zip(VIEWS,sets)}
            summaries={}; counts={v:[len(bysrc[v][t]) for t in d1.TX] for v in VIEWS}
            for v in VIEWS:
                for t,n in zip(d1.TX,counts[v]): d1.require(n==int(ref[rid,w,mode,t][v]),f'D01 source mismatch {base} {v} {t}')
            for f in METRICS:
                nom=[nominal[t][f] for t in d1.TX]; global_nom=combine(nom,[rates[t] for t in d1.TX],f)
                for v,idx in zip(VIEWS,indexes):
                    summaries[v]=[summary([mapped(plans[t],k[2])[f] for k in bysrc[v][t]],f) for t in d1.TX]
                obs={v:[summary([observed_value(idx,k,f) for k in bysrc[v][t]],f) if f in FIELDS else None for t in d1.TX] for v,idx in zip(VIEWS,indexes)}
                u=summaries['union']; raw_u=obs['union']; env=[seq_reference(plans[t],bysrc['union'][t],f) for t in d1.TX]
                for v in VIEWS:
                    n=counts[v]; a=summaries[v]; raw=obs[v]
                    for i,t in enumerate(d1.TX):
                        source.append(dict(**base,view=v,tx=t,metric=f,count=n[i],union_count=counts['union'][i],nominal_distinct=variability[i][f+'_distinct'],mapped_summary=encode(a[i]),nominal_summary=encode(nom[i]),union_summary=encode(u[i]),envelope_summary=encode(env[i]),delta_nominal=signed(a[i],nom[i],f),delta_union=signed(a[i],u[i],f),delta_envelope=signed(a[i],env[i],f),distance_nominal=distance(a[i],nom[i],f),distance_union=distance(a[i],u[i],f),distance_envelope=distance(a[i],env[i],f),observed_label_summary=encode(raw[i]),observed_union_summary=encode(raw_u[i]),observed_label_delta_union=signed(raw[i],raw_u[i],f),observed_label_distance_union=distance(raw[i],raw_u[i],f)))
                    A=combine(a,n,f); N=combine(nom,n,f); U=combine(u,n,f); E=combine(env,n,f); R=combine(raw,n,f); RU=combine(raw_u,n,f)
                    within=combine([distance(x,y,f) for x,y in zip(a,u)],n,'event'); within_nom=combine([distance(x,y,f) for x,y in zip(a,nom)],n,'event'); within_env=combine([distance(x,y,f) for x,y in zip(a,env)],n,'event'); du=distance(A,U,f); dr=distance(R,RU,f)
                    d1.require(du is None or within+1e-12>=du,'Aggregation inequality failed')
                    if f in ('event','usefulness','priority','stale_after','region'):
                        d1.require(du is not None and dr is not None and abs(du-dr)<1e-12,'Observed and mapped comparator mismatch')
                    aggregate.append(dict(**base,view=v,metric=f,count=sum(n),mapped_summary=encode(A),global_nominal_summary=encode(global_nom),source_conditioned_nominal=encode(N),source_conditioned_union=encode(U),source_conditioned_envelope=encode(E),delta_global_nominal=signed(A,global_nom,f),delta_conditioned_nominal=signed(A,N,f),delta_conditioned_union=signed(A,U,f),delta_conditioned_envelope=signed(A,E,f),distance_global_nominal=distance(A,global_nom,f),distance_source_mix=distance(N,global_nom,f),distance_conditioned_nominal=distance(A,N,f),distance_conditioned_union=du,distance_conditioned_envelope=distance(A,E,f),weighted_within_source_union_distance=within,weighted_within_source_nominal_distance=within_nom,weighted_within_source_envelope_distance=within_env,hidden_by_aggregation=within-du if du is not None else None,observed_label_summary=encode(R),observed_label_conditioned_union=encode(RU),observed_label_delta_union=signed(R,RU,f),observed_label_distance_union=dr))
    d1.require(len(source)==20160 and len(aggregate)==1680,'Incomplete output inventory')
    d1.require(len(raw_mismatch)==1 and tuple(raw_mismatch[0][k] for k in ('run','receiver','tx','node','seq','field','observed','planned'))==('046','RXB','TXI','N121',17,'policy','e','U'),'Unexpected mapping discrepancy; investigate')
    cond=[]
    for w in d2.WINDOWS:
        for c in 'ABC':
            for v in VIEWS:
                for f in METRICS:
                    ss=[r for r in aggregate if r['window']==w and r['condition']==c and r['view']==v and r['metric']==f and r['metadata']=='retained']; d1.require(len(ss)==3,'Missing repeat')
                    row=dict(window=w,condition=c,view=v,metric=f,n_runs=len(ss))
                    for k in ('delta_global_nominal','delta_conditioned_nominal','delta_conditioned_union','delta_conditioned_envelope','distance_global_nominal','distance_source_mix','distance_conditioned_nominal','distance_conditioned_union','distance_conditioned_envelope','weighted_within_source_union_distance','weighted_within_source_nominal_distance','weighted_within_source_envelope_distance','hidden_by_aggregation','observed_label_distance_union'):
                        vals=[r[k] for r in ss if r[k] is not None]; row[k+'_mean']=statistics.mean(vals) if vals else None; row[k+'_max_abs']=max(map(abs,vals),default=None); row[k+'_defined_runs']=len(vals)
                    cond.append(row)
    out.mkdir(parents=True,exist_ok=True)
    for name,rows in [('annotation_residuals',aggregate),('source_annotation_residuals',source),('condition_summary',cond),('schedule_variability',variability),('label_conflicts',conflicts),('mapping_discrepancies',raw_mismatch),('input_audit',audit)]: d2.write_csv(out/f'd04_{name}.csv',rows)
    try: head=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True,stderr=subprocess.DEVNULL).strip()
    except (OSError,subprocess.CalledProcessError): head=None
    inputs=['d01_provenance.json','d01_window_sensitivity.csv','d01_per_transmitter.csv','d01_sequence_bounds.csv','d03_provenance.json']
    (out/'d04_provenance.json').write_text(json.dumps(dict(execution_git_head=head,d03_commit_reference='90e2498',python=sys.version.split()[0],pandas=parser.pd.__version__,protocol_sha256=d2.PROTOCOL_HASH,script_sha256=d1.sha(Path(__file__)),d01_module_sha256=d1.sha(Path(d1.__file__)),d02_module_sha256=d1.sha(Path(d2.__file__)),input_sha256={k:d1.sha(indir/k) for k in inputs},original_input_hashes_verified=len(prov['inputs_sha256']),reference='nominal full SEND cycle; observed union conditioned on source counts; per-window observed union sequence envelope (not actual transmitted set)',label_conflicts='undefined affected field summary; no arbitrary label selection',undefined='blank CSV cell'),indent=2)+'\n')
    print(f'Wrote {len(aggregate)} view-metric rows, {len(source)} source-metric rows, {len(cond)} condition rows; {len(raw_mismatch)} mapping discrepancy, {len(conflicts)} window-view label conflicts.')
    for f in ('event','usefulness','priority','region','schedule_slot'):
        ss=[r for r in aggregate if r['window']=='W0' and r['metadata']=='retained' and r['metric']==f and r['view']!='union']; m=max(ss,key=lambda r:r['distance_conditioned_union']); print(f, 'max W0 receiver union-conditioned distance',m['run'],m['view'],round(m['distance_conditioned_union'],8))
    return aggregate,source,cond

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--repo',type=Path,default=Path('.')); p.add_argument('--input-dir',type=Path,default=Path('outputs/step08_claim_discrimination')); p.add_argument('--out-dir',type=Path,default=Path('outputs/step08_claim_discrimination')); a=p.parse_args(); run_analysis(a.repo,a.input_dir,a.out_dir)
if __name__=='__main__': main()
