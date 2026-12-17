import {calculateClassroom} from './public/classroom-layout.js';
// Browser-only synthetic data. Target truth lives in generators/evaluation,
// never in profileGrid's observation input. No RPi, Web Bluetooth or AWS calls.
export const SOURCE='browser-synthetic';
export const pointIds=Array.from({length:12},(_,i)=>`P${String(i+1).padStart(2,'0')}`);
const xy=[[.5,.6],[2.1,.6],[3.8,.6],[5.4,.6],[5.4,2.7],[3.8,2.7],[2.1,2.7],[.5,2.7],[.5,4.8],[2.1,4.8],[3.8,4.8],[5.4,4.8]];
export const classroomPoints=xy.map(([x,y],i)=>({id:pointIds[i],x_m:x,y_m:y,z_m:1}));
export const classroomDevices=[
 {id:'T01',label:'專題標籤',kind:'project',short:'T01'},
 {id:'BLE_6e12a4c873b0',label:'模擬手機',kind:'other_ble',short:'B01'},
 {id:'BLE_98c21f54d7a6',label:'模擬感測器',kind:'other_ble',short:'B02'},
 {id:'BLE_c37a09d158e2',label:'模擬耳機',kind:'other_ble',short:'B03'},
 {id:'T02',label:'專題標籤02',kind:'project',short:'T02'},
 {id:'BLE_demo04',label:'模擬手環',kind:'other_ble',short:'B04'},
 {id:'BLE_demo05',label:'模擬定位器',kind:'other_ble',short:'B05'},
 {id:'BLE_demo06',label:'模擬手機02',kind:'other_ble',short:'B06'},
 {id:'BLE_demo07',label:'模擬感測器02',kind:'other_ble',short:'B07'},
 {id:'BLE_demo08',label:'模擬手錶',kind:'other_ble',short:'B08'},
];
const CLASS_TRUTH=[[1.4,1.7,1],[4.4,1.3,1],[3.6,4.2,1],[1.1,4,1],[4.9,4.6,1],[.8,2.5,1],[2.6,3.2,1],[4.8,2.6,1],[2.9,.9,1],[2.2,4.8,1]];
// Only V4 survey geometry is reused. All radio data below is synthetic.
export const v4Layout={
 "kind": "classroom-box-v4",
 "view": "d02_to_d06",
 "coordinate_mode": "derived",
 "parameters": {
  "desk_height_m": 0.75,
  "box_height_m": 0.13,
  "box_depth_m": 0.24,
  "box_width_m": 0.27,
  "antenna_rise_m": 0.02,
  "antenna_inward_offset_m": 0,
  "antenna_lateral_offset_m": 0
 },
 "desks": [
  {
   "id": "D01",
   "x_min_m": 0,
   "y_min_m": 0,
   "x_max_m": 1.8,
   "y_max_m": 1
  },
  {
   "id": "D02",
   "x_min_m": 2.46,
   "y_min_m": 0,
   "x_max_m": 4.26,
   "y_max_m": 1
  },
  {
   "id": "D03",
   "x_min_m": -0.07,
   "y_min_m": 2.58,
   "x_max_m": 1.73,
   "y_max_m": 3.58
  },
  {
   "id": "D04",
   "x_min_m": 2.47,
   "y_min_m": 2.58,
   "x_max_m": 4.27,
   "y_max_m": 3.58
  },
  {
   "id": "D05",
   "x_min_m": -0.09,
   "y_min_m": 5.27,
   "x_max_m": 1.71,
   "y_max_m": 6.27
  },
  {
   "id": "D06",
   "x_min_m": 2.28,
   "y_min_m": 5.27,
   "x_max_m": 4.08,
   "y_max_m": 6.27
  }
 ],
 "orientation_overrides_deg": {},
 "provenance": "桌面與間距採現場量測。桌偏移由照片推估，天線高度與內縮採估值。搜尋窗為工程假設。"
};
const V4_WINDOW=[-2.5,-1,5.5,7.5];
const V4_DEVICES=[
 ...['A01','A02','A03'].map(id=>({id,label:id+' 固定信標',kind:'project',short:id})),
 ...classroomDevices.filter(d=>d.kind==='other_ble'),
];
// Three simulated beacons on D01, D04 and D05. The estimator never receives
// their coordinates, the desk IDs or any spatial prior based on the furniture.
const V4_TRUTH=[[.78,.45,.75],[3.40,3.05,.75],[.72,5.72,.75],
 [4.4,1.3,1],[3.6,4.2,1],[1.1,4,1],[.8,2.5,1],[2.6,3.2,1],[4.8,2.6,1],[2.9,.9,1],[2.2,4.8,1]];
