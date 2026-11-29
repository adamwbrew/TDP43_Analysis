"""Fictional independent arithmetic, linkage safeguards and Python/browser parity."""
import copy
import json
from pathlib import Path
import shutil
import subprocess
import unittest

from comet_spatial.multimarker_measurements import MEASUREMENTS, calculate, region

ROOT=Path(__file__).resolve().parents[1]


def fixture():
    sections=[]
    for arm in ('HK1','PFKP'):
        for condition in ('Homecage','Running'):
            for animal in range(3):
                scale=2 if condition=='Running' else 1
                a=[.1*scale,.2*scale,.3*scale,.3*scale]
                # Last two canonical detections have indistinguishable keys.
                # Each panel retains its own two rows, but joint profiles cannot
                # assert which association belongs to which canonical object.
                markers={}
                for marker,flags in [('chat',[1,0]),('gfap',[1,1])]:
                    markers[marker]={'flag':flags+[None,None],'overlap_area':[a[0]/2,0,None,None],'overlap_percent':[50,0,None,None],
                      'unlinked':{'x':[125,125],'y':[50,50],'area':a[2:],'intensity':[3,3],'nearest_neighbor_distance':[0,0],'flag':[1,0],'overlap_area':[a[2]/2,0],'overlap_percent':[50,0]}}
                sections.append({'section_id':arm+condition+str(animal),'animal_id':condition+str(animal),'condition':condition,'pla_type':arm,
                    'x':[25,50,125,125],'y':[50]*4,'native_x':[1025,1050,1125,1125],'native_y':[550]*4,'area':a,'intensity':[1,2,3,3],'nearest_neighbor_distance':[25,25,0,0],'linked_eligible':[True,True,False,False],'markers':markers,
                    'transform':{'matrix':[[1,0,-1000],[0,-1,600],[0,0,1]]},
                    'partners':{m:{'indices':[0,1],'count':[4,2],'associated_count':[2,1],'area_sum':[2,4],'intensity_sum':[20,40],'bad_area':[0,0],'bad_intensity':[0,0],'bad_flag':[0,0]} for m in ('chat','gfap')}})
    return {'grid':{'x_edges':[0,100,200,300],'y_edges':[0,100]},'markers':[{'id':'chat','label':'ChAT'},{'id':'gfap','label':'GFAP'}],'sections':sections,'display_domain':{'HK1':[[True,True,False]],'PFKP':[[True,True,False]]}}


