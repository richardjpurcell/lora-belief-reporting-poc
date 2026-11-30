import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from step08_d03_equal_rate_controls import equal_rate_pairs, hidden_tv, compare, near, write_csv, TX

class EqualRateTests(unittest.TestCase):
    def test_all_ten_pairs(self):
        rates=dict(zip(TX,[64,32,16,8,32,16,8,4,16,8,32,4]))
        pairs=equal_rate_pairs(rates)
        self.assertEqual(len(pairs),10)
        self.assertEqual(len(set(pairs)),10)
        self.assertIn((4,'TXH','TXL'),pairs)
        self.assertTrue(all(rates[a]==rates[b]==g for g,a,b in pairs))

    def test_opposing_deviations_hidden(self):
        self.assertAlmostEqual(hidden_tv([-.1,.06,.02]),.08)

    def test_same_sign_deviations_not_hidden(self):
        self.assertAlmostEqual(hidden_tv([-.1,-.03,-.02]),0)

    def test_absent_source_with_observed_union(self):
        a={'rxb':0,'union':28,'all_three':0}
        b={'rxb':20,'union':29,'all_three':20}
        r=compare(a,b,'rxb')
        self.assertEqual(r['count_delta_a_minus_b'],-20)
        self.assertEqual(r['min_max_count_ratio'],0)
        self.assertEqual(r['retention_a'],0)
        self.assertAlmostEqual(r['retention_b'],20/29)

    def test_empty_denominators(self):
        a={'rxb':0,'union':0,'all_three':0}
        r=compare(a,a,'rxb')
        self.assertIsNone(r['retention_a'])
        self.assertIsNone(r['retention_delta_a_minus_b'])
        self.assertIsNone(r['all_three_union_a'])
        self.assertIsNone(r['min_max_count_ratio'])
        self.assertIsNone(hidden_tv([None,None]))

    def test_equal_counts_different_shared_fraction(self):
        a={'rxb':10,'union':20,'all_three':5}
        b={'rxb':10,'union':10,'all_three':10}
        r=compare(a,b,'rxb')
        self.assertEqual(r['count_delta_a_minus_b'],0)
        self.assertEqual(r['retention_delta_a_minus_b'],-.5)
        self.assertEqual(r['all_three_union_a'],.25)
        self.assertEqual(r['all_three_union_b'],1)

    def test_undefined_comparison(self):
        self.assertTrue(near(None,None))
        self.assertFalse(near(None,0))
        self.assertTrue(near(0,1e-14))

    def test_lf_serialization(self):
        with TemporaryDirectory() as td:
            p=Path(td)/'a.csv'; write_csv(p,[{'a':1,'b':None}])
            self.assertEqual(p.read_bytes(),b'a,b\n1,\n')

if __name__=='__main__': unittest.main()
