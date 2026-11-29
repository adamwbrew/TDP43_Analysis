"""Verified, immutable multi-marker intake; no new alignment or animal assignment.

PLA are linked only by exact measured keys within a hash-anchored section.
Colliding keys remain available as independent panel observations, but cannot
supply joint-marker flags. Partner detections are streamed into sparse grids;
their tens of millions of rows never become browser point payloads.
"""
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import csv
import gzip
import json
import re
import shutil
import tempfile
import time

import numpy as np
import pandas as pd

from .manifest import sha256_file

KEY_COLUMNS = ['XMin', 'XMax', 'YMin', 'YMax', 'Area (µm²)',
               'Average Intensity', 'Minimum Diameter (µm)',
               'Maximum Diameter (µm)', 'Median Diameter (µm)']
PLA_CLASS = 'PLA - TRITC_E1'
LABELS = {'chat': 'ChAT', 'dapi': 'DAPI', 'gad1': 'GAD1', 'gad65_67': 'GAD65/67',
          'gfap': 'GFAP', 'iba1': 'Iba1', 'map2': 'MAP2', 'ndufs1': 'NDUFS1',
          'neun': 'NeuN', 'pv': 'PV', 'sdha': 'SDHA', 'cfos': 'cFos',
          'ptdp43': 'pTDP43', 'vglut2': 'VGLUT2', 'vglut3': 'VGLUT3'}


def _saved(root, location):
    pointer = Path(root) / location / 'latest_run.json'
    meta = json.loads(pointer.read_text())
    recorded = Path(meta['run_directory'])
    local = pointer.parent / recorded.name / meta['payload_file']
    return local if local.is_file() else recorded / meta['payload_file']


def image_basename(value):
    return str(value).replace('\\', '/').rsplit('/', 1)[-1]


def exact_key_indices(reference, candidate):
    """Return canonical indices, -1 for collisions; reject any population change.

    Counts are compared as exact tuple multisets, not hash approximations.
    Every duplicated reference-key row is quarantined, even when values happen
    to agree in one marker. Object Id is deliberately absent from this key.
    """
    ref = [tuple(v) for v in np.asarray(reference, dtype=float)]
    other = [tuple(v) for v in np.asarray(candidate, dtype=float)]
    if not np.isfinite(reference).all() or not np.isfinite(candidate).all():
        raise ValueError('Exact linkage requires finite measured key values')
    counts = Counter(ref)
    if counts != Counter(other):
        raise ValueError('PLA measured populations differ; no approximate join permitted')
    lookup = {v: i for i, v in enumerate(ref) if counts[v] == 1}
    return np.asarray([lookup.get(v, -1) for v in other], dtype=np.int64)


def is_exact_subset(smaller, larger):
    small = Counter(map(tuple, np.asarray(smaller, dtype=float)))
    large = Counter(map(tuple, np.asarray(larger, dtype=float)))
    return all(n <= large.get(k, 0) for k, n in small.items())


def clean_vector(values, flag=False):
    values = np.asarray(values, dtype=float)
    valid = np.isfinite(values) & ((values == 0) | (values == 1) if flag else values >= 0)
    return [int(v) if flag else float(v) if ok else None
            for v, ok in zip(values, valid)] if flag and valid.all() else [
                (int(v) if flag else float(v)) if ok else None for v, ok in zip(values, valid)]


def overlap_check(area, overlap, percent):
    """Check exported percentages only where a positive object area defines them."""
    a, o, p = (np.asarray(v, dtype=float) for v in (area, overlap, percent))
    finite = np.isfinite(a) & np.isfinite(o) & np.isfinite(p)
    test = finite & (a > 0) & (o >= 0) & (p >= 0)
    mismatch = test & ~np.isclose(p, 100 * np.divide(o, a, out=np.zeros_like(o), where=a > 0),
                                  rtol=2e-6, atol=2e-4)
    return {'tested': int(test.sum()), 'mismatch': int(mismatch.sum()),
            'nonpositive_area': int((finite & (a <= 0)).sum()),
            'outside_bounds': int((finite & ((o < 0) | (o > a + 1e-6) | (p < 0) | (p > 100.0002))).sum()),
            'nonfinite': int((~finite).sum()), 'absolute_tolerance_percentage_points': 0.0002}


