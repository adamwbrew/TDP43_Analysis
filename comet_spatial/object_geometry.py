"""Verified exported object boxes for close-range inspection, not microscopy.

The cache preserves the existing canonical PLA order and fixed transforms. Its
rectangles are bounding boxes from HALO, never inferred segmentation contours,
fluorescence pixels, calibrated anatomy or new object identities.
"""
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import gzip
import json
import shutil
import tempfile
import time

import numpy as np
import pandas as pd

from .core import FixedTransform
from .manifest import sha256_file
from .measurement_features import point_order_hash, load_feature_cache

PLA_CLASS = 'PLA - TRITC_E1'
BOX_COLUMNS = ['XMin', 'XMax', 'YMin', 'YMax']


def transformed_boxes(boxes, matrix):
    """Transform all four native corners; return their aligned axis envelope.

    The current saved transforms preserve axis alignment (reflection and
    translation). The four-corner calculation also remains conservative for a
    supplied non-axis-aligned affine transform; it never fits a transform.
    """
    boxes = np.asarray(boxes, dtype=float)
    if boxes.ndim != 2 or boxes.shape[1] != 4 or not np.isfinite(boxes).all():
        raise ValueError('Object boxes require finite XMin/XMax/YMin/YMax values')
    if np.any(boxes[:, 0] > boxes[:, 1]) or np.any(boxes[:, 2] > boxes[:, 3]):
        raise ValueError('Exported object box minima exceed maxima')
    corners = np.stack([boxes[:, [0, 2]], boxes[:, [0, 3]],
                        boxes[:, [1, 2]], boxes[:, [1, 3]]], axis=1)
    aligned = FixedTransform(matrix).points(corners.reshape(-1, 2)).reshape(-1, 4, 2)
    return np.column_stack([aligned[:, :, 0].min(axis=1), aligned[:, :, 0].max(axis=1),
                            aligned[:, :, 1].min(axis=1), aligned[:, :, 1].max(axis=1)])


def validate_point_binding(object_ids, source_rows, boxes, points, matrix):
    """Reject changed source identity/order before attaching box geometry."""
    if list(map(str, object_ids)) != list(map(str, points['object_id'])):
        raise ValueError('Bounding boxes do not match canonical PLA object identity/order')
    if list(map(int, source_rows)) != list(map(int, points['source_row'])):
        raise ValueError('Bounding boxes do not match canonical source CSV rows')
    boxes = np.asarray(boxes, float)
    if len(boxes) != len(points['x']):
        raise ValueError('Bounding box extraction lost or added canonical objects')
    aligned = transformed_boxes(boxes, matrix)
    native = np.column_stack([(boxes[:, 0]+boxes[:, 1])/2,
                              (boxes[:, 2]+boxes[:, 3])/2])
    if not np.array_equal(native, np.column_stack([points['native_x'], points['native_y']])):
        raise ValueError('Bounding box native midpoints differ from unchanged point cache')
    expected_aligned = np.column_stack([points['x'], points['y']])
    if not np.array_equal(FixedTransform(matrix).points(native), expected_aligned):
        raise ValueError('Bounding box transform differs from unchanged aligned points')
    # Translation arithmetic can differ by a few ULPs when averaging already
    # transformed corner coordinates; no cache coordinates are rewritten.
    np.testing.assert_allclose(np.column_stack([(aligned[:, 0]+aligned[:, 1])/2,
                                                (aligned[:, 2]+aligned[:, 3])/2]),
                               expected_aligned, rtol=0, atol=1e-10)
    return aligned


def _selected_count_payload(root):
    pointer = Path(root)/'outputs/section_means/latest_run.json'
    if not pointer.is_file():
        pointer = Path(root)/'outputs/exploratory_multiresolution/latest_run.json'
    info = json.loads(pointer.read_text())
    recorded = Path(info['run_directory'])
    filename = info.get('payload_file', 'view_payload.json')
    local = pointer.parent/recorded.name/filename
    return local if local.is_file() else recorded/filename


