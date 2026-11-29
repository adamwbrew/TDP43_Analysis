"""Actual source-point detail, viewport planning and debounced event lifecycle."""
import json
from pathlib import Path
import shutil
import subprocess
import unittest
from tests.test_detail_grid import fixture

ROOT=Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which('node'),'Node is required for browser calculation checks')
class AdaptiveZoomTests(unittest.TestCase):
    def node(self,code,data=None):
        completed=subprocess.run([shutil.which('node'),'-e',code,str(ROOT/'scripts')],
            input=json.dumps(data) if data else '',text=True,capture_output=True,timeout=30)
        self.assertEqual(completed.returncode,0,completed.stdout+completed.stderr)
        return completed.stdout

    def test_real_zoom_rebins_original_points_and_exports_visible_data(self):
        request=fixture()
        code=r'''
const assert=require('assert'),fs=require('fs'),dir=process.argv[1],q=JSON.parse(fs.readFileSync(0,'utf8'));
global.window={COMET_ADAPTIVE_ZOOM:require(dir+'/comet_adaptive_zoom.js'),COMET_DETAIL_GRID:require(dir+'/comet_detail_grid.js'),COMET_MEASUREMENTS:require(dir+'/comet_measurements.js')};
const DATA={measurement_features:{...q.features,schema_version:'comet-measurement-features-v1',validation:{all_selected_pla_objects_retained:true}}},MR={resolutions:{'100':q.base},pla_points:q.points},C=q.base;
const original=JSON.stringify(q),arms=['HK1','PFKP'],conditions=['Homecage','Running'];let resolution='100',mode='exploratory',sharedViewport=null;
const exploratory=()=>true,num=String,esc=String,nMatrix=(d,c)=>d[c==='Running'?'running_observed_section_n':'homecage_observed_section_n'];
const nodes={};const Q=id=>nodes[id]||(nodes[id]={checked:true,value:'',clientWidth:700,clientHeight:560});
Q('mean-view').value='difference';Q('signed-range').value='25';Q('measurement-export-region').value='zoom';Q('main-object-boxes').checked=true;
const colorDisplayScale=()=>({zmin:-25,zmax:25,rangeLabel:'±25',optionLabel:String,countClipped:()=>0});
eval(fs.readFileSync(dir+'/comet_measurement_controls.js','utf8')+`
mainAdaptiveViewports.set('HK1',{x:[0,50],y:[50,0]});mainEnsureDetails({width:600,height:600});
const record=mainRecord('HK1');assert.equal(record.binWidth,1);assert.equal(record.grid.x_edges.length,51);assert.equal(record.sourceSections[0].pla_counts.flat().reduce((a,b)=>a+b,0),3,'local final edge is half-open');
assert.equal(record.sourceSections[0].pla_objects,7,'section-share denominator remains the complete section');
const first=record.calculation.sections[0].values;assert.equal(first[1][1],1);assert.equal(first[24][24],1);assert.equal(first[25][25],1);assert.equal(first[1][24],0,'not an interpolated coarse block');
DATA.object_geometry={sections:q.points.map(p=>({section_id:p.section_id,width:p.x.map(()=>2),height:p.x.map(()=>4)}))};
record.objectContext=mainObjectContext('HK1',record,mainViewport('HK1'));
assert.equal(record.objectContext.total,8);assert.equal(record.objectContext.objectPoints.length,8,'every source point is drawn, no sampling');assert.equal(record.objectContext.objectBoxes.length,8);
const glyph=record.objectContext.objectPoints[0],box=record.objectContext.objectBoxes[0];assert.equal(glyph.object_id,100);assert.equal(glyph.native_x,1001);assert.equal(box.xmax-box.xmin,2);assert.equal(box.ymax-box.ymin,4);
const fineCell=adaptiveHoverMatrix('HK1',record)[1][1],cellEvent={points:[{data:{meta:{kind:'selected-measurement'}},customdata:fineCell}]};
const inspected=mainInspectionSelection('HK1',cellEvent,{grid:record.grid,analysis:record.calculation,record,key:'difference',width:1});
assert.equal(inspected.rows.length,6);assert.equal(inspected.rows[0][2],'1');assert.equal(inspected.rows[0][3],1);assert.equal(inspected.rows[0][4],'Unavailable on fine grid');
updateMainInspection('HK1',inspected);let table=Q('main-inspection-HK1').innerHTML;assert(table.includes('Raw PLA'));assert(table.includes('Defined section N'));assert(table.includes('HK1_Homecage0'));assert(!table.includes('hovertemplate'));
updateMainInspection('HK1',inspected,true);updateMainInspection('HK1',{title:'Should not replace a pinned value',summary:[]});assert.equal(mainInspections.get('HK1').title,inspected.title);
Q('main-follow-hover-HK1').onclick();updateMainInspection('HK1',{title:'<img src=x onerror=bad>',summary:[['Zero',0]],note:'safe'});table=Q('main-inspection-HK1').innerHTML;assert(table.includes('&lt;img'));assert(!table.includes('<img'));assert(table.includes('<td>0</td>'));
const objEvent={points:[{data:{meta:{kind:'exact-pla-point'}},x:1,y:1,customdata:['HK1_Homecage0',0,2,1001,2001,.1,100,0]}]};
const object=mainInspectionSelection('HK1',objEvent,{});assert.equal(object.summary.find(r=>r[0]==='Canonical source object ID')[1],0);assert.equal(object.summary.find(r=>r[0]==='PLA intensity')[1],'100 exported units');assert.equal(object.summary.find(r=>r[0]==='ChAT association flag')[1],0);
const options=selectedExportOptions('HK1');assert.equal(options.binWidth,1);assert.equal(options.grid.x_edges.length,51);assert.equal(options.objectPoints.length,8);assert.equal(options.objectBoxes.length,8);assert.equal(options.viewport.xmax,50);assert(options.zmax<25,'finer-bin detail contrast reveals count differences');assert.equal(options.objectPointStyle,'open');assert.equal(options.pointOpacity,.65);assert(record.objectContext.traces.find(t=>t.meta.kind==='exact-pla-point').marker.symbol==='circle-open','context rings leave the signed measurement tiles visible');
const oldLimit=mainAdaptiveScale(record,'difference','PLA count / bin').zmax;
mainAdaptiveViewports.set('HK1',{x:[25,75],y:[75,25]});mainEnsureDetails({width:600,height:600});const panned=mainRecord('HK1');assert.equal(panned.binWidth,1);assert.equal(mainAdaptiveScale(panned,'difference','PLA count / bin').zmax,oldLimit,'panning does not renormalize colors');
assert.equal(panned.grid.x_edges[0],25);assert.equal(JSON.stringify(q),original,'original points, features and global bins stay immutable');
mainAdaptiveReset(true);assert.equal(mainRecord('HK1'),null);assert.equal(mainViewport('HK1'),null);assert.equal(JSON.stringify(q),original);
// Plotly's standard reset would restore the most recent newPlot's fine window.
// Exercise the replacement button callbacks, not an artificial autorange event.
let resetRenders=0;function renderDifferences(){resetRenders++;return Promise.resolve();}
mainAdaptiveViewports.set('HK1',{x:[0,50],y:[50,0]});mainEnsureDetails({width:600,height:600});assert.equal(mainRecord('HK1').binWidth,1);
const modebar=mainAdaptivePlotConfig({modeBarButtonsToRemove:['lasso2d']});
assert(modebar.modeBarButtonsToRemove.includes('resetScale2d'));assert(modebar.modeBarButtonsToRemove.includes('autoScale2d'));assert.equal(modebar.doubleClick,false);
const resetButton=modebar.modeBarButtonsToAdd.find(b=>b.name==='Reset to whole field');assert(resetButton);const resetPromise=resetButton.click();
assert.equal(resetRenders,0,'custom modebar click must return before deleting the graph');assert.equal(mainRecord('HK1').binWidth,1,'Plotly post-click active-button work still sees the old graph');
resetPromise.then(()=>{
 assert.equal(mainRecord('HK1'),null);assert.equal(mainViewport('HK1'),null);assert.equal(sharedViewport,null);assert.equal(Q('measurement-export-region').value,'whole');assert.equal(resetRenders,1);
 initializeMeasurements();assert.equal(typeof Q('main-reset-zoom').onclick,'function');Q('main-reset-zoom').onclick();assert.equal(resetRenders,2);assert.equal(JSON.stringify(q),original);
}).catch(error=>{console.error(error);process.exitCode=1;});
`);
'''
        self.node(code,request)

    def test_detail_widths_domains_and_lifecycle_events(self):
        self.node(r'''
const assert=require('assert'),A=require(process.argv[1]+'/comet_adaptive_zoom.js'),grid={x_edges:[-8000,17000],y_edges:[-12000,12000]};
const widths=[25000,15000,10000,4000,2000,800,300].map(span=>A.plan({x:[-8000,-8000+span],y:[-12000+span,-12000]},grid,{pixelWidth:600,pixelHeight:600}).binWidth);
assert.deepEqual(widths,[100,50,25,10,5,2,1]);
for(const span of [20000,10000,5000,2000,500,300,100]){const p=A.plan({x:[0,span],y:[span,0]},grid);assert(Math.ceil((p.window.xmax-p.window.xmin)/p.binWidth)<=400);assert(Math.ceil((p.window.ymax-p.window.ymin)/p.binWidth)<=400);}
assert.equal(A.plan({x:[20000,21000],y:[1,2]},grid).outside,true);
assert.equal(A.isViewportEvent({'xaxis.range':[0,1],'yaxis.range':[1,0]}),true);
assert.equal(A.isViewportEvent({'xaxis.range':[0,1],width:600,height:500,autosize:false},{fitting:true}),false,'startup/resize fitting is not a user zoom');
assert.equal(A.isViewportEvent({'xaxis.range':[0,1],width:600,height:500}),true,'real range changes may accompany dimension keys');
assert.equal(A.isViewportEvent({shapes:[]}),false);
assert.equal(A.inside(50,50,{xmin:0,xmax:50,ymin:0,ymax:50},grid),false);
assert.equal(A.inside(17000,12000,{xmin:16900,xmax:17000,ymin:11900,ymax:12000},grid),true,'recorded final edge retained');
''')

    def test_superseded_debounce_promises_and_stale_tasks_all_settle(self):
        self.node(r'''
const assert=require('assert'),A=require(process.argv[1]+'/comet_adaptive_zoom.js');
(async()=>{let tasks=new Map(),id=0;const S=A.createScheduler({setTimeout:fn=>{tasks.set(++id,fn);return id;},clearTimeout:i=>tasks.delete(i)}),committed=[];
const first=S.request(1,v=>committed.push(v)),second=S.request(2,v=>committed.push(v));assert.equal((await first).stale,true);assert.equal(tasks.size,1);await [...tasks.values()][0]();await second;assert.deepEqual(committed,[2]);
const canceled=S.request(3,v=>committed.push(v));S.invalidate();assert.equal((await canceled).stale,true);assert.deepEqual(committed,[2]);
let release;const old=S.request(4,async(v,current)=>{await new Promise(r=>release=r);if(current())committed.push(v);});const oldTask=Array.from(tasks.values()).slice(-1)[0]();
const fresh=S.request(5,v=>committed.push(v));await Array.from(tasks.values()).slice(-1)[0]();await fresh;release();await oldTask;assert.equal((await old).stale,true);assert.deepEqual(committed,[2,5]);
})().catch(e=>{console.error(e);process.exitCode=1;});
''')

    def test_streaming_gestures_never_calculate_or_redraw_until_final_event(self):
        self.node(r'''
const assert=require('assert'),fs=require('fs'),dir=process.argv[1],q=JSON.parse(fs.readFileSync(0,'utf8'));
const A=require(dir+'/comet_adaptive_zoom.js'),timers=new Map();let timerId=0,calculations=0,renders=0;
var window={COMET_ADAPTIVE_ZOOM:{...A,createScheduler:options=>A.createScheduler({...options,setTimeout:fn=>{timers.set(++timerId,fn);return timerId;},clearTimeout:id=>timers.delete(id)})},COMET_DETAIL_GRID:require(dir+'/comet_detail_grid.js'),COMET_MEASUREMENTS:require(dir+'/comet_measurements.js')};
const calculate=window.COMET_DETAIL_GRID.calculate;window.COMET_DETAIL_GRID={calculate:request=>{calculations++;return calculate(request);}};
const DATA={measurement_features:{...q.features,schema_version:'comet-measurement-features-v1',validation:{all_selected_pla_objects_retained:true}}},MR={resolutions:{'100':q.base},pla_points:q.points},C=q.base,arms=['HK1','PFKP'];
let resolution='100',mode='exploratory',sharedViewport=null;const exploratory=()=>true,nodes={},Q=id=>nodes[id]||(nodes[id]={checked:true,value:'',dataset:{},clientWidth:700,clientHeight:560});
eval(fs.readFileSync(dir+'/comet_measurement_controls.js','utf8')+`
renderMeasurementDifferences=async()=>{renders++;};
(async()=>{
 const plot=Q('difference-HK1'),stream={x:[0,75],y:[75,0]},final={x:[0,50],y:[50,0]};
 for(let i=0;i<30;i++)mainZoomObserved('HK1',{},plot,stream,true);
 assert.equal(calculations,0);assert.equal(renders,0);assert.equal(timers.size,0,'intermediate rectangle/wheel events must never queue a redraw');assert.equal(plot.__cometMainGestureActive,true);assert.equal(Q('difference-PFKP').__cometMainGestureActive,true);assert.equal(Q('automatic-detail-status').dataset.state,'zooming');
 mainZoomObserved('HK1',{},plot,stream,false);assert.equal(timers.size,1,'same-range final event still commits the preceding stream');assert.equal(plot.__cometMainGestureActive,false);
 mainZoomObserved('HK1',{},plot,final,true);assert.equal(timers.size,0,'a new gesture cancels detail work left by the previous final event');assert.equal(calculations,0);
 mainZoomObserved('HK1',{},plot,final,false);assert.equal(timers.size,1);const task=Array.from(timers.values())[0];timers.clear();await task();
 assert.equal(calculations,2,'source points are calculated once per linked arm after settling');assert.equal(renders,1);assert.equal(mainRecord('HK1').binWidth,1);assert.deepEqual(mainViewport('HK1'),final);assert.deepEqual(mainViewport('PFKP'),final);assert.equal(Q('measurement-export-region').value,'zoom');
 mainZoomObserved('HK1',{},plot,final,false);assert.equal(timers.size,0,'duplicate settled events do not trigger another replot');
})().catch(e=>{console.error(e);process.exitCode=1;});
`);
''',fixture())

    def test_detail_updates_react_in_existing_graph_nodes_and_replace_only_owned_handlers(self):
        self.node(r'''
const assert=require('assert'),fs=require('fs'),dir=process.argv[1],q=JSON.parse(fs.readFileSync(0,'utf8'));
var window={COMET_ADAPTIVE_ZOOM:require(dir+'/comet_adaptive_zoom.js'),COMET_DETAIL_GRID:require(dir+'/comet_detail_grid.js'),COMET_MEASUREMENTS:require(dir+'/comet_measurements.js')};
const DATA={measurement_features:{...q.features,schema_version:'comet-measurement-features-v1',validation:{all_selected_pla_objects_retained:true}}},MR={resolutions:{'100':q.base},pla_points:q.points},C=q.base,arms=['HK1','PFKP'],conditions=['Homecage','Running'];
let resolution='100',mode='exploratory',sharedViewport=null,mapGeneration=0,focusWindow=null,cardsReplaced=0,news=0,reacts=0;const exploratory=()=>true,esc=String,num=String,cfg={};
const nodes={};function make(id){return nodes[id]={id,checked:true,value:'',dataset:{},options:[],clientWidth:700,clientHeight:560,handlers:{},domHandlers:{},on(name,fn){(this.handlers[name]||(this.handlers[name]=new Set())).add(fn);},removeListener(name,fn){this.handlers[name]?.delete(fn);},addEventListener(name,fn){(this.domHandlers[name]||(this.domHandlers[name]=new Set())).add(fn);},removeEventListener(name,fn){this.domHandlers[name]?.delete(fn);},set innerHTML(html){this.html=html;if(id==='difference-panels')cardsReplaced++;for(const match of html.matchAll(/id="([^"]+)"/g))make(match[1]);},get innerHTML(){return this.html||'';}};}
const Q=id=>nodes[id]||null;for(const id of ['difference-panels','automatic-detail-status','grid-resolution','minimum-observed','signed-range','mean-view','measurement-export-region','filter-note','csv-hk1','csv-pfkp','linked-map-zoom','show-object-context'])make(id);
Q('grid-resolution').value='100';Q('mean-view').value='difference';Q('signed-range').value='25';
const available=()=>true,requirements=()=>{},updateResolutionNotice=()=>{},nMatrix=(d,c)=>d[c==='Running'?'running_observed_section_n':'homecage_observed_section_n']||[[0,0],[0,0]];
const colorDisplayScale=()=>({zmin:-25,zmax:25,rangeLabel:'±25',optionLabel:String,countClipped:()=>0}),mapLayout=()=>({margin:{},xaxis:{range:[0,200]},yaxis:{range:[200,0]}}),relayoutRanges=()=>null;
const Plotly={newPlot(target,data,layout){news++;target.data=data;target.layout=layout;return Promise.resolve(target);},react(target,data,layout){reacts++;target.data=data;target.layout=layout;return Promise.resolve(target);},relayout(){return Promise.resolve();}};
const html=fs.readFileSync(dir+'/comet_core_explorer.html','utf8'),zoom=html.slice(html.indexOf('function bindMainZoom(arm){'),html.indexOf('\nfunction setFocusAt('));eval(zoom);
eval(fs.readFileSync(dir+'/comet_measurement_controls.js','utf8')+`
applyMeasurementText=()=>{};
(async()=>{
 await renderMeasurementDifferences();const original=Q('difference-HK1'),external=()=>{};original.on('plotly_hover',external);original.layout.dragmode='pan';
 assert.equal(news,2);assert.equal(cardsReplaced,1);assert.equal(original.handlers.plotly_hover.size,2);
 mainAdaptiveViewports.set('HK1',{x:[20,80],y:[80,20]});await renderMeasurementDifferences();await renderMeasurementDifferences();
 assert.strictEqual(Q('difference-HK1'),original,'zoom never replaces a graph DOM node');assert.equal(cardsReplaced,1);assert.equal(news,2);assert.equal(reacts,4);assert.deepEqual(original.layout.xaxis.range,[20,80]);assert.equal(original.layout.dragmode,'pan');
 assert.equal(original.handlers.plotly_hover.size,2,'our inspection handler is replaced once, without deleting another module listener');assert(original.handlers.plotly_hover.has(external));assert.equal(original.handlers.plotly_click.size,1);assert.equal(original.handlers.plotly_relayouting.size,1);assert.equal(original.handlers.plotly_relayout.size,1);assert.equal(original.domHandlers.dblclick.size,1);
})().catch(e=>{console.error(e);process.exitCode=1;});
`);
''',fixture())

    def test_actual_main_handlers_accept_continuous_gestures_and_reject_fit_feedback(self):
        self.node(r'''
const assert=require('assert'),fs=require('fs'),dir=process.argv[1],html=fs.readFileSync(dir+'/comet_core_explorer.html','utf8');
const source=html.slice(html.indexOf('function bindMainZoom(arm){'),html.indexOf('\nfunction setFocusAt('));
const A=require(dir+'/comet_adaptive_zoom.js'),records=new Map(),plots={},requests=[],pending=[];var window={COMET_ADAPTIVE_ZOOM:A,COMET_PLOT_LIFECYCLE:{records}};let sharedViewport=null;
function make(id){return plots[id]={id,data:[],layout:{xaxis:{range:[0,200]},yaxis:{range:[200,0]}},handlers:{},on(name,fn){this.handlers[name]=fn;}};}
const h=make('difference-HK1'),p=make('difference-PFKP');records.set(h,{fitting:true});records.set(p,{fitting:false});
const Q=id=>id==='linked-map-zoom'?{checked:true}:plots[id];
const Plotly={relayout(other,event){other.handlers.plotly_relayout(event);return new Promise(resolve=>pending.push(resolve));}};
function relayoutRanges(event,plot){return {x:event['xaxis.range']||[event['xaxis.range[0]']??plot.layout.xaxis.range[0],event['xaxis.range[1]']??plot.layout.xaxis.range[1]],y:event['yaxis.range']||plot.layout.yaxis.range};}
function mainZoomObserved(arm,event,plot,range,gestureStream){requests.push({arm,range,gestureStream});}
eval(source);bindMainZoom('HK1');bindMainZoom('PFKP');
h.handlers.plotly_relayout({'xaxis.range':[0,200],'yaxis.range':[200,0],width:600,height:500});assert.equal(requests.length,0,'lifecycle fitting must not initiate a zoom calculation');
h.handlers.plotly_relayouting({'xaxis.range':[20,80],'yaxis.range':[80,20],width:600});assert.equal(requests.length,1,'continuous user gestures must not be dropped just because a fit is pending or a size key exists');assert.equal(requests[0].gestureStream,true);
records.get(h).fitting=false;
h.handlers.plotly_relayouting({'xaxis.range':[30,70],'yaxis.range':[70,30]});assert.equal(requests.length,2,'ongoing source gestures continue while the other map is synchronizing');
p.handlers.plotly_relayout({'xaxis.range':[30,70],'yaxis.range':[70,30]});assert.equal(requests.length,2,'programmatic linked-map feedback does not cause another calculation');
h.handlers.plotly_relayout({'xaxis.range[0]':35,'xaxis.range[1]':65,'yaxis.range':[65,35]});assert.equal(requests.length,3);assert.deepEqual(requests[2].range.x,[35,65]);assert.equal(requests[2].gestureStream,false);
pending.forEach(resolve=>resolve());
''')


if __name__=='__main__':unittest.main()
