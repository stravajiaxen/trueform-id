/* Interactive review uses the reference, camera and geometry saved with each run. */
async function fitReview(token){
 const runs=c.history.filter(r=>r.status==="Ready"&&(r.inspection||r.reports.includes("silhouette-results.json")));
 const run=runs.find(r=>r.id===part)||runs[0];
 if(!run){
  app.insertAdjacentHTML("beforeend",'<article><h2>Fit inspector</h2><p>A completed silhouette fit supplies the reference and model layers for inspection.</p>'+link(route("studio"),"Open 3D studio","btn")+'</article>');
  return;
 }
 const path=base+run.id+"/";
 let meta;
 if(run.inspection)meta=await api(path+"inspection.json");
 else{
  const report=await api(path+"silhouette-results.json");
  meta={groups:{},views:{}};
  for(const kind of ["body","head"]){
   const entries=Object.entries(report[kind]||{});
   if(!entries.length)continue;
   meta.groups[kind]=["before","after"].map(id=>({id,label:id==="before"?"Before refinement":"After refinement",views:Object.fromEntries(entries.map(([v,m])=>[kind+"-"+v,{iou:m[id],pins:[],regions:{}}]))}));
  }
 }
 if(seq!==token)return;
 if(!Object.keys(meta.groups).length){
  app.insertAdjacentHTML("beforeend","<article><h2>Fit inspector</h2><p>This attempt has no usable silhouette views.</p></article>");
  return;
 }
 const options=rows=>rows.map(([v,label])=>'<option value="'+esc(v)+'">'+esc(label)+'</option>').join("");
 app.insertAdjacentHTML("beforeend",'<section class="fitreview"><div class="reviewhead"><h2>Fit inspector</h2><label>Fitting attempt<select id="irun">'+options(runs.map(r=>[r.id,"Fit "+(c.runs.length-c.runs.indexOf(r.id))+(r.id===c.current?" · Selected":"")]))+'</select></label></div>'+
 '<div class="reviewgrid"><div class="reviewwork"><div class="reviewbar"><label>Region<select id="igroup">'+options(Object.keys(meta.groups).map(k=>[k,k==="head"?"Head":"Body"]))+'</select></label><label>View<select id="iview"></select></label><label>Compare with<select id="ibase"></select></label><label>Display<select id="imode">'+options([["overlay","Overlay"],["split","Split wipe"],["side","Side by side"],["difference","Mask difference"],...(run.inspection?[["orbit","3D orbit"]]:[])])+'</select></label></div>'+
 '<div class="reviewframe"><canvas id="icompare" aria-label="Aligned reference and fitting stage"></canvas><canvas id="iorbit" hidden aria-label="Orbit stage geometry"></canvas></div>'+
 '<div class="reviewscrub"><label id="isliderLabel"><span id="isliderName">Model opacity</span><input id="iamount" type="range" min="0" max="100" value="55"></label><label id="ipinLabel"><input type="checkbox" id="ipins"> Landmarks</label><label id="izoomLabel">Zoom<input type="range" id="izoom" min="1" max="4" step=".1" value="1"></label><button id="ireset">Reset view</button></div><p class="hint" id="ilegend"></p></div>'+
 '<aside><h3>Fitting stage</h3><div id="istages" class="reviewstages"></div><div id="imeasures" aria-live="polite"></div><div id="icontrols"></div></aside></div></section>');
 const q=id=>document.getElementById(id);
 if(meta.observations){
  q("ipinLabel").insertAdjacentHTML("afterend",'<label><input type="checkbox" id="iobserved"> Observations</label><label><input type="checkbox" id="iedge"> Reference outline</label><label id="imirrorLabel"><input type="checkbox" id="imirror"> Mirrored rear outline</label><label><input type="checkbox" id="isource" checked> Source layer</label>');
 }
 q("ireset").insertAdjacentHTML("beforebegin",'<label id="irestLabel" hidden><input type="checkbox" id="irest"> Rest pose</label>');
 q("irun").value=run.id;q("irun").onchange=()=>go("inspect",q("irun").value);
 const canvas=q("icompare"),ctx=canvas.getContext("2d"),orbit=q("iorbit");
 const cache=new Map();let geometryPromise,stage,slot,group,layer,baseline,reference,difference;
 let currentLoad=0,pan=[0,0],drag,observer,orbitViewer;
 const imageFor=name=>{
  if(!cache.has(name)){const im=new Image();im.src=path+name;cache.set(name,im.decode().then(()=>im))}
  return cache.get(name)
 };
 const zoom=()=>Number(q("izoom").value);
 const mode=()=>q("imode").value;
 const stages=()=>meta.groups[group];
 function updateMeasures(){
  const m=stage.views[slot],regions=Object.entries(m.regions||{});
  q("imeasures").innerHTML='<h3>Measurements</h3><div class="reviewstat"><b>'+(100*m.iou).toFixed(1)+'%</b> silhouette overlap</div>'+
   (m.rms!=null?'<p>Landmark RMS · '+m.rms.toFixed(1)+' px</p>':'')+
   (m.shoulder_error_px!=null?'<p>Shoulder contour error · '+m.shoulder_error_px.toFixed(1)+' px</p>':'')+
   (m.shoulder_angle_error_deg!=null?'<p>Shoulder slope error · '+m.shoulder_angle_error_deg.toFixed(1)+'°</p>':'')+
   (regions.length?'<dl>'+regions.map(([k,v])=>'<dt>'+esc(k)+'</dt><dd>'+(100*v).toFixed(1)+'%</dd>').join("")+'</dl>':'');
  const rows=[...Object.entries(stage.controls||{}).map(([k,v])=>[k,Number(v).toFixed(2)]),
    ...Object.entries(stage.angles||{}).map(([k,v])=>[k,v.map(x=>x.toFixed(1)+"°").join(" / ")])];
  if(stage.shift?.some(x=>x))rows.push(["Root X / Y",stage.shift.map(x=>(100*x).toFixed(1)+" cm").join(" / ")]);
  q("icontrols").innerHTML=rows.length?'<details><summary>Control values ('+rows.length+')</summary><dl>'+rows.map(([k,v])=>'<dt>'+esc(k)+'</dt><dd>'+esc(v)+'</dd>').join("")+'</dl></details>':'';
  if(meta.body_review?.cycles && group==="body"){
   const review=meta.body_review;
   q("imeasures").insertAdjacentHTML("beforeend","<p>"+(review.broad_locked?"Broad fit locked":"Broad fit requires review · "+esc(review.review.join(", ")))+"</p>");
   const d=m.directional||{};
   if(review.regional_review?.length)q("imeasures").insertAdjacentHTML("beforeend","<p>Final regions to review · "+esc(review.regional_review.join(", "))+"</p>");
   if(d.limbs && Object.keys(d.limbs).length){
    const number=x=>x==null?"—":x.toFixed(1);
    q("imeasures").insertAdjacentHTML("beforeend","<details open><summary>Mean errors in source pixels</summary><table><tr><th>Region</th><th>Rows</th><th>Center</th><th>Width</th></tr>"+Object.entries(d.limbs).map(([k,r])=>"<tr><td>"+esc(k)+"</td><td>"+r.visible+"/"+r.samples+"</td><td>"+number(r.center_mae)+"</td><td>"+number(r.width_mae)+"</td></tr>").join("")+"</table></details>");
    for(const [side,g] of Object.entries(d.gaps||{}))q("imeasures").insertAdjacentHTML("beforeend","<p>Underarm gap "+esc(side)+" · "+(g.model_grid==null?"not visible":number(g.error_px)+" px "+(g.error_px<0?"(high)":g.error_px>0?"(low)":"(aligned)"))+"</p>");
   }
   for(const [side,crop] of Object.entries(d.hand_crops_grid||{})){
    const button=document.createElement("button");button.textContent="Inspect "+side+" hand";
    button.onclick=()=>{
     q("imode").value="overlay";q("ibase").value="reference";q("izoom").value="4";
     const box=canvas.getBoundingClientRect(),size=meta.views[slot];
     const scale=4*Math.min(box.width/size[0],box.height/size[1]);
     pan=[0,1].map(i=>(.5-(crop[i]+crop[i+2])/(2*d.grid[i]))*size[i]*scale);
     update()
    };
    q("imeasures").append(button);
   }
   if(d.head_error)q("imeasures").insertAdjacentHTML("beforeend","<p>Head axis error · "+d.head_error.axis.toFixed(1)+"°</p>");
   if(d.rows?.length)q("imeasures").insertAdjacentHTML("beforeend","<details><summary>Limb errors in original image pixels</summary><table><tr><th>Limb</th><th>Row</th><th>Left</th><th>Right</th><th>Center</th><th>Width</th></tr>"+d.rows.map(r=>"<tr><td>"+esc(r.limb)+"</td><td>"+r.y_grid+"</td><td>"+r.left_px.toFixed(1)+"</td><td>"+r.right_px.toFixed(1)+"</td><td>"+r.center_px.toFixed(1)+"</td><td>"+r.width_px.toFixed(1)+"</td></tr>").join("")+"</table></details>");
   if(review.mirror?.iou!=null)q("imeasures").insertAdjacentHTML("beforeend","<p>Mirrored reference overlap · "+(100*review.mirror.iou).toFixed(1)+"%</p>");
  }
  if(meta.observations)q("imeasures").insertAdjacentHTML("beforeend","<details><summary>Observation sources</summary><dl>"+Object.entries(meta.observations[slot]||{}).map(([k,p])=>"<dt>"+esc(k)+"</dt><dd>"+esc(p.source)+(p.sigma?" · ±"+p.sigma.toFixed(1)+" px":"")+"</dd>").join("")+"</dl></details>");
 }
 const offscreen=(w,h)=>{const c=document.createElement("canvas");c.width=w;c.height=h;return c};
 function oldLayer(img){
  const c=offscreen(img.width,img.height),g=c.getContext("2d");g.drawImage(img,0,0);
  const pix=g.getImageData(0,0,c.width,c.height),d=pix.data;
  for(let i=0;i<d.length;i+=4){const on=d[i+2]>150;d[i]=184;d[i+1]=204;d[i+2]=211;d[i+3]=on?255:0}
  g.putImageData(pix,0,0);return c;
 }
 async function stageImage(s){
  if(run.inspection)return imageFor("inspect-"+slot+"-"+s.id+".png");
  return oldLayer(await imageFor(slot+"-"+s.id+".png"))
 }
 function masksComparison(a,b,refMask){
  const c=offscreen(b.width,b.height),g=c.getContext("2d");
  g.drawImage(a,0,0,c.width,c.height);const first=g.getImageData(0,0,c.width,c.height).data;
  g.clearRect(0,0,c.width,c.height);g.drawImage(b,0,0);
  const result=g.getImageData(0,0,c.width,c.height),d=result.data;
  for(let i=0;i<d.length;i+=4){
   const left=refMask?first[i]>125:first[i+3]>127,right=d[i+3]>127;
   const color=left?(right?[198,211,211]:[235,147,77]):(right?[62,174,221]:[24,32,38]);
   d[i]=color[0];d[i+1]=color[1];d[i+2]=color[2];d[i+3]=255;
  }
  g.putImageData(result,0,0);return c
 }
 function draw(){
  if(!layer||!baseline||mode()==="orbit"||(mode()==="difference"&&!difference)||seq!==token)return;
  const box=canvas.getBoundingClientRect(),dpr=Math.min(2,window.devicePixelRatio||1);
  const w=Math.round(box.width*dpr),h=Math.round(box.height*dpr);
  if(!w||!h)return;
  if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h}
  ctx.setTransform(1,0,0,1,0,0);ctx.fillStyle="#182026";ctx.fillRect(0,0,w,h);
  const side=mode()==="side",area=side?w/2:w,size=meta.views[slot]||[reference.width,reference.height];
  const scale=Math.min(area/size[0],h/size[1])*zoom(),dw=size[0]*scale,dh=size[1]*scale;
  const x=(area-dw)/2+pan[0]*dpr,y=(h-dh)/2+pan[1]*dpr,amount=q("iamount").value/100;
  function pane(left,width,fn){ctx.save();ctx.beginPath();ctx.rect(left,0,width,h);ctx.clip();fn();ctx.restore()}
  const paint=(image,dx=0)=>ctx.drawImage(image,x+dx,y,dw,dh);
  const pins=stage.views[slot].pins||[],baseStage=stages().find(s=>s.id===q("ibase").value);
  function dots(at,model,offset=0){
   const index=model?1:3;ctx.fillStyle=model?"#41c8f4":"#ffad5b";ctx.strokeStyle="#162129";ctx.lineWidth=dpr;
   for(const pt of at){const px=x+offset+scale*pt[index],py=y+scale*pt[index+1];ctx.beginPath();ctx.arc(px,py,3*dpr,0,Math.PI*2);ctx.fill();ctx.stroke()}
  }
  if(mode()==="difference"){paint(difference)}
  else if(side){
   pane(0,area,()=>{paint(baseline);if(q("ipins").checked)dots(baseStage?.views[slot].pins||pins,!!baseStage)});
   pane(area,area,()=>{paint(layer,area);if(q("ipins").checked)dots(pins,true,area)});
  }else{
   if(q("isource")?.checked!==false)paint(baseline);
   if(mode()==="split"){
    pane(w*amount,w*(1-amount),()=>{ctx.fillStyle="#182026";ctx.fillRect(0,0,w,h);paint(layer)});
    ctx.fillStyle="#badbd8";ctx.fillRect(w*amount-1,0,2,h);
   }else{ctx.globalAlpha=amount;paint(layer);ctx.globalAlpha=1}
   if(q("ipins").checked){dots(baseStage?.views[slot].pins||pins,!!baseStage);dots(pins,true)}
   if(mode()==="overlay" && meta.observations){
    if(q("iedge").checked && edgeLayer)paint(edgeLayer);
    if(q("imirror").checked && mirrorLayer)paint(mirrorLayer);
    if(q("iobserved").checked){
     ctx.strokeStyle="#ffb749";ctx.lineWidth=dpr;
     for(const p of Object.values(meta.observations[slot]||{})){
      if(!p.xy)continue;
      ctx.beginPath();ctx.arc(x+scale*p.xy[0],y+scale*p.xy[1],scale*p.sigma,0,2*Math.PI);ctx.stroke();
      ctx.fillStyle="#ffb749";ctx.fillRect(x+scale*p.xy[0]-1,y+scale*p.xy[1]-1,3,3);
     }
     const d=stage.views[slot].directional;
     for(const crop of Object.values(d?.hand_crops_grid||{})){
      const [l,t,r,b]=crop,sx=dw/d.grid[0],sy=dh/d.grid[1];
      ctx.strokeRect(x+sx*l,y+sy*t,sx*(r-l),sy*(b-t));
     }
    }
   }
  }
 }
 function refreshModes(){
  const orbiting=mode()==="orbit";
  q("irestLabel").hidden=!orbiting||stage.rest_offset==null;
  canvas.hidden=orbiting;orbit.hidden=!orbiting;
  q("isliderLabel").hidden=!["overlay","split"].includes(mode());
  q("isliderName").textContent=mode()==="split"?"Wipe position":"Model opacity";
  q("ipinLabel").hidden=orbiting||mode()==="difference"||!stage.views[slot].pins?.length;
  q("izoomLabel").hidden=orbiting;q("ibase").disabled=orbiting;q("iview").disabled=orbiting;
  const desc={overlay:"Drag to pan. Orange points mark the artwork; blue points mark the model.",side:"Comparison on the left · selected stage on the right.",split:"Comparison on the left · selected stage on the right.",difference:"Orange · comparison only     Blue · selected stage only     Gray · overlap",orbit:"Drag to orbit. Scroll to zoom. Shift-drag to pan."};
  q("ilegend").textContent=mode()==="overlay"&&q("ibase").value!=="reference"?"Drag to pan. Adjust opacity to compare the two stages.":desc[mode()];
 }
 function stopOrbit(){if(orbitViewer){orbitViewer.destroy();orbitViewer=null}}
 let edgeLayer,mirrorLayer;
 async function display(){
  const load=++currentLoad;layer=null;difference=null;stopOrbit();updateMeasures();refreshModes();
  if(mode()==="orbit"){
   geometryPromise??=fetch(path+"inspection.bin").then(r=>{if(!r.ok)throw Error("Stage mesh unavailable");return r.arrayBuffer()});
   const binary=await geometryPromise;
   if(load!==currentLoad||seq!==token)return;
   const offset=q("irest").checked && stage.rest_offset!=null?stage.rest_offset:stage.offset;
   const pos=new Float32Array(binary,offset,meta.vertices*3),faces=new Uint32Array(binary,0,meta.faces*3);
   const faceNormals=new Float32Array(pos.length),bounds=[[Infinity,Infinity,Infinity],[-Infinity,-Infinity,-Infinity]];
   for(let i=0;i<pos.length;i++){const k=i%3;bounds[0][k]=Math.min(bounds[0][k],pos[i]);bounds[1][k]=Math.max(bounds[1][k],pos[i])}
   for(let i=0;i<faces.length;i+=3){
    const [a,b,c]=[faces[i]*3,faces[i+1]*3,faces[i+2]*3];
    const ab=[0,1,2].map(k=>pos[b+k]-pos[a+k]),ac=[0,1,2].map(k=>pos[c+k]-pos[a+k]),n=MeshViewer.cross(ab,ac);
    for(const v of [a,b,c])for(let k=0;k<3;k++)faceNormals[v+k]+=n[k]
   }
   const buffer=new Float32Array(faces.length*12);
   for(let i=0;i<faces.length;i++){
    const v=3*faces[i],base=12*i,n=faceNormals.subarray(v,v+3);
    buffer.set(pos.subarray(v,v+3),base);buffer.set(MeshViewer.norm(Array.from(n)),base+3);buffer[base+9+i%3]=1;
   }
   orbitViewer=new MeshViewer(orbit,{vertices:faces.length,bounds,cameras:{}},buffer.buffer);
   if(group==="head"){orbitViewer.target[2]=bounds[1][2]-.12;orbitViewer.distance=.52}
   return;
  }
  const baseId=q("ibase").value;
  const selectedSlot=slot;
  if(meta.observations){
   const hasMirror=slot==="body-front" && !!meta.views["body-back"];
   q("imirrorLabel").hidden=!hasMirror;
   const layers=await Promise.all([imageFor("inspect-"+slot+"-edge.png"),hasMirror?imageFor("inspect-"+slot+"-mirror.png"):null]);
   if(load!==currentLoad)return;
   [edgeLayer,mirrorLayer]=layers;
  }
  const raw=await imageFor(selectedSlot+".png");
  if(load!==currentLoad||seq!==token)return;
  const [a,b]=await Promise.all([baseId==="reference"?raw:stageImage(stages().find(s=>s.id===baseId)),stageImage(stage)]);
  if(load!==currentLoad||seq!==token)return;
  reference=raw;baseline=a;layer=b;
  if(mode()==="difference"){
   if(baseId==="reference"&&!run.inspection)difference=await imageFor(selectedSlot+"-"+stage.id+".png");
   else{
    const refMask=baseId==="reference";
    const target=refMask?await imageFor("inspect-"+selectedSlot+"-mask.png"):a;
    if(load!==currentLoad||seq!==token)return;
    difference=masksComparison(target,b,refMask)
   }
  }
  if(load===currentLoad)draw()
 }
 const update=()=>display().catch(e=>{if(seq===token)warn(e)});
 function stageButtons(){
  q("istages").innerHTML=stages().map(s=>'<button data-istep="'+esc(s.id)+'" aria-pressed="'+(s===stage)+'">'+esc(s.label)+'</button>').join("");
  for(const b of q("istages").querySelectorAll("button"))b.onclick=()=>{stage=stages().find(s=>s.id===b.dataset.istep);stageButtons();update()}
 }
 function region(){
  group=q("igroup").value;stage=stages().at(-1);
  if(!stage)return;
  const slots=Object.keys(stage.views);
  q("iview").innerHTML=options(slots.map(k=>[k,title(k)]));slot=slots[0];
  q("ibase").innerHTML=options([["reference","Reference artwork"],...stages().map(s=>[s.id,s.label])]);
  pan=[0,0];q("izoom").value=1;stageButtons();update()
 }
 q("igroup").onchange=region;q("iview").onchange=()=>{slot=q("iview").value;pan=[0,0];update()};
 q("ibase").onchange=q("imode").onchange=update;
 q("irest").onchange=update;
 q("iamount").oninput=q("ipins").onchange=q("izoom").oninput=draw;
 if(meta.observations)for(const id of ["isource","iedge","imirror","iobserved"])q(id).onchange=draw;
 q("ireset").onclick=()=>{pan=[0,0];q("izoom").value=1;if(mode()==="orbit")update();else draw()};
 canvas.onpointerdown=e=>{drag=[e.clientX,e.clientY];canvas.setPointerCapture(e.pointerId)};
 canvas.onpointermove=e=>{if(drag){pan[0]+=e.clientX-drag[0];pan[1]+=e.clientY-drag[1];drag=[e.clientX,e.clientY];draw()}};
 canvas.onpointerup=canvas.onpointercancel=()=>{drag=null};
 canvas.onwheel=e=>{e.preventDefault();q("izoom").value=String(Math.max(1,Math.min(4,zoom()-Math.sign(e.deltaY)*.2)));draw()};
 observer=new ResizeObserver(draw);observer.observe(canvas);
 reviewCleanup=()=>{++currentLoad;stopOrbit();observer.disconnect()};
 region();
}
