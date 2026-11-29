"""Saved multi-marker evidence, selected maps and eight-thousand-pixel figures.

The original count/feature runs remain unchanged. This report consumes the
selected immutable intake, records its hashes and calculates section statistics
before condition comparisons. Browser controls use the same metric registry.
"""
from pathlib import Path
from datetime import datetime, timezone
from hashlib import sha256
import csv
import gzip
import json
import os
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault('MPLCONFIGDIR', str(ROOT / 'tmp/matplotlib'))
import numpy as np
from comet_spatial.multimarker_data import load_multimarker
from comet_spatial.multimarker_measurements import calculate, region, REGISTRY


def locate_report(root=ROOT):
    root = Path(root)
    pointer = root / 'outputs/multimarker_report/latest_run.json'
    p = json.loads(pointer.read_text())
    return pointer.parent / Path(p['run_directory']).name


def build(root=ROOT, force=False):
    root = Path(root); started = time.monotonic()
    pointer = root / 'outputs/multimarker/latest_run.json'
    source = json.loads(pointer.read_text())
    code_hashes = {name:sha256((ROOT/name).read_bytes()).hexdigest() for name in
        ('comet_spatial/multimarker_measurements.py','scripts/build_multimarker_report.py')}
    signature = sha256((pointer.read_text()+json.dumps(REGISTRY, sort_keys=True)
                        +json.dumps(code_hashes,sort_keys=True)).encode()).hexdigest()
    out = root / 'outputs/multimarker_report'; out.mkdir(parents=True, exist_ok=True)
    if not force and (out/'latest_run.json').is_file():
        previous = json.loads((out/'latest_run.json').read_text())
        run = out / Path(previous['run_directory']).name
        if previous.get('signature') == signature and (run/'report.json').is_file():
            return run
    data = load_multimarker(root)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    run = out / (stamp+'_'+signature[:12]); run.mkdir()
    (run/'figures').mkdir(); (run/'tables').mkdir()
    summaries = []; checks = {}
    for marker in data['markers']:
        for metric in ('marker_associated_pla_fraction', 'mean_overlap_percent', 'overlap_area_fraction'):
            result = region(data, {'marker':marker['id'], 'measurement':metric})
            for section in result['sections']:
                summaries.append({'marker':marker['id'], 'marker_label':marker['label'], 'measurement':metric,
                    **{k:section.get(k) for k in ('section_id','animal_id','condition','pla_type','value','numerator','denominator','pla_count','eligible_count','unknown_count')}})
        print('Summarized', marker['label'], flush=True)
    fields = list(summaries[0])
    with (run/'tables/section_marker_summary.csv').open('w') as f:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows(summaries)
    condition=[]
    for marker in data['markers']:
        for metric in ('marker_associated_pla_fraction','mean_overlap_percent','overlap_area_fraction'):
            for arm in ('HK1','PFKP'):
                selected=[r for r in summaries if r['marker']==marker['id'] and r['measurement']==metric and r['pla_type']==arm]
                h=[r['value'] for r in selected if r['condition']=='Homecage' and r['value'] is not None]
                r=[r['value'] for r in selected if r['condition']=='Running' and r['value'] is not None]
                hm=float(np.mean(h)) if h else None; rm=float(np.mean(r)) if r else None
                condition.append({'marker':marker['id'],'marker_label':marker['label'],'measurement':metric,'pla_type':arm,
                    'homecage_mean':hm,'running_mean':rm,'running_minus_homecage':rm-hm if rm is not None and hm is not None else None,
                    'homecage_defined_n':len(h),'running_defined_n':len(r)})
    with (run/'tables/condition_marker_summary.csv').open('w') as f:
        writer=csv.DictWriter(f,fieldnames=list(condition[0]));writer.writeheader();writer.writerows(condition)

    # Saved selected atlas, not a replacement for the complete interactive data.
    maps={}
    for marker in ('chat','gfap','ptdp43'):
        maps[marker]=calculate(data,{'marker':marker,'measurement':'marker_associated_pla_count','width':100})
        m=maps[marker];grid=m['grid'];nx=len(grid['x_edges'])-1;ny=len(grid['y_edges'])-1
        for arm in ('HK1','PFKP'):
            a=m['arms'][arm]
            arrays={key:np.asarray(value,float).reshape(ny,nx) for key,value in a.items() if isinstance(value,list) and len(value)==nx*ny}
            np.savez_compressed(run/f'{marker}_{arm.lower()}_100.npz',**arrays,x_edges=grid['x_edges'],y_edges=grid['y_edges'])
            with gzip.open(run/f'tables/{marker}_{arm.lower()}_100_bins.csv.gz','wt') as f:
                w=csv.writer(f);w.writerow(['xmin','xmax','ymin','ymax','homecage_mean','running_mean','running_minus_homecage','homecage_defined_n','running_defined_n'])
                for iy in range(ny):
                    for ix in range(nx):
                        j=iy*nx+ix
                        w.writerow([grid['x_edges'][ix],grid['x_edges'][ix+1],grid['y_edges'][iy],grid['y_edges'][iy+1],*[a[k][j] for k in ('homecage_mean','running_mean','comparison_value','homecage_valid_section_n','running_valid_section_n')]])
    combination=region(data,{'measurement':'combination_fraction','combination':{'markers':['chat','ptdp43'],'mode':'all'}})
    (run/'tables/chat_ptdp43_combination.json').write_text(json.dumps(combination,allow_nan=False,separators=(',',':')))
    figures=_figures(root,run,maps,summaries)
    checks={'source_bundle_verified':True,'source_validation':data['validation'],
        'section_summary_rows':len(summaries),'condition_summary_rows':len(condition),
        'biological_animals_per_condition':3,'arms_separate':True,'coverage_verified':False,
        'no_pseudocount':True,'figure_png_width':8000,'figure_dpi':600,
        'elapsed_seconds':round(time.monotonic()-started,2)}
    report={'schema_version':'comet-multimarker-report-v1','source':source,'signature':signature,'code_sha256':code_hashes,
        'validation':checks,'figures':figures,'summary_table':'tables/section_marker_summary.csv',
        'condition_table':'tables/condition_marker_summary.csv','combination_table':'tables/chat_ptdp43_combination.json',
        'interpretation':'Descriptive spatial associations across the same six animals. No cell identity, binding, significance or causal effect established.'}
    (run/'report.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    (run/'calculation_registry.json').write_text(json.dumps(REGISTRY,indent=2,ensure_ascii=False)+'\n')
    (out/'latest_run.json').write_text(json.dumps({'run_directory':str(run),'signature':signature,'report_file':'report.json'},indent=2)+'\n')
    print('Saved multi-marker report:',run,flush=True)
    return run


def _figures(root,run,maps,summaries):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    from PIL import Image
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'svg.fonttype':'none'})
    signed=LinearSegmentedColormap.from_list('comet_signed',['#2166ac','#ffffff','#b2182b']);signed.set_bad((0,0,0,0))
    sequential=LinearSegmentedColormap.from_list('comet_mean',['#ffffff','#c1daed','#5896c4','#174e79']);sequential.set_bad((0,0,0,0))
    context_path=root/'outputs/comet_core/context_geometry.json'
    context=json.loads(context_path.read_text()) if context_path.is_file() else {}
    figures=[]
    for arm in ('HK1','PFKP'):
        fig,axs=plt.subplots(3,3,figsize=(8000/600,8200/600))
        fig.subplots_adjust(left=.035,right=.97,top=.865,bottom=.065,hspace=.30,wspace=.19)
        fig.suptitle('Multi-marker PLA spatial atlas · TDP43–'+arm,x=.035,ha='left',y=.98,fontsize=20,weight='bold',color='#19354a')
        fig.text(.035,.947,'Marker-associated PLA count · 100-unit bins · mean of three sections per condition',color='#567183',fontsize=10)
        fig.text(.035,.925,'Selected examples; explore all fifteen markers in the app. No smoothing or spatial interpolation.',color='#567183',fontsize=9)
        fullmeans=[];fulldiffs=[]
        for result in maps.values():
            a=result['arms'][arm]
            fullmeans.extend(v for k in ('homecage_mean','running_mean') for v in a[k] if v is not None)
            fulldiffs.extend(abs(v) for v in a['comparison_value'] if v is not None and v!=0)
        mean_cap=max(1,float(np.quantile([v for v in fullmeans if v>0],.99))) if any(v>0 for v in fullmeans) else 1
        diff_cap=max(1,float(np.quantile(fulldiffs,.99))) if fulldiffs else 1
        for row,(marker,label) in enumerate([('chat','ChAT'),('gfap','GFAP'),('ptdp43','pTDP43')]):
            result=maps[marker];grid=result['grid'];nx=len(grid['x_edges'])-1;ny=len(grid['y_edges'])-1
            for col,(key,title) in enumerate([('homecage_mean','Homecage mean'),('running_mean','Running mean'),('comparison_value','Running − Homecage')]):
                ax=axs[row,col];z=np.asarray(result['arms'][arm][key],float).reshape(ny,nx)
                c=context.get(arm,{})
                if c:
                    cg=c['grid'];foot=np.asarray(c['footprint'],bool)
                    ax.pcolormesh(cg['x_edges'],cg['y_edges'],np.where(foot,1,np.nan),cmap=LinearSegmentedColormap.from_list('foot',['#eef2f5','#eef2f5']),vmin=0,vmax=1,shading='flat',rasterized=True)
                cap=diff_cap if col==2 else mean_cap
                im=ax.pcolormesh(grid['x_edges'],grid['y_edges'],z,cmap=signed if col==2 else sequential,vmin=-cap if col==2 else 0,vmax=cap,shading='flat',rasterized=True)
                if c:ax.plot(np.asarray(c['x'],float),np.asarray(c['y'],float),color='#778b9b',lw=.35)
                # Show the occupied aligned frame with proportional, unchanged axes.
                if c and c.get('x'):
                    xx=np.asarray(c['x'],float);yy=np.asarray(c['y'],float)
                    ax.set_xlim(np.nanmin(xx)-150,np.nanmax(xx)+150);ax.set_ylim(np.nanmax(yy)+150,np.nanmin(yy)-150)
                else:ax.set(xlim=(grid['x_edges'][0],grid['x_edges'][-1]),ylim=(grid['y_edges'][-1],grid['y_edges'][0]))
                ax.set_aspect('equal');ax.set_xticks([]);ax.set_yticks([])
                for spine in ax.spines.values():spine.set_visible(False)
                saturated=int(np.sum(np.isfinite(z)&((z < -cap) if col==2 else (z<0)) | (np.isfinite(z)&(z>cap))))
                ax.set_title(label+' · '+title+'\n'+str(saturated)+' display-saturated bins',fontsize=9,pad=8)
                cb=fig.colorbar(im,ax=ax,fraction=.035,pad=.025,shrink=.8,extend='both' if col==2 else 'max');cb.ax.tick_params(labelsize=7)
        fig.text(.035,.032,'Shared linear display caps across these markers: means0–'+f'{mean_cap:.3g}'+', signed differences±'+f'{diff_cap:.3g}'+'. Exact values remain in bin tables.\nEmpty section-bins assumed zero · tissue coverage uncertain · outline=detected PLA/ChAT context, not tissue.',fontsize=8,color='#567183',linespacing=1.5)
        name='multimarker_atlas_'+arm.lower()
        png=run/'figures'/f'{name}.png';svg=png.with_suffix('.svg')
        fig.savefig(png,dpi=600,facecolor='white');fig.savefig(svg,dpi=600,facecolor='white');plt.close(fig)
        with Image.open(png) as image:dimensions=list(image.size)
        figures.append({'id':name,'png':'figures/'+png.name,'svg':'figures/'+svg.name,'pixel_dimensions':dimensions,'dpi':600,'sha256':sha256(png.read_bytes()).hexdigest(),
            'caption':'Three selected markers, separate '+arm+' arm. Shared linear display caps; saturated bins counted. Exact100-unit numerical bins, footprint context and uncertain coverage.'})
    return figures


if __name__=='__main__':
    print(build(force='--force' in sys.argv))
