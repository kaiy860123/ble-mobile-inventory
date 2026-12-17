import './screen.css';
import {initialProject} from './briefing.js';
import {readReplay} from './course-data.js';
import {drawClassroom} from './public/classroom-layout.js';

const byId = id => document.getElementById(id);
const set = (id,text) => { if(byId(id).textContent !== text) byId(id).textContent=text; };
const live = document.documentElement.dataset.source === 'live';
let archive, last, selected, replayTimer, lastSeen=0;
const blank = '—';

function paint(data) {
  last=data;
  if(!data.projects.some(d=>d.id===selected)) selected=initialProject(data.projects.map(d=>d.id),data.settings.classroom_layout);
  const device=data.projects.find(d=>d.id===selected);
  const picker=byId('project');
  picker.hidden=data.projects.length<2;
  if(Array.from(picker.options).map(o=>o.value).join()!==data.projects.map(p=>p.id).join()){
    picker.replaceChildren(...data.projects.map(p=>new Option(p.id,p.id)));
  }
  if(selected) picker.value=selected;
  const s=data.settings, r=device?.candidate, done=data.points_complete, active=data.sampling;
  const good=Object.values(device?.seconds??{}).filter(n=>n>=s.min_valid_seconds).length;
  set('target',selected?`專題信標 ${selected}`:'尚未指定信標');
  set('progress',`${done.length} / 12 點`);
  set('signal', live?(Number.isFinite(device?.last_rssi_dbm)?`${device.last_rssi_dbm.toFixed(1)} dBm · ${device.age_s.toFixed(1)} 秒前`:'10 秒內無新訊號'):'每點停留 10 秒');
  const point=active?.point_id ?? s.points.find(p=>!done.includes(p.id))?.id;
  set('what',data.fault?'接收或儲存異常，請查看操作端':data.solving?'RPi 計算中':active?`${active.point_id} 採樣中 · 剩 ${Math.ceil(active.remaining_s)} 秒`:
    r?`${done.length===12?'本輪':'階段'}候選位置 · X 向左，Y 向前`:
    good<6?'累積觀測中':data.current?'缺少可用解':live?'等待操作端更新定位範圍':'幾何條件不足');
  set('position',r?`(${r.estimate.x_m.toFixed(2)}, ${r.estimate.y_m.toFixed(2)}) m`:'尚無位置估計');
  set('usable',`${good} / 12`);
  set('area',r?`${r.region.area_m2.toFixed(2)} m²`:blank);
  set('explain',r?`陰影累積 ${(r.region.mass_actual*100).toFixed(1)}% 的模型權重。${r.region.touches_boundary?'範圍觸及搜尋窗，窗外仍有可能。':'需獨立量測真值才能評估位置誤差。'}`:
    `每點至少 ${s.min_valid_seconds} 個有效秒格，累積 6 個分散測點才可估計。${!s.classroom_layout?'尚未載入 V4 桌位。':''}`);
  const map=byId('map');
  drawClassroom(map,data,{beacons:r?[r]:[]},point,selected,false);
  map.querySelectorAll('[data-point-id]').forEach(el=>{el.removeAttribute('role');el.removeAttribute('tabindex');});
  if(!s.classroom_layout){
    const label=document.createElementNS('http://www.w3.org/2000/svg','text');
    label.setAttribute('x','80');label.setAttribute('y','360');label.setAttribute('font-size','32');
    label.textContent='投影桌位圖需由操作端載入並確認教室 V4 設定';map.append(label);
  }
  set('chart-title',live?'每點有效秒數':'每點平均 RSSI');
  set('chart-unit',live?`每點 ${s.duration_s} 秒`:'dBm · 越高越強');
  byId('ticks').replaceChildren(...s.points.map(p=>{
    const li=document.createElement('li'),b=document.createElement('b'),bar=document.createElement('i');
    const count=device?.seconds[p.id]??0, value=live?count:archive.points.find(q=>q.point===p.id).rssi_dbm;
    const height=live?value/s.duration_s:(value+90)/60;
    li.dataset.state=!done.includes(p.id)?'pending':count<s.min_valid_seconds?'short':'done';
    b.textContent=done.includes(p.id)?String(Math.round(value)):blank;
    bar.style.setProperty('--height',`${done.includes(p.id)?Math.max(3,Math.min(76,Math.round(76*height))):3}px`);
    li.append(b,bar,p.id.slice(1));li.title=`${p.id} · ${done.includes(p.id)?value.toFixed(1)+(live?' 秒':' dBm'):'尚未完成'}`;
    return li;
  }));
}

function archiveFrame(index){
  const step=archive.steps[index];
  byId('seek').value=index;
  set('frame',`${index} / 12`);
  const seconds=Object.fromEntries(archive.points.filter(p=>step.complete.includes(p.point)).map(p=>[p.point,p.seconds]));
  paint({settings:archive.settings,points_complete:step.complete,projects:[{id:'A03',seconds,candidate:step.candidate}]});
}
function stop(){clearInterval(replayTimer);replayTimer=null;set('play','逐點重播');}
async function poll(){
  try{
    const response=await fetch('./api/marker/display',{cache:'no-store',signal:AbortSignal.timeout(3200)});
    if(!response.ok)throw new Error();
    const data=await response.json();
    if(data.kind!=='classroom-screen-v1'||data.source!=='physical')throw new Error();
    paint(data);
    lastSeen=Date.now(); document.body.dataset.offline='false';
    set('connection',data.fault?'接收端異常':`${data.scanner} 已連線`);
    set('transport',`區網 HTTP · 最近同步 ${new Date(data.timestamp*1000).toLocaleTimeString('zh-TW',{hour12:false})} · 僅顯示專題信標`);
  }catch{
    document.body.dataset.offline='true';
    set('connection',lastSeen?'連線中斷 · 顯示上次資料':'尚未連上 RPi');
    set('what','暫停更新，等待重新連線');
    set('signal','無即時資料');
  }finally{setTimeout(poll,1000);}
}
if(live){
  set('feed','教室實測 · 區網投影');set('disclosure','即時顯示本輪結果。陰影表示模型候選區，需由搜救人員查驗。');
  byId('network').hidden=false;
  byId('project').onchange=e=>{if(last && document.body.dataset.offline!=='true'){selected=e.target.value;paint(last);}};
  poll();
}else{
  set('feed','教室實測回放 · 2026/12/17');set('connection','歷史資料');
  set('disclosure','S01 單機實收，依原設定離線重算。無 A03 獨立真值，無法評估位置誤差。');
  readReplay('classroom-recorded.json').then(data=>{
    if(data.kind!=='classroom-recorded-v1'||data.source!=='archived_physical'||data.steps.length!==13)throw new Error();
    archive=data;byId('archive-controls').hidden=false;archiveFrame(12);
    byId('seek').oninput=e=>{stop();archiveFrame(Number(e.target.value));};
    byId('play').onclick=()=>{
      if(replayTimer){stop();return;}
      let n=Number(byId('seek').value);if(n===12)n=0;archiveFrame(n);
      set('play','暫停回放');
      replayTimer=setInterval(()=>{archiveFrame(++n);if(n===12)stop();},1400);
    };
  }).catch(()=>{set('connection','回放載入失敗');set('what','請透過本機展示伺服器重新開啟');});
}
