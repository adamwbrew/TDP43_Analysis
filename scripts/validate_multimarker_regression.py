"""Compare all nineteen preserved ChAT calculations against the old engine."""
from pathlib import Path
import hashlib
import json
import sys
import time
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from comet_spatial.multimarker_data import load_multimarker
from comet_spatial.multimarker_measurements import calculate
from comet_spatial.measurements import compute_measurement, MEASUREMENTS


def _load(root,name):
    pointer=root/'outputs'/name/'latest_run.json';meta=json.loads(pointer.read_text())
    local=pointer.parent/Path(meta['run_directory']).name/meta.get('payload_file','view_payload.json')
    return json.loads(local.read_text()),local


def validate(root=ROOT):
    root=Path(root);started=time.monotonic();data=load_multimarker(root)
    old,path=_load(root,'section_means');features,feature_path=_load(root,'measurement_features')
    old['default_resolution']=100;records=[]
    hashes={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (path,feature_path)}
    for metric in MEASUREMENTS:
        name=metric['id'];before=compute_measurement(old,features,name)
        after=calculate(data,{'measurement':name,'marker':'chat','width':100})
        for arm in ('HK1','PFKP'):
            for key in ('homecage_mean','running_mean','comparison_value','homecage_valid_section_n','running_valid_section_n'):
                a=np.asarray(before['arms'][arm][key],float).ravel();b=np.asarray(after['arms'][arm][key],float).ravel()
                np.testing.assert_allclose(a,b,rtol=1e-11,atol=1e-11,equal_nan=True,err_msg=name+'/'+arm+'/'+key)
            records.append({'measurement':name,'arm':arm,'status':'passed'})
        print('Legacy parity:',name,flush=True)
    for p in (path,feature_path):assert hashlib.sha256(p.read_bytes()).hexdigest()==hashes[str(p.relative_to(root))]
    result={'status':'passed','legacy_measurements':len(MEASUREMENTS),'arm_metric_checks':records,
        'comparison':'absolute_difference','grid_width':100,'source_hashes_unchanged':hashes,
        'tolerance':{'rtol':1e-11,'atol':1e-11},'elapsed_seconds':time.monotonic()-started}
    out=root/'outputs/protocols/multimarker_legacy_regression_2026-11-29.json'
    out.parent.mkdir(exist_ok=True,parents=True);out.write_text(json.dumps(result,indent=2)+'\n')
    return result


if __name__=='__main__':print(json.dumps(validate(),indent=2))
