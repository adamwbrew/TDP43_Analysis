#!/usr/bin/env python3
"""Package the saved offline Explorer; extract it without analysis dependencies.

The bundle contains exactly ``index.html``. It never collects a directory or
source measurements. SHA-256 records detect an incomplete or changed download.
"""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import stat
import tempfile
import zipfile


ROOT = Path(__file__).resolve().parents[1]
ARCHIVE_NAME = 'COMET_Explorer.zip'
MANIFEST_NAME = 'bundle_manifest.json'
HTML_NAME = 'index.html'
SCHEMA = 'comet-offline-app-bundle-v1'
MAX_ARCHIVE_BYTES = 100 * 1024 * 1024
MAX_HTML_BYTES = 1024 * 1024 * 1024
CHUNK_BYTES = 1024 * 1024


class AppBundleError(ValueError):
    """A saved bundle is unsafe, incomplete or inconsistent with its manifest."""


def file_sha256(path):
    digest = sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(CHUNK_BYTES), b''):
            digest.update(chunk)
    return digest.hexdigest()


def _temporary(directory, suffix):
    handle = tempfile.NamedTemporaryFile(prefix='.COMET-', suffix=suffix,
                                         dir=directory, delete=False)
    handle.close()
    return Path(handle.name)


def _regular(path):
    return path.is_file() and not path.is_symlink()


def _member(archive, html_bytes):
    infos = archive.infolist()
    if len(infos) != 1 or infos[0].filename != HTML_NAME or infos[0].orig_filename != HTML_NAME:
        raise AppBundleError('The Explorer bundle must contain only index.html; other files and paths are refused.')
    info = infos[0]
    kind = stat.S_IFMT(info.external_attr >> 16)
    if info.is_dir() or kind not in (0, stat.S_IFREG):
        raise AppBundleError('The Explorer HTML must be a regular file, not a symbolic link or directory.')
    if info.flag_bits & 1:
        raise AppBundleError('Encrypted Explorer bundles are unsupported.')
    if info.compress_type not in (zipfile.ZIP_DEFLATED, zipfile.ZIP_STORED):
        raise AppBundleError('Unsupported Explorer bundle compression.')
    if info.file_size != html_bytes or not 0 < info.file_size <= MAX_HTML_BYTES:
        raise AppBundleError('The Explorer HTML size does not match its manifest or exceeds the safety limit.')
    return info


def _read_member(archive, info, expected_bytes, destination=None):
    digest = sha256()
    length = 0
    with archive.open(info, 'r') as stream:
        for chunk in iter(lambda: stream.read(CHUNK_BYTES), b''):
            length += len(chunk)
            if length > expected_bytes or length > MAX_HTML_BYTES:
                raise AppBundleError('The decompressed Explorer exceeds its recorded size.')
            digest.update(chunk)
            if destination is not None:
                destination.write(chunk)
    if length != expected_bytes:
        raise AppBundleError('The Explorer HTML download is incomplete.')
    return digest.hexdigest()


def build_bundle(project_root=ROOT):
    """Write a deterministic one-file ZIP and verify its exact HTML contents."""
    directory = Path(project_root) / 'outputs' / 'app'
    html = directory / HTML_NAME
    if not _regular(html):
        raise FileNotFoundError('Build the saved app first: %s' % html)
    html_bytes = html.stat().st_size
    if not 0 < html_bytes <= MAX_HTML_BYTES:
        raise AppBundleError('The saved HTML is empty or larger than the 1 GiB bundle limit.')
    original_hash = file_sha256(html)
    temporary = _temporary(directory, '.zip')
    manifest_temp = None
    try:
        info = zipfile.ZipInfo(HTML_NAME, date_time=(1980, 1, 1, 0, 0, 0))
        info.create_system = 3
        info.external_attr = (stat.S_IFREG | 0o644) << 16
        info.compress_type = zipfile.ZIP_DEFLATED
        info.file_size = html_bytes
        with zipfile.ZipFile(temporary, 'w', compression=zipfile.ZIP_DEFLATED,
                             compresslevel=6, allowZip64=True) as archive:
            with archive.open(info, 'w') as output, html.open('rb') as source:
                for chunk in iter(lambda: source.read(CHUNK_BYTES), b''):
                    output.write(chunk)
        archive_bytes = temporary.stat().st_size
        if not archive_bytes < MAX_ARCHIVE_BYTES:
            raise AppBundleError('The compressed Explorer must be smaller than 100 MiB for normal GitHub storage.')
        with zipfile.ZipFile(temporary, 'r') as archive:
            entry = _member(archive, html_bytes)
            member_hash = _read_member(archive, entry, html_bytes)
        if member_hash != original_hash or file_sha256(html) != original_hash:
            raise AppBundleError('The saved HTML changed while its bundle was being built.')
        manifest = {
            'schema_version': SCHEMA,
            'archive': ARCHIVE_NAME,
            'archive_sha256': file_sha256(temporary),
            'archive_bytes': archive_bytes,
            'html': HTML_NAME,
            'html_sha256': original_hash,
            'html_bytes': html_bytes,
            'entries': [HTML_NAME],
            'raw_source_files_included': False,
        }
        manifest_temp = _temporary(directory, '.json')
        manifest_temp.write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
        os.replace(temporary, directory / ARCHIVE_NAME)
        os.replace(manifest_temp, directory / MANIFEST_NAME)
        return manifest
    finally:
        temporary.unlink(missing_ok=True)
        if manifest_temp is not None:
            manifest_temp.unlink(missing_ok=True)


