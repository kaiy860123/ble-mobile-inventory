import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {validateReplay} from '../web/state.js';
import {estimatorRegion} from '../web/tracking-contract.js';
import {importedFlightResults,regionRings,regionEdges} from '../web/flight-geography.js';
const replay=JSON.parse(readFileSync(new URL('../examples/moving-target/fixture/example-replay.json',import.meta.url)));
test('moving covariance is rendered without RSSI relocalization or static switch',()=>{
 validateReplay(replay);const a=importedFlightResults(replay,0,{supplement:false})[0],b=importedFlightResults(replay,1,{supplement:false})[0];
 assert.equal(a.region_source,'estimator');assert.equal(a.region.kind,'estimator_gaussian_xy');assert.ok(b.region.area_m2>a.region.area_m2);assert.ok(b.estimate.x_m>a.estimate.x_m);
 assert.equal(b.tracking.phase,'predicted');assert.equal(b.status,'insufficient');assert.equal(b.region.boundary_xy_m.length,97);
 assert.deepEqual(b.region.boundary_xy_m.at(-1),b.region.boundary_xy_m[0],'GeoJSON rings must close exactly');
 const changed=structuredClone(replay);changed.frames[1].devices[0].rssi_dbm=-127;changed.frames[1].scanner.position.x_m=1e5;
 assert.deepEqual(importedFlightResults(changed,1,{supplement:true})[0].region,b.region);
 assert.equal(importedFlightResults(replay,3,{supplement:true})[0].region,null);
 assert.equal(regionRings(b,replay.frames[1].site.bounds_m).length,1);assert.equal(regionEdges(b,replay.frames[1].site.bounds_m).length,96);
});
test('95 percent XY ellipse uses chi-square 2df, semiaxes and counterclockwise Local-X angle',()=>{
 const f=structuredClone(replay.frames[0]),d=f.devices[0];d.uncertainty.covariance_xy_m2=[[4,0],[0,1]];const r=estimatorRegion(d,f),chi=-2*Math.log(.05);
 assert.ok(Math.abs(r.semi_major_m-2*Math.sqrt(chi))<1e-12);assert.ok(Math.abs(r.semi_minor_m-Math.sqrt(chi))<1e-12);assert.equal(r.angle_deg,0);assert.ok(Math.abs(r.area_m2-2*Math.PI*chi)<1e-12);
 d.uncertainty.covariance_xy_m2=[[1,0],[0,4]];assert.equal(estimatorRegion(d,f).angle_deg,90);
});
test('bad native covariance, times and phases are rejected rather than falling back to static estimation',()=>{
 for(const mutate of [
  v=>v.frames[0].devices[0].uncertainty.covariance_xy_m2=[[1,2],[2,1]],
  v=>v.frames[0].devices[0].uncertainty.at+=1,
  v=>v.frames[0].devices[0].uncertainty.frame_id='NED',
  v=>v.frames[0].devices[0].uncertainty.probability=1,
  v=>v.frames[1].devices[0].quality='valid',
  v=>v.frames[1].devices[0].tracking.prediction_horizon_s=1,
  v=>v.frames[3].devices[0].uncertainty=v.frames[2].devices[0].uncertainty,
  v=>delete v.extensions]){
  const v=structuredClone(replay);mutate(v);assert.throws(()=>validateReplay(v));
 }
});
