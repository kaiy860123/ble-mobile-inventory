import './showcase.css';
import {fileEdition,saveLocation,readReplay,reliefUrl,quadcopterUrl} from './course-data.js';
import './showcase-briefing.css';
import {localCamera} from './flight-controls.js';
import {drawClassroom,classroomProject,calculateClassroom} from './public/classroom-layout.js';
import {profileRegion,guideStops,focusReadout,sources} from './flight-briefing.js';
import {ClassroomSimulation,aggregate,flightData,flightEstimate,flightTruth,validateClassroomSettings} from './simulation.js';
import {regionPath} from './marker-state.js';
import {validateReplay} from './state.js';
import {importedFlightResults,syntheticGeo,positionLngLat,regionEdges,preferredCoordinates,geographicBounds} from './flight-geography.js';
import {MOVING_EXTENSION} from './tracking-contract.js';
const $=id=>document.getElementById(id),NS='http://www.w3.org/2000/svg';
const node=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=String(text);if(cls)n.className=cls;return n;};
const svg=(tag,attrs,text)=>{const n=document.createElementNS(NS,tag);for(const[k,v]of Object.entries(attrs))n.setAttribute(k,String(v));if(text!==undefined)n.textContent=String(text);return n;};
const fmt=(v,d=2)=>Number.isFinite(v)?v.toFixed(d):'—';
const locationStatus=r=>r?.tracking?.phase==='predicted'?'運動預測（無新量測）':r?.tracking?.phase==='lost'?'失去追蹤':r?.status==='candidate'?'有效估計':'最後位置／過期';
let mode='gazebo',flight=flightData(),flightIndex=0,flightTimer=null,imported=null,flightSelected='T01',flightCache=new Map();
const offlineDemo=fileEdition||new URL(location.href).searchParams.get('offline')==='1';
let basemap=null,basemapLoading=false,mapMode=offlineDemo?'local':'3d',lastFlightView=null,importRangeCache=new Map();
let flatmap=null,flatmapLoading=false,flightSource='loading',flightLoading=true,sourceRequest=0;
const publicSearch=new URL(location.href).searchParams;
let classroom,selectedPoint,selectedDevice,classTimer=null,autoRun=false,storageWarned=false,noticeTimer=null,storageKey;
let lastPlan='';
function loadClassroom(preset){
 storageKey=preset==='v4'?'sar-classroom-v4-three-beacons':'sar-classroom-simulation-v1';
 classroom=new ClassroomSimulation({preset});
 try{
  const raw=localStorage.getItem(storageKey);
  if(raw){
   const saved=ClassroomSimulation.restore(JSON.parse(raw));
   if((saved.settings.preset??'original')!==preset)throw new Error('教室配置不同');
   classroom=saved;
  }
 }catch{notice('先前模擬紀錄無法讀取，已開啟新一輪。');}
 selectedPoint=classroom.points.find(p=>!classroom.completed.includes(p.id))?.id??'P12';
 selectedDevice=classroom.layout?'A01':'BLE_6e12a4c873b0';
 $('class-preset').value=preset;$('class-truth').checked=false;$('class-heat').checked=true;
 lastPlan='';
}
$('class-preset').onchange=ev=>{
 pauseClass();loadClassroom(ev.target.value);
 const url=new URL(location.href);
 if(classroom.layout)url.searchParams.delete('classroom');else url.searchParams.set('classroom','original');
 saveLocation(url);renderClass();
};
const library=new Map();
const camera=localCamera($('flight-map'));
$('flight-recenter').onclick=()=>{
 if(!$('flight-map').hasAttribute('hidden'))camera.reset();
 else (mapMode==='3d'?basemap:flatmap)?.recenter();
};
let briefing=fileEdition||publicSearch.get('briefing')==='1';
function setBriefing(on){
 briefing=on;document.body.classList.toggle('briefing',on);
 $('briefing-toggle').textContent=on?'還原版面':'放大展示';
 $('briefing-toggle').title=on?'顯示完整說明和控制項，保留播放進度':'放大地圖與關鍵讀數，收起次要說明，保留播放進度';
 $('briefing-toggle').setAttribute('aria-pressed',String(on));
 const url=new URL(location.href);if(on)url.searchParams.set('briefing','1');else url.searchParams.delete('briefing');
 saveLocation(url);
}
setBriefing(briefing);
$('briefing-toggle').onclick=()=>{
 setBriefing(!briefing);
 if(mode==='gazebo')renderFlight();else renderClass();
};
function jumpEvent(sec){
 if(flightLoading||!imported)return;
 const i=imported.frames.findIndex(f=>f.simulation_time_s>=sec);
 if(i<0)return;flightSelected='T01';flightIndex=i;pauseFlight();renderFlight();
}
function notice(message,error=false){clearTimeout(noticeTimer);$('app-notice').hidden=false;$('app-notice').textContent=message;$('app-notice').classList.toggle('error',error);if(!error)noticeTimer=setTimeout(()=>$('app-notice').hidden=true,6000);}
function persist(){try{localStorage.setItem(storageKey,JSON.stringify(classroom.save()));}catch{if(!storageWarned){storageWarned=true;notice('瀏覽器儲存空間無法使用，本輪仍可操作與匯出。');}}}
loadClassroom(publicSearch.get('classroom')==='original'?'original':'v4');
function pauseFlight(){clearTimeout(flightTimer);flightTimer=null;$('flight-play').textContent=flightIndex>=flightLength()-1?'重新播放':flightIndex?'繼續飛行示範':'開始飛行示範';}
function pauseClass(){clearInterval(classTimer);classTimer=null;autoRun=false;persist();}
function showMode(value,focus=false){
 if(!['gazebo','classroom'].includes(value))return;
 pauseFlight();pauseClass();mode=value;
 for(const name of ['gazebo','classroom']){const active=name===value;$('tab-'+name).setAttribute('aria-selected',String(active));$('tab-'+name).tabIndex=active?0:-1;$('pane-'+name).hidden=!active;}
 const url=new URL(location.href);url.searchParams.set('view',value);saveLocation(url);
 if(focus)$('tab-'+value).focus();value==='gazebo'?renderFlight():renderClass();
}
for(const name of ['gazebo','classroom']){$('tab-'+name).onclick=()=>showMode(name);$('tab-'+name).onkeydown=e=>{if(['ArrowUp','ArrowDown','ArrowLeft','ArrowRight','Home','End'].includes(e.key)){e.preventDefault();showMode(e.key==='Home'?'gazebo':e.key==='End'?'classroom':name==='gazebo'?'classroom':'gazebo',true);}};}
function baseMap(id,bounds,{terrain=false,desks=false}={}){
 const root=$(id);root.replaceChildren();const width=root.getBoundingClientRect().width,[x0,y0,x1,y1]=bounds,ui=800/Math.max(width,300),height=width<500?720:560;
 root.setAttribute('viewBox',`0 0 800 ${height}`);
 const scale=Math.min((800-56*ui)/(x1-x0),(height-56*ui)/(y1-y0)),left=(800-(x1-x0)*scale)/2,top=(height-(y1-y0)*scale)/2;
 const pos=(x,y)=>[left+(x-x0)*scale,top+(y1-y)*scale];
 root.append(svg('rect',{x:left,y:top,width:(x1-x0)*scale,height:(y1-y0)*scale,fill:'#f7f8f3',stroke:'#d8ded3'}));
 if(terrain){
  // Illustrative contours, not a real terrain or GNSS map.
  for(let k=0;k<8;k++){let d='';for(let i=0;i<=70;i++){const x=x0+(x1-x0)*i/70,y=y0+(y1-y0)*(.12+k*.105)+Math.sin(i*.085+k*.2)*(y1-y0)*.045;if(y<y0||y>y1)continue;const[a,b]=pos(x,y);d+=`${d?'L':'M'}${a},${b}`;}root.append(svg('path',{d,fill:'none',stroke:'#e1e6da','stroke-width':1.2}));}
 }
 if(id==='flight-map'&&flightSource==='mountain'){
   const [x,y]=pos(-350,350);
   root.append(svg('image',{x,y,width:700*scale,height:700*scale,href:reliefUrl(),opacity:.76}));
 }
 const step=desks?2:Math.max(20,Math.ceil((x1-x0)/120)*20);
 for(let x=Math.ceil(x0/step)*step;x<=x1;x+=step){const[a,b]=pos(x,y0);root.append(svg('line',{x1:a,y1:top,x2:a,y2:b,stroke:'#e5e8e0','stroke-width':1}),svg('text',{x:a,y:b+22*ui,'text-anchor':'middle','font-size':12*ui,fill:'#697268'},x));}
 for(let y=Math.ceil(y0/step)*step;y<=y1;y+=step){const[a,b]=pos(x0,y);root.append(svg('text',{x:a-10*ui,y:b+4*ui,'text-anchor':'end','font-size':12*ui,fill:'#697268'},y));}
 if(desks){for(const [cx,cy]of [[1.3,.6],[4.6,.6],[1.3,2.7],[4.6,2.7],[1.3,4.8],[4.6,4.8]]){const[a,b]=pos(cx-.95,cy+.35);root.append(svg('rect',{x:a,y:b,width:1.9*scale,height:.7*scale,rx:4,fill:'#ebede4',stroke:'#d9ddce'}));}}
 return{root,pos,ui};
}
function drawRegion(map,result,bounds,selected=true){if(!result?.region)return;const d=result.region.kind==='estimator_gaussian_xy'?result.region.boundary_xy_m.map(([x,y],i)=>`${i?'L':'M'}${map.pos(x,y).join(',')}`).join('')+'Z':regionPath(result.region,bounds,map.pos);map.root.append(svg('path',{d,fill:selected?'#c8864f':'#216fa3','fill-opacity':selected?.24:.035,stroke:'none','data-model-region':result.device_id??'candidate','data-region-source':result.region_source??'synthetic'}));const boundary=regionEdges(result,bounds).map(edge=>edge.map(([x,y],i)=>`${i?'L':'M'}${map.pos(x,y).join(',')}`).join('')).join('');map.root.append(svg('path',{d:boundary,fill:'none',stroke:selected?'#a9411d':'#216fa3','stroke-opacity':selected?.85:.24,'stroke-width':selected?1.5:.7}));}
function drawTarget(map,id,short,result,selected,onClick){
 if(!result?.estimate)return;
 const[x,y]=map.pos(result.estimate.x_m,result.estimate.y_m),r=(selected?10:8)*map.ui;
 const g=svg('g',{tabindex:0,role:'button','aria-label':`選擇${short}`,style:'cursor:pointer','data-target-id':id});
 g.append(svg('circle',{cx:x,cy:y,r:r+3*map.ui,fill:'#fff','fill-opacity':.95,stroke:selected?'#a9411d':'#164f76','stroke-width':1.5*map.ui}),svg('circle',{cx:x,cy:y,r,fill:result.status!=='candidate'?'#7c858a':selected?'#a9411d':'#176c9f',stroke:'#fff','stroke-width':2*map.ui}),svg('text',{x:x+15*map.ui,y:y+4*map.ui,'font-size':13*map.ui,'font-weight':600,fill:'#16394e',stroke:'#fff','stroke-width':4*map.ui,'paint-order':'stroke'},short));
 g.onclick=onClick;g.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();onClick();}};map.root.append(g);
}
function drawTruth(map,truth){for(const p of truth){const[x,y]=map.pos(p.x_m,p.y_m),a=4*map.ui;map.root.append(svg('path',{d:`M${x-a},${y-a}l${2*a},${2*a}M${x+a},${y-a}l${-2*a},${2*a}`,stroke:'#30392e','stroke-width':1.5*map.ui,'data-evaluation-truth':p.id}));}}
function targetList(container,devices,results,selected,click){
 const root=$(container);root.replaceChildren();
 for(const d of devices){const r=results.find(r=>r.device_id===d.id),b=node('button');b.dataset.device=d.id;b.setAttribute('aria-pressed',String(d.id===selected));const text=node('span');text.append(node('strong',d.label),node('small',d.kind==='other_ble'?`${d.short} · 非XIAO模擬設備`:d.short===d.label?'':d.short));
  const preferred=preferredCoordinates(r?.estimate),coords=node('span',preferred?.kind==='wgs84'?`緯 ${fmt(preferred.latitude_deg,7)}\n經 ${fmt(preferred.longitude_deg,7)}`:preferred?`Local X ${fmt(preferred.x_m)} · Y ${fmt(preferred.y_m)} m`:r?.quality==='unseen'?'尚未偵測':r?'定位資料累積中':'尚未採樣','target-coordinates');coords.dataset.coordinateKind=preferred?.kind??'unavailable';text.append(coords,node('small',r?.estimate?`${locationStatus(r)} · ${r.region?`${r.region_source==='snapshot_rssi_static_model'?'補充模型 ':r.region_source==='estimator'?'原定位器 ':r.region_source==='terrain_grid'?'地形格點 ':''}${fmt(r.region.area_m2,1)} m²範圍`:'原資料未提供範圍'}`:`${r?.points_used??0}個觀測點`));
  if(Number.isFinite(r?.rssi_dbm))text.append(node('small',`${r.visible===false?'暫未接收 · 最後RSSI':'接收中 · RSSI'} ${fmt(r.rssi_dbm,0)} dBm`));
  b.append(text);b.onclick=()=>click(d.id);root.append(b);}
}
function detail(container,device,result){
 const box=$(container);box.replaceChildren();box.append(node('h3',device?.label??'選取目標'));
 if(!result?.estimate){box.append(node('p',result?.reason??'開始累積觀測後，這裡會顯示位置與候選範圍。'));return;}
 const preferred=preferredCoordinates(result.estimate),hasGeo=preferred?.kind==='wgs84';
 const entries=[['狀態',result.tracking?locationStatus(result):result.status==='candidate'?'有效估計':'最後紀錄／資料不足'],[hasGeo?'估計位置（WGS84）':'估計位置（Local X／Y）',hasGeo?`緯 ${fmt(preferred.latitude_deg,7)}\n經 ${fmt(preferred.longitude_deg,7)}`:`${fmt(result.estimate.x_m)}／${fmt(result.estimate.y_m)} m`],...(hasGeo?[['Local X／Y',`${fmt(result.estimate.x_m)}／${fmt(result.estimate.y_m)} m`]]:[]),['高度 Z',`${fmt(result.estimate.z_m)} m（Local）`],['位置更新距今',Number.isFinite(result.position_age_s)?`${fmt(result.position_age_s,1)}秒`:'本次模擬'],['有效觀測位置',result.points_used===undefined?'匯入檔未提供':`${result.points_used}點`],['候選面積',result.region?`${fmt(result.region.area_m2)} m²`:'原資料未提供'],['區域模型權重',result.region?`${fmt(result.region.mass_actual*100,1)}%`:'未提供']];
 if(result.region_source==='estimator')entries.push(['範圍來源','原定位器協方差'],['半長軸／半短軸',`${fmt(result.region.semi_major_m)}／${fmt(result.region.semi_minor_m)} m`],['Local X逆時針角',`${fmt(result.region.angle_deg,1)}°`]);
 if(result.tracking)entries.push(['速度 X／Y',`${result.tracking.velocity_mps.map(v=>fmt(v)).join('／')} m/s`],['最近量測更新距今',`${fmt(result.last_measurement_age_s,1)}秒`]);
 if(result.range_estimate)entries.push(['補充模型MAP X／Y',`${fmt(result.range_estimate.x_m)}／${fmt(result.range_estimate.y_m)} m`]);
 const list=node('dl');for(const[key,value]of entries){const row=node('div');row.append(node('dt',key),node('dd',value));list.append(row);}box.append(list,node('p',result.range_note??(result.region?`給定模型的候選範圍，非真實涵蓋率保證。${result.region.touches_boundary?'區域觸及場域邊界，可能受到搜尋範圍限制。':''}`:result.status!=='candidate'?result.reason||'保留最後位置，當下資料不足。':'匯入結果維持原估計，不補造不確定區域。')));
}
function flightLength(){return imported?imported.frames.length:flight.points.length;}
function flightView(){
 if(imported){const f=imported.frames[flightIndex],devices=f.devices.filter(d=>d.role==='target').map(d=>({id:d.id,short:d.id,label:d.id,kind:'project'}));
  const key=`${flightIndex}/${$('flight-supplement').checked}`;if(!importRangeCache.has(key)){if(importRangeCache.size>=96)importRangeCache.delete(importRangeCache.keys().next().value);const rows=importedFlightResults(imported,flightIndex,{supplement:$('flight-supplement').checked});importRangeCache.set(key,flightSource==='mountain'?profileRegion(imported,flightIndex,rows):rows);}const results=importRangeCache.get(key);
  return{devices,results,sourceKey:flightSource,bounds:f.site.bounds_m,georeference:f.site.georeference,scanner:f.scanner.position,trail:imported.frames.slice(Math.max(0,flightIndex-600),flightIndex+1).map(v=>v.scanner.position).filter(Boolean),time:f.simulation_time_s??f.timestamp-imported.frames[0].timestamp,positionKind:f.provenance?.position_kind??'檔案航位',origin:f.provenance?.origin};
 }
 if(!flightCache.has(flightIndex))flightCache.set(flightIndex,flightEstimate(flight,flightIndex));
 const results=flightCache.get(flightIndex).map(r=>{const geo=r.estimate&&positionLngLat(r.estimate,syntheticGeo);return{...r,visible:true,rssi_dbm:flight.points[flightIndex].observations.find(o=>o.device_id===r.device_id)?.rssi_dbm,estimate:geo?{...r.estimate,wgs84:{longitude_deg:geo[0],latitude_deg:geo[1]}}:null};});
 return{devices:flight.devices,results,sourceKey:'synthetic',bounds:flight.settings.bounds_m,georeference:syntheticGeo,scanner:flight.points[flightIndex],trail:flight.points.slice(0,flightIndex+1),time:flight.points[flightIndex].t_s,positionKind:'模擬已知航位',origin:'synthetic'};
}
async function renderBasemap(v){
 lastFlightView=v;const available=!!geographicBounds(v),geographic=available&&mapMode!=='local';$('flight-map-3d').hidden=!geographic||mapMode!=='3d';$('flight-map-2d').hidden=!geographic||mapMode!=='2d';$('flight-map').toggleAttribute('hidden',geographic);
 $('flight-map-mode').value=mapMode;$('flight-map-status').textContent=flightSource==='mountain'&&!geographic?'玉山後四峰 · 內政部 20 m DTM 地形陰影 · 北向上':offlineDemo?'離線展示 · Local公尺網格（不載入外部圖資）':!available?'沒有WGS84座標或有效地理原點，使用Local網格圖':mapMode==='local'?'Local公尺網格圖；可切2D或3D真實底圖':mapMode==='2d'?'2D 航照 · 拖曳平移，滾輪縮放':'3D 地形 · 拖曳平移，右鍵旋轉 · 航線為水平投影';
 if(!geographic){$('flight-map-status').textContent+=' · 拖曳平移，滾輪縮放';return;}
 if(mapMode==='2d'){
  if(!flatmap&&!flatmapLoading){flatmapLoading=true;try{const {FlightFlatmap}=await import('./flight-flatmap.js');flatmap=new FlightFlatmap($('flight-map-2d'),text=>{if(mapMode==='2d')$('flight-map-status').textContent=text;},id=>{flightSelected=id;renderFlight();});}catch{mapMode='local';notice('2D底圖無法啟用，已保留Local網格與座標。');}finally{flatmapLoading=false;}}
  if(flatmap&&mapMode==='2d'){flatmap.resize();flatmap.update(lastFlightView,flightSelected);}else if(mapMode==='local')renderBasemap(lastFlightView);return;
 }
 if(!basemap&&!basemapLoading){basemapLoading=true;try{const {FlightBasemap}=await import('./flight-basemap.js');basemap=new FlightBasemap($('flight-map-3d'),text=>{if(mapMode==='3d')$('flight-map-status').textContent=text;},id=>{flightSelected=id;renderFlight();});}catch{mapMode='2d';notice('此瀏覽器無法啟用3D地圖，已改用2D真實底圖。');}finally{basemapLoading=false;}}
 if(basemap&&mapMode==='3d'){basemap.resize();basemap.update(lastFlightView,flightSelected);}else if(mapMode==='2d')renderBasemap(lastFlightView);
}
const flightJumps=[...document.querySelectorAll('[data-flight-jump]')];
function renderFlightGuide(message, frameCount=0){
 const summary=$('flight-evidence');
 if(summary.textContent!==message)summary.textContent=message;
 for(const button of flightJumps){
  const index={start:0,middle:Math.floor((frameCount-1)/2),end:frameCount-1}[button.dataset.flightJump];
  button.disabled=frameCount<2||(button.dataset.flightJump==='middle'&&frameCount<3);
  if(frameCount&&flightIndex===index)button.setAttribute('aria-current','true');
  else button.removeAttribute('aria-current');
 }
}
for(const button of flightJumps)button.onclick=()=>{
 if(flightLoading||flightSource==='error'||button.disabled)return;
 const last=flightLength()-1;
 flightIndex={start:0,middle:Math.floor(last/2),end:last}[button.dataset.flightJump];
 pauseFlight();
 renderFlight();
};
function renderFlight(){
 $('flight-map-mode').querySelector('option[value="local"]').textContent=flightSource==='mountain'?'玉山地形陰影':'Local 公尺網格';
 for(const id of ['flight-play','flight-step','flight-reset','flight-slider'])$(id).disabled=flightLoading||flightSource==='error';
 if(flightLoading||flightSource==='error'){$('mission-stops').hidden=true;$('mission-stops').dataset.key='';$('pane-gazebo').classList.add('waiting');$('flight-source').textContent=flightSource==='error'?'組員回放載入失敗；請重試或切換合成示範':'正在載入組員回放資料…';renderFlightGuide(flightSource==='error'?'目前沒有可播放的資料，不會自動改用合成情境。':'等待回放載入。');return;}
 $('pane-gazebo').classList.remove('waiting');
 const v=flightView();if(!v.devices.some(d=>d.id===flightSelected))flightSelected=v.devices[0]?.id;
 const native=!!imported?.extensions?.includes(MOVING_EXTENSION);$('flight-supplement').disabled=native;
 const evidence=!imported?'瀏覽器合成，只驗證操作與定位示意。':
   v.origin==='gazebo'?'Gazebo 回放（來源由檔案宣告），不是實地搜救。':'合成接線回放，只驗證資料格式與介面。';
 const regionEvidence=native?'範圍來自檔案提供的協方差，未驗證實地涵蓋率。':
   imported&&$('flight-supplement').checked?'候選範圍是靜止假設的補充模型，不是原定位器輸出。':
   imported?'未提供原生範圍；不補畫。':'';
 renderFlightGuide([evidence,regionEvidence].filter(Boolean).join(' '),flightLength());

 $('flight-time').textContent=`${fmt(v.time,0)} s`;
 // Fresh detections and predictions have separate denominators.
 $('flight-position-source').textContent=v.positionKind==='gnss'?'模擬 GNSS':v.positionKind;$('flight-frame').textContent=geographicBounds(v)?'WGS84 地理座標':'Local m';
 $('flight-source').textContent=sources[flightSource]?`匯入Gazebo · ${sources[flightSource].name} · ${flightLength().toLocaleString('zh-TW')} 幀`:imported?`匯入${v.origin==='gazebo'?'Gazebo紀錄（檔案宣告）':'合成接線紀錄'} · 保留組員輸出`:'瀏覽器合成示範 · 非Gazebo實際紀錄';
 $('flight-map-caption').textContent=native?'位置、速度及範圍皆由組員定位器輸出；網頁僅依協方差繪圖，不讀RSSI重算。灰色預測沒有新量測；失去追蹤時不提供當下範圍。':imported?`組員原估算位置保持不變；座標優先顯示WGS84。${$('flight-supplement').checked?'已開啟靜止假設補充範圍，非原定位器誤差圈，移動目標可能失準。':'原資料未提供不確定範圍，預設僅呈現原位置。'}`:'12個合成訊號目標；WGS84原點僅作展示對準，非實際搜救位置。2D航照與3D高程為真實圖資，Local等高線僅為示意。';
 guideStops($('mission-stops'),flightSource,jumpEvent);
 for(const el of $('mission-stops').children)el.setAttribute('aria-pressed',String(Number(el.dataset.stop)===Math.round(v.time)));
 $('observations-label').textContent=imported?'正在收訊':'累積觀測位置';
 $('flight-observations').textContent=imported?`${v.results.filter(r=>r.visible).length} / ${v.devices.length}`:flightIndex+1;
 $('located-label').textContent=native?'可顯示追蹤範圍':'有位置估計';
 $('flight-located').textContent=`${v.results.filter(r=>native?!!r.region:r.status==='candidate').length} / ${v.devices.length}`;
 $('flight-key-label').textContent=native?'原生預測橢圓':'權重候選區域';
 $('flight-supplement').disabled=native||flightSource==='mountain';
 document.querySelector('.model-explainer').hidden=$('flight-supplement').disabled;
 $('flight-supplement').closest('label').hidden=$('flight-supplement').disabled;
 if(flightSource==='mountain'){
   $('flight-map-caption').textContent='玉山後四峰 · Gazebo 運動學模擬。航位含模擬 GNSS 誤差，高度相對於地形原點。地形取自內政部 20 m DTM。';
   renderFlightGuide('地形搜尋基準。已知航位與 RSSI 用於估計靜止信標，陰影為 90% 模型權重區。',flightLength());
 }
 if(flightSource==='moving'){
   renderFlightGuide('嘉義移動模擬。2,036 個目標時刻中有 1,160 個提供橢圓（57.0%），其中 1,022 個包含真值（88.1%）。',flightLength());
 }
 focusReadout(v.results.find(r=>r.device_id===flightSelected));
 $('flight-slider').max=flightLength()-1;$('flight-slider').value=flightIndex;$('flight-truth').disabled=!!imported;
 const map=baseMap('flight-map',v.bounds,{terrain:!imported}),selected=v.results.find(r=>r.device_id===flightSelected);for(const r of v.results.filter(r=>r.device_id!==flightSelected))drawRegion(map,r,v.bounds,false);drawRegion(map,selected,v.bounds);
 if(v.trail.length>1)map.root.append(svg('polyline',{points:v.trail.map(p=>map.pos(p.x_m,p.y_m).join(',')).join(' '),fill:'none',stroke:'#a9411d','stroke-width':2*map.ui}));
 if(v.scanner){
  const [x,y]=map.pos(v.scanner.x_m,v.scanner.y_m);
  const {width:w,height:h}=map.root.getBoundingClientRect();
  const viewHeight=map.root.viewBox.baseVal.height;
  const size=Math.min(112,48/Math.max(.1,Math.min(w/800,h/viewHeight)));
  map.root.append(svg('image',{x:x-size/2,y:y-size/2,width:size,height:size,href:quadcopterUrl(),'data-aircraft':'quadrotor','aria-label':'四軸無人機','pointer-events':'none'}));
 }
 camera.restore(v.sourceKey,map.root.viewBox.baseVal.height);
 for(const d of v.devices)drawTarget(map,d.id,d.short,v.results.find(r=>r.device_id===d.id),d.id===flightSelected,()=>{flightSelected=d.id;renderFlight();});
 if(selected?.range_estimate){const[x,y]=map.pos(selected.range_estimate.x_m,selected.range_estimate.y_m),a=6*map.ui;map.root.append(svg('path',{d:`M${x},${y-a}l${a},${a}l${-a},${a}l${-a},${-a}Z`,fill:'#a9411d',stroke:'#fff','stroke-width':2*map.ui}),svg('text',{x:x+10*map.ui,y:y-8*map.ui,'font-size':12*map.ui,fill:'#783414',stroke:'#fff','stroke-width':3*map.ui,'paint-order':'stroke'},`${flightSelected}補充模型`));}
 if(!imported&&$('flight-truth').checked)drawTruth(map,flightTruth());
 targetList('flight-targets',v.devices,v.results,flightSelected,id=>{flightSelected=id;renderFlight();});detail('flight-detail',v.devices.find(d=>d.id===flightSelected),selected);
 v.evaluationTruth=!imported&&$('flight-truth').checked?flightTruth():[];if(mode==='gazebo')renderBasemap(v);
 $('flight-step').disabled=!!flightTimer||flightIndex>=flightLength()-1;
}
function advanceFlight(){if(flightIndex>=flightLength()-1){pauseFlight();renderFlight();return;}flightIndex++;renderFlight();}
function scheduleFlight(){
 if(flightIndex>=flightLength()-1){pauseFlight();renderFlight();return;}
 const times=imported?imported.frames.map(f=>f.timestamp):flight.points.map(p=>p.t_s);
 flightTimer=setTimeout(()=>{advanceFlight();scheduleFlight();},Math.max(20,(times[flightIndex+1]-times[flightIndex])*1000/Number($('flight-speed').value)));
}
function playFlight(){if(flightTimer){pauseFlight();renderFlight();return;}if(flightIndex>=flightLength()-1)flightIndex=0;$('flight-play').textContent='暫停飛行';scheduleFlight();renderFlight();}
$('flight-play').onclick=playFlight;$('flight-step').onclick=advanceFlight;
$('flight-reset').onclick=()=>{flightIndex=0;pauseFlight();$('flight-truth').checked=false;renderFlight();};
$('flight-map-mode').disabled=offlineDemo;
$('flight-map-mode').onchange=e=>{mapMode=offlineDemo?'local':e.target.value;renderFlight();};$('flight-supplement').onchange=renderFlight;
$('flight-load-team').onclick=()=>chooseFlightSource('team');$('flight-data-source').onchange=e=>chooseFlightSource(e.target.value);
async function chooseFlightSource(kind){
 const request=++sourceRequest;pauseFlight();
 if(kind==='synthetic'){flightLoading=false;flightSource='synthetic';imported=null;flightIndex=0;pauseFlight();flightCache.clear();$('flight-data-source').value='synthetic';$('flight-supplement').checked=false;renderFlight();return;}
 if(!Object.hasOwn(sources,kind))return;
 flightLoading=true;$('flight-data-source').value=kind;renderFlight();
 try{
  if(!library.has(kind)){
    const raw=await readReplay(sources[kind].file);


    if(request!==sourceRequest)return;
    library.set(kind,validateReplay(raw));
  }
  if(request!==sourceRequest)return;
  loadFlight(library.get(kind),kind);
 }
 // An older request cannot replace the active selection.
 catch(error){if(request!==sourceRequest)return;flightLoading=false;flightSource='error';renderFlight();notice(`${error.message}；可重試或切換合成示範。`,true);}
}
function loadFlight(raw,kind='imported'){const value=validateReplay(raw);if(value.frames.some(f=>f.source!=='simulation'||f.input_mode!=='gazebo-results'||!['gazebo','synthetic'].includes(f.provenance?.origin)))throw new Error('請使用Gazebo結果轉換器輸出的模擬回放；其他紀錄可由現場／回放控制台開啟。');sourceRequest++;imported=value;flightIndex=0;pauseFlight();flightLoading=false;flightSource=kind;flightSelected=value.frames[0].devices.find(d=>d.role==='target')?.id;$('flight-data-source').value=kind;const url=new URL(location.href);if(Object.hasOwn(sources,kind)&&kind!=='team')url.searchParams.set('source',kind);else url.searchParams.delete('source');saveLocation(url);importRangeCache.clear();$('flight-truth').checked=false;$('flight-supplement').checked=false;renderFlight();}
$('flight-slider').oninput=e=>{pauseFlight();flightIndex=Number(e.target.value);renderFlight();};
$('flight-speed').onchange=()=>{if(flightTimer){pauseFlight();playFlight();}};$('flight-truth').onchange=renderFlight;
$('import-flight').onclick=()=>$('flight-file').click();
$('flight-file').onchange=async e=>{try{const f=e.target.files[0];if(!f)return;if(f.size>50*1024*1024)throw new Error('回放檔上限50MB');const value=validateReplay(JSON.parse(await f.text()));
 loadFlight(value);notice('已載入回放；位置維持原輸出，補充RSSI範圍與原定位器分開標示。');
 }catch(error){notice(error.message,true);}finally{e.target.value='';}};
