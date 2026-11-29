"""Verified multi-marker section statistics; no registration or tissue inference.

The JSON registry is the calculation/label authority used by Python and browser.
Single-panel marker statistics retain that panel's unlinked detections. Joint
profiles use uniquely linked objects only, with unknown flags excluded explicitly.
"""
from pathlib import Path
import json
import math
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = json.loads((ROOT/'metadata/multimarker_calculations.json').read_text())
MEASUREMENTS = REGISTRY['measurements']
COMPARISONS = REGISTRY['comparisons']


def _numbers(a):
    return np.asarray([float(v) if isinstance(v,(int,float,np.number)) and not isinstance(v,(bool,np.bool_)) else np.nan for v in a],float)


def _clean(x):
    if isinstance(x,dict): return {k:_clean(v) for k,v in x.items()}
    if isinstance(x,(list,tuple,np.ndarray)): return [_clean(v) for v in x]
    if isinstance(x,(np.bool_,)): return bool(x)
    if isinstance(x,(np.integer,)): return int(x)
    if isinstance(x,(float,np.floating)): return float(x) if np.isfinite(x) else None
    return x


def compare(r,h,comparison='absolute_difference'):
    if comparison not in {c['id'] for c in COMPARISONS}: raise ValueError('Unknown comparison')
    if r is None or h is None or not np.isfinite(r) or not np.isfinite(h): return None
    if comparison=='percent_change': return 100*(r-h)/h if h!=0 else None
    if comparison=='log2_fold_change': return math.log2(r/h) if r>0 and h>0 else None
    return r-h


def _validate(data,options):
    metric=next((m for m in MEASUREMENTS if m['id']==options.get('measurement','pla_count')),None)
    if metric is None: raise ValueError('Unknown measurement')
    marker=options.get('marker','chat')
    if metric.get('needsMarker') and marker not in {m['id'] for m in data['markers']}: raise ValueError('Marker unavailable')
    ids=[s['section_id'] for s in data['sections']]
    if len(ids)!=12: raise ValueError('Exactly twelve physical sections are required for this cohort')
    assignments={}
    for s in data['sections']:
        assignments.setdefault(s['animal_id'],set()).add(s['condition'])
    if len(assignments)!=6 or any(len(v)!=1 for v in assignments.values()): raise ValueError('Six animals with consistent condition assignments across arms required')
    if len(ids)!=len(set(ids)): raise ValueError('Repeated section identities cannot increase replication')
    for arm in ('HK1','PFKP'):
        for condition in ('Homecage','Running'):
            group=[s for s in data['sections'] if s['pla_type']==arm and s['condition']==condition]
            if len(group)!=3 or len({s['animal_id'] for s in group})!=3: raise ValueError('Three distinct animal sections per arm/condition required')
    cutoff=options.get('areaCutoff',options.get('area_cutoff',.1))
    if not isinstance(cutoff,(int,float)) or not np.isfinite(cutoff) or cutoff<0: raise ValueError('Finite nonnegative area cutoff required')
    combination=options.get('combination')
    if metric['id'].startswith('combination_') and not combination: raise ValueError('Select markers for a combination')
    if combination:
        markers=combination.get('markers',[])
        if not 1<=len(markers)<=4 or len(set(markers))!=len(markers): raise ValueError('Choose one to four distinct combination markers')
        if set(markers)-{m['id'] for m in data['markers']}: raise ValueError('Combination marker unavailable')
        mode=combination.get('mode','all')
        if mode not in ('all','any','explicit'): raise ValueError('Unknown combination mode')
        if mode=='explicit':
            pos=set(combination.get('positive',[])); neg=set(combination.get('negative',[]))
            if pos&neg or pos|neg!=set(markers): raise ValueError('Explicit combinations constrain every selected marker exactly once')
    if combination and not metric['id'].startswith('combination_'):
        raise ValueError('Marker combinations apply only to combination count/fraction measurements')
    if metric['id'].startswith('partner_') and combination: raise ValueError('PLA combinations do not filter independent partner objects')
    compare(1,1,options.get('comparison','absolute_difference'))
    return metric,marker,float(cutoff)


