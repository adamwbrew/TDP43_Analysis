/* Presentation only: theme changes never recalculate or recolour measurements. */
(function(scope){
'use strict';
const STORAGE_KEY='comet-spatial-theme';
const PALETTES={
 light:{surface:'#ffffff',text:'#20394b',muted:'#5c7283',border:'#d5e0e8',grid:'#e6edf2',accent:'#24649b'},
 dark:{surface:'#18232d',text:'#e4edf4',muted:'#adbfce',border:'#3a4e60',grid:'#304353',accent:'#92c4ec'}
};
function createTheme(env){
 const doc=env.document,listeners=new Set();let control=null,started=false,queue=Promise.resolve(),preference='system';
 const media=env.matchMedia?.('(prefers-color-scheme: dark)');
 try{const saved=env.localStorage?.getItem(STORAGE_KEY);if(saved==='light'||saved==='dark'||saved==='system')preference=saved;}catch(_){}
 const resolved=()=>preference==='system'?(media?.matches?'dark':'light'):preference;
 let current=resolved();
 const palette=()=>PALETTES[current];
 function font(source){return {...source,color:palette().text};}
 function colorbar(source={}){return {...source,tickfont:font(source.tickfont),title:typeof source.title==='string'?{text:source.title,font:font()}:{...source.title,font:font(source.title?.font)}};}
 function axis(source={}){const p=palette();return {...source,color:p.muted,linecolor:p.border,gridcolor:p.grid,zerolinecolor:p.border,tickfont:font(source.tickfont),title:typeof source.title==='string'?{text:source.title,font:font()}:{...source.title,font:font(source.title?.font)}};}
 function prepareLayout(source={}){
  const p=palette(),out={...source,paper_bgcolor:p.surface,font:font(source.font)};
  // Explicit plot backgrounds encode missing/coverage context in these maps.
  // Retain them, including the same grey in both themes.
  if(source.plot_bgcolor===undefined)out.plot_bgcolor=p.surface;
  if(source.title!==undefined)out.title=typeof source.title==='string'?{text:source.title,font:font()}:{...source.title,font:font(source.title?.font)};
  if(source.legend)out.legend={...source.legend,bgcolor:p.surface,bordercolor:p.border,font:font(source.legend.font),title:source.legend.title?{...source.legend.title,font:font(source.legend.title.font)}:source.legend.title};
  out.modebar={...source.modebar,bgcolor:p.surface,color:p.muted,activecolor:p.accent};
  if(source.hoverlabel)out.hoverlabel={...source.hoverlabel,bgcolor:p.surface,bordercolor:p.border,font:font(source.hoverlabel.font)};
  for(const [key,value]of Object.entries(source)){
   if(/^[xyz]axis\d*$/.test(key))out[key]=axis(value);
   else if(/^coloraxis\d*$/.test(key)&&value?.colorbar)out[key]={...value,colorbar:colorbar(value.colorbar)};
   else if(/^scene\d*$/.test(key)&&value){out[key]={...value};for(const name of ['xaxis','yaxis','zaxis'])if(value[name])out[key][name]=axis(value[name]);}
  }
  return out;
 }
 function prepareData(data){return (data||[]).map(trace=>{
  let next=trace;
  if(trace.colorbar)next={...next,colorbar:colorbar(trace.colorbar)};
  if(trace.marker?.colorbar)next={...next,marker:{...trace.marker,colorbar:colorbar(trace.marker.colorbar)}};
  return next;
 });}
 function decoratePlot(plot){if(plot?.dataset)plot.dataset.cometTheme=current;}
 function mount(){
  const slot=doc?.getElementById('theme-toggle-slot');if(!slot||control)return;
  const button=doc.createElement('button');button.type='button';button.className='comet-theme-toggle';button.setAttribute('role','switch');button.setAttribute('aria-label','Dark mode');
  const track=doc.createElement('span');track.className='comet-theme-track';track.setAttribute('aria-hidden','true');
  const knob=doc.createElement('span');knob.className='comet-theme-knob';track.appendChild(knob);
  const label=doc.createElement('span');label.className='comet-theme-label';button.appendChild(track);button.appendChild(label);slot.appendChild(button);
  control={button,label};button.addEventListener('click',()=>{setTheme(current==='dark'?'light':'dark').catch(error=>console.error('Theme display update:',error));});syncControl();
 }
 function syncControl(){if(!control)return;control.button.setAttribute('aria-checked',String(current==='dark'));control.button.title='Switch to '+(current==='dark'?'light':'dark')+' mode';control.label.textContent=current==='dark'?'Dark':'Light';}
 function applyPage(){if(doc?.documentElement){doc.documentElement.dataset.cometTheme=current;doc.documentElement.style.colorScheme=current;}mount();syncControl();}
 function retintPlot(record,plot){
  const update=async()=>{
   if(record?.suspended||plot?.isConnected===false||!plot?.data||!plot.layout)return;
   const wasFitting=record?.fitting;if(record)record.fitting=true;
   try{
    // Public Plotly updates are used; source data objects are never assigned to.
    await env.Plotly.relayout(plot,prepareLayout(plot.layout));
    for(let i=0;i<plot.data.length;i++){
     const trace=plot.data[i],patch={};
     if(trace.colorbar){patch['colorbar.tickfont.color']=palette().text;patch['colorbar.title.font.color']=palette().text;}
     if(trace.marker?.colorbar){patch['marker.colorbar.tickfont.color']=palette().text;patch['marker.colorbar.title.font.color']=palette().text;}
     if(Object.keys(patch).length)await env.Plotly.restyle(plot,patch,[i]);
    }
    decoratePlot(plot);
   }finally{if(record)record.fitting=wasFitting;}
  };
  if(!record)return update();
  const next=Promise.resolve(record.chain).catch(()=>{}).then(update);record.chain=next;return next;
 }
 async function retintExisting(){
  if(!env.Plotly)return;
  const records=env.COMET_PLOT_LIFECYCLE?.records;
  if(records){await Promise.all(Array.from(records.values(),record=>retintPlot(record,record.el)));return;}
  await Promise.all(Array.from(doc?.querySelectorAll?.('.js-plotly-plot')||[],plot=>retintPlot(null,plot)));
 }
 function setTheme(value,{persist=true,retint=true}={}){
  if(!['light','dark','system'].includes(value))return Promise.reject(Error('Theme must be light, dark or system'));
  preference=value;current=resolved();
  if(persist)try{env.localStorage?.setItem(STORAGE_KEY,value);}catch(_){}
  applyPage();for(const listener of listeners)listener(current);
  if(!retint)return Promise.resolve(current);
  queue=queue.catch(()=>{}).then(()=>retintExisting()).then(()=>current);return queue;
 }
 function subscribe(listener){listeners.add(listener);return ()=>listeners.delete(listener);}
 function init(){if(started){mount();return api;}started=true;applyPage();
  const systemChange=()=>{if(preference==='system')setTheme('system',{persist:false}).catch(error=>console.error('System theme display update:',error));};
  if(media?.addEventListener)media.addEventListener('change',systemChange);else media?.addListener?.(systemChange);
  if(doc?.readyState==='loading')doc.addEventListener('DOMContentLoaded',mount,{once:true});return api;
 }
 const api={init,prepareLayout,prepareData,decoratePlot,retintExisting,setTheme,subscribe,get mode(){return current;},get preference(){return preference;},get palette(){return palette();},get ready(){return queue;}};return api;
}
if(typeof module==='object'&&module.exports)module.exports={createTheme,PALETTES,STORAGE_KEY};
if(scope?.document)scope.COMET_UI_THEME=createTheme(scope).init();
})(typeof window!=='undefined'?window:null);
