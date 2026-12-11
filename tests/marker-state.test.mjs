import test from 'node:test';
import assert from 'node:assert/strict';
import {parsePointsCSV,pointsCSV,pointIds,regionPath} from '../web/marker-state.js';
test('marker CSV round trip preserves blank coordinates, zero and exact IDs',()=>{
 const points=pointIds.map((id,i)=>({id,x_m:i===0?0:null,y_m:i/10,z_m:1}));
 assert.deepEqual(parsePointsCSV(pointsCSV(points)),points);
});
test('marker CSV rejects duplicated IDs, nonfinite values and arbitrary columns',()=>{
 const points=pointIds.map((id,i)=>({id,x_m:i,y_m:i,z_m:1}));
 assert.throws(()=>parsePointsCSV(pointsCSV(points).replace('P02','P01')));
 assert.throws(()=>parsePointsCSV(pointsCSV(points).replace('P01,0','P01,NaN')));
 assert.throws(()=>parsePointsCSV('device_id,x,y\nT01,1,2'));
});
test('region path preserves disconnected model cells instead of drawing a circle',()=>{
 const r={indices:[0,3],ny:2,cell_width_m:1,cell_height_m:1};
 const d=regionPath(r,[0,0,2,2],(x,y)=>[x,2-y]);
 assert.equal((d.match(/M/g)||[]).length,2);
 assert.ok(d.includes('M0.00,1.00')&&d.includes('M1.00,0.00'));
});
