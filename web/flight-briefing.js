// Event positions are recorded times in these specific files. Imported files never inherit them.
export const sources = {
  team: {file:'team-chiayi.json', name:'嘉義原版', events:[]},
  mountain: {file:'mountain-yushan.json',name:'玉山後四峰',events:[
    [0,'搜尋起點'],[525,'首次收到 BLE'],[720,'首次定位'],[2460,'後段估計']
  ]},
  moving: {file:'moving-chiayi.json', name:'嘉義移動追蹤',events:[
    [15,'等待定位'],[45,'預測範圍'],[93,'失去追蹤'],[103,'重新追蹤']
  ]}
};

export function profileRegion(replay,index,rows){
  const f=replay.frames[index], row=rows.find(r=>r.device_id==='T01');
  if(!row?.estimate || row.quality!=='valid')return rows;
  const sample=replay.terrain_regions?.findLast(r=>r.t<=f.simulation_time_s);
  const t=f.devices.find(d=>d.id==='T01')?.position_at-f.started_at;
  if(!sample || Math.abs(t-sample.position_t)>1e-4 ||
     row.estimate.x_m!==sample.x || row.estimate.y_m!==sample.y)return rows;
  return rows.map(r=>r!==row?r:{...row,region_source:'terrain_grid',region:{
    kind:'static_profile_grid',indices:sample.indices,nx:120,ny:120,cell_width_m:5,cell_height_m:5,
    area_m2:sample.area_m2,mass_actual:sample.mass,mass_requested:.9
  },range_note:'玉山靜態格點模型的候選範圍。面積依原始地形格點計算，碰到搜尋窗時可能截斷。'});
}

export function guideStops(node,key,jump){
  if(node.dataset.key===key)return;
  node.dataset.key=key;node.replaceChildren();
  const events=sources[key]?.events??[];
  node.hidden=!events.length;
  for(const [sec,title] of events){
    const b=document.createElement('button');
    b.textContent=`${sec} s　${title}`;
    b.dataset.stop=String(sec);
    b.onclick=()=>jump(sec);
    node.append(b);
  }
}

export function focusReadout(row){
  const el=id=>document.getElementById(id);
  const geo=row?.estimate?.wgs84, p=row?.estimate;
  const stage=row?.tracking?.phase==='lost'?'已失聯 · 最後紀錄':row?.tracking?.phase==='predicted'?'運動預測':
   row?.status==='candidate'?'有效估計':p?'最後紀錄':row?.visible?'已收訊，尚無定位':'等待訊號';
  el('selected-state').textContent=`${row?.device_id??'信標'} · ${stage}`;
  el('selected-coordinate').textContent=geo?`${geo.latitude_deg.toFixed(6)}°, ${geo.longitude_deg.toFixed(6)}°`:
    p?`X ${p.x_m.toFixed(2)}　Y ${p.y_m.toFixed(2)} m`:'尚無座標';
  const r=row?.region, age=row?.last_measurement_age_s??row?.position_age_s;
  const freshness=Number.isFinite(age)?` · ${row.tracking?'距更新':'位置已過'} ${age.toFixed(1)} 秒`:'';
  el('selected-range').textContent=(r?`${(r.mass_actual*100).toFixed(0)}% ${row.tracking?'模型橢圓':'候選區'}　${r.area_m2.toLocaleString('zh-TW',{maximumFractionDigits:1})} m²`:'無當下範圍')+freshness;
}
