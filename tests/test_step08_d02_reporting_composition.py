import unittest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from step08_d02_reporting_composition import shares,tv,pool,compare_view,compare_pair,ratio,write_csv
import tempfile

class CompositionTests(unittest.TestCase):
    def test_proportional_reception(self):
        self.assertAlmostEqual(tv(shares([6,3,1]),shares([60,30,10])),0)
    def test_equal_count_different_composition(self):
        self.assertAlmostEqual(tv(shares([40,30,10]),shares([60,30,10])),.1)
        self.assertEqual(sum([48,24,8]),sum([40,30,10]))
    def test_zero_denominator(self):
        self.assertIsNone(shares([0,0])); self.assertIsNone(ratio(1,0)); self.assertIsNone(tv(None,[.5,.5]))
    def test_negative_count(self):
        with self.assertRaises(ValueError): shares([-1,2])
    def test_pooling_can_hide_source_distortion(self):
        r=compare_view([64,64,0],[64,64,32],[64,32,32])
        self.assertAlmostEqual(r['source_tv_nominal'],.25)
        self.assertAlmostEqual(r['role_tv_nominal'],0)
    def test_union_and_nominal_distinct(self):
        r=compare_view([64,0],[64,0],[64,32]); self.assertAlmostEqual(r['source_tv_nominal'],1/3); self.assertEqual(r['source_tv_union'],0)
    def test_pair_ordering(self):
        a={'count':10,'source_tv_nominal':.1}; b={'count':9,'source_tv_nominal':.05}
        self.assertEqual(compare_pair(a,b),'more_count_more_distortion')
        self.assertEqual(compare_pair(a,dict(b,source_tv_nominal=.2)),'more_count_less_distortion')
        self.assertEqual(compare_pair(a,dict(b,count=10)),'tie')
        self.assertEqual(compare_pair(a,dict(b,source_tv_nominal=None)),'undefined')
    def test_lf_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'test.csv'; write_csv(p,[{'a':None,'b':1}]); self.assertEqual(p.read_bytes(),b'a,b\n,1\n')

if __name__=='__main__': unittest.main()