def sparse_partner_accumulator(size):
    return {k: np.zeros(size, dtype=float) for k in
            ['count', 'associated_count', 'area_sum', 'intensity_sum',
             'bad_area', 'bad_intensity', 'bad_flag']}


def accumulate_partners(acc, rows, matrix, grid):
    if not len(rows):
        return
    x = (rows.XMin.to_numpy(float) + rows.XMax.to_numpy(float)) / 2
    y = (rows.YMin.to_numpy(float) + rows.YMax.to_numpy(float)) / 2
    xy = np.column_stack((x, y, np.ones(len(x)))) @ np.asarray(matrix, float).T
    xe, ye = np.asarray(grid['x_edges']), np.asarray(grid['y_edges'])
    nx, ny = len(xe)-1, len(ye)-1
    ix = np.searchsorted(xe, xy[:, 0], side='right')-1
    iy = np.searchsorted(ye, xy[:, 1], side='right')-1
    ix[xy[:, 0] == xe[-1]] = nx-1
    iy[xy[:, 1] == ye[-1]] = ny-1
    if not np.isfinite(xy).all() or ((ix < 0) | (ix >= nx) | (iy < 0) | (iy >= ny)).any():
        raise ValueError('Partner midpoint outside recorded grid; never clip or discard')
    b = iy * nx + ix
    add = lambda key, mask, weights=None: acc[key].__iadd__(np.bincount(
        b[mask], weights=weights[mask] if weights is not None else None, minlength=nx*ny))
    all_rows = np.ones(len(rows), dtype=bool)
    add('count', all_rows)
    flag = rows['PLA - TRITC_E1 present'].to_numpy(float)
    good_flag = np.isfinite(flag) & np.isin(flag, [0, 1])
    add('associated_count', good_flag & (flag == 1))
    add('bad_flag', ~good_flag)
    for col, total, bad in [('Area (µm²)', 'area_sum', 'bad_area'),
                            ('Average Intensity', 'intensity_sum', 'bad_intensity')]:
        values = rows[col].to_numpy(float)
        good = np.isfinite(values) & (values >= 0)
        add(total, good, values)
        add(bad, ~good)


def sparse_partners(acc):
    indices = np.flatnonzero(acc['count'])
    integer = {'count', 'associated_count', 'bad_area', 'bad_intensity', 'bad_flag'}
    return {'indices': indices.tolist(), **{k: v[indices].astype(int if k in integer else float).tolist()
            for k, v in acc.items()}, 'total_count': int(acc['count'].sum()), 'grid_width': 100,
            'absent_bin_policy': 'zero count/sums; means/fractions undefined without objects'}


