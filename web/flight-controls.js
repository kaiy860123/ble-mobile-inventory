import {quadcopterUrl} from './course-data.js';

// The glyph is a map symbol. It does not infer a vehicle attitude from noisy GNSS.
export function aircraftIcon(){
 const el=document.createElement('img');
 el.src=quadcopterUrl();el.className='geo-uav';el.draggable=false;
 el.width=el.height=46;el.alt='四軸無人機';el.dataset.aircraft='quadrotor';
 return el;
}

// Both map engines own their cameras. Suspend only overlay replacement during
// a gesture. The timeline still advances, and release paints the newest frame.
export function retainCamera(layer, resize){
 const {map,container}=layer;
 let width=container.clientWidth,height=container.clientHeight;
 const gestures=new Set();
 const updateCenter=()=>{
  const c=map.getCenter();
  container.dataset.center=JSON.stringify(typeof c.toArray==='function'?c.toArray():c);
  container.dataset.zoom=String(map.getZoom());
 };
 for(const event of ['drag','zoom','rotate','pitch']){
  map.on(event+'start',()=>{gestures.add(event);layer.interacting=true;});
  map.on(event+'end',()=>{
   gestures.delete(event);layer.interacting=gestures.size>0;
   if(!layer.interacting&&layer.pending){
    layer.pending=false;
    requestAnimationFrame(()=>{if(layer.latest&&!container.hidden)layer.update(...layer.latest);});
   }
  });
 }
 map.on('moveend',updateCenter);
 layer.resize=()=>{
  if(!container.clientWidth||!container.clientHeight)return;
  if(width===container.clientWidth&&height===container.clientHeight)return;
  width=container.clientWidth;height=container.clientHeight;
  resize();
 };
 layer.recenter=()=>{
  map.stop();layer.key=null;
  if(layer.latest)layer.update(...layer.latest);
 };
 if(typeof ResizeObserver!=='undefined'){
  layer.resizeObserver=new ResizeObserver(layer.resize);
  layer.resizeObserver.observe(container);
 }
}

// Pointer capture lives on the stable SVG, never on the per-frame trail or pins.
export function localCamera(root){
 let key,drag=null,h=560,zoom=1,x=0,y=0;
 function paint(){
  root.setAttribute('viewBox',`${x} ${y} ${800/zoom} ${h/zoom}`);
  root.dataset.zoom=String(zoom);root.dataset.center=JSON.stringify([x+400/zoom,y+h/(2*zoom)]);
 }
 function reset(){drag=null;x=y=0;zoom=1;paint();}
 function scale(factor,cx=x+400/zoom,cy=y+h/(2*zoom)){
  const before=zoom;zoom=Math.max(.65,Math.min(6,zoom*factor));
  x=cx-(cx-x)*before/zoom;y=cy-(cy-y)*before/zoom;paint();
 }
 root.addEventListener('pointerdown',ev=>{
  if(ev.button!==0||!ev.isPrimary||ev.target.closest('[data-target-id],[role="button"]'))return;
  const scale=root.getScreenCTM()?.a;if(!scale)return;
  drag={x,y,s:scale,left:ev.clientX,top:ev.clientY,id:ev.pointerId};
  root.setPointerCapture(ev.pointerId);root.classList.add('panning');
 });
 root.addEventListener('pointermove',ev=>{
  if(drag?.id!==ev.pointerId)return;
  x=drag.x-(ev.clientX-drag.left)/drag.s;y=drag.y-(ev.clientY-drag.top)/drag.s;paint();
 });
 for(const type of ['pointercancel','pointerup','lostpointercapture'])root.addEventListener(type,ev=>{
  if(drag?.id===ev.pointerId){drag=null;root.classList.remove('panning');}
 });
 root.addEventListener('wheel',ev=>{
  if(ev.ctrlKey||ev.metaKey)return;
  const ctm=root.getScreenCTM();if(!ctm)return;
  ev.preventDefault();
  const p=new DOMPoint(ev.clientX,ev.clientY).matrixTransform(ctm.inverse());
  scale(ev.deltaY>0?1/1.15:1.15,p.x,p.y);
 },{passive:false});
 root.addEventListener('keydown',ev=>{
  if(ev.target!==root)return;
  const step=40/zoom;
  switch(ev.key){
   case 'ArrowLeft':x-=step;break;
   case 'ArrowRight':x+=step;break;
   case 'ArrowUp':y-=step;break;
   case 'ArrowDown':y+=step;break;
   case '+':case '=':scale(1.2);break;
   case '-':scale(1/1.2);break;
   case 'Home':reset();break;
   default:return;
  }
  ev.preventDefault();paint();
 });
 return {reset,restore(source,height){
  if(key!==source){key=source;h=height;reset();}
  else{if(h!==height)y+=(h-height)/(2*zoom);h=height;paint();}
 }};
}
