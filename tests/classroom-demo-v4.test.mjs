import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {ClassroomSimulation,aggregate,profileGrid} from '../web/simulation.js';
const visit=(m,id)=>{m.start(id);while(m.current)m.tick();};
test('The 3-beacon rehearsal reuses measured V4 points, never the recorded signal or truth',()=>{
 const a=new ClassroomSimulation({preset:'v4',noise_db:0}),b=JSON.parse(readFileSync(new URL('../web/public/replays/classroom-recorded.json',import.meta.url)));
 assert.deepEqual(a.points,b.settings.points);
 assert.deepEqual(a.settings.bounds_m,b.settings.bounds_m);
 assert.equal(a.settings.target_height_m,.75);
 assert.equal(a.settings.duration_s,6);
 assert.deepEqual(a.devices.filter(d=>d.kind==='project').map(d=>d.id),['A01','A02','A03']);
 assert.equal(a.devices.filter(d=>d.kind==='other_ble').length,8);
 a.evaluationTruth=()=>{throw Error('No evaluation references in solver');};
 for(const [i,p] of a.points.entries()){
  visit(a,p.id);
  for(const r of a.results){
   assert.equal(r.points_used,i+1);
   if(i<5){assert.equal(r.status,'insufficient');assert.equal(r.heatmap,undefined);continue;}
   assert.equal(r.status,'candidate');
   assert.equal(r.heatmap.values.length,r.region.nx*r.region.ny);
   assert.equal(Math.max(...r.heatmap.values),255);
   assert.ok(r.region.indices.every(k=>r.heatmap.values[k]>=0));
   assert.equal(r.estimate.z_m,r.kind==='project'?.75:1);
  }
 }
 const results=a.recording();
 assert.equal(results.truth_used_by_solver,false);
 assert.deepEqual(results.placements.slice(0,2).map(p=>p.antenna_yaw_deg),[0,180]);
 const observations=aggregate(a.visits,a.points,a.devices);
 const recalculated=profileGrid(observations.A02,a.settings,.75);
 assert.deepEqual(recalculated.region,a.results[1].region);
 assert.equal(recalculated.heatmap,undefined);
 assert.equal(JSON.stringify(results).includes('V4_TRUTH'),false);
 const resumed=ClassroomSimulation.restore(a.save());
 assert.deepEqual(resumed.results,a.results);
});
test('V4 cannot adopt a legacy sample, stale signals or synthetic target identities across presets',()=>{
 const v4=new ClassroomSimulation({preset:'v4',duration_s:5,include_other:false});
 for(const p of v4.points.slice(0,6))visit(v4,p.id);
 const before=structuredClone(v4.results);
 v4.start('P02');v4.tick();
 const resumed=ClassroomSimulation.restore(v4.save());
 assert.deepEqual(resumed.results,before);
 assert.equal(resumed.visits.at(-1).status,'interrupted');
 assert.equal(resumed.devices.length,3);
 const bad=resumed.save();
 bad.visits[0].records[0].device_id='T01';
 assert.throws(()=>ClassroomSimulation.restore(bad),/觀測/);
 assert.throws(()=>new ClassroomSimulation({preset:'v4',bounds_m:[0,0,6,5.5]}),/場域/);
 assert.throws(()=>new ClassroomSimulation({preset:'unknown'}),/教室/);
});