def read_panel(path, specification, grid):
    """Stream one pairwise export; verify all source identities and object types."""
    with Path(path).open(encoding='utf-8-sig', newline='') as f:
        headers = next(csv.reader(f))
    flags = [c for c in headers if c.endswith(' present') and c != 'PLA - TRITC_E1 present']
    overlap = [c for c in headers if c.startswith('Area in ')]
    percent = [c for c in headers if c.startswith('% Area in ')]
    if len(headers) != 20 or len(set(headers)) != 20 or len(flags) != 1 or len(overlap) != 1 or len(percent) != 1:
        raise ValueError('Unexpected pairwise export schema: ' + str(path))
    required = KEY_COLUMNS + ['Object Id', 'Object Type', 'Image Location', 'Analysis Region',
                              'Algorithm Name', 'PLA - TRITC_E1 present', flags[0], overlap[0], percent[0]]
    nx, ny = len(grid['x_edges'])-1, len(grid['y_edges'])-1
    acc = sparse_partner_accumulator(nx*ny)
    pla, classes, algorithms, sources, regions = [], Counter(), set(), set(), set()
    rows = 0
    for chunk in pd.read_csv(path, usecols=required, chunksize=200000):
        rows += len(chunk)
        classes.update(chunk['Object Type'].value_counts().to_dict())
        algorithms.update(chunk['Algorithm Name'].unique())
        sources.update(map(image_basename, chunk['Image Location'].unique()))
        regions.update(chunk['Analysis Region'].unique())
        selected = chunk['Object Type'].eq(PLA_CLASS)
        pla.append(chunk.loc[selected, ['Object Id'] + KEY_COLUMNS + [flags[0], overlap[0], percent[0]]])
        accumulate_partners(acc, chunk.loc[~selected], specification['transform']['matrix'], grid)
    expected_source = specification['source']['filename'].split('_job')[0]
    if sources != {expected_source} or regions != {specification['source']['exported_analysis_region']}:
        raise ValueError('CSV contents do not match verified source-image/region anchor')
    if len(classes) != 2 or PLA_CLASS not in classes:
        raise ValueError('Exactly PLA and one separate partner object population required')
    partner_class = next(k for k in classes if k != PLA_CLASS)
    if flags[0] != partner_class + ' present':
        raise ValueError('Partner class and presence column do not agree')
    frame = pd.concat(pla, ignore_index=True)
    return frame, sparse_partners(acc), {'rows': rows, 'class_counts': dict(classes),
            'source_image': next(iter(sources)), 'analysis_region': next(iter(regions)),
            'algorithm': sorted(algorithms), 'marker_flag_column': flags[0],
            'overlap_area_column': overlap[0], 'overlap_percent_column': percent[0],
            'partner_class': partner_class, 'headers': headers}


def panel_attributes(frame, reference, points):
    keys = frame[KEY_COLUMNS].to_numpy(float)
    index = exact_key_indices(reference, keys)
    matched = index >= 0
    marker_col, overlap_col, percent_col = frame.columns[-3:]
    n = len(reference)
    fields = {}
    for field, col in [('flag', marker_col), ('overlap_area', overlap_col), ('overlap_percent', percent_col)]:
        values = [None] * n
        raw = clean_vector(frame[col], flag=field == 'flag')
        for i in np.flatnonzero(matched):
            values[index[i]] = raw[i]
        fields[field] = values
    unlinked = frame.loc[~matched]
    native = np.column_stack(((unlinked.XMin.to_numpy(float)+unlinked.XMax.to_numpy(float))/2,
                              (unlinked.YMin.to_numpy(float)+unlinked.YMax.to_numpy(float))/2))
    # Transform via the canonical midpoint itself, not any new fit. Equal keys
    # guarantee all duplicate rows share the same point/area/intensity values.
    lookup = {tuple(k): i for i, k in enumerate(reference)}
    uindex = [lookup[tuple(k)] for k in keys[~matched]]
    fields['unlinked'] = {
        'x': [points['x'][i] for i in uindex], 'y': [points['y'][i] for i in uindex],
        'native_x': native[:, 0].tolist(), 'native_y': native[:, 1].tolist(),
        'area': clean_vector(unlinked['Area (µm²)']),
        'intensity': clean_vector(unlinked['Average Intensity']),
        'nearest_neighbor_distance': [points['nearest_neighbor_distance'][i] for i in uindex],
        'flag': clean_vector(unlinked[marker_col], flag=True),
        'overlap_area': clean_vector(unlinked[overlap_col]),
        'overlap_percent': clean_vector(unlinked[percent_col]),
    }
    fields['linked_count'] = int(matched.sum())
    fields['unlinked_count'] = int((~matched).sum())
    fields['overlap_validation'] = overlap_check(frame['Area (µm²)'], frame[overlap_col], frame[percent_col])
    return fields


