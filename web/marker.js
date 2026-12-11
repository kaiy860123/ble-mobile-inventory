import {pointIds,parsePointsCSV,pointsCSV,regionPath} from './marker-state.js';
const $=id=>document.getElementById(id),ns='http://www.w3.org/2000/svg';
let boot=null,state=null,results=null,selected='P01',selectedBeacon='T01',formRevision=null,formSession=null,formHeightIds=[],busy=false,previousSampling=null,loadedResult=null,noticeUntil=0,actionNotice='',actionWarning=false;
const desks=[['D01','P01','P02'],['D02','P03','P04'],['D03','P08','P07'],['D04','P06','P05'],['D05','P09','P10'],['D06','P11','P12']];
function node(tag,text,cls){const n=document.createElement(tag);if(text!==undefined)n.textContent=String(text);if(cls)n.className=cls;return n;}
function svg(tag,attrs,text){const n=document.createElementNS(ns,tag);for(const[k,v]of Object.entries(attrs))n.setAttribute(k,String(v));if(text!==undefined)n.textContent=String(text);return n;}
function notify(message){actionNotice=message;actionWarning=false;noticeUntil=Date.now()+6000;render();}
function fail(error){actionNotice=error.message??String(error);actionWarning=true;noticeUntil=Date.now()+7000;$('notice').textContent=actionNotice;$('notice').className='notice bad';}
async function api(path,body){const headers={'X-Control-Token':boot.control_token};if(body!==undefined)headers['Content-Type']='application/json';const r=await fetch(`./api/marker/${path}`,{method:body===undefined?'GET':'POST',headers,body:body===undefined?undefined:JSON.stringify(body),cache:'no-store',signal:AbortSignal.timeout(15000)});if(!r.ok)throw new Error(await r.text());return r.json();}
function download(value,name,type){const url=URL.createObjectURL(new Blob([value],{type})),a=node('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
async function act(fn){if(busy)return;busy=true;render();try{await fn();}catch(e){fail(e);}finally{busy=false;render();}}
function receive(s){
 if(s.input_mode!=='marker')throw new Error('目前不是貼紙定位模式，請在RPi切換 marker 後重新載入。');
 if(state?.session_id!==s.session_id){results=null;loadedResult=null;previousSampling=null;selected=pointIds.find(id=>!s.points_complete.includes(id))??'P01';}
 if(previousSampling&&!s.sampling&&s.visits.at(-1)?.status==='complete'&&selected===previousSampling){selected=pointIds[Math.min(11,pointIds.indexOf(previousSampling)+1)];const v=s.visits.at(-1),enough=Object.values(v.valid_seconds_by_device??{}).some(n=>n>=s.settings.min_valid_seconds);actionNotice=enough?`${previousSampling} 已完成（${v.completion_reason==='stable'?'穩定提前結束':v.stable?'到時／穩定':'到時／部分設備不穩定或缺測'}）；請移到 ${selected} 放穩後再開始。`:`${previousSampling} 有效RSSI秒格不足；請確認發射器通電並重採。`;actionWarning=!enough;noticeUntil=Date.now()+9000;}
 previousSampling=s.sampling?.point_id??null;state=s;
 if(!s.result_revision){results=null;loadedResult=null;}
 render();
}
async function poll(){
 try{const r=await fetch('./api/marker/state',{cache:'no-store',signal:AbortSignal.timeout(5000)});if(!r.ok)throw new Error('無法取得現場狀態');receive(await r.json());$('connection').textContent='現場已連線';$('connection').className='pill good';if(state.result_revision&&loadedResult!==state.result_revision&&!state.solving){const rev=state.result_revision,sid=state.session_id,value=await api('results');if(state.session_id===sid&&state.result_revision===rev&&value?.result_revision===rev){results=value;loadedResult=rev;render();}}}
 catch(e){$('connection').textContent='連線中斷';$('connection').className='pill';fail(e);}
 finally{setTimeout(poll,1000);}
}
function render(){
 if(!state)return;
 const s=state.settings,running=!!state.sampling,locked=busy||state.solving;
 $('completed').textContent=`${state.points_complete.length} / 12`;
 $('visible-count').textContent=`${state.counts.visible} / ${state.counts.expected}`;
 $('receiver-label').textContent=`${state.scanner.id} · XIAO USB`;
 $('model-label').textContent=s.model_status==='calibrated'?'已校正參數':'未校正假設';$('model-values').textContent=`n ${s.n} · σ ${s.sigma_db} dB · 發射器XY未知`;
 const p=s.points.find(p=>p.id===selected);$('selected-label').textContent=selected;
 $('selected-position').textContent=p&&[p.x_m,p.y_m,p.z_m].every(v=>v!==null)?`天線 (${p.x_m}, ${p.y_m}, ${p.z_m}) m`:'尚未設定天線座標';
 const board=$('point-board');board.replaceChildren();for(const[desk,...ends]of desks){const box=node('div',undefined,'desk');box.append(node('span',desk,'desk-title'));const row=node('div',undefined,'desk-ends');for(const id of ends){const b=node('button',id,'point'+(state.points_complete.includes(id)?' done':'')+(selected===id?' selected':'')+(state.sampling?.point_id===id?' running':''));b.dataset.point=id;b.disabled=running||locked;b.setAttribute('aria-pressed',String(id===selected));b.onclick=()=>{selected=id;render();};row.append(b);}box.append(row);board.append(box);}
 $('sample-start').textContent=`開始 ${selected} 採樣`;
 $('sample-start').disabled=running||locked||!s.survey_confirmed||!!state.input_error||!!state.storage_error;
 $('sample-abort').disabled=!running||locked;
 $('settings-open').disabled=running||locked;$('new-session').disabled=running||locked;$('export-session').disabled=running||locked;
 $('solve').disabled=running||locked||state.points_complete.length<6;$('solve').textContent=state.solving?'計算中…':'更新定位範圍';
 const sample=state.sampling;$('sample-label').textContent=sample?`${sample.point_id} 採樣中`:`準備採樣 · ${selected}`;
 $('countdown').textContent=sample?`${Math.ceil(sample.remaining_s)} 秒`:`${s.duration_s} 秒`;
 $('sample-progress').max=s.duration_s;$('sample-progress').value=sample?.elapsed_s??0;
 const phase={settling:'安定中：觀測保留但不納入解算',collecting:'有效採樣中：請保持天線靜止與相同朝向',tail:'尾端排除：暫勿移動，等待完成'};
 $('sample-phase').textContent=sample?`${phase[sample.phase]} · ${sample.accepted_records} 筆有效觀測`:`前 ${s.settle_s} 秒／末 ${s.skip_end_s} 秒排除；移動期間不分配到貼紙。`;
 if(!state.input_error&&!state.storage_error){$('notice').className=Date.now()<noticeUntil&&actionWarning?'notice bad':'notice';$('notice').textContent=Date.now()<noticeUntil?actionNotice:!s.survey_confirmed?'先設定12點實測天線座標與教室邊界，再開始採樣。':s.model_status==='assumed'?'可開始採樣；目前參數尚未校正，結果只作模型假設下的候選位置。':'座標已確認；發射器整趟保持靜止，依序到點採樣。';}
 else{$('notice').className='notice bad';$('notice').textContent=state.storage_error||state.input_error;}
 $('session-label').textContent=`本輪 ${state.session_id.slice(0,12)} · ${state.visits.length} 次採樣紀錄 · 原始資料與舊輪次保留`;
 renderResults();renderMap();
 $('show-other-ble').checked=!!state.other_ble_enabled;
 $('show-other-ble').disabled=running||locked;
 $('other-ble-status').textContent=!state.other_ble_enabled?'其他BLE採樣與顯示已關閉；既有資料保留。':!state.other_ble_supported?'目前S01韌體尚不支援其他BLE，需更新掃描韌體。':`教室設備${s.other_ble_static_assumed?'假設靜止':'尚未啟用靜止假設'}；共同假設高度 ${s.other_ble_height_m} m。至少6個有效貼紙可估XY與範圍；位址輪替不合併。`;
 const other=$('other-ble-list');other.replaceChildren();if(state.other_ble_enabled)for(const d of state.other_ble??[]){const b=node('button',`${d.id} · ${d.rssi_dbm.toFixed(1)} dBm · 查看定位範圍`);b.onclick=()=>{selectedBeacon=d.id;render();};other.append(b);}
 if(sample?.stability)$('sample-phase').textContent+=` · 穩定 ${sample.stability.stable_count}/${sample.stability.required_count}`;
}
function renderResults(){
 const body=$('beacon-rows');body.replaceChildren();
 for(const d of state.beacons){const r=results?.beacons.find(v=>v.device_id===d.id);const tr=node('tr',undefined,'selectable'+(d.id===selectedBeacon?' chosen':''));tr.tabIndex=0;tr.onclick=()=>{selectedBeacon=d.id;render();};tr.onkeydown=e=>{if(e.key==='Enter')tr.click();};
 if(d.kind==='other_ble'&&!state.other_ble_enabled)continue;
 const live=Number.isFinite(d.last_seen)&&state.timestamp-d.last_seen<=10;const xy=r?.estimate?`${r.estimate.x_m.toFixed(2)} / ${r.estimate.y_m.toFixed(2)} m`:'—';
 tr.append(node('td',d.id+(d.kind==='other_ble'?'（其他BLE）':'')),node('td',live?`${Number(d.rssi_dbm).toFixed(1)} dBm`:'暫未收到'),node('td',r?`${r.points_used} / 12`:'未計算'),node('td',xy),node('td',r?.status==='candidate'?r.warning:r?.reason??'完成採樣後計算'));body.append(tr);}
}
function renderMap(){
 const root=$('marker-map');root.replaceChildren();const s=state.settings,[x0,y0,x1,y1]=s.bounds_m;
 const scale=Math.min(690/(x1-x0),400/(y1-y0)),left=(800-(x1-x0)*scale)/2,top=(520-(y1-y0)*scale)/2;
 const pos=(x,y)=>[left+(x-x0)*scale,top+(y1-y)*scale];const [rx,ry]=pos(x0,y1),width=(x1-x0)*scale,height=(y1-y0)*scale;
 root.append(svg('rect',{x:rx,y:ry,width,height,fill:'#f5f8fb',stroke:'#d7e3ec'}));
 const step=Math.max(.5,Math.ceil(Math.max(x1-x0,y1-y0)/8));
 for(let x=Math.ceil(x0/step)*step;x<=x1;x+=step){const[a,b]=pos(x,y0);root.append(svg('line',{x1:a,y1:top,x2:a,y2:b,stroke:'#e0e8ef'}),svg('text',{x:a,y:b+23,'text-anchor':'middle','font-size':12,fill:'#7e94a5'},x));}
 for(let y=Math.ceil(y0/step)*step;y<=y1;y+=step){const[a,b]=pos(x0,y);root.append(svg('line',{x1:a,y1:b,x2:a+width,y2:b,stroke:'#e0e8ef'}),svg('text',{x:a-12,y:b+4,'text-anchor':'end','font-size':12,fill:'#7e94a5'},y));}
 const r=results?.beacons.find(v=>v.device_id===selectedBeacon&&(v.kind!=='other_ble'||state.other_ble_enabled));
 if(r?.region){root.append(svg('path',{d:regionPath(r.region,s.bounds_m,pos),fill:'#0c8997','fill-opacity':.25}));$('region-detail').textContent=`${selectedBeacon} · 候選面積 ${r.region.area_m2.toFixed(2)} m² · 包含 ${(r.region.mass_actual*100).toFixed(1)}% 模型權重 · ${r.points_used} 點。${r.region.touches_boundary?'區域觸及邊界。':''}${r.region.room_fraction>.65?'範圍過大，尚無明確位置。':''}`;}
 else $('region-detail').textContent=r?.reason??'點選表格中的發射器查看其候選範圍；目前尚無足夠定位資料。';
 for(const p of s.points){if([p.x_m,p.y_m,p.z_m].some(v=>v===null))continue;const[x,y]=pos(p.x_m,p.y_m);const done=state.points_complete.includes(p.id),chosen=p.id===selected;root.append(svg('circle',{cx:x,cy:y,r:chosen?8:5,fill:done?'#208c69':chosen?'#087e89':'#a6b7c5',stroke:'white','stroke-width':2}),svg('text',{x,y:y-13,'text-anchor':'middle','font-size':12,fill:'#526f85'},p.id));}
 for(const b of results?.beacons??[]){if(!b.estimate||(b.kind==='other_ble'&&!state.other_ble_enabled))continue;const[x,y]=pos(b.estimate.x_m,b.estimate.y_m);root.append(svg('circle',{cx:x,cy:y,r:b.device_id===selectedBeacon?9:5,fill:b.kind==='other_ble'?'#8454b3':'#cb7e2c',stroke:'white','stroke-width':2}),svg('text',{x:x+12,y:y+5,'font-size':13,fill:'#925918'},b.device_id));}
 root.append(svg('text',{x:rx+width+16,y:ry+height+3,'font-size':12,fill:'#6d8496'},'X'),svg('text',{x:rx-4,y:ry-15,'font-size':12,fill:'#6d8496'},'Y'));
}
const fields=[['xmin','教室 X 最小（m）',null],['ymin','教室 Y 最小（m）',null],['xmax','教室 X 最大（m）',null],['ymax','教室 Y 最大（m）',null],['grid_m','格點間距（m）',.05],['target_height_m','共同發射器高度（m，可留空）',0],['n','路徑損耗 n',.5],['sigma_db','模型誤差 σ（dB）',2],['region_mass','候選模型權重（0.5–0.99）',.5],['duration_s','停留秒數／自動上限',5],['settle_s','開頭安定排除秒數',0],['skip_end_s','尾端排除秒數',0],['min_valid_seconds','最少實收秒格',3],['stable_window_s','穩定窗口秒數',3],['stable_std_db','穩定標準差上限（dB）',.1],['stable_drift_db','穩定前後漂移上限（dB）',.1],['stable_fraction','需穩定設備比例（0.5–1）',.5]];
function input(id,value,min,required=false){const n=node('input');n.id=id;n.type='number';n.step='any';if(min!==null)n.min=String(min);n.required=required;n.value=value??'';return n;}
function fillForm(value){
 const model=$('model-fields');model.replaceChildren();for(const[key,label,min]of fields){const l=node('label',label);const v=['xmin','ymin','xmax','ymax'].includes(key)?value.bounds_m[['xmin','ymin','xmax','ymax'].indexOf(key)]:value[key];l.append(input(`m-${key}`,v,min,key!=='target_height_m'));model.append(l);}
 $('model-status').value=value.model_status;$('model-note').value=value.model_note;$('survey-confirmed').checked=value.survey_confirmed;
 $('sampling-mode').value=value.sampling_mode;$('sampling-preset').value='custom';
 const rows=$('coordinate-rows');rows.replaceChildren();for(const p of value.points){const tr=node('tr');tr.append(node('td',p.id));for(const axis of ['x_m','y_m','z_m']){const td=node('td');td.append(input(`${p.id}-${axis}`,p[axis],axis==='z_m'?0:null));tr.append(td);}rows.append(tr);}
 $('other-static-assumed').checked=value.other_ble_static_assumed;
 $('other-height').value=value.other_ble_height_m;
 formHeightIds=[...new Set([...state.beacons.map(b=>b.id),...Object.keys(value.beacon_heights_m)])];
 const heights=$('height-fields');heights.replaceChildren();for(const id of formHeightIds){const l=node('label',`${id} 天線高度（m）`);l.append(input(`height-${id}`,value.beacon_heights_m[id],0));heights.append(l);}
}
function readNumber(id){const el=$(id);if(el.value.trim()==='')return null;const n=Number(el.value);if(!Number.isFinite(n))throw new Error('數值必須有限');return n;}
function readPoints(){return pointIds.map(id=>({id,x_m:readNumber(`${id}-x_m`),y_m:readNumber(`${id}-y_m`),z_m:readNumber(`${id}-z_m`)}));}
function readForm(){const v={...state.settings,points:readPoints(),bounds_m:['xmin','ymin','xmax','ymax'].map(k=>readNumber(`m-${k}`)),model_status:$('model-status').value,model_note:$('model-note').value,sampling_mode:$('sampling-mode').value,survey_confirmed:$('survey-confirmed').checked,other_ble_static_assumed:$('other-static-assumed').checked,other_ble_height_m:readNumber('other-height'),beacon_heights_m:{}};for(const[key]of fields)if(!['xmin','ymin','xmax','ymax'].includes(key))v[key]=readNumber(`m-${key}`);for(const id of formHeightIds){const h=readNumber(`height-${id}`);if(h!==null)v.beacon_heights_m[id]=h;}return v;}
$('sampling-preset').onchange=e=>{const value=e.target.value;if(value==='custom')return;$('sampling-mode').value=value==='auto'?'auto':'fixed';for(const [key,v]of Object.entries({duration_s:value==='5'?5:10,settle_s:1,skip_end_s:0,min_valid_seconds:4,stable_window_s:4,stable_std_db:2.5,stable_drift_db:2,stable_fraction:1}))$(`m-${key}`).value=v;};
$('show-other-ble').onchange=()=>{const enabled=$('show-other-ble').checked;return act(async()=>{receive(await api('visibility',{enabled}));});};
$('settings-open').onclick=()=>act(async()=>{const s=await api('settings');formRevision=s.revision;formSession=s.session_id;fillForm(s.settings);$('settings-error').textContent='';$('settings-dialog').showModal();});
$('settings-cancel').onclick=()=>$('settings-dialog').close();
$('settings-reload').onclick=async()=>{try{const s=await api('settings');formRevision=s.revision;formSession=s.session_id;fillForm(s.settings);$('settings-error').textContent='已重讀保存設定。';}catch(e){$('settings-error').textContent=e.message;}};
$('settings-form').onsubmit=async e=>{e.preventDefault();$('settings-save').disabled=true;try{const s=await api('settings',{settings:readForm(),expected_revision:formRevision,session_id:formSession});$('settings-dialog').close();receive(s);notify('設定已保存，已開始新一輪；舊資料保留。');}catch(e){$('settings-error').textContent=e.message;}finally{$('settings-save').disabled=false;}};
$('import-points').onclick=()=>$('points-file').click();$('points-file').onchange=async e=>{try{const f=e.target.files[0];if(!f)return;if(f.size>65536)throw new Error('座標CSV上限64KB');for(const p of parsePointsCSV(await f.text()))for(const axis of ['x_m','y_m','z_m'])$(`${p.id}-${axis}`).value=p[axis]??'';$('settings-error').textContent='已載入CSV，請確認天線高度與邊界後保存。';}catch(e){$('settings-error').textContent=e.message;}finally{e.target.value='';}};
$('download-points').onclick=()=>{try{download(pointsCSV(readPoints()),'points.csv','text/csv;charset=utf-8');}catch(e){$('settings-error').textContent=e.message;}};
$('sample-start').onclick=()=>act(async()=>receive(await api('sample',{action:'start',point_id:selected,session_id:state.session_id})));
$('sample-abort').onclick=()=>act(async()=>{receive(await api('sample',{action:'abort',session_id:state.session_id}));notify('本次已中止，原始資料保留，不納入定位。');});
$('new-session').onclick=()=>act(async()=>{receive(await api('session',{action:'new',session_id:state.session_id}));notify('已開始新一輪，先前資料仍在RPi保留。');});
$('solve').onclick=()=>act(async()=>{results=await api('solve',{session_id:state.session_id,data_revision:state.data_revision});loadedResult=results.result_revision;notify('計算完成。陰影是模型條件權重候選區域，不是真實涵蓋率保證。');await pollOnce();});
async function pollOnce(){const r=await fetch('./api/marker/state',{cache:'no-store'});if(!r.ok)throw new Error('狀態讀取失敗');receive(await r.json());}
$('export-session').onclick=()=>act(async()=>{const r=await fetch('./api/marker/export',{headers:{'X-Control-Token':boot.control_token}});if(!r.ok)throw new Error(await r.text());download(await r.blob(),`marker-${state.session_id.slice(0,12)}.zip`,'application/zip');notify('已匯出本輪：貼紙座標、有效RSSI、原始分段證據及結果；不含發射器XY真值。');});
async function init(){try{const r=await fetch('./api/bootstrap',{cache:'no-store'});if(!r.ok)throw new Error('無法連到RPi本地服務');boot=await r.json();if(boot.mode!=='marker')throw new Error('此服務尚未啟用貼紙模式，請使用 marker 模式後重新載入。');await poll();}catch(e){fail(e);}}
init();
