"""Offline packaging and corrupted-source rejection for the expanded app."""
from pathlib import Path
from hashlib import sha256
import base64
import gzip
import json
import re
import tempfile
import unittest
from unittest.mock import patch
from scripts.build_comet_core_explorer import build, multimarker_extension


class MultiMarkerPackagingTests(unittest.TestCase):
    def fixture(self, directory):
        root=Path(directory);run=root/'outputs/multimarker/test-run';run.mkdir(parents=True)
        data={'schema_version':'comet-multimarker-v1','validation':{'status':'completed'},
              'markers':[{'id':'test','label':'Literal </script> source'}],'sections':[]}
        raw=json.dumps(data).encode();packed=gzip.compress(raw,mtime=0)
        (run/'dataset.json.gz').write_bytes(packed)
        (run.parent/'latest_run.json').write_text(json.dumps({'run_directory':str(run),
            'payload_file':'dataset.json.gz','payload_sha256':sha256(packed).hexdigest(),
            'uncompressed_sha256':sha256(raw).hexdigest()}))
        return root,run,data

    def test_portable_and_local_editions_preserve_the_same_measured_payload(self):
        with tempfile.TemporaryDirectory() as tmp:
            root,run,data=self.fixture(tmp)
            with patch('scripts.build_comet_core_explorer.get_plotlyjs',return_value='/* local Plotly */'):
                result=build(root)
            portable=Path(result['path']).read_text();local=(root/'outputs/app/index-local.html').read_text()
            match=re.search(r'id="comet-multimarker-data">([A-Za-z0-9+/=]+)</script>',portable)
            self.assertIsNotNone(match)
            packed=base64.b64decode(match[1]);self.assertEqual(json.loads(gzip.decompress(packed)),data)
            self.assertEqual((root/'outputs/app/multimarker_data.json.gz').read_bytes(),packed)
            self.assertIn('data-src="multimarker_data.json.gz"',local)
            self.assertNotIn(match[1],local)
            self.assertIn('aria-controls="panel-multimarker"',portable)
            self.assertLess(portable.index('id="panel-multimarker"'),portable.index('<footer'))
            self.assertNotRegex(portable,r'<script[^>]+src=["\']https?://')

    def test_changed_compressed_or_decoded_cache_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root,run,_=self.fixture(tmp)
            (run/'dataset.json.gz').write_bytes(b'changed scientific cache')
            with self.assertRaisesRegex(ValueError,'compressed cache checksum'):
                multimarker_extension(root)
        with tempfile.TemporaryDirectory() as tmp:
            root,run,_=self.fixture(tmp)
            pointer=run.parent/'latest_run.json';value=json.loads(pointer.read_text())
            value['uncompressed_sha256']='wrong';pointer.write_text(json.dumps(value))
            with self.assertRaisesRegex(ValueError,'decompressed cache checksum'):
                multimarker_extension(root)


if __name__=='__main__':unittest.main()
