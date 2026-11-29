/* Embedded inside the existing core script after its immutable source globals.
 * Selected statistics never replace C, the saved baseline used by alignment and
 * observed-support diagnostics. Rendered values are never capped numerically. */
let measurementId='pla_count',comparisonId='absolute_difference',areaCutoff=.1,markerId='chat';
const measurementCache=new Map(),sectionMetricMaps=new WeakMap(),mainHoverMatrices=new Map();
const measurementFeaturesBySection=new Map((DATA.measurement_features?.sections||[]).map(s=>[s.section_id,s]));
const measurementNumberFormatter=new Intl.NumberFormat(undefined,{maximumSignificantDigits:6});
const observedContextCache=new Map(),detailCalculationCache=new Map();
let measurementExportBusy=false;
const PNG_EXPORT_WIDTH=8000;
// View-dependent calculations are separate from C and all saved global grids.
const mainAdaptiveRecords=new Map(),mainAdaptiveViewports=new Map(),mainAdaptiveContrasts=new Map(),mainPendingArms=new Set();
let mainAdaptiveScheduler=null,mainManualColor=false;
const mainInspections=new Map(),mainInspectionPins=new Map();
function mainInspectionEsc(value){return String(value??'undefined').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
function mainInspectionHTML(arm){
 const selected=mainInspections.get(arm),pinned=mainInspectionPins.get(arm)===true;
 const head='<div class="main-inspection-heading"><strong>'+mainInspectionEsc(selected?.title||'Inspect this map')+'</strong><button id="main-follow-hover-'+arm+'" type="button" '+(pinned?'':'disabled')+'>Resume hover</button></div>';
 if(!selected)return head+'<p class="main-inspection-note">Hover over a measured bin or exact object to read its values here. Click to pin the selection. Values stay below the image, without covering it.</p>';
 return head+'<p class="main-inspection-note">'+(pinned?'Pinned selection · click another bin/object to change it.':'Following hover · click a bin/object to pin it.')+' The table records the selected grid and coordinates.</p><table class="main-inspection-summary"><tbody>'+selected.summary.map(([label,value])=>'<tr><th scope="row">'+mainInspectionEsc(label)+'</th><td>'+mainInspectionEsc(value)+'</td></tr>').join('')+'</tbody></table>'+(selected.rows?.length?'<div class="table-wrap"><table class="source-table main-inspection-sections"><thead><tr>'+selected.columns.map(c=>'<th scope="col">'+mainInspectionEsc(c)+'</th>').join('')+'</tr></thead><tbody>'+selected.rows.map(row=>'<tr>'+row.map(v=>'<td>'+mainInspectionEsc(v)+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>':'')+'<p class="main-inspection-note">'+mainInspectionEsc(selected.note)+'</p>';
}
function updateMainInspection(arm,selection,pin=false){
 if(mainInspectionPins.get(arm)&&!pin)return;
 mainInspections.set(arm,selection);if(pin)mainInspectionPins.set(arm,true);
 const target=Q('main-inspection-'+arm);if(target){target.innerHTML=mainInspectionHTML(arm);wireMainInspection(arm);}
}
function wireMainInspection(arm){const button=Q('main-follow-hover-'+arm);if(button)button.onclick=()=>{mainInspectionPins.delete(arm);const target=Q('main-inspection-'+arm);if(target){target.innerHTML=mainInspectionHTML(arm);wireMainInspection(arm);}};}
function mainInspectionSelection(arm,event,context){
 const point=event?.points?.find(p=>p.data?.meta?.kind==='exact-pla-point')||event?.points?.find(p=>p.data?.meta?.kind==='selected-measurement');if(!point)return null;
 if(point.data.meta.kind==='exact-pla-point'){
  const v=point.customdata||[],source=C.sections.find(s=>s.section_id===v[0]),p=MR.pla_points.find(s=>s.section_id===v[0]);
  return {title:'Exact PLA object · '+v[0],summary:[['Canonical source object ID',v[1]],['Source CSV row',v[2]],['Condition',source?.condition||'not supplied'],['Animal',source?.animal_id||'not supplied'],['Aligned midpoint X',formatMeasurement(point.x)],['Aligned midpoint Y',formatMeasurement(point.y)],['Native midpoint X',formatMeasurement(v[3])],['Native midpoint Y',formatMeasurement(v[4])],['PLA area',formatMeasurement(v[5])+' exported µm²'],['PLA intensity',formatMeasurement(v[6])+' exported units'],['ChAT association flag',v[7]],['Source CSV',source?.source?.filename||source?.source?.path||p?.source_filename||'See section/source registry'],['Source SHA256',p?.source_sha256||source?.source?.sha256||'not supplied']],note:'Exact exported bounding-box midpoint context, not a microscopy pixel, cell identity or signed measurement difference. No object sampling.'};
 }
 const v=point.customdata;if(!v||v.length<10)return null;const iy=v[4],ix=v[5],{grid,analysis,record,key,width}=context,d=analysis.arms[arm],values=new Map(analysis.sections.map(s=>[s.section_id,s.values]));
 const sources=record?.sourceSections||C.sections,rows=sources.filter(s=>s.pla_type===arm).map(s=>{
  const measured=values.get(s.section_id)?.[iy]?.[ix],raw=s.pla_counts?.[iy]?.[ix],chat=record?'Unavailable on fine grid':s.chat_counts?.[iy]?.[ix],support=record?raw>0:s.observed_support?.[iy]?.[ix];
  return [s.section_id+' / '+s.animal_id,s.condition,formatMeasurement(measured),raw,chat,support?'Detections observed':'No detections observed',Number.isFinite(measured)?'Defined':'Undefined'];
 });
 const units=metricUnits(key==='difference'),displayed=key==='difference'?d.difference?.[iy]?.[ix]:d[key]?.[iy]?.[ix];
 return {title:measurementMeta().label+' · TDP43–'+arm,summary:[['Calculated bin width',width+' export-coordinate units'],['Aligned X bin','['+formatMeasurement(grid.x_edges[ix])+', '+formatMeasurement(grid.x_edges[ix+1])+')'],['Aligned Y bin','['+formatMeasurement(grid.y_edges[iy])+', '+formatMeasurement(grid.y_edges[iy+1])+')'],['Displayed value',formatMeasurement(displayed)+' '+units],['Homecage mean',formatMeasurement(v[0])+' '+metricUnits()],['Running mean',formatMeasurement(v[1])+' '+metricUnits()],['Signed R − H',formatMeasurement(v[11])+' '+(measurementMeta().difference_units||metricUnits())],['Defined section N','Homecage '+v[8]+'/3; Running '+v[9]+'/3'],[record?'Fine-bin PLA-support N':'Observed PLA/ChAT-support N','Homecage '+v[2]+'; Running '+v[3]],['Measurement status',v[10]||'defined']],columns:['Section / animal','Condition','Section value','Raw PLA','Raw ChAT','Observed support','Measurement'],rows,note:'Compute the measurement within each section, then average defined section values equally by condition. Counts and sums retain assumed empty-bin zeros. Coverage remains uncertain. A pinned table preserves the selected bin even after the viewport changes.'};
}
function mainRecord(arm){const value=mainAdaptiveRecords.get(arm);return value?.signature===measurementKey()?value:null;}
function mainViewport(arm){return mainAdaptiveViewports.size?mainAdaptiveViewports.get(arm)||null:sharedViewport;}
function mainAdaptiveSnapshot(){return {arms:Object.fromEntries(arms.map(arm=>{const r=mainRecord(arm);return [arm,r?{binWidth:r.binWidth,window:r.window,exactObjectCount:r.objectContext?.total||0,drawnObjectCount:r.objectContext?.objectPoints?.length||0,boxes:r.objectContext?.objectBoxes?.length||0}:null];})),source_grids_unchanged:true};}
function mainAutomaticDetail(){const choice=Q('grid-resolution')?.value;return !choice||choice==='auto';}
function mainAdaptiveEnabled(){return mainAutomaticDetail()&&!!window.COMET_ADAPTIVE_ZOOM&&!!MR.resolutions?.['100']&&measurementFeaturesAvailable()&&exploratory();}
function mainAdaptiveReset(clearView=false){mainAdaptiveScheduler?.invalidate();mainAdaptiveRecords.clear();mainPendingArms.clear();for(const a of arms){const plot=Q('difference-'+a);if(plot)plot.__cometMainGestureActive=false;}if(clearView){mainAdaptiveViewports.clear();sharedViewport=null;}}
function mainWholeFieldReset(){
 mainAdaptiveReset(true);mainAdaptiveContrasts.clear();mainInspections.clear();mainInspectionPins.clear();
 if(Q('measurement-export-region'))Q('measurement-export-region').value='whole';
 return renderDifferences();
}
function deferMainWholeFieldReset(){
 // Plotly updates its active modebar button after a custom click returns.
 // Replacing the graph during that callback destroys the modebar too early.
 return new Promise((resolve,reject)=>setTimeout(()=>{
  Promise.resolve().then(mainWholeFieldReset).then(resolve,reject);
 },0));
}
function mainAdaptivePlotConfig(base){
 const icon=typeof Plotly!=='undefined'&&Plotly.Icons?.autoscale||{width:1000,height:1000,path:'M150,450L500,150L850,450L800,500L750,450L750,850L550,850L550,600L450,600L450,850L250,850L250,450L200,500Z'};
 return {...base,doubleClick:false,
  modeBarButtonsToRemove:[...new Set([...(base.modeBarButtonsToRemove||[]),'resetScale2d','autoScale2d'])],
  modeBarButtonsToAdd:[...(base.modeBarButtonsToAdd||[]),{name:'Reset to whole field',icon,click:deferMainWholeFieldReset}]};
}
function mainEnsureDetails(dimensions={}){
 if(!mainAdaptiveEnabled())return;
 for(const a of arms){const range=mainAdaptiveViewports.get(a);if(!range){mainAdaptiveRecords.delete(a);continue;}
  const plot=Q('difference-'+a),planned=window.COMET_ADAPTIVE_ZOOM.plan(range,MR.resolutions['100'].grid,{baseWidth:Number(resolution),pixelWidth:dimensions.width||Math.max(300,(plot?.clientWidth||700)-130),pixelHeight:dimensions.height||Math.max(300,(plot?.clientHeight||560)-120)});
  if(!planned.active){mainAdaptiveRecords.delete(a);continue;}
  const previous=mainRecord(a);if(previous&&previous.binWidth===planned.binWidth&&JSON.stringify(previous.window)===JSON.stringify(planned.window))continue;
  const detail=window.COMET_DETAIL_GRID.calculate({base:MR.resolutions['100'],points:MR.pla_points,features:DATA.measurement_features,window:planned.window,binWidth:planned.binWidth,halfOpen:true,id:measurementId,areaCutoff,marker:markerId,comparison:comparisonId});
  mainAdaptiveRecords.set(a,{...detail,...planned,signature:measurementKey(),viewport:{x:range.x.slice(),y:range.y.slice()}});
 }
}
function mainZoomObserved(arm,event,plot,range,gestureStream=false){
 const reset=event['xaxis.autorange']===true||event['yaxis.autorange']===true,linked=Q('linked-map-zoom').checked,targets=linked?arms:[arm];
 const wasGesturing=plot.__cometMainGestureActive===true,previous=mainAdaptiveViewports.get(arm),unchanged=!reset&&previous&&['x','y'].every(axis=>previous[axis].every((v,i)=>Math.abs(v-range[axis][i])<1e-7));
 // Plotly emits many intermediate ranges while a rectangle or wheel gesture is
 // still active. Save those ranges for context, but leave its graph untouched.
 // Redrawing in that stream changes the coordinate frame beneath the gesture.
 for(const a of targets){const target=Q('difference-'+a);if(target)target.__cometMainGestureActive=gestureStream;}
 if(!gestureStream&&unchanged&&!wasGesturing&&!mainPendingArms.size)return;
 for(const a of targets){mainPendingArms.add(a);if(reset){mainAdaptiveRecords.delete(a);mainAdaptiveViewports.delete(a);}else mainAdaptiveViewports.set(a,{x:range.x.slice(),y:range.y.slice()});}
 if(reset&&!mainAdaptiveViewports.size)sharedViewport=null;
 if(!mainAdaptiveEnabled()){if(reset)renderDifferences();return;}
 if(!mainAdaptiveScheduler)mainAdaptiveScheduler=window.COMET_ADAPTIVE_ZOOM.createScheduler({delay:220});
 const status=Q('automatic-detail-status');status.dataset.state=gestureStream?'zooming':'calculating';status.dataset.viewport=JSON.stringify(range);
 status.textContent=gestureStream?'Zooming · the current calculated grid stays visible; exact detail updates when the gesture ends.':reset?'Restoring the saved whole-field bins…':'Zoom settled; calculating source objects for the displayed viewport…';
 if(gestureStream){mainAdaptiveScheduler.invalidate();return;}
 mainAdaptiveScheduler.request({arm,reset,range,targets,width:Math.max(300,plot.clientWidth-130),height:Math.max(300,plot.clientHeight-120)},async(request,current)=>{
  if(!current())return;
  mainPendingArms.clear();mainEnsureDetails(request);
  if([...mainAdaptiveRecords.values()].length)Q('measurement-export-region').value='zoom';
  if(!current())return;await renderMeasurementDifferences();
 }).catch(error=>{Q('automatic-detail-status').textContent='Automatic detail could not finish: '+String(error.message||error)+'. Saved grids and the detailed window remain available.';});
}
function mainAdaptiveScale(record,key,units){
 const baseline=colorDisplayScale(measurementResult(),key,Q('signed-range').value,units);
 if(!record)return {...baseline,detailContrast:false};
 if(mainManualColor||Q('main-detail-contrast')?.checked===false)return {...colorDisplayScale(record.calculation,key,Q('signed-range').value,units),detailContrast:false};
 const cacheKey=[measurementKey(),key,record.binWidth].join('|');
 if(!mainAdaptiveContrasts.has(cacheKey)){
  const signed=key==='difference',values=[];for(const a of arms)for(const row of record.calculation.arms[a][key])for(const v of row)if(Number.isFinite(v)&&v!==0)values.push(v);
  mainAdaptiveContrasts.set(cacheKey,window.COMET_ADAPTIVE_ZOOM.detailLimit(values,signed,.98));
 }
 const limit=mainAdaptiveContrasts.get(cacheKey),signed=key==='difference';
 return {...baseline,detailContrast:true,limit,zmin:signed?-limit:0,zmax:limit,rangeLabel:(signed?'±':'0–')+formatMeasurement(limit)+' '+units,
  countClipped:matrix=>matrix.reduce((n,row)=>n+row.filter(v=>Number.isFinite(v)&&(signed?Math.abs(v)>limit:v>limit)).length,0)};
}
function adaptiveHoverMatrix(arm,record){
 const analysis=record.calculation,d=analysis.arms[arm],sources=record.sourceSections||[],values=new Map(analysis.sections.map(s=>[s.section_id,s.values])),hv=validMetricN(d,'Homecage'),rv=validMetricN(d,'Running');
 const group=condition=>sources.filter(s=>s.pla_type===arm&&s.condition===condition),h=group('Homecage'),r=group('Running');
 const support=(g,iy,ix)=>g.reduce((n,s)=>n+(s.pla_counts[iy][ix]>0?1:0),0);
 const text=(g,iy,ix)=>g.map(s=>s.section_id+': '+formatMeasurement(values.get(s.section_id)?.[iy]?.[ix])+' (raw PLA '+s.pla_counts[iy][ix]+')').join(' | ');
 return d.difference.map((row,iy)=>row.map((v,ix)=>[d.homecage_mean[iy][ix],d.running_mean[iy][ix],support(h,iy,ix),support(r,iy,ix),iy,ix,text(r,iy,ix),text(h,iy,ix),hv[iy][ix],rv[iy][ix],d.missing_reason?.[iy]?.[ix]?.replace?.(/_/g,' ')||'defined',d.absolute_difference?.[iy]?.[ix]??v]));
}
function mainObjectContext(arm,record,view){
 const empty={traces:[],objectPoints:[],objectBoxes:[],total:0,note:''};if(!record?.pointDetail||!view)return empty;
 const pointOn=Q('main-exact-points')?.checked!==false,boxOn=Q('main-object-boxes')?.checked===true;
 if(!pointOn&&!boxOn)return empty;
 const bounds=window.COMET_ADAPTIVE_ZOOM.windowFromRanges(view,MR.resolutions['100'].grid);if(!bounds)return empty;
 const metaById=new Map(C.sections.map(s=>[s.section_id,s])),geometry=new Map((DATA.object_geometry?.sections||[]).map(s=>[s.section_id,s])),groups={Homecage:[],Running:[]};
 for(const p of MR.pla_points){const s=metaById.get(p.section_id);if(!s||s.pla_type!==arm||(Q('mean-view').value==='homecage_mean'&&s.condition!=='Homecage')||(Q('mean-view').value==='running_mean'&&s.condition!=='Running'))continue;
  const f=measurementFeaturesBySection.get(p.section_id),g=geometry.get(p.section_id),color=s.condition==='Running'?'#cc653b':'#2675ac';
  for(let i=0;i<p.x.length;i++)if(window.COMET_ADAPTIVE_ZOOM.inside(p.x[i],p.y[i],bounds,MR.resolutions['100'].grid)){
   const row={x:p.x[i],y:p.y[i],color,section_id:s.section_id,object_id:p.object_id?.[i],source_row:p.source_row?.[i],native_x:p.native_x?.[i],native_y:p.native_y?.[i],area_um2:f?.area_um2?.[i],intensity:f?.intensity?.[i],chat_flag:f?.markers?.chat?.[i],condition:s.condition};
   if(g){const w=g.width?.[i],h=g.height?.[i];row.box={xmin:g.xmin?.[i]??(Number.isFinite(w)?row.x-w/2:null),xmax:g.xmax?.[i]??(Number.isFinite(w)?row.x+w/2:null),ymin:g.ymin?.[i]??(Number.isFinite(h)?row.y-h/2:null),ymax:g.ymax?.[i]??(Number.isFinite(h)?row.y+h/2:null),color,section_id:s.section_id,object_id:row.object_id};}
   groups[s.condition].push(row);
  }
 }
 const objects=[...groups.Homecage,...groups.Running];empty.total=objects.length;
 if(objects.length>12000)return {...empty,note:objects.length.toLocaleString()+' exact objects in this viewport. Zoom closer to draw every object; none are sampled.'};
 const traces=[];
 for(const condition of conditions){const rows=groups[condition];if(!rows.length)continue;
  if(boxOn){const bx=[],by=[];for(const r of rows){const b=r.box;if(!b||![b.xmin,b.xmax,b.ymin,b.ymax].every(Number.isFinite))continue;bx.push(b.xmin,b.xmax,b.xmax,b.xmin,b.xmin,null);by.push(b.ymin,b.ymin,b.ymax,b.ymax,b.ymin,null);empty.objectBoxes.push(b);}
   if(bx.length)traces.push({type:'scatter',mode:'lines',x:bx,y:by,line:{color:rows[0].color,width:.8,simplify:false},hoverinfo:'skip',showlegend:false,meta:{kind:'exported-object-bounding-boxes',not_segmentation_contours:true}});
  }
  if(pointOn){traces.push({type:'scatter',mode:'markers',x:rows.map(r=>r.x),y:rows.map(r=>r.y),name:condition+' PLA positions',marker:{size:record.binWidth<=2?5:3.5,symbol:'circle-open',color:rows[0].color,opacity:.65,line:{width:.85,color:rows[0].color}},customdata:rows.map(r=>[r.section_id,r.object_id,r.source_row,r.native_x,r.native_y,r.area_um2,r.intensity,r.chat_flag]),showlegend:false,meta:{kind:'exact-pla-point',positions_only:true,sampled:false},hoverinfo:'none',hovertemplate:null});empty.objectPoints.push(...rows.map(({box,...r})=>r));}
 }
 return {...empty,traces,note:objects.length.toLocaleString()+' exact PLA objects; no sampling. Open blue rings = Homecage, orange rings = Running positions, not signed measurement values.'+(boxOn?(empty.objectBoxes.length?' Boxes are actual exported bounding rectangles, not segmentation contours.':' Exported bounding-box geometry is unavailable.'):'')};
}
function observedContextVisible(){return Q('show-object-context')?.checked!==false;}
function observedFootprintTraces(arm,layer='all',visible=true){
 if(!visible)return [];const geometry=DATA.context_geometry?.[arm];if(!geometry)return [];
 const traces=[];if(layer!=='outline'&&geometry.grid&&Array.isArray(geometry.footprint)){
  let cached=observedContextCache.get(arm);if(cached?.geometry!==geometry){cached={geometry,z:geometry.footprint.map(row=>row.map(v=>v?1:null))};observedContextCache.set(arm,cached);}
  traces.push({type:'heatmap',name:'Detected-object footprint context',x:geometry.grid.x_edges,y:geometry.grid.y_edges,z:cached.z,zmin:0,zmax:1,colorscale:[[0,'#f1f3f5'],[1,'#f1f3f5']],showscale:false,zsmooth:false,hoverinfo:'skip',hoverongaps:false,meta:{kind:'detected-object-context',not_tissue_boundary:true}});
 }
 if(layer!=='background'&&Array.isArray(geometry.x)&&Array.isArray(geometry.y))traces.push({type:'scatter',mode:'lines',name:'Detected-object footprint boundary',x:geometry.x,y:geometry.y,line:{color:'#75838e',width:1,simplify:false},showlegend:false,hoverinfo:'skip',connectgaps:false,cliponaxis:true,meta:{kind:'detected-object-outline',not_tissue_boundary:true}});
 return traces;
}
function detailAnalysis(){
 if(!mainAutomaticDetail()||!window.COMET_DETAIL_GRID?.calculate||!measurementFeaturesAvailable())return {grid:C.grid,calculation:measurementResult(),binWidth:Number(resolution),note:'Fixed '+resolution+'-unit saved bins. Boundary-bin values include the whole saved bin; exact PLA points are selected inside the window.'};
 const choices=[1,2,5,10,25,50,100],fits=width=>Math.ceil(focusWindow.xmax/width)-Math.floor(focusWindow.xmin/width)<=400&&Math.ceil(focusWindow.ymax/width)-Math.floor(focusWindow.ymin/width)<=400;
 const width=choices.find(fits);if(!width)throw Error('The detail window is too large for a 400 × 400 grid. Select a smaller window.');
 const note='Finest available detail: '+width+'-unit bins calculated from source coordinates; up to 400 × 400 bins.';
 const key=[measurementId,comparisonId,areaCutoff,markerId,width,focusWindow.xmin,focusWindow.xmax,focusWindow.ymin,focusWindow.ymax].join('|');if(detailCalculationCache.has(key))return {...detailCalculationCache.get(key),note};
 const result=window.COMET_DETAIL_GRID.calculate({base:MR.resolutions['100'],points:MR.pla_points,features:DATA.measurement_features,window:{...focusWindow},binWidth:width,id:measurementId,areaCutoff,marker:markerId,comparison:comparisonId});
 const record={...result,binWidth:width,note};detailCalculationCache.set(key,record);while(detailCalculationCache.size>2)detailCalculationCache.delete(detailCalculationCache.keys().next().value);return record;
}

function selectedExportOptions(arm){
 const key=Q('mean-view').value,comparison=key==='difference',scope=Q('measurement-export-region').value;
 let calculation=measurementResult(),grid=C.grid,z=shownMetricMatrix(arm,key),binWidth=Number(resolution),viewport;
 if(scope==='detail'){
  if(!focusWindow)selectDefaultFocus();const detail=detailAnalysis();calculation=detail.calculation;grid=detail.grid;z=metricDomainMatrix(calculation.arms[arm],calculation.arms[arm][key],comparison);binWidth=detail.binWidth;viewport={...focusWindow};
 }else if(scope==='zoom'){
  const record=mainRecord(arm),view=mainViewport(arm);if(view)viewport={xmin:Math.min(...view.x),xmax:Math.max(...view.x),ymin:Math.min(...view.y),ymax:Math.max(...view.y)};
  if(record){calculation=record.calculation;grid=record.grid;z=metricDomainMatrix(calculation.arms[arm],calculation.arms[arm][key],comparison);binWidth=record.binWidth;}
 }
 const units=metricUnits(comparison),scale=scope==='zoom'?mainAdaptiveScale(mainRecord(arm),key,units):colorDisplayScale(calculation,key,Q('signed-range').value,units),meta=measurementMeta(),objects=scope==='zoom'?mainRecord(arm)?.objectContext:null;
 return {arm,grid,z,objectPoints:objects?.objectPoints||[],objectBoxes:objects?.objectBoxes||[],pointRadius:2.5,objectPointStyle:'open',pointOpacity:.65,measurementLabel:meta.label+(meta.needsCutoff?' ('+(measurementId==='small_pla_count'?'small < ':'large ≥ ')+String(areaCutoff)+' exported µm²)':''),comparisonLabel:comparison?comparisonLabel():key==='running_mean'?'Running mean':'Homecage mean',units,colorScale:comparison?[[0,'#2166ac'],[.5,'#ffffff'],[1,'#b2182b']]:[[0,'#ffffff'],[.3,'#c1daed'],[.7,'#5896c4'],[1,'#174e79']],zmin:scale.zmin,zmax:scale.zmax,contextGeometry:DATA.context_geometry?.[arm],contextVisible:observedContextVisible(),viewport,binWidth,metadata:{measurement_id:measurementId,comparison_function:comparisonId,display:key,region:scope,marker:markerId,area_cutoff_exported_um2:areaCutoff,area_cutoff_applies:!!meta.needsCutoff,marker_applies:!!meta.needsMarker,bin_width_export_units:binWidth,averaging_policy:intensiveMeasurement()?'Equal mean of defined section values':'Equal mean of three section values; empty bins zero where defined',tissue_coverage_verified:false,context:'Metric-independent observed-object footprint, not a tissue boundary. No missing metric values are imputed.',source_features_sha256:DATA.measurement_feature_payload_sha256||null,source_count_payload_sha256:DATA.measurement_features?.source_count_payload_sha256||null}};
}
async function exportMeasurementImage(arm,format){
 if(measurementExportBusy)return;const status=Q('measurement-export-status'),buttons=['export-hk1-png','export-pfkp-png','export-hk1-svg','export-pfkp-svg'];
 measurementExportBusy=true;for(const id of buttons)Q(id).disabled=true;status.dataset.state='loading';status.textContent='Preparing '+arm+' '+format.toUpperCase()+'…';
 try{
  if(!window.COMET_VECTOR_EXPORT?.download)throw Error('The high-resolution export module is unavailable.');
  await new Promise(resolve=>setTimeout(resolve,0));const width=PNG_EXPORT_WIDTH;
  const options=selectedExportOptions(arm),filename='COMET_'+arm+'_'+measurementId+'_'+(Q('mean-view').value==='difference'?comparisonId:Q('mean-view').value)+'_'+options.binWidth+'_units_'+Q('measurement-export-region').value+'_cutoff_'+areaCutoff+'_marker_'+markerId+(format==='png'?'_'+width+'px':'_vector');
  const result=await window.COMET_VECTOR_EXPORT.download({...options,format,width,filename,onProgress:message=>{status.textContent=arm+': '+String(message);}});
  status.dataset.state='ready';status.textContent=arm+' '+format.toUpperCase()+' downloaded'+(result?.vector?' · resolution-independent vector tiles':result?.width?' · '+num(result.width)+' × '+num(result.height)+' pixels':'')+'. Same measured bins and coordinates; undefined values stay undefined.';
 }catch(error){status.dataset.state='error';status.textContent='Export failed: '+String(error?.message||error)+'. Try the scalable SVG export.';}
 finally{measurementExportBusy=false;for(const id of buttons)Q(id).disabled=!window.COMET_VECTOR_EXPORT?.download;}
}
function measurementMeta(){const meta=window.COMET_MEASUREMENTS?.MEASUREMENTS.find(m=>m.id===measurementId)||{id:'pla_count',label:'PLA count',units:'counts',empty_bin_rule:'assumed_zero',needsCutoff:false,needsMarker:false};if(!meta.needsMarker)return meta;const marker=(DATA.measurement_features?.available_markers||[]).find(m=>m.id===markerId)?.label||'ChAT';return {...meta,label:meta.label.replace('Marker-associated',marker+'-associated')};}
function measurementKey(){return [mode,resolution,measurementId,comparisonId,areaCutoff,markerId].join('|');}
function formatMeasurement(value){return value===null||value===undefined||!Number.isFinite(value)?'undefined':value===0?'0':measurementNumberFormatter.format(value);}
function comparisonLabel(){return comparisonId==='percent_change'?'100 × (Running − Homecage) / Homecage':comparisonId==='log2_fold_change'?'log₂(Running / Homecage)':'Running − Homecage';}
function metricUnits(comparison=false){if(comparison&&comparisonId==='percent_change')return '%';if(comparison&&comparisonId==='log2_fold_change')return 'log₂ fold change';const meta=measurementMeta();return comparison?(meta.difference_units||meta.units):meta.units;}
function intensiveMeasurement(){return measurementMeta().empty_bin_rule==='undefined';}
function measurementFeaturesAvailable(){const f=DATA.measurement_features;return !!(window.COMET_MEASUREMENTS?.calculate&&f?.schema_version==='comet-measurement-features-v1'&&Array.isArray(f.sections)&&f.sections.length>0&&f.validation?.all_selected_pla_objects_retained===true);}
function measurementResult(){
 if(!exploratory())return C;
 if(!measurementFeaturesAvailable()){if(measurementId!=='pla_count'||comparisonId!=='absolute_difference')throw Error('Validated object features are unavailable for this measurement');return C;}
 const key=measurementKey();if(measurementCache.has(key))return measurementCache.get(key);
 const result=window.COMET_MEASUREMENTS.calculate({...C,pla_points:MR.pla_points},DATA.measurement_features,measurementId,{areaCutoff,marker:markerId,comparison:comparisonId});
 measurementCache.set(key,result);while(measurementCache.size>2)measurementCache.delete(measurementCache.keys().next().value);return result;
}
function metricSectionMap(){const result=measurementResult();if(!sectionMetricMaps.has(result))sectionMetricMaps.set(result,new Map((result.sections||[]).map(s=>[s.section_id,s])));return sectionMetricMaps.get(result);}
function metricSectionValues(section){return metricSectionMap().get(section.section_id)?.values||section.pla_counts;}
function validMetricN(d,condition){return d[condition==='Running'?'running_valid_section_n':'homecage_valid_section_n']||d.homecage_mean.map(row=>row.map(v=>v===null?0:3));}
function metricDomainMatrix(d,matrix,comparison=false,domain=d.eligibility||d.displayable){return matrix.map((row,iy)=>row.map((value,ix)=>domain?.[iy]?.[ix]&&value!==null&&Number.isFinite(value)&&(!comparison||d.displayable?.[iy]?.[ix]!==false)?value:null));}
function shownMetricMatrix(arm,key){const d=measurementResult().arms[arm];return metricDomainMatrix(d,d[key],key==='difference',C.arms[arm].displayable);}
function contribution(arm,condition,iy,ix){return (C.sections||[]).filter(s=>String(s.pla_type).toUpperCase().includes(arm)&&String(s.condition).replace(/\s/g,'').toLowerCase()===condition.toLowerCase()&&(exploratory()||s.tissue_validity?.[iy]?.[ix])).map(s=>{
 if(!exploratory())return s.section_id+': PLA '+String(s.counts?.[iy]?.[ix]??'not supplied');
 return s.section_id+': '+measurementMeta().label+' '+formatMeasurement(metricSectionValues(s)?.[iy]?.[ix])+'; raw PLA '+String(s.pla_counts[iy][ix])+'; ChAT '+String(s.chat_counts[iy][ix])+'; observed support '+(s.observed_support[iy][ix]?'yes':'no, coverage uncertain');
 }).join(' | ')||'None';}
function hoverMatrix(a,d,hn,rn){
 const key=measurementKey()+'|'+a;if(mainHoverMatrices.has(key))return mainHoverMatrices.get(key);
 const hv=validMetricN(d,'Homecage'),rv=validMetricN(d,'Running'),metricMap=metricSectionMap(),domain=C.arms[a].displayable;
 // Resolve section/metric lookups once, rather than filtering the cohort and
 // rebuilding the request key six times for every one of 60,000 grid bins.
 const prepared=condition=>(C.sections||[]).filter(s=>s.pla_type===a&&s.condition===condition).map(s=>({id:s.section_id,values:metricMap.get(s.section_id)?.values||s.pla_counts,pla:s.pla_counts,chat:s.chat_counts,observed:s.observed_support}));
 const running=prepared('Running'),home=prepared('Homecage');
 const valuesAt=(entries,iy,ix)=>{let text='';for(const s of entries){if(text)text+=' | ';text+=s.id+': '+formatMeasurement(s.values[iy][ix])+' (raw PLA '+s.pla[iy][ix]+', ChAT '+s.chat[iy][ix]+'; observed '+(s.observed[iy][ix]?'yes':'no')+')';}return text||'None';};
 const outside='Outside the observed display domain; no exported objects in this bin. Coverage uncertain.';
 const matrix=d.difference.map((r,iy)=>r.map((v,ix)=>[d.homecage_mean[iy][ix],d.running_mean[iy][ix],hn[iy][ix],rn[iy][ix],iy,ix,domain[iy][ix]?valuesAt(running,iy,ix):outside,domain[iy][ix]?valuesAt(home,iy,ix):outside,hv[iy][ix],rv[iy][ix],d.missing_reason?.[iy]?.[ix]?.replace?.(/_/g,' ')||(!domain[iy][ix]?'outside observed display domain':'defined'),d.absolute_difference?.[iy]?.[ix]??v]));mainHoverMatrices.set(key,matrix);return matrix;
}
function applyMeasurementText(){
 const available=measurementFeaturesAvailable(),obs=exploratory();Q('measurement-function').disabled=!obs;Q('comparison-function').disabled=!obs||!available;
 for(const option of Q('measurement-function').options)option.disabled=!available&&option.value!=='pla_count';if(!obs)return;
 const meta=measurementMeta(),intensive=intensiveMeasurement(),context=meta.needsCutoff?' · '+(measurementId==='small_pla_count'?'small < ':'large ≥ ')+String(areaCutoff)+' exported µm²':'';
 Q('area-cutoff-control').hidden=!meta.needsCutoff;Q('marker-control').hidden=!meta.needsMarker;
 Q('custom-color-units').textContent=metricUnits(Q('mean-view').value==='difference');
 for(const link of Q('exploratory-downloads').querySelectorAll('a[download]'))link.hidden=measurementId!=='pla_count'||comparisonId!=='absolute_difference';
 Q('mean-view').options[0].textContent='Comparison map';Q('mean-view').options[1].textContent='Running mean';Q('mean-view').options[2].textContent='Homecage mean';
 Q('page-description').textContent='Explore measurements, compare conditions and inspect individual detections.';
 Q('page-heading').textContent='COMET spatial PLA explorer';
 Q('difference-intro').textContent='Choose a measurement and view. Hover for values; click to keep a selection.';
 Q('method-banner').textContent='Selected measurement: '+meta.label+context+'. '+(intensive?'A section-bin without the objects needed for this statistic is undefined, not zero. Each condition averages only its defined section values; measurement N is shown.':'Each condition averages three section values, including the formula-defined empty-bin zeros.')+' '+(comparisonId==='percent_change'?'Percent change is undefined when Homecage mean is zero.':comparisonId==='log2_fold_change'?'Log₂ fold change requires positive means in both conditions.':'Absolute comparison is Running mean − Homecage mean.')+' No pseudocounts are added. Current exploratory eligibility is preserved; coverage is uncertain.';
 Q('mode-status').textContent=intensive?'Defined-section average · coverage uncertain':'All 3 sections / condition · coverage uncertain';
 Q('current-policy-summary').textContent=intensive?'Current comparison is ready. Empty object statistics remain undefined; tissue coverage is uncertain.':'Current comparison is ready. Formula-defined empty section-bin values are zero; tissue coverage is uncertain.';
 Q('measurement-summary').textContent=comparisonLabel()+' · '+metricUnits()+' · '+(intensive?'Defined-section means; N shown.':'3 sections per condition; empty = 0.');
 Q('mean-view-note').textContent='Condition means average section-level '+meta.label.toLowerCase()+'. '+(intensive?'Defined measurement N may range from 0 to 3.':'Mean denominator = 3 per condition.')+' Observed-object N is a separate diagnostic.';
 Q('difference-guide').innerHTML='<details class="ui-disclosure"><summary>How to read this comparison</summary><div class="grid2 methods">'+guideCard('How to read this selected comparison','<p><strong>Measurement.</strong> '+esc(meta.label+context)+'. Units: '+esc(metricUnits())+'.</p><p><strong>Calculation.</strong> Compute one value per section and bin, average those section values by condition, then apply '+esc(comparisonLabel())+'. '+(intensive?'Undefined section values are omitted; defined-measurement N is explicit.':'All three section values enter, including assumed zeros.')+'</p><p><strong>Colors.</strong> Positive values are higher in Running; negative values are lower. White is a defined zero comparison. Gray includes unavailable measurements or undefined comparisons as well as locations outside the saved observed domain.</p>')+guideCard('Limits and next inspection','<p><strong>Missing values.</strong> '+(intensive?'No qualifying objects means an undefined mean, percentile or fraction.':'Empty section-bins contribute zero by the agreed exploratory rule.')+' Percent change requires nonzero Homecage mean; log₂ fold change requires positive means in both conditions. No pseudocount is added.</p><p><strong>Inspect.</strong> Read both means, measurement-specific N, raw observed-support diagnostics and individual section values. Area uses exported µm² labels; intensity is an exported measurement, not calibrated fluorescence. Object maps do not establish full tissue coverage.</p>')+'</div></details><div id="difference-readout" class="readout" hidden></div><button id="inspect-aligned-bin" hidden style="margin-top:10px">Inspect selected bin in alignment</button>';
 Q('inspect-aligned-bin').onclick=()=>{if(!reviewBin)return;Q('align-arm').value=reviewBin.arm;Q('align-frame').value='saved';Q('align-view').value='flat';camera='top';cameraRevision++;layerControls(true);showTab('alignment');renderAlignment();};
 Q('coverage-intro').textContent='Four unchanged observed-support maps count sections containing exported PLA or ChAT detections. This baseline diagnostic stays independent of the selected measurement; defined measurement N appears in comparison hover and section detail.';
 Q('focus-global-caption').textContent='Every cached PLA point inside the selected window is shown as source-location context, including points outside a selected size or marker numerator. The background shows the selected section-level measurement or its condition mean. '+(intensive?'Undefined section measurements are omitted; defined N is shown.':'All three section values enter, including assumed zeros.')+' Observed support remains a separate baseline diagnostic; tissue coverage is uncertain.';
}
function resetMeasurementRange(){
 mainManualColor=false;mainAdaptiveContrasts.clear();
 const units=metricUnits(Q('mean-view').value==='difference'),count=units.includes('count'),fraction=units.includes('fraction');
 const options=count?[100,50,25,10]:units==='%'?[500,200,100,50,25,10]:units==='log₂ fold change'?[8,4,2,1,.5]:fraction?[1,.5,.25,.1,.05]:[10,1,.5,.25,.1,.05,.025,.01];
 Q('signed-range').innerHTML='<option value="full">Full observed range</option>'+options.map(v=>'<option value="'+v+'">'+v+'</option>').join('');Q('signed-range').value=measurementId==='pla_count'&&comparisonId==='absolute_difference'?'25':'full';
 Q('custom-color-limit').value='';
}
function refreshMeasurementSelection(){
 mainInspections.clear();mainInspectionPins.clear();
 Q('measurement-error').hidden=true;measurementCache.clear();mainHoverMatrices.clear();focusMaxima.clear();mainAdaptiveReset();
 try{measurementResult();applyMeasurementText();renderDifferences();renderFocus();notifyView();}
 catch(error){Q('measurement-error').hidden=false;Q('measurement-error').textContent='This measurement could not be calculated: '+String(error?.message||error)+'. Saved alignment and support diagnostics are unchanged.';}
}
function initializeMeasurements(){
 if(Q('main-reset-zoom'))Q('main-reset-zoom').onclick=mainWholeFieldReset;
 for(const id of ['main-detail-contrast','main-exact-points','main-object-boxes'])if(Q(id))Q(id).onchange=()=>{
  if(id==='main-detail-contrast')mainAdaptiveContrasts.clear();
  renderDifferences();
 };
 if(Q('signed-range'))Q('signed-range').onchange=()=>{mainManualColor=true;renderDifferences();};
 if(Q('restore-signed-range'))Q('restore-signed-range').onclick=()=>{mainManualColor=true;Q('signed-range').value='full';renderDifferences();};
 const catalog=window.COMET_MEASUREMENTS?.MEASUREMENTS;if(catalog?.length){const old=Q('measurement-function').value;Q('measurement-function').innerHTML=catalog.map(m=>'<option value="'+esc(m.id)+'">'+esc(m.label)+'</option>').join('');Q('measurement-function').value=catalog.some(m=>m.id===old)?old:'pla_count';}
 Q('measurement-function').onchange=()=>{measurementId=Q('measurement-function').value;resetMeasurementRange();refreshMeasurementSelection();};
 Q('comparison-function').onchange=()=>{comparisonId=Q('comparison-function').value;resetMeasurementRange();refreshMeasurementSelection();};
 const applyCutoff=()=>{const raw=Q('area-cutoff').value,value=Number(raw);if(raw.trim()===''||!Number.isFinite(value)||value<0){Q('measurement-error').hidden=false;Q('measurement-error').textContent='Enter a finite, nonnegative area cutoff in exported µm².';return;}areaCutoff=value;resetMeasurementRange();refreshMeasurementSelection();};
 Q('apply-area-cutoff').onclick=applyCutoff;Q('area-cutoff').onchange=applyCutoff;Q('measurement-marker').onchange=()=>{markerId=Q('measurement-marker').value;refreshMeasurementSelection();};
 const applyColorLimit=()=>{const raw=Q('custom-color-limit').value,value=Number(raw);if(raw.trim()===''||!Number.isFinite(value)||value<=0){Q('measurement-error').hidden=false;Q('measurement-error').textContent='Enter a finite color-display limit greater than zero. Scientific values are never capped.';return;}Q('measurement-error').hidden=true;const choice=String(value),select=Q('signed-range');if(!Array.from(select.options).some(option=>option.value===choice)){const option=document.createElement('option');option.value=choice;option.textContent=choice;select.appendChild(option);}select.value=choice;renderDifferences();};
 Q('apply-color-limit').onclick=()=>{mainManualColor=true;applyColorLimit();};Q('custom-color-limit').onchange=()=>{mainManualColor=true;applyColorLimit();};
 Q('show-object-context').onchange=()=>{renderDifferences();renderFocus();if(!Q('panel-coverage').hidden)renderCoverage();notifyView();};
 Q('open-fine-detail').onclick=()=>{const workspace=Q('focus-workspace');if(workspace.hidden)renderFocus();workspace.scrollIntoView({behavior:'smooth',block:'start'});Q('focus-arm').focus({preventScroll:true});};
 for(const arm of ['HK1','PFKP'])for(const format of ['png','svg']){const button=Q('export-'+arm.toLowerCase()+'-'+format);button.disabled=!window.COMET_VECTOR_EXPORT?.download;button.onclick=()=>exportMeasurementImage(arm,format);}
}
async function renderMeasurementDifferences(){
 mainEnsureDetails();for(const arm of arms)if(!mainInspectionPins.get(arm))mainInspections.delete(arm);
 const generation=++mapGeneration,ready=available('differences'),key=Q('mean-view').value,difference=key==='difference',which=key==='running_mean'?'Running':'Homecage',analysis=measurementResult(),meta=measurementMeta(),units=metricUnits(difference),scale=colorDisplayScale(analysis,key,Q('signed-range').value,units);
 Q('minimum-observed').disabled=true;Q('signed-range').disabled=false;for(const option of Q('signed-range').options)option.textContent=scale.optionLabel(option.value);applyMeasurementText();
 // Keep the graph nodes alive across detail updates. Replacing a card during a
 // Plotly gesture invalidates hover timers and changes the drag coordinate frame.
 if(!ready||!arms.every(a=>Q('difference-'+a)&&Q('main-subtitle-'+a))){
  Q('difference-panels').innerHTML=arms.map(a=>'<article class="card"><div class="card-head"><div><h3>TDP43–'+a+'</h3><p id="main-subtitle-'+a+'"></p></div><span id="main-statistic-tag-'+a+'" class="tag"></span></div>'+(ready?'<div id="difference-'+a+'" class="plot"></div><div id="main-inspection-'+a+'" class="main-inspection" aria-live="polite"></div><div id="main-legend-'+a+'" class="legend"></div><div id="clip-status-'+a+'" class="caption"></div><div id="main-scale-caption-'+a+'" class="caption"></div>':empty('Selected measurement is unavailable.','See the documented current inputs and calculation policy.'))+'</article>').join('');
 }
 for(const a of arms){Q('main-subtitle-'+a).textContent=meta.label+' · '+(difference?comparisonLabel():which+' section mean');Q('main-statistic-tag-'+a).textContent=intensiveMeasurement()?'Defined-section mean':'Mean of all 3 sections';if(ready){Q('main-inspection-'+a).innerHTML=mainInspectionHTML(a);Q('main-legend-'+a).innerHTML=(difference?'<span>Defined zero comparison</span>':'')+'<span class="missing">Undefined or outside observed domain</span><span class="context">Detected-object footprint · not tissue</span>';Q('main-scale-caption-'+a).textContent=(difference?'Shared symmetric linear colour limits for matching calculated bin widths.':'Shared sequential linear colour limits for matching calculated bin widths; compare per-bin magnitudes at the same width.')+' Exact values are retained. The fixed observed-object footprint remains visible beneath undefined statistics; it does not establish tissue coverage.';}}
 requirements('difference-blockers','differences');updateResolutionNotice();if(!ready)return;
 const supportSummary=[],jobs=[];
 for(const a of arms){const record=mainRecord(a),current=record?.calculation||analysis,gr=record?.grid||C.grid,d=current.arms[a],base=C.arms[a],hn=nMatrix(base,'Homecage'),rn=nMatrix(base,'Running'),width=record?.binWidth||Number(resolution),scale=mainAdaptiveScale(record,key,units),shownZ=record?metricDomainMatrix(d,d[key],difference):shownMetricMatrix(a,key),shown=shownZ.reduce((n,r)=>n+r.filter(v=>v!==null).length,0),clipped=scale.countClipped(shownZ),custom=record?adaptiveHoverMatrix(a,record):hoverMatrix(a,d,hn,rn),view=mainViewport(a),objectContext=mainObjectContext(a,record,view);if(record)record.objectContext=objectContext;
 Q('clip-status-'+a).textContent=(meta.needsCutoff?'Large-PLA cutoff = '+String(areaCutoff)+' exported µm². ':'')+(scale.detailContrast?'Automatic finer-bin contrast '+scale.rangeLabel+'; '+clipped+' saturated bins. Range held stable while panning at this bin width. ':Q('signed-range').value==='full'?'Full shared linear range '+scale.rangeLabel+'. No values saturated.':clipped+' shown bins beyond display range '+scale.rangeLabel+' use endpoint color. Exact values remain in hover and CSV; no numerical value is changed.')+(record?' Exact '+width+'-unit bins reassigned from source coordinates. Smaller bins change count area; they do not add biological replication. '+objectContext.note:'');
 supportSummary.push(a+': '+num(shown)+' defined '+(difference?'comparisons':'means'));
 const plotLayout=mapLayout();const previousDragMode=Q('difference-'+a)?.layout?.dragmode;if(previousDragMode)plotLayout.dragmode=previousDragMode;if(view){plotLayout.xaxis.range=view.x.slice();plotLayout.yaxis.range=view.y.slice();}if(focusWindow&&Q('focus-arm').value===a)plotLayout.shapes=[focusRectangle()];plotLayout.margin.t=87;
 plotLayout.title={text:a+' · '+esc(meta.label)+'<br><sup>'+esc(difference?comparisonLabel():which+' mean')+' · '+width+'-unit bins · display '+esc(scale.rangeLabel)+'</sup><br><sup>'+(meta.needsCutoff?(measurementId==='small_pla_count'?'small < ':'large ≥ ')+esc(String(areaCutoff))+' exported µm² · ':'')+(intensiveMeasurement()?'defined N varies':'N = 3; empty = 0')+' · coverage uncertain'+(clipped?' · '+num(clipped)+' saturated':'')+'</sup>',x:.025,font:{size:12}};
 // The full measurement and formula remain in the panel heading and hover.
 // Keep the vertical colorbar concise so long marker/statistic names fit.
 const labelText=(difference?(comparisonId==='percent_change'?'Percent change':comparisonId==='log2_fold_change'?'log₂(R/H)':'R − H'):which+' mean')+'<br>['+units+']';
 const target=Q('difference-'+a),method=target.data&&typeof Plotly.react==='function'?'react':'newPlot';const job=Plotly[method](target,[...observedFootprintTraces(a,'background',observedContextVisible()),{type:'heatmap',meta:{kind:'selected-measurement'},x:gr.x_edges,y:gr.y_edges,z:shownZ,customdata:custom,zmin:scale.zmin,zmax:scale.zmax,zmid:difference?0:undefined,colorscale:difference?[[0,'#2166ac'],[.5,'#ffffff'],[1,'#b2182b']]:[[0,'#ffffff'],[.3,'#c1daed'],[.7,'#5896c4'],[1,'#174e79']],zsmooth:false,hoverongaps:true,colorbar:{title:{text:labelText,side:'right',font:{size:10}},thickness:13,len:.82},hoverinfo:'none',hovertemplate:null},...observedFootprintTraces(a,'outline',observedContextVisible()),...objectContext.traces],plotLayout,mainAdaptivePlotConfig({...cfg,toImageButtonOptions:{format:'png',scale:4,filename:'COMET_'+a+'_'+measurementId+'_'+(difference?comparisonId:key)+'_'+width+'_cutoff_'+areaCutoff+'_marker_'+markerId}})).then(()=>{if(generation!==mapGeneration||Q('difference-'+a)!==target||typeof target.on!=='function')return;bindMainZoom(a);
 if(target.__cometMainInspectHandlers&&typeof target.removeListener==='function')for(const [name,handler]of Object.entries(target.__cometMainInspectHandlers))target.removeListener(name,handler);
 if(target.__cometMainDoubleClick&&typeof target.removeEventListener==='function')target.removeEventListener('dblclick',target.__cometMainDoubleClick);
 target.__cometMainDoubleClick=event=>{if(Q('difference-'+a)!==target||event.target.closest?.('.modebar'))return;event.preventDefault();deferMainWholeFieldReset();};
 if(typeof target.addEventListener==='function')target.addEventListener('dblclick',target.__cometMainDoubleClick);
 wireMainInspection(a);
 const hover=ev=>{if(Q('difference-'+a)!==target)return;const inspected=mainInspectionSelection(a,ev,{grid:gr,analysis:current,record,key,width});if(inspected)updateMainInspection(a,inspected);};
 const click=ev=>{const inspected=mainInspectionSelection(a,ev,{grid:gr,analysis:current,record,key,width});if(inspected)updateMainInspection(a,inspected,true);
 const exact=ev.points.find(p=>p.data.meta?.kind==='exact-pla-point');if(exact){const v=exact.customdata;Q('difference-readout').hidden=false;Q('difference-readout').textContent='Exact PLA · '+v[0]+' · object '+v[1]+' · CSV row '+v[2]+'\nAligned midpoint X='+formatMeasurement(exact.x)+', Y='+formatMeasurement(exact.y)+'; native X='+formatMeasurement(v[3])+', Y='+formatMeasurement(v[4])+'\nArea='+formatMeasurement(v[5])+' exported µm²; PLA intensity='+formatMeasurement(v[6])+'; ChAT flag='+String(v[7])+'\nPosition context, not a measurement difference or microscopy pixel.';return;}
 const p=ev.points.find(p=>p.data.meta?.kind==='selected-measurement')||ev.points[0],v=p.customdata;if(!v)return;reviewBin={arm:a,xmin:gr.x_edges[v[5]],xmax:gr.x_edges[v[5]+1],ymin:gr.y_edges[v[4]],ymax:gr.y_edges[v[4]+1]};Q('difference-readout').hidden=false;Q('difference-readout').textContent=meta.label+' · '+comparisonLabel()+' · TDP43–'+a+'\nX ['+num(reviewBin.xmin)+', '+num(reviewBin.xmax)+') · Y ['+num(reviewBin.ymin)+', '+num(reviewBin.ymax)+')\nRunning mean '+formatMeasurement(v[1])+' (defined N='+v[9]+'); Homecage mean '+formatMeasurement(v[0])+' (defined N='+v[8]+')\nStatus: '+v[10]+'\nRunning: '+v[6]+'\nHomecage: '+v[7];Q('inspect-aligned-bin').hidden=false;if(exploratory()&&pointRecords().length){Q('focus-arm').value=a;setFocusAt((reviewBin.xmin+reviewBin.xmax)/2,(reviewBin.ymin+reviewBin.ymax)/2);renderFocus();}
 };target.__cometMainInspectHandlers={plotly_hover:hover,plotly_click:click};for(const [name,handler]of Object.entries(target.__cometMainInspectHandlers))target.on(name,handler);});jobs.push(job);
 }
 Q('filter-note').hidden=!exploratory();Q('filter-note').textContent=supportSummary.join(' · ')+'. '+(intensiveMeasurement()?'Condition means average defined section-level values; N may differ across locations.':'Condition means include all three section-level values, including formula-defined empty-bin zeros.')+' Undefined comparisons are masked. Observed support remains diagnostic; coverage uncertain.';
 await Promise.all(jobs);if(generation!==mapGeneration)return;
 const detailSummary=arms.map(a=>{const r=mainRecord(a),button=Q('csv-'+a.toLowerCase());if(button)button.textContent='Download '+a+' bin table · '+(r?r.binWidth+'-unit visible bins':'all bins');const view=mainViewport(a),cropped=view&&['x','y'].some((axis,i)=>{const edges=C.grid[i?'y_edges':'x_edges'];return Math.min(...view[axis])>edges[0]+1e-7||Math.max(...view[axis])<edges[edges.length-1]-1e-7;});return a+': '+(r?r.binWidth+'-unit recalculated viewport bins'+(r.objectContext?.total?' · '+num(r.objectContext.total)+' PLA positions':''):resolution+'-unit '+(cropped?(mainAutomaticDetail()?'viewport bins; zoom to refine':'fixed viewport bins'):'whole-field bins'));});
 if(Q('automatic-detail-status')){Q('automatic-detail-status').dataset.state='ready';Q('automatic-detail-status').dataset.binWidthHk1=String(mainRecord('HK1')?.binWidth||resolution);Q('automatic-detail-status').dataset.binWidthPfkp=String(mainRecord('PFKP')?.binWidth||resolution);Q('automatic-detail-status').textContent=detailSummary.join(' · ')+(mainAdaptiveEnabled()?' Automatic detail.':' Fixed grid; zoom magnifies these calculated bins.')+' Coverage uncertain.';}
}
function downloadMeasurementTable(arm){
 const record=mainRecord(arm);if(record)return downloadAdaptiveTable(arm,record);
 const d=measurementResult().arms[arm],base=C.arms[arm],ss=(C.sections||[]).filter(s=>s.pla_type===arm),hn=nMatrix(base,'Homecage'),rn=nMatrix(base,'Running'),hv=validMetricN(d,'Homecage'),rv=validMetricN(d,'Running');
 const rows=[['measurement_id','measurement_label','measurement_units','comparison_function','comparison_units','area_cutoff_exported_um2','marker','arm','bin_width_export_units','xmin','xmax','ymin','ymax','homecage_mean','running_mean','absolute_difference','selected_comparison','homecage_defined_measurement_sections','running_defined_measurement_sections','homecage_observed_support_N','running_observed_support_N','inside_observed_display_domain','comparison_defined','missing_reason','averaging_policy','tissue_coverage_verified',...ss.map(s=>s.section_id+'__measurement_value')]];
 for(let iy=0;iy<d.difference.length;iy++)for(let ix=0;ix<d.difference[iy].length;ix++)rows.push([measurementId,measurementMeta().label,metricUnits(),comparisonId,metricUnits(true),areaCutoff,markerId,arm,resolution,C.grid.x_edges[ix],C.grid.x_edges[ix+1],C.grid.y_edges[iy],C.grid.y_edges[iy+1],d.homecage_mean[iy][ix],d.running_mean[iy][ix],d.absolute_difference?.[iy]?.[ix]??(comparisonId==='absolute_difference'?d.difference[iy][ix]:null),d.difference[iy][ix],hv[iy][ix],rv[iy][ix],hn[iy][ix],rn[iy][ix],base.displayable[iy][ix],d.displayable[iy][ix],d.missing_reason?.[iy]?.[ix]||'',intensiveMeasurement()?'equal mean of defined section statistics':'sum of all three section values / 3; empty bins assumed zero',false,...ss.map(s=>metricSectionValues(s)?.[iy]?.[ix])]);
 const q=v=>'"'+String(v??'').replace(/"/g,'""')+'"',blob=new Blob([rows.map(r=>r.map(q).join(',')).join('\n')+'\n'],{type:'text/csv;charset=utf-8'}),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='COMET_'+arm+'_'+measurementId+'_'+comparisonId+'_'+resolution+'_cutoff_'+areaCutoff+'_marker_'+markerId+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),500);
}
function downloadAdaptiveTable(arm,record){
 const d=record.calculation.arms[arm],grid=record.grid,ss=record.calculation.sections.filter(s=>record.sourceSections.find(r=>r.section_id===s.section_id)?.pla_type===arm),hv=validMetricN(d,'Homecage'),rv=validMetricN(d,'Running'),view=mainViewport(arm),bounds=view?window.COMET_ADAPTIVE_ZOOM.windowFromRanges(view,MR.resolutions['100'].grid):record.window;
 const rows=[['measurement_id','measurement_label','measurement_units','comparison_function','comparison_units','area_cutoff_exported_um2','marker','arm','bin_width_export_units','xmin','xmax','ymin','ymax','homecage_mean','running_mean','absolute_difference','selected_comparison','homecage_defined_measurement_sections','running_defined_measurement_sections','inside_observed_display_domain','comparison_defined','missing_reason','averaging_policy','tissue_coverage_verified','viewport_xmin','viewport_xmax','viewport_ymin','viewport_ymax',...ss.map(s=>s.section_id+'__measurement_value')]];
 for(let iy=0;iy<d.difference.length;iy++)for(let ix=0;ix<d.difference[iy].length;ix++)rows.push([measurementId,measurementMeta().label,metricUnits(),comparisonId,metricUnits(true),areaCutoff,markerId,arm,record.binWidth,grid.x_edges[ix],grid.x_edges[ix+1],grid.y_edges[iy],grid.y_edges[iy+1],d.homecage_mean[iy][ix],d.running_mean[iy][ix],d.absolute_difference?.[iy]?.[ix]??null,d.difference[iy][ix],hv[iy][ix],rv[iy][ix],d.eligibility[iy][ix],d.displayable[iy][ix],d.missing_reason?.[iy]?.[ix]||'',intensiveMeasurement()?'equal mean of defined section statistics':'sum of all three section values / 3; empty bins assumed zero',false,bounds.xmin,bounds.xmax,bounds.ymin,bounds.ymax,...ss.map(s=>s.values[iy][ix])]);
 const q=v=>'"'+String(v??'').replace(/"/g,'""')+'"',blob=new Blob([rows.map(r=>r.map(q).join(',')).join('\n')+'\n'],{type:'text/csv;charset=utf-8'}),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='COMET_'+arm+'_'+measurementId+'_'+comparisonId+'_'+record.binWidth+'_units_visible_calculated_bins.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),500);
}
