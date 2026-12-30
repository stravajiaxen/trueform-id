"use strict";
const $=q=>document.querySelector(q), app=$("#app");
let reviewCleanup;
let c, base, page, part, viewer, timer, notice, seq=0, pending=Promise.resolve();
const esc=v=>String(v).replace(/[&<>"']/g,ch=>"&#"+ch.charCodeAt(0)+";");
const title=k=>k.replace("armor-","Armored · ").replace("body-","Unarmored · ").replace("head-","Head · ").replace("right","right side");
const busy=r=>["Running","Queued"].includes(r?.status);
function state(x){
 const r=x.history[0];
 if(busy(r))return r.stage;
 if(r&&r.status!=="Ready")return r.status;
 if(r&&x.current!==r.id)return "Ready for review";
 return x.current?"Model ready":x.missing.length?"Preparing references":"Ready to fit";
}
function warn(e){
 $("#toast").textContent=e.message||e;clearTimeout(notice);
 notice=setTimeout(()=>$("#toast").textContent="",6500)
}
async function api(path,body){
 const r=await fetch(path,body===undefined?{}:{method:"POST",headers:{"X-Trueform":"1"},body});
 const data=await r.json();if(!r.ok)throw Error(data.error);return data
}
const post=(k,data)=>api(base+k,JSON.stringify(data));
const route=(section,v="")=>"#"+c.id+"/"+section+(v?"/"+v:"");
function go(section,v){const dest=route(section,v);if(dest===location.hash)render();else location.hash=dest}
const btn=(id,text,cls="")=>'<button id="'+id+'" class="'+cls+'">'+text+'</button>';
const link=(href,text,cls="")=>'<a class="'+cls+'" href="'+href+'">'+text+'</a>';
function bind(id,fn){
 const el=$("#"+id);if(!el)return;
 el.onclick=async()=>{el.disabled=true;try{await fn()}catch(e){warn(e)}finally{el.disabled=false}}
}
function cover(x){
 const k=["head-front","body-front",...x.images].find(k=>x.images.includes(k));
 return k?'<img alt="Character artwork" src="/c/'+x.id+'/'+k+'.png">':esc(x.name[0])
}
function library(chars){
 const summary=x=>x.demo?"Original studies":x.refined?"Prepared replay":x.packed?"Landmark fit":"";
 const card=x=>link("#"+x.id+"/sheet",
   '<div class="portrait">'+cover(x)+'</div><div class="pad"><small>'+state(x)+'</small><h2>'+esc(x.name)+'</h2>'+
   (summary(x)?'<p>'+summary(x)+'</p>':"")+
   '<span class="sub">'+x.images.length+' references · '+x.history.length+(x.history.length===1?' fit':' fits')+'</span></div>',"card");
 app.innerHTML='<div class="line spread"><div><small>Collection / '+String(chars.length).padStart(2,"0")+'</small><h1>My characters</h1></div><div class="line">'+btn("import","Import ZIP")+btn("add","+ New character","primary")+'</div></div><div class="cards">'+chars.map(card).join("")+btn("blank","＋ New character","blank")+'</div><input type="file" hidden id="zip" accept=".zip">';
 for(const k of ["add","blank"])bind(k,()=>$("#new").showModal());
 bind("import",()=>$("#zip").click());
 $("#zip").onchange=async e=>{
  const file=e.target.files[0];if(!file)return;
  const action=$("#import");
  action.disabled=true;action.textContent="Importing…";
  try{c=await api("/import",file);go(c.missing.length?"refs":"studio")}
  catch(err){warn(err);e.target.value=""}
  finally{action.disabled=false;action.textContent="Import ZIP"}
 };
}
function split(left,right){
 app.insertAdjacentHTML("beforeend",'<div class="split"><div>'+left+'</div><aside>'+right+'</aside></div>')
}
const zipLink=()=>'<a href="'+base+'inputs.zip" download="character.zip">Download input ZIP ↓</a>';
const featureNames={ears:"Pointed ears",tusks:"Tusks",beard:"Beard"};
function featurePanel(selected={}){
 return '<fieldset><legend>Optional features</legend>'+Object.entries(featureNames).map(([k,v])=>
  '<label><input type="checkbox" data-feature="'+k+'" '+(selected[k]?"checked":"")+'>'+v+'</label>'
 ).join("")+'<p class="hint">Each selection adds front and profile landmarks. Changes apply to the next fit.</p></fieldset>';
}
function choices(container){
 return Object.fromEntries([...container.querySelectorAll("[data-feature]")].map(el=>[el.dataset.feature,el.checked]))
}
$("#create .line").insertAdjacentHTML("beforebegin",featurePanel());
function sheet(){
 const ready=c.history.length||!c.missing.length||c.approved;
 const profile=/^https:\/\/(www\.)?dndbeyond\.com\/characters\/\d+\/?$/.test(c.profile);
 split('<div class="stage">'+(c.current?'<canvas></canvas>':c.demo?'<img src="'+base+'preview.png" alt="Approved Zoth render">':c.images.length?cover(c):"<p>Add artwork to begin.</p>")+'</div>',
 '<small>'+state(c)+'</small><h2>'+(c.current?"Unarmored model":c.demo?"Approved study":"Character sheet")+'</h2><p>'+c.images.length+' of 9 views · '+c.runs.length+' fits</p><p>'+(c.missing.length?"Next · "+title(c.missing[0]):"Required views ready.")+'</p>'+btn("next",ready?"Open studio":"Add references","primary")+'<hr><label>Name<input id="name" value="'+esc(c.name)+'"></label><label>D&amp;D Beyond profile<input id="profile" placeholder="Character URL" value="'+esc(c.profile)+'"></label><div class="line">'+btn("save","Save details")+(profile?link(c.profile,"Open profile ↗"):"")+'</div><hr>'+zipLink());
 bind("next",()=>go(ready?"studio":"refs",c.current||(c.approved?"approved":"")));
 $("#profile").parentElement.insertAdjacentHTML("afterend",featurePanel(c.features)+(c.packed?
  '<fieldset><label><input id="saved" type="checkbox" '+(c.use_saved?"checked":"")+'>Use saved refinements</label><p class="hint">Reapply the ZIP’s sculpt and texture after fitting the body. Turn off to estimate from landmarks instead.</p></fieldset>':""));
 bind("save",async()=>{await post("edit",{features:choices($("aside")),use_saved:$("#saved")?.checked,name:$("#name").value,profile:$("#profile").value});await render();warn("Saved")});
 if(c.current)mesh(c.current)
}
function slot(k){
 const has=c.images.includes(k);
 const action=k==="head-back"?"View reference":c.missing.includes(k)?"Mark points":"Review points";
 return '<div><label class="drop">'+(has?'<img src="'+base+k+'.png" alt="'+k+'">':'<span class="plus">+</span>')+title(k).split(" · ")[1]+'<input data-slot="'+k+'" type="file" accept="image/png,image/jpeg,image/webp"></label>'+(has?link(route("refs",k),action+" →","btn tool"):"")+'</div>'
}
function refs(){
 const groups=["body","head","armor"].map((kind,i)=>'<h3>'+["Unarmored body","Head close-ups","Armored body · optional"][i]+'</h3><div class="slots">'+Object.keys(c.labels).filter(k=>k.startsWith(kind)).map(slot).join("")+'</div>').join("");
 const pairs=["front","right","back"].filter(v=>["body","armor"].every(k=>c.images.includes(k+"-"+v)));
 const selected=Object.keys(featureNames).filter(k=>c.features[k]).map(k=>featureNames[k]);

 split((selected.length?'<p>'+selected.join(" · ")+' &nbsp; '+link(route("sheet"),"Edit features →","active")+'</p>':"")+groups,'<small>Input checklist</small><h2>'+(5-c.missing.length)+' of 5 ready</h2><p>'+(c.automatic?'Start fitting to detect body and face points locally. You can add or correct points yourself.':'Place points on each required view, or install local detection as described in the studio setup.')+' Use the character’s right profile with the nose facing right.</p><p>R and L refer to the character. Outline edges use image left and right.</p><p>Armor has independent framing and never changes anatomy.</p><div class="links">'+pairs.map(v=>link(route("refs","align-"+v),"Check "+v+" alignment →")).join("")+'</div><hr><p class="hint">PNG, JPEG or WebP. Click to replace. Replacing an anatomy image removes saved refinements from the draft. Changing a body image also clears its prepared outlines.</p>'+btn("next",c.missing.length?"Prepare "+title(c.missing[0]):"Open studio","primary")+'<hr>'+zipLink());
 document.querySelectorAll("[data-slot]").forEach(input=>input.onchange=async()=>{
  try{await api(base+input.dataset.slot,input.files[0]);await render()}catch(e){warn(e)}
 });
 bind("next",()=>{const k=c.missing[0];if(!k)go("studio");else if(c.images.includes(k))go("refs",k);else $('[data-slot="'+k+'"]').click()})
}
function editor(k){
 const list=c.labels[k].slice(),p=c.marks[k]??={};
 const suggested=c.suggestions?.[k]||{};
 const effective=key=>p[key]||suggested[key];
 const required=list.length;
 if(!k.startsWith("head"))for(const label of ["ear","floor","wrist.R"])if(!list.includes(label))list.push(label);
 split('<div class="stage"><div class="picture"><img id="target" alt="Select a reference point" src="'+base+k+'.png"><div id="dots"></div></div></div>',
 '<small>'+title(k)+'</small><h2>Place landmarks</h2><p>Choose a label and click its position. Your point overrides the automatic suggestion. Clear it to use the suggestion again. R and L follow the subject. Use bare skin away from shadows for the color sample.</p><select id="label"></select><div class="line">'+btn("prev","Previous")+btn("undo","Clear point")+'</div><hr><p id="count"></p>'+btn("done","Save and return","primary")+'<p class="hint">For armor comparison mark the same ear, crown, right wrist and floor in both views.</p>');
 const select=$("#label"),img=$("#target");
 if(c.refined&&!k.startsWith("armor"))$("aside").insertAdjacentHTML("beforeend",'<p>Editing a fit point switches the next run to landmark fitting. Restore saved refinements on the character sheet.</p>');
 function show(i){
  select.innerHTML=list.map((key,j)=>'<option>'+(p[key]?"✓ ":suggested[key]?"Auto · ":"")+(j+1)+'. '+key+(j>=required?" · optional":"")+'</option>').join("");
  select.selectedIndex=Math.max(0,i);
  $("#dots").innerHTML=list.map((key,j)=>effective(key)?'<span class="dot '+(j===i?"now":"")+'" style="left:'+100*effective(key)[0]/img.naturalWidth+'%;top:'+100*effective(key)[1]/img.naturalHeight+'%">'+(j+1)+'</span>':"").join("");
  $("#count").textContent=list.filter(key=>effective(key)).length+" / "+list.length+" points"
 }
 const first=()=>Math.max(0,list.findIndex(key=>!effective(key)));
 function save(){
  const body=JSON.stringify({marks:c.marks}),url=base+"edit";
  pending=pending.catch(()=>{}).then(()=>api(url,body));pending.catch(warn)
 }
 img.onload=()=>show(first());show(first());
 img.onclick=e=>{
  const i=select.selectedIndex,key=list[i],old=p[key]||[],box=img.getBoundingClientRect();
  p[key]=[(e.clientX-box.left)*img.naturalWidth/box.width,(e.clientY-box.top)*img.naturalHeight/box.height,...old.slice(2)];
  save();const j=list.findIndex((key,j)=>j>i&&!effective(key));show(j<0?first():j)
 };
 select.onchange=()=>show(select.selectedIndex);
 bind("prev",()=>show(select.selectedIndex-1));
 bind("undo",()=>{delete p[list[select.selectedIndex]];save();show(select.selectedIndex)});
 bind("done",async()=>{await pending;go("refs")})
}
function alignment(v){
 const b="body-"+v,a="armor-"+v;
 if(![a,b].every(k=>c.images.includes(k)))return refs();
 const x=c.marks[b]||{},y=c.marks[a]||{},span=p=>p.ear?.[1]-p.crown?.[1];
 split('<div class="stage"><canvas id="compare"></canvas></div>','<small>Framing · '+v+'</small><h2>Check alignment</h2><p>Mark crown and the same ear in both images. The overlay aligns crowns and scales from the vertical ear distance. Wrist and floor offsets are independent checks.</p><div class="links">'+link(route("refs",b),"Mark body →")+link(route("refs",a),"Mark armor →")+'</div><hr><label>Armor opacity<input type="range" id="alpha" value="50"></label><p id="delta"></p><p>Preview only. Original artwork and fitted anatomy stay unchanged.</p>');
 const canvas=$("#compare"),ctx=canvas.getContext("2d"),images=[b,a].map(k=>{const i=new Image();i.src=base+k+".png";return i});
 function draw(){
  const [body,armor]=images;
  canvas.width=body.width;canvas.height=body.height;canvas.style.objectFit="contain";
  ctx.drawImage(body,0,0);
  if(!(span(x)>5&&span(y)>5))return;
  const s=span(x)/span(y),dx=x.crown[0]-s*y.crown[0],dy=x.crown[1]-s*y.crown[1];
  ctx.globalAlpha=$("#alpha").value/100;ctx.drawImage(armor,dx,dy,armor.width*s,armor.height*s);
  $("#delta").textContent=["ear","wrist.R","floor"].filter(k=>x[k]&&y[k]).map(k=>k+" Δx,y "+Math.round(y[k][0]*s+dx-x[k][0])+", "+Math.round(y[k][1]*s+dy-x[k][1])+" px").join(" · ")
 }
 $("#alpha").oninput=draw;Promise.all(images.map(i=>i.decode())).then(draw).catch(warn)
}
async function mesh(id){
 const token=seq;
 try{
  const path=base+id+"/mesh.";
  const meta=await api(path+"json"),data=await(await fetch(path+"bin")).arrayBuffer();
  let atlas=null;
  if(meta.texture){
   const response=await fetch(path+"uv");
   if(response.ok){
    const image=new Image();image.src=base+id+"/reference-color.png";
    const [uv]=await Promise.all([response.arrayBuffer(),image.decode()]);
    atlas={uv,image};
   }else{
    warn("Showing vertex colors. The full-resolution texture is unavailable in this preview.");
   }
  }
  if(token!==seq)return;
  viewer=new MeshViewer($("canvas"),meta,data,atlas);viewer.shade="material";viewer.preset("front");
  for(const k of ["front","side","back","orbit"])bind(k,()=>viewer.preset(k));
  bind("wire",()=>viewer.shade=viewer.shade==="wire"?"material":"wire");
  bind("clay",()=>viewer.shade=viewer.shade==="clay"?"material":"clay");
  if($("#loading"))$("#loading").remove()
 }catch(e){warn(e)}
}
async function diagnostics(path,r,token){
 const macros=await api(path+"macro-results.json"), data=macros.stages.macro_2;
 const head=r.reports.includes("head-results.json")?await api(path+"head-results.json"):null;
 if(token!==seq)return;
 const params=macros.macro_names.map(name=>'<div><b>'+name+'</b> '+data.macros[name].toFixed(3)+'<progress value="'+data.macros[name]+'"></progress></div>').join("");
 const errors=Object.entries(data.outline_width_mae_px).map(([key,val])=>key+" "+val.toFixed(1)+" px").join(" · ");
 const detail=r.reports.includes("refinement-results.json")?await api(path+"refinement-results.json"):null;
 if(token!==seq)return;
 const detected=r.reports.includes("detection-results.json")?await api(path+"detection-results.json"):null;
 if(token!==seq)return;
 const notes=detected?Object.entries(detected.notes).flatMap(([slot,lines])=>lines.map(line=>'<p>'+esc(title(slot))+' · '+esc(line)+'</p>')).join(""):"";
 const silhouette=r.reports.includes("silhouette-results.json")?await api(path+"silhouette-results.json"):null;
 const texture=r.reports.includes("texture-results.json")?await api(path+"texture-results.json"):null;
 if(token!==seq)return;
 const maskTable=silhouette?'<h3>Silhouette overlap</h3><p>Intersection divided by union in the same camera. Orange is reference only, blue is model only.</p>'+
  ["body","head"].flatMap(kind=>Object.entries(silhouette[kind]||{}).map(([v,m])=>'<p>'+esc(title(kind+"-"+v))+' · '+(100*m.before).toFixed(1)+'% → '+(100*m.after).toFixed(1)+'%'+
   (m.silhouette_only?'<br>Outline-only head pass '+(100*m.silhouette_only.iou).toFixed(1)+'% · facial point RMS '+m.silhouette_only.landmark_rms_px.toFixed(1)+' px → '+m.landmark_rms_px.toFixed(1)+' px with feature fitting':"")+
   (texture?' · '+["before","after"].map(stage=>'<a target="_blank" href="'+path+kind+'-'+v+'-'+stage+'.png">'+stage+'</a>').join(" / "):"")+'</p>')).join(""):"";
 const atlas=texture?'<h3>Reference projection</h3><p>'+Math.round(100*texture.direct_coverage)+'% of occupied UV texels have direct coverage. <a target="_blank" href="'+path+'reference-color.png">Open texture</a></p>':"";
 const geometry=head&&head.new_crossings!==undefined?'<p>'+head.new_crossings+" new crossings · "+head.normal_reversals+" reversed normals · "+head.protected_max_delta.toPrecision(2)+" maximum protected vertex change</p>":"";
 const result=detail?'<h3>Refinement replay</h3><p>'+Object.entries(featureNames).map(([k,v])=>v+" "+(detail.features[k]?"on":"off")).join(" · ")+'</p><p>'+detail.strands.toLocaleString()+' strands · '+detail.attachments.length+' attachments · '+detail.base_max_error+' maximum body control change</p>':head?'<h3>Head fit</h3><p>Objective '+head.costs[0].toFixed(2)+" → "+head.costs.at(-1).toFixed(2)+'</p>'+geometry+'<details><summary>Fitted controls</summary>'+Object.entries(head.controls).map(([k,v])=>esc(k)+" "+v.toFixed(3)).join("<br>")+"</details>":"";
 $(".links h2").insertAdjacentHTML("afterend",'<h3>Fitted build</h3><div class="params">'+params+'</div><p>Mean outline width error after macros<br>'+errors+'</p>'+result+maskTable+atlas+(notes?'<h3>Detection notes</h3>'+notes:"")+'<hr><h3>Run files</h3>');
}
function progressSteps(r){
 if(r.stage==="Detecting reference features")return '<p>Measuring outlines and running the local face and pose models…</p>';
 if(["Extracting full silhouettes","Full body silhouette fit","Projecting reference color","Packing reference texture"].includes(r.stage))
  return '<p>'+esc(r.stage)+'…</p>';
 const stages=["Cameras and shared pose","Finger articulation","Global proportions","Segment lengths",
   "Torso","Waist","Arms","Legs","Joint reconciliation","Feet","Shoulders, hands and editable facial controls",
   "Head proportions and color","Preparing 3D preview"];
 const step=Math.max(0,stages.indexOf(r.stage));
 const groups=[["Camera alignment and pose",0],["Build and proportions",2],["Regional body fit",4],
   ["Head, features and skin",10],["3D preview",12]];
 return '<ol class="steps">'+groups.filter(([,k])=>k!==4||r.regional).map(([label,k],i)=>{
  const end=groups.find(g=>g[1]>k)?.[1]||99;
  const done=step>=end,active=step>=k&&!done&&r.status==="Running";
  return '<li class="'+(active?'active':'')+'">'+(done?"✓ ":active?"● ":"○ ")+label+'</li>'
 }).join("")+'</ol>';
}
function studio(advanced){
 const original=part==="approved"&&c.approved;
 const r=original?{id:"approved",status:"Ready"}:c.history.find(x=>x.id===part)||c.history[0];
 const path=r?base+r.id+"/":"";
 const history='<h3>Fitting history</h3>'+(c.approved?link(route("studio","approved"),"Approved Zoth · original study","active"):"")+c.history.map((x,i)=>'<div class="line">'+link(route(page,x.id),"Fit "+(c.history.length-i)+" · "+x.status+(x.id===c.current?" · Current":""),x===r?"active":"")+'</div>').join("");
 const side='<small>'+(original?"Original study":state(c))+'</small><h2>Unarmored fit</h2><p>'+(original?"Approved olive model · Study 08 C. A new fit starts from the neutral rig.":c.refined?"Prepared replay · fits the body, then applies saved sculpt controls, attachments and skin.":(c.regional?"Regional measurements supplied":"Basic fit · pose, build and segment lengths")+" · two-view head fit")+'</p><p class="hint">Review each candidate. Change optional features on the character sheet.</p>'+(c.missing.length?link(route("refs"),"Prepare references","btn"):busy(c.history[0])?'<progress></progress>':btn("fit","Start fitting","primary"))+'<hr>'+history;
 let content="";
 if(advanced){
  const studies=["Body-First Study 01 - Camera and Pose","Texture Study 02","Head Review 07 - Anatomy Refinement"];
  content='<article class="links"><small>Advanced</small><h2>Evidence and diagnostics</h2>'+(r&&!original?'<p>'+r.status+' · '+r.stage+'</p>'+["character.json","landmarks.json","appearance.json",...r.reports,"run.log"].map(n=>'<a target="_blank" href="'+path+n+'">'+n+' ↗</a>').join("")+'<pre class="log" id="log">Reading log…</pre>':"<p>Select a fit for its inputs and reports.</p>")+(c.demo?'<hr><h3>Original studies · Zoth Inspector</h3>'+studies.map(n=>'<a target="_blank" href="http://127.0.0.1:8765/?study='+encodeURIComponent(n)+'">'+n+(n.includes("07")?" · benchmark":"")+' ↗</a>').join(""):"")+'</article>'
 }else if(r?.status==="Ready"){
  content='<div class="line tools">'+(!original&&r.reports.includes("silhouette-results.json")?link(route("inspect",r.id),"Inspect fit","btn tool"):"")+["front","side","back","orbit","clay","wire"].map(k=>btn(k,k,"tool")).join("")+'<a class="btn tool" download href="'+path+'Character.blend">Blender ↓</a>'+(original?"":r.id===c.current?"Current model":btn("accept","Use this model","primary"))+'</div><div class="stage"><p id="loading">Loading geometry…</p><canvas></canvas></div>'
 }else{
  content='<div class="stage">'+(c.images.includes("body-front")?'<img alt="Unarmored reference" src="'+base+'body-front.png">':"<p>Waiting for artwork</p>")+'</div><div class="line pad">'+(r?r.status+" · "+r.stage+link(route("advanced",r.id),"View log","btn"):"Input preview")+'</div>'
 }
 split(content,side);
 if(busy(c.history[0]))$("aside progress")?.insertAdjacentHTML("afterend",progressSteps(c.history[0]));
 if(c.packed&&!c.refined)$("aside h2").insertAdjacentHTML("afterend",'<p class="hint">Using landmarks. Saved refinements are off or missing a selected feature.</p>');
 if($("#log")&&r.reports.includes("macro-results.json"))diagnostics(path,r,seq).catch(warn);
 if($("#log"))fetch(path+"run.log").then(x=>x.ok?x.text():"Waiting for Blender").then(t=>{if($("#log"))$("#log").textContent=t.slice(-2500)});
 if(!advanced&&r?.status==="Ready")mesh(r.id);
 bind("fit",async()=>{
  const action=$("#fit"),token=seq;
  action.textContent="Preparing inputs…";
  try{const doc=await post("fit",{});if(seq===token)go("studio",doc.runs[0])}
  finally{action.textContent="Start fitting"}
 });
 bind("accept",async()=>{await post("accept",{run:r.id});go("sheet")})
}
async function render(){
 const token=++seq;reviewCleanup?.();reviewCleanup=null;clearTimeout(timer);viewer?.destroy();viewer=null;
 try{
  await pending.catch(()=>{});
  const chars=await api("/characters");if(token!==seq)return;
  const [id,section,v]=location.hash.slice(1).split("/");
  c=chars.find(x=>x.id===id);page=section;part=v;
  if(!c)return library(chars);
  base="/c/"+id+"/";
  app.innerHTML='<small>Character / '+state(c)+'</small><h1>'+esc(c.name)+'</h1><nav>'+Object.entries({sheet:"Character sheet",refs:"References",studio:"3D studio",inspect:"Fit inspector",advanced:"Advanced"}).map(([k,t])=>link(route(k,["advanced","studio","inspect"].includes(k)&&c.runs.includes(part)?part:""),t,page===k?"active":"")).join("")+'</nav>';
  if(page==="refs"&&part==="head-back"&&c.images.includes(part))split('<div class="stage"><img alt="Rear head reference" src="'+base+'head-back.png"></div>','<h2>Rear head reference</h2>'+link(route("refs"),"Back to references"));
  else if(page==="refs")part?.startsWith("align-")?alignment(part.slice(6)):c.images.includes(part)?editor(part):refs();
  else if(page==="inspect")await fitReview(token);
  else if(["studio","advanced"].includes(page)){studio(page==="advanced");if(busy(c.history[0]))timer=setTimeout(render,6000)}
  else sheet()
 }catch(e){warn(e)}
}
$("#cancel").onclick=()=>$("#new").close();
$("#create").onsubmit=async e=>{e.preventDefault();try{c=await api("/new",e.target.elements.name.value);
 c=await api("/c/"+c.id+"/edit",JSON.stringify({features:choices(e.target)}));
 $("#new").close();e.target.reset();go("refs")}catch(e){warn(e)}};
window.onhashchange=render;render();