def _grid(data,options,partner=False,one=False):
    base=(data.get('grid') or data['grid100']); xe=base['x_edges']; ye=base['y_edges']
    bounds=options.get('window') or [xe[0],xe[-1],ye[0],ye[-1]]
    if len(bounds)!=4 or not all(isinstance(v,(int,float)) and np.isfinite(v) for v in bounds): raise ValueError('Finite rectangular coordinate window required')
    x0,x1,y0,y1=bounds
    if x0>=x1 or y0>=y1: raise ValueError('Window bounds must increase')
    x0=max(x0,xe[0]);x1=min(x1,xe[-1]);y0=max(y0,ye[0]);y1=min(y1,ye[-1])
    if x0>=x1 or y0>=y1: raise ValueError('Window does not intersect recorded grid')
    width=options.get('width',100); warnings=[]
    if not isinstance(width,(int,float)) or not np.isfinite(width) or width<=0: raise ValueError('Positive finite calculated bin width required')
    if partner:
        if width!=100: warnings.append('Partner-object summaries use the supplied 100-unit grid; finer partner-object bins are unavailable.')
        width=100
        snapped=[max(xe[0],xe[0]+math.floor((x0-xe[0])/100)*100),min(xe[-1],xe[0]+math.ceil((x1-xe[0])/100)*100),max(ye[0],ye[0]+math.floor((y0-ye[0])/100)*100),min(ye[-1],ye[0]+math.ceil((y1-ye[0])/100)*100)]
        if snapped!=[x0,x1,y0,y1]: warnings.append('Partner window expanded to complete 100-unit cells; no sub-bin partner positions are inferred.')
        x0,x1,y0,y1=snapped
    edge_policy={'right_inclusive':x1==xe[-1],'top_inclusive':y1==ye[-1],'edge_policy':REGISTRY['window_edge_policy']}
    if one: return {'x_edges':[x0,x1],'y_edges':[y0,y1],'bin_width':None,**edge_policy},warnings
    # An exact edge partition of the selected window, with a possibly shorter
    # final cell. No point is relocated and no visual interpolation occurs.
    while math.ceil((x1-x0)/width)*math.ceil((y1-y0)/width)>160000:
        width*=2
        if not warnings or not warnings[-1].startswith('Calculated bins coarsened'): warnings.append('Calculated bins coarsened to keep the map within 160,000 cells; narrow the window for finer detail.')
    def edges(lo,hi):
        n=math.ceil((hi-lo)/width); out=[lo+i*width for i in range(n)];return out+[hi]
    return {'x_edges':edges(x0,x1),'y_edges':edges(y0,y1),'bin_width':width,**edge_policy},warnings


def _membership(x,y,grid):
    xe=np.asarray(grid['x_edges']);ye=np.asarray(grid['y_edges']);nx=len(xe)-1
    ix=np.searchsorted(xe,x,side='right')-1;iy=np.searchsorted(ye,y,side='right')-1
    if grid.get('right_inclusive',True):ix[x==xe[-1]]=nx-1
    if grid.get('top_inclusive',True):iy[y==ye[-1]]=len(ye)-2
    valid=np.isfinite(x)&np.isfinite(y)&(ix>=0)&(iy>=0)&(ix<nx)&(iy<len(ye)-1)
    return iy*nx+ix,valid


