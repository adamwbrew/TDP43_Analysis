/* Display-level planning only. Scientific values are calculated by the same
 * section/bin engine from complete saved coordinates, never image interpolation. */
(function(scope){
'use strict';
const WIDTHS=[1,2,5,10,25,50,100],finite=v=>typeof v==='number'&&Number.isFinite(v);
function isViewportEvent(event,options={}){return !!event&&!options.fitting&&Object.keys(event).some(k=>k.startsWith('xaxis.')||k.startsWith('yaxis.'));}
function windowFromRanges(ranges,grid){
 if(!ranges||!Array.isArray(ranges.x)||!Array.isArray(ranges.y)||![...ranges.x,...ranges.y].every(finite))throw Error('Finite map viewport ranges are required');
 const xe=grid.x_edges,ye=grid.y_edges;
 const out={xmin:Math.max(xe[0],Math.min(...ranges.x)),xmax:Math.min(xe[xe.length-1],Math.max(...ranges.x)),ymin:Math.max(ye[0],Math.min(...ranges.y)),ymax:Math.min(ye[ye.length-1],Math.max(...ranges.y))};
 if(out.xmax<=out.xmin||out.ymax<=out.ymin)return null;return out;
}
function plan(ranges,grid,options={}){
 const window=windowFromRanges(ranges,grid);if(!window)return {active:false,outside:true,binWidth:options.baseWidth||100};
 const maxSide=options.maxSide||400,targetX=Math.max(40,Math.min(maxSide,Math.floor((options.pixelWidth||600)/1.5))),targetY=Math.max(40,Math.min(maxSide,Math.floor((options.pixelHeight||500)/1.5)));
 const baseWidth=options.baseWidth||100,choices=WIDTHS.filter(w=>w<=baseWidth),fits=(w,nx=targetX,ny=targetY)=>Math.ceil(window.xmax/w)-Math.floor(window.xmin/w)<=nx&&Math.ceil(window.ymax/w)-Math.floor(window.ymin/w)<=ny;
 let width=choices.find(w=>fits(w));if(!width)width=choices.find(w=>fits(w,maxSide,maxSide))||baseWidth;
 return {active:width<baseWidth,binWidth:width,window,requestedViewport:{x:ranges.x.slice(),y:ranges.y.slice()},pointDetail:width<=10,maxSide};
}
function detailLimit(values,signed,quantile=.98){
 const useful=values.filter(finite).map(v=>signed?Math.abs(v):v).filter(v=>v>0).sort((a,b)=>a-b);
 if(!useful.length)return 1;const p=(useful.length-1)*quantile,l=Math.floor(p),h=Math.ceil(p);return useful[l]+(p-l)*(useful[h]-useful[l])||1;
}
function createScheduler(env={}){
 const later=env.setTimeout||setTimeout,cancel=env.clearTimeout||clearTimeout,delay=env.delay===undefined?140:env.delay;
 let timer=null,version=0,pendingResolve=null;
 function cancelPending(){if(timer!==null)cancel(timer);timer=null;if(pendingResolve)pendingResolve({stale:true});pendingResolve=null;}
 return {request(value,apply){const mine=++version;cancelPending();return new Promise((resolve,reject)=>{pendingResolve=resolve;timer=later(async()=>{timer=null;pendingResolve=null;if(mine!==version){resolve({stale:true});return;}try{const result=await apply(value,()=>mine===version);resolve({stale:mine!==version,result});}catch(error){if(mine===version)reject(error);else resolve({stale:true});}},delay);});},invalidate(){version++;cancelPending();},get version(){return version;}};
}
function inside(x,y,window,globalGrid){return x>=window.xmin&&y>=window.ymin&&(x<window.xmax||(window.xmax===globalGrid.x_edges[globalGrid.x_edges.length-1]&&x<=window.xmax))&&(y<window.ymax||(window.ymax===globalGrid.y_edges[globalGrid.y_edges.length-1]&&y<=window.ymax));}
const api={WIDTHS,plan,windowFromRanges,detailLimit,createScheduler,inside,isViewportEvent};
if(typeof module==='object'&&module.exports)module.exports=api;scope.COMET_ADAPTIVE_ZOOM=api;
})(typeof window!=='undefined'?window:globalThis);
