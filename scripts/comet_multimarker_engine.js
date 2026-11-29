/* Exact section-first multi-marker arithmetic; no alignment, smoothing or inference. */
(function(scope){
'use strict';
let registry;
if(typeof module==='object'&&module.exports)registry=require('../metadata/multimarker_calculations.json');
else registry=JSON.parse(document.getElementById('comet-multimarker-registry').textContent);
const MEASUREMENTS=registry.measurements,COMPARISONS=registry.comparisons;
const finite=v=>typeof v==='number'&&Number.isFinite(v), arr=(n,v=0)=>Array(n).fill(v), clean=v=>finite(v)?v:null;
function compare(r,h,c='absolute_difference'){
 if(!COMPARISONS.some(x=>x.id===c))throw Error('Unknown comparison');
 if(!finite(r)||!finite(h))return null;
 if(c==='percent_change')return h!==0?clean(100*(r-h)/h):null;
 if(c==='log2_fold_change')return r>0&&h>0?clean(Math.log2(r/h)):null;
 return r-h;
}
function quantile(values,q){if(!values.length)return null;const s=values.slice().sort((a,b)=>a-b),p=(s.length-1)*q,l=Math.floor(p),u=Math.ceil(p);return s[l]+(p-l)*(s[u]-s[l]);}
function validate(data,o){
 const m=MEASUREMENTS.find(m=>m.id===(o.measurement||'pla_count')),marker=o.marker||'chat';if(!m)throw Error('Unknown measurement');
 const available=new Set(data.markers.map(x=>x.id));if(m.needsMarker&&!available.has(marker))throw Error('Marker unavailable');
 const ids=data.sections.map(s=>s.section_id);if(ids.length!==12)throw Error('Exactly twelve physical sections are required for this cohort');const assignments=new Map();for(const s of data.sections){if(!assignments.has(s.animal_id))assignments.set(s.animal_id,new Set());assignments.get(s.animal_id).add(s.condition);}if(assignments.size!==6||Array.from(assignments.values()).some(v=>v.size!==1))throw Error('Six animals with consistent condition assignments across arms required');if(new Set(ids).size!==ids.length)throw Error('Repeated section identities cannot increase replication');
 for(const arm of ['HK1','PFKP'])for(const c of ['Homecage','Running']){const g=data.sections.filter(s=>s.pla_type===arm&&s.condition===c);if(g.length!==3||new Set(g.map(s=>s.animal_id)).size!==3)throw Error('Three distinct animal sections per arm/condition required');}
 const cutoff=o.areaCutoff===undefined?(o.area_cutoff===undefined?.1:o.area_cutoff):o.areaCutoff;if(!finite(cutoff)||cutoff<0)throw Error('Finite nonnegative area cutoff required');
 const combo=o.combination;if(m.id.startsWith('combination_')&&!combo)throw Error('Select markers for a combination');
 if(combo){const ms=combo.markers||[];if(ms.length<1||ms.length>4||new Set(ms).size!==ms.length)throw Error('Choose one to four distinct combination markers');if(ms.some(x=>!available.has(x)))throw Error('Combination marker unavailable');const mode=combo.mode||'all';if(!['all','any','explicit'].includes(mode))throw Error('Unknown combination mode');if(mode==='explicit'){const p=combo.positive||[],n=combo.negative||[];if(p.some(x=>n.includes(x))||new Set([...p,...n]).size!==ms.length||[...p,...n].some(x=>!ms.includes(x)))throw Error('Explicit combinations constrain every selected marker exactly once');}}
 if(combo&&!m.id.startsWith('combination_'))throw Error('Marker combinations apply only to combination count/fraction measurements');
 if(m.id.startsWith('partner_')&&combo)throw Error('PLA combinations do not filter independent partner objects');compare(1,1,o.comparison||'absolute_difference');return {metric:m,marker,cutoff};
}
function gridFor(data,o,partner=false,one=false){
 const base=(data.grid||data.grid100),xe=base.x_edges,ye=base.y_edges,b=o.window||[xe[0],xe[xe.length-1],ye[0],ye[ye.length-1]];
 if(b.length!==4||b.some(v=>!finite(v))||b[0]>=b[1]||b[2]>=b[3])throw Error('Finite increasing rectangular coordinate window required');
 let x0=Math.max(b[0],xe[0]),x1=Math.min(b[1],xe[xe.length-1]),y0=Math.max(b[2],ye[0]),y1=Math.min(b[3],ye[ye.length-1]),width=o.width===undefined?100:o.width;const warnings=[];
 if(x0>=x1||y0>=y1)throw Error('Window does not intersect recorded grid');if(!finite(width)||width<=0)throw Error('Positive finite calculated bin width required');
 if(partner){if(width!==100)warnings.push('Partner-object summaries use the supplied 100-unit grid; finer partner-object bins are unavailable.');width=100;const snapped=[Math.max(xe[0],xe[0]+Math.floor((x0-xe[0])/100)*100),Math.min(xe[xe.length-1],xe[0]+Math.ceil((x1-xe[0])/100)*100),Math.max(ye[0],ye[0]+Math.floor((y0-ye[0])/100)*100),Math.min(ye[ye.length-1],ye[0]+Math.ceil((y1-ye[0])/100)*100)];if(snapped.some((v,i)=>v!==[x0,x1,y0,y1][i]))warnings.push('Partner window expanded to complete 100-unit cells; no sub-bin partner positions are inferred.');[x0,x1,y0,y1]=snapped;}
 const edgePolicy={right_inclusive:x1===xe[xe.length-1],top_inclusive:y1===ye[ye.length-1],edge_policy:registry.window_edge_policy};if(one)return {grid:{x_edges:[x0,x1],y_edges:[y0,y1],bin_width:null,...edgePolicy},warnings};
 let coarsened=false;while(Math.ceil((x1-x0)/width)*Math.ceil((y1-y0)/width)>160000){width*=2;coarsened=true;}if(coarsened)warnings.push('Calculated bins coarsened to keep the map within 160,000 cells; narrow the window for finer detail.');
 const edges=(lo,hi)=>Array.from({length:Math.ceil((hi-lo)/width)},(_,i)=>lo+i*width).concat([hi]);return {grid:{x_edges:edges(x0,x1),y_edges:edges(y0,y1),bin_width:width,...edgePolicy},warnings};
}
function bin(edges,v){if(!finite(v)||v<edges[0]||v>edges[edges.length-1])return -1;if(v===edges[edges.length-1])return edges.length-2;let l=0,h=edges.length-1;while(l+1<h){const mid=(l+h)>>1;if(v<edges[mid])h=mid;else l=mid;}return l;}
function cell(x,y,g){if((g.right_inclusive===false&&x===g.x_edges[g.x_edges.length-1])||(g.top_inclusive===false&&y===g.y_edges[g.y_edges.length-1]))return -1;const ix=bin(g.x_edges,x),iy=bin(g.y_edges,y);return ix<0||iy<0?-1:iy*(g.x_edges.length-1)+ix;}
function population(s,marker,m,combo){
 const n=s.x.length,fields=['x','y','area','intensity','nearest_neighbor_distance'],p={};for(const k of fields){p[k]=s[k]||arr(n,null);if(p[k].length!==n)throw Error('Canonical arrays must index every PLA');}
 const f=(s.markers||{})[marker];for(const k of ['flag','overlap_area','overlap_percent']){p[k]=f?f[k]:arr(n,null);if(p[k].length!==n)throw Error('Marker arrays must index canonical PLA');}
 p.known=arr(n,true);p.selected=arr(n,true);
 if(combo){for(const id of combo.markers)if(!s.markers[id]||s.markers[id].flag.length!==n)throw Error('Marker arrays must index canonical PLA');const linked=s.linked_eligible||arr(n,false);if(linked.length!==n)throw Error('Linkage eligibility must index canonical PLA');for(let i=0;i<n;i++){const flags=combo.markers.map(id=>s.markers[id].flag[i]);p.known[i]=!!linked[i]&&flags.every(v=>v===0||v===1);const mode=combo.mode||'all';p.selected[i]=p.known[i]&&(mode==='all'?flags.every(v=>v===1):mode==='any'?flags.some(v=>v===1):combo.markers.every((id,j)=>flags[j]===((combo.positive||[]).includes(id)?1:0)));}}
 else if(m.needsMarker){if(!f)throw Error('Marker section export unavailable');const own=f.unlinked||{},linked=s.linked_eligible||arr(n,true);if(Object.keys(own).length){for(const k of [...fields,'flag','overlap_area','overlap_percent'])p[k]=p[k].filter((v,i)=>linked[i]).concat(own[k]||arr((own.x||[]).length,null));p.known=arr(p.x.length,true);p.selected=arr(p.x.length,true);}}
 return p;
}
function section(s,g,m,marker,cutoff,combo,data){
 const size=(g.x_edges.length-1)*(g.y_edges.length-1),id=m.id,meta={section_id:s.section_id,animal_id:s.animal_id,condition:s.condition,pla_type:s.pla_type};
 if(id.startsWith('partner_')){
  const p=(s.partners||{})[marker];if(!p)throw Error('Partner section summary unavailable');const base=(data.grid||data.grid100),nx=base.x_edges.length-1,stats={};for(const k of ['count','associated_count','area_sum','intensity_sum','bad_area','bad_intensity','bad_flag'])stats[k]=arr(size);
  const indices=p.indices||p.count.map((v,i)=>i);for(let j=0;j<indices.length;j++){const ix=indices[j]%nx,iy=Math.floor(indices[j]/nx),b=cell(base.x_edges[ix]+50,base.y_edges[iy]+50,g);if(b<0)continue;for(const k of Object.keys(stats))stats[k][b]+=(p[k]||[])[j]||0;}
  const n=stats.count,num=id==='partner_count'?n:id==='partner_associated_fraction'?stats.associated_count.map(v=>100*v):id==='partner_mean_area'?stats.area_sum:stats.intensity_sum,den=id==='partner_count'?arr(size,1):n,bad=stats[id==='partner_associated_fraction'?'bad_flag':id==='partner_mean_area'?'bad_area':'bad_intensity'];
  const values=num.map((v,b)=>id==='partner_count'?v:den[b]>0&&!bad[b]?v/den[b]:null),plaCount=arr(size);for(let i=0;i<s.x.length;i++){const b=cell(s.x[i],s.y[i],g);if(b>=0)plaCount[b]++;}return {record:{...meta,values,numerator:num,denominator:den,pla_count:plaCount,eligible_count:n,unknown_count:stats.bad_flag},population:null};
 }
 const p=population(s,marker,m,combo),n=arr(size),eligible=arr(size),unknown=arr(size),selectedIndices=[],bins=[];
 for(let i=0;i<p.x.length;i++){const b=cell(p.x[i],p.y[i],g);if(b<0)continue;if(p.known[i])eligible[b]++;else unknown[b]++;if(p.selected[i]){n[b]++;selectedIndices.push(i);bins.push(b);}}
 const sums={area:arr(size),intensity:arr(size),nearest:arr(size),overlap:arr(size),pct:arr(size),pospct:arr(size),large:arr(size),k:arr(size),ma:arr(size),marklarge:arr(size),posn:arr(size)};
 const bad={area:arr(size),intensity:arr(size),nearest:arr(size),flag:arr(size),markarea:arr(size),overlap:arr(size),pct:arr(size),pospct:arr(size)};const buckets=new Map();
 for(let j=0;j<selectedIndices.length;j++){
  const i=selectedIndices[j],b=bins[j],a=p.area[i],iv=p.intensity[i],f=p.flag[i],ov=p.overlap_area[i],pv=p.overlap_percent[i],nv=p.nearest_neighbor_distance[i],ga=finite(a)&&a>=0,gi=finite(iv),gf=f===0||f===1,go=finite(ov)&&ov>=0,gp=finite(pv)&&pv>=0&&pv<=100.0001,gn=finite(nv)&&nv>=0,pos=gf&&f===1;
  if(ga){sums.area[b]+=a;if(a>=cutoff)sums.large[b]++;}else bad.area[b]++;
  if(gi)sums.intensity[b]+=iv;else bad.intensity[b]++;if(gn)sums.nearest[b]+=nv;else bad.nearest[b]++;
  if(!gf)bad.flag[b]++;if(pos){sums.k[b]++;if(ga){sums.ma[b]+=a;if(a>=cutoff)sums.marklarge[b]++;}else bad.markarea[b]++;sums.posn[b]++;if(gp)sums.pospct[b]+=pv;else bad.pospct[b]++;}
  if(go)sums.overlap[b]+=ov;else bad.overlap[b]++;if(gp)sums.pct[b]+=pv;else bad.pct[b]++;
  if(['median_pla_area','p90_pla_area','pla_area_iqr','pla_area_cv','median_pla_intensity','median_overlap_percent','median_positive_overlap_percent'].includes(id)){
   const v=id==='median_pla_intensity'?iv:id.includes('overlap')?pv:a,good=id==='median_pla_intensity'?gi:id.includes('overlap')?gp:ga,keep=!id.includes('positive')||pos;
   if(keep&&good){if(!buckets.has(b))buckets.set(b,[]);buckets.get(b).push(v);}
  }
 }
 let numerator=arr(size),denominator=arr(size,1),values=arr(size,null);const quant=['median_pla_area','p90_pla_area','pla_area_iqr','pla_area_cv','median_pla_intensity','median_overlap_percent','median_positive_overlap_percent'].includes(id);
 for(let b=0;b<size;b++){
  let num=0,den=1,invalid=0,v=null;
  if(id==='pla_count'||id==='combination_count')num=n[b];
  else if(id==='combination_fraction'){num=n[b];den=eligible[b];}
  else if(id==='section_pla_share'){num=100*n[b];den=s.x.length;}
  else if(id==='large_pla_count'||id==='small_pla_count'||id==='large_pla_fraction'){num=id==='small_pla_count'?n[b]-sums.large[b]:sums.large[b];if(id==='large_pla_fraction')den=n[b];invalid=bad.area[b];}
  else if(id==='total_pla_area'||id==='mean_pla_area'){num=sums.area[b];if(id==='mean_pla_area')den=n[b];invalid=bad.area[b];}
  else if(id==='mean_pla_intensity'){num=sums.intensity[b];den=n[b];invalid=bad.intensity[b];}
  else if(id==='mean_pla_nearest_neighbor_distance'){num=sums.nearest[b];den=n[b];invalid=bad.nearest[b];}
  else if(id==='marker_associated_pla_count'||id==='marker_associated_pla_fraction'||id==='marker_associated_pla_percent'){num=(id==='marker_associated_pla_percent'?100:1)*sums.k[b];if(id!=='marker_associated_pla_count')den=n[b];invalid=bad.flag[b];}
  else if(id==='marker_associated_large_pla_count'){num=sums.marklarge[b];invalid=bad.flag[b]+bad.markarea[b];}
  else if(id==='marker_associated_pla_mean_area'){num=sums.ma[b];den=sums.k[b];invalid=bad.flag[b]+bad.markarea[b];}
  else if(id==='marker_associated_pla_area_fraction'){num=sums.ma[b];den=sums.area[b];invalid=bad.flag[b]+bad.area[b];}
  else if(id==='overlap_total_area'||id==='overlap_area_fraction'){num=(id==='overlap_area_fraction'?100:1)*sums.overlap[b];if(id==='overlap_area_fraction')den=sums.area[b];invalid=bad.overlap[b]+(id==='overlap_area_fraction'?bad.area[b]:0);}
  else if(id==='mean_overlap_percent'||id==='mean_positive_overlap_percent'){const positive=id.includes('positive');num=positive?sums.pospct[b]:sums.pct[b];den=positive?sums.posn[b]:n[b];invalid=positive?bad.pospct[b]+bad.flag[b]:bad.pct[b];}
  if(quant){const a=buckets.get(b)||[];den=id.includes('positive')?sums.posn[b]:n[b];num=null;invalid=id==='median_pla_intensity'?bad.intensity[b]:id.includes('positive')?bad.pospct[b]+bad.flag[b]:id.includes('overlap')?bad.pct[b]:bad.area[b];if(a.length){if(id==='pla_area_cv'){const mean=a.reduce((x,y)=>x+y,0)/a.length;v=a.length>=2&&mean>0?Math.sqrt(a.reduce((x,y)=>x+(y-mean)**2,0)/a.length)/mean:null;}else if(id==='pla_area_iqr')v=quantile(a,.75)-quantile(a,.25);else v=quantile(a,id==='p90_pla_area'?.9:.5);}}
  else v=den>0?num/den:null;
  values[b]=invalid||(combo&&eligible[b]===0&&unknown[b]>0)?null:clean(v);numerator[b]=num;denominator[b]=den;
 }
 return {record:{...meta,values,numerator,denominator,pla_count:n,eligible_count:eligible,unknown_count:unknown.map((v,b)=>v+(m.needsMarker?bad.flag[b]:0))},population:{...p,selectedIndices}};
}
function armResults(sections,comparison){const out={};const size=sections[0].values.length;for(const arm of ['HK1','PFKP']){const means={},counts={};for(const c of ['Homecage','Running']){const group=sections.filter(s=>s.pla_type===arm&&s.condition===c),n=arr(size),sum=arr(size);for(const s of group)for(let b=0;b<size;b++)if(finite(s.values[b])){n[b]++;sum[b]+=s.values[b];}means[c]=sum.map((v,b)=>n[b]?v/n[b]:null);counts[c]=n;}out[arm]={homecage_mean:means.Homecage,running_mean:means.Running,comparison_value:means.Running.map((r,b)=>compare(r,means.Homecage[b],comparison)),homecage_valid_section_n:counts.Homecage,running_valid_section_n:counts.Running,support:Array.from({length:size},(_,b)=>sections.filter(s=>s.pla_type===arm&&s.pla_count[b]>0).length)};}return out;}
function displayMask(data,g,arm){
 const nx=g.x_edges.length-1,ny=g.y_edges.length-1,recorded=(data.display_domain||{})[arm];if(!recorded)return arr(nx*ny,true);
 const base=data.grid||data.grid100,bx=base.x_edges,by=base.y_edges,bn=bx.length-1,bm=by.length-1,source=recorded.flat(),stride=bn+1,integral=new Uint32Array((bn+1)*(bm+1));
 for(let y=0;y<bm;y++){let sum=0;for(let x=0;x<bn;x++){sum+=source[y*bn+x]?1:0;integral[(y+1)*stride+x+1]=integral[y*stride+x+1]+sum;}}
 const lower=(e,v)=>{let lo=0,hi=e.length;while(lo<hi){const mid=(lo+hi)>>1;if(e[mid]<v)lo=mid+1;else hi=mid;}return lo;};
 const xr=Array.from({length:nx},(_,i)=>[Math.max(0,bin(bx,g.x_edges[i])),Math.min(bn,lower(bx,g.x_edges[i+1]))]),yr=Array.from({length:ny},(_,i)=>[Math.max(0,bin(by,g.y_edges[i])),Math.min(bm,lower(by,g.y_edges[i+1]))]),out=arr(nx*ny,false);
 for(let y=0;y<ny;y++)for(let x=0;x<nx;x++){const [x0,x1]=xr[x],[y0,y1]=yr[y];out[y*nx+x]=integral[y1*stride+x1]-integral[y0*stride+x1]-integral[y1*stride+x0]+integral[y0*stride+x0]>0;}return out;
}
function maskArms(data,grid,arms){for(const arm of ['HK1','PFKP']){const domain=displayMask(data,grid,arm);for(let b=0;b<domain.length;b++)if(!domain[b])for(const k of ['homecage_mean','running_mean','comparison_value'])arms[arm][k][b]=null;}}

function calculate(data,o={}){const {metric,marker,cutoff}=validate(data,o),{grid,warnings}=gridFor(data,o,metric.id.startsWith('partner_')),sections=data.sections.map(s=>section(s,grid,metric,marker,cutoff,o.combination,data).record),arms=armResults(sections,o.comparison||'absolute_difference');maskArms(data,grid,arms);return {grid,measurement:metric,comparison:o.comparison||'absolute_difference',marker,sections,arms,warnings,coverage_verified:false};}
function summary(values){const v=values.filter(finite);return {n:v.length,mean:v.length?v.reduce((a,b)=>a+b,0)/v.length:null,median:quantile(v,.5),q25:quantile(v,.25),q75:quantile(v,.75)};}
function region(data,o={}){
 const {metric,marker,cutoff}=validate(data,o),{grid,warnings}=gridFor(data,o,metric.id.startsWith('partner_'),true),computed=[],sections=[];
 for(const s of data.sections){const {record,population:p}=section(s,grid,metric,marker,cutoff,o.combination,data);computed.push(record);const row={};for(const [k,v] of Object.entries(record))row[k]=Array.isArray(v)?v[0]:v;row.value=row.values;delete row.values;const matrix=s.transform&&s.transform.matrix;if(matrix){const det=matrix[0][0]*matrix[1][1]-matrix[0][1]*matrix[1][0];if(!det)throw Error('Section transform is singular');const corners=[];for(const x of grid.x_edges)for(const y of grid.y_edges){const dx=x-matrix[0][2],dy=y-matrix[1][2];corners.push([(matrix[1][1]*dx-matrix[0][1]*dy)/det,(-matrix[1][0]*dx+matrix[0][0]*dy)/det]);}row.native_window=[Math.min(...corners.map(p=>p[0])),Math.max(...corners.map(p=>p[0])),Math.min(...corners.map(p=>p[1])),Math.max(...corners.map(p=>p[1]))];}row.distribution={};for(const k of ['area','intensity','overlap_percent'])row.distribution[k]=summary(p?p.selectedIndices.map(i=>p[k][i]):[]);sections.push(row);}
 const arms=armResults(computed,o.comparison||'absolute_difference');for(const arm of ['HK1','PFKP']){const a=arms[arm];for(const k of Object.keys(a))a[k]=a[k][0];const group=sections.filter(s=>s.pla_type===arm),gaps=[],cases=[];for(const omitted of group){const h=group.filter(s=>s.section_id!==omitted.section_id&&s.condition==='Homecage'&&finite(s.value)).map(s=>s.value),r=group.filter(s=>s.section_id!==omitted.section_id&&s.condition==='Running'&&finite(s.value)).map(s=>s.value),gap=compare(r.length?r.reduce((a,b)=>a+b,0)/r.length:null,h.length?h.reduce((a,b)=>a+b,0)/h.length:null,o.comparison||'absolute_difference');cases.push({omitted_animal_id:omitted.animal_id,omitted_condition:omitted.condition,comparison_value:gap,homecage_valid_section_n:h.length,running_valid_section_n:r.length});if(finite(gap))gaps.push(gap);}a.leave_one_out_range=gaps.length?[Math.min(...gaps),Math.max(...gaps)]:[null,null];a.leave_one_out_cases=cases;}

 const intersections=[],combo=o.combination;if(combo)for(let mask=0;mask<2**combo.markers.length;mask++){const explicit={...combo,mode:'explicit',positive:combo.markers.filter((m,i)=>mask&(1<<i)),negative:combo.markers.filter((m,i)=>!(mask&(1<<i)))},per=data.sections.map(s=>{const p=population(s,marker,metric,explicit);let n=0;for(let i=0;i<p.x.length;i++)if(p.selected[i]&&cell(p.x[i],p.y[i],grid)>=0)n++;return n;}),byArm={};for(const arm of ['HK1','PFKP'])byArm[arm]=per.reduce((sum,v,i)=>sum+(data.sections[i].pla_type===arm?v:0),0);intersections.push({pattern:combo.markers.map((m,i)=>mask&(1<<i)?'1':'0').join(''),count:per.reduce((a,b)=>a+b,0),sections:per,arms:byArm});}
 return {sections,arms,intersections,window:[grid.x_edges[0],grid.x_edges[grid.x_edges.length-1],grid.y_edges[0],grid.y_edges[grid.y_edges.length-1]],measurement:metric,warnings,window_edge_policy:registry.window_edge_policy,coverage_verified:false};
}
const api={registry,MEASUREMENTS,COMPARISONS,calculate,region,compare,quantile,displayMask};if(typeof module==='object'&&module.exports)module.exports=api;scope.COMET_MULTIMARKER=api;
})(typeof window!=='undefined'?window:globalThis);
