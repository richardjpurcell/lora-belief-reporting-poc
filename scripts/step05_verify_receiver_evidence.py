import csv,json,sys,collections,pathlib,argparse
from datetime import datetime
parser=argparse.ArgumentParser(description='Reproduce Step 05 receiver identity audit from archived raw logs.')
parser.add_argument('--repo', type=pathlib.Path, default=pathlib.Path('.'))
parser.add_argument('--out-dir', type=pathlib.Path, required=True)
args=parser.parse_args()
P=args.repo.resolve(); args.out_dir.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(P/'scripts')); from parse_receiver_log import parse_raw_line
M=json.loads((P/'traces/run035_reporting_reporting_schedule_manifest.json').read_text()); S={}; fields=['region','event','priority','usefulness','stale_after','policy']
for t in M['transmitters']:
 a=list(csv.DictReader(open(P/t['sd_csv']))); assert len(a)==64; S[t['tx_id']]=[r for r in a if r['send']=='1']; assert len(S[t['tx_id']])==t['expected_send_rows']
print('schedule rows',[(k,len(v)) for k,v in S.items()],sum(map(len,S.values())))
def read(f):
 a=[]; rejects=0
 for r in csv.DictReader(open(f)):
  z=parse_raw_line(r['raw_line']);
  if z['parse_ok']: a.append(dict(z,wall_time_utc=r['wall_time_utc']))
  else: rejects+=1
 return a,rejects
def key(r):return (r['tx_id'],r['node_id'],r['seq'])
def time(r):return datetime.fromisoformat(r['wall_time_utc'])
def match(r):
 s=S[r['tx_id']][r['seq']%len(S[r['tx_id']])]; return all(str(r[k])==s[k] if k in ['region','policy'] else abs(float(r[k])-float(s[k]))<=.00500001 for k in fields)
allrows=[]; totals=collections.Counter(); ratios=[]; runstats=[]
for run in [35,*range(40,49)]:
 files=sorted(P.glob(f'logs/rx_run_{run:03d}_*.csv')); datas=[]; rec=[]
 for f in files:
  a,b=read(f); old=list(csv.DictReader(open(f.with_name('parsed_'+f.name[3:])))); assert len(a)==len(old); assert all(key(r)==(o['tx_id'],o['node_id'],int(o['seq'])) and r['wall_time_utc']==o['wall_time_utc'] and r['tx_ms']==int(o['tx_ms']) for r,o in zip(a,old)); mism=[r for r in a if not match(r)]; totals.update(rows=len(a),rejects=b,metadata_mismatch=len(mism)); rec.append((len(a),b,len(mism))); datas.append(a)
  for row in mism: print('METADATA MISMATCH',f.name,key(row),{k:row[k] for k in fields},'expected',S[row['tx_id']][row['seq']%len(S[row['tx_id']])])
 if run==35: print('035',rec); continue
 j=json.loads(next(P.glob(f'outputs/run{run:03d}*common_window*json')).read_text()); start=max(min(map(time,a)) for a in datas); end=min(max(map(time,a)) for a in datas); stated=(datetime.fromisoformat(j['common_wall_time_start']),datetime.fromisoformat(j['common_wall_time_stop'])); assert (start,end)==stated, (run,start,end,stated)
 clipped=[[r for r in a if start<=time(r)<=end] for a in datas]; sets=[set(map(key,a)) for a in clipped]; u=set.union(*sets); cnt=collections.Counter(k for s in sets for k in s); nc=collections.Counter(cnt.values()); ns=[len(s) for s in sets]; assert ns==list(j['unique_packet_identities'].values()); assert (len(u),nc[3],nc[2],nc[1])==tuple(j[k] for k in ['union_packet_identities','all_three_packet_identities','exactly_two_packet_identities','exactly_one_packet_identities']); per={t:collections.Counter(c for k,c in cnt.items() if k[0]==t) for t in S};
 for o in j['per_transmitter_summary']:
  c=per[o['tx_id']]; assert (sum(c.values()),c[3],c[2],c[1])==tuple(o[k] for k in ['union_packet_identities','all_three','exactly_two','exactly_one'])
 nper=[collections.Counter(k[0] for k in s) for s in sets]; ratio=[p['TXK']/p['TXA'] for p in nper]; ratios.append((run,ratio)); h=per['TXH']; print(run,rec,ns,len(u),[nc[3],nc[2],nc[1]],'TXH',sum(h.values()),h[3],h[2],h[1], 'TXK ratios', [round(x,4) for x in ratio]); maps=[{key(r):r for r in a} for a in clipped]; common=set.intersection(*sets); tm=sum(len({maps[i][k]['wall_time_utc'] for i in range(3)})==1 for k in common); txm=sum(len({maps[i][k]['tx_ms'] for i in range(3)})!=1 for k in common); print('   exact wall time matches',tm,'of',len(common),'tx_ms inconsistent',txm,'window seconds',(end-start).total_seconds()); runstats.append([run,*ns,len(u),nc[3],nc[2],nc[1],sum(h.values()),h[3],*ratio,tm,txm]);
 for k in S:
  c=per[k]; allrows.append([run,k,len(S[k]),*[p[k] for p in nper],sum(c.values()),c[3],c[2],c[1]])
print('totals',totals)
for name,header,rows in [('step05_run_checks.csv','run,rxa,rxb,rxc,union,all_three,exactly_two,exactly_one,txh_union,txh_all_three,txk_txa_rxa,txk_txa_rxb,txk_txa_rxc,identical_wall_time_all_three,tx_ms_disagreement_all_three',runstats),('step05_per_transmitter.csv','run,tx,send_slots,rxa,rxb,rxc,union,all_three,exactly_two,exactly_one',allrows)]:
 with open(args.out_dir/name,'w') as f: w=csv.writer(f, lineterminator="\n");w.writerow(header.split(','));w.writerows(rows)
