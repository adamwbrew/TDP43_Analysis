/* Display only: exact SVG cell edges, existing colours and below-map inspection.
 * No interpolation, extra measurements or changes to scientific arrays. */
(function(scope){
'use strict';
const finite=v=>typeof v==='number'&&Number.isFinite(v), NS='http://www.w3.org/2000/svg';
function edges(values,n,start=0,step=1){
 if(Array.isArray(values)&&values.length===n+1)return values;
 if(Array.isArray(values)&&values.length===n){
  if(n===1)return [values[0]-step/2,values[0]+step/2];
  return [values[0]-(values[1]-values[0])/2,...values.slice(1).map((v,i)=>(v+values[i])/2),values[n-1]+(values[n-1]-values[n-2])/2];
 }
 if(!values)return Array.from({length:n+1},(_,i)=>start+(i-.5)*step);
 return null;
}
function rgb(c){
 if(/^#[0-9a-f]{6}$/i.test(c))return [1,3,5].map(i=>parseInt(c.slice(i,i+2),16));
 if(/^#[0-9a-f]{3}$/i.test(c))return [1,2,3].map(i=>parseInt(c[i]+c[i],16));
 const m=String(c).match(/^rgba?\(\s*([\d.]+)[, ]+([\d.]+)[, ]+([\d.]+)/i);return m?m.slice(1,4).map(Number):null;
}
function color(value,min,max,palette,reversed=false){
 let t=max>min?Math.max(0,Math.min(1,(value-min)/(max-min))):.5;if(reversed)t=1-t;
 let i=1;while(i<palette.length-1&&t>palette[i][0])i++;
 const a=palette[i-1],b=palette[i],x=rgb(a[1]),y=rgb(b[1]);if(!x||!y)return null;
 const f=b[0]===a[0]?1:(t-a[0])/(b[0]-a[0]);return '#'+x.map((v,j)=>Math.round(v+(y[j]-v)*f).toString(16).padStart(2,'0')).join('');
}
function cellPaths(trace,xa,ya,limit=200000){
 const z=trace.z;if(!Array.isArray(z)||!z.length)return null;
 const xe=edges(trace.x,z[0].length,trace.x0,trace.dx),ye=edges(trace.y,z.length,trace.y0,trace.dy);
 if(!xe||!ye||!Array.isArray(trace.colorscale)||!finite(trace.zmin)||!finite(trace.zmax))return null;
 const xmin=Math.min(...xa.range),xmax=Math.max(...xa.range),ymin=Math.min(...ya.range),ymax=Math.max(...ya.range);
 const visible=(a,b,lo,hi)=>Math.max(a,b)>lo&&Math.min(a,b)<hi;
 const rows=ye.slice(0,-1).map((_,i)=>i).filter(i=>visible(ye[i],ye[i+1],ymin,ymax));
 const cols=xe.slice(0,-1).map((_,i)=>i).filter(i=>visible(xe[i],xe[i+1],xmin,xmax));
 if(rows.length*cols.length>limit)return null;
 const groups=new Map(),fills=new Map(),px=xe.map(v=>xa.c2p(v)),py=ye.map(v=>ya.c2p(v));let cells=0;
 const number=v=>Number(v.toFixed(4));
 for(const j of rows){let run=null;
  const flush=()=>{if(!run)return;const x0=Math.min(px[run.start],px[run.end+1]),x1=Math.max(px[run.start],px[run.end+1]),y0=Math.min(py[j],py[j+1]),y1=Math.max(py[j],py[j+1]);
   const part='M'+number(x0)+','+number(y0)+'H'+number(x1)+'V'+number(y1)+'H'+number(x0)+'Z';groups.set(run.color,(groups.get(run.color)||'')+part);run=null;};
  for(const i of cols){const value=z[j][i];if(finite(value)&&!fills.has(value))fills.set(value,color(value,trace.zmin,trace.zmax,trace.colorscale,trace.reversescale));const fill=finite(value)?fills.get(value):null;
   if(finite(value)&&!fill)return null; // Unsupported palette: retain Plotly's original raster.
   if(!fill){flush();continue;}cells++;
   if(run&&run.color===fill&&run.end===i-1)run.end=i;else{flush();run={start:i,end:i,color:fill};}
  }flush();
 }
 return {groups,cells,rows:rows.length,columns:cols.length};
}
function install(env){
 const doc=env.document;
 const bindings=new WeakMap(),draws=new WeakSet(),tileCache=new WeakMap();
 const style=doc.createElement('style');style.textContent='.comet-inspection{padding:12px 18px;border-top:1px solid #d7e1e9;background:#f8fbfd;color:#36566d;font-size:12px}.comet-inspection-head{display:flex;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:8px}.comet-inspection-state{color:#63798b;font-size:11px;flex:1}.comet-inspection button{padding:5px 9px;font-size:11px}.comet-inspection-scroll{max-height:300px;overflow:auto}.comet-inspection table{width:100%;border-collapse:collapse;table-layout:fixed}.comet-inspection th,.comet-inspection td{padding:5px 8px;text-align:left;border-bottom:1px solid #e2eaf0;vertical-align:top;overflow-wrap:anywhere;white-space:normal}.comet-inspection th{width:38%;font-weight:600}.js-plotly-plot .heatmaplayer image{image-rendering:pixelated}';doc.head.appendChild(style);
 function draw(plot){
  if(!plot?._fullLayout||!plot._fullData)return;
  const hm=[...plot.querySelectorAll('.heatmaplayer > g.hm')];let index=0,total=0;
  for(const t of plot._fullData){if(t.type!=='heatmap'||t.visible===false)continue;const group=hm[index++];if(!group)continue;
   const image=group.querySelector('image'),old=group.querySelector('.comet-vector-cells');
   const xa=plot._fullLayout[(t.xaxis||'x').replace('x','xaxis')],ya=plot._fullLayout[(t.yaxis||'y').replace('y','yaxis')];
   const signature=xa&&ya?[plot.__cometCrispRevision,...xa.range,...ya.range,xa._length,ya._length,xa._offset,ya._offset,t.zmin,t.zmax,t.opacity,t.reversescale,JSON.stringify(t.colorscale)].join('|'):null,memo=tileCache.get(group);
   // afterplot, lifecycle fitting and ResizeObserver can request identical
   // drawings. Reuse only within a recorded render and unchanged axis geometry.
   if(finite(plot.__cometCrispRevision)&&memo?.trace===t&&memo.signature===signature&&memo.layer===old){total+=memo.cells;continue;}
   const paths=xa&&ya?cellPaths(t,xa,ya):null;
   if(image){image.style.imageRendering='pixelated';image.style.opacity=paths?'0':'';}
   if(!paths){old?.remove();tileCache.set(group,{trace:t,signature,layer:null,cells:0});continue;}
   const g=old||doc.createElementNS(NS,'g');g.setAttribute('class','comet-vector-cells');g.setAttribute('pointer-events','none');g.setAttribute('shape-rendering','crispEdges');g.setAttribute('data-cell-count',String(paths.cells));
   g.setAttribute('opacity',String(t.opacity??1));g.replaceChildren();
   for(const [fill,d]of paths.groups){const p=doc.createElementNS(NS,'path');p.setAttribute('fill',fill);p.setAttribute('d',d);p.setAttribute('stroke','none');g.appendChild(p);}
   if(!old)group.appendChild(g);total+=paths.cells;tileCache.set(group,{trace:t,signature,layer:g,cells:paths.cells});
  }
  plot.dataset.cometCellRenderer=total?'exact-svg':'nearest-cell-raster';plot.dataset.cometVectorCells=String(total);
 }
 function format(value,spec){if(value===null||value===undefined)return 'Undefined';if(!finite(value))return String(value);const m=String(spec||'').match(/\.(\d+)([fg])/);if(!m)return String(value);const n=Number(m[1]);return m[2]==='f'?value.toLocaleString(undefined,{minimumFractionDigits:n,maximumFractionDigits:n}):Number(value.toPrecision(n)).toString();}
 function templateText(template,point){
  const value=path=>{const m=path.match(/^(\w+)((?:\[\d+\])*)$/);if(!m)return '';let v=point[m[1]];for(const i of m[2].matchAll(/\[(\d+)\]/g))v=v?.[Number(i[1])];return v;};
  const text=String(template||'').replace(/<extra>[\s\S]*?<\/extra>/g,'').replace(/%\{([^}:]+)(?::([^}]+))?\}/g,(_,path,spec)=>format(value(path),spec)).replace(/<br\s*\/?>/gi,'\n');
  const temp=doc.createElement('div');temp.innerHTML=text;return temp.textContent.split('\n').map(s=>s.trim()).filter(Boolean);
 }
 function prepare(id,data){
  if(/^(difference-|mm-)/.test(id))return data;
  return data.map(t=>t.hoverinfo==='skip'?t:{...t,hovertemplate:null,hoverinfo:'none'});
 }
 function inspector(plot,source){
  if(/^(difference-|mm-)/.test(plot.id))return;
  const anchor=plot.closest('.comet-plot-shell')||plot;
  let panel=anchor.nextElementSibling;if(!panel?.classList.contains('comet-inspection')){panel=doc.createElement('section');panel.className='comet-inspection';panel.setAttribute('aria-label','Map measurements');anchor.after(panel);}
  panel.innerHTML='<div class="comet-inspection-head"><strong>Map details</strong><span class="comet-inspection-state">Hover to inspect · click to hold</span><button type="button" disabled>Resume hover</button></div><div class="comet-inspection-scroll"><table><tbody><tr><td>Move over a bin or an object to see its measurements here.</td></tr></tbody></table></div>';
  let pinned=false;const button=panel.querySelector('button'),status=panel.querySelector('.comet-inspection-state'),body=panel.querySelector('tbody');
  button.onclick=()=>{pinned=false;button.disabled=true;status.textContent='Hover to inspect · click to hold';};
  const show=(event,pin=false)=>{if(pinned&&!pin)return;const p=event.points?.find(v=>source[v.curveNumber]?.hoverinfo!=='skip');if(!p)return;const t=source[p.curveNumber]||{};
   let lines=templateText(t.hovertemplate,p);if(!lines.length){lines=[t.name||'Map measurement','X: '+format(p.x),'Y: '+format(p.y)];if(p.z!==undefined)lines.push('Value: '+format(p.z));}
   body.replaceChildren();for(const line of lines){const row=doc.createElement('tr'),split=line.search(/[:=]/);if(split>0&&split<80){const label=doc.createElement('th');label.scope='row';label.textContent=line.slice(0,split);row.appendChild(label);const value=doc.createElement('td');value.textContent=line.slice(split+1).trim();row.appendChild(value);}else{const td=doc.createElement('td');td.colSpan=2;td.textContent=line;row.appendChild(td);}body.appendChild(row);}
   if(pin){pinned=true;button.disabled=false;status.textContent='Selection held · resume hover to follow the pointer';}
  };
  const hover=event=>show(event),click=event=>show(event,true);
  plot.on('plotly_hover',hover);plot.on('plotly_click',click);
  return ()=>{plot.removeListener?.('plotly_hover',hover);plot.removeListener?.('plotly_click',click);};
 }
 function decorate(plot,source,kind='newPlot'){
  if(!plot?.on)return;
  // Plotly.react retains event handlers; newPlot clears them. Avoid duplicate
  // listeners after changing alignment controls or resizing an existing plot.
  if(kind==='react'&&bindings.has(plot)){const binding=bindings.get(plot);binding.source=source;binding.cleanup?.();binding.cleanup=inspector(plot,source);draw(plot);return;}
  const binding={source};bindings.set(plot,binding);draw(plot);binding.cleanup=inspector(plot,source);
  const schedule=()=>{if(draws.has(plot))return;draws.add(plot);(env.requestAnimationFrame||env.setTimeout)(()=>{draws.delete(plot);draw(plot);});};
  plot.on('plotly_relayout',schedule);plot.on('plotly_relayouting',schedule);plot.on('plotly_afterplot',schedule);
 }
 return {draw,prepare,decorate,templateText};
}
const api={edges,rgb,color,cellPaths,install};if(typeof module==='object'&&module.exports)module.exports=api;
if(scope?.document)scope.COMET_CRISP_MAPS=install(scope);
})(typeof window!=='undefined'?window:null);