def _population(section,marker,metric,combination):
    n=len(section['x']); out={k:_numbers(section.get(k,[None]*n)) for k in ('x','y','area','intensity','nearest_neighbor_distance')}
    if any(len(v)!=n for v in out.values()): raise ValueError('Canonical arrays must index every PLA')
    flags=section.get('markers',{}).get(marker)
    out['flag']=_numbers(flags['flag']) if flags else np.full(n,np.nan)
    for k in ('overlap_area','overlap_percent'): out[k]=_numbers(flags[k]) if flags else np.full(n,np.nan)
    out['known']=np.ones(n,bool);out['selected']=np.ones(n,bool)
    if combination:
        linked=np.asarray(section.get('linked_eligible',[False]*n),bool)
        if len(linked)!=n: raise ValueError('Linkage eligibility must index canonical PLA')
        allflags=[]
        for m in combination['markers']:
            f=_numbers(section['markers'][m]['flag'])
            if len(f)!=n: raise ValueError('Marker arrays must index canonical PLA')
            allflags.append(f)
        a=np.asarray(allflags);known=linked & np.all(np.isin(a,[0,1]),axis=0)
        mode=combination.get('mode','all')
        if mode=='all': selected=np.all(a==1,axis=0)
        elif mode=='any': selected=np.any(a==1,axis=0)
        else:
            selected=np.ones(n,bool)
            for j,m in enumerate(combination['markers']):selected&=a[j]==(1 if m in combination['positive'] else 0)
        out['known']=known;out['selected']=known&selected
    elif metric.get('needsMarker'):
        if flags is None: raise ValueError('Marker section export unavailable')
        if any(len(out[k])!=n for k in ('flag','overlap_area','overlap_percent')): raise ValueError('Marker arrays must index canonical PLA')
        # Only collision rows are replaced by own-panel records. Invalid flags on
        # uniquely linked rows remain present and make required metrics unknown.
        linked=np.asarray(section.get('linked_eligible',[True]*n),bool)
        own=flags.get('unlinked',{})
        if own:
            for k in ('x','y','area','intensity','nearest_neighbor_distance','flag','overlap_area','overlap_percent'):
                tail=_numbers(own.get(k,[None]*len(own.get('x',[]))))
                out[k]=np.concatenate([out[k][linked],tail])
            out['known']=np.ones(len(out['x']),bool);out['selected']=np.ones(len(out['x']),bool)
    return out


