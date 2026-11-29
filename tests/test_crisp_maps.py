"""Display geometry and non-obscuring inspection without changing measurements."""
from pathlib import Path
import shutil
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[1]
NODE = shutil.which("node")


DOM_FIXTURE = r"""
class Node {
 constructor(tag='div') {this.tagName=tag;this.children=[];this.attributes={};this.style={};this.dataset={};this._text='';this._html='';this.className='';this.isConnected=true;this.handlers={};}
 setAttribute(k,v){this.attributes[k]=String(v);if(k==='class')this.className=String(v);}
 getAttribute(k){return this.attributes[k]??null;}
 get classList(){return {contains:name=>this.className.split(/\s+/).includes(name)};}
 appendChild(n){n.parentNode=this;this.children.push(n);return n;}
 replaceChildren(...nodes){this.children=[];for(const n of nodes)this.appendChild(n);}
 remove(){if(this.parentNode)this.parentNode.children=this.parentNode.children.filter(n=>n!==this);this.isConnected=false;}
 set textContent(v){this._text=String(v);this.children=[];}
 get textContent(){return this._text+this.children.map(n=>n.textContent).join('');}
 set innerHTML(v){this._html=String(v);this.children=[];this._text=String(v).replace(/<[^>]*>/g,'').replace(/&amp;/g,'&').replace(/&lt;/g,'<').replace(/&gt;/g,'>');
  // The fixture retains selector handles, but resets their contents and state
  // when the inspector markup is replaced, just as fresh DOM controls would.
  if(this.classList.contains('comet-inspection')&&this.selectors){this.selectors.tbody.textContent='Move over a bin or an object to see its measurements here.';this.selectors.button.disabled=true;this.selectors['.comet-inspection-state'].textContent='Hover to inspect · click to hold';}
 }
 get innerHTML(){return this._html;}
 querySelector(selector){if(this.selectors?.[selector])return this.selectors[selector];return this.children.find(n=>selector==='image'?n.tagName==='image':selector[0]==='.'?n.classList.contains(selector.slice(1)):n.tagName===selector)||null;}
 querySelectorAll(selector){return this.allSelectors?.[selector]||[];}
 on(name,fn){(this.handlers[name]??=[]).push(fn);return this;}
 removeListener(name,fn){const list=this.handlers[name];if(list){const i=list.lastIndexOf(fn);if(i>=0)list.splice(i,1);}return this;}
 removeAllListeners(name){if(name)delete this.handlers[name];else this.handlers={};return this;}
 emit(name,event){for(const fn of [...this.handlers[name]||[]])fn(event);}
 after(n){this.nextElementSibling=n;n.parentNode=this.parentNode;}
 getBoundingClientRect(){return {width:600,height:500};}
 closest(selector){if(selector==='main')return main;if(selector==='[role="tabpanel"]')return panel;if(selector==='[hidden]')return null;return null;}
}
const main=new Node('main'),panel=new Node('section');panel.hidden=false;panel.dataset={};
const head=new Node('head'),ids=new Map(),listeners=new Map();
const doc={head,readyState:'loading',createElement:tag=>new Node(tag),createElementNS:(_,tag)=>new Node(tag),
 getElementById:id=>ids.get(id)||null,querySelector:selector=>selector==='main'?main:null,
 addEventListener:(name,fn)=>listeners.set(name,fn)};
function makePlot(id,trace){
 const plot=new Node('div');plot.id=id;ids.set(id,plot);plot.parentNode=main;
 const group=new Node('g'),image=new Node('image');group.appendChild(image);
 plot.allSelectors={'.heatmaplayer > g.hm':[group]};plot._fullData=trace?[trace]:[];
 plot._fullLayout={xaxis:{range:[0,3],c2p:v=>v*10},yaxis:{range:[2,0],c2p:v=>20-v*10}};
 const inspector=new Node('section');inspector.className='comet-inspection';
 inspector.selectors={'button':new Node('button'),'.comet-inspection-state':new Node('span'),'tbody':new Node('tbody')};
 plot.nextElementSibling=inspector;
 return {plot,group,image,inspector,body:inspector.selectors.tbody,button:inspector.selectors.button,status:inspector.selectors['.comet-inspection-state']};
}
"""