def _raw_path(root, spec, data_dir):
    if data_dir is not None:
        candidate = Path(data_dir)/spec['source']['filename']
        if candidate.is_file():
            return candidate
    recorded = Path(spec['source']['path'])
    candidates = [Path(root)/'entire Chat dataset'/spec['source']['filename'], recorded]
    return next((p for p in candidates if p.is_file()), recorded)


def build_object_geometry(root, data_dir=None, progress=print):
    """Extract original canonical boxes and save one separate immutable run."""
    started = time.monotonic(); root = Path(root)
    cohort_path = root/'metadata/cohort_selection.json'
    cohort_bytes = cohort_path.read_bytes(); cohort = json.loads(cohort_bytes)
    count_path = _selected_count_payload(root)
    count_bytes = count_path.read_bytes(); count = json.loads(count_bytes)
    point_records = count['pla_points']
    points = {p['section_id']:p for p in point_records}
    if len(points) != 12 or len(cohort['sections']) != 12:
        raise ValueError('Twelve distinct canonical completed sections are required')
    if set(points) != {s['section_id'] for s in cohort['sections']}:
        raise ValueError('Geometry source and point cohort disagree')
    # This checks the canonical area/intensity/marker feature order as well as
    # point identity; new boxes are attached to that same verified index.
    features = load_feature_cache(root, point_records)
    if not features:
        raise ValueError('The validated canonical attribute cache is required')
    sections = []; sources = []
    for spec in cohort['sections']:
        sid = spec['section_id']; p = points[sid]
        path = _raw_path(root, spec, data_dir)
        digest = sha256_file(path)
        if digest != spec['source']['sha256'] or digest != p['source_sha256']:
            raise ValueError('Bounding box source hash differs from canonical ChAT assignment')
        boxes = []; ids = []; rows = []
        for frame in pd.read_csv(path, usecols=['Object Type', 'Object Id']+BOX_COLUMNS,
                                 chunksize=250000):
            selected = frame[frame['Object Type'].eq(PLA_CLASS)]
            boxes.append(selected[BOX_COLUMNS].to_numpy(float))
            ids.extend(selected['Object Id'].astype(str).tolist())
            rows.extend((selected.index.to_numpy()+2).tolist())
        native = np.concatenate(boxes) if boxes else np.empty((0, 4))
        aligned = validate_point_binding(ids, rows, native, p, spec['transform']['matrix'])
        if sha256_file(path) != digest:
            raise ValueError('Raw source changed during bounding box extraction')
        record = {'section_id':sid, 'source_sha256':digest,
                  'point_order_sha256':point_order_hash(p), 'point_count':len(native)}
        for j, key in enumerate(('xmin','xmax','ymin','ymax')):
            record[key] = aligned[:, j].tolist()
            record['native_'+key] = native[:, j].tolist()
        sections.append(record)
        sources.append({'section_id':sid,'path':str(path),'sha256':digest,
                        'point_count':len(native),'verified_before_and_after':True})
        progress('Verified exported boxes: '+sid+' · '+str(len(native))+' PLA')
    if cohort_path.read_bytes() != cohort_bytes or count_path.read_bytes() != count_bytes:
        raise ValueError('Canonical metadata changed during bounding box extraction')
    total = sum(s['point_count'] for s in sections)
    if total != sum(len(p['x']) for p in point_records):
        raise ValueError('Bounding box count does not conserve canonical objects')
    validation = {'status':'completed','point_count':total,'section_count':len(sections),
        'source_hashes_verified_before_after':True,'object_ids_and_source_rows_match':True,
        'native_and_aligned_midpoints_unchanged':True,'feature_order_verified':True,
        'all_four_box_corners_transformed':True,'fixed_transforms_unchanged':True,
        'raw_sources_modified':False,'elapsed_seconds':round(time.monotonic()-started,3)}
    payload = {'schema_version':'comet-object-geometry-v1','sections':sections,
        'validation':validation,'sources':sources,
        'generated_utc':datetime.now(timezone.utc).isoformat(),
        'provenance':{'count_payload_sha256':sha256(count_bytes).hexdigest(),
            'cohort_sha256':sha256(cohort_bytes).hexdigest(),
            'feature_sources':'outputs/measurement_features/latest_run.json',
            'source_code_sha256':sha256_file(Path(__file__))},
        'meaning':'Actual exported bounding boxes transformed with unchanged fixed matrices; not segmentation contours or microscopy pixels',
        'units':'Unverified export-coordinate units; no physical-resolution claim'}
    raw = json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(',',':')).encode()
    compressed = gzip.compress(raw, compresslevel=6, mtime=0)
    out = root/'outputs/object_geometry'; out.mkdir(exist_ok=True, parents=True)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    with tempfile.TemporaryDirectory(prefix='.geometry-',dir=out) as temporary:
        stage = Path(temporary)
        (stage/'geometry.json.gz').write_bytes(compressed)
        (stage/'validation.json').write_text(json.dumps(validation,indent=2)+'\n')
        destination = out/(stamp+'_'+sha256(compressed).hexdigest()[:12])
        shutil.move(str(stage), str(destination))
    pointer = {'run_directory':str(destination),'payload_file':'geometry.json.gz',
        'schema_version':payload['schema_version'],'payload_sha256':sha256(compressed).hexdigest(),
        'uncompressed_sha256':sha256(raw).hexdigest(),'compressed_bytes':len(compressed),
        'uncompressed_bytes':len(raw),'point_count':total,'validation':validation}
    (out/'latest_run.json').write_text(json.dumps(pointer,indent=2)+'\n')
    return destination