def _section(section,grid,metric,marker,cutoff,combination,data):
    size=(len(grid['x_edges'])-1)*(len(grid['y_edges'])-1)
    meta={k:section[k] for k in ('section_id','animal_id','condition','pla_type')}
    id=metric['id'];count=lambda b:np.bincount(b,minlength=size).astype(float)
    if id.startswith('partner_'):
        p=section.get('partners',{}).get(marker)
        if p is None: raise ValueError('Partner section summary unavailable')
        base=(data.get('grid') or data['grid100']);nx=len(base['x_edges'])-1;idx=np.asarray(p.get('indices',range(len(p['count']))),int)
        x=np.asarray(base['x_edges'])[idx%nx]+50;y=np.asarray(base['y_edges'])[idx//nx]+50
        bins,inside=_membership(x,y,grid)
        def summed(key):return np.bincount(bins[inside],weights=_numbers(p.get(key,[0]*len(idx)))[inside],minlength=size).astype(float)
        n=summed('count');associated=summed('associated_count');area=summed('area_sum');intensity=summed('intensity_sum')
        bad={k:summed(k) for k in ('bad_area','bad_intensity','bad_flag')}
        if id=='partner_count':num=n;den=np.ones(size);values=n.copy()
        else:
            num=100*associated if id=='partner_associated_fraction' else area if id=='partner_mean_area' else intensity
            den=n;values=np.divide(num,den,out=np.full(size,np.nan),where=den>0)
            values[bad['bad_flag' if id=='partner_associated_fraction' else 'bad_area' if id=='partner_mean_area' else 'bad_intensity']>0]=np.nan
        pla_bins,pla_inside=_membership(_numbers(section['x']),_numbers(section['y']),grid)
        pla_count=np.bincount(pla_bins[pla_inside],minlength=size).astype(float)
        return {**meta,'values':values,'numerator':num,'denominator':den,'pla_count':pla_count,'eligible_count':n,'unknown_count':bad['bad_flag']},None
    p=_population(section,marker,metric,combination);bins,inside=_membership(p['x'],p['y'],grid)
    selected=inside&p['selected'];known=inside&p['known'];unknown=inside&~p['known'];b=bins[selected]
    n=count(b);eligible=count(bins[known]);unknown_count=count(bins[unknown]);a=p['area'][selected];inten=p['intensity'][selected];flag=p['flag'][selected];overlap=p['overlap_area'][selected];pct=p['overlap_percent'][selected];nearest=p['nearest_neighbor_distance'][selected]
    sums=lambda vals,good:np.bincount(b[good],weights=vals[good],minlength=size).astype(float)
    counts=lambda mask:count(b[mask])
    gooda=np.isfinite(a)&(a>=0);goodi=np.isfinite(inten);goodf=np.isin(flag,[0,1]);pos=goodf&(flag==1);goodo=np.isfinite(overlap)&(overlap>=0);goodp=np.isfinite(pct)&(pct>=0)&(pct<=100.0001)
    area=sums(a,gooda);large=counts(gooda&(a>=cutoff));k=counts(pos);ma=sums(a,pos&gooda)
    bad=np.zeros(size);num=np.zeros(size);den=np.ones(size);values=np.full(size,np.nan)
    if id in ('pla_count','combination_count'):num=n;values=n.copy()
    elif id=='combination_fraction':num=n;den=eligible
    elif id=='section_pla_share':num=100*n;den=np.full(size,len(section['x']),float)
    elif id=='large_pla_count':num=large;values=num.copy();bad=counts(~gooda)
    elif id=='small_pla_count':num=n-large;values=num.copy();bad=counts(~gooda)
    elif id=='large_pla_fraction':num=large;den=n;bad=counts(~gooda)
    elif id=='total_pla_area':num=area;values=num.copy();bad=counts(~gooda)
    elif id=='mean_pla_area':num=area;den=n;bad=counts(~gooda)
    elif id=='mean_pla_intensity':num=sums(inten,goodi);den=n;bad=counts(~goodi)
    elif id=='mean_pla_nearest_neighbor_distance':good=np.isfinite(nearest)&(nearest>=0);num=sums(nearest,good);den=n;bad=counts(~good)
    elif id=='marker_associated_pla_count':num=k;values=num.copy();bad=counts(~goodf)
    elif id in ('marker_associated_pla_fraction','marker_associated_pla_percent'):num=(100 if id.endswith('_percent') else 1)*k;den=n;bad=counts(~goodf)
    elif id=='marker_associated_large_pla_count':num=counts(pos&gooda&(a>=cutoff));values=num.copy();bad=counts(~goodf|(pos&~gooda))
    elif id=='marker_associated_pla_mean_area':num=ma;den=k;bad=counts(~goodf|(pos&~gooda))
    elif id=='marker_associated_pla_area_fraction':num=ma;den=area;bad=counts(~goodf|~gooda)
    elif id=='overlap_total_area':num=sums(overlap,goodo);values=num.copy();bad=counts(~goodo)
    elif id=='overlap_area_fraction':num=100*sums(overlap,goodo);den=area;bad=counts(~goodo|~gooda)
    elif id in ('mean_overlap_percent','mean_positive_overlap_percent'):
        keep=pos if 'positive' in id else np.ones(len(a),bool);num=sums(pct,keep&goodp);den=counts(keep);bad=counts((keep&~goodp)|(~goodf if 'positive' in id else False))
    elif id in ('median_pla_area','p90_pla_area','pla_area_iqr','median_pla_intensity','median_overlap_percent','median_positive_overlap_percent','pla_area_cv'):
        vals=inten if id=='median_pla_intensity' else pct if 'overlap' in id else a
        valid=goodi if id=='median_pla_intensity' else goodp if 'overlap' in id else gooda
        keep=pos if 'positive' in id else np.ones(len(a),bool)
        bad=counts(keep&~valid);den=counts(keep)
        if 'positive' in id:bad+=counts(~goodf)
        order=np.argsort(b[keep&valid],kind='stable'); ordered_bins=b[keep&valid][order]; ordered_vals=vals[keep&valid][order]
        cells,starts,lens=np.unique(ordered_bins,return_index=True,return_counts=True)
        for cell,start,length in zip(cells,starts,lens):
            v=ordered_vals[start:start+length]
            if id=='pla_area_cv':value=np.std(v)/np.mean(v) if len(v)>=2 and np.mean(v)>0 else np.nan
            elif id=='pla_area_iqr':value=np.quantile(v,.75)-np.quantile(v,.25)
            else:value=np.quantile(v,.9 if id=='p90_pla_area' else .5)
            values[cell]=value
        num=np.full(size,np.nan)
    if not np.isfinite(values).any() and id not in ('median_pla_area','p90_pla_area','pla_area_iqr','median_pla_intensity','median_overlap_percent','median_positive_overlap_percent','pla_area_cv'):
        values=np.divide(num,den,out=np.full(size,np.nan),where=den>0)
    values[bad>0]=np.nan
    if combination: values[(eligible==0)&(unknown_count>0)]=np.nan
    return {**meta,'values':values,'numerator':num,'denominator':den,'pla_count':n,'eligible_count':eligible,'unknown_count':unknown_count+counts(~goodf) if metric.get('needsMarker') else unknown_count},(p,selected)


def _arms(sections,comparison):
    result={}
    if not sections:return result
    length=len(sections[0]['values'])
    for arm in ('HK1','PFKP'):
        values={};ns={}
        for condition in ('Homecage','Running'):
            group=[s for s in sections if s['pla_type']==arm and s['condition']==condition]
            a=np.asarray([s['values'] for s in group],float);n=np.isfinite(a).sum(axis=0);total=np.nansum(a,axis=0)
            values[condition]=np.divide(total,n,out=np.full(length,np.nan),where=n>0);ns[condition]=n
        r=values['Running'];h=values['Homecage']
        result[arm]={'homecage_mean':h,'running_mean':r,'comparison_value':[compare(rv,hv,comparison) for rv,hv in zip(r,h)],'homecage_valid_section_n':ns['Homecage'],'running_valid_section_n':ns['Running'],'support':np.sum([np.asarray(s['pla_count'])>0 for s in sections if s['pla_type']==arm],axis=0)}
    return result


def display_mask(data,grid,arm):
    """Keep a recalculated cell if it overlaps any recorded context cell.

    Sampling only the current cell centre would hide real points after a window
    shift. Positive-area intersection keeps the recorded domain independent of
    the selected statistic, and reproduces the aligned 100-unit baseline exactly.
    """
    nx=len(grid['x_edges'])-1;ny=len(grid['y_edges'])-1
    recorded=data.get('display_domain',{}).get(arm)
    if recorded is None:return np.ones(nx*ny,bool)
    base=data.get('grid') or data['grid100'];bx=np.asarray(base['x_edges']);by=np.asarray(base['y_edges'])
    bn=len(bx)-1;bm=len(by)-1;source=np.asarray(recorded,bool).reshape(bm,bn)
    integral=np.pad(source.cumsum(0).cumsum(1),((1,0),(1,0)))
    x0=np.clip(np.searchsorted(bx,grid['x_edges'][:-1],side='right')-1,0,bn)
    x1=np.clip(np.searchsorted(bx,grid['x_edges'][1:],side='left'),0,bn)
    y0=np.clip(np.searchsorted(by,grid['y_edges'][:-1],side='right')-1,0,bm)
    y1=np.clip(np.searchsorted(by,grid['y_edges'][1:],side='left'),0,bm)
    totals=integral[y1[:,None],x1]-integral[y0[:,None],x1]-integral[y1[:,None],x0]+integral[y0[:,None],x0]
    return (totals>0).ravel()


def _mask_arms(data,grid,arms):
    for arm,a in arms.items():
        valid=display_mask(data,grid,arm)
        for key in ('homecage_mean','running_mean','comparison_value'):
            arr=np.asarray(a[key],float);arr[~valid]=np.nan;a[key]=arr


def calculate(data,options=None):
    options=options or {};metric,marker,cutoff=_validate(data,options)
    grid,warnings=_grid(data,options,metric['id'].startswith('partner_'))
    sections=[_section(s,grid,metric,marker,cutoff,options.get('combination'),data)[0] for s in data['sections']]
    arms=_arms(sections,options.get('comparison','absolute_difference')); _mask_arms(data,grid,arms)
    return _clean({'grid':grid,'measurement':metric,'comparison':options.get('comparison','absolute_difference'),'marker':marker,'sections':sections,'arms':arms,'warnings':warnings,'coverage_verified':False})


def _summary(values):
    v=np.asarray(values,float);v=v[np.isfinite(v)]
    if not len(v):return {'n':0,'mean':None,'median':None,'q25':None,'q75':None}
    return {'n':len(v),'mean':np.mean(v),'median':np.median(v),'q25':np.quantile(v,.25),'q75':np.quantile(v,.75)}


def region(data,options=None):
    options=options or {};metric,marker,cutoff=_validate(data,options)
    grid,warnings=_grid(data,options,metric['id'].startswith('partner_'),one=True)
    sections=[];computed=[]
    for s in data['sections']:
        value,p=_section(s,grid,metric,marker,cutoff,options.get('combination'),data);computed.append(value)
        row={k:v[0] if isinstance(v,np.ndarray) else v for k,v in value.items()}
        row['value']=row.pop('values');row['distribution']={k:_summary(p[0][field][p[1]]) if p else _summary([]) for k,field in [('area','area'),('intensity','intensity'),('overlap_percent','overlap_percent')]}
        matrix=s.get('transform',{}).get('matrix')
        if matrix is not None:
            inverse=np.linalg.inv(np.asarray(matrix,float)); corners=np.asarray([[x,y,1] for x in grid['x_edges'] for y in grid['y_edges']])@inverse.T
            row['native_window']=[float(corners[:,0].min()),float(corners[:,0].max()),float(corners[:,1].min()),float(corners[:,1].max())]
        sections.append(row)
    arms=_arms(computed,options.get('comparison','absolute_difference'))
    for arm,a in arms.items():
        for k in list(a):a[k]=a[k][0]
        gaps=[]; cases=[]
        group=[s for s in sections if s['pla_type']==arm]
        for omitted in group:
            hh=[s['value'] for s in group if s['section_id']!=omitted['section_id'] and s['condition']=='Homecage' and np.isfinite(s['value'])]
            rr=[s['value'] for s in group if s['section_id']!=omitted['section_id'] and s['condition']=='Running' and np.isfinite(s['value'])]
            gap=compare(np.mean(rr) if rr else None,np.mean(hh) if hh else None,options.get('comparison','absolute_difference'))
            cases.append({'omitted_animal_id':omitted['animal_id'],'omitted_condition':omitted['condition'],'comparison_value':gap,'homecage_valid_section_n':len(hh),'running_valid_section_n':len(rr)})
            if gap is not None:gaps.append(gap)
        a['leave_one_out_range']=[min(gaps),max(gaps)] if gaps else [None,None];a['leave_one_out_cases']=cases
    intersections=[];combo=options.get('combination')
    if combo:
        for mask in range(2**len(combo['markers'])):
            explicit={**combo,'mode':'explicit','positive':[m for i,m in enumerate(combo['markers']) if mask&(1<<i)],'negative':[m for i,m in enumerate(combo['markers']) if not mask&(1<<i)]}
            per=[]
            for s in data['sections']:
                p=_population(s,marker,metric,explicit);_,inside=_membership(p['x'],p['y'],grid);per.append(int(np.sum(inside&p['selected'])))
            intersections.append({'pattern':''.join('1' if mask&(1<<i) else '0' for i in range(len(combo['markers']))),'count':sum(per),'sections':per,'arms':{arm:sum(v for s,v in zip(data['sections'],per) if s['pla_type']==arm) for arm in ('HK1','PFKP')}})
    return _clean({'sections':sections,'arms':arms,'intersections':intersections,'window':[grid['x_edges'][0],grid['x_edges'][-1],grid['y_edges'][0],grid['y_edges'][-1]],'measurement':metric,'warnings':warnings,'window_edge_policy':REGISTRY['window_edge_policy'],'coverage_verified':False})
