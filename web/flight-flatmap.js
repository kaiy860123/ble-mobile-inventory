import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import {positionLngLat,localLngLat,geographicBounds,regionRings,regionEdges,validGeo} from './flight-geography.js';
const latlng=c=>[c[1],c[0]];
export class FlightFlatmap{
 constructor(container,onStatus,onSelect){
  this.container=container;this.onSelect=onSelect;this.key=null;
  this.map=L.map(container,{zoomControl:true});
  this.tiles=L.tileLayer('https://wmts.nlsc.gov.tw/wmts/PHOTO2/default/EPSG:3857/{z}/{y}/{x}',{maxZoom:20,maxNativeZoom:19,attribution:'影像 © <a href="https://maps.nlsc.gov.tw/">內政部國土測繪中心</a>'}).addTo(this.map);
  this.tiles.on('load',()=>{container.dataset.aerialLoaded='true';onStatus('2D航照底圖 · WGS84 · 可拖曳及縮放');});
  this.tiles.on('tileerror',()=>onStatus('部分航照無法載入，座標保留；可切Local網格圖'));
  L.control.scale({imperial:false}).addTo(this.map);this.layers=L.layerGroup().addTo(this.map);container.dataset.mapReady='true';
  this.map.on('zoomend',()=>{if(this.latest&&!this.updating)this.update(...this.latest);});
 }
 update(view,selected){
  this.latest=[view,selected];
  const bounds=geographicBounds(view);if(!bounds)return;const g=view.georeference;
  this.updating=true;
  const key=JSON.stringify([g,view.bounds,view.sourceKey]);if(key!==this.key){this.key=key;this.map.fitBounds(bounds.map(latlng),{padding:[48,48],maxZoom:19,animate:false});}
  this.layers.clearLayers();let count=0,ranges=0;
  if(validGeo(g))for(const r of view.results){if(!r.region)continue;ranges++;const chosen=r.device_id===selected;
   const rings=regionRings(r,view.bounds).map(ring=>[ring.map(([x_m,y_m])=>latlng(localLngLat({x_m,y_m},g)))]);L.polygon(rings,{stroke:false,fillColor:chosen?'#a9411d':'#176c9f',fillOpacity:chosen?.25:.04,interactive:false}).addTo(this.layers);
   const edges=regionEdges(r,view.bounds).map(edge=>edge.map(([x_m,y_m])=>latlng(localLngLat({x_m,y_m},g))));L.polyline(edges,{color:chosen?'#a9411d':'#176c9f',weight:chosen?2:1,opacity:chosen?.9:.3,interactive:false}).addTo(this.layers);
  }
  const trail=view.trail.map(p=>positionLngLat(p,g)).filter(Boolean).map(latlng);if(trail.length>1){L.polyline(trail,{color:'#fff',weight:6,interactive:false}).addTo(this.layers);L.polyline(trail,{color:'#a9411d',weight:3,interactive:false}).addTo(this.layers);}
  const occupied=[];const uav=positionLngLat(view.scanner,g);if(uav){const p=this.map.latLngToContainerPoint(latlng(uav));occupied.push([p.x-24,p.y-40,48,28]);}
  for(const d of view.devices){const r=view.results.find(r=>r.device_id===d.id),c=positionLngLat(r?.estimate,g);if(!c)continue;count++;
   const label=document.createElement('span');label.textContent=d.short;
   const color=r.status!=='candidate'?'#737f84':d.id===selected?'#a9411d':'#176c9f';
   const p=this.map.latLngToContainerPoint(latlng(c)),offsets=[[36,0],[36,28],[-36,0],[-36,28],[36,-28],[-36,-28],[36,56],[-36,56]],offset=offsets.find(([x,y])=>!occupied.some(([ox,oy,w,h])=>p.x+x-24<ox+w&&p.x+x+24>ox&&p.y+y-14<oy+h&&p.y+y+14>oy))??offsets.at(-1);occupied.push([p.x+offset[0]-24,p.y+offset[1]-14,48,28]);
   const marker=L.circleMarker(latlng(c),{radius:d.id===selected?10:8,color:'#fff',weight:3,fillColor:color,fillOpacity:1,dashArray:r.status==='candidate'?undefined:'3 2'}).bindTooltip(label,{permanent:true,direction:'center',offset,className:'flat-target-label'}).on('click',()=>this.onSelect(d.id)).addTo(this.layers);
   const path=marker.getElement();if(path){path.dataset.flatTarget=d.id;path.setAttribute('tabindex','0');path.setAttribute('role','button');path.setAttribute('aria-label',`選擇${d.short}`);path.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();this.onSelect(d.id);}};}
  }
  const r=view.results.find(r=>r.device_id===selected);if(r?.range_estimate&&validGeo(g)){const el=document.createElement('span');el.textContent=`◇ ${selected}補充模型`;L.marker(latlng(localLngLat(r.range_estimate,g)),{icon:L.divIcon({className:'flat-model-label',html:el,iconSize:[120,24]})}).addTo(this.layers);}
  for(const t of view.evaluationTruth??[]){const c=positionLngLat(t,g);if(c){const el=document.createElement('span');el.textContent=`× ${t.id}真值`;L.marker(latlng(c),{icon:L.divIcon({className:'flat-truth-label',html:el,iconSize:[80,24]})}).addTo(this.layers);}}
  const scanner=positionLngLat(view.scanner,g);if(scanner){const label=document.createElement('span');label.textContent='UAV';L.circleMarker(latlng(scanner),{radius:8,fillColor:'#173c32',fillOpacity:1,color:'#fff',weight:2}).bindTooltip(label,{permanent:true,direction:'top'}).addTo(this.layers);}
  this.container.dataset.targetCount=String(count);this.container.dataset.regionCount=String(ranges);this.container.dataset.center=JSON.stringify(this.map.getCenter());
  this.updating=false;
 }
 resize(){this.map.invalidateSize({animate:false});}
}