def load_object_geometry(root, points=None):
    """Read the copied local immutable geometry run and reject changed data."""
    pointer = Path(root)/'outputs/object_geometry/latest_run.json'
    if not pointer.is_file():return None
    info = json.loads(pointer.read_text()); recorded = Path(info['run_directory'])
    local = pointer.parent/recorded.name/info['payload_file']
    path = local if local.is_file() else recorded/info['payload_file']
    compressed = path.read_bytes()
    if sha256(compressed).hexdigest() != info['payload_sha256']:
        raise ValueError('Object geometry compressed cache checksum mismatch')
    raw = gzip.decompress(compressed)
    if sha256(raw).hexdigest() != info['uncompressed_sha256']:
        raise ValueError('Object geometry decoded cache checksum mismatch')
    data = json.loads(raw)
    if data.get('schema_version') != 'comet-object-geometry-v1' or data.get('validation',{}).get('status') != 'completed':
        raise ValueError('Object geometry cache schema or validation incomplete')
    ids = [s['section_id'] for s in data['sections']]
    if len(set(ids)) != len(ids):raise ValueError('Repeated object geometry section identities')
    for s in data['sections']:
        n = s['point_count']
        arrays = [s[k] for k in ('xmin','xmax','ymin','ymax','native_xmin','native_xmax','native_ymin','native_ymax')]
        if any(len(a) != n for a in arrays) or not np.isfinite(arrays).all():
            raise ValueError('Object geometry vectors must retain every finite canonical box')
        if any(a>b for a,b in zip(s['xmin'],s['xmax'])) or any(a>b for a,b in zip(s['ymin'],s['ymax'])):
            raise ValueError('Cached aligned object box extrema are reversed')
    if sum(s['point_count'] for s in data['sections']) != data['validation']['point_count']:
        raise ValueError('Object geometry count disagrees with validation')
    if points is not None:
        source = {p['section_id']:p for p in points}
        if set(source) != set(ids):raise ValueError('Geometry and coordinate cohort disagree')
        for s in data['sections']:
            p = source[s['section_id']]
            if s['source_sha256'] != p['source_sha256'] or s['point_order_sha256'] != point_order_hash(p):
                raise ValueError('Geometry no longer matches ordered canonical points')
    return data
