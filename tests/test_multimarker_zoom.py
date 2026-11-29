"""Genuine viewport rebinning without changing the analysis-window population."""
import json
from pathlib import Path
import shutil
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which('node'), 'Node is needed for browser zoom calculations')
class AtlasAdaptiveZoomTests(unittest.TestCase):
    def node(self, code):
        head = 'const assert=require("assert").strict;const UI=require('+json.dumps(str(ROOT/'scripts/comet_multimarker_ui.js'))+');\n'
        result = subprocess.run(['node', '-e', head+code], cwd=ROOT, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)

    def test_detail_progresses_to_one_unit_and_stays_anchored_under_pan(self):
        self.node(r'''
const analysis=[-8000,17000,-12000,12000],original=analysis.slice(),origin=[-8000,-12000];
for(const [span,width] of [[25000,50],[10000,50],[5000,25],[2000,10],[1000,5],[400,2],[200,1]]){
 const p=UI.adaptiveDetailPlan({analysis,origin,viewport:{x:[101.25,101.25+span],y:[-100,-100+Math.min(span,2000)]}});
 assert.equal(p.width,width);
 assert.ok(Math.ceil((p.window[1]-p.window[0])/p.width)<=400);
 assert.ok(Math.ceil((p.window[3]-p.window[2])/p.width)<=400);
 assert.equal((p.window[0]-origin[0])%width,0);
}
const a=UI.adaptiveDetailPlan({analysis,origin,viewport:{x:[1,201],y:[3,203]}});
const b=UI.adaptiveDetailPlan({analysis,origin,viewport:{x:[1.25,201.25],y:[3.25,203.25]}});
assert.equal(a.width,b.width);assert.equal(a.window[0],b.window[0]);
assert.deepEqual(analysis,original); // Zoom never edits the scientific ROI.
assert.deepEqual(UI.adaptiveDetailPlan({analysis,origin}).window,analysis);
assert.equal(UI.adaptiveDetailPlan({analysis,origin}).width,100);
assert.equal(UI.adaptiveDetailPlan({analysis,origin,viewport:{x:[0,10000],y:[1000,0]}}).width,25);
assert.equal(UI.sameViewport({x:[1,2],y:[3,4]},{x:[1,2],y:[3,4]}),true);
''')

    def test_below_map_bin_tables_keep_values_and_section_denominators(self):
        self.node(r'''
const sections=[];for(const arm of ['HK1','PFKP'])for(let i=0;i<6;i++)sections.push({section_id:arm+i,animal_id:'animal'+i,condition:i<3?'Homecage':'Running',pla_type:arm,values:[i,1,2,null],numerator:[i,2,4,null],denominator:[1,2,2,0],pla_count:[2,2,2,0],eligible_count:[2,2,1,0],unknown_count:[0,0,1,0]});
const a={homecage_mean:[1,2,3,null],running_mean:[2,4,6,null],comparison_value:[1,2,3,null],homecage_valid_section_n:[3,3,2,0],running_valid_section_n:[3,3,1,0]};
const record={arm:'HK1',marker:'chat',kind:'comparison',units:'PLA/bin',z:[[1,2],[3,null]],result:{grid:{x_edges:[0,10,20],y_edges:[0,10,20]},measurement:{label:'PLA count'},arms:{HK1:a},sections}};
const selected=UI.selectionFromEvent(record,{points:[{pointNumber:[1,0],data:{type:'heatmap',hoverinfo:'none'}}]});
assert.equal(selected.kind,'bin');assert.deepEqual(selected.bounds,[0,10,10,20]);assert.equal(selected.raw_value,3);assert.equal(selected.sections.length,6);
assert.equal(selected.rows.find(r=>r[0]==='Homecage defined section N')[1],2);
assert.equal(selected.rows.find(r=>r[0]==='Running defined section N')[1],1);
assert.equal(selected.sections[0].denominator,2);assert.equal(selected.sections[0].unknown_count,1);
const missing=UI.binSelection(record,{pointNumber:[1,1]});assert.equal(missing.raw_value,null);
const trace={type:'heatmap',hovertemplate:'Long overlay',customdata:[[1,2]]},quiet=UI.quietTrace(trace);
assert.equal(quiet.hoverinfo,'none');assert.equal(quiet.hovertemplate,undefined);assert.equal(trace.hovertemplate,'Long overlay');assert.equal(quiet.customdata,trace.customdata);
assert.equal(UI.quietTrace({hoverinfo:'skip'}).hoverinfo,'skip');
const individual=UI.binSelection({...record,sectionId:'HK10',result:{...record.result,_individual:true,_individualSection:'HK10'}},{pointNumber:[1,0]});
assert.equal(individual.sections.length,1);assert.ok(!individual.rows.some(r=>r[0]==='Homecage mean'));
''')

    def test_hover_preview_cannot_replace_a_pinned_below_map_selection(self):
        self.node(r'''
const fs=require('fs'),vm=require('vm');let source=fs.readFileSync('./scripts/comet_multimarker_ui.js','utf8');
const end='})(typeof window!==\'undefined\'?window:globalThis);';
source=source.replace(end,'scope.__readoutTest={write:writeMapReadout,bind:bindExports};'+end);
const elements=new Map([['map-readout',{innerHTML:''}],['map-selection-state',{textContent:''}]]),unpin={dataset:{mmUnpin:'map'},disabled:true},save={dataset:{mmSelectionExport:'map'},disabled:true};
const document={getElementById:id=>elements.get(id),querySelector:s=>s.includes('unpin')?unpin:save,querySelectorAll:s=>s==='[data-mm-unpin]'?[unpin]:s==='[data-mm-selection-export]'?[save]:[]};
const sandbox={console,setTimeout,clearTimeout,document};vm.createContext(sandbox);vm.runInContext(source,sandbox);
const r=sandbox.__readoutTest;r.bind();r.write('map',{rows:[['Value',7],['Safe source','<script>not executed</script>']],sections:[]},true);
const pinned=elements.get('map-readout').innerHTML;assert.ok(pinned.includes('&lt;script&gt;'));assert.equal(unpin.disabled,false);
r.write('map',{rows:[['Value',9]],sections:[]},false);assert.equal(elements.get('map-readout').innerHTML,pinned);
unpin.onclick();assert.equal(unpin.disabled,true);r.write('map',{rows:[['Value',9]],sections:[]},false);assert.notEqual(elements.get('map-readout').innerHTML,pinned);
assert.equal(save.disabled,false);
''')

    def test_zoom_events_use_complete_or_partial_ranges_without_dropping_an_axis(self):
        self.node(r'''
const layout={xaxis:{range:[0,100]},yaxis:{range:[100,0]}};
assert.deepEqual(UI.viewportFromEvent({'xaxis.range[0]':25,'xaxis.range[1]':75},layout),{x:[25,75],y:[100,0]});
assert.deepEqual(UI.viewportFromEvent({'yaxis.range':[40,20]},layout),{x:[0,100],y:[40,20]});
assert.deepEqual(UI.viewportFromEvent({'xaxis.autorange':true},layout),{reset:true});
assert.equal(UI.viewportFromEvent({width:500,height:400},layout),null);
assert.equal(UI.viewportFromEvent({'xaxis.range':[1,1]},layout),null);
''')

    def test_atlas_always_uses_supported_automatic_detail_without_bin_controls(self):
        fragment = (ROOT/'scripts/comet_multimarker_explorer.html').read_text()
        source = (ROOT/'scripts/comet_multimarker_ui.js').read_text()
        for removed_id in ('mm-width', 'mm-auto-detail'):
            self.assertNotIn(removed_id, fragment)
            self.assertNotIn(removed_id, source)
        self.node(r'''
const fs=require('fs'),vm=require('vm');let source=fs.readFileSync('./scripts/comet_multimarker_ui.js','utf8');
const end='})(typeof window!==\'undefined\'?window:globalThis);';
source=source.replace(end,"scope.__optionsTest={options,set(w,v){dataset={grid:{x_edges:[0,25000],y_edges:[0,24000]}};metrics=[{id:'pla_count'}];windowBounds=w;viewport=v;}};"+end);
const elements=new Map([['mm-measurement',{value:'pla_count'}],['mm-region-marker',{value:'chat'}],['mm-comparison',{value:'absolute_difference'}],['mm-cutoff',{value:'4'}]]);
const sandbox={console,setTimeout,clearTimeout,document:{getElementById:id=>elements.get(id)}};
vm.createContext(sandbox);vm.runInContext(source,sandbox);const t=sandbox.__optionsTest;
t.set(null,null);assert.equal(t.options({},true).width,100);
t.set(null,{x:[100,300],y:[300,100]});const zoom=t.options({},true);assert.equal(zoom.width,1);assert.equal(zoom.window.join(','),'100,300,100,300');
const region=t.options();assert.equal(region.window.join(','),'0,25000,0,24000'); // Display zoom cannot change ROI statistics.
t.set([100,300,100,300],null);const small=t.options({},true);assert.equal(small.width,1);assert.equal(small.window.join(','),'100,300,100,300');
assert.equal(t.options().window.join(','),'100,300,100,300');
assert.equal(t.options({measurement:'partner_count'},true).width,100); // Summary-only inputs cannot gain new detail.
''')

    def test_live_gesture_updates_viewport_without_scheduling_a_rebuild(self):
        self.node(r'''
const fs=require('fs'),vm=require('vm');let source=fs.readFileSync('./scripts/comet_multimarker_ui.js','utf8');
const end='})(typeof window!==\'undefined\'?window:globalThis);';
source=source.replace(end,"scope.__gestureTest={event:applyViewportEvent,state:()=>({viewport,revision:renderQueue.revision}),setPlot(p){plots.set(p.id,{});}};"+end);
const plot={id:'map',layout:{xaxis:{range:[0,1000]},yaxis:{range:[1000,0]}}},status={dataset:{},setAttribute(){},textContent:''};
const timers=[],elements=new Map([['map',plot],['mm-status',status]]),record={fitting:false};
const sandbox={console,document:{getElementById:id=>elements.get(id)},setTimeout:(fn,ms)=>{timers.push({fn,ms});return timers.length;},clearTimeout(){},COMET_PLOT_LIFECYCLE:{records:new Map([[plot,record]])}};
vm.createContext(sandbox);vm.runInContext(source,sandbox);const t=sandbox.__gestureTest;t.setPlot(plot);
t.event(plot,{'xaxis.range':[100,600],'yaxis.range':[700,200]},false);
assert.equal(plot.__cometAtlasGestureActive,true);assert.equal(timers.length,0);assert.ok(t.state().revision>0);
t.event(plot,{'xaxis.range':[150,550],'yaxis.range':[650,250]},false);assert.equal(timers.length,0);
t.event(plot,{'xaxis.range':[150,550],'yaxis.range':[650,250]},true);
assert.equal(plot.__cometAtlasGestureActive,false);assert.equal(timers.length,1);assert.equal(timers[0].ms,180);
const previous=JSON.stringify(t.state().viewport);record.fitting=true;
t.event(plot,{'xaxis.range':[0,1000],'yaxis.range':[1000,0]},false);
assert.equal(JSON.stringify(t.state().viewport),previous);assert.equal(timers.length,1);
''')

    def test_display_updates_react_in_place_and_bind_handlers_once(self):
        self.node(r'''
const fs=require('fs'),vm=require('vm');let source=fs.readFileSync('./scripts/comet_multimarker_ui.js','utf8');
const end='})(typeof window!==\'undefined\'?window:globalThis);';
source=source.replace(end,"scope.__reactTest={plot:plotMap,record:()=>plots.get('map'),set(){windowBounds=[0,100,0,100];}};"+end);
let calls=0,creations=0,bindings=0,unhover=0;const graph={id:'map',data:[{}],on(){bindings++;}};
const elements=new Map([['map',graph],['mm-arm',{value:'HK1'}],['mm-gallery',{clientWidth:1200}],['mm-comparison',{value:'absolute_difference',selectedOptions:[{textContent:'Running − Homecage'}]}],['map-meta',{}],['map-readout',{}],['map-selection-state',{}]]);
const Plotly={Icons:{home:{}},Fx:{unhover(){unhover++;}},async newPlot(element,data,layout){assert.equal(element,graph);creations++;element.data=data;element.layout=layout;},async react(element,data,layout){assert.equal(element,graph);calls++;element.data=data;element.layout=layout;}};
const sandbox={console,setTimeout,clearTimeout,Plotly,document:{getElementById:id=>elements.get(id),querySelector:()=>({})}};
vm.createContext(sandbox);vm.runInContext('Array.prototype.at=Array.prototype.at||function(i){return this[i<0?this.length+i:i];};',sandbox);vm.runInContext(source,sandbox);sandbox.__reactTest.set();
Array.prototype.at=Array.prototype.at||function(i){return this[i<0?this.length+i:i];};
const result={grid:{x_edges:[0,100],y_edges:[0,100],bin_width:100},measurement:{id:'pla_count',label:'PLA count',units:'PLA/bin'},sections:[],arms:{HK1:{homecage_mean:[1],running_mean:[2],comparison_value:[1],homecage_valid_section_n:[3],running_valid_section_n:[3]}},_options:{width:100,_displayPlan:{pointDetail:false}}};
(async()=>{
 assert.equal(await sandbox.__reactTest.plot('map',result,'comparison',{min:-3,max:3,palette:[[0,'#000000'],[1,'#ffffff']]},'chat',()=>true,true),true);
 assert.equal(await sandbox.__reactTest.plot('map',result,'comparison',{min:-3,max:3,palette:[[0,'#000000'],[1,'#ffffff']]},'chat',()=>true,true),true);
 assert.equal(calls,2);assert.equal(creations,0);assert.equal(unhover,2);assert.equal(bindings,5);assert.equal(elements.get('map'),graph);
 const heatmap=graph.data.find(t=>t.type==='heatmap');assert.equal(heatmap.customdata,undefined); // No per-map duplicate cell arrays.
 const inspected=UI.binSelection(sandbox.__reactTest.record(),{pointNumber:[0,0]});
 assert.equal(inspected.raw_value,1);assert.equal(inspected.rows.find(r=>r[0]==='Homecage mean')[1],1);assert.equal(inspected.rows.find(r=>r[0]==='Running mean')[1],2);
 assert.equal(inspected.rows.find(r=>r[0]==='Homecage defined section N')[1],3);assert.equal(inspected.rows.find(r=>r[0]==='Running defined section N')[1],3);
 graph.__cometAtlasGestureActive=true;
 assert.equal(await sandbox.__reactTest.plot('map',result,'comparison',{min:-3,max:3,palette:[]},'chat',()=>true,true),false);assert.equal(calls,2);
 // A partial cancelled initialization may leave a card with no Plotly data.
 // Recover that graph in place and rebind its listeners without replacing cards.
 graph.__cometAtlasGestureActive=false;delete graph.data;
 assert.equal(await sandbox.__reactTest.plot('map',result,'comparison',{min:-3,max:3,palette:[[0,'#000000'],[1,'#ffffff']]},'chat',()=>true,true),true);
 assert.equal(creations,1);assert.equal(bindings,10);assert.equal(elements.get('map'),graph);
})().catch(error=>{console.error(error);process.exitCode=1;});
''')

    def test_fine_grid_changes_bin_counts_from_coordinates_not_interpolation(self):
        self.node(r'''
const E=require('./scripts/comet_multimarker_engine.js');
const sections=[];
for(const arm of ['HK1','PFKP'])for(const condition of ['Homecage','Running'])for(let i=0;i<3;i++){
 sections.push({section_id:arm+condition+i,animal_id:condition+i,condition,pla_type:arm,x:[10.2,11.2],y:[10.2,10.2],area:[1,1],intensity:[2,2],nearest_neighbor_distance:[1,1],linked_eligible:[true,true],markers:{chat:{flag:[1,1],overlap_area:[1,1],overlap_percent:[100,100],unlinked:{}}}});
}
const d={markers:[{id:'chat',label:'ChAT'}],sections,grid:{x_edges:[0,100,200,300,400,500,600,700,800,900,1000],y_edges:[0,100,200,300,400,500,600,700,800,900,1000]}};
const before=E.region(d,{marker:'chat',measurement:'pla_count',window:[0,1000,0,1000]});
const coarse=E.calculate(d,{marker:'chat',measurement:'pla_count',width:100});
const plan=UI.adaptiveDetailPlan({analysis:[0,1000,0,1000],viewport:{x:[0,200],y:[200,0]}});
assert.equal(plan.width,1);
const fine=E.calculate(d,{marker:'chat',measurement:'pla_count',width:plan.width,window:plan.window});
assert.equal(coarse.arms.HK1.homecage_mean[0],2);
const defined=fine.arms.HK1.homecage_mean.filter(v=>v!==null);assert.equal(Math.max(...defined),1);
assert.equal(defined.reduce((s,x)=>s+x,0),2);
assert.deepEqual(E.region(d,{marker:'chat',measurement:'pla_count',window:[0,1000,0,1000]}),before);
''')

    def test_partner_limits_and_exact_object_geometry(self):
        self.node(r'''
const p=UI.adaptiveDetailPlan({analysis:[0,1000,0,1000],viewport:{x:[10,30],y:[30,10]},partner:true});
assert.equal(p.width,100);assert.equal(p.pointDetail,false);
const capped=UI.adaptiveDetailPlan({analysis:[-500,1000,-500,1000],viewport:{x:[-.1,399.9],y:[399.9,-.1]}});
assert.equal(capped.width,2);assert.equal(capped.coarsened,true);assert.equal(capped.plannedWidth,1);
assert.deepEqual(UI.measuredBox({width:[4],height:[2]},{x:[7],y:[9]},0),{xmin:5,xmax:9,ymin:8,ymax:10});
assert.equal(UI.measuredBox({width:[null],height:[2]},{x:[7],y:[9]},0),null);
const s={x:Array.from({length:30000},(_,i)=>i/100),y:Array(30000).fill(1)};
const ids=UI.visibleIndices(s,[0,300,0,2]);assert.equal(ids.length,30000);assert.equal(ids[ids.length-1],29999);
assert.deepEqual(UI.visibleIndices({x:[0,1,2],y:[0,1,2]},[0,2,0,2]),[0,1]);
''')

    def test_map_reset_button_restores_overview_without_resetting_analysis_roi(self):
        self.node(r'''
const fs=require('fs'),vm=require('vm');
let source=fs.readFileSync('./scripts/comet_multimarker_ui.js','utf8');
const end='})(typeof window!==\'undefined\'?window:globalThis);';
assert.ok(source.includes(end));
source=source.replace(end,`scope.__resetTest={
 set(w,v){windowBounds=w;viewport=v;},
 get(){return {window:windowBounds,viewport};},
 config(){return createMapConfig(resetMapZoom,{home:{path:'native-home-icon'}});}
};`+end);
const sandbox={console,setTimeout,clearTimeout};vm.createContext(sandbox);vm.runInContext(source,sandbox);
const test=sandbox.__resetTest,config=test.config();
assert.ok(config.modeBarButtonsToRemove.includes('resetScale2d'));
assert.equal(config.doubleClick,false); // Plotly must not restore a stale fine-grid range.
const reset=config.modeBarButtonsToAdd.find(b=>b.name==='Reset map zoom');assert.ok(reset);
(async()=>{
 test.set(null,{x:[10,30],y:[30,10]});await reset.click();
 assert.equal(test.get().viewport,null);assert.equal(test.get().window,null);
 const roi=[100,1100,200,1200];test.set(roi,{x:[500,700],y:[800,600]});await reset.click();
 assert.equal(test.get().viewport,null);assert.deepEqual(test.get().window,roi);
 const plan=UI.adaptiveDetailPlan({analysis:test.get().window,viewport:test.get().viewport});
 assert.deepEqual(plan.window,roi);assert.equal(plan.width,100);
 await reset.click();assert.equal(test.get().viewport,null); // Repeated resets never short-circuit.
})().catch(error=>{console.error(error);process.exitCode=1;});
''')


if __name__ == '__main__':
    unittest.main()