@unittest.skipUnless(NODE, "Node is required for browser display checks")
class CrispMapsTests(unittest.TestCase):
    def run_node(self, code, dom=False):
        program = "const assert=require('assert');const C=require(process.argv[1]+'/comet_crisp_maps.js');\n"
        if dom:
            program += DOM_FIXTURE
        result = subprocess.run(
            [NODE, "-e", program + code, str(ROOT / "scripts")],
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_edges_keep_exact_nonuniform_and_descending_coordinates(self):
        self.run_node(r"""
const supplied=[-5,-1,7,9],before=JSON.stringify(supplied);
assert.strictEqual(C.edges(supplied,3),supplied,'supplied bin boundaries are used without resampling');
assert.deepStrictEqual(C.edges([9,7,-1,-5],3),[9,7,-1,-5]);
assert.deepStrictEqual(C.edges([1,3,7],3),[0,2,5,9]);
assert.deepStrictEqual(C.edges([7,3,1],3),[9,5,2,0]);
assert.deepStrictEqual(C.edges([10],1,0,4),[8,12]);
assert.deepStrictEqual(C.edges(undefined,3,10,2),[9,11,13,15]);
assert.strictEqual(C.edges([1],3),null,'incompatible coordinates cannot fabricate bin geometry');
assert.equal(JSON.stringify(supplied),before);
""")

    def test_colours_preserve_linear_reversed_and_categorical_scales(self):
        self.run_node(r"""
assert.deepStrictEqual(C.rgb('#369'),[51,102,153]);
assert.deepStrictEqual(C.rgb('rgb(12, 34, 56)'),[12,34,56]);
assert.deepStrictEqual(C.rgb('rgba(12,34,56,0.7)'),[12,34,56]);
const scale=[[0,'#000000'],[1,'rgb(255,255,255)']];
assert.equal(C.color(-1,0,10,scale),'#000000');
assert.equal(C.color(20,0,10,scale),'#ffffff');
assert.equal(C.color(5,0,10,scale),'#808080');
assert.equal(C.color(0,0,10,scale,true),'#ffffff');
const steps=[[0,'#fff'],[.25,'#fff'],[.25,'#c49a55'],[.5,'#c49a55'],[.5,'#4c9b9b'],[.75,'#4c9b9b'],[.75,'#143e68'],[1,'#143e68']];
assert.deepStrictEqual([0,1,2,3].map(v=>C.color(v,-.5,3.5,steps)),['#ffffff','#c49a55','#4c9b9b','#143e68']);
assert.strictEqual(C.color(1,0,2,[[0,'unsupported'],[1,'#ffffff']]),null);
""")

    def test_svg_runs_keep_true_edges_zero_and_undefined_gaps(self):
        self.run_node(r"""
const trace={x:[0,1,3,8],y:[-1,2,5],z:[[0,0,null],[2,NaN,Infinity]],zmin:0,zmax:2,colorscale:[[0,'#fff'],[1,'#000']]};
const before=JSON.stringify(trace),a=C.cellPaths(trace,{range:[8,0],c2p:v=>80-v*10},{range:[-1,5],c2p:v=>(v+1)*5});
assert.equal(a.cells,3,'zero is a measured value, null/NaN/infinity are not');
assert.equal(a.groups.size,2);
assert.equal(a.groups.get('#ffffff'),'M50,0H80V15H50Z','adjacent same-colour cells merge at their exact outside edges');
assert.equal(a.groups.get('#000000'),'M70,15H80V30H70Z');
assert.equal(JSON.stringify(trace),before,'renderer never modifies source measurements');
const gap={...trace,z:[[0,null,0],[null,null,null]]},b=C.cellPaths(gap,{range:[0,8],c2p:v=>v},{range:[5,-1],c2p:v=>v});
assert.equal(b.groups.get('#ffffff'),'M0,-1H1V2H0ZM3,-1H8V2H3Z','same-colour cells cannot bridge undefined gaps');
""")

    def test_viewport_culling_and_budget_do_not_clip_or_invent_measurements(self):
        self.run_node(r"""
const t={x:[0,1,3,8],y:[0,2,5],z:[[0,1,2],[3,4,5]],zmin:0,zmax:5,colorscale:[[0,'#000'],[1,'#fff']]};
const xa={range:[3,1],c2p:v=>v*10},ya={range:[0,2],c2p:v=>v*10};
const p=C.cellPaths(t,xa,ya,1);assert.equal(p.cells,1);assert.equal(p.rows,1);assert.equal(p.columns,1);
assert.equal([...p.groups.values()][0],'M10,0H30V20H10Z','cells merely touching viewport boundary are excluded');
const partial=C.cellPaths(t,{range:[1.5,2],c2p:v=>v*10},ya,1);
assert.equal([...partial.groups.values()][0],'M10,0H30V20H10Z','intersecting cells keep their true full edges for the plot clip');
assert.equal(C.cellPaths(t,{range:[0,8],c2p:v=>v},ya,2),null,'over-budget drawing falls back, never samples bins');
assert.equal(C.cellPaths({...t,colorscale:'Viridis'},xa,ya),null,'unsupported palettes use the existing Plotly image');
""")

    def test_prepare_keeps_scientific_arrays_and_specific_inspectors(self):
        self.run_node(r"""
const A=C.install({document:doc,requestAnimationFrame:f=>f()}),z=[[0,null],[1,2]],custom=[[[21,'row 10']]],data=[
 {type:'heatmap',z,customdata:custom,hovertemplate:'Value=%{z}',hoverinfo:'all'},
 {type:'scatter',x:[1],y:[2],hoverinfo:'skip',meta:{kind:'outline'}}];
const snapshot=JSON.stringify(data),prepared=A.prepare('sd-map-HK1-Homecage',data);
assert.notStrictEqual(prepared,data);assert.notStrictEqual(prepared[0],data[0]);
assert.strictEqual(prepared[0].z,z);assert.strictEqual(prepared[0].customdata,custom);
assert.equal(prepared[0].hoverinfo,'none');assert.equal(prepared[0].hovertemplate,null);
assert.strictEqual(prepared[1],data[1],'decorative non-event layers remain untouched');
assert.strictEqual(A.prepare('difference-HK1',data),data);
assert.strictEqual(A.prepare('mm-map-0-2',data),data);
assert.equal(JSON.stringify(data),snapshot,'original templates remain available to the below-map inspector');
assert.deepStrictEqual(A.templateText('<b>Section 21F_Hk1</b><br>Object Id=%{customdata[0]}<br>Native X=%{customdata[1]:.2f}<br>Area=%{z:.3g}<extra>ignored</extra>',{customdata:[341,1234.567],z:null}),['Section 21F_Hk1','Object Id=341','Native X=1,234.57','Area=Undefined']);
""", dom=True)

    def test_below_map_inspection_pins_source_identity_and_redraws_geometry(self):
        self.run_node(r"""
const A=C.install({document:doc,requestAnimationFrame:f=>f()}),trace={type:'heatmap',x:[0,1,3],y:[0,2],z:[[0,2]],zmin:0,zmax:2,colorscale:[[0,'#fff'],[1,'#000']],hovertemplate:'<b>21F_Hk1</b><br>Object Id=%{customdata[0]}<br>CSV row=%{customdata[1]}<br>Native X=%{customdata[2]:.2f}<br>Value=%{z:.3g}<extra>not displayed</extra>'};
const {plot,group,image,body,button,status}=makePlot('alignment-plot',trace);A.decorate(plot,[trace]);
assert.equal(image.style.opacity,'0');assert.equal(plot.dataset.cometCellRenderer,'exact-svg');
assert.equal(group.querySelector('.comet-vector-cells').getAttribute('pointer-events'),'none');
assert.equal(group.querySelector('.comet-vector-cells').getAttribute('data-cell-count'),'2');
const event={points:[{curveNumber:0,x:.5,y:1,z:0,customdata:[700,702,1543.25]}]};
plot.emit('plotly_hover',event);assert(body.textContent.includes('21F_Hk1'));assert(body.textContent.includes('700'));assert(body.textContent.includes('702'));assert(body.textContent.includes('1,543.25'));
assert(!body.textContent.includes('not displayed'));
plot.emit('plotly_click',event);assert.equal(button.disabled,false);assert(status.textContent.includes('held'));
plot.emit('plotly_hover',{points:[{...event.points[0],customdata:[999,1001,2000]}]});assert(!body.textContent.includes('999'),'pointer movement cannot overwrite a held selection');
button.onclick();plot.emit('plotly_hover',{points:[{...event.points[0],customdata:[999,1001,2000]}]});assert(body.textContent.includes('999'));
plot._fullLayout.xaxis.range=[1,3];plot.emit('plotly_relayout',{});
assert.equal(group.querySelector('.comet-vector-cells').getAttribute('data-cell-count'),'1');
plot._fullData=[{...trace,colorscale:'unsupported'}];plot.emit('plotly_afterplot',{});
assert.equal(group.querySelector('.comet-vector-cells'),null,'fallback removes stale SVG cells');assert.equal(image.style.opacity,'');
""", dom=True)

    def test_svg_cache_reuses_only_same_render_geometry_trace_and_live_layer(self):
        self.run_node(r"""
const A=C.install({document:doc,requestAnimationFrame:f=>f()}),z=[[0,2]],x=[0,1,3],y=[0,2],before=JSON.stringify({z,x,y});
const trace={type:'heatmap',x,y,z,zmin:0,zmax:2,colorscale:[[0,'#fff'],[1,'#000']]};
const {plot,group}=makePlot('difference-HK1',trace);plot.__cometCrispRevision=1;
const xa=plot._fullLayout.xaxis,ya=plot._fullLayout.yaxis;xa._length=30;ya._length=20;xa._offset=10;ya._offset=15;
const layer=()=>group.querySelector('.comet-vector-cells'),first=()=>layer().children[0];
A.draw(plot);const initialLayer=layer(),initialPath=first(),initialGeometry=initialPath.getAttribute('d');
A.draw(plot);assert.strictEqual(layer(),initialLayer);assert.strictEqual(first(),initialPath,'identical draw must retain actual SVG path nodes, not merely reproduce their contents');
assert.equal(plot.dataset.cometVectorCells,'2');
xa.range=[1,3];A.draw(plot);const cropped=first();assert.notStrictEqual(cropped,initialPath);assert.equal(layer().getAttribute('data-cell-count'),'1');
assert.notEqual(cropped.getAttribute('d'),initialGeometry);A.draw(plot);assert.strictEqual(first(),cropped);
xa._length=60;xa.c2p=v=>v*20;A.draw(plot);const resized=first();assert.notStrictEqual(resized,cropped);assert.notEqual(resized.getAttribute('d'),cropped.getAttribute('d'));
xa._offset=20;A.draw(plot);const moved=first();assert.notStrictEqual(moved,resized,'axis offset changes invalidate cached placement');
plot.__cometCrispRevision++;A.draw(plot);const revised=first();assert.notStrictEqual(revised,moved,'a new recorded render may contain new values even with the same trace object');
trace.zmax=4;A.draw(plot);const recolored=first();assert.notStrictEqual(recolored,revised);assert.equal(recolored.getAttribute('fill'),'#808080');
trace.colorscale=[[0,'#ffffff'],[1,'rgb(255,0,0)']];A.draw(plot);const repaletted=first();assert.notStrictEqual(repaletted,recolored);assert.equal(repaletted.getAttribute('fill'),'#ff8080');
trace.opacity=.4;A.draw(plot);const faded=first();assert.notStrictEqual(faded,repaletted);assert.equal(layer().getAttribute('opacity'),'0.4');
plot._fullData=[{...trace}];A.draw(plot);const retraced=first();assert.notStrictEqual(retraced,faded,'replacement trace identity invalidates even within the same revision');
const replacement=new Node('g');replacement.setAttribute('class','comet-vector-cells');initialLayer.remove();group.appendChild(replacement);
A.draw(plot);assert.strictEqual(layer(),replacement);assert.equal(replacement.children.length,1,'a replaced SVG layer must be populated even if the old geometry signature matches');assert.notStrictEqual(first(),retraced);
const newGroup=new Node('g');newGroup.appendChild(new Node('image'));plot.allSelectors['.heatmaplayer > g.hm']=[newGroup];A.draw(plot);
const newLayer=newGroup.querySelector('.comet-vector-cells');assert(newLayer);assert.notStrictEqual(newLayer,replacement);assert.equal(newLayer.getAttribute('data-cell-count'),'1');
assert.strictEqual(trace.z,z);assert.strictEqual(trace.x,x);assert.strictEqual(trace.y,y);assert.equal(JSON.stringify({z,x,y}),before,'all geometry and scientific arrays are retained unchanged');
// Standalone callers have no reliable render epoch: do not hide a direct
// source-value change behind the lifecycle-specific cache.
const freeTrace={...trace,z:[[0,2]],zmax:2,colorscale:[[0,'#fff'],[1,'#000']]},free=makePlot('standalone-map',freeTrace);A.draw(free.plot);
const firstFree=free.group.querySelector('.comet-vector-cells').children[0];freeTrace.z[0][0]=2;A.draw(free.plot);
assert.notStrictEqual(free.group.querySelector('.comet-vector-cells').children[0],firstFree);
assert.equal(free.group.querySelector('.comet-vector-cells').children[0].getAttribute('fill'),'#000000');
""", dom=True)

    def test_lifecycle_passes_unmodified_source_to_inspector_after_render_and_resize(self):
        self.run_node(r"""
const {createPlotLifecycle}=require(process.argv[1]+'/comet_plot_lifecycle.js'),A=C.install({document:doc,requestAnimationFrame:f=>f()});
const trace={type:'heatmap',x:[0,1,3],y:[0,2],z:[[0,2]],zmin:0,zmax:2,colorscale:[[0,'#fff'],[1,'#000']],hovertemplate:'HK1 · 21F_Hk1<br>Raw count=%{z}<br>Source object=%{customdata[0]}'};
const {plot,body,status,button}=makePlot('coverage-HK1-Homecage',trace),source=[trace],before=JSON.stringify(source);let nativeCalls=0,relayouts=0;
const native=async(el,data,layout)=>{nativeCalls++;el.data=data;el.layout=layout;el._fullData=data;el._fullLayout={xaxis:{...layout.xaxis,c2p:v=>v*10},yaxis:{...layout.yaxis,c2p:v=>v*10}};return el;};
const P={newPlot:(...args)=>{args[0].handlers={};return native(...args);},react:native,purge:()=>{},relayout:async(el,update)=>{relayouts++;for(const [k,v]of Object.entries(update)){const [key,field]=k.split('.');if(field)el.layout[key][field]=v;else el.layout[key]=v;}return el;},Plots:{resize:async()=>{throw Error('uncontrolled resize');}}};
const env={document:doc,Plotly:P,COMET_CRISP_MAPS:A,requestAnimationFrame:f=>setImmediate(f),setTimeout};
const life=createPlotLifecycle(env).install();
(async()=>{await P.newPlot(plot,source,{xaxis:{range:[0,3]},yaxis:{range:[2,0]}},{});
assert.equal(plot.data[0].hovertemplate,null);assert.equal(plot.data[0].hoverinfo,'none');assert.equal(JSON.stringify(source),before);
plot.emit('plotly_hover',{points:[{curveNumber:0,z:2,x:2,y:1,customdata:[111]}]});assert(body.textContent.includes('Raw count2'),'inspector uses the source template rather than suppressed display data');
const oldInspectorHover=plot.handlers.plotly_hover[0];let externalCalls=0;const externalHover=()=>externalCalls++;plot.on('plotly_hover',externalHover);
plot.emit('plotly_click',{points:[{curveNumber:0,z:2,x:2,y:1,customdata:[111]}]});assert(status.textContent.includes('held'));assert(body.textContent.includes('21F_Hk1'));
assert.equal(plot.dataset.cometCellRenderer,'exact-svg');await P.Plots.resize(plot);await life.whenIdle();
assert.equal(nativeCalls,1);assert(relayouts>=2);assert.equal(plot.dataset.cometCellRenderer,'exact-svg');
let fits=relayouts;plot.__cometMainGestureActive=true;await P.Plots.resize(plot);await life.whenIdle();
assert.equal(relayouts,fits,'resize cannot reset ranges while a main-map drag is active');
plot.__cometMainGestureActive=false;await P.Plots.resize(plot);await life.whenIdle();assert(relayouts>fits,'normal fitting resumes after the gesture');
fits=relayouts;plot.__cometAtlasGestureActive=true;await P.Plots.resize(plot);await life.whenIdle();
assert.equal(relayouts,fits,'resize cannot interrupt an atlas gesture');
plot.__cometAtlasGestureActive=false;await P.Plots.resize(plot);await life.whenIdle();assert(relayouts>fits);
const changedSource=[{...trace,hovertemplate:'PFKP · 22F_Pfkp<br>Raw count=%{z}<br>Source object=%{customdata[0]}'}],changedBefore=JSON.stringify(changedSource);
await P.react(plot,changedSource,{xaxis:{range:[1,3]},yaxis:{range:[2,0]}},{});assert.equal(nativeCalls,2);
assert.equal(plot.handlers.plotly_hover.length,2,'one inspector plus the unrelated callback survive react');
assert.equal(plot.handlers.plotly_hover.filter(fn=>fn!==externalHover).length,1,'exactly one inspector callback is bound');
assert(!plot.handlers.plotly_hover.includes(oldInspectorHover),'old source callback is removed');
assert.equal(plot.handlers.plotly_click.length,1);assert.equal(plot.handlers.plotly_relayout.length,1,'SVG redraw listener is retained without duplication');
assert.equal(button.disabled,true);assert.equal(status.textContent,'Hover to inspect · click to hold');
assert(!body.textContent.includes('21F_Hk1'),'changing arms clears a held readout from the previous source');
plot.emit('plotly_hover',{points:[{curveNumber:0,z:0,x:2,y:1,customdata:[222]}]});
assert(body.textContent.includes('22F_Pfkp'));assert(body.textContent.includes('222'));assert(!body.textContent.includes('111'));assert(!body.textContent.includes('21F_Hk1'));assert.equal(externalCalls,1);
assert.equal(life.records.get(plot).events.get('plotly_hover').length,2,'hydration records also contain only current callbacks');
assert.equal(JSON.stringify(source),before);assert.equal(JSON.stringify(changedSource),changedBefore);
})().catch(e=>{console.error(e);process.exitCode=1;});
""", dom=True)

    def test_disposal_cancels_hover_before_layout_deletion_but_react_keeps_native_handlers(self):
        self.run_node(r"""
const {createPlotLifecycle}=require(process.argv[1]+'/comet_plot_lifecycle.js');
const {plot}=makePlot('difference-HK1'),events=[],selector='.draglayer, .draglayer *, .hoverlayer, .hoverlayer *';
let currentNodes=[],pendingHover=null;
function installNativeHandlers(){currentNodes=[new Node('rect'),new Node('g')];for(const n of currentNodes)for(const k of ['onmousemove','onmouseout','onmouseover'])n[k]=()=>plot._fullLayout._hoverlayer;plot.allSelectors[selector]=currentNodes;}
function oldHandlersCleared(){for(const n of currentNodes)for(const k of ['onmousemove','onmouseout','onmouseover'])assert.equal(n[k],null,'discarded draggers must not retain callbacks into deleted layout');}
function oldHandlersRetained(){for(const n of currentNodes)for(const k of ['onmousemove','onmouseout','onmouseover'])assert.equal(typeof n[k],'function','react must retain live native interactions');}
const native=async(el,data,layout)=>{el.data=data;el.layout=layout;el._fullLayout={_hoverlayer:{},xaxis:{range:[0,1]},yaxis:{range:[1,0]}};return el;};
const P={Fx:{unhover(el){assert(el._fullLayout,'unhover must run before layout deletion');events.push('unhover');pendingHover=null;}},
 newPlot:async(...args)=>{oldHandlersCleared();assert.equal(pendingHover,null);events.push('newPlot');const out=await native(...args);installNativeHandlers();return out;},
 react:async(...args)=>{oldHandlersRetained();assert.equal(pendingHover,null);events.push('react');return native(...args);},
 purge(el){oldHandlersCleared();assert.equal(pendingHover,null);events.push('purge');delete el._fullLayout;delete el.data;delete el.layout;},
 relayout:async el=>el,Plots:{resize:async()=>{}}};
const life=createPlotLifecycle({document:doc,Plotly:P,requestAnimationFrame:f=>setImmediate(f),setTimeout}).install();
(async()=>{await P.newPlot(plot,[],{xaxis:{range:[0,1]},yaxis:{range:[1,0]}},{});
pendingHover=()=>plot._fullLayout._hoverlayer;await P.react(plot,[],{xaxis:{range:[0,1]},yaxis:{range:[1,0]}},{});
oldHandlersRetained();assert.deepStrictEqual(events.slice(-2),['unhover','react']);
pendingHover=()=>plot._fullLayout._hoverlayer;await P.newPlot(plot,[],{xaxis:{range:[0,1]},yaxis:{range:[1,0]}},{});
oldHandlersRetained();assert.deepStrictEqual(events.slice(-2),['unhover','newPlot']);
pendingHover=()=>plot._fullLayout._hoverlayer;P.purge(plot);
assert.deepStrictEqual(events.slice(-2),['unhover','purge']);assert.equal(plot._fullLayout,undefined);assert(!life.records.has(plot));oldHandlersCleared();
})().catch(e=>{console.error(e);process.exitCode=1;});
""", dom=True)


if __name__ == "__main__":
    unittest.main()
