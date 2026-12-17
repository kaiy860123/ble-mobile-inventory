import maplibregl from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import {localLngLat,positionLngLat,regionRings,regionEdges,validGeo,geographicBounds,preferredCoordinates,initialCameraPose} from './flight-geography.js';

const collection=features=>({type:'FeatureCollection',features});
const feature=(type,coordinates,properties={})=>({type:'Feature',properties,geometry:{type,coordinates}});
export class FlightBasemap{
 constructor(container,onStatus,onSelect){
  this.container=container;this.onStatus=onStatus;this.onSelect=onSelect;this.markers=[];this.latest=null;this.ready=false;this.key=null;
  this.map=new maplibregl.Map({container,style:{version:8,sources:{aerial:{type:'raster',tiles:['https://wmts.nlsc.gov.tw/wmts/PHOTO2/default/EPSG:3857/{z}/{y}/{x}'],tileSize:256,maxzoom:19,attribution:'影像 © <a href="https://maps.nlsc.gov.tw/">內政部國土測繪中心</a>'}},layers:[{id:'aerial',type:'raster',source:'aerial'}]},center:[120.285399,23.450583],zoom:17,pitch:55,bearing:-20,maxPitch:75,attributionControl:{compact:true},maxTileCacheSize:128});
  this.map.addControl(new maplibregl.NavigationControl({visualizePitch:true}),'top-right');
  this.map.addControl(new maplibregl.ScaleControl({unit:'metric'}));
  this.timer=setTimeout(()=>{if(!this.ready)onStatus('底圖尚未載入，可切換平面圖；座標與估計不受影響。');},12000);
  this.map.on('error',()=>onStatus('部分底圖／高程無法載入，可切平面圖繼續展示。'));
  this.map.on('idle',()=>{
   if(!this.ready)return;
   // DEM tiles may arrive after the initial camera move. Reproject the
   // existing DOM pins onto the resolved terrain without moving the camera.
   for (const pin of this.markers) pin.setLngLat(pin.getLngLat());
   container.dataset.aerialLoaded=String(this.map.isSourceLoaded('aerial'));
   container.dataset.terrainLoaded=String(this.map.isSourceLoaded('terrain-dem'));
   container.dataset.pitch=String(this.map.getPitch());
   container.dataset.center=JSON.stringify(this.map.getCenter().toArray());
  });
  this.map.on('moveend',()=>{if(this.ready&&this.latest)this.update(...this.latest);});
  this.map.on('load',()=>{
   clearTimeout(this.timer);
   this.map.addSource('terrain-dem',{type:'raster-dem',tiles:['https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png'],tileSize:256,maxzoom:15,encoding:'terrarium',attribution:'Terrain: <a href="https://registry.opendata.aws/terrain-tiles/">Mapzen / AWS Open Data</a>'});
   this.map.setTerrain({source:'terrain-dem',exaggeration:1});
   this.map.addSource('sar-ranges',{type:'geojson',data:collection([])});
   this.map.addLayer({id:'sar-range-fill',type:'fill',source:'sar-ranges',paint:{'fill-color':['case',['get','selected'],'#bd491d','#216fa3'],'fill-opacity':['case',['get','selected'],.25,.035]}});
   this.map.addSource('sar-range-boundaries',{type:'geojson',data:collection([])});
   this.map.addLayer({id:'sar-range-edge',type:'line',source:'sar-range-boundaries',paint:{'line-color':['case',['get','selected'],'#a03b17','#216fa3'],'line-opacity':['case',['get','selected'],.9,.3],'line-width':['case',['get','selected'],2,1]}});
   this.map.addSource('sar-trail',{type:'geojson',data:collection([])});
   this.map.addLayer({id:'sar-trail-edge',type:'line',source:'sar-trail',paint:{'line-color':'#fff','line-width':6}});
   this.map.addLayer({id:'sar-trail-line',type:'line',source:'sar-trail',paint:{'line-color':'#ac431e','line-width':3}});
   this.ready=true;container.dataset.mapReady='true';onStatus('3D地形 · 高程倍率1× · 拖曳平移／右鍵旋轉；航線為水平投影');if(this.latest)this.update(...this.latest);
  });
 }
 update(view,selected){
  this.latest=[view,selected];const bounds=geographicBounds(view);if(!this.ready||!bounds)return;const g=view.georeference;
  const key=JSON.stringify([g,view.bounds,view.sourceKey]);
  if(key!==this.key){this.key=key;
   // Set horizontal bounds and initial ground elevation in the same camera move.
   const camera=this.map.cameraForBounds(bounds,{padding:64,maxZoom:19,bearing:-20});
   if(camera)this.map.jumpTo({...camera,...initialCameraPose(view)});
  }
  const ranges=[];if(validGeo(g))for(const result of view.results){const polygons=regionRings(result,view.bounds).map(r=>[r.map(([x_m,y_m])=>localLngLat({x_m,y_m},g))]);if(polygons.length)ranges.push(feature('MultiPolygon',polygons,{id:result.device_id,selected:result.device_id===selected}));}
  this.map.getSource('sar-ranges').setData(collection(ranges));
  const boundaries=validGeo(g)?view.results.filter(r=>r.region).map(r=>feature('MultiLineString',regionEdges(r,view.bounds).map(edge=>edge.map(([x_m,y_m])=>localLngLat({x_m,y_m},g))),{id:r.device_id,selected:r.device_id===selected})):[];this.map.getSource('sar-range-boundaries').setData(collection(boundaries));
  const trail=view.trail.map(p=>positionLngLat(p,g)).filter(Boolean);this.map.getSource('sar-trail').setData(collection(trail.length>1?[feature('LineString',trail)]:[]));
  for(const m of this.markers)m.remove();this.markers=[];
  const occupied=[];
  if(view.scanner){const c=positionLngLat(view.scanner,g);if(c){const p=this.map.project(c);occupied.push([p.x-28,p.y-20,56,32]);}}
  for(const d of view.devices){const r=view.results.find(r=>r.device_id===d.id);if(!r?.estimate)continue;
   const coord=positionLngLat(r.estimate,g);if(!coord)continue;
   const b=document.createElement('button');b.className='geo-target'+(d.id===selected?' selected':'')+(r.status==='candidate'?'':' stale');b.dataset.geoTarget=d.id;const preferred=preferredCoordinates(r.estimate);b.title=preferred?.kind==='wgs84'?`${d.label}：緯度 ${preferred.latitude_deg.toFixed(7)}，經度 ${preferred.longitude_deg.toFixed(7)}`:`${d.label}：Local X ${r.estimate.x_m.toFixed(2)}, Y ${r.estimate.y_m.toFixed(2)} m`;
   const dot=document.createElement('span');dot.className='geo-dot';const label=document.createElement('span');label.className='geo-target-label';label.textContent=d.short;
   const p=this.map.project(coord),offsets=[[20,-12],[20,16],[-56,-12],[-56,16],[20,-40],[-56,-40],[20,44],[-56,44]],offset=offsets.find(([x,y])=>!occupied.some(([ox,oy,w,h])=>p.x+x<ox+w&&p.x+x+44>ox&&p.y+y<oy+h&&p.y+y+24>oy))??offsets.at(-1);
   occupied.push([p.x+offset[0],p.y+offset[1],44,24]);label.style.left=`${offset[0]+12}px`;label.style.top=`${offset[1]+12}px`;
   b.append(dot,label);b.onclick=()=>this.onSelect(d.id);
   this.markers.push(new maplibregl.Marker({opacityWhenCovered:1,element:b,anchor:'center'}).setLngLat(coord).addTo(this.map));
  }
  const targetCount=this.markers.length;
  const selectedResult=view.results.find(r=>r.device_id===selected);
  if(selectedResult?.range_estimate&&validGeo(g)){const el=document.createElement('span');el.className='geo-model';el.textContent=`◇ ${selected}補充模型`;this.markers.push(new maplibregl.Marker({opacityWhenCovered:1,element:el}).setLngLat(localLngLat(selectedResult.range_estimate,g)).addTo(this.map));}
  for(const t of view.evaluationTruth??[]){const el=document.createElement('span');el.className='geo-truth';el.textContent=`× ${t.id}真值`;el.dataset.evaluationTruth=t.id;this.markers.push(new maplibregl.Marker({opacityWhenCovered:1,element:el}).setLngLat(localLngLat(t,g)).addTo(this.map));}
  if(view.scanner){const coord=positionLngLat(view.scanner,g);if(coord){const el=document.createElement('div');el.className='geo-uav';el.textContent='UAV';this.markers.push(new maplibregl.Marker({opacityWhenCovered:1,element:el}).setLngLat(coord).addTo(this.map));}}
  this.container.dataset.targetCount=String(targetCount);this.container.dataset.regionCount=String(ranges.length);
 }
 resize(){this.map.resize();}
}
