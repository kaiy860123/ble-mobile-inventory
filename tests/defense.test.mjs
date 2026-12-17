import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {briefingSettings,stationProgress,initialProject} from '../web/briefing.js';
import {profileRegion} from '../web/flight-briefing.js';
import {validateReplay} from '../web/state.js';
import {importedFlightResults} from '../web/flight-geography.js';

test('the V4 phone and projector favor A03 without reviving an excluded target',()=>{
 assert.equal(initialProject(['A01','A03','T01'],{}),'A03');
 assert.equal(initialProject(['A01','A03','T01'],null),'T01');
 assert.equal(initialProject(['A01'],{}),'A01');
 assert.equal(initialProject([],{}),'');
});
const file=name=>JSON.parse(readFileSync(new URL('../web/public/replays/'+name+'.json',import.meta.url),'utf8'));
test('S01 rehearsal keeps surveyed coordinates and marks the latest weak visit for the chosen project only',()=>{
 const control={...file('classroom-recorded').settings,model_note:'單機',survey_confirmed:true};
 const brief=briefingSettings(control);
 assert.equal(control.duration_s,10);
 assert.equal(brief.duration_s,6);
 assert.deepEqual(brief.points,control.points);
 assert.throws(()=>briefingSettings({...control,model_note:'[coop:room:A:desks]'}));
 assert.throws(()=>briefingSettings({...control,survey_confirmed:false}));
 const visits=[{status:'complete',point_id:'P01',valid_seconds_by_device:{A03:8}},
   {status:'complete',point_id:'P01',valid_seconds_by_device:{A03:2,A02:5}},
   {status:'aborted',point_id:'P02',valid_seconds_by_device:{A03:5}}];
 const report=stationProgress({settings:brief,visits},'A03');
 assert.equal(report.valid.size,0);assert.equal(report.next,'P02');assert.deepEqual([...report.short],['P01']);
});
test('moving replay preserves the supplied ellipses, then withdraws them on loss',()=>{
 const replay=validateReplay(file('moving-chiayi'));
 let regions=0;
 for(let i=0;i<replay.frames.length;i++){
  const rows=importedFlightResults(replay,i);
  for(const r of rows)if(r.region){
    assert.equal(r.region_source,'estimator');
    assert.equal(r.tracking.phase,'predicted');regions++;
  }
 }
 assert.equal(regions,1160);
 assert.equal(importedFlightResults(replay,93)[0].region,null);
});
test('terrain grid matches each original candidate area and never paints a future or stale result',()=>{
 const replay=validateReplay(file('mountain-yushan'));
 const results=i=>profileRegion(replay,i,importedFlightResults(replay,i,{supplement:false}))[0];
 assert.equal(results(525).estimate,null);
 for(const moment of replay.terrain_regions){
   const r=results(moment.t);
   assert.equal(r.region.area_m2,r.region.indices.length*25);
   assert.equal(r.estimate.x_m,moment.x);
   assert.equal(r.estimate.y_m,moment.y);
 }
 assert.equal(results(2460).region.area_m2,22150);
 assert.equal(results(2632).region,undefined);
});
