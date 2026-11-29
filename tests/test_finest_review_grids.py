"""Changing difference bins must not coarsen alignment or support diagnostics."""
import json
from html.parser import HTMLParser
from pathlib import Path
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which('node'), 'Node is needed for browser grid-isolation checks')
class FinestReviewGridTests(unittest.TestCase):
    def node(self, code):
        result = subprocess.run([shutil.which('node'), '-e', code, str(ROOT / 'scripts')],
                                capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_alignment_uses_finest_counts_and_unsampled_native_points_when_difference_grid_changes(self):
        self.node(r'''
const assert=require('assert').strict,fs=require('fs'),vm=require('vm'),dir=process.argv[1];
const fineSection={section_id:'21F_Hk1',animal_id:'21F',condition:'Homecage',pla_type:'HK1',fixed_transform:{matrix:[[1,0,0],[0,1,0],[0,0,1]]},pla_counts:[[2,0]],chat_counts:[[0,9]],observed_support:[[true,true]]};
const fine={grid:{x_edges:[0,100,200],y_edges:[0,100]},sections:[fineSection]};
const coarse={grid:{x_edges:[0,1000],y_edges:[0,1000]},sections:[{...fineSection,pla_counts:[[99]],chat_counts:[[99]],observed_support:[[true]]}]};
const p={section_id:'21F_Hk1',x:[10,12,175],y:[15,16,50],native_x:[1010,1012,1175],native_y:[2015,2016,2050],object_id:[31,32,33],source_row:[33,34,35]};
let selected='1000';const app={mode:'exploratory',data:{},multiresolution:{resolutions:{100:fine,1000:coarse},pla_points:[p]},resolutions:{100:fine,1000:coarse},helpers:{esc:String,num:String,cfg:{}},alignmentHelpers:{},activeView:'differences',get current(){return this.resolutions[selected];},get resolution(){return selected;},get finestCurrent(){return fine;},get finestResolution(){return '100';}};
const nodes={'align-arm':{value:'HK1'},'panel-alignment':{hidden:true},'align-count-range':{value:'full'}};
const document={getElementById:id=>nodes[id],addEventListener(){}};
let source=fs.readFileSync(dir+'/comet_alignment_detail.js','utf8');
const end="})(typeof window!=='undefined'?window:globalThis);";
source=source.replace(end,"app.__gridTest={payload,sourceResolution,joinRows,customCounts,customPoints,countLimit};"+end);
const context={window:{document,COMET_CORE_EXPLORER:app},document};vm.createContext(context);vm.runInContext(source,context);
const t=app.__gridTest,entry=t.joinRows({rows:[{section_id:'21F_Hk1'}]})[0];
assert.strictEqual(t.payload(),fine);assert.equal(t.sourceResolution(),'100');assert.strictEqual(entry.section,fineSection);assert.strictEqual(entry.points,p);
assert.equal(t.customCounts(entry,'saved')[0][0][0],2);assert.equal(t.customCounts(entry,'saved')[0][1][1],9);assert.equal(t.customCounts(entry,'saved')[0][0][3],100);
const raw=t.customPoints(entry,'saved');assert.equal(raw.length,3);assert.equal(raw[2][0],33);assert.equal(raw[2][2],1175);assert.equal(raw[2][5],9);assert.equal(t.countLimit().maximum,2);
selected='100';assert.strictEqual(t.payload(),fine);selected='1000';assert.strictEqual(t.customPoints(entry,'saved'),raw);assert.equal(t.countLimit().maximum,2);
// The copied modules also work with an older core lacking the convenience getters.
delete app.finestCurrent;delete app.finestResolution;assert.equal(t.sourceResolution(),'100');assert.strictEqual(t.payload(),fine);
assert.deepEqual(p.x,[10,12,175]);assert.deepEqual(p.native_x,[1010,1012,1175]);
''')

    def test_support_uses_finest_grid_membership_bounds_and_points_after_coarse_difference_choice(self):
        self.node(r'''
const assert=require('assert').strict,fs=require('fs'),vm=require('vm'),dir=process.argv[1];
const sections=[{section_id:'21F_Hk1',animal_id:'21F',condition:'Homecage',pla_type:'HK1',pla_counts:[[2,0]],chat_counts:[[0,9]],observed_support:[[true,true]]},{section_id:'23M_Hk1',animal_id:'23M',condition:'Homecage',pla_type:'HK1',pla_counts:[[0,0]],chat_counts:[[1,0]],observed_support:[[true,false]]}];
const fine={grid:{x_edges:[0,100,200],y_edges:[0,100],display_directions:{x:'right',y:'down'}},sections,arms:{HK1:{homecage_observed_section_n:[[2,1]],running_observed_section_n:[[1,0]],homecage_mean:[[2/3,0]],running_mean:[[0,0]],difference:[[-2/3,0]],displayable:[[true,true]]}}};
const coarse={grid:{x_edges:[-1000,1000],y_edges:[-1000,1000]},sections:[{...sections[0],pla_counts:[[99]],chat_counts:[[99]],observed_support:[[true]]}],arms:{HK1:{homecage_observed_section_n:[[99]]}}};
const p={section_id:'21F_Hk1',pla_type:'HK1',x:[10,150,200],y:[10,10,10],native_x:[1010,1150,1200],native_y:[2010,2010,2010]};
let selected='1000';const app={mode:'exploratory',activeView:'differences',focusArm:'HK1',data:{},resolutions:{100:fine,1000:coarse},multiresolution:{pla_points:[p]},helpers:{num:String,esc:String,cfg:{},mapLayout:()=>({xaxis:{range:coarse.grid.x_edges.slice()},yaxis:{range:coarse.grid.y_edges.slice()}})},get current(){return this.resolutions[selected];},get resolution(){return selected;},get finestCurrent(){return fine;},get finestResolution(){return '100';}};
const events={},plot={layout:{xaxis:{range:[0,200]},yaxis:{range:[100,0]}},on(name,fn){events[name]=fn;}},nodes={'support-map':plot,'sd-link-zoom':{checked:false}};
const document={getElementById(id){if(nodes[id])return nodes[id];throw Error('Unexpected DOM lookup '+id);},addEventListener(){}};
let source=fs.readFileSync(dir+'/comet_support_detail.js','utf8');const end='})();',endAt=source.lastIndexOf(end);source=source.slice(0,endAt)+"app.__gridTest={sourceResolution,sourcePayload,sourceLayout,sections,nMatrix,matrixMembership,crop,countMaximum,pointsInWindow,bindOverview,getViewport:()=>state.viewport,setWindow(w){state.window=w;state.pointCache=null;}};"+source.slice(endAt);
const context={window:{COMET_CORE_EXPLORER:app},document};vm.createContext(context);vm.runInContext(source,context);const t=app.__gridTest;
assert.strictEqual(t.sourcePayload(),fine);assert.equal(t.sourceResolution(),'100');assert.deepEqual(Array.from(t.nMatrix('HK1','Homecage')[0]),[2,1]);assert.equal(t.sections().length,2);
assert.deepEqual(Array.from(t.sourceLayout().xaxis.range),[0,200]);assert.deepEqual(Array.from(t.sourceLayout().yaxis.range),[100,0]);
const membership=t.matrixMembership('HK1','Homecage');assert.equal(membership[0][0][0],2);assert(membership[0][1][1].includes('ChAT 9'));assert(membership[0][1][2].includes('23M_Hk1: PLA 0, ChAT 0'));
t.setWindow({xmin:0,xmax:200,ymin:0,ymax:100});const crop=t.crop(sections[0],'pla');assert.deepEqual(Array.from(crop.x),[0,100,200]);assert.deepEqual(Array.from(crop.z[0]),[2,0]);assert.equal(t.countMaximum('pla'),2);assert.equal(t.countMaximum('chat'),9);
const kept=t.pointsInWindow().get('21F_Hk1');assert.strictEqual(kept.record,p);assert.equal(kept.indices.length,3,'all exact PLA points including the final global edge are retained');
selected='100';assert.strictEqual(t.matrixMembership('HK1','Homecage'),membership);selected='1000';assert.deepEqual(Array.from(t.sourceLayout().xaxis.range),[0,200]);assert.equal(t.countMaximum('pla'),2);
delete app.finestCurrent;delete app.finestResolution;assert.strictEqual(t.sourcePayload(),fine);assert.equal(t.sourceResolution(),'100');
// Retinting and internal fitting must not be interpreted as a user zoom.
const lifecycleRecord={fitting:true};context.window.COMET_PLOT_LIFECYCLE={records:new Map([[plot,lifecycleRecord]])};t.bindOverview('support-map');
events.plotly_relayout({'xaxis.range':[500,700],'yaxis.range':[700,500]});assert.equal(t.getViewport(),null);
lifecycleRecord.fitting=false;events.plotly_relayout({'xaxis.range':[20,100],'yaxis.range':[100,20]});assert.deepEqual(Array.from(t.getViewport().x),[20,100]);
''')

    def test_help_disclosures_preserve_controls_and_leave_plot_containers_measurable(self):
        class Structure(HTMLParser):
            def __init__(self):
                super().__init__()
                self.details = 0
                self.plot_depths = {}
                self.controls = {}

            def handle_starttag(self, tag, attrs):
                attrs = dict(attrs)
                if tag == 'details':
                    self.details += 1
                identifier = attrs.get('id')
                if identifier in {'alignment-detail-plot', 'sd-maps', 'sd-details'}:
                    self.plot_depths[identifier] = self.details
                if identifier and tag in {'input', 'select', 'button'}:
                    self.controls[identifier] = attrs

            def handle_endtag(self, tag):
                if tag == 'details':
                    self.details -= 1

        parsed = []
        for filename, marker in [('comet_alignment_detail.js', 'article.innerHTML=`'),
                                 ('comet_support_detail.js', 'root.innerHTML=`')]:
            source = (ROOT / 'scripts' / filename).read_text()
            start = source.index(marker) + len(marker)
            stop = source.index('`;', start)
            parser = Structure()
            parser.feed(source[start:stop])
            self.assertEqual(parser.details, 0, 'Disclosure tags must remain balanced')
            self.assertTrue(parser.plot_depths)
            self.assertTrue(all(depth == 0 for depth in parser.plot_depths.values()),
                            'Plots must stay measurable during startup warm-up')
            parsed.append(parser)
        self.assertIn('align-detail-tiles', parsed[0].controls)
        self.assertIn('checked', parsed[0].controls['align-detail-points'])
        self.assertIn('sd-layer', parsed[1].controls)
        self.assertIn('checked', parsed[1].controls['sd-points'])
        self.assertIn('checked', parsed[1].controls['sd-grid'])


if __name__ == '__main__':
    unittest.main()
