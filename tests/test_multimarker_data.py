"""Collision, source identity and sparse summaries must not silently change N."""
import unittest
import numpy as np
import pandas as pd
from comet_spatial.multimarker_data import (exact_key_indices,is_exact_subset,
    overlap_check,sparse_partner_accumulator,accumulate_partners,sparse_partners,image_basename,clean_vector)


class MultiMarkerDataTests(unittest.TestCase):
    def test_exact_measured_join_does_not_invent_identity_for_collisions(self):
        ref=np.array([[1.,2],[3,4],[3,4],[5,6]])
        other=np.array([[5.,6],[3,4],[1,2],[3,4]])
        self.assertEqual(exact_key_indices(ref,other).tolist(),[3,-1,0,-1])
        with self.assertRaisesRegex(ValueError,'populations differ'):
            exact_key_indices(ref,np.array([[5.,6],[3,4],[1,2],[3,4.0000001]]))

    def test_subset_respects_multiplicity(self):
        self.assertTrue(is_exact_subset([[1,2]],[[1,2],[3,4]]))
        self.assertFalse(is_exact_subset([[1,2],[1,2]],[[1,2],[3,4]]))

    def test_missing_flags_are_unknown_and_not_zero(self):
        self.assertEqual(clean_vector([0,1,2,float('nan')],flag=True),[0,1,None,None])
        self.assertEqual(clean_vector([0,-1,float('inf')]),[0.,None,None])

    def test_overlap_percentage_is_tested_with_actual_denominator(self):
        checked=overlap_check([2,0,4],[1,0,1],[50,0,25.000001])
        self.assertEqual(checked['tested'],2);self.assertEqual(checked['mismatch'],0)
        self.assertEqual(overlap_check([2],[1],[25])['mismatch'],1)

    def test_sparse_partner_sums_preserve_reflection_and_last_edge(self):
        d=pd.DataFrame({'XMin':[0.,2,4],'XMax':[0.,2,4],'YMin':[0.,0,0],'YMax':[0.,0,0],
            'PLA - TRITC_E1 present':[1,0,float('nan')],'Area (µm²)':[2.,3,-1],
            'Average Intensity':[.5,.75,float('nan')]})
        grid={'x_edges':[0,2,4],'y_edges':[-1,1]}
        acc=sparse_partner_accumulator(2)
        accumulate_partners(acc,d,[[-1,0,4],[0,1,0],[0,0,1]],grid)
        result=sparse_partners(acc)
        self.assertEqual(result['indices'],[0,1]);self.assertEqual(result['count'],[1,2])
        self.assertEqual(result['associated_count'],[0,1]);self.assertEqual(result['area_sum'],[0,5])
        self.assertEqual(result['bad_flag'],[1,0]);self.assertEqual(result['total_count'],3)
        with self.assertRaisesRegex(ValueError,'outside recorded grid'):
            accumulate_partners(acc,d,[[1,0,10],[0,1,0],[0,0,1]],grid)

    def test_source_windows_path_only_normalizes_path_separator(self):
        self.assertEqual(image_basename(r'H:\\folder\\source.ome.tiff'),'source.ome.tiff')


if __name__=='__main__':unittest.main()
