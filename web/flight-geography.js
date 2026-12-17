// Coordinate and presentation adapters only. Imported estimates are never replaced.
import {profileGrid} from './simulation.js';
import {estimatorRegion,MOVING_EXTENSION} from './tracking-contract.js';
const finite=v=>typeof v==='number'&&Number.isFinite(v);
/** Presentation only. The supplied Yushan transform is horizontal: its zero
 * is not sea level. The mission DTM origin is 3,806.23 m (TWVD2001).
 * Seed the camera above the ridge until MapLibre loads its own terrain.
 * Never apply this vertical offset to GNSS, BLE estimates or imported files.
 */
export function initialCameraPose(view) {
 const yushan=view?.sourceKey==='mountain' &&
  view.georeference?.transform_id==='yushan-horizontal-v1';
 return yushan ? {pitch:48,elevation:3806.23} : {pitch:55};
}

export const syntheticGeo={latitude_deg:23.450583,longitude_deg:120.285399,height_m:7,rotation_deg:0,source:'synthetic-display-origin'};
export function validGeo(g){return !!g&&finite(g.latitude_deg)&&Math.abs(g.latitude_deg)<89&&finite(g.longitude_deg)&&Math.abs(g.longitude_deg)<=180&&finite(g.rotation_deg??0)&&finite(g.height_m??0);}
export function localLngLat(p,g){
 if(!validGeo(g)||!finite(p?.x_m)||!finite(p?.y_m))return null;
 // WGS84 local tangent plane -> ECEF -> geodetic, same convention as coordinates.py.
 const rad=Math.PI/180,a=6378137,e2=(1/298.257223563)*(2-1/298.257223563),lat=g.latitude_deg*rad,lon=g.longitude_deg*rad,t=(g.rotation_deg??0)*rad;
 const e=Math.cos(t)*p.x_m-Math.sin(t)*p.y_m,n=Math.sin(t)*p.x_m+Math.cos(t)*p.y_m,u=finite(p.z_m)?p.z_m:0,h=g.height_m??0,N=a/Math.sqrt(1-e2*Math.sin(lat)**2);
 const x=(N+h)*Math.cos(lat)*Math.cos(lon)-Math.sin(lon)*e-Math.sin(lat)*Math.cos(lon)*n+Math.cos(lat)*Math.cos(lon)*u;
 const y=(N+h)*Math.cos(lat)*Math.sin(lon)+Math.cos(lon)*e-Math.sin(lat)*Math.sin(lon)*n+Math.cos(lat)*Math.sin(lon)*u;
 const z=(N*(1-e2)+h)*Math.sin(lat)+Math.cos(lat)*n+Math.sin(lat)*u;
 let phi=Math.atan2(z,Math.hypot(x,y)*(1-e2));for(let i=0;i<12;i++){const R=a/Math.sqrt(1-e2*Math.sin(phi)**2);phi=Math.atan2(z+e2*R*Math.sin(phi),Math.hypot(x,y));}
 return[Math.atan2(y,x)/rad,phi/rad];
}
export function positionLngLat(p,g){const w=p?.wgs84;return finite(w?.longitude_deg)&&Math.abs(w.longitude_deg)<=180&&finite(w?.latitude_deg)&&Math.abs(w.latitude_deg)<=90?[w.longitude_deg,w.latitude_deg]:localLngLat(p,g);}
export function preferredCoordinates(p){
 const w=p?.wgs84;
 if(finite(w?.latitude_deg)&&Math.abs(w.latitude_deg)<=90&&finite(w?.longitude_deg)&&Math.abs(w.longitude_deg)<=180)return{kind:'wgs84',latitude_deg:w.latitude_deg,longitude_deg:w.longitude_deg};
 if(finite(p?.x_m)&&finite(p?.y_m))return{kind:'local',x_m:p.x_m,y_m:p.y_m};
 return null;
}
export function geographicBounds(view){
 const g=view.georeference,points=[view.scanner,...view.results.map(r=>r.estimate),...view.trail].map(p=>positionLngLat(p,g)).filter(Boolean);
 if(validGeo(g)){const b=view.bounds;points.push(...[[b[0],b[1]],[b[0],b[3]],[b[2],b[1]],[b[2],b[3]]].map(([x_m,y_m])=>localLngLat({x_m,y_m},g)));}
 if(!points.length)return null;
 const xs=points.map(p=>p[0]),ys=points.map(p=>p[1]),minX=Math.min(...xs),maxX=Math.max(...xs),minY=Math.min(...ys),maxY=Math.max(...ys);
 return[[minX-(maxX===minX?.0001:0),minY-(maxY===minY?.0001:0)],[maxX+(maxX===minX?.0001:0),maxY+(maxY===minY?.0001:0)]];
}
export function regionRings(result,bounds){
 const r=result?.region;if(!r)return[];
 if(r.kind==='estimator_gaussian_xy')return[r.boundary_xy_m];
 const cells=new Set(r.indices),rings=[];
 for(let i=0;i<r.nx;i++){let j=0;while(j<r.ny){if(!cells.has(i*r.ny+j)){j++;continue;}const start=j;while(j<r.ny&&cells.has(i*r.ny+j))j++;
  const x=bounds[0]+i*r.cell_width_m,y=bounds[1]+start*r.cell_height_m,x1=x+r.cell_width_m,y1=bounds[1]+j*r.cell_height_m;
  rings.push([[x,y],[x1,y],[x1,y1],[x,y1],[x,y]]);
 }}return rings;
}
export function regionEdges(result,bounds){
 const r=result?.region;if(!r)return[];const cells=new Set(r.indices),edges=[];
 if(r.kind==='estimator_gaussian_xy')return r.boundary_xy_m.slice(1).map((p,i)=>[r.boundary_xy_m[i],p]);
 for(const k of cells){const i=Math.floor(k/r.ny),j=k%r.ny,x=bounds[0]+i*r.cell_width_m,y=bounds[1]+j*r.cell_height_m,xx=x+r.cell_width_m,yy=y+r.cell_height_m;
  if(i===0||!cells.has(k-r.ny))edges.push([[x,y],[x,yy]]);
  if(i===r.nx-1||!cells.has(k+r.ny))edges.push([[xx,y],[xx,yy]]);
  if(j===0||!cells.has(k-1))edges.push([[x,y],[xx,y]]);
  if(j===r.ny-1||!cells.has(k+1))edges.push([[x,yy],[xx,yy]]);
 }return edges;
}
export function importedFlightResults(replay,index,{supplement=true}={}){
 const f=replay.frames[index],prior=f.provenance?.versions?.link_prior;
 return f.devices.filter(d=>d.role==='target').map(d=>{
  const row={device_id:d.id,status:d.quality==='valid'?'candidate':'insufficient',estimate:d.position,quality:d.quality,visible:d.visible,rssi_dbm:d.rssi_dbm,position_age_s:finite(d.position_at)?Math.max(0,f.timestamp-d.position_at):null,reason:d.quality==='stale'?'最後位置已過期；訊號接收不代表位置更新':d.reason||'尚無原始定位結果',region_source:'not_provided'};
  if(d.tracking!=null||replay.extensions?.includes(MOVING_EXTENSION)){
   const region=estimatorRegion(d,f),phase=d.tracking?.phase;
   return{...row,tracking:d.tracking,last_measurement_age_s:d.tracking?f.timestamp-d.tracking.last_update_at:null,region,region_source:region?'estimator':'not_provided',reason:phase==='predicted'?'依運動模型短暫預測；沒有新的量測更新':phase==='lost'?'已失去追蹤；不再提供當下範圍':row.reason,range_note:region?`原定位器輸出的${(region.mass_actual*100).toFixed(0)}%高斯模型區域；${phase==='predicted'?'目前僅為運動預測。':''}${region.calibration==='model_only'?'模型近似，尚未驗證實際涵蓋率。':'組員宣告已作模擬涵蓋率驗證，需附獨立評估證據。'}`:'原定位器未提供可用範圍；不使用靜止補充模型替代'};
  }
  if(!supplement||!d.position||d.quality!=='valid'||!finite(prior?.n)||!finite(prior?.sigma))return row;
  const seen=new Set(),views=[];
  // A snapshot RSSI is not a packet stream: only fresh, distinct reception timestamps.
  for(let k=index;k>=0&&f.timestamp-replay.frames[k].timestamp<=60;k--){const q=replay.frames[k],o=q.devices.find(v=>v.id===d.id),p=q.scanner.position;
   if(!p||!o?.visible||!finite(o.rssi_dbm)||!finite(o.last_seen)||q.timestamp-o.last_seen<0||q.timestamp-o.last_seen>2.5||seen.has(o.last_seen))continue;
   seen.add(o.last_seen);views.push({...p,mean_rssi_dbm:o.rssi_dbm,z_m:p.z_m??0});if(views.length>=24)break;
  }
  try{const model=profileGrid(views,{bounds_m:f.site.bounds_m,grid_m:1,n:prior.n,sigma_db:prior.sigma,region_mass:.9},d.position.z_m??1.45);
   return{...row,region:model.region,points_used:model.points_used,range_estimate:model.estimate,range_radial_rms_m:model.radial_rms_m,region_source:'snapshot_rssi_static_model',range_note:'補充RSSI模型：近60秒／最多24筆新接收，靜止與高度假設；非原定位器誤差圈'};
  }catch(error){return{...row,range_note:`補充範圍暫不可解：${error.message}`};}
 });
}