export function random(seed){let s=seed>>>0;return()=>{s+=0x6d2b79f5;let t=s;t=Math.imul(t^t>>>15,t|1);t^=t+Math.imul(t^t>>>7,t|61);return((t^t>>>14)>>>0)/4294967296;};}
function normal(rng){return Math.sqrt(-2*Math.log(Math.max(1e-12,rng())))*Math.cos(2*Math.PI*rng());}
export function median(values){const a=[...values].sort((a,b)=>a-b);const m=Math.floor(a.length/2);return a.length%2?a[m]:(a[m-1]+a[m])/2;}
const finite=v=>typeof v==='number'&&Number.isFinite(v);
function requireNumber(v,name,lo,hi){if(!finite(v)||v<lo||v>hi)throw new Error(`${name}需介於${lo}與${hi}`);return v;}
export function geometry(views){
 if(views.length<6)throw new Error(`目前${views.length}個有效點，至少需要6點`);
 if(new Set(views.map(p=>`${p.x_m},${p.y_m}`)).size<6)throw new Error('至少需要6個不同位置');
 const mx=views.reduce((s,p)=>s+p.x_m,0)/views.length,my=views.reduce((s,p)=>s+p.y_m,0)/views.length;
 let xx=0,yy=0,xy=0;for(const p of views){xx+=(p.x_m-mx)**2;yy+=(p.y_m-my)**2;xy+=(p.x_m-mx)*(p.y_m-my);}
 const span=Math.hypot(xx-yy,2*xy),small=(xx+yy-span)/2,large=(xx+yy+span)/2;
 if(small<1e-12||Math.sqrt(large/small)>100)throw new Error('點位近乎共線，需從不同方向觀測');
 return Math.sqrt(large/small);
}
// Port of marker_demo.solve_grid / member profile-RSSI grid likelihood.
export function profileGrid(views,settings,height,{heatmap=false}={}){
 for(const v of views)for(const k of ['x_m','y_m','z_m','mean_rssi_dbm'])if(!finite(v[k]))throw new Error('觀測必須是有限數值');
 const condition=geometry(views);requireNumber(height,'高度',0,50);
 const {bounds_m:b,grid_m:step,n,sigma_db:sigma,region_mass:mass=.9}=settings;
 if(!Array.isArray(b)||b.length!==4||!b.every(finite)||b[2]<=b[0]||b[3]<=b[1])throw new Error('場域邊界不正確');
 requireNumber(step,'格點間距',.05,5);requireNumber(n,'路徑損耗n',.5,5);requireNumber(sigma,'模型誤差',.5,30);requireNumber(mass,'模型權重',.5,.99);
 const nx=Math.ceil((b[2]-b[0])/step-1e-9),ny=Math.ceil((b[3]-b[1])/step-1e-9);
 if(nx*ny>20000)throw new Error('格點超過20000個');
 const dx=(b[2]-b[0])/nx,dy=(b[3]-b[1])/ny,scores=[],p1s=[];
 let min=Infinity;
 for(let i=0;i<nx;i++)for(let j=0;j<ny;j++){
  const x=b[0]+(i+.5)*dx,y=b[1]+(j+.5)*dy;
  const intercepts=views.map(q=>q.mean_rssi_dbm+10*n*Math.log10(Math.max(.1,Math.hypot(x-q.x_m,y-q.y_m,height-q.z_m))));
  const p1=intercepts.reduce((a,v)=>a+v,0)/views.length,ss=intercepts.reduce((a,v)=>a+(v-p1)**2,0);
  scores.push(ss);p1s.push(p1);min=Math.min(min,ss);
 }
 const weights=scores.map(s=>Math.exp(-(s-min)/(2*sigma**2))),total=weights.reduce((a,v)=>a+v,0);
 let best=0,mx=0,my=0;
 for(let k=0;k<weights.length;k++){weights[k]/=total;if(weights[k]>weights[best])best=k;}
 // Best score directly avoids comparing normalized and not-yet-normalized cells.
 best=scores.indexOf(min);
 for(let k=0;k<weights.length;k++){mx+=weights[k]*(b[0]+(Math.floor(k/ny)+.5)*dx);my+=weights[k]*(b[1]+(k%ny+.5)*dy);}
 let variance=0;for(let k=0;k<weights.length;k++)variance+=weights[k]*((b[0]+(Math.floor(k/ny)+.5)*dx-mx)**2+(b[1]+(k%ny+.5)*dy-my)**2);
 const order=weights.map((w,k)=>({w,k})).sort((a,c)=>c.w-a.w);let sum=0,threshold=0;
 for(const cell of order){sum+=cell.w;threshold=cell.w;if(sum>=mass)break;}
 const indices=[];for(let k=0;k<weights.length;k++)if(weights[k]>=threshold*(1-1e-12))indices.push(k);
 return {status:'candidate',estimate:{x_m:b[0]+(Math.floor(best/ny)+.5)*dx,y_m:b[1]+(best%ny+.5)*dy,z_m:height},
  ...(heatmap?{heatmap:{encoding:'relative_weight_uint8',nx,ny,values:weights.map(w=>Math.round(255*w/weights[best]))}}:{}),
  weighted_mean:{x_m:mx,y_m:my},radial_rms_m:Math.sqrt(variance),best_fit_p1_dbm:p1s[best],geometry_condition:condition,points_used:views.length,
  region:{kind:'conditional_model_weight_region',nx,ny,indices,cell_width_m:dx,cell_height_m:dy,area_m2:indices.length*dx*dy,mass_actual:indices.reduce((a,k)=>a+weights[k],0),mass_requested:mass,touches_boundary:indices.some(k=>Math.floor(k/ny)===0||Math.floor(k/ny)===nx-1||k%ny===0||k%ny===ny-1)},
  source:'simulation',origin:SOURCE};
}
export function aggregate(visits,points,devices,minSeconds=4){
 const latest=new Map();for(const v of visits)if(v.status==='complete')latest.set(v.point_id,v);
 const out=Object.fromEntries(devices.map(d=>[d.id,[]]));
 for(const [pid,visit] of latest){const p=points.find(p=>p.id===pid);if(!p)continue;const bins=new Map();
  for(const r of visit.records){if(!r.eligible||!out[r.device_id])continue;const key=`${r.device_id}/${r.second}`;if(!bins.has(key))bins.set(key,[]);bins.get(key).push(r.rssi_dbm);}
  for(const d of devices){const values=[...bins.entries()].filter(([k])=>k.startsWith(d.id+'/')).map(([,v])=>median(v));if(values.length>=minSeconds)out[d.id].push({...p,point_id:pid,valid_seconds:values.length,mean_rssi_dbm:values.reduce((a,v)=>a+v,0)/values.length});}
 }
 return out;
}
export class ClassroomSimulation{
 constructor(options={}){
  const v4=options.preset==='v4';
  this.catalog=v4?V4_DEVICES:classroomDevices;
  this.layout=v4?structuredClone(v4Layout):null;
  this.settings={seed:2411,noise_db:2,blocked:false,include_other:true,duration_s:10,n:2,sigma_db:4.5,target_height_m:1,region_mass:.9,bounds_m:[0,0,6,5.5],grid_m:.1,...(v4?{duration_s:6,target_height_m:.75,bounds_m:[...V4_WINDOW]}:{}),...options};
  validateClassroomSettings(this.settings);
  this.points=this.layout?calculateClassroom(this.layout).points:structuredClone(classroomPoints);this.visits=[];this.current=null;this.clock=0;this.results=[];
  const base=random(this.settings.seed);this.rng_calls=0;this.rng=()=>{this.rng_calls++;return base();};this.session=1;
 }
 get devices(){return this.catalog.filter(d=>d.kind==='project'||this.settings.include_other);}
 get completed(){return [...new Set(this.visits.filter(v=>v.status==='complete').map(v=>v.point_id))];}
 start(pointId){if(this.current)throw new Error('請先完成目前採樣');if(!this.points.some(p=>p.id===pointId))throw new Error('未知貼紙');this.current={id:this.visits.length+1,point_id:pointId,status:'sampling',elapsed:0,records:[],started_s:this.clock};this.visits.push(this.current);}
 tick(){
  if(!this.current)return false;
  const v=this.current,q=this.points.find(p=>p.id===v.point_id),elapsed=v.elapsed;
  for(const d of this.devices){const i=this.catalog.indexOf(d),truth=(this.layout?V4_TRUTH:CLASS_TRUTH)[i],distance=Math.max(.1,Math.hypot(q.x_m-truth[0],q.y_m-truth[1],q.z_m-truth[2]));
   // Noisy advertisements, two fresh observations per second, no gap filling.
   for(let sample=0;sample<2;sample++){
    const loss=this.settings.blocked&&d.kind==='other_ble'&&q.x_m<2.5;
    if(loss&&this.rng()<.45)continue;
    const rssi=-59-(i%4)*2-20*Math.log10(distance)+normal(this.rng)*this.settings.noise_db-(loss?7:0);
    v.records.push({device_id:d.id,rssi_dbm:rssi,second:elapsed,simulation_time_s:this.clock+sample*.5,eligible:elapsed>=1&&elapsed<this.settings.duration_s,source:'simulation'});
   }
  }
  this.clock++;v.elapsed++;
  if(v.elapsed>=this.settings.duration_s){v.status='complete';this.current=null;this.solve();return true;}return false;
 }
 solve(){const data=aggregate(this.visits,this.points,this.devices);this.results=this.devices.map(d=>{
  const height=this.layout&&d.kind==='other_ble'?1:this.settings.target_height_m;
  const row={device_id:d.id,kind:d.kind,points_used:data[d.id].length,static_assumed:true,height_source:'assumed',assumed_height_m:height};
  try{return{...row,...profileGrid(data[d.id],this.settings,height,{heatmap:!!this.layout})};}catch(e){return{...row,status:'insufficient',reason:e.message,source:'simulation',origin:SOURCE};}
 });return this.results;}
 evaluationTruth(){return this.devices.map(d=>{const t=(this.layout?V4_TRUTH:CLASS_TRUTH)[this.catalog.indexOf(d)];return{id:d.id,x_m:t[0],y_m:t[1],z_m:t[2]};});}
 recording(){return {kind:'classroom-simulation-recording-v1',source:'simulation',origin:SOURCE,version:1,...(this.layout?{classroom_layout:structuredClone(this.layout),placements:calculateClassroom(this.layout).placements}:{}),settings:structuredClone(this.settings),points:structuredClone(this.points),visits:structuredClone(this.visits),estimates:structuredClone(this.results),truth_used_by_solver:false,assumptions:{all_devices_static:true,height_m:this.settings.target_height_m,...(this.layout?{other_ble_height_m:1}:{})},range_note:'90%模型權重候選區域，不是真實涵蓋率保證'};}
 save(){return{version:1,settings:structuredClone(this.settings),visits:structuredClone(this.visits),clock:this.clock,rng_calls:this.rng_calls,completed:this.completed};}
 static restore(value){
  if(value?.version!==1||!Array.isArray(value.visits)||value.visits.length>120)throw new Error('保存的模擬資料不符');
  const s=value.settings;validateClassroomSettings(s);
  const model=new ClassroomSimulation(s);let records=0;
  for(const v of value.visits){if(!pointIds.includes(v.point_id)||!['sampling','complete','interrupted'].includes(v.status)||!Array.isArray(v.records))throw new Error('採樣資料不符');
   for(const r of v.records){records++;if(records>50000||r.source!=='simulation'||!model.catalog.some(d=>d.id===r.device_id)||!finite(r.rssi_dbm)||Math.abs(r.rssi_dbm)>200||!Number.isInteger(r.second)||r.second<0||r.second>=s.duration_s||typeof r.eligible!=='boolean'||r.eligible!==(r.second>=1))throw new Error('觀測資料不符');}
  }
  const calls=requireNumber(value.rng_calls,'亂數狀態',0,1000000);if(!Number.isInteger(calls))throw new Error('亂數狀態不符');for(let i=0;i<calls;i++)model.rng();
  model.visits=structuredClone(value.visits).map(v=>({...v,status:v.status==='sampling'?'interrupted':v.status}));model.clock=requireNumber(value.clock,'模擬時間',0,100000);model.solve();return model;
 }
}
export function validateClassroomSettings(s){
 if(!s||typeof s!=='object')throw new Error('設定不符');
 requireNumber(s.seed,'種子',0,4294967295);if(!Number.isInteger(s.seed))throw new Error('種子須為整數');
 requireNumber(s.noise_db,'RSSI波動',0,8);if(![5,6,10].includes(s.duration_s))throw new Error('採樣時間為 5、6 或 10 秒');
 requireNumber(s.target_height_m,'假設高度',0,3);requireNumber(s.n,'路徑損耗',.5,5);requireNumber(s.sigma_db,'模型誤差',.5,30);
 if(typeof s.include_other!=='boolean'||typeof s.blocked!=='boolean')throw new Error('開關設定不符');
 if(s.preset!==undefined&&!['v4','original'].includes(s.preset))throw new Error('未知的教室版本');
 if(JSON.stringify(s.bounds_m)!==JSON.stringify(s.preset==='v4'?V4_WINDOW:[0,0,6,5.5])||s.grid_m!==.1||s.region_mass!==.9)throw new Error('展示場域或格點設定不符');
}
const FLIGHT_TRUTH=[[24,30,1],[72,60,1],[83,22,1],[12,12,1],[44,15,1],[64,30,1],[37,53,1],[90,67,1],[16,68,1],[55,69,1],[46,37,1],[78,44,1]];
export const flightDevices=FLIGHT_TRUTH.map((_,i)=>({id:`T${String(i+1).padStart(2,'0')}`,label:`搜救標籤${String(i+1).padStart(2,'0')}`,short:`T${String(i+1).padStart(2,'0')}`,kind:'project'}));
export function flightData(seed=2411){
 const rng=random(seed),points=[];let t=0;
 for(let row=0;row<5;row++)for(let col=0;col<10;col++){
  const x=row%2?95-col*10:5+col*10,y=8+row*16;
  points.push({id:`F${t}`,t_s:t*2,x_m:x,y_m:y,z_m:15,observations:FLIGHT_TRUTH.map((p,i)=>({device_id:flightDevices[i].id,rssi_dbm:-59-i*2-20*Math.log10(Math.hypot(x-p[0],y-p[1],15-p[2]))+normal(rng)*2}))});t++;
 }return{kind:'browser-flight-simulation-v1',source:'simulation',origin:SOURCE,points,settings:{bounds_m:[0,0,100,80],grid_m:1,n:2,sigma_db:4.5,region_mass:.9},devices:flightDevices};
}
export function flightEstimate(data,index){
 const points=data.points.slice(0,index+1);return data.devices.map(d=>{
  const views=points.map(p=>({...p,mean_rssi_dbm:p.observations.find(o=>o.device_id===d.id).rssi_dbm}));
  try{return{device_id:d.id,...profileGrid(views,data.settings,1)};}catch(e){return{device_id:d.id,status:'insufficient',points_used:views.length,reason:e.message};}
 });
}
export function flightTruth(){return FLIGHT_TRUTH.map((t,i)=>({id:flightDevices[i].id,x_m:t[0],y_m:t[1],z_m:t[2]}));}
