export const layoutPairs=[[1,2],[3,4],[8,7],[6,5],[9,10],[11,12]];
export function calculateClassroom(layout){
 const p=layout.parameters,points=[],placements=[];
 const round=x=>Math.round(x*1e6)/1e6;
 for(let i=0;i<6;i++){const d=layout.desks[i],y=(d.y_min_m+d.y_max_m)/2;
  for(let j=0;j<2;j++){const sign=j?-1:1,edge=j?d.x_max_m:d.x_min_m,id=`P${String(layoutPairs[i][j]).padStart(2,'0')}`;
   const inset=p.box_depth_m+p.antenna_inward_offset_m;
   if(!(inset>0&&2*inset<d.x_max_m-d.x_min_m&&p.box_width_m>0&&p.box_width_m<=d.y_max_m-d.y_min_m))throw Error('盒子／天線尺寸超出桌面');
   points.push({id,x_m:round(edge+sign*inset),y_m:round(y+sign*p.antenna_lateral_offset_m),z_m:round(p.desk_height_m+p.box_height_m+p.antenna_rise_m)});
   placements.push({point_id:id,desk:d.id,edge_x_m:edge,box_center_x_m:edge+sign*p.box_depth_m/2,box_center_y_m:y,antenna_yaw_deg:layout.orientation_overrides_deg[id]??(j?180:0)});
  }
 }
 return {points:points.sort((a,b)=>a.id.localeCompare(b.id)),placements:placements.sort((a,b)=>a.point_id.localeCompare(b.point_id))};
}
export function classroomProject(bounds,width=1000,height=780){
 const [x0,y0,x1,y1]=bounds,scale=Math.min((width-170)/(x1-x0),(height-130)/(y1-y0)),left=(width-(x1-x0)*scale)/2,top=45;
 return {pos:(x,y)=>[left+(x1-x)*scale,top+(y1-y)*scale],scale};
}
export function drawClassroom(root,state,results,selected,selectedBeacon,heatmap=false,onPoint=null){
 root.replaceChildren();root.setAttribute('viewBox','0 0 1000 780');
 const NS='http://www.w3.org/2000/svg',s=state.settings,l=s.classroom_layout;if(!l)return;
 const {pos,scale}=classroomProject(s.bounds_m),[x0,y0,x1,y1]=s.bounds_m;
 const el=(tag,a,text)=>{const n=document.createElementNS(NS,tag);for(const[k,v]of Object.entries(a))n.setAttribute(k,v);if(text!==undefined)n.textContent=text;return n;};
 const text=(x,y,label,a={})=>root.append(el('text',{x,y,'font-size':16,fill:'#36565b',...a},label));
 const rect=(x,y,w,h,a={})=>{const [xx,yy]=pos(x+w,y+h);const n=el('rect',{x:xx,y:yy,width:w*scale,height:h*scale,...a});root.append(n);return n;};
 rect(x0,y0,x1-x0,y1-y0,{fill:'#fafcfb',stroke:'#c7d4d0','stroke-dasharray':'6 5','data-search-window':'assumed'});
 for(let x=Math.ceil(x0);x<=x1;x++){const [a,b]=pos(x,y0),[c,d]=pos(x,y1);root.append(el('line',{x1:a,y1:b,x2:c,y2:d,stroke:'#e1e9e6'}));text(a,b+22,String(x),{'text-anchor':'middle','font-size':13});}
 for(let y=Math.ceil(y0);y<=y1;y++){const[a,b]=pos(x0,y),[c,d]=pos(x1,y);root.append(el('line',{x1:a,y1:b,x2:c,y2:d,stroke:'#e1e9e6'}));text(a+8,b+4,String(y),{'font-size':13});}
 const result=results?.beacons?.find(v=>v.device_id===selectedBeacon)??results?.beacons?.find(v=>v.region);
 if(heatmap&&result?.heatmap){const h=result.heatmap,dx=(x1-x0)/h.nx,dy=(y1-y0)/h.ny;
  h.values.forEach((v,k)=>{if(v>3)rect(x0+Math.floor(k/h.ny)*dx,y0+(k%h.ny)*dy,dx,dy,{fill:`rgb(220,${Math.round(235-v*.55)},80)`,'fill-opacity':.45,'data-heatmap-cell':k});});
 }
 for(const d of l.desks){rect(d.x_min_m,d.y_min_m,d.x_max_m-d.x_min_m,d.y_max_m-d.y_min_m,{fill:'#dfece8','fill-opacity':.55,stroke:'#719990','stroke-width':2,'data-desk':d.id});const[x,y]=pos((d.x_min_m+d.x_max_m)/2,(d.y_min_m+d.y_max_m)/2);text(x,y+5,d.id,{'text-anchor':'middle','font-size':20,'font-weight':650});}
 if(result?.region){const r=result.region;let path='';for(const k of r.indices){const i=Math.floor(k/r.ny),j=k%r.ny;const[a,b]=pos(x0+i*r.cell_width_m,y0+(j+1)*r.cell_height_m),[c,d]=pos(x0+(i+1)*r.cell_width_m,y0+j*r.cell_height_m);path+=`M${a},${b}h${c-a}v${d-b}h${a-c}Z`;}
 root.append(el('path',{d:path,fill:'#149c92','fill-opacity':.25,'data-model-region':result.device_id}));}
 const placements=calculateClassroom(l).placements,p=l.parameters;
 for(const q of placements){rect(q.box_center_x_m-p.box_depth_m/2,q.box_center_y_m-p.box_width_m/2,p.box_depth_m,p.box_width_m,{fill:'#fce4c4',stroke:'#b96a2e','data-box':q.point_id});}
 const points=s.points.filter(p=>[p.x_m,p.y_m,p.z_m].every(Number.isFinite));
 const route=points.map(p=>pos(p.x_m,p.y_m).join(',')).join(' ');root.append(el('polyline',{points:route,fill:'none',stroke:'#a9845d','stroke-width':1.8,'stroke-dasharray':'5 5','data-snake-route':'P01-P12'}));
 const next=state.settings.points.find(p=>!state.points_complete.includes(p.id))?.id;
 for(const p of points){const[x,y]=pos(p.x_m,p.y_m),done=state.points_complete.includes(p.id),active=state.sampling?.point_id===p.id||state.samplings?.some(v=>v.point_id===p.id),chosen=selected===p.id,q=placements.find(v=>v.point_id===p.id);
  const g=el('g',{'data-point-id':p.id,'data-yaw':q.antenna_yaw_deg,tabindex:0,role:'button','aria-label':`${p.id} 天線朝向${q.antenna_yaw_deg}度`});
  g.append(el('circle',{cx:x,cy:y,r:active?11:chosen?9:6,fill:active?'#ce5427':done?'#18825d':chosen?'#087e89':'#72959b',stroke:next===p.id?'#cb791e':'white','stroke-width':next===p.id?3:2}));
  const yaw=q.antenna_yaw_deg*Math.PI/180,dx=-Math.cos(yaw)*20,dy=-Math.sin(yaw)*20;
  g.append(el('line',{x1:x,y1:y,x2:x+dx,y2:y+dy,stroke:'#bb4c28','stroke-width':2}),el('text',{x,y:y-15,'text-anchor':'middle','font-size':15,fill:'#174c4b'},p.id));
  if(onPoint){g.style.cursor='pointer';g.onclick=()=>onPoint(p.id);g.onkeydown=e=>{if(e.key==='Enter')onPoint(p.id);};}root.append(g);
 }
 for(const b of results?.beacons??[]){if(!b.estimate)continue;const[x,y]=pos(b.estimate.x_m,b.estimate.y_m);root.append(el('circle',{cx:x,cy:y,r:b.device_id===selectedBeacon?10:7,fill:b.kind==='other_ble'?'#8256a8':'#c57225',stroke:'white','stroke-width':2,'data-target-id':b.device_id}));text(x+10,y+7,b.device_id,{'font-size':14});}
 const[oX,oY]=pos(0,0);root.append(el('circle',{cx:oX,cy:oY,r:4,fill:'#183e42'}));text(oX+8,oY+25,'原點(0,0)',{'font-size':13});
 text(500,25,'教室前方 ↑ ／ D02 看向 D06',{'text-anchor':'middle','font-size':20,'font-weight':600});
 text(18,140,'白板（示意）',{'font-size':15});text(18,585,'人員門口（示意）',{'font-size':15});
 text(835,155,'儲物櫃（示意）',{'font-size':15});text(835,470,'壁掛螢幕',{'font-size':15});text(835,600,'牆壁（示意）',{'font-size':15});
 text(500,732,'窗戶／電腦工作檯（示意）；中央留白為走道',{'text-anchor':'middle','font-size':15});
 text(500,758,'X 正方向 ←　Y 正方向 ↑　周邊設施不作定位限制；虛線框為搜尋計算窗',{'text-anchor':'middle','font-size':14});
}
