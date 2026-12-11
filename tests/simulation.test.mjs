import test from 'node:test';
import assert from 'node:assert/strict';
import {profileGrid,ClassroomSimulation,classroomPoints,aggregate,geometry,flightData,flightEstimate,validateClassroomSettings} from '../web/simulation.js';
const settings={bounds_m:[0,0,6,6],grid_m:.1,n:2,sigma_db:2,region_mass:.9};
const views=Array.from({length:12},(_,i)=>{const x=(i%4)*2,y=Math.floor(i/4)*3,z=1;return{x_m:x,y_m:y,z_m:z,mean_rssi_dbm:-60-20*Math.log10(Math.hypot(x-1.3,y-2.2,z-.8))};});
const capture=(m,p)=>{m.start(p);while(m.current)m.tick();};
test('browser grid matches independently captured Python/member numerical baseline',()=>{
 const r=profileGrid(views,settings,.8);
 assert.ok(Math.abs(r.weighted_mean.x_m-1.300598517193654)<1e-10);
 assert.ok(Math.abs(r.weighted_mean.y_m-2.1836625369219673)<1e-10);
 assert.ok(Math.abs(r.radial_rms_m-.3586377692552727)<1e-10);
 assert.ok(r.region.mass_actual>=.9);assert.ok(r.region.area_m2>0);
 const shifted=profileGrid(views.map(v=>({...v,mean_rssi_dbm:v.mean_rssi_dbm+10})),settings,.8);
 assert.deepEqual(shifted.region.indices,r.region.indices);assert.deepEqual(shifted.estimate,r.estimate);
});
test('insufficient, repeated and collinear geometry is rejected, no invented unique location',()=>{
 assert.throws(()=>profileGrid(views.slice(0,5),settings,1),/至少/);
 assert.throws(()=>geometry(Array(6).fill(views[0])),/不同位置/);
 assert.throws(()=>geometry(Array.from({length:6},(_,i)=>({x_m:i,y_m:0}))),/共線/);
 assert.throws(()=>profileGrid([{...views[0],mean_rssi_dbm:NaN},...views.slice(1)],settings,1),/有限/);
});
test('twelve classroom samples produce non-XIAO estimates and regions without evaluation truth',()=>{
 const m=new ClassroomSimulation({noise_db:0,duration_s:5});m.evaluationTruth=()=>{throw new Error('Solver read evaluation truth');};
 for(const p of m.points)capture(m,p.id);
 assert.equal(m.completed.length,12);assert.equal(m.results.length,10);
 for(const r of m.results){assert.equal(r.status,'candidate');assert.equal(r.points_used,12);assert.ok(r.region.indices.length>0);assert.ok(r.region.mass_actual>=.9);}
 assert.equal(m.results.filter(r=>r.kind==='other_ble').length,8);
 const exported=m.recording();assert.equal(exported.source,'simulation');assert.equal(exported.origin,'browser-synthetic');assert.equal(exported.truth_used_by_solver,false);assert.ok(!('truth' in exported));
});
test('5-second point excludes warmup, requires four observed second bins, idle does not sample',()=>{
 const m=new ClassroomSimulation({noise_db:0,duration_s:5});assert.equal(m.tick(),false);capture(m,'P01');
 const data=aggregate(m.visits,m.points,m.devices);assert.equal(data.T01[0].valid_seconds,4);assert.equal(data.T01[0].point_id,'P01');
 assert.equal(m.visits[0].records.filter(r=>r.device_id==='T01'&&r.eligible).length,8);
 const v=structuredClone(m.visits);v[0].records=v[0].records.filter(r=>r.second<4);
 assert.equal(aggregate(v,m.points,m.devices).T01.length,0);
});
test('resampling uses latest completed visit, aborted/interrupted visits do not replace it',()=>{
 const m=new ClassroomSimulation({duration_s:5});capture(m,'P01');const first=m.visits[0];m.start('P01');m.tick();
 const resumed=ClassroomSimulation.restore(m.save());assert.equal(resumed.completed.length,1);assert.equal(resumed.visits[1].status,'interrupted');
 assert.deepEqual(aggregate(resumed.visits,resumed.points,resumed.devices),aggregate([first],m.points,m.devices));
 capture(resumed,'P01');assert.equal(aggregate(resumed.visits,resumed.points,resumed.devices).T01.length,1);
});
test('fixed seeds and saved RNG state make repeated and resumed experiments reproducible',()=>{
 const a=new ClassroomSimulation({duration_s:5}),b=new ClassroomSimulation({duration_s:5});capture(a,'P01');capture(b,'P01');assert.deepEqual(a.visits,b.visits);
 const resumed=ClassroomSimulation.restore(a.save());capture(a,'P02');capture(resumed,'P02');assert.deepEqual(a.visits,resumed.visits);
});
test('other-device switch changes capture roster and visibility without polluting project identity',()=>{
 const m=new ClassroomSimulation({duration_s:5,include_other:false});capture(m,'P01');assert.deepEqual(m.visits[0].records.map(r=>r.device_id).filter((v,i,a)=>a.indexOf(v)===i),['T01','T02']);
 m.settings.include_other=true;m.solve();assert.equal(m.results.length,10);assert.equal(m.results.find(r=>r.kind==='other_ble').points_used,0);
});
test('invalid persisted physical data, settings, and excessive grids are rejected',()=>{
 const m=new ClassroomSimulation({duration_s:5});capture(m,'P01');const saved=m.save();saved.visits[0].records[0].source='physical';assert.throws(()=>ClassroomSimulation.restore(saved),/觀測/);
 assert.throws(()=>validateClassroomSettings({...m.settings,target_height_m:-1}));assert.throws(()=>new ClassroomSimulation({noise_db:30}));
 assert.throws(()=>profileGrid(views,{...settings,bounds_m:[0,0,100,100]},1),/20000/);
});
test('flight model uses known airborne positions, rejects first straight leg, and solves after turn',()=>{
 const data=flightData();assert.equal(data.source,'simulation');assert.equal(data.origin,'browser-synthetic');assert.ok(data.points.every(p=>p.z_m===15));
 assert.ok(flightEstimate(data,9).every(r=>r.status==='insufficient'));
 assert.ok(flightEstimate(data,25).every(r=>r.status==='candidate'));
});