def acquisition_catalog(root):
    return {'scope': 'First acquisition collection only; no specimen pixels reviewed',
            'source_report': 'outputs/data_review_2026-11-29/source_metadata/20260515_173745_1_ZAbMVm_Ellie_PLA_05152026_1.pdf',
            'source_xml': 'outputs/data_review_2026-11-29/source_metadata/jobfile.xml',
            'large_images': {'collections': 3, 'displayed_size_each_GB': 141.35,
                             'pixel_review': False, 'drive_preview_status': 'too large to preview'},
            'physical_size_xy_metadata': 0.28, 'physical_size_explicit_unit': None,
            'export_coordinate_calibration_verified': False,
            'documented_extra_targets_without_numerical_exports': [
                'Calcineurin A', 'Hexokinase', 'GammaEnolase', 'Calbindin', 'Homer1bc',
                'G3BP1', 'PFKP', 'FOXP2', 'pCREB', 'VGLUT1', 'CTIP2', 'TDP43'],
            'channel_cycles': [
                {'page': p, 'cycle': c, 'fitc': f, 'cy5': y} for p, c, f, y in [
                    (2, 3, 'ChAt-50', 'Calcineurin A-500'), (3, 5, 'Hexokinase', 'SDHA'),
                    (3, 7, 'IBA1(gt)', 'NDUFS1'), (4, 9, 'GammaEnolase(GP)', 'Calbindin-400'),
                    (5, 11, 'Homer1bc', 'Parvalbumin'), (5, 13, 'G3BP1', 'PFKP'),
                    (6, 15, 'VGLUT2(GP)-500', 'GAD1'), (7, 17, 'Map2_1000', 'FOXP2-400'),
                    (7, 19, 'GFAP-2500', 'cfos'), (8, 21, None, 'pCREB'),
                    (8, 23, None, 'GAD65GAD67-300'), (9, 25, None, 'VGLUT3'),
                    (10, 27, None, 'VGLUT1-500'), (10, 29, None, 'CTIP2-400'),
                    (11, 31, None, 'pTDP43-1000'), (12, 33, 'NEUN', 'TDP43_1000')]]}


