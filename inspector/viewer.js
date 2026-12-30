"use strict";
class MeshViewer{
 constructor(canvas,meta,buffer,atlas=null){
  this.canvas=canvas;this.meta=meta;this.gl=canvas.getContext("webgl2",{antialias:true});if(!this.gl)throw Error("WebGL 2 is unavailable in this browser.");
  if(buffer.byteLength!==meta.vertices*48)throw Error("Mesh buffer size does not match metadata.");
  const gl=this.gl;
  const vert=`#version 300 es
  precision highp float;
  layout(location=0) in vec3 pos;layout(location=1) in vec3 normal;layout(location=2) in vec3 color;layout(location=3) in vec3 bary;
  layout(location=4) in vec2 uv;out vec2 texcoord;uniform mat4 vp;out vec3 N;out vec3 C;out vec3 B;void main(){gl_Position=vp*vec4(pos,1.);texcoord=uv;N=normal;C=color;B=bary;}`;
  const frag=`#version 300 es
  precision highp float;
  in vec2 texcoord;uniform sampler2D atlasMap;uniform bool textured;in vec3 N;in vec3 C;in vec3 B;uniform int shading;uniform vec3 lightDir;uniform vec3 viewDir;uniform float intensity;out vec4 outColor;
  void main(){vec3 n=normalize(N);if(!gl_FrontFacing)n=-n;float diffuse=max(dot(n,normalize(lightDir)),0.);float fill=max(dot(n,normalize(vec3(-.5,.4,.7))),0.);float rim=pow(1.-abs(dot(n,normalize(viewDir))),3.);vec3 base=shading==1?pow(max(C,vec3(.001)),vec3(.4545)):vec3(.65,.69,.72);if(shading==1&&textured&&texcoord.x>=0.)base=texture(atlasMap,texcoord).rgb;vec3 result=base*(.38+diffuse*(.35+intensity*.5)+fill*.12)+rim*.08;if(shading==2){vec3 a=smoothstep(vec3(0.),fwidth(B)*1.3,B);float edge=1.-min(min(a.x,a.y),a.z);result=mix(vec3(.11,.15,.19),vec3(.66,.91,.86),edge);}outColor=vec4(result,1.);}`;
  const compile=(type,src)=>{let s=gl.createShader(type);gl.shaderSource(s,src);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));return s};
  let vs=compile(gl.VERTEX_SHADER,vert),fs=compile(gl.FRAGMENT_SHADER,frag);this.program=gl.createProgram();gl.attachShader(this.program,vs);gl.attachShader(this.program,fs);gl.linkProgram(this.program);gl.deleteShader(vs);gl.deleteShader(fs);if(!gl.getProgramParameter(this.program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(this.program));gl.useProgram(this.program);
  this.buffer=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,this.buffer);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(buffer),gl.STATIC_DRAW);for(let i=0;i<4;i++){gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,3,gl.FLOAT,false,48,i*12)}this.u={};for(let k of ["vp","shading","lightDir","viewDir","intensity"])this.u[k]=gl.getUniformLocation(this.program,k);
  this.texture=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,this.texture);
  if(atlas){
   if(atlas.uv.byteLength!==meta.vertices*8)throw Error("Invalid texture coordinates");
   this.texcoords=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,this.texcoords);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(atlas.uv),gl.STATIC_DRAW);
   gl.enableVertexAttribArray(4);gl.vertexAttribPointer(4,2,gl.FLOAT,false,8,0);
   gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);
   gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,atlas.image);
   gl.generateMipmap(gl.TEXTURE_2D);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
  }else{
   gl.disableVertexAttribArray(4);
   gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array([255,255,255,255]));
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
  }
  gl.uniform1i(gl.getUniformLocation(this.program,"textured"),atlas?1:0);
  gl.enable(gl.DEPTH_TEST);gl.clearColor(.105,.137,.172,1);
  this.shade="clay";this.projection="perspective";this.light=.55;this.reset();this.drag=null;
  this.onDown=e=>{canvas.setPointerCapture(e.pointerId);this.drag=[e.clientX,e.clientY,e.shiftKey||e.button===2||e.button===1];if(this.exact)this.fromExact()};
  this.onMove=e=>{if(!this.drag)return;let dx=e.clientX-this.drag[0],dy=e.clientY-this.drag[1];if(this.drag[2]){let basis=this.basis();this.target=MeshViewer.add(this.target,MeshViewer.scale(basis.right,-dx*this.distance*.0018));this.target=MeshViewer.add(this.target,MeshViewer.scale(basis.up,dy*this.distance*.0018))}else{this.yaw-=dx*.008;this.pitch=Math.max(-1.55,Math.min(1.55,this.pitch+dy*.008))}this.drag[0]=e.clientX;this.drag[1]=e.clientY};
  this.onUp=()=>this.drag=null;this.onWheel=e=>{e.preventDefault();if(this.exact)this.fromExact();this.distance=Math.max(this.radius*.05,Math.min(this.radius*30,this.distance*Math.exp(e.deltaY*.001)));};this.onContext=e=>e.preventDefault();
  canvas.addEventListener("pointerdown",this.onDown);canvas.addEventListener("pointermove",this.onMove);canvas.addEventListener("pointerup",this.onUp);canvas.addEventListener("pointercancel",this.onUp);canvas.addEventListener("wheel",this.onWheel,{passive:false});canvas.addEventListener("contextmenu",this.onContext);
  this.render=this.render.bind(this);this.frame=requestAnimationFrame(this.render)
 }
 static add(a,b){return a.map((v,i)=>v+b[i])}static sub(a,b){return a.map((v,i)=>v-b[i])}static scale(a,s){return a.map(v=>v*s)}static dot(a,b){return a.reduce((n,v,i)=>n+v*b[i],0)}static cross(a,b){return[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]}static norm(a){return this.scale(a,1/(Math.hypot(...a)||1))}
 static mult(a,b){let c=[];for(let j=0;j<4;j++)for(let i=0;i<4;i++)c[i+j*4]=a[i]*b[j*4]+a[i+4]*b[j*4+1]+a[i+8]*b[j*4+2]+a[i+12]*b[j*4+3];return c}
 static look(eye,target,up){let z=this.norm(this.sub(eye,target)),x=this.norm(this.cross(up,z)),y=this.cross(z,x);return [x[0],y[0],z[0],0,x[1],y[1],z[1],0,x[2],y[2],z[2],0,-this.dot(x,eye),-this.dot(y,eye),-this.dot(z,eye),1]}
 reset(){let [lo,hi]=this.meta.bounds;this.target=lo.map((v,i)=>(v+hi[i])/2);this.radius=Math.max(.001,Math.hypot(...hi.map((v,i)=>v-lo[i]))/2);this.distance=this.radius*2.7;this.yaw=-.25;this.pitch=.08;this.exact=null;
 // A calibrated front camera frames the intended head even if the model extends below the crop.
 // Use its optical center and scale as the initial framing when available.
 let c=this.meta.cameras.front;if(c){let v=c.view,p=c.projection,forward=[-v[2],-v[6],-v[10]],right=[v[0],v[4],v[8]],up=[v[1],v[5],v[9]],d=((this.target[0]-c.eye[0])*forward[0]+(this.target[1]-c.eye[1])*forward[1])/(forward[0]**2+forward[1]**2||1);
 this.target=MeshViewer.add(c.eye,MeshViewer.scale(forward,d));if(c.type==="ORTHO"){this.target=MeshViewer.add(this.target,MeshViewer.scale(right,-p[12]/p[0]));this.target=MeshViewer.add(this.target,MeshViewer.scale(up,-p[13]/p[5]));this.distance=Math.abs(1/p[5])*2.75}}
 }
 frameAll(){let [lo,hi]=this.meta.bounds;this.target=lo.map((v,i)=>(v+hi[i])/2);this.distance=this.radius*2.9;this.exact=null;}
 basis(){let z=[Math.sin(this.yaw)*Math.cos(this.pitch),-Math.cos(this.yaw)*Math.cos(this.pitch),Math.sin(this.pitch)],right=MeshViewer.norm(MeshViewer.cross([0,0,1],z)),up=MeshViewer.cross(z,right);return{z,right,up}}
 fromExact(){let c=this.exact;this.exact=null;if(!c)return;let z=[c.view[2],c.view[6],c.view[10]];this.yaw=Math.atan2(z[0],-z[1]);this.pitch=Math.asin(z[2]);this.projection=c.type==="ORTHO"?"ortho":"perspective";if(c.type==="ORTHO"){let p=c.projection;this.distance=Math.abs(1/p[5])*2.75;let forward=MeshViewer.scale(z,-1),d=((this.target[0]-c.eye[0])*forward[0]+(this.target[1]-c.eye[1])*forward[1])/(forward[0]**2+forward[1]**2||1);this.target=MeshViewer.add(c.eye,MeshViewer.scale(forward,d));this.target=MeshViewer.add(this.target,MeshViewer.scale([c.view[0],c.view[4],c.view[8]],-p[12]/p[0]));this.target=MeshViewer.add(this.target,MeshViewer.scale([c.view[1],c.view[5],c.view[9]],-p[13]/p[5]))}}
 preset(name){if(name.startsWith("ref:")){this.exact=this.meta.cameras[name.slice(4)];return}this.exact=null;if(name==="orbit"){this.reset();return}this.yaw=name==="side"?-Math.PI/2:name==="back"?Math.PI:0;this.pitch=name==="top"?1.55:0}
 render(){let gl=this.gl,c=this.canvas,w=Math.max(1,Math.floor(c.clientWidth*Math.min(devicePixelRatio,2))),h=Math.max(1,Math.floor(c.clientHeight*Math.min(devicePixelRatio,2)));if(c.width!==w||c.height!==h){c.width=w;c.height=h}gl.viewport(0,0,w,h);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);let view,proj,b=this.basis(),aspect=w/h;
 if(this.exact){let cam=this.exact;view=cam.view;proj=cam.projection.slice();let ratio=aspect/cam.aspect;if(ratio>1){proj[0]/=ratio;proj[8]/=ratio;proj[12]/=ratio}else{proj[5]*=ratio;proj[9]*=ratio;proj[13]*=ratio}b.z=[view[2],view[6],view[10]]}
 else{let eye=MeshViewer.add(this.target,MeshViewer.scale(b.z,this.distance));view=MeshViewer.look(eye,this.target,[0,0,1]);let far=Math.max(this.radius*50,this.distance+this.radius*10),near=Math.max(.0001,this.radius*.001);if(this.projection==="ortho"){let a=this.distance/2.75;proj=[1/(a*aspect),0,0,0,0,1/a,0,0,0,0,-2/(far-near),0,0,0,-(far+near)/(far-near),1]}else{let f=1/Math.tan(Math.PI/7);proj=[f/aspect,0,0,0,0,f,0,0,0,0,(far+near)/(near-far),-1,0,0,2*far*near/(near-far),0]}}
 gl.useProgram(this.program);gl.uniformMatrix4fv(this.u.vp,false,new Float32Array(MeshViewer.mult(proj,view)));gl.uniform1i(this.u.shading,this.shade==="wire"?2:this.shade==="material"?1:0);gl.uniform3fv(this.u.lightDir,MeshViewer.add(b.z,[.4,-.3,.8]));gl.uniform3fv(this.u.viewDir,b.z);gl.uniform1f(this.u.intensity,this.light);gl.drawArrays(gl.TRIANGLES,0,this.meta.vertices);this.frame=requestAnimationFrame(this.render)}
 destroy(){cancelAnimationFrame(this.frame);let c=this.canvas;c.removeEventListener("pointerdown",this.onDown);c.removeEventListener("pointermove",this.onMove);c.removeEventListener("pointerup",this.onUp);c.removeEventListener("pointercancel",this.onUp);c.removeEventListener("wheel",this.onWheel);c.removeEventListener("contextmenu",this.onContext);this.gl.deleteBuffer(this.buffer);this.gl.deleteTexture(this.texture);if(this.texcoords)this.gl.deleteBuffer(this.texcoords);this.gl.deleteProgram(this.program)}
}
