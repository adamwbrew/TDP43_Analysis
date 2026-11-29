"""Saved app packaging/extraction never copies raw files or overwrites local HTML."""

from hashlib import sha256
import json
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import warnings
import zipfile

from scripts import build_app_bundle as bundle


class AppBundleTests(unittest.TestCase):
    HTML = b'<!doctype html><title>Saved Explorer</title><p>synthetic view</p>' * 20

    def saved_app(self, root):
        directory = Path(root) / 'outputs' / 'app'
        directory.mkdir(parents=True)
        (directory / 'index.html').write_bytes(self.HTML)
        return directory

    def fixture(self, root, members=None):
        directory = self.saved_app(root)
        archive = directory / bundle.ARCHIVE_NAME
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', UserWarning)
            with zipfile.ZipFile(archive, 'w') as handle:
                for name, data in members or [('index.html', self.HTML)]:
                    handle.writestr(name, data)
        manifest = {
            'schema_version': bundle.SCHEMA, 'archive': bundle.ARCHIVE_NAME,
            'archive_sha256': sha256(archive.read_bytes()).hexdigest(),
            'archive_bytes': archive.stat().st_size,
            'html': 'index.html', 'html_sha256': sha256(self.HTML).hexdigest(),
            'html_bytes': len(self.HTML), 'entries': ['index.html'],
            'raw_source_files_included': False,
        }
        (directory / bundle.MANIFEST_NAME).write_text(json.dumps(manifest))
        (directory / 'index.html').unlink()
        return directory, manifest

    def assert_no_partial_html(self, directory):
        self.assertFalse((directory / 'index.html').exists())
        self.assertEqual(list(directory.glob('.COMET-*')), [])

    def test_bundle_is_deterministic_exact_html_and_never_collects_adjacent_sources(self):
        with tempfile.TemporaryDirectory() as root:
            directory = self.saved_app(root)
            (directory / 'raw_object_results.csv').write_text('private raw measurements')
            (directory / 'source.ome.tiff').write_bytes(b'private microscopy')
            before = (directory / 'index.html').stat().st_mtime_ns
            first = bundle.build_bundle(root)
            raw_zip = (directory / bundle.ARCHIVE_NAME).read_bytes()
            with zipfile.ZipFile(directory / bundle.ARCHIVE_NAME) as archive:
                self.assertEqual(archive.namelist(), ['index.html'])
                self.assertEqual(archive.read('index.html'), self.HTML)
                self.assertEqual(archive.infolist()[0].date_time, (1980, 1, 1, 0, 0, 0))
                self.assertEqual(stat.S_IFMT(archive.infolist()[0].external_attr >> 16), stat.S_IFREG)
            self.assertEqual(first['html_sha256'], sha256(self.HTML).hexdigest())
            self.assertEqual(first['archive_sha256'], sha256(raw_zip).hexdigest())
            self.assertLess(first['archive_bytes'], bundle.MAX_ARCHIVE_BYTES)
            self.assertFalse(first['raw_source_files_included'])
            second = bundle.build_bundle(root)
            self.assertEqual(first, second)
            self.assertEqual(raw_zip, (directory / bundle.ARCHIVE_NAME).read_bytes())
            self.assertEqual((directory / 'index.html').stat().st_mtime_ns, before)
            self.assertEqual((directory / 'raw_object_results.csv').read_text(), 'private raw measurements')

    def test_verified_archive_extracts_atomically_and_repeated_calls_preserve_local_html(self):
        with tempfile.TemporaryDirectory() as root:
            directory, _ = self.fixture(root)
            html = bundle.ensure_app_html(directory)
            self.assertEqual(html.read_bytes(), self.HTML)
            self.assertEqual(list(directory.glob('.COMET-*')), [])
            html.write_bytes(b'newer local saved app')
            (directory / bundle.ARCHIVE_NAME).write_bytes(b'broken or stale archive')
            (directory / bundle.MANIFEST_NAME).unlink()
            self.assertEqual(bundle.ensure_app_html(directory), html)
            self.assertEqual(html.read_bytes(), b'newer local saved app')

    def test_missing_manifest_does_not_extract_an_unverified_bundle(self):
        with tempfile.TemporaryDirectory() as root:
            directory, _ = self.fixture(root)
            (directory / bundle.MANIFEST_NAME).unlink()
            with self.assertRaisesRegex(FileNotFoundError, 'manifest is missing'):
                bundle.ensure_app_html(directory)
            self.assert_no_partial_html(directory)

    def test_changed_archive_hash_or_html_hash_is_rejected_without_partial_output(self):
        for change in ['archive', 'html']:
            with self.subTest(change=change), tempfile.TemporaryDirectory() as root:
                directory, manifest = self.fixture(root)
                if change == 'archive':
                    path = directory / bundle.ARCHIVE_NAME
                    path.write_bytes(path.read_bytes() + b'changed download')
                else:
                    manifest['html_sha256'] = '0' * 64
                    (directory / bundle.MANIFEST_NAME).write_text(json.dumps(manifest))
                with self.assertRaisesRegex(bundle.AppBundleError, 'hash|size'):
                    bundle.ensure_app_html(directory)
                self.assert_no_partial_html(directory)

    def test_raw_members_duplicate_names_and_traversal_paths_are_rejected(self):
        cases = [
            [('index.html', self.HTML), ('raw.csv', b'private raw')],
            [('index.html', self.HTML), ('index.html', self.HTML)],
            [('../index.html', self.HTML)], [('/index.html', self.HTML)],
            [('subdir/index.html', self.HTML)], [('..\\index.html', self.HTML)],
        ]
        for members in cases:
            with self.subTest(members=[str(m[0]) for m in members]), tempfile.TemporaryDirectory() as root:
                directory, _ = self.fixture(root, members)
                with self.assertRaisesRegex(bundle.AppBundleError, 'only index.html'):
                    bundle.ensure_app_html(directory)
                self.assert_no_partial_html(directory)
                self.assertFalse((directory.parent / 'index.html').exists())

    def test_symlink_and_directory_members_are_rejected(self):
        for mode in (stat.S_IFLNK, stat.S_IFDIR):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as root:
                info = zipfile.ZipInfo('index.html')
                info.create_system = 3
                info.external_attr = (mode | 0o644) << 16
                directory, _ = self.fixture(root, [(info, self.HTML)])
                with self.assertRaisesRegex(bundle.AppBundleError, 'regular file'):
                    bundle.ensure_app_html(directory)
                self.assert_no_partial_html(directory)

    def test_manifest_size_bounds_and_malformed_zip_fail_closed(self):
        with tempfile.TemporaryDirectory() as root:
            directory, manifest = self.fixture(root)
            manifest['html_bytes'] = bundle.MAX_HTML_BYTES + 1
            (directory / bundle.MANIFEST_NAME).write_text(json.dumps(manifest))
            with self.assertRaisesRegex(bundle.AppBundleError, 'html_bytes'):
                bundle.ensure_app_html(directory)
            self.assert_no_partial_html(directory)
        with tempfile.TemporaryDirectory() as root:
            directory, manifest = self.fixture(root)
            (directory / bundle.ARCHIVE_NAME).write_bytes(b'not a zip archive')
            manifest['archive_bytes'] = (directory / bundle.ARCHIVE_NAME).stat().st_size
            manifest['archive_sha256'] = bundle.file_sha256(directory / bundle.ARCHIVE_NAME)
            (directory / bundle.MANIFEST_NAME).write_text(json.dumps(manifest))
            with self.assertRaisesRegex(bundle.AppBundleError, 'could not be read safely'):
                bundle.ensure_app_html(directory)
            self.assert_no_partial_html(directory)

    def test_archive_size_limit_is_strict_and_failed_build_preserves_previous_bundle(self):
        with tempfile.TemporaryDirectory() as root:
            directory = self.saved_app(root)
            bundle.build_bundle(root)
            previous = (directory / bundle.ARCHIVE_NAME).read_bytes()
            old_manifest = (directory / bundle.MANIFEST_NAME).read_bytes()
            with patch.object(bundle, 'MAX_ARCHIVE_BYTES', len(previous)):
                with self.assertRaisesRegex(bundle.AppBundleError, 'smaller than 100 MiB'):
                    bundle.build_bundle(root)
            self.assertEqual((directory / bundle.ARCHIVE_NAME).read_bytes(), previous)
            self.assertEqual((directory / bundle.MANIFEST_NAME).read_bytes(), old_manifest)
            self.assertEqual((directory / 'index.html').read_bytes(), self.HTML)
            self.assertEqual(list(directory.glob('.COMET-*')), [])

    def test_changed_source_or_download_during_work_is_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            directory = self.saved_app(root)
            original = sha256(self.HTML).hexdigest()
            with patch.object(bundle, 'file_sha256', side_effect=[original, 'f' * 64]):
                with self.assertRaisesRegex(bundle.AppBundleError, 'HTML changed'):
                    bundle.build_bundle(root)
            self.assertFalse((directory / bundle.ARCHIVE_NAME).exists())
            self.assertEqual((directory / 'index.html').read_bytes(), self.HTML)
            self.assertEqual(list(directory.glob('.COMET-*')), [])
        with tempfile.TemporaryDirectory() as root:
            directory, manifest = self.fixture(root)
            with patch.object(bundle, 'file_sha256', side_effect=[manifest['archive_sha256'], 'f' * 64]):
                with self.assertRaisesRegex(bundle.AppBundleError, 'changed during extraction'):
                    bundle.ensure_app_html(directory)
            self.assert_no_partial_html(directory)

    def test_concurrently_created_html_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as root:
            directory, _ = self.fixture(root)
            def another_writer(source, target):
                Path(target).write_bytes(b'concurrent local app')
                raise FileExistsError('another app appeared')
            with patch.object(bundle.os, 'link', side_effect=another_writer):
                html = bundle.ensure_app_html(directory)
            self.assertEqual(html.read_bytes(), b'concurrent local app')
            self.assertEqual(list(directory.glob('.COMET-*')), [])

    def test_explicit_refresh_validates_first_and_backs_up_previous_local_app(self):
        with tempfile.TemporaryDirectory() as root:
            directory, _ = self.fixture(root)
            html = directory / 'index.html'
            html.write_bytes(b'previous local app')
            result = bundle.refresh_app_html(directory)
            self.assertEqual(html.read_bytes(), self.HTML)
            self.assertEqual(Path(result['backup']).read_bytes(), b'previous local app')
            self.assertTrue(Path(result['backup']).name.startswith('index.before-refresh-'))
            self.assertEqual(result['html_sha256'], sha256(self.HTML).hexdigest())
            self.assertEqual(list(directory.glob('.COMET-*')), [])
            self.assertIsNone(bundle.refresh_app_html(directory)['backup'],
                              'An identical refresh does not create redundant backups')

    def test_failed_refresh_leaves_previous_local_app_and_no_incomplete_backup(self):
        with tempfile.TemporaryDirectory() as root:
            directory, manifest = self.fixture(root)
            html = directory / 'index.html'
            html.write_bytes(b'preserve this local app')
            manifest['html_sha256'] = '0' * 64
            (directory / bundle.MANIFEST_NAME).write_text(json.dumps(manifest))
            with self.assertRaisesRegex(bundle.AppBundleError, 'HTML hash'):
                bundle.refresh_app_html(directory)
            self.assertEqual(html.read_bytes(), b'preserve this local app')
            self.assertEqual(list(directory.glob('index.before-refresh-*')), [])
            self.assertEqual(list(directory.glob('.COMET-*')), [])

    def test_refresh_cli_and_launcher_help_need_only_standard_library(self):
        with tempfile.TemporaryDirectory() as root:
            directory, _ = self.fixture(root)
            (directory / 'index.html').write_bytes(b'old app')
            checked = subprocess.run([sys.executable, '-S', str(Path(bundle.__file__)),
                                      '--project-root', root, '--refresh'],
                                     capture_output=True, text=True, timeout=10)
            self.assertEqual(checked.returncode, 0, checked.stdout + checked.stderr)
            result = json.loads(checked.stdout)
            self.assertEqual(Path(result['backup']).read_bytes(), b'old app')
            self.assertEqual((directory / 'index.html').read_bytes(), self.HTML)
            checked = subprocess.run([sys.executable, '-S',
                                      str(Path(bundle.__file__).with_name('serve_app.py')), '--help'],
                                     capture_output=True, text=True, timeout=10)
            self.assertEqual(checked.returncode, 0, checked.stdout + checked.stderr)


if __name__ == '__main__':
    unittest.main()