def _manifest(directory):
    path = directory / MANIFEST_NAME
    if not _regular(path):
        raise FileNotFoundError('The Explorer bundle manifest is missing: %s' % path)
    try:
        value = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise AppBundleError('The Explorer bundle manifest could not be read.') from error
    if not isinstance(value, dict) or value.get('schema_version') != SCHEMA:
        raise AppBundleError('The Explorer bundle manifest version is unsupported.')
    if value.get('archive') != ARCHIVE_NAME or value.get('html') != HTML_NAME or value.get('entries') != [HTML_NAME]:
        raise AppBundleError('The Explorer manifest must name only the saved index.html bundle.')
    for key, maximum, inclusive in (('archive_bytes', MAX_ARCHIVE_BYTES, False),
                                     ('html_bytes', MAX_HTML_BYTES, True)):
        n = value.get(key)
        if type(n) is not int or n <= 0 or (n > maximum if inclusive else n >= maximum):
            raise AppBundleError('The Explorer manifest contains an invalid %s value.' % key)
    for key in ('archive_sha256', 'html_sha256'):
        if not isinstance(value.get(key), str) or not re.fullmatch(r'[0-9a-f]{64}', value[key]):
            raise AppBundleError('The Explorer manifest contains an invalid %s value.' % key)
    return value


def _install_html(directory, *, refresh=False):
    directory = Path(directory)
    html = directory / HTML_NAME
    if html.exists() or html.is_symlink():
        if not _regular(html):
            raise AppBundleError('The existing Explorer index is not a regular file; it was left unchanged.')
        if not refresh:
            return html, None
    archive_path = directory / ARCHIVE_NAME
    if not _regular(archive_path):
        raise FileNotFoundError('The saved Explorer archive is missing: %s' % archive_path)
    manifest = _manifest(directory)
    if archive_path.stat().st_size != manifest['archive_bytes'] or file_sha256(archive_path) != manifest['archive_sha256']:
        raise AppBundleError('The Explorer archive hash or size does not match bundle_manifest.json. Download both files again.')
    temporary = _temporary(directory, '.html')
    backup = None
    completed = False
    try:
        try:
            with zipfile.ZipFile(archive_path, 'r') as archive, temporary.open('wb') as output:
                info = _member(archive, manifest['html_bytes'])
                actual_hash = _read_member(archive, info, manifest['html_bytes'], output)
                output.flush()
                os.fsync(output.fileno())
        except (OSError, RuntimeError, zipfile.BadZipFile) as error:
            raise AppBundleError('The Explorer archive could not be read safely: %s' % error) from error
        if actual_hash != manifest['html_sha256']:
            raise AppBundleError('The Explorer HTML hash does not match its manifest.')
        if file_sha256(archive_path) != manifest['archive_sha256']:
            raise AppBundleError('The Explorer archive changed during extraction.')
        if refresh and (html.exists() or html.is_symlink()):
            if not _regular(html):
                raise AppBundleError('The existing Explorer index is not a regular file; it was left unchanged.')
            previous_hash = file_sha256(html)
            if previous_hash == manifest['html_sha256']:
                return html, None
            # A refresh is explicit. First retain an independent, verified copy
            # of the previous local app, then replace the index in one operation.
            with tempfile.NamedTemporaryFile(prefix='index.before-refresh-', suffix='.html',
                                             dir=directory, delete=False) as handle:
                backup = Path(handle.name)
            shutil.copy2(html, backup)
            if file_sha256(backup) != previous_hash or file_sha256(html) != previous_hash:
                raise AppBundleError('The local Explorer changed during refresh; it was not replaced.')
            os.replace(temporary, html)
        else:
            try:
                os.link(temporary, html)
            except FileExistsError:
                if not _regular(html):
                    raise AppBundleError('A non-file Explorer index appeared during extraction; nothing was overwritten.')
        completed = True
        return html, backup
    finally:
        temporary.unlink(missing_ok=True)
        if backup is not None and not completed:
            backup.unlink(missing_ok=True)


def ensure_app_html(directory):
    """Return existing HTML unchanged, or safely expand a verified saved bundle.

    Extraction uses a temporary file and atomic, exclusive hard-link creation.
    An existing or concurrently created local HTML is never replaced.
    """
    return _install_html(directory)[0]


def refresh_app_html(directory):
    """Explicitly install a verified update, backing up any different local HTML."""
    html, backup = _install_html(directory, refresh=True)
    return {'html': str(html), 'backup': str(backup) if backup else None,
            'html_sha256': file_sha256(html), 'status': 'ready'}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project-root', type=Path, default=ROOT)
    parser.add_argument('--refresh', action='store_true',
                        help='Verify the saved bundle and update local HTML, keeping a backup')
    args = parser.parse_args(argv)
    try:
        manifest = (refresh_app_html(args.project_root / 'outputs' / 'app')
                    if args.refresh else build_bundle(args.project_root))
    except (OSError, AppBundleError, zipfile.BadZipFile) as error:
        action = 'refresh' if args.refresh else 'package'
        parser.exit(1, 'Could not %s the saved Explorer: %s\n' % (action, error))
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
