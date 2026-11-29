"""Actual box geometry is source-bound; it never substitutes inferred contours."""
from pathlib import Path
from hashlib import sha256
import gzip
import json
import tempfile
import unittest
import numpy as np
from comet_spatial.object_geometry import transformed_boxes, validate_point_binding, load_object_geometry


class ObjectGeometryTests(unittest.TestCase):
    def test_reflection_and_rotation_transform_all_four_corners(self):
        b=[[1,5,2,8]]
        np.testing.assert_array_equal(transformed_boxes(b,[[-1,0,10],[0,1,-1],[0,0,1]]),[[5,9,1,7]])
        # A shear's corner extrema cannot be obtained from a single diagonal.
        np.testing.assert_array_equal(transformed_boxes(b,[[1,-1,0],[1,1,0],[0,0,1]]),[[-7,3,3,13]])

    def test_invalid_or_reversed_raw_boxes_are_rejected(self):
        for b in [[[2,1,0,1]],[[0,1,2,1]],[[0,np.nan,0,1]]]:
            with self.assertRaises(ValueError):transformed_boxes(b,np.eye(3))

    def test_identity_rows_and_exact_midpoints_must_match(self):
        p={'object_id':[7],'source_row':[12],'x':[3.],'y':[5.],'native_x':[3.],'native_y':[5.]}
        np.testing.assert_array_equal(validate_point_binding([7],[12],[[1,5,2,8]],p,np.eye(3)),[[1,5,2,8]])
        for ids,rows,b in [([8],[12],[[1,5,2,8]]),([7],[13],[[1,5,2,8]]),([7],[12],[[1,7,2,8]])]:
            with self.assertRaises(ValueError):validate_point_binding(ids,rows,b,p,np.eye(3))

    def cache(self, root):
        path=root/'outputs/object_geometry/copied';path.mkdir(parents=True)
        data={'schema_version':'comet-object-geometry-v1','validation':{'status':'completed','point_count':1},
            'sections':[{'section_id':'s','point_count':1,**{k:[1.] for k in ('xmin','xmax','ymin','ymax','native_xmin','native_xmax','native_ymin','native_ymax')}}]}
        raw=json.dumps(data).encode();packed=gzip.compress(raw)
        (path/'geometry.json.gz').write_bytes(packed)
        pointer={'run_directory':'/unavailable/previous/machine/copied','payload_file':'geometry.json.gz',
            'payload_sha256':sha256(packed).hexdigest(),'uncompressed_sha256':sha256(raw).hexdigest()}
        (path.parent/'latest_run.json').write_text(json.dumps(pointer))
        return path,pointer

    def test_copied_cache_resolves_locally_and_rejects_tampering(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);path,pointer=self.cache(root)
            self.assertEqual(load_object_geometry(root)['validation']['point_count'],1)
            (path/'geometry.json.gz').write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'compressed cache checksum'):load_object_geometry(root)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);path,pointer=self.cache(root);pointer['uncompressed_sha256']='wrong'
            (path.parent/'latest_run.json').write_text(json.dumps(pointer))
            with self.assertRaisesRegex(ValueError,'decoded cache checksum'):load_object_geometry(root)


if __name__=='__main__':unittest.main()
