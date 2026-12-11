export const pointIds=Array.from({length:12},(_,i)=>`P${String(i+1).padStart(2,'0')}`);
export function parsePointsCSV(text){
  const lines=text.replace(/^\ufeff/,'').trim().split(/\r?\n/).filter(v=>v.trim());
  if(lines.shift()?.trim()!=='point,x_m,y_m,z_m')throw new Error('CSV欄位須為 point,x_m,y_m,z_m');
  const points=lines.map(line=>{const row=line.split(',').map(v=>v.trim().replace(/^"(.*)"$/,'$1'));if(row.length!==4)throw new Error('CSV每列需4欄');const [id,...values]=row;const xyz=values.map(v=>{if(v==='')return null;const n=Number(v);if(!Number.isFinite(n))throw new Error('座標必須為有限數值');return n;});return {id,x_m:xyz[0],y_m:xyz[1],z_m:xyz[2]};});
  if(points.length!==12||new Set(points.map(p=>p.id)).size!==12||points.some(p=>!pointIds.includes(p.id)))throw new Error('CSV必須含唯一P01至P12共12點');
  return pointIds.map(id=>points.find(p=>p.id===id));
}
export function pointsCSV(points){return '\ufeffpoint,x_m,y_m,z_m\n'+points.map(p=>[p.id,p.x_m??'',p.y_m??'',p.z_m??''].join(',')).join('\n')+'\n';}
export function regionPath(region,bounds,project){
  const [x0,y0]=bounds;let d='';
  for(const k of region.indices){const i=Math.floor(k/region.ny),j=k%region.ny;const [x,y]=project(x0+i*region.cell_width_m,y0+(j+1)*region.cell_height_m);const [xx,yy]=project(x0+(i+1)*region.cell_width_m,y0+j*region.cell_height_m);d+=`M${x.toFixed(2)},${y.toFixed(2)}h${(xx-x).toFixed(2)}v${(yy-y).toFixed(2)}h${(x-xx).toFixed(2)}Z`;}
  return d;
}