class MultiMarkerArithmeticTests(unittest.TestCase):
    def test_section_values_and_actual_markers(self):
        d=fixture()
        expected={'pla_count':2,'large_pla_count':2,'small_pla_count':0,'large_pla_fraction':1,'mean_pla_area':.15,'median_pla_area':.15,'p90_pla_area':.19,'total_pla_area':.3,'mean_pla_intensity':1.5,'marker_associated_pla_count':1,'marker_associated_pla_fraction':.5,'marker_associated_large_pla_count':1,'marker_associated_pla_mean_area':.1,'section_pla_share':50,'marker_associated_pla_area_fraction':1/3,'median_pla_intensity':1.5,'pla_area_iqr':.05,'pla_area_cv':1/3,'mean_pla_nearest_neighbor_distance':25,'overlap_total_area':.05,'overlap_area_fraction':100/6,'mean_overlap_percent':25,'median_overlap_percent':25,'mean_positive_overlap_percent':50,'median_positive_overlap_percent':50,'partner_count':4,'partner_associated_fraction':50,'partner_mean_area':.5,'partner_mean_intensity':5,'marker_associated_pla_percent':50}
        self.assertEqual(len(expected),len(MEASUREMENTS)-2)
        for metric,value in expected.items():
            with self.subTest(metric=metric):
                result=calculate(d,{'measurement':metric,'marker':'chat'})
                self.assertAlmostEqual(result['sections'][0]['values'][0],value)
        a=calculate(d,{'measurement':'marker_associated_pla_count','marker':'chat'})
        b=calculate(d,{'measurement':'marker_associated_pla_count','marker':'gfap'})
        self.assertEqual(a['sections'][0]['values'][:2],[1,1])
        self.assertEqual(b['sections'][0]['values'][:2],[2,1])
        self.assertIsNone(a['arms']['HK1']['comparison_value'][2])
        self.assertEqual(a['sections'][0]['values'][2],0)

    def test_unlinked_preserved_for_panel_and_excluded_jointly(self):
        d=fixture();combo={'markers':['chat','gfap'],'mode':'all'}
        a=calculate(d,{'measurement':'combination_count','combination':combo})['sections'][0]
        b=calculate(d,{'measurement':'combination_fraction','combination':combo})['sections'][0]
        self.assertEqual(a['values'],[1,None,0]);self.assertEqual(a['eligible_count'],[2,0,0]);self.assertEqual(a['unknown_count'],[0,2,0])
        self.assertEqual(b['values'],[.5,None,None])
        combo={'markers':['chat','gfap'],'mode':'explicit','positive':['gfap'],'negative':['chat']}
        self.assertEqual(calculate(d,{'measurement':'combination_count','combination':combo})['sections'][0]['values'][0],1)
        with self.assertRaisesRegex(ValueError,'constrain every'):
            calculate(d,{'measurement':'combination_count','combination':{'markers':['chat','gfap'],'mode':'explicit','positive':['chat'],'negative':[]}})

    def test_unknown_measurements_and_flags_never_negative_zero(self):
        d=fixture();d['sections'][0]['markers']['chat']['flag'][0]=None
        a=calculate(d,{'measurement':'marker_associated_pla_count'})
        self.assertIsNone(a['sections'][0]['values'][0]);self.assertEqual(a['arms']['HK1']['homecage_valid_section_n'][0],2)
        d=fixture();d['sections'][0]['area'][0]=None
        self.assertIsNone(calculate(d,{'measurement':'mean_pla_area'})['sections'][0]['values'][0])
        duplicate=fixture();duplicate['sections'][1]['section_id']=duplicate['sections'][0]['section_id']
        with self.assertRaisesRegex(ValueError,'Repeated section'):calculate(duplicate)

    def test_mean_of_sections_not_pooled_and_empty_means_not_zero(self):
        d=fixture();d['sections'][1]['x']=[225,250,225,225];d['sections'][1]['y']=[50]*4
        r=calculate(d,{'measurement':'mean_pla_area'})['arms']['HK1']
        self.assertAlmostEqual(r['homecage_mean'][0],.15);self.assertEqual(r['homecage_valid_section_n'][0],2)
        count=calculate(d,{'measurement':'pla_count'})['arms']['HK1']
        self.assertEqual(count['homecage_valid_section_n'][0],3);self.assertAlmostEqual(count['homecage_mean'][0],4/3)

    def test_roi_boundary_matches_clicked_map_bin(self):
        d=fixture()
        for s in d['sections']:s['x'][0]=100
        maps=calculate(d,{'measurement':'pla_count'})
        clicked=region(d,{'measurement':'pla_count','window':[0,100,0,100]})
        self.assertEqual(maps['sections'][0]['values'][0],clicked['sections'][0]['value'])
        self.assertEqual(clicked['sections'][0]['value'],1)

    def test_shifted_roi_keeps_any_overlapping_context_cell(self):
        d=fixture();d['display_domain']={arm:[[True,False,False]] for arm in ('HK1','PFKP')}
        result=calculate(d,{'measurement':'pla_count','window':[50,150,0,100]})
        self.assertEqual(result['arms']['HK1']['homecage_mean'],[3])
        outside=calculate(d,{'measurement':'pla_count','window':[100,200,0,100]})
        self.assertEqual(outside['arms']['HK1']['homecage_mean'],[None])

    def test_roi_exact_native_inverse_sensitivity_and_sparse_partner_limits(self):
        d=fixture();r=region(d,{'measurement':'pla_count','window':[0,100,0,100]})
        self.assertEqual(r['sections'][0]['value'],2)
        self.assertEqual(r['sections'][0]['native_window'],[1000,1100,500,600])
        self.assertEqual(len(r['arms']['HK1']['leave_one_out_cases']),6)
        self.assertEqual({(c['homecage_valid_section_n'],c['running_valid_section_n']) for c in r['arms']['HK1']['leave_one_out_cases']},{(2,3),(3,2)})
        r=region(d,{'measurement':'partner_count','window':[20,80,10,90],'width':10})
        self.assertEqual(r['window'],[0,100,0,100]);self.assertEqual(r['sections'][0]['value'],4);self.assertEqual(r['sections'][0]['pla_count'],2);self.assertEqual(len(r['warnings']),2)
        fine=calculate(d,{'width':.01})
        self.assertLessEqual((len(fine['grid']['x_edges'])-1)*(len(fine['grid']['y_edges'])-1),160000)
        self.assertTrue(fine['warnings'])

    @unittest.skipUnless(shutil.which('node'),'Node.js is required for browser arithmetic parity')
    def test_all_measurements_comparisons_and_roi_match_javascript(self):
        d=fixture();jobs=[]
        for metric in MEASUREMENTS:
            for comparison in ('absolute_difference','percent_change','log2_fold_change'):
                o={'measurement':metric['id'],'comparison':comparison,'marker':'chat'}
                if metric['id'].startswith('combination_'):o['combination']={'markers':['chat','gfap'],'mode':'all'}
                jobs.append({'options':o,'kind':'calculate'})
        jobs += [{'options':{'measurement':'combination_fraction','combination':{'markers':['chat','gfap'],'mode':'any'},'window':[20,160,0,100]},'kind':'region'}, {'options':{'measurement':'partner_associated_fraction','window':[20,160,10,90],'width':10},'kind':'region'}]
        source="const e=require('./scripts/comet_multimarker_engine.js');let s='';process.stdin.on('data',d=>s+=d);process.stdin.on('end',()=>{let x=JSON.parse(s);console.log(JSON.stringify(x.jobs.map(j=>e[j.kind](x.data,j.options))));});"
        out=json.loads(subprocess.run(['node','-e',source],cwd=ROOT,input=json.dumps({'data':d,'jobs':jobs}),text=True,capture_output=True,check=True).stdout)
        def match(a,b,path=''):
            if isinstance(a,dict):
                self.assertEqual(set(a),set(b),path)
                for k in a:match(a[k],b[k],path+'.'+k)
            elif isinstance(a,list):
                self.assertEqual(len(a),len(b),path)
                for i,(aa,bb) in enumerate(zip(a,b)):match(aa,bb,path+f'[{i}]')
            elif isinstance(a,(int,float)) and not isinstance(a,bool):self.assertAlmostEqual(a,b,places=9,msg=path)
            else:self.assertEqual(a,b,path)
        for job,browser in zip(jobs,out):
            with self.subTest(job=job):match((calculate if job['kind']=='calculate' else region)(d,job['options']),browser)

if __name__=='__main__':unittest.main()