def build_multimarker(root, data_dir, progress=print):
    """Build one separate cache without changing any historical result pointer."""
    start = time.monotonic()
    root, data_dir = Path(root), Path(data_dir)
    cohort_path = root/'metadata/cohort_selection.json'
    cohort_bytes = cohort_path.read_bytes()
    cohort = json.loads(cohort_bytes)
    count_path = _saved(root, 'outputs/section_means')
    count_bytes = count_path.read_bytes()
    count = json.loads(count_bytes)
    feature_path = _saved(root, 'outputs/measurement_features')
    feature_bytes = feature_path.read_bytes()
    feature = json.loads(feature_bytes)
    if sha256(feature_bytes).hexdigest() != json.loads((feature_path.parent.parent/'latest_run.json').read_text())['payload_sha256']:
        raise ValueError('Historical feature payload hash differs')
    point_by_id = {p['section_id']: p for p in count['pla_points']}
    feature_by_id = {f['section_id']: f for f in feature['sections']}
    specs = cohort['sections']
    by_region = {s['source']['exported_analysis_region']: s for s in specs}
    if len(specs) != 12 or len(by_region) != 12:
        raise ValueError('Twelve uniquely resolved historical sections required')
    download = json.loads((data_dir.parent/'download_manifest.json').read_text())
    expected_hash = {v['file'].removeprefix('Data/'): v['sha256'] for v in download['files']}
    paths = sorted(data_dir.rglob('*.csv'))
    if len(paths) != len(expected_hash):
        raise ValueError('Download manifest and actual CSV counts differ')
    sections, refs = {}, {}
    grid = count['resolutions']['100']['grid']
    # Build the canonical nine-feature key from the byte-identical ChAT source.
    for spec in specs:
        sid = spec['section_id']
        p = data_dir/'Chat'/spec['source']['filename']
        digest = sha256_file(p)
        if digest != spec['source']['sha256'] or digest != expected_hash[str(p.relative_to(data_dir))]:
            raise ValueError('Canonical ChAT source hash differs from historical assignment authority')
        d = pd.read_csv(p, usecols=['Object Type', 'Object Id'] + KEY_COLUMNS)
        d = d[d['Object Type'].eq(PLA_CLASS)].reset_index(drop=True)
        points, features = point_by_id[sid], feature_by_id[sid]
        if list(d['Object Id'].astype(str)) != list(map(str, points['object_id'])):
            raise ValueError('Canonical PLA object order differs from unchanged point cache')
        refs[sid] = d[KEY_COLUMNS].to_numpy(float)
        if not np.array_equal(d['Area (µm²)'], features['area_um2']) or not np.array_equal(d['Average Intensity'], features['intensity']):
            raise ValueError('Canonical PLA measurements differ from historical feature cache')
        native_x = (d.XMin.to_numpy(float)+d.XMax.to_numpy(float))/2
        native_y = (d.YMin.to_numpy(float)+d.YMax.to_numpy(float))/2
        transformed = np.column_stack((native_x,native_y,np.ones(len(d)))) @ np.asarray(spec['transform']['matrix']).T
        if not np.array_equal(native_x, points['native_x']) or not np.array_equal(native_y, points['native_y']) or not np.array_equal(transformed[:, :2], np.column_stack((points['x'],points['y']))):
            raise ValueError('Canonical native/aligned midpoint provenance differs')
        counts = Counter(map(tuple, refs[sid]))
        eligible = [counts[tuple(k)] == 1 for k in refs[sid]]
        sections[sid] = {k: spec[k] for k in ['section_id', 'animal_id', 'condition', 'pla_type']}
        sections[sid].update({k: points[k] for k in ['x','y','native_x','native_y','object_id','source_row']})
        sections[sid].update({'area': features['area_um2'], 'intensity': features['intensity'],
            'nearest_neighbor_distance': features['nearest_neighbor_distance'], 'linked_eligible': eligible,
            'transform': spec['transform'], 'canonical_source_sha256': digest,
            'markers': {}, 'partners': {}})
        if sha256_file(p) != digest:
            raise ValueError('Canonical raw file changed during key extraction')
    registry, markers, selections, selected_keys = [], {}, {}, {}
    repeat_candidates = {('chat','4978'): '5403', ('vglut2','4991'): '5404'}
    for number, path in enumerate(paths, 1):
        marker = path.parent.name.lower()
        if marker not in LABELS:
            raise ValueError('Unregistered numerical panel: ' + marker)
        rel = str(path.relative_to(data_dir))
        digest = sha256_file(path)
        if digest != expected_hash.get(rel):
            raise ValueError('Downloaded raw file checksum differs: ' + rel)
        with path.open(newline='',encoding='utf-8-sig') as h:
            first = next(csv.DictReader(h))
        spec = by_region.get(first['Analysis Region'])
        if spec is None:
            raise ValueError('Analysis region has no existing physical-section assignment')
        sid = spec['section_id']
        frame, partner, metadata = read_panel(path, spec, grid)
        job_match = re.search(r'_job(\d+)', path.name)
        if not job_match:
            raise ValueError('Export job missing; it cannot replace specimen mapping')
        job = job_match[1]
        entry = {'panel_id': marker, 'panel_label': LABELS[marker], 'path': str(path),
                 'relative_path': rel, 'sha256': digest, 'bytes': path.stat().st_size,
                 'job': job, 'section_id': sid, 'animal_id': spec['animal_id'],
                 'condition': spec['condition'], 'pla_type': spec['pla_type'],
                 'transform': spec['transform']['matrix'], 'pla_count': len(frame), **metadata}
        if (marker, job) in repeat_candidates:
            if not is_exact_subset(frame[KEY_COLUMNS].to_numpy(float), refs[sid]):
                raise ValueError('Repeat candidate does not satisfy exact PLA subset audit')
            entry.update({'selected': False, 'status': 'overlapping_subset_audit_only',
                          'superseded_by_job': repeat_candidates[(marker, job)],
                          'exclusion_basis': 'Exact PLA multiset subset; retain completed counterpart once',
                          'reason_for_rerun': 'Historical interruption documented' if marker == 'chat' else 'Not established by numerical data'})
        else:
            if (marker, sid) in selections:
                raise ValueError('Multiple completed counterparts for one panel/section')
            attributes = panel_attributes(frame, refs[sid], sections[sid])
            if attributes['overlap_validation']['mismatch'] or attributes['overlap_validation']['outside_bounds']:
                raise ValueError('Export overlap percentage/bounds interpretation failed: ' + rel)
            sections[sid]['markers'][marker] = attributes
            sections[sid]['partners'][marker] = partner
            selections[(marker, sid)] = job
            selected_keys[(marker, sid)] = frame[KEY_COLUMNS].to_numpy(float)
            entry.update({'selected': True, 'status': 'completed_exact_population_match',
                          'linkage': {'unique_rows': attributes['linked_count'],
                                      'ambiguous_rows': attributes['unlinked_count']},
                          'overlap_validation': attributes['overlap_validation'],
                          'mapping_evidence': 'Hash-anchored ChAT assignment; exact row source-image/region and nine-feature PLA multiset'})
            markers.setdefault(marker, {'id': marker, 'label': LABELS[marker],
                'folder': path.parent.name, 'marker_flag_column': metadata['marker_flag_column'],
                'partner_class': metadata['partner_class'], 'overlap_area_column': metadata['overlap_area_column'],
                'overlap_percent_column': metadata['overlap_percent_column']})
        if sha256_file(path) != digest:
            raise ValueError('Raw input changed during extraction: ' + rel)
        registry.append(entry)
        if number % 12 == 0 or number == len(paths):
            progress(f'Validated {number}/{len(paths)} exports ({time.monotonic()-start:.1f}s)', flush=True)
    # Revalidate both exact subset relationships against the actual selected job.
    for entry in registry:
        if not entry['selected'] and selections.get((entry['panel_id'],entry['section_id'])) != entry['superseded_by_job']:
            raise ValueError('Subset audit does not identify the selected completed counterpart')
    if len(markers) != 15 or len(selections) != 180 or any(len(s['markers']) != 15 for s in sections.values()):
        raise ValueError('Complete 15-panel by 12-section matrix required')
    if cohort_path.read_bytes() != cohort_bytes or count_path.read_bytes() != count_bytes or feature_path.read_bytes() != feature_bytes:
        raise ValueError('Historical source metadata/cache changed during extraction')
    validation = {'status': 'completed', 'source_hashes_verified_before_after': True,
        'historical_chAT_hash_anchors_verified': True, 'exact_measured_PLA_population_all_selected': True,
        'native_aligned_coordinates_unchanged': True, 'fixed_transforms_unchanged': True,
        'canonical_pla_count': sum(len(s['x']) for s in sections.values()),
        'uniquely_linked_pla_count': sum(sum(s['linked_eligible']) for s in sections.values()),
        'ambiguous_pla_rows': sum(len(s['x'])-sum(s['linked_eligible']) for s in sections.values()),
        'raw_export_count': len(registry), 'selected_export_count': len(selections),
        'raw_rows_including_repeat_candidates': sum(r['rows'] for r in registry),
        'selected_export_rows': sum(r['rows'] for r in registry if r['selected']),
        'raw_inputs_modified': False, 'elapsed_seconds': round(time.monotonic()-start,3),
        'overlap_percent_validation_passed': True}
    payload = {'schema_version': 'comet-multimarker-v1', 'generated_utc': datetime.now(timezone.utc).isoformat(),
        'markers': sorted(markers.values(),key=lambda m:(m['id']!='chat',m['label'].lower())),
        'sections': list(sections.values()), 'grid100': grid, 'registry': registry, 'validation': validation,
        'display_domain': {arm:count['resolutions']['100']['arms'][arm]['displayable'] for arm in ['HK1','PFKP']},
        'acquisition_catalog': acquisition_catalog(root),
        'provenance': {'cohort_sha256':sha256(cohort_bytes).hexdigest(), 'count_payload_sha256':sha256(count_bytes).hexdigest(),
                       'feature_payload_sha256':sha256(feature_bytes).hexdigest(), 'source_code_sha256':sha256_file(Path(__file__))},
        'policy': {'biological_unit':'animal', 'animals_per_condition':3,'coverage_verified':False,
                   'joint_linkage':'Only unique nine-feature keys; ambiguous/unknown is not negative',
                   'single_panel_ambiguous':'Preserved separately in unlinked arrays, counted once',
                   'partners':'Sparse 100-unit midpoint-bin summaries; no interpolation or tissue inference',
                   'negative_or_nonfinite_attributes':'null; affected dependent metrics undefined'}}
    output=root/'outputs/multimarker';output.mkdir(parents=True,exist_ok=True)
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    with tempfile.TemporaryDirectory(prefix='.multimarker-',dir=output) as temporary:
        stage=Path(temporary)
        raw=json.dumps(payload,separators=(',',':'),allow_nan=False,ensure_ascii=False).encode()
        compressed=gzip.compress(raw,compresslevel=6,mtime=0)
        (stage/'dataset.json.gz').write_bytes(compressed)
        (stage/'validation.json').write_text(json.dumps(validation,indent=2)+'\n')
        (stage/'registry.json').write_text(json.dumps(registry,indent=2)+'\n')
        with (stage/'data_availability.csv').open('w',newline='') as f:
            w=csv.writer(f);w.writerow(['marker','section_id','animal_id','condition','pla_type','job','pla_count','partner_count','unique_linked_pla','ambiguous_pla'])
            for r in registry:
                if r['selected']:
                    w.writerow([r['panel_label'],r['section_id'],r['animal_id'],r['condition'],r['pla_type'],r['job'],r['pla_count'],
                        sum(r['class_counts'].values())-r['pla_count'],r['linkage']['unique_rows'],r['linkage']['ambiguous_rows']])
        destination=output/(stamp+'_'+sha256(compressed).hexdigest()[:12])
        shutil.move(str(stage),str(destination))
    pointer={'run_directory':str(destination),'payload_file':'dataset.json.gz','schema_version':payload['schema_version'],
             'payload_sha256':sha256(compressed).hexdigest(),'uncompressed_sha256':sha256(raw).hexdigest(),
             'compressed_bytes':len(compressed),'uncompressed_bytes':len(raw),'validation':validation}
    (output/'latest_run.json').write_text(json.dumps(pointer,indent=2)+'\n')
    return destination


def load_multimarker(root):
    pointer=Path(root)/'outputs/multimarker/latest_run.json'
    if not pointer.is_file():
        return None
    metadata=json.loads(pointer.read_text())
    recorded=Path(metadata['run_directory'])
    local=pointer.parent/recorded.name/metadata['payload_file']
    source=local if local.is_file() else recorded/metadata['payload_file']
    raw=source.read_bytes()
    if sha256(raw).hexdigest()!=metadata['payload_sha256']:
        raise ValueError('Multi-marker compressed cache checksum mismatch')
    uncompressed=gzip.decompress(raw)
    if sha256(uncompressed).hexdigest()!=metadata['uncompressed_sha256']:
        raise ValueError('Multi-marker decompressed cache checksum mismatch')
    data=json.loads(uncompressed)
    if data['schema_version']!='comet-multimarker-v1' or data['validation']['status']!='completed':
        raise ValueError('Multi-marker cache schema/validation is incomplete')
    return data