function pickClassDevice(id,fromMap=false){
 selectedDevice=id;$('class-heat').checked=true;renderClass();
 if(fromMap){
  const target=[...$('class-map').querySelectorAll('[data-target-id]')].find(n=>n.dataset.targetId===id);
  target?.focus({preventScroll:true});
  const area=$('class-focus').getBoundingClientRect();
  if(area.top<0||area.bottom>innerHeight)$('class-focus').scrollIntoView({block:'start'});
 }
}
function pickClassPoint(id){
 if(classroom.current)return;
 selectedPoint=id;renderClass();
}
function drawFloor(busy,devices,result){
 const s=classroom.settings,keys=classroom.completed;
 const active=classroom.current?.point_id??selectedPoint;
 const point=classroom.points.find(p=>p.id===active);
 const anchors=devices.filter(d=>d.kind==='project');
 const estimateCount=kind=>classroom.results.filter(r=>r.kind===kind&&r.estimate).length;
 const current=devices.find(d=>d.id===selectedDevice);
 const v4=!!classroom.layout;
 const placements=v4?calculateClassroom(classroom.layout).placements:[];
 const desk=placements.find(p=>p.point_id===active)?.desk??'';
 $('class-xyz').textContent=`${desk} (${fmt(point.x_m)}, ${fmt(point.y_m)}, ${fmt(point.z_m)}) m`;
 $('class-complete-note').textContent=keys.length===12?'所有測點已完成':`下一個未完成點 ${nextPoint()}`;
 $('class-profile').textContent=s.n===2&&s.sigma_db===4.5?'室內預設參數':'自訂參數';
 $('class-model-note').textContent=`n = ${s.n} · σ = ${s.sigma_db} dB · 未經本場校正`;
 $('class-device-roster').textContent=`實驗設備 ${estimateCount('project')}/${anchors.length}　其他 BLE ${estimateCount('other_ble')}/${devices.length-anchors.length}`;
 $('class-prompt').textContent=v4?'將盒子放穩後採樣。同桌換端時旋轉 180°，天線朝桌內。':'原合成教室。依 P01 至 P12 的順序模擬採樣。';
 $('class-orientation').textContent=v4?'講台／前方 ↑':'合成座標';
 $('heat-option').hidden=!v4;$('ambient-pin').hidden=!s.include_other;
 $('class-update').textContent=keys.length<6?'每台設備至少 6 個有效點':`已依 ${keys.length} 點更新`;
 $('class-focus-id').textContent=current.short;
 $('class-coords').textContent=result?.estimate?`X ${fmt(result.estimate.x_m)}　Y ${fmt(result.estimate.y_m)} m`:`已取得 ${result?.points_used??0} 個有效點`;
 $('class-area').textContent=result?.region?`候選區 ${fmt(result.region.area_m2)} m²`:'等待足夠觀測';
 const fingerprint=JSON.stringify([s,keys,busy,active,classroom.visits.length,selectedDevice,$('class-truth').checked,$('class-heat').checked]);
 if(lastPlan===fingerprint)return;
 lastPlan=fingerprint;
 const points=$('class-points');points.replaceChildren();points.classList.toggle('desks',v4);
 const appendPoint=(root,id)=>{
  const b=node('button',id);b.dataset.point=id;
  b.className=(keys.includes(id)?'done ':'')+(active===id?'selected ':'')+(classroom.current?.point_id===id?'active':'');
  b.setAttribute('aria-pressed',String(active===id));b.disabled=busy;b.onclick=()=>pickClassPoint(id);
  b.title=(keys.includes(id)?'已完成，點選可重測':'選取測點')+' '+id;root.append(b);
 };
 if(v4){
  for(const n of ['D06','D05','D04','D03','D02','D01']){
   const group=node('div',undefined,'sample-desk');group.dataset.desk=n;group.append(node('span',n));
   for(const p of placements.filter(q=>q.desk===n).sort((a,b)=>b.edge_x_m-a.edge_x_m))appendPoint(group,p.point_id);
   points.append(group);
  }
 }else for(const p of classroom.points)appendPoint(points,p.id);
 $('class-anchors').replaceChildren();
 for(const d of anchors){
  const b=node('button'),r=classroom.results.find(r=>r.device_id===d.id);
  b.dataset.beacon=d.id;b.setAttribute('aria-pressed',String(d.id===selectedDevice));
  b.append(node('strong',d.id),node('span',r?.estimate?`(${fmt(r.estimate.x_m)}, ${fmt(r.estimate.y_m)}) m`:`${r?.points_used??0} 點`));
  b.onclick=()=>pickClassDevice(d.id);$('class-anchors').append(b);
 }
 if(v4){
  const root=$('class-map');
  const beacons=classroom.results.map(b=>({...b,short:devices.find(d=>d.id===b.device_id)?.short}));
  drawClassroom(root,{settings:{...s,classroom_layout:classroom.layout,points:classroom.points},points_complete:keys,sampling:classroom.current},
   {beacons},active,selectedDevice,$('class-heat').checked,pickClassPoint,id=>pickClassDevice(id,true));
  if($('class-truth').checked)drawTruth({root,ui:1.75,pos:classroomProject(s.bounds_m).pos},classroom.evaluationTruth());
 }else{
  const map=baseMap('class-map',s.bounds_m,{desks:true});map.root.removeAttribute('data-heatmap-device');
  for(const r of classroom.results.filter(r=>r.device_id!==selectedDevice))drawRegion(map,r,s.bounds_m,false);
  drawRegion(map,result,s.bounds_m);
  for(const p of classroom.points){
   const[x,y]=map.pos(p.x_m,p.y_m),done=keys.includes(p.id),chosen=active===p.id;
   map.root.append(svg('circle',{cx:x,cy:y,r:(chosen?6:4)*map.ui,fill:done?'#596e59':chosen?'#a9411d':'#c9cfc2',stroke:'#fff','stroke-width':map.ui}),
    svg('text',{x,y:y-10*map.ui,'text-anchor':'middle','font-size':12*map.ui,fill:'#56604f'},p.id));
  }
  for(const d of devices)drawTarget(map,d.id,d.short,classroom.results.find(r=>r.device_id===d.id),d.id===selectedDevice,()=>pickClassDevice(d.id,true));
  if($('class-truth').checked)drawTruth(map,classroom.evaluationTruth());
 }
}
function renderClass(){
 const busy=!!classroom.current,running=!!classTimer,s=classroom.settings,devices=classroom.devices;
 if(!devices.some(d=>d.id===selectedDevice))selectedDevice=devices[0].id;
 $('class-completed').textContent=`${classroom.completed.length} / 12`;$('class-selected').textContent=classroom.current?.point_id??selectedPoint;
 $('class-located').textContent=`${classroom.results.filter(r=>r.status==='candidate').length} / ${devices.length}`;
 $('class-duration').value=String(s.duration_s);$('class-other').checked=s.include_other;$('class-blocked').checked=s.blocked;
 for(const id of ['class-preset','class-duration','class-other','class-blocked','class-settings','class-export'])$(id).disabled=busy;
 $('class-auto').disabled=running||(classroom.completed.length===12&&!busy);$('class-auto').textContent=classroom.completed.length===12&&!busy?'12點已完成':busy?'繼續依序採樣':'依序採滿12點';
 $('class-sample').disabled=running;$('class-sample').textContent=busy?'繼續本點':`${classroom.completed.includes(selectedPoint)?'重測':'採樣'} ${selectedPoint}`;$('class-pause').disabled=!running;
 $('class-status').textContent=busy?`${classroom.current.point_id} ${running?'採樣中':'已暫停'}`:classroom.completed.length===12?'全數完成，可選點重測':`準備 ${selectedPoint}`;
 $('class-countdown').textContent=busy?`${s.duration_s-classroom.current.elapsed}秒模擬時間`:`${s.duration_s}秒模擬採樣`;
 $('class-progress').max=s.duration_s;$('class-progress').value=classroom.current?.elapsed??0;
 const speed=Number($('class-speed').value);$('class-sample-note').textContent=`前1秒安定不納入；${speed}倍展示時，${s.duration_s}秒資料約用${fmt(s.duration_s/speed,1)}秒呈現。改變採樣時間或遮蔽會重開一輪。`;
 $('class-assumptions').textContent=`設備皆靜止，天線高度假設${Number(fmt(s.target_height_m,2))}m${classroom.layout?'，其他 BLE 假設 1 m':''}；n=${s.n}、σ=${s.sigma_db}dB。缺測不補值，每設備每點至少4個實收秒格。`;
 const fresh=classroom.current?.records.filter(r=>r.device_id===selectedDevice).at(-1);
 $('class-live-rssi').textContent=fresh?`${devices.find(d=>d.id===selectedDevice).label} · 最新RSSI ${fmt(fresh.rssi_dbm,1)} dBm${fresh.eligible?'':'（安定期不納入）'}`:'選取設備後，採樣期間會顯示新收到的模擬RSSI。';
 const result=classroom.results.find(r=>r.device_id===selectedDevice);
 drawFloor(busy,devices,result);
 $('class-region-note').textContent=result?.region?`${devices.find(d=>d.id===selectedDevice).label} · ${result.points_used}個有效點 · 候選面積${fmt(result.region.area_m2)}m² · ${fmt(result.region.mass_actual*100,1)}%模型權重${result.region.touches_boundary?' · 估計觸及搜尋窗邊界':''}`:result?.reason??'有效點足夠後會逐點更新。點圖上的設備編號即可查看熱圖。';
 targetList('class-targets',devices,classroom.results,selectedDevice,id=>pickClassDevice(id));detail('class-detail',devices.find(d=>d.id===selectedDevice),result);
 const rows=$('class-result-rows');rows.replaceChildren();for(const d of devices){const r=classroom.results.find(r=>r.device_id===d.id),tr=node('tr');tr.append(...[d.short,d.kind==='other_ble'?'非XIAO模擬設備':'專題標籤',r?.points_used??0,r?.estimate?`${fmt(r.estimate.x_m)}／${fmt(r.estimate.y_m)}`:'資料不足',r?.region?fmt(r.region.area_m2):'—'].map(v=>node('td',v)));rows.append(tr);}
 $('rssi-title').textContent=`${devices.find(d=>d.id===selectedDevice).label} · 每點RSSI`;
 const pointViews=aggregate(classroom.visits,classroom.points,devices,1)[selectedDevice],rssiRows=$('class-rssi-rows');rssiRows.replaceChildren();
 for(const point of classroom.points){const v=pointViews.find(v=>v.point_id===point.id),tr=node('tr');tr.append(...[point.id,v?.valid_seconds??0,v?`${fmt(v.mean_rssi_dbm,1)} dBm`:'—',v&&v.valid_seconds>=4?'可用':classroom.completed.includes(point.id)?'缺測／秒格不足':'尚未完成'].map(v=>node('td',v)));rssiRows.append(tr);}
}
function nextPoint(){return classroom.points.find(p=>!classroom.completed.includes(p.id))?.id;}
function startCapture(all=false){
 if(classTimer)return;autoRun=all;
 if(!classroom.current){if(all)selectedPoint=nextPoint()??selectedPoint;classroom.start(selectedPoint);}
 classTimer=setInterval(()=>{
  const complete=classroom.tick();if(complete){persist();if(autoRun&&nextPoint()){selectedPoint=nextPoint();classroom.start(selectedPoint);}else{pauseClass();selectedPoint=nextPoint()??selectedPoint;}}
  renderClass();
 },1000/Number($('class-speed').value));renderClass();
}
$('class-sample').onclick=()=>startCapture(false);$('class-auto').onclick=()=>startCapture(true);$('class-pause').onclick=()=>{pauseClass();renderClass();};
$('class-speed').onchange=()=>{if(classTimer){const all=autoRun;pauseClass();startCapture(all);}else renderClass();};
function newClass(settings=classroom.settings){pauseClass();validateClassroomSettings(settings);classroom=new ClassroomSimulation(settings);lastPlan='';selectedPoint='P01';persist();renderClass();}
$('class-reset').onclick=()=>newClass();
$('class-duration').onchange=e=>{newClass({...classroom.settings,duration_s:Number(e.target.value)});notice('採樣時間已變更，已重開一輪合成實驗。');};
$('class-blocked').onchange=e=>{newClass({...classroom.settings,blocked:e.target.checked});notice('遮蔽條件已變更，已重開一輪，避免混合不同條件。');};
$('class-other').onchange=e=>{classroom.settings.include_other=e.target.checked;classroom.solve();persist();renderClass();};
$('class-truth').onchange=$('class-heat').onchange=renderClass;
$('class-settings').onclick=()=>{for(const [key,id]of [['seed','seed'],['noise_db','noise'],['target_height_m','height'],['n','n'],['sigma_db','sigma']])$('setting-'+id).value=classroom.settings[key];$('class-settings-error').textContent='';$('class-settings-dialog').showModal();};
$('class-settings-form').onsubmit=e=>{e.preventDefault();try{const s={...classroom.settings};for(const[key,id]of [['seed','seed'],['noise_db','noise'],['target_height_m','height'],['n','n'],['sigma_db','sigma']])s[key]=Number($('setting-'+id).value);validateClassroomSettings(s);newClass(s);$('class-settings-dialog').close();notice('模型設定已套用，已重開一輪；結果仍是合成資料。');}catch(error){$('class-settings-error').textContent=error.message;}};
$('class-export').onclick=()=>{const data=classroom.recording(),blob=new Blob([JSON.stringify(data,null,2)],{type:'application/json'}),url=URL.createObjectURL(blob),a=node('a');a.href=url;a.download='sar-classroom-simulation.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);notice('已匯出模擬觀測、設定與結果；不含隱藏真值。');};
for(const id of ['open-method','footer-method'])$(id).onclick=()=>$('method-dialog').showModal();
for(const b of document.querySelectorAll('.close-dialog'))b.onclick=()=>b.closest('dialog').close();
window.addEventListener('resize',()=>mode==='gazebo'?renderFlight():renderClass());
window.addEventListener('pagehide',()=>{pauseFlight();pauseClass();});
showMode(new URL(location.href).searchParams.get('view')==='classroom'?'classroom':'gazebo');
chooseFlightSource(Object.hasOwn(sources,publicSearch.get('source'))?publicSearch.get('source'):briefing?'mountain':'team');
