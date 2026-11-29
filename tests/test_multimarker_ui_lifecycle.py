"""Regress rapid atlas changes while Plotly is still drawing the previous view."""
import json
from html.parser import HTMLParser
from pathlib import Path
import shutil
import subprocess
import unittest


class MultimarkerRenderLifecycleTest(unittest.TestCase):
    def test_declutter_keeps_primary_controls_status_and_initial_plots_visible(self):
        # Closed disclosures may contain text and optional controls. Plots that
        # initialize on first load need measurable geometry outside them.
        class Outline(HTMLParser):
            def __init__(self):
                super().__init__()
                self.stack = []
                self.nodes = {}

            def handle_starttag(self, tag, attrs):
                values = dict(attrs)
                item = {"tag": tag, "id": values.get("id"), "attrs": values}
                if item["id"]:
                    self.nodes[item["id"]] = {"ancestors": list(self.stack), **item}
                if tag not in {"input", "br", "hr", "img", "meta", "link"}:
                    self.stack.append(item)

            def handle_endtag(self, tag):
                for index in range(len(self.stack) - 1, -1, -1):
                    if self.stack[index]["tag"] == tag:
                        del self.stack[index:]
                        break

        root = Path(__file__).resolve().parents[1]
        outline = Outline()
        outline.feed((root / "scripts/comet_multimarker_explorer.html").read_text())

        def disclosures(identifier):
            return [parent["id"] for parent in outline.nodes[identifier]["ancestors"]
                    if parent["tag"] == "details"]

        for identifier in ["mm-arm", "mm-measurement", "mm-comparison", "mm-marker-checks",
                           "mm-status", "mm-detail-notice", "mm-gallery-scale-note", "mm-gallery",
                           "mm-region-summary", "mm-region-table", "mm-distribution-plot"]:
            self.assertEqual(disclosures(identifier), [], identifier)
        for identifier in ["mm-cutoff", "mm-scale", "mm-limit", "mm-object-points",
                           "mm-object-boxes", "mm-update"]:
            self.assertEqual(disclosures(identifier), ["mm-advanced-options"], identifier)
        for identifier in ["mm-xmin", "mm-xmax", "mm-ymin", "mm-ymax", "mm-apply-window",
                           "mm-use-zoom", "mm-reset-window", "mm-select-mode"]:
            self.assertEqual(disclosures(identifier), ["mm-window-controls"], identifier)
        self.assertEqual(disclosures("mm-formula"), ["mm-method-details"])
        self.assertEqual(disclosures("mm-dataset-summary"), ["mm-data-details"])
        self.assertEqual(disclosures("mm-individual-gallery"), ["mm-individual-details"])
        self.assertEqual(disclosures("mm-combo-gallery"), ["mm-combination-details"])
        for identifier in ["mm-advanced-options", "mm-window-controls", "mm-method-details"]:
            self.assertNotIn("open", outline.nodes[identifier]["attrs"])

    @unittest.skipUnless(shutil.which('node'), 'Node is needed for browser-module logic')
    def test_latest_request_wins_and_removed_plot_is_never_bound(self):
        module = Path(__file__).resolve().parents[1] / 'scripts/comet_multimarker_ui.js'
        code = r'''
const assert=require('assert').strict;
const {createLatestTaskQueue,bindCurrentPlot}=require(MODULE_PATH);
const elements=new Map();global.document={getElementById:id=>elements.get(id)};
let release,startedResolve;const delayed=new Promise(r=>release=r),started=new Promise(r=>startedResolve=r);
const calls=[],queue=createLatestTaskQueue();
(async()=>{
 const stale=queue.enqueue(async current=>{
  calls.push('first-start');startedResolve();await delayed;
  // This plot was removed by a newer request before its asynchronous draw ended.
  assert.equal(bindCurrentPlot('map',{},current),false);
  throw Error('obsolete draw failed');
 });
 await started;
 const skipped=queue.enqueue(async()=>calls.push('intermediate-must-not-run'));
 const latest=queue.enqueue(async current=>{
  assert.equal(current(),true);calls.push('latest-start');
  let handlers=0;const newPlot={on:()=>handlers++};elements.set('map',newPlot);
  assert.equal(bindCurrentPlot('map',{},current),false); // Same ID, old element.
  assert.equal(bindCurrentPlot('map',newPlot,current),true);
  assert.equal(handlers,5);calls.push('latest-ready');return 'ready';
 });
 assert.deepEqual(calls,['first-start']); // No overlapping Plotly work.
 release();
 assert.deepEqual(await stale,{stale:true}); // No stale error on the new view.
 assert.deepEqual(await skipped,{stale:true});
 assert.equal(await latest,'ready');await queue.idle();
 assert.deepEqual(calls,['first-start','latest-start','latest-ready']);
 const unfinished={};elements.set('map',unfinished);
 assert.equal(bindCurrentPlot('map',unfinished,()=>true),false); // .on not initialized.
 await assert.rejects(queue.enqueue(async()=>{throw Error('current draw failed');}),/current draw failed/);
 assert.equal(await queue.enqueue(async()=> 'recovered'),'recovered');
})().catch(error=>{console.error(error);process.exitCode=1;});
'''.replace('MODULE_PATH', json.dumps(str(module)))
        completed = subprocess.run(['node', '-e', code], capture_output=True, text=True, timeout=15)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)


if __name__ == '__main__':
    unittest.main()
