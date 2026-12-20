(() => {
const $=s=>document.querySelector(s),{docs,roles}=CORPUS,canvas=$("canvas"),g=canvas.getContext("2d"),scrub=$("#scrub"),index=$("#index");
const {min,max,sin,cos,PI,exp,sqrt,abs,round}=Math,fmt=v=>v.toLocaleString('en-US'),pad=i=>String(i).padStart(2,'0');
const site='https://alexrajcoomar.net/',reduce=matchMedia('(prefers-reduced-motion: reduce)');
let list,role,doc=0,sec=0,level=0,pos=0,depth=0,frame,move,start,w,h,hit=[];
const active=()=>docs[doc],at=()=>list.indexOf(doc),count=()=>level?active().pts.length:list.length,ordinal=()=>level?sec:at();
function read(){
  const q=new URLSearchParams(location.search);
  role=roles.find(r=>r.id===q.get('lens'));
  list=role?role.pieces.map(s=>docs.findIndex(d=>d.slug===s)):docs.map((_,i)=>i);
  doc=docs.findIndex(d=>d.slug===q.get('doc'));if(doc<0)doc=list[0];
  if(!list.includes(doc)){list=docs.map((_,i)=>i);role=null}
  sec=max(0,min(active().pts.length-1,parseInt(q.get('mark'))||0));
  level=['library','document','section'].indexOf(q.get('view'));
  if(level<0)level=q.has('doc')?1:0;
}
function record(push){
  const q=new URLSearchParams({doc:active().slug,view:['library','document','section'][level],mark:sec});
  if(role)q.set('lens',role.id);
  try{history[push?'pushState':'replaceState']({},'','?'+q)}catch{/* Local file readers can forbid URL changes. */}
}
function view(n){
  if(n===level)return;
  level=n;record(true);update()
}
function select(i){
  i=max(0,min(count()-1,i));
  if(level)sec=i;
  else if(doc!==list[i]){doc=list[i];sec=0}
  record(false);update()
}
function update(){
  const d=active(),heading=HEADINGS[doc][sec],marks=d.pts.length,excerpt=EXCERPTS[doc][sec],words=d.pts[sec][3];
  const isAuthor=d.o==='author',detail=level===2;
  const home='../index.html?doc='+d.slug+(role?'&lens='+role.id:'');
  const map='../atlas/index.html?doc='+(isAuthor?'author':d.slug)+(level?'&mark='+sec:'')+(role?'&lens='+role.id:'');
  window.studioCarry({home,atlas:map});
  $('#scope').textContent=level?'Indexed marks':role?role.label+' collection':'78 documents + author';
  $('#fraction').textContent=pad(ordinal()+1)+' / '+pad(count());
  $('#over').textContent=detail?d.t:(d.o==='course'?'Coursework':d.o==='independent'?'Independent':d.o==='author'?'Author':'Personal')+(isAuthor?'':'  /  '+d.k);
  $('h2').textContent=detail?heading[0]:d.t;
  $('#intro').textContent=detail?(excerpt?'“'+excerpt+'”':marks===1?'Open the original for this Atlas entry.':'Open the source at this heading for the full context.'):d.sub;
  $('#measure').textContent=detail?(isAuthor?'Author anchor':fmt(words)+' apportioned words'+(heading[2]?' · pooled across owners':'')):(isAuthor?'Author anchor':fmt(d.words)+' words  /  '+marks+(marks===1?' mark':' marks'));
  $('#original').href=site+(detail?heading[1]:d.u+(isAuthor?'#author':''));
  $('#original').textContent=detail?'Open at source':'Open original';
  $('#advance').textContent=level===0?'Unfold document':detail?'All marks':'Read selection';
  $('#hint').textContent=level?'Select a bar. Height follows the square root of apportioned words.':'Drag the stack or use the slider. Each sheet is one entry.';
  $('#onSphere').href=home;
  $('#onAtlas').href=map;
  $('#decision').hidden=doc!==0;
  scrub.max=count()-1;scrub.value=ordinal();scrub.disabled=count()===1;scrub.setAttribute('aria-label',level?'Browse marks':'Browse documents');scrub.setAttribute('aria-valuetext',level?heading[0]:d.t);
  $('#prev').disabled=!ordinal();$('#next').disabled=ordinal()===count()-1;
  ['shelf','leaf','text'].forEach((id,i)=>$('#'+id).toggleAttribute('aria-current',level===i));
  const below=$('#second');below.replaceChildren();
  if(level===1){$('#intro').textContent=heading[0];$('#over').textContent='Mark '+pad(sec+1)+' of '+pad(marks)+' · '+(heading[2]?'Shared':'Indexed')}
  if(!level){
    const note=document.createElement('p');note.textContent=role?'First skill in this role’s brief · '+role.skills[0]:'Each bar follows an Atlas mark in index order. The gold sheet stays with you as you unfold it.';below.append(note)
  }else{
    const container=document.createElement('div');
    HEADINGS[doc].forEach(([title],i)=>{
      const btn=document.createElement('button');btn.innerHTML='<span>'+pad(i+1)+'</span>';btn.append(title);btn.toggleAttribute('aria-current',i===sec);
      btn.onclick=()=>{select(i);view(2);$('#advance').focus({preventScroll:true})};container.append(btn)
    });
    below.append(container);let current=container.children[sec];container.scrollTop=current.offsetTop-container.offsetTop-48;
  }
  animate()
}
function animate(){
  cancelAnimationFrame(frame);move={at:performance.now(),pos,depth};
  if(reduce.matches||start||abs(pos-at())>5){pos=at();depth=level;draw();return}
  frame=requestAnimationFrame(tick)
}
function tick(t){
  const f=min(1,max(0,(t-move.at)/(move.depth===level?230:540))),v=f*f*(3-2*f);
  pos=move.pos*(1-v)+at()*v;depth=move.depth*(1-v)+level*v;draw();if(f<1)frame=requestAnimationFrame(tick)
}
function draw(){
  const light=document.documentElement.dataset.theme==='light',gold=light?'#90501b':'#efc47a',ice=light?'#1e6377':'#80cde6',ink=light?'#1e3940':'#f6f2db',line=light?'#abbab9':'#365365';
  const unit=min(w/760,h/488),mx=w/2,my=h/2;
  g.clearRect(0,0,w,h);hit=[];
  const ruler=(x,y,x2,y2,col,weight=1)=>{g.beginPath();g.moveTo(x,y);g.lineTo(x2,y2);g.strokeStyle=col;g.lineWidth=weight;g.stroke()};
  g.save();g.translate(mx,my);g.scale(unit,unit);
  g.globalAlpha=.5;
  for(let y=-190;y<=190;y+=19)ruler(-370,y,370,y,line,.65);
  for(let x=-370;x<=370;x+=18.5)ruler(x,-192,x,192,line,.65);
  g.globalAlpha=1;
  for(let k=0;k<list.length;k++){
    const x=-360+720*k/max(1,list.length-1);
    ruler(x,198,x,k===at()?216:204,k===at()?gold:line,k===at()?3:1.5)
  }
  const open=min(1,depth),zoom=max(0,depth-1),order=list.map((_,k)=>k).sort((a,b)=>abs(b-pos)-abs(a-pos));
  for(const k of order){
    const v=k-pos,l=abs(v),dir=Math.sign(v),a=exp(-l*.205),front=max(0,1-l),focus=front*open,rest=1-focus;
    if(l>22||open===1&&!front)continue;
    const d=docs[list[k]],color=k===at()?gold:ice;
    const shift=108*(exp(-(list.length-1-pos)*.45)-exp(-pos*.45));
    const center=(shift+dir*285*(1-a))*(1-open)+open*dir*390*(1-front);
    const y=(13-dir*101*(1-a))*(1-open);
    const width=395+focus*285,height=325-focus*3;
    let sx=(.76+.24*a)*(.94+.06*front),sy=.72+.28*a;
    g.save();g.globalAlpha=(.44+.56*a)*(1-open*(1-front));
    g.translate(center,y);g.transform(sx,-.29*rest*sx,.36*rest*sy,sy,0,0);g.translate(-width/2,-height/2);
    const sheet=new Path2D();sheet.moveTo(0,0);sheet.lineTo(0,height);sheet.lineTo(width,height);sheet.lineTo(width,0);sheet.lineTo(width-14,0);sheet.lineTo(width-24,-18);sheet.lineTo(width-88,-18);sheet.lineTo(width-98,0);sheet.closePath();
    let fill=g.createLinearGradient(0,0,width,height);
    fill.addColorStop(0,light?'#fcfbf4':k===at()?'#18323d':'#142836');fill.addColorStop(1,light?'#dce8e7':'#08151f');
    g.fillStyle=fill;const opacity=g.globalAlpha;g.globalAlpha=1-open*(1-front);g.fill(sheet);g.globalAlpha=opacity;g.strokeStyle=color;g.lineWidth=1.5;g.stroke(sheet);
    g.fillStyle=color;g.font='16px Plex, monospace';g.fillText(pad(k+1),width-65,-1);
    g.font='15px Plex, monospace';g.fillText((d.o==='course'?'coursework':d.o).toUpperCase(),24,34);
    g.textAlign='right';g.fillText(d.o==='author'?'POLE':fmt(d.words)+' WORDS',width-23,34);g.textAlign='left';
    ruler(24,50,width-23,50,color);
    g.font='400 29px Source, Georgia';g.fillStyle=ink;
    let title=d.t;while(g.measureText(title).width>width-58)title=title.slice(0,-1);
    g.fillText(title+(title.length===d.t.length?'':'…'),24,90);
    const n=d.pts.length,cell=(width-48)/n,bottom=height-52,limit=sqrt(max(1,...d.pts.map(p=>p[3])));
    for(let j=0;j<5;j++)ruler(24,bottom-j*34,width-24,bottom-j*34,line,.8);
    for(let i=0;i<n;i++){
      let x=24+cell*(i+.5),z=sqrt(d.pts[i][3])/limit,H=2+z*136,bar=min(18,cell*.6);
      const current=i===sec&&focus>.45;
      g.fillStyle=current?gold:focus>.45?ice:color;g.fillRect(x-bar/2,bottom-H,bar,H);
      if(current){
        ruler(x,104,x,bottom,gold,1+zoom);
        g.beginPath();g.arc(x,bottom-H,5+zoom*2,0,2*PI);g.fillStyle=ink;g.fill();
      }
      if(i%max(1,Math.ceil(31/cell))===0){
        g.fillStyle=color;g.font='14px Plex, monospace';g.textAlign='center';g.fillText(pad(i+1),x,bottom+25)
      }
      if(level&&k===at())hit.push([mx+(center+(x-width/2)*sx)*unit,i]);
    }
    g.restore();
  }
  g.restore()
}
function resize(){
  w=canvas.clientWidth;h=canvas.clientHeight;let ratio=min(2.5,devicePixelRatio);canvas.width=round(w*ratio);canvas.height=round(h*ratio);g.setTransform(ratio,0,0,ratio,0,0);draw()
}
function advance(){view(level===0?1:level===1?2:1)}
canvas.onpointerdown=e=>{if(e.isPrimary){canvas.setPointerCapture(e.pointerId);start={x:e.clientX,i:ordinal()}}};
canvas.onpointermove=e=>{
  if(!start||!e.isPrimary)return;let delta=e.clientX-start.x;if(abs(delta)>6){start.moved=true;let i=start.i+round(delta/(level?max(8,w/count()):-max(25,w/12)));if(i!==ordinal())select(i)}
};
canvas.onpointerup=e=>{
  if(!start||!e.isPrimary)return;
  if(!start.moved){
    let u=e.clientX-canvas.getBoundingClientRect().left;
    if(level&&hit.length){let idx=hit.reduce((a,b)=>abs(a[0]-u)<abs(b[0]-u)?a:b)[1];select(idx);view(2)}
    else if(u>w*.74&&at()<count()-1)select(at()+1);
    else if(u<w*.16&&at()>0)select(at()-1);
    else advance()
  }start=null
};
canvas.onpointercancel=()=>start=null;
canvas.onkeydown=e=>{if(e.key==='Enter')advance();if(['ArrowRight','ArrowLeft'].includes(e.key)){e.preventDefault();select(ordinal()+(e.key==='ArrowRight'?1:-1))}};
$('#advance').onclick=advance;$('#prev').onclick=()=>select(ordinal()-1);$('#next').onclick=()=>select(ordinal()+1);scrub.oninput=()=>select(+scrub.value);
['shelf','leaf','text'].forEach((id,i)=>$('#'+id).onclick=()=>view(i));
function results(){
  const q=$('#query').value.trim().toLowerCase(),el=$('#results');el.replaceChildren();
  function add(i,s,title){
    let b=document.createElement('button');b.textContent=title;
    if(s>=0){let meta=document.createElement('small');meta.textContent=docs[i].t;b.append(meta)}
    b.onclick=()=>{index.close();doc=i;sec=max(0,s);level=s<0?1:2;record(true);update();canvas.focus({preventScroll:true})};el.append(b)
  }
  for(let i of list)if(docs[i].t.toLowerCase().includes(q))add(i,-1,docs[i].t);
  if(q)for(let i of list)HEADINGS[i].forEach(([t],s)=>{if(t.toLowerCase().includes(q))add(i,s,t)});
  if(!el.childElementCount)el.textContent='No matches in this collection.';el.scrollTop=0
}
$('#find').onclick=()=>{index.showModal();$('#query').focus();results()};$('#query').oninput=results;$('#index button').onclick=()=>index.close();
addEventListener('popstate',()=>{read();update()});addEventListener('studio-theme',draw);
read();pos=at();depth=level;resize();update();new ResizeObserver(resize).observe(canvas);document.fonts.ready.then(draw)
})();
