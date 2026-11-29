"""Theme presentation changes must preserve calculated evidence and zoom state."""
from pathlib import Path
import shutil
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[1]
NODE = shutil.which('node')
FIXTURE = r'''
class Element {
 constructor(){this.dataset={};this.style={};this.attributes={};this.children=[];this.events={};}
 setAttribute(k,v){this.attributes[k]=String(v);}
 getAttribute(k){return this.attributes[k];}
 appendChild(node){this.children.push(node);return node;}
 addEventListener(name,fn){this.events[name]=fn;}
}
const root=new Element(),slot=new Element(),domEvents={},writes=[],media={matches:true,events:{},addEventListener(name,fn){this.events[name]=fn;}};
const document={documentElement:root,readyState:'loading',getElementById:id=>id==='theme-toggle-slot'?slot:null,createElement:()=>new Element(),addEventListener:(name,fn)=>domEvents[name]=fn,querySelectorAll:()=>[]};
const env={document,matchMedia:()=>media,localStorage:{getItem:()=>null,setItem:(key,value)=>writes.push([key,value])}};
'''


@unittest.skipUnless(NODE, 'Node is required for theme presentation checks')
class UIThemeTests(unittest.TestCase):
    def run_node(self, code):
        program = "const assert=require('assert').strict;const T=require('./scripts/comet_ui_theme.js');\n" + FIXTURE + code
        result = subprocess.run([NODE, '-e', program], cwd=ROOT, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_accessible_switch_uses_system_preference_and_persists_explicit_choice(self):
        self.run_node(r'''
const theme=T.createTheme(env).init();assert.equal(theme.mode,'dark');assert.equal(theme.preference,'system');
assert.equal(root.dataset.cometTheme,'dark');assert.equal(root.style.colorScheme,'dark');assert.equal(slot.children.length,1);
const button=slot.children[0];assert.equal(button.getAttribute('role'),'switch');assert.equal(button.getAttribute('aria-label'),'Dark mode');assert.equal(button.getAttribute('aria-checked'),'true');
theme.init();domEvents.DOMContentLoaded();assert.equal(slot.children.length,1,'initialization cannot duplicate controls');
(async()=>{
 await theme.setTheme('light');assert.equal(theme.mode,'light');assert.equal(button.getAttribute('aria-checked'),'false');assert.deepEqual(writes.pop(),[T.STORAGE_KEY,'light']);
 media.matches=true;media.events.change();await theme.ready;assert.equal(theme.mode,'light','an explicit choice survives system changes');
 await theme.setTheme('system');media.matches=false;media.events.change();await theme.ready;assert.equal(theme.mode,'light');
 media.matches=true;media.events.change();await theme.ready;assert.equal(theme.mode,'dark');
 button.events.click();await theme.ready;assert.equal(theme.mode,'light');assert.equal(theme.preference,'light');
 await assert.rejects(theme.setTheme('rainbow'));
})().catch(e=>{console.error(e);process.exitCode=1;});
''')

    def test_storage_restrictions_and_saved_preferences_do_not_block_viewing(self):
        self.run_node(r'''
const restricted={...env,get localStorage(){throw Error('file storage disabled');}};
const theme=T.createTheme(restricted).init();assert.equal(theme.mode,'dark');
(async()=>{
 await theme.setTheme('light');assert.equal(theme.mode,'light');
 const saved=T.createTheme({...env,localStorage:{getItem:()=> 'light',setItem(){}}}).init();assert.equal(saved.mode,'light');
 const invalid=T.createTheme({...env,localStorage:{getItem:()=> 'invalid',setItem(){}}}).init();assert.equal(invalid.mode,'dark');
})().catch(e=>{console.error(e);process.exitCode=1;});
''')

    def test_preparation_clones_only_presentation_and_keeps_scientific_colours_and_values(self):
        self.run_node(r'''
const theme=T.createTheme(env).init(),range=[12,45],z=[[0,null,2]],colours=[[0,'#2166ac'],[.5,'#fff'],[1,'#b2182b']];
const layout={paper_bgcolor:'white',plot_bgcolor:'#e4e9ee',font:{family:'Arial',color:'#111',size:12},title:{text:'Scientific question',font:{size:15,color:'#333'}},xaxis:{range,title:{text:'Export units'},scaleanchor:'y'},yaxis:{range:[50,10],showticklabels:false},legend:{font:{size:10}},uirevision:'same-analysis'};
const data=[{type:'heatmap',x:[0,1,2,3],z,colorscale:colours,zmin:-3,zmax:3,colorbar:{title:{text:'Signed difference'},tickfont:{size:9}}},{type:'scatter',x:[1],y:[2],marker:{color:['#a12345'],colorbar:{title:'Marker intensity'}},line:{color:'#718998'},meta:{kind:'actual outline'}}];
const before=JSON.stringify({layout,data}),prepared=theme.prepareLayout(layout),traces=theme.prepareData(data);
assert.equal(JSON.stringify({layout,data}),before,'source objects are never mutated');
assert.notEqual(prepared,layout);assert.equal(prepared.paper_bgcolor,T.PALETTES.dark.surface);assert.equal(prepared.plot_bgcolor,'#e4e9ee','missing-data grey is invariant');assert.equal(prepared.uirevision,'same-analysis');assert.equal(prepared.xaxis.range,range);
assert.equal(prepared.font.size,12);assert.equal(prepared.title.text,'Scientific question');assert.equal(prepared.title.font.size,15);assert.equal(prepared.font.color,T.PALETTES.dark.text);assert.equal(prepared.xaxis.title.font.color,T.PALETTES.dark.text);
assert.equal(traces[0].z,z);assert.equal(traces[0].colorscale,colours);assert.equal(traces[0].zmin,-3);assert.equal(traces[0].zmax,3);assert.equal(traces[0].colorbar.title.text,'Signed difference');assert.equal(traces[0].colorbar.tickfont.color,T.PALETTES.dark.text);
assert.equal(traces[1].marker.color,data[1].marker.color);assert.equal(traces[1].line,data[1].line);assert.equal(traces[1].marker.colorbar.title.text,'Marker intensity');
assert.equal(theme.prepareData([{type:'scatter',x:range}])[0].x,range);assert.equal(theme.prepareLayout({}).plot_bgcolor,T.PALETTES.dark.surface);
''')

    def test_existing_graph_retint_uses_guarded_public_updates_and_skips_suspended_previews(self):
        self.run_node(r'''
const trace={type:'heatmap',z:[[0,1]],colorscale:[[0,'#fff'],[1,'#222']],zmin:0,zmax:1,colorbar:{title:{text:'Count'}}},layout={xaxis:{range:[0,10]},yaxis:{range:[10,0]},plot_bgcolor:'#e4e9ee',uirevision:'keep'};
const plot={data:[trace],layout,dataset:{},isConnected:true},suspended={data:[trace],layout,dataset:{},isConnected:true},records=new Map(),updates=[];
const record={el:plot,chain:Promise.resolve(),suspended:false,fitting:false},hidden={el:suspended,chain:Promise.resolve(),suspended:true,fitting:false};records.set(plot,record);records.set(suspended,hidden);
env.COMET_PLOT_LIFECYCLE={records};env.Plotly={async relayout(patchPlot,patch){assert.equal(record.fitting,true,'axis-bearing theme updates cannot trigger a zoom calculation');updates.push(['layout',patch]);assert.equal(patchPlot,plot);},async restyle(patchPlot,patch,indices){assert.equal(record.fitting,true);updates.push(['trace',patch,indices]);assert.equal(patchPlot,plot);}};
const before=JSON.stringify({trace,layout}),theme=T.createTheme(env).init();
(async()=>{
 await theme.retintExisting();assert.equal(updates.length,2);assert.equal(record.fitting,false);assert.equal(plot.dataset.cometTheme,'dark');assert.equal(suspended.dataset.cometTheme,undefined);
 assert.equal(JSON.stringify({trace,layout}),before,'retint never directly mutates graph source arrays or layouts');
 assert.equal(updates[0][1].xaxis.range,layout.xaxis.range);assert.deepEqual(updates[1][2],[0]);assert.deepEqual(Object.keys(updates[1][1]).sort(),['colorbar.tickfont.color','colorbar.title.font.color']);
 await theme.setTheme('light');assert.equal(updates[2][1].paper_bgcolor,T.PALETTES.light.surface);assert.equal(plot.dataset.cometTheme,'light');
 env.Plotly.relayout=async()=>{throw Error('display failure');};await assert.rejects(theme.retintExisting());assert.equal(record.fitting,false,'failure must release the guard');
})().catch(e=>{console.error(e);process.exitCode=1;});
''')

    def test_theme_styles_do_not_override_scientific_map_fills(self):
        css = (ROOT/'scripts/comet_ui_theme.css').read_text()
        self.assertIn('[data-comet-theme="dark"]', css)
        self.assertIn('.comet-theme-toggle[aria-checked="true"]', css)
        for forbidden in ('.comet-vector-cells', '.heatmaplayer', '.scatterlayer', 'filter:invert', 'filter: invert'):
            self.assertNotIn(forbidden, css)


if __name__ == '__main__':
    unittest.main()
