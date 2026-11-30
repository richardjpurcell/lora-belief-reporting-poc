"""Run with python -m unittest discover -s tests -p 'test_step08_d01*.py'."""
import csv
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from step08_d01_window_sensitivity import (clip, common_window, csv_write,
    divide, envelope, exclude_metadata, identity_sets, sequence_clip, summarize)

T = datetime(2026, 7, 11, tzinfo=timezone.utc)

def record(q, seconds, tx='TXA', node='N01', policy='U'):
    return dict(tx_id=tx, node_id=node, seq=q, time=T+timedelta(seconds=seconds), policy=policy)

class WindowTests(unittest.TestCase):
    def test_partition_and_duplicates(self):
        logs=([record(0,0),record(0,0),record(1,1),record(2,2)],
              [record(0,0),record(1,1),record(3,3)], [record(0,0)])
        d=summarize(identity_sets(logs))
        self.assertEqual((d['rxa'],d['rxb'],d['rxc'],d['union'],d['all_three'],d['exactly_two'],d['exactly_one']), (3,3,1,4,1,1,2))
        self.assertEqual(d['ab_intersection'],2)
        self.assertEqual(d['ab_only'],1)
        self.assertEqual(d['ab_jaccard'],.5)
    def test_inclusive_bounds(self):
        logs=([record(0,0),record(1,1),record(2,2)],
              [record(1,1),record(2,2),record(3,3)],
              [record(0,0),record(1,1),record(2,2),record(3,3)])
        start,stop=common_window(logs)
        self.assertEqual((start,stop),(T+timedelta(seconds=1),T+timedelta(seconds=2)))
        self.assertEqual([len(x) for x in identity_sets(clip(logs,start,stop))],[2,2,2])
    def test_empty_and_zero(self):
        d=summarize((set(),set(),set()))
        self.assertIsNone(d['all_three_pct']); self.assertIsNone(d['count_cv_pct'])
        self.assertIsNone(d['ab_jaccard']); self.assertIsNone(divide(2,0))
        self.assertEqual(identity_sets(clip(([record(0,0)],[],[]),T+timedelta(seconds=1),T)),(set(),set(),set()))
    def test_sequence_bounds_are_source_specific(self):
        logs=([record(2,0),record(3,1),record(4,2),record(100,1,'TXB','N16')],
              [record(3,0),record(4,3),record(5,4)], [record(2,0),record(4,3)])
        bounds=envelope(identity_sets(clip(logs,T+timedelta(seconds=1),T+timedelta(seconds=2))))
        self.assertEqual(bounds,{('TXA','N01'):(3,4),('TXB','N16'):(100,100)})
        s=identity_sets(sequence_clip(logs,bounds))
        self.assertEqual(s[1],{('TXA','N01',3),('TXA','N01',4)})
        self.assertEqual(s[2],{('TXA','N01',4)})
    def test_exclusion_is_receiver_specific(self):
        r=record(17,0,'TXI','N121','e'); u=record(17,0,'TXI','N121','U')
        s=identity_sets(exclude_metadata(([r],[r],[u])))
        self.assertEqual([len(x) for x in s],[1,0,1])
        self.assertEqual(summarize(s)['exactly_two'],1)
    def test_lf_csv_and_undefined(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'sample.csv'; csv_write(p,[{'n':1,'undefined':None}])
            self.assertEqual(p.read_bytes(),b'n,undefined\n1,\n')

if __name__=='__main__': unittest.main()
