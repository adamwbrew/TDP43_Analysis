"""Exercise the actual Mac launcher with fixture app bytes, never a browser."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from scripts.build_app_bundle import build_bundle

ROOT=Path(__file__).resolve().parents[1]


@unittest.skipUnless(sys.platform=='darwin' and Path('/usr/bin/plutil').exists(),'Mac built-in tools required')
class MacBundleLauncherTests(unittest.TestCase):
    def fixture(self,directory):
        root=Path(directory)/'project with spaces';app=root/'outputs/app';app.mkdir(parents=True)
        (root/'Launch_COMET_Explorer.command').write_bytes((ROOT/'Launch_COMET_Explorer.command').read_bytes())
        html=b'<!doctype html><title>Exact saved fixture</title>'
        (app/'index.html').write_bytes(html);build_bundle(root);(app/'index.html').unlink()
        raw=root/'data/private.csv';raw.parent.mkdir();raw.write_text('private source bytes')
        fake=root/'fakebin';fake.mkdir();opener=fake/'open';opener.write_text('#!/bin/sh\nprintf "%s\\n" "$1" >> "$COMET_TEST_OPEN_LOG"\n');opener.chmod(0o755)
        env=dict(os.environ,PATH=str(fake)+os.pathsep+os.environ.get('PATH',''),COMET_TEST_OPEN_LOG=str(root/'opened.txt'))
        return root,app,html,raw,env

    def run_launcher(self,root,env,*args):
        return subprocess.run(['/bin/bash',str(root/'Launch_COMET_Explorer.command'),*args],env=env,text=True,capture_output=True,timeout=30)

    def test_fresh_extract_preserves_existing_then_explicit_refresh_backs_it_up(self):
        with tempfile.TemporaryDirectory() as directory:
            root,app,html,raw,env=self.fixture(directory)
            result=self.run_launcher(root,env);self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertEqual((app/'index.html').read_bytes(),html)
            (app/'index.html').write_bytes(b'local generated app')
            result=self.run_launcher(root,env);self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertEqual((app/'index.html').read_bytes(),b'local generated app')
            result=self.run_launcher(root,env,'--refresh-app');self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertEqual((app/'index.html').read_bytes(),html)
            self.assertTrue(any(p.read_bytes()==b'local generated app' for p in app.glob('index.before-refresh.*.html')))
            self.assertEqual(raw.read_text(),'private source bytes')
            self.assertEqual((root/'opened.txt').read_text().splitlines(),[str(app/'index.html')]*3)

    def test_changed_archive_is_refused_before_existing_app_is_touched(self):
        with tempfile.TemporaryDirectory() as directory:
            root,app,html,raw,env=self.fixture(directory)
            (app/'index.html').write_bytes(b'local app to preserve')
            with (app/'COMET_Explorer.zip').open('ab') as f:f.write(b'changed bytes')
            result=self.run_launcher(root,env,'--refresh-app');self.assertNotEqual(result.returncode,0)
            self.assertEqual((app/'index.html').read_bytes(),b'local app to preserve')
            self.assertFalse((root/'opened.txt').exists())
            self.assertEqual(raw.read_text(),'private source bytes')

    def test_directory_cannot_be_opened_or_replaced_as_the_app(self):
        with tempfile.TemporaryDirectory() as directory:
            root,app,html,raw,env=self.fixture(directory)
            (app/'index.html').mkdir()
            result=self.run_launcher(root,env,'--refresh-app')
            self.assertNotEqual(result.returncode,0)
            self.assertIn('regular local HTML file',result.stdout)
            self.assertTrue((app/'index.html').is_dir())
            self.assertFalse((root/'opened.txt').exists())


if __name__=='__main__':unittest.main()
