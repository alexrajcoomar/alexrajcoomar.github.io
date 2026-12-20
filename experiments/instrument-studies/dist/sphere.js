(() => {
const $=s=>document.querySelector(s),{docs,roles,lk}=CORPUS,cv=$('canvas'),g=cv.getContext('2d'),lens=$('#lens'),peek=$('#peek');
const {sin,cos,PI,asin,atan2,hypot,abs,sqrt,max,min}=Math,deg=PI/180,tau=2*PI;
const vec=(x,y)=>[cos(y)*sin(x),sin(y),cos(y)*cos(x)];
const normalize=([x,y,z])=>{let k=hypot(x,y,z);return [x/k,y/k,z/k]};
const points=docs.flatMap((d,i)=>d.pts.map(p=>({v:normalize(p),i,w:p[3]})));
const projection=docs.map(d=>normalize(d.p)),roll=-.38,cr=cos(roll),sr=sin(roll);
let yaw=.98,pitch=.25,selected=-1,role=null,frame=0,anim,drag,hits=[],w,h,r,x0,y0,cy,sy,cp,sp,labels=[];
function project([x,y,z]){
  let a=x*cy-z*sy,b=x*sy+z*cy,c=-y*cp+b*sp;
  return [(a*cr-c*sr)*r,(c*cr+a*sr)*r,b*cp+y*sp]
}
// Smooth the measured positions on the unit sphere, then contour on its surface.
function contours(){
  const n=260,m=n/2,grid=[],lines=Array.from({length:18},()=>[]);
  for(let j=0;j<=m;j++){
    let row=[],lat=PI*(j/m-.5);
    for(let i=0;i<=n;i++)row.push([...vec(tau*i/n,lat),0]);
    grid.push(row);
  }
  for(const {v:[x,y,z]} of points){
    let l=asin(y),a=atan2(x,z),ic=Math.round(n*a/tau);
    for(let j=max(0,Math.floor((.5+l/PI)*m)-13);j<=min(m,Math.ceil((.5+l/PI)*m)+13);j++){
      let row=grid[j],ext=min(n/2,Math.ceil(14/cos(PI*(j/m-.5))));
      for(let k=-ext;k<min(ext+1,n-ext);k++){
        let p=row[(n+ic+k)%n],q=1-p[0]*x-p[1]*y-p[2]*z;
        if(q<.048)p[3]+=Math.exp(-q*110)+1.5*Math.exp(-q*720);
      }
    }
  }
  for(const row of grid){row[n]=row[0];for(let i=0;i<n;i++)row[i][3]=Math.sqrt(row[i][3])*2.95}
  for(let j=0;j<m;j++)for(let i=0;i<n;i++){
    const c=[grid[j][i],grid[j+1][i],grid[j+1][i+1],grid[j][i+1]];
    const s=c.map(p=>p[3]);
    for(let level=Math.ceil(min(...s));level<=min(17,max(...s));level++){
      for(let k=0;k<4;k++){
        const a=c[k],b=c[(k+1)%4];
        if((a[3]<level)===(b[3]<level))continue;
        let f=(level-a[3])/(b[3]-a[3]);
        lines[level].push([a[0]+f*(b[0]-a[0]),a[1]+f*(b[1]-a[1]),a[2]+f*(b[2]-a[2])])
      }
    }
  }
  return lines
}
const lines=contours();
function ink(color,width=1,alpha=1){g.strokeStyle=g.fillStyle=color;g.lineWidth=width;g.globalAlpha=alpha}
function stroke(x,y,a,b){g.beginPath();g.moveTo(x,y);g.lineTo(a,b);g.stroke()}
function circle(x,y,r,fill=false){g.beginPath();g.arc(x,y,r,0,tau);if(fill)g.fill();else g.stroke()}
function grad(x,y,sz,colors){let f=g.createRadialGradient(x,y,0,x,y,sz);colors.forEach(([t,c])=>f.addColorStop(t,c));return f}
function glow(x,y,sz,color){ink(grad(x,y,sz,[[0,color+'b8'],[.28,color+'50'],[1,color+'00']]));circle(x,y,sz,true)}
function draw(){
  cy=cos(yaw);sy=sin(yaw);cp=cos(pitch);sp=sin(pitch);
  const dark=document.documentElement.dataset.theme!=='light';
  const brass=dark?'#f2c484':'#985413',ice=dark?'#94e3fe':'#116082',white=dark?'#fff7de':'#183b44',cool=dark?'#4f9dbe':'#33879a',sea=dark?'#0a2534':'#cce4e7';
  const small=w<530,thin=small?.75:1;
  const P=projection.map(project),lit=i=>!role||role.pieces.includes(docs[i].slug);
  hits=[];g.clearRect(0,0,w,h);g.save();g.translate(x0,y0);
  const R=r*1.114;
  // The fixed scale reads position angle clockwise from screen north.
  g.save();ink(brass,.7,.49);circle(0,0,R);ink(ice,.55,.42);circle(0,0,r*1.04);
  for(let i=0;i<360;i++){
    ink(i%10===0?brass:ice,i%10===0?1:.6,i%5===0?.85:.48);
    stroke(0,-R+1,0,-R+(i%10===0?12:i%5===0?8:4)*thin);
    if(i%30===0&&!small){
      g.fillStyle=brass;g.font='11px Plex,monospace';g.textAlign='center';g.fillText(i+'°',0,-R-6);
    }
    g.rotate(deg)
  }
  g.restore();
  // Inclined reading ring. Front and rear halves are drawn separately.
  function orbit(front){
    g.save();g.rotate(-.43);
    const span=min(1.49*r,w*.514);
    const p=front?0:PI;
    for(const t of [.98,1]){
      ink(brass,t===1?1:.55,t===1?.75:.44);g.beginPath();g.ellipse(0,0,span*t,r*.265*t,0,p,p+PI);g.stroke()
    }
    for(let i=0;i<180;i++){
      let a=i*deg+p,x=cos(a)*span,y=sin(a)*r*.265;
      if(i%15===0){ink(white,.9,.78);circle(x,y,1.8*thin,true)}
      else{ink(brass,.7,i%5===0?.9:.5);stroke(x,y,x*(1+(i%5===0?.018:.007)),y+(i%5===0?5:2)*sin(a))}
    }
    g.restore()
  }
  orbit(false);
  ink(grad(0,0,r*1.13,[[0,sea],[.884,dark?'#60cdf689':'#5292a344'],[.93,dark?'#4db6e122':'#5495ab22'],[1,cool+'00']]));circle(0,0,1.13*r,true);
  ink(grad(-r*.32,-r*.48,r*1.55,dark?[[0,'#19475b'],[.44,'#0c293a'],[.84,'#040f1a'],[1,'#113046']]:[[0,'#ffffff'],[.68,'#dfede9'],[1,'#9cc5ca']]));circle(0,0,r,true);
  g.save();circle(0,0,r);g.clip();
  // Back marks remain visible through the globe.
  ink(ice,.6,.24);
  g.beginPath();
  for(let {v} of points){let [x,y,z]=project(v);if(z<0){g.moveTo(x+1,y);g.arc(x,y,1,0,tau)}}g.stroke();
  function curve(get,color,width,alpha){
    g.beginPath();let go=false;
    for(let i=0;i<=144;i++){
      let [x,y,z]=project(get(tau*i/144));if(z<0)go=false;else{if(go)g.lineTo(x,y);else g.moveTo(x,y);go=true}
    }ink(color,width,alpha);g.stroke()
  }
  for(let i=0;i<24;i++)curve(t=>vec(i*PI/24,t),ice,i%6?.5:.9,i%6?.28:.48);
  for(let i=-11;i<=11;i++)curve(t=>vec(t,i*PI/24),i===0?brass:ice,i===0?1:.5,i===0?.9:.34);
  for(const lat of [.283,-.850]){g.setLineDash([3,4]);curve(t=>vec(t,asin(lat)),brass,1,.8);g.setLineDash([])}
  for(let k=1;k<lines.length;k+=(drag||anim)&&small?2:1){
    const a=lines[k];g.beginPath();
    for(let j=0;j<a.length;j+=2){
      let p=project(a[j]);if(p[2]<0)continue;
      let q=project(a[j+1]);g.moveTo(p[0],p[1]);g.lineTo(q[0],q[1])
    }
    ink(k>12?brass:ice,k%4?.72:1.03,(role?.58:1)*(.29+.021*k));g.stroke();
  }
  for(const {v,i,w:words} of points){
    const [x,y,z]=project(v);if(z<0)continue;
    let on=lit(i),active=i===selected||role&&on,sz=(.85+min(2.5,sqrt(words)*.053))*(.65+.45*z)*thin;
    if(active)sz*=1.38;
    ink(active?brass:words>590?white:ice,.5,on?.52+.48*z:.16);circle(x,y,sz,true);
    if(on)hits.push([x,y,i,z])
  }
  ink(grad(0,0,r,[[0,cool+'00'],[.84,cool+'00'],[.975,ice+'35'],[1,ice+'a0']]));circle(0,0,r,true);
  g.restore();ink(ice,1.05,.9);circle(0,0,r);ink(ice,.5,.6);circle(0,0,r+2);
  // Actual prose links only. Direction is reported separately in the inspector.
  if(selected>=0)for(let [a,b] of lk){
    if(a!==selected&&b!==selected)continue;
    let A=P[a],B=P[b];
    ink(dark?'#d1a4ff':'#64339c',1.8,.93);if(A[2]<0||B[2]<0)g.setLineDash([4,4]);
    g.beginPath();g.moveTo(...A.slice(0,2));g.quadraticCurveTo(.23*(A[0]+B[0]),.23*(A[1]+B[1]),B[0],B[1]);g.stroke();g.setLineDash([])
  }
  orbit(true);
  P.forEach(([x,y,z],i)=>{
    if(z<0||!lit(i))return;
    const big=selected===i||docs[i].featured||role,sz=thin*(big?5.1:3.45)*(z*.28+.76);
    glow(x,y,sz*4,brass);ink(brass,.95,.86);circle(x,y,sz*1.68);
    g.save();g.translate(x,y);g.rotate(PI/4);ink(brass);g.fillRect(-sz*.7,-sz*.7,sz*1.4,sz*1.4);ink(white);g.fillRect(-sz*.3,-sz*.3,sz*.6,sz*.6);g.restore();
    if(selected===i){ink(brass,1.4);circle(x,y,15);stroke(x-19,y,x+19,y);stroke(x,y-19,x,y+19)}
    hits.push([x,y,i,z])
  });
  const names={0:'Flagged in Hindsight',1:'Crucible Cockpit',4:'Crucible Run C',6:'Brittle Network',7:'Price of Divergence',9:'IFRS 15',11:'Five Shall Paragraphs',13:'Predictive History',24:'AFM 321',26:'AFM 291',27:'Revenue Atlas',70:'Canadian DCF',71:'Dollarama',73:'Journal case',75:'Chip Ledger'};
  let used=[],k=0;
  if(!small&&selected<0&&!drag&&!anim&&!matchMedia('(max-width:920px)').matches){
    for(let [sign,vert] of [[1,-1],[-1,1],[1,1]]){
      let candidates=P.map(([x,y,z],i)=>[i,abs(x/r-sign*.59)+abs(y/r-vert*.56)+(names[i]?0:.37)])
        .filter(([i])=>lit(i)&&P[i][2]>.11&&P[i][1]*vert>0&&P[i][0]*sign>0&&!used.includes(i)&&docs[i].o!=='author').sort((a,b)=>a[1]-b[1]);
      if(!candidates.length)continue;
      let i=candidates[0][0],[x,y]=P[i];used.push(i);
      let button=labels[k++]||document.createElement('button');
      if(!button.parentNode){$('#labels').append(button);labels.push(button)}
      let t=names[i]||docs[i].t;if(t.length>20)t=t.slice(0,18).trim()+'…';
      button.hidden=false;button.textContent=t;button.onclick=()=>choose(i);
      let destX=sign*(w*.49),destY=vert*r*.85,elbow=sign*min(w*.49-button.offsetWidth,r*.96);
      button.style.left=(x0+destX-(sign>0?button.offsetWidth:0))+'px';button.style.top=(y0+destY)+'px';
      ink(brass,.85,.8);stroke(x,y,elbow,destY);stroke(elbow,destY,destX,destY);circle(x,y,9)
    }
  }
  for(;k<labels.length;k++)labels[k].hidden=true;
  g.restore()
}
function paint(){if(!frame)frame=requestAnimationFrame(step)}
function step(t){
  frame=0;
  if(anim){
    let f=min(1,max(0,(t-anim.t)/540)),v=f*f*(3-2*f);
    yaw=anim.y+anim.dy*v;pitch=anim.p+anim.dp*v;
    if(f<1)paint();else anim=null;
  }
  draw()
}
function size(){
  w=cv.clientWidth;h=cv.clientHeight;let d=min(2,devicePixelRatio);
  cv.width=Math.round(w*d);cv.height=Math.round(h*d);g.setTransform(d,0,0,d,0,0);
  x0=w/2;y0=h/2;r=min(h*.404,w*.365);paint()
}
function face(y,p){
  let dy=atan2(sin(y-yaw),cos(y-yaw));
  if(matchMedia('(prefers-reduced-motion:reduce)').matches){yaw=y;pitch=p;anim=null}
  else anim={y:yaw,p:pitch,dy,dp:p-pitch,t:performance.now()};
  paint()
}
function center(i){
  let [x,y,z]=projection[i];face(atan2(x,z),asin(y))
}
function clear(){selected=-1;peek.hidden=true;
  window.studioCarry({atlas:null,passage:lens.value==='all'?null:'passage/index.html?lens='+lens.value});$('#explore').href='atlas/index.html';paint()}
const site='https://alexrajcoomar.net/';
function route(i){return 'passage/index.html?doc='+docs[i].slug+'&lens='+lens.value}
function choose(i){
  selected=i;let d=docs[i],n=lk.filter(([a])=>a===i).length,m=lk.filter(([,b])=>b===i).length;
  $('#context').textContent=d.pts.length+' mark'+(d.pts.length===1?'':'s')+' · '+n+' links out · '+m+' in';
  $('#title').textContent=d.t;$('#read').href=site+d.u+(i===78?'#author':'');$('#path').href=route(i);$('#map').href='atlas/index.html?doc='+(i===78?'author':d.slug);
  $('#map').href+='&lens='+lens.value;
  window.studioCarry({atlas:$('#map').href,passage:route(i)});$('#explore').href=$('#map').href;
  peek.hidden=false;center(i)
}
function nearest(x,y,limit){
  let pick=-1;for(let [a,b,i,z] of hits){
    let d=hypot(x-a,y-b)+2*(1-z);if(d<limit){pick=i;limit=d}
  }return pick
}
cv.onpointerdown=e=>{
  if(!e.isPrimary)return;anim=null;drag={x:e.clientX,y:e.clientY,yaw,pitch};cv.setPointerCapture(e.pointerId)
};
cv.onpointermove=e=>{
  if(!drag||!e.isPrimary)return;
  let x=e.clientX-drag.x,y=e.clientY-drag.y;
  if(hypot(x,y)>4||drag.moved){
    drag.moved=true;clear();yaw=drag.yaw-(x*cr+y*sr)/r;pitch=max(-1.56,min(1.56,drag.pitch+(y*cr-x*sr)/r));paint()
  }
};
cv.onpointerup=e=>{
  if(!drag||!e.isPrimary)return;
  if(!drag.moved){
    let box=cv.getBoundingClientRect(),i=nearest(e.clientX-box.left-x0,e.clientY-box.top-y0,24);
    if(i>=0)choose(i);else clear()
  }
  drag=null;paint()
};
cv.onpointercancel=()=>{drag=null;paint()};
cv.onkeydown=e=>{
  if(e.key==='Enter'){let i=nearest(0,0,Infinity);if(i>=0){choose(i);$('#read').focus()}}
  if(!e.key.startsWith('Arrow'))return;
  e.preventDefault();clear();anim=null;yaw+=e.key==='ArrowRight'?.2:e.key==='ArrowLeft'?-.2:0;
  pitch=max(-1.55,min(1.55,pitch+(e.key==='ArrowUp'?.2:e.key==='ArrowDown'?-.2:0)));paint()
};
$('#closepeek').onclick=()=>{clear();cv.focus({preventScroll:true})};
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!peek.hidden)$('#closepeek').click()});
$('#guide').onclick=()=>$('#key').showModal();$('#key button').onclick=()=>$('#key').close();
roles.forEach(a=>lens.add(new Option(a.label,a.id)));
function update(){
  clear();role=roles.find(a=>a.id===lens.value);
  const list=role?role.pieces.map(s=>docs.findIndex(d=>d.slug===s)):docs.flatMap((d,i)=>d.featured?[i]:[]);
  if(role)center(list[0]);else face(.98,.25);
  $('#workTitle').textContent=role?role.label+' · '+list.length+' pieces':'Selected work';
  $('#openpass').href='passage/index.html?lens='+lens.value;
  $('#works').replaceChildren();
  for(const i of list){
    let d=docs[i],a=document.createElement('a');a.className='entry';a.href=route(i);
    a.innerHTML='<svg width="68" viewBox="0 0 68 40" aria-hidden="true">'+d.pts.map((p,j)=>'<rect fill="currentColor" x="'+(j*67/d.pts.length)+'" y="'+(37-min(35,sqrt(p[3])))+'" width="'+min(3,53/d.pts.length)+'" height="'+min(35,sqrt(p[3]))+'"/>').join('')+'</svg><strong></strong><span></span><small>'+d.words.toLocaleString('en-US')+' words</small>';
    a.querySelector('strong').textContent=d.t;a.querySelector('span').textContent=d.sub;$('#works').append(a)
  }
}
lens.onchange=update;
$('#reset').onclick=()=>{clear();if(role)center(docs.findIndex(d=>d.slug===role.pieces[0]));else face(.98,.25)};
window.addEventListener('studio-theme',paint);new ResizeObserver(size).observe(cv);document.fonts.ready.then(paint);
const q=new URLSearchParams(location.search);lens.value=roles.some(a=>a.id===q.get('lens'))?q.get('lens'):'all';update();anim=null;size();
const arrival=docs.findIndex(d=>d.slug===q.get('doc'));if(arrival>=0&&(!role||role.pieces.includes(docs[arrival].slug)))choose(arrival);else if(role)$('#reset').click();
})();
