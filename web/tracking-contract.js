export const MOVING_EXTENSION='moving-target-uncertainty-v1';
const finite=v=>typeof v==='number'&&Number.isFinite(v);
function fields(value,expected,label){if(!value||typeof value!=='object'||Array.isArray(value)||Object.keys(value).sort().join()!==[...expected].sort().join())throw new Error(`${label}欄位不符`);}
export function validateMovingTarget(device,frame){
 const t=device.tracking,u=device.uncertainty;if(t==null){if(u!=null)throw new Error('範圍缺少tracking');return;}
 fields(t,['model','phase','state_at','last_update_at','prediction_horizon_s','velocity_mps'],'tracking');
 if(typeof t.model!=='string'||!t.model.trim()||t.model.length>128||!['updated','predicted','lost'].includes(t.phase)||!device.position)throw new Error('移動狀態／位置不符');
 if(![t.state_at,t.last_update_at,t.prediction_horizon_s,device.position_at,device.last_seen].every(finite)||t.prediction_horizon_s<=0||t.prediction_horizon_s>300||t.last_update_at<0||t.last_update_at>t.state_at||t.state_at>frame.timestamp||t.last_update_at>device.last_seen||Math.abs(t.state_at-device.position_at)>1e-6)throw new Error('移動狀態時間不符');
 if(!Array.isArray(t.velocity_mps)||t.velocity_mps.length!==2||!t.velocity_mps.every(finite))throw new Error('速度格式不符');
 if(t.phase!=='lost'&&Math.abs(t.state_at-frame.timestamp)>1e-6)throw new Error('移動狀態未推進至影格時刻');
 if(t.phase==='updated'&&Math.abs(t.state_at-t.last_update_at)>1e-6)throw new Error('更新時間不符');
 if(t.phase==='predicted'&&(t.state_at<=t.last_update_at||t.state_at-t.last_update_at>t.prediction_horizon_s))throw new Error('預測已超時');
 if(device.quality==='unseen'||(device.quality==='valid'&&t.phase!=='updated'))throw new Error('預測／失聯不可標示量測有效');
 if(t.phase==='lost'&&u!=null)throw new Error('失聯不可提供當下範圍');if(u==null)return;
 fields(u,['kind','probability','frame_id','at','covariance_xy_m2','method','calibration'],'uncertainty');
 if(u.kind!=='gaussian_xy_covariance'||typeof u.frame_id!=='string'||!u.frame_id.trim()||u.frame_id!==frame.site.frame_id||device.position.frame_id!==u.frame_id||u.method!==t.model||!['model_only','validated_simulation'].includes(u.calibration)||!finite(u.probability)||u.probability<.5||u.probability>.999||!finite(u.at)||Math.abs(u.at-t.state_at)>1e-6)throw new Error('原定位器範圍語意不符');
 const c=u.covariance_xy_m2;if(!Array.isArray(c)||c.length!==2||c.some(r=>!Array.isArray(r)||r.length!==2)||!c.flat().every(finite)||c.flat().some(v=>Math.abs(v)>1e12))throw new Error('協方差格式不符');
 const [[a,b],[d,e]]=c,scale=Math.max(1,...c.flat().map(Math.abs));if(Math.abs(b-d)>1e-9*scale||a<=0||e<=0||a*e-((b+d)/2)**2<=0)throw new Error('協方差必須對稱正定');
}
export function estimatorRegion(device,frame){
 validateMovingTarget(device,frame);const u=device.uncertainty;if(!u||device.tracking.phase==='lost')return null;
 const [[a,b],[d,e]]=u.covariance_xy_m2,off=(b+d)/2,span=Math.hypot(a-e,2*off),l1=(a+e+span)/2,l2=(a*e-off*off)/l1;
 const chi2=-2*Math.log1p(-u.probability),major=Math.sqrt(chi2*l1),minor=Math.sqrt(chi2*l2),theta=.5*Math.atan2(2*off,a-e),p=device.position,ring=[];
 for(let i=0;i<96;i++){const t=i*2*Math.PI/96;ring.push([p.x_m+major*Math.cos(t)*Math.cos(theta)-minor*Math.sin(t)*Math.sin(theta),p.y_m+major*Math.cos(t)*Math.sin(theta)+minor*Math.sin(t)*Math.cos(theta)]);}ring.push([...ring[0]]);
 return{kind:'estimator_gaussian_xy',boundary_xy_m:ring,area_m2:Math.PI*major*minor,mass_actual:u.probability,mass_requested:u.probability,semi_major_m:major,semi_minor_m:minor,angle_deg:theta*180/Math.PI,calibration:u.calibration};
}
