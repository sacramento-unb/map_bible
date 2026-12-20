'use client';
import {useEffect, useRef, useState} from 'react';
import maplibregl, {type Map as MapLibreMap} from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';

type Place={id:string;name:string;color:string;lon:number;lat:number};
type Period={id:string;label:string;date_label:string;summary:string;features:any};
type MeasureUnit='degrees'|'km'|'m';
type MeasurePoint={lng:number;lat:number};
const regionLabels:Record<string,Array<[string,number,number]>>={
 nascimento:[['Galileia',32.85,35.35],['Samaria',32.15,35.2],['Judeia',31.55,35.15],['Pereia',31.55,35.8]],
 tetrarquia:[['Galileia',32.85,35.35],['Samaria',32.2,35.2],['Judeia',31.55,35.15],['Idumeia',30.4,35.2],['Pereia',31.55,35.8]],
 ministerio:[['Galileia',32.85,35.35],['Samaria',32.2,35.2],['Judeia',31.55,35.15],['Pereia',31.6,35.85],['Decápolis',32.15,36.05]],
 paixao:[['Galileia',32.85,35.35],['Samaria',32.2,35.2],['Judeia',31.55,35.15],['Pereia',31.6,35.85]],
 igreja:[['Galileia',32.85,35.35],['Samaria',32.2,35.2],['Judeia',31.55,35.15],['Síria',34.2,36.3]],
 atual:[['Israel',31.15,34.95],['Palestina',31.9,35.2],['Faixa de Gaza',31.42,34.32],['Jordânia',31.45,36.2],['Líbano',33.65,35.75],['Síria',33.35,37.0],['Egito',29.6,33.0]]
};
const raster='https://services.arcgisonline.com/ArcGIS/rest/services/World_Physical_Map/MapServer/tile/{z}/{y}/{x}';
async function portugueseMapStyle(){
 const response=await fetch('https://tiles.stadiamaps.com/styles/alidade_smooth.json');
 if(!response.ok)throw new Error(`Falha ao carregar estilo do mapa (${response.status})`);
 const style=await response.json();
 if(style.sources?.openmaptiles)style.sources.openmaptiles.attribution='© Stadia Maps, © OpenMapTiles, © OpenStreetMap contributors';
 style.layers=style.layers.filter((layer:any)=>layer.type==='line'||layer.type==='symbol').map((layer:any)=>{
  if(layer.type==='symbol'&&JSON.stringify(layer.layout?.['text-field']||'').includes('name'))layer.layout['text-field']=['coalesce',['get','name:pt'],['get','name:latin']];
  return layer;
 });
 style.sources.physicalRaster={type:'raster',tiles:[raster],tileSize:256,maxzoom:8,attribution:'Tiles &copy; Esri, Source: US National Park Service'};
 style.layers.unshift({id:'physical-raster',type:'raster',source:'physicalRaster'});
 return style;
}
export default function Map({period,places,activePlace,onPlace,rulerActive,rulerPoints,onRulerPoint,onRulerFinish,rulerUnit,measureDistance,measureFormat}:{period:Period|null;places:Place[];activePlace:string|null;onPlace:(id:string)=>void;rulerActive:boolean;rulerPoints:MeasurePoint[];onRulerPoint:(point:MeasurePoint)=>void;onRulerFinish:()=>void;rulerUnit:MeasureUnit;measureDistance:(a:MeasurePoint,b:MeasurePoint,unit:MeasureUnit)=>number;measureFormat:(value:number,unit:MeasureUnit)=>string}){
 const host=useRef<HTMLDivElement>(null),map=useRef<MapLibreMap|null>(null);const [ready,setReady]=useState(false);const latest=useRef({period,places,activePlace,onPlace,rulerActive,onRulerPoint,onRulerFinish});latest.current={period,places,activePlace,onPlace,rulerActive,onRulerPoint,onRulerFinish};
 useEffect(()=>{let disposed=false;let instance:MapLibreMap|null=null;portugueseMapStyle().then(style=>{if(disposed||!host.current)return;instance=new maplibregl.Map({container:host.current,style,center:[35.15,31.8],zoom:6});map.current=instance;instance.addControl(new maplibregl.NavigationControl({showCompass:false}),'bottom-right');instance.once('load',()=>{if(disposed)return;setReady(true)});}).catch(error=>console.error(error));return()=>{disposed=true;instance?.remove();map.current=null;setReady(false)}},[]);
 useEffect(()=>{
  const m=map.current;
  if(!ready||!m||!m.isStyleLoaded())return;
  for(const id of ['bible-region-outline','bible-region-fill','bible-place-points','bible-place-labels','period-region-labels'])if(m.getLayer(id))m.removeLayer(id);
  for(const id of ['bible-regions','bible-places','period-labels'])if(m.getSource(id))m.removeSource(id);
  const firstSymbol=m.getStyle().layers.find(layer=>layer.type==='symbol')?.id;
  if(period?.features){
   m.addSource('bible-regions',{type:'geojson',data:period.features});
   m.addLayer({id:'bible-region-fill',type:'fill',source:'bible-regions',paint:{'fill-color':['match',['get','kind'],'antipas','#dbb783','philip','#afc2c3','archelaus','#c99c92','roman','#bbc6a6','current','#93b5a0','westbank','#d8a27d','gaza','#b9707a','#93b5a0'],'fill-opacity':0.2}},firstSymbol);
   m.addLayer({id:'bible-region-outline',type:'line',source:'bible-regions',paint:{'line-color':['match',['get','kind'],'current','#274f48','westbank','#ba7654','gaza','#a75e6e','#557d70'],'line-width':2},},firstSymbol);
  }
  const labels=regionLabels[period?.id||'']||[];
  if(labels.length){
   m.addSource('period-labels',{type:'geojson',data:{type:'FeatureCollection',features:labels.map(([name,lat,lon])=>({type:'Feature',properties:{name},geometry:{type:'Point',coordinates:[lon,lat]}}))}});
   m.addLayer({id:'period-region-labels',type:'symbol',source:'period-labels',layout:{'text-field':['get','name'],'text-size':11,'text-font':['Noto Sans Regular'],'text-allow-overlap':true},paint:{'text-color':'#52645a','text-halo-color':'#fffdf2','text-halo-width':2}});
  }
  let click:((event:maplibregl.MapMouseEvent)=>void)|undefined;
  const enter=()=>{m.getCanvas().style.cursor=latest.current.rulerActive?'crosshair':'pointer'};
  const leave=()=>{m.getCanvas().style.cursor=latest.current.rulerActive?'crosshair':''};
  if(places.length){
   m.addSource('bible-places',{type:'geojson',data:{type:'FeatureCollection',features:places.map(p=>({type:'Feature',properties:{id:p.id,name:p.name,color:p.color},geometry:{type:'Point',coordinates:[p.lon,p.lat]}}))}});
   m.addLayer({id:'bible-place-points',type:'circle',source:'bible-places',paint:{'circle-radius':['case',['==',['get','id'],activePlace||''],8,5],'circle-color':['get','color'],'circle-stroke-width':2,'circle-stroke-color':'#ffffff'}});
   m.addLayer({id:'bible-place-labels',type:'symbol',source:'bible-places',layout:{'text-field':['get','name'],'text-size':11,'text-font':['Noto Sans Regular'],'text-anchor':'top','text-offset':[0,0.7],'text-allow-overlap':true},paint:{'text-color':'#26352d','text-halo-color':'#fffdf2','text-halo-width':2}});
   click=(event)=>{if(latest.current.rulerActive)return;const hit=m.queryRenderedFeatures(event.point,{layers:['bible-place-points']})[0];if(hit?.properties?.id)latest.current.onPlace(String(hit.properties.id))};
   m.on('click',click);m.on('mouseenter','bible-place-points',enter);m.on('mouseleave','bible-place-points',leave);
  }
  const bounds=new maplibregl.LngLatBounds();
  places.forEach(p=>bounds.extend([p.lon,p.lat]));labels.forEach(([,lat,lon])=>bounds.extend([lon,lat]));
  if(period?.features){const include=(coords:any)=>{if(typeof coords[0]==='number')bounds.extend(coords as [number,number]);else coords.forEach(include)};period.features.features.forEach((f:any)=>include(f.geometry.coordinates))}
  if(!bounds.isEmpty())m.fitBounds(bounds,{padding:32,maxZoom:9,duration:0});
  return()=>{if(click)m.off('click',click);if(m.getLayer('bible-place-points')){m.off('mouseenter','bible-place-points',enter);m.off('mouseleave','bible-place-points',leave)}};
 },[ready,period,places,activePlace]);
 useEffect(()=>{
  const m=map.current;if(!ready||!m||!m.isStyleLoaded())return;
  if(!m.getSource('ruler-data'))m.addSource('ruler-data',{type:'geojson',data:{type:'FeatureCollection',features:[]}});
  if(!m.getLayer('ruler-line'))m.addLayer({id:'ruler-line',type:'line',source:'ruler-data',filter:['==',['geometry-type'],'LineString'],paint:{'line-color':'#a83f24','line-width':3,'line-dasharray':[1.5,1]}});
  if(!m.getLayer('ruler-points'))m.addLayer({id:'ruler-points',type:'circle',source:'ruler-data',filter:['==',['geometry-type'],'Point'],paint:{'circle-radius':6,'circle-color':'#a83f24','circle-stroke-color':'#fffdf2','circle-stroke-width':2}});
  if(!m.getLayer('ruler-point-numbers'))m.addLayer({id:'ruler-point-numbers',type:'symbol',source:'ruler-data',filter:['==',['geometry-type'],'Point'],layout:{'text-field':['to-string',['get','number']],'text-size':10,'text-font':['Noto Sans Regular'],'text-offset':[0,1.6],'text-allow-overlap':true},paint:{'text-color':'#592617','text-halo-color':'#fffdf2','text-halo-width':2}});
  const features:any[]=[];
  if(rulerPoints.length>1)features.push({type:'Feature',properties:{kind:'line'},geometry:{type:'LineString',coordinates:rulerPoints.map(point=>[point.lng,point.lat])}});
  rulerPoints.forEach((point,index)=>features.push({type:'Feature',properties:{kind:'point',number:index+1},geometry:{type:'Point',coordinates:[point.lng,point.lat]}}));
  (m.getSource('ruler-data') as any).setData({type:'FeatureCollection',features});
 },[ready,rulerPoints]);
 useEffect(()=>{
  const m=map.current;if(!ready||!m||!rulerActive)return;
  const click=(event:maplibregl.MapMouseEvent)=>latest.current.onRulerPoint({lng:event.lngLat.lng,lat:event.lngLat.lat});
  const context=(event:maplibregl.MapMouseEvent)=>{event.originalEvent?.preventDefault();latest.current.onRulerFinish()};
  m.getCanvas().style.cursor='crosshair';m.on('click',click);m.on('contextmenu',context);
  return()=>{m.off('click',click);m.off('contextmenu',context);if(m.getCanvas().style.cursor==='crosshair')m.getCanvas().style.cursor=''};
 },[ready,rulerActive]);
 const segments=rulerPoints.slice(1).map((point,index)=>measureDistance(rulerPoints[index],point,rulerUnit));
 const total=segments.reduce((sum,value)=>sum+value,0);
 return <div className="map-frame"><div ref={host} className="map-canvas"/>{(rulerActive||rulerPoints.length>0)&&<div className="measure-readout" role="status" aria-live="polite"><b>{rulerActive?'Régua ativa':'Medição finalizada'}</b>{rulerActive&&<small>Clique para marcar pontos. Botão direito encerra.</small>}{segments.map((distance,index)=><div className="measure-segment" key={`${index}-${distance}`}><span>{index+1} → {index+2}</span><strong>{measureFormat(distance,rulerUnit)}</strong></div>)}<div className="measure-total"><span>Total · {rulerPoints.length} {rulerPoints.length===1?'ponto':'pontos'}</span><strong>{measureFormat(total,rulerUnit)}</strong></div></div>}<div className="map-caption">Rótulos em português · base raster física e camadas vetoriais</div></div>
}
