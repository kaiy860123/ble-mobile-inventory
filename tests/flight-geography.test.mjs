import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {localLngLat,positionLngLat,validGeo,regionRings,regionEdges,importedFlightResults,preferredCoordinates,geographicBounds,initialCameraPose} from '../web/flight-geography.js';
import {flightData,flightEstimate} from '../web/simulation.js';
const team=JSON.parse(readFileSync(new URL('../web/public/replays/team-chiayi.json',import.meta.url)));
test('Yushan uses a terrain-height camera without changing observed locations or other flights',()=>{
 const run=JSON.parse(readFileSync(new URL('../web/public/replays/mountain-yushan.json',import.meta.url)));
 const georeference=Object.freeze(run.frames[0].site.georeference);
 const view={sourceKey:'mountain',georeference};
 const observation=Object.freeze({x_m:150,y_m:-110,z_m:0});
 const point=localLngLat(observation,georeference);
 assert.deepEqual(initialCameraPose(view),{pitch:48,elevation:3806.23});
 assert.equal(georeference.height_m,0);
 assert.deepEqual(localLngLat(observation,georeference),point);
 for(const sourceKey of ['team','moving','synthetic','imported']) {
  assert.deepEqual(initialCameraPose({sourceKey,georeference}),{pitch:55});
 }
 assert.deepEqual(initialCameraPose({sourceKey:'mountain',georeference:team.frames[0].site.georeference}),{pitch:55});
});
test('valid WGS84 wins over conflicting Local values, Local is the explicit fallback',()=>{
 const p={x_m:123,y_m:456,wgs84:{latitude_deg:0,longitude_deg:0}};
 assert.deepEqual(preferredCoordinates(p),{kind:'wgs84',latitude_deg:0,longitude_deg:0});assert.deepEqual(positionLngLat(p,team.frames[0].site.georeference),[0,0]);
 assert.deepEqual(preferredCoordinates({...p,wgs84:{latitude_deg:91,longitude_deg:0}}),{kind:'local',x_m:123,y_m:456});assert.equal(preferredCoordinates(null),null);
 const view={georeference:null,bounds:[0,0,1,1],scanner:null,trail:[],results:[{estimate:p}]};assert.ok(geographicBounds(view),'WGS84-only display does not need a fabricated origin');
 assert.equal(geographicBounds({...view,results:[{estimate:{x_m:1,y_m:2}}]}),null);
});
test('WGS84 ENU conversion honors origin, rotation and recorded positions',()=>{
 const g=team.frames[0].site.georeference;
 const origin=localLngLat({x_m:0,y_m:0},g);assert.ok(Math.abs(origin[0]-g.longitude_deg)<1e-10);assert.ok(Math.abs(origin[1]-g.latitude_deg)<1e-10);
 const scanner=team.frames[0].scanner.position,computed=localLngLat(scanner,g),recorded=positionLngLat(scanner,g);assert.ok(Math.abs(computed[0]-recorded[0])<1e-8);assert.ok(Math.abs(computed[1]-recorded[1])<1e-8);
 const east=localLngLat({x_m:10,y_m:0},g),north=localLngLat({x_m:10,y_m:0},{...g,rotation_deg:90});assert.ok(east[0]>origin[0]);assert.ok(north[1]>origin[1]);assert.ok(Math.abs(north[0]-origin[0])<1e-8);
 assert.equal(validGeo({...g,latitude_deg:NaN}),false);assert.equal(localLngLat({x_m:0,y_m:0},null),null);
});
test('member recording remains six targets and original estimates, supplementary regions are separate',()=>{
 assert.equal(team.frames.length,340);assert.equal(team.frames[0].devices.length,6);
 const before=JSON.stringify(team),i=team.frames.findIndex((_,i)=>importedFlightResults(team,i).some(r=>r.region));assert.ok(i>0,'Fresh non-collinear observations must produce a range');
 const rows=importedFlightResults(team,i);for(const r of rows){assert.deepEqual(r.estimate,team.frames[i].devices.find(d=>d.id===r.device_id).position);if(r.region){assert.equal(r.region_source,'snapshot_rssi_static_model');assert.ok(r.region.mass_actual>=.9);assert.ok(r.range_estimate);}}
 assert.ok(importedFlightResults(team,i,{supplement:false}).every(r=>!r.region));assert.equal(JSON.stringify(team),before);
 // No future samples enter a current estimate; stale results never acquire fresh regions.
 assert.deepEqual(importedFlightResults({...team,frames:team.frames.slice(0,i+1)},i),rows);
 assert.ok(importedFlightResults(team,339).every(r=>r.quality==='stale'&&!r.region));
});
test('repeated old RSSI snapshots or missing priors cannot fabricate a range',()=>{
 const frames=structuredClone(team.frames.slice(0,40));for(const f of frames)for(const d of f.devices){d.quality='valid';d.position={x_m:1,y_m:1,z_m:1};d.last_seen=frames[0].timestamp;d.visible=true;}
 assert.ok(importedFlightResults({frames},39).every(r=>!r.region));
 for(const f of frames)delete f.provenance.versions.link_prior;
 assert.ok(importedFlightResults({frames},39).every(r=>!r.region));
});
test('larger flight roster has twelve observable targets and lossless region geometry',()=>{
 const data=flightData(),rows=flightEstimate(data,25);assert.equal(data.devices.length,12);assert.equal(rows.filter(r=>r.region).length,12);
 const r=rows[0],rings=regionRings(r,data.settings.bounds_m),area=rings.reduce((sum,p)=>sum+(p[1][0]-p[0][0])*(p[2][1]-p[1][1]),0);assert.ok(Math.abs(area-r.region.area_m2)<1e-8);
 const adjacent={region:{nx:2,ny:1,indices:[0,1],cell_width_m:1,cell_height_m:1}};assert.equal(regionEdges(adjacent,[0,0,2,1]).length,6,'shared internal edge is removed');
});
