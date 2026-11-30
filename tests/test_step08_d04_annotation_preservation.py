import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import step08_d04_annotation_preservation as d

class AnnotationTests(unittest.TestCase):
    def test_send_mapping_wraps(self):
        p=[{'schedule_slot':2},{'schedule_slot':6}]
        self.assertEqual(d.mapped(p,5)['schedule_slot'],6)
        with self.assertRaises(ValueError): d.mapped(p,-1)
    def test_source_count_conditioning(self):
        self.assertAlmostEqual(d.combine([.2,.8],[3,1],'usefulness'),.35)
    def test_matched_counts_different_annotation(self):
        union=d.summary([0,1],'event')
        self.assertEqual(d.signed(d.summary([0],'event'),union,'event'),-.5)
        self.assertEqual(d.signed(d.summary([1],'event'),union,'event'),.5)
    def test_empty_and_undefined(self):
        self.assertIsNone(d.summary([],'event'))
        self.assertIsNone(d.combine([None],[0],'event'))
        self.assertIsNone(d.combine([None],[1],'event'))
        self.assertEqual(d.combine([None,.5],[0,2],'event'),.5)
    def test_categorical_tv(self):
        self.assertEqual(d.distance({'A':1},{'B':1},'region'),1)
        self.assertEqual(d.distance({'A':1},{'A':.5,'B':.5},'region'),.5)
    def test_aggregation_cancellation(self):
        a=d.combine([0,1],[1,1],'event'); u=d.combine([.5,.5],[1,1],'event')
        self.assertEqual(d.distance(a,u,'event'),0)
        self.assertEqual(d.combine([.5,.5],[1,1],'event'),.5)
    def test_sequence_envelope_not_full_cycle(self):
        p=[{'event':0},{'event':1},{'event':1}]
        self.assertEqual(d.seq_reference(p,[('TXA','N01',2),('TXA','N01',3)],'event'),.5)
        self.assertIsNone(d.seq_reference(p,[],'event'))
    def test_duplicate_labels_and_conflicts(self):
        a=dict(tx_id='TXI',node_id='N121',seq=17,event=1,usefulness=.9,priority=.93,stale_after=5,region='G',policy='U')
        b=dict(a,policy='e'); k=('TXI','N121',17)
        i=d.label_index([a,a,b]); self.assertEqual(len(i),1)
        self.assertIsNone(d.observed_value(i,k,'policy'))
        self.assertEqual(d.observed_value(i,k,'event'),1)
    def test_distribution_weights(self):
        r=d.combine([{'A':1},{'B':1}],[1,3],'region')
        self.assertEqual(r,{'A':.25,'B':.75})
    def test_undefined_conflict_not_silently_selected(self):
        self.assertIsNone(d.summary([1,None],'event'))
        self.assertIsNone(d.distance(None,{'A':1},'region'))

if __name__=='__main__': unittest.main()
