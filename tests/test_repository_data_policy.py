"""Exercise the actual Git ignore policy without needing private study inputs."""

from fnmatch import fnmatchcase
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


def usable_git():
    """The system Git on some Macs needs an unrelated Xcode licence first."""
    candidates = [shutil.which('git'), '/usr/local/bin/git', '/opt/homebrew/bin/git']
    for candidate in dict.fromkeys(value for value in candidates if value):
        try:
            result = subprocess.run([candidate, '--version'], capture_output=True,
                                    text=True, timeout=10)
        except (OSError, subprocess.TimeoutExpired):
            continue
        if result.returncode == 0:
            return candidate
    return None


class RepositoryDataPolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.git = usable_git()
        if not cls.git:
            raise unittest.SkipTest('A working Git executable is needed to check its actual ignore rules')

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='comet-ignore-policy-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.env = {**os.environ, 'GIT_CONFIG_NOSYSTEM': '1',
                    'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_TERMINAL_PROMPT': '0'}
        subprocess.run([self.git, 'init', '--quiet', str(self.root)],
                       env=self.env, capture_output=True, check=True, timeout=10)
        shutil.copyfile(ROOT / '.gitignore', self.root / '.gitignore')

    def ignored(self, paths):
        # NUL delimiters preserve filenames containing spaces. Hypothetical
        # paths suffice: no numerical exports, image files or large ZIPs exist.
        result = subprocess.run(
            [self.git, '-C', str(self.root), 'check-ignore', '--no-index', '-z', '--stdin'],
            input=('\0'.join(paths) + '\0').encode(), capture_output=True,
            env=self.env, timeout=10,
        )
        self.assertIn(result.returncode, (0, 1), result.stderr.decode(errors='replace'))
        return set(result.stdout.decode().rstrip('\0').split('\0')) if result.stdout else set()

    def test_known_input_folders_are_private_including_nested_and_renamed_inputs(self):
        paths = [
            'data/drive_import_example/Data/marker/export.csv',
            'data/download_manifest.json',
            'data/source_archive.zip',
            'data/channel_preview.png',
            'Initial Data/renamed_measurements.csv',
            'entire Chat dataset/renamed_measurements.csv',
            'nested/data/any_export_name.csv',
            'nested/Initial Data/another_export.csv',
            'nested/entire Chat dataset/another_export.csv',
        ]
        self.assertEqual(self.ignored(paths), set(paths))

    def test_raw_export_names_microscopy_instructions_and_source_archives_are_private(self):
        paths = [
            'standalone_object_results.csv',
            'outside_inputs/export_object_results.csv',
            'outside_inputs/export_object_results.csv.gz',
            'outside_inputs/export_object_results.csv.zip',
            'outside_inputs/specimen.ome.tif',
            'outside_inputs/specimen.ome.tiff',
            'outside_inputs/specimen.tif',
            'outside_inputs/specimen.tiff',
            'outside_inputs/specimen.TIF',
            'outside_inputs/specimen.TIFF',
            *['outside_inputs/specimen.' + extension
              for extension in ('czi', 'nd2', 'vsi', 'svs', 'ims', 'lif')],
            'outside_inputs/specimen.ome.zarr/0/0',
            'outside_inputs/scientist_instructions.pdf',
            'outside_inputs/scientist_instructions.PDF',
            *['outside_inputs/source_archive.' + extension
              for extension in ('zip', '7z', 'rar', 'tar', 'tar.gz', 'tgz')],
            # A derived-run allowance must never override a raw-export rule.
            'outputs/section_means/20261129T201735593351Z_ab4d15ecc15b/raw_object_results.csv',
            'outputs/multimarker/20261129T200703511341Z_f0da19053fbe/raw_object_results.csv.gz',
        ]
        self.assertEqual(self.ignored(paths), set(paths))

    def test_published_derived_bundle_metadata_and_selected_results_remain_allowed(self):
        allowed = [
            'outputs/app/COMET_Explorer.zip',
            'outputs/app/bundle_manifest.json',
            'metadata/selected_section_metadata.csv',
            'metadata/input_manifest.csv',
            'analysis/derived_summary.csv',
            'tests/fixtures/synthetic_objects.csv',
            'outputs/section_means/20261129T201735593351Z_ab4d15ecc15b/resolution_100/hk1_bins.csv',
            'outputs/calculation_functions/20261129T201808293772Z_d69e4e608771/summary.csv',
            'outputs/multimarker/20261129T200703511341Z_f0da19053fbe/section_association_summary.csv',
            'outputs/multimarker_report/20261129T201952415663Z_04e639a3d5e1/tables/condition_marker_summary.csv',
        ]
        self.assertEqual(self.ignored(allowed), set(),
                         'Raw-data protection must not silently ban every CSV or approved derived result')

    def test_loose_html_and_unselected_generated_artifacts_stay_local(self):
        paths = [
            'outputs/app/index.html',
            'outputs/app/index-local.html',
            'outputs/app/COMET_Explorer_old.zip',
            'outputs/multimarker/unselected-run/dataset.json.gz',
            'outputs/section_means/unselected-run/summary.csv',
            'outputs/object_geometry/unselected-run/geometry.json.gz',
        ]
        self.assertEqual(self.ignored(paths), set(paths))

    def test_publication_index_contains_no_raw_inputs_or_oversized_git_blobs(self):
        # Staging copies and an ordinary pre-publication working tree may not
        # yet have this release layout. Inspect the real index only once its
        # approved bundle is tracked and the oversized loose HTML is untracked.
        probe = subprocess.run([self.git, '-C', str(ROOT), 'rev-parse', '--is-inside-work-tree'],
                               capture_output=True, text=True, env=self.env, timeout=10)
        if probe.returncode != 0 or probe.stdout.strip() != 'true':
            self.skipTest('No Git index in this staging workspace')
        listing = subprocess.run([self.git, '-C', str(ROOT), 'ls-files', '-z'],
                                 capture_output=True, check=True, env=self.env, timeout=10)
        paths = set(listing.stdout.decode().rstrip('\0').split('\0'))
        if 'outputs/app/COMET_Explorer.zip' not in paths or 'outputs/app/index.html' in paths:
            self.skipTest('Publication bundle layout is not staged in this checkout yet')
        suffixes = ('.tif', '.tiff', '.czi', '.nd2', '.vsi', '.svs', '.ims', '.lif',
                    '.pdf', '.7z', '.rar', '.tar', '.tar.gz', '.tgz')
        raw = []
        for path in paths:
            lower = path.lower()
            if (any(part in ('data', 'initial data', 'entire chat dataset') for part in lower.split('/'))
                    or any(fnmatchcase(lower, '*' + ending) for ending in (
                        '_object_results.csv', '_object_results.csv.gz', '_object_results.csv.zip'))
                    or lower.endswith(suffixes)
                    or (lower.endswith('.zip') and path != 'outputs/app/COMET_Explorer.zip')
                    or '.ome.zarr/' in lower):
                raw.append(path)
        self.assertEqual(raw, [], 'Private source files must not enter the publication index')
        objects = subprocess.run([self.git, '-C', str(ROOT), 'ls-files', '--stage', '-z'],
                                 capture_output=True, check=True, env=self.env, timeout=10)
        sha_paths = {}
        for entry in objects.stdout.decode().rstrip('\0').split('\0'):
            metadata, path = entry.split('\t', 1)
            sha_paths.setdefault(metadata.split()[1], []).append(path)
        sizes = subprocess.run([self.git, '-C', str(ROOT), 'cat-file', '--batch-check=%(objectname) %(objectsize)'],
                               input='\n'.join(sha_paths) + '\n', text=True,
                               capture_output=True, check=True, env=self.env, timeout=30)
        too_large = [(sha_paths[line.split()[0]], int(line.split()[1]))
                     for line in sizes.stdout.splitlines() if int(line.split()[1]) >= 100 * 1024 * 1024]
        self.assertEqual(too_large, [], 'Regular Git files must stay below the 100 MiB publication limit')


if __name__ == '__main__':
    unittest.main()
