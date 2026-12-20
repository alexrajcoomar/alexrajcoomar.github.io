(() => {
  "use strict";
  const $ = id => document.getElementById('m-'+id);
  const map = $('map'), ctx = map.getContext('2d');
  const docs = meridianData, marks = [], titles = [
    'Five Shall Paragraphs','History archive','Price of Divergence','Trillion-Dollar Vintage','Whose Losses Count','Brittle Network','Putin, Audited','Predictive History','Crucible 0','Potter Ledger','Flagged in Hindsight','Chip Ledger','IFRS 15','Crucible C','Epistemic Quality','Tax Base','Heartbeat Budget','Calibrated Mind','Global Wealth','Delayed Test','Legal Architecture','Not Significant','Exam Day','Crucible B','Dollarama'
  ];
  const n = new Intl.NumberFormat('en-CA'), fmt = x => n.format(x);
  const pi = Math.PI, rad = pi/180;
  const clamp = (x,min,max) => Math.max(min,Math.min(x,max));
  const esc = text => text.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
  const brief = (text,lim) => text.length<=lim ? text : text.slice(0,lim-1).trimEnd()+'…';
  const names = {author:'Author', independent:'Independent',course:'Coursework',personal:'Personal'};
  const stationary = matchMedia('(prefers-reduced-motion: reduce)');
  function project(lon,lat) {
    const t = Math.asin(Math.sqrt(.75)*Math.sin(lat));
    const a=1.340264,b=-.081106,c=.000893,d=.003796;
    return [2*Math.sqrt(3)*lon*Math.cos(t)/(3*(a+3*b*t*t+7*c*t**6+9*d*t**8)),
          -t*(a+b*t*t+c*t**6+d*t**8)];
  }
  function point(v) {
    const lat = Math.atan2(v[1], Math.hypot(v[0],v[2]));
    const lon = Math.atan2(v[0],v[2]);
    const [x,y] = project((lon-51*rad+3*pi)%(2*pi)-pi,lat);
    return {x,y,lat,lon};
  }
  const east = project(pi,0)[0], south=project(0,-pi/2)[1];
  docs.forEach((d,i) => {
    Object.assign(d,point(d.c),{abbr:titles[i]||({48:'Business Law',72:'AFM 291 Study System',52:'ECON 102',53:'AFM 291 · PPE',54:'Financial Assets II',56:'Financial Assets I'})[i]||d.title.replace('AFM 291 Chapter ','AFM 291 · Ch. '),members:[],id:i,doc:true});
    d.marks.forEach(([v,w,url,title,owners,parts],ordinal)=>{
      marks.push({...point(v),w,url,title,owners,parts,ordinal,id:marks.length,doc:false,d});
    });
  });
  for(const p of marks) for(const i of p.owners) docs[i].members.push(p);
  const heavy = marks.slice().sort((a,b)=>b.w-a.w);
  const large = docs.slice().sort((a,b)=>b.words-a.words);
  const pool = [...docs,...marks];
  const totalWords=docs.reduce((s,d)=>s+d.words,0);
  let hoveredOwner=null,picked = heavy[0], layer = 0, light, ink, bg, gold, muted;
  let W,H,scale,dpr,labels=[],cache,az,frame,interpolating=false;
  let cam={z:1,x:0,y:0};
  function readTheme() {
    light = document.documentElement.dataset.theme==='light';
    const css=getComputedStyle(map);
    [bg,ink,gold,muted]=['--bg','--ink','--m-gold','--muted'].map(k=>css.getPropertyValue(k).trim());
    cache=null;
  }
  const relief = meridianRelief.map(levels=>levels.map(([cut,d])=>[cut,new Path2D(d)]));
  // Outer boundary, graticule and cut are fixed. Keep their geometry off the drag path.
  function meridian(lon, reverse=false) {
    const path=[];
    for(let i=-90;i<=90;i+=2) path.push(project(lon*rad,rad*i));
    return reverse?path.reverse():path;
  }
  const edge = [...meridian(-180),...meridian(180,true)];
  function line(c,points,colour,width,close=false,fill=null){
    c.beginPath();
    for(const [x,y] of points)c.lineTo(x,y);
    if(close)c.closePath();
    if(fill){c.fillStyle=fill;c.fill()}
    c.strokeStyle=colour;c.lineWidth=width;c.stroke();
  }
  function colour(cut){
    const colors = light?
      [[238,242,240],[193,219,223],[137,191,203],[94,154,176],[47,96,131],[24,65,110]]:
      [[12,29,44],[18,53,79],[18,83,111],[36,130,147],[73,177,165],[144,213,181]];
    let t=clamp(1.1*Math.log(cut/.10)+.15,0,4.999),index=Math.floor(t);
    return 'rgb('+colors[index].map((v,j)=>Math.round(v+(colors[index+1][j]-v)*(t-index))).join(',')+')';
  }
  function terrain(c,s) {
    line(c,edge,muted,1/s,true,light?'#f3f3ec':'#0c1c28');
    c.save();
    c.clip();
    c.scale(1/2000,1/2000);
    for(const [cut,path] of relief[layer]){
      c.fillStyle=colour(cut); c.fill(path,'evenodd');
      c.strokeStyle=light?'rgba(8,63,99,.36)':'rgba(113,203,211,.47)';
      c.lineWidth=.58*2000/s;c.stroke(path);
    }
    c.restore();
  }
  function texture() {
    if(!cache){
      cache=document.createElement('canvas');
      const r=Math.min(420,Math.ceil(scale*dpr*1.55));
      cache.width=Math.ceil(r*east*2+4);cache.height=Math.ceil(r*south*2+4);
      const c=cache.getContext('2d');
      c.translate(cache.width/2,cache.height/2); c.scale(r,r);
      terrain(c,r/1.65);
      cache.r=r;
    }
    const u=cache.width/cache.r,v=cache.height/cache.r;
    ctx.drawImage(cache,-u/2,-v/2,u,v);
  }
  function grid(s) {
    const grid=light?'rgba(12,46,74,.25)':'rgba(189,222,227,.27)';
    const step=cam.z<2?15:cam.z<4?10:5;
    for(let i=-180+step;i<180;i+=step) line(ctx,meridian(i),grid,(i? .6:1.25)/s);
    for(let i=-90+step;i<90;i+=step) line(ctx,[project(-pi,i*rad),project(pi,i*rad)],grid,(i?.6:1.1)/s);
    line(ctx,edge,muted,1/s,true);
    const q=light?'rgba(89,51,5,.7)':'rgba(247,215,157,.80)';
    ctx.setLineDash([3/s,4/s]);
    for (const y of [.283,-.85]) line(ctx,[project(-pi,Math.asin(y)),project(pi,Math.asin(y))],q,.9/s);
    ctx.setLineDash([]);
  }
  const toScreen=(p)=>[W/2+(p.x-cam.x)*az,H/2+(p.y-cam.y)*az];
  function circle(x,y,r,fill,stroke,width=1){
    ctx.beginPath();ctx.arc(x,y,r,0,2*pi);
    if(fill){ctx.fillStyle=fill;ctx.fill()}
    if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=width;ctx.stroke()}
  }
  function drawMarks() {
    const r=clamp(az*.0085,1,3.5);
    const normal=light?'#183c60':'#ccecf6';
    const rim=light?'#eff8fc':'#071f30';
    ctx.fillStyle=normal;
    ctx.beginPath();
    for (const p of marks){
      const [x,y]=toScreen(p);
      if(x<0||x>W||y<0||y>H)continue;
      if(p.d.origin==='author'||p.owners.length>1)continue;
      if(p.d.kind==='Tool') ctx.rect(x-r*1.6,y-r*1.6,r*3.2,r*3.2);
      else {ctx.moveTo(x+r,y);ctx.arc(x,y,r,0,pi*2)}
    }
    ctx.lineWidth=1;ctx.strokeStyle=rim;ctx.stroke();ctx.fill();
    for(const p of marks){
      if(p.owners.length>1||p.d.origin==='author'){
        const [x,y]=toScreen(p);
        circle(x,y,r*1.5,gold,rim,1.2);
      }
    }
    const [x,y]=toScreen(picked);
    if (!picked.doc && picked.owners.length>1){
      for(const i of picked.owners){
        const [u,v]=toScreen(docs[i]);
        ctx.beginPath();ctx.moveTo(x,y);
        ctx.quadraticCurveTo((x+u)/2,(v+y)/2-Math.min(54,Math.abs(u-x)*.35),u,v);
        ctx.lineWidth=3.5;ctx.strokeStyle=bg;ctx.stroke();ctx.lineWidth=1.6;ctx.strokeStyle=gold;ctx.stroke();
        if(i===hoveredOwner){ctx.strokeStyle=ink;ctx.lineWidth=2.4;ctx.stroke();circle(u,v,11,null,ink,1.8)}
        circle(u,v,5,bg,gold,1.8);
      }
    }
    if(picked.doc)for(const p of picked.members){
      const [px,py]=toScreen(p);
      circle(px,py,r+1,gold,bg);
    }
    circle(x,y,14,null,bg,3);circle(x,y,14,null,gold,1.7);
    circle(x,y,5,gold,bg,1.8);
    for(let a=0;a<4;a++){
      const dx=Math.cos(a*pi/2),dy=Math.sin(a*pi/2);
      line(ctx,[[x+9*dx,y+9*dy],[x+21*dx,y+21*dy]],gold,1.5);
    }
  }
  function measureGrid() {
    const z=cam.z;
    const small=W<510;
    const [xs,ys]=toScreen({x:0,y:-south});
    const [,ye]=toScreen({x:0,y:south});
    const frameWidth=small?8:16;
    const pen=light?'#6e828d':'#577583';
    ctx.textAlign='center';ctx.textBaseline='middle';ctx.font='12px Plex, monospace';ctx.fillStyle=muted;
    for(const y of [ys,ye]){
      const dir=y===ys?-1:1;
      if(y<-24||y>H+24)continue;
      const xW=toScreen({x:project(pi,pi/2)[0],y:0})[0]-xs;
      for(let j=-180;j<=180;j+=3){
        const x=xs+j*xW/180;
        const major=j%60===0;
        line(ctx,[[x,y],[x,y+dir*(major?7:3)]],pen,.8);
        if(major&&!small) ctx.fillText((((j+51+540)%360)-180)+'°',x,y+dir*17);
      }
    }
    for(let i=-75;i<=75;i+=3){
      const [rx,ry]=project(pi,i*rad);
      for(let dir of [-1,1]){
        const [x,y]=toScreen({x:dir*rx,y:ry});
        const big=i%30===0;
        line(ctx,[[x,y],[x+dir*(big?7:3),y]],pen,.8);
        if(big&&!small&&z<1.3&&i!==0) ctx.fillText(Math.abs(i)+'°'+(i>0?'N':'S'),x+dir*25,y);
      }
    }
    for(const i of [0,1])for(const j of [0,1]){
      const x=i?W-1:1,y=j?H-1:1;
      line(ctx,[[x,y+(1-2*j)*frameWidth],[x,y],[x+(1-2*i)*frameWidth,y]],pen,1);
    }
  }
  function drawLabels() {
    labels=[];
    const small=W<510;
    const [cx,cy]=toScreen(picked);
    const placed = [[cx-16,cy-16,cx+16,cy+16]];
    const max=small?5:clamp(Math.floor(W/48),9,28);
    if(cam.z<1.25&&!small){
      for (const y of [-south,south]) {
        const [u,v]=toScreen({x:project(pi,pi/2)[0],y});
        const ty=v+Math.sign(y)*17;
        placed.push([W-u-24,ty-6,u+24,ty+6]);
      }
      for(let i of [-60,-30,30,60])for(const side of [-1,1]){
        const [xx,yy]=project(side*pi,i*rad),[u,v]=toScreen({x:xx,y:yy});
        placed.push([u+side*25-18,v-6,u+side*25+18,v+6]);
      }
    }
    if(cam.z>1.45) placed.push([W-(small?84:124),H-(small?51:72),W,H]);
    const used=new Set();
    function label(p,text,priority=false,alpha=1){
      if(used.size>=max||used.has(p)||alpha<=0)return;
      const [x,y]=toScreen(p);
      if(x<0||x>W||y<0||y>H)return;
      const size=priority?(small?13:15):(small?12:13);
      ctx.font=(priority?'600 ':'500 ')+size+'px Inter, sans-serif';
      text=brief(text,priority? (small?28:36) : small?21:cam.z<2?24:33);
      const w=ctx.measureText(text).width+12,h=size+7;
      const dy=priority? (small?41:32) :18;
      for(const [a,b,c] of [[0,-dy,0],[0,dy,0],[dy,-dy,1],[-dy,-dy,-1],[dy,dy,1],[-dy,dy,-1],[dy,0,1],[-dy,0,-1]]){
        const l=x+a+(c-1)*w/2, r=l+w, t=y+b-h/2, bottom=t+h;
        if(l<2||r>W-2||t<2||bottom>H-2)continue;
        if(placed.some(([X,Y,U,V])=>X<r+6&&l<U+6&&Y<bottom+5&&t<V+5))continue;
        const tx=clamp(x,l+4,r-4);
        ctx.globalAlpha=alpha;
        line(ctx,[[x,y],[tx,y+b]],priority?gold:muted,1);
        if(!priority)circle(x,y,2.4,ink,bg);
        ctx.fillStyle=priority?gold:bg;
        ctx.globalAlpha=priority?1:.86*alpha;
        ctx.fillRect(l,t,w,h);ctx.globalAlpha=alpha;
        ctx.fillStyle=priority?bg:ink;
        ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText(text,l+w/2,y+b+.3);
        ctx.globalAlpha=1;
        if(alpha>.35)labels.push({p,l,r,t,bottom});
        used.add(p);placed.push([l,t,r,bottom]);break;
      }
    }
    label(picked,picked.doc?picked.abbr:picked.title,true);
    if(!picked.doc&&picked.owners.length>1){
      for(const i of picked.owners)label(docs[i],docs[i].abbr);
    }
    // Release document labels in increasing order of measured volume.
    // Reserve the selection and owners first, then fill available space.
    if(cam.z<2.7)for(let i=0;i<large.length;i++){
      const d=large[i];
      const opacity=clamp((2.7-.8*i/large.length-cam.z)*2,0,1);
      if(d!==picked&&!picked.owners?.includes(d.id))label(d,d.abbr,false,opacity);
    }
    if(cam.z>1.8){
      const opacity=clamp((cam.z-1.8)*1.8,0,1);
      if(picked.doc)for(const p of picked.members)label(p,p.title,false,opacity);
      for(const p of heavy) {
        if(used.size>=max)break;
        if(p!==picked)label(p,p.title,false,opacity);
      }
    }
  }
  function overview(){
    if(cam.z<=1.45)return;
    const w=W<510?78:117,h=w*south/east,x=W-w-6,y=H-h-6;
    ctx.save();
    ctx.fillStyle=bg;ctx.fillRect(x-4,y-4,w+8,h+8);
    ctx.translate(x+w/2,y+h/2);
    const r=w/(2*east);
    ctx.scale(r,r);
    texture();
    ctx.strokeStyle=muted;ctx.lineWidth=.75/r;
    ctx.strokeRect(-east,-south,east*2,south*2);
    ctx.beginPath();ctx.rect(-east,-south,east*2,south*2);ctx.clip();
    ctx.strokeStyle=gold;ctx.lineWidth=1.4/r;
    ctx.strokeRect(cam.x-W/2/az,cam.y-H/2/az,W/az,H/az);
    circle(picked.x,picked.y,2.4/r,gold,bg,.8/r);
    ctx.restore();
  }
  function draw(){
    frame=0;
    az=scale*cam.z;
    ctx.setTransform(dpr,0,0,dpr,0,0);
    ctx.fillStyle=bg;ctx.fillRect(0,0,W,H);
    ctx.save();ctx.translate(W/2-cam.x*az,H/2-cam.y*az);ctx.scale(az,az);
    if(interpolating||cam.z<=1.25)texture();else terrain(ctx,az);
    grid(az);ctx.restore();
    measureGrid();drawMarks();drawLabels();overview();
    const note=cam.z>1?'Drag to pan · Fit to return':'Zoom in · Select to inspect';
    const guide=document.querySelector('.m-note');
    if(guide.textContent!==note) guide.textContent=note;
    if(W<510&&cam.z===1&&H>scale*south*2+34){
      ctx.fillStyle=muted;ctx.textAlign='center';ctx.textBaseline='middle';ctx.font='12px Plex, monospace';
      ctx.fillText('Pinch to zoom · Tap a mark',W/2,H-10);
    }
    $('fit').textContent=cam.z.toFixed(1)+'×';
    $('out').disabled=cam.z<=1;
    $('in').disabled=cam.z>=14;
  }
  function schedule(){
    if(!frame) frame=requestAnimationFrame(draw);
  }
  function size(){
    W=map.clientWidth;H=map.clientHeight;dpr=Math.min(devicePixelRatio||1,2);
    map.width=Math.round(W*dpr);map.height=Math.round(H*dpr);
    scale=Math.min((W-(W<510?24:68))/east/2,(H-(W<510?24:58))/south/2);
    cache=null;
    schedule();
  }
  function coords(p){
    return Math.abs(p.lat/rad).toFixed(1)+'°'+(p.lat<0?'S':'N')+' '+Math.abs(p.lon/rad).toFixed(1)+'°'+(p.lon<0?'W':'E');
  }
  function row(p,search=false) {
    const q=p.doc?p.words:p.w;
    const note=p.doc?(search?names[p.origin]+' · '+p.members.length+(p.members.length===1?' mark':' marks'):''):
      (search?brief(p.d.title,46):'')+(p.owners.length>1?(search?' · ':'')+'Shared by '+p.owners.length:'');
    return '<button class="m-row" data-entry="'+(p.doc?p.id:p.id+docs.length)+'"><div>'+esc(brief(p.title,110))+
      (note?'<small>'+esc(note)+'</small>':'')+'</div><span class="m-qty">'+(p.origin==='author'?'':fmt(q))+'</span></button>';
  }
  function inspect(p){
    picked=p;
    const slug=(p.doc?p:p.d).slug, homeSlug=slug==='author'?'about':slug;
    const from=new URLSearchParams(location.search);
    const lens=from.get('doc')===slug?'&lens='+encodeURIComponent(from.get('lens')||'all'):'';
    const passage='../passage/index.html?doc='+homeSlug+lens+(p.doc?'':'&mark='+p.ordinal+'&view=section');
    window.studioCarry({passage,home:'../index.html?doc='+homeSlug+lens});
    $('tip').hidden=true;
    const shared=!p.doc&&p.owners.length>1;
    const href='https://alexrajcoomar.net/'+esc(p.url);
    const heading=p.doc?names[p.origin]:shared?'Shared heading':p.d.origin==='author'?'Author':p.url.includes('#')?'Passage':'Tool';
    const n=p.doc?p.words:p.w;
    const pct=(100*n/totalWords).toFixed(2);
    
    const text=p.doc?'Measured words · '+pct+'% of the corpus':
      (shared?'Words pooled from '+p.owners.length+' documents':'Apportioned words')+' · '+pct+'% of the corpus';
    let metric='<div class="m-number">'+fmt(n)+'</div><p class="m-desc">'+text+'</p>';
    if(p.origin==='author'||p.d?.origin==='author')metric='<p class="m-desc">The Atlas places its author at the north pole. This mark carries no word weight.</p>';
    let list,sub; hoveredOwner=null;
    if (p.doc){
      list=p.members.slice().sort((a,b)=>b.w-a.w).map(v=>row(v)).join('');
      sub=p.members.length+(p.members.length===1?' mark':' marks')+' · pooled weights';
    } else if (shared) {
      sub='Contributions · apportioned words';
      list=p.owners.map((i,j)=>{
        const [words,url]=p.parts[j],d=docs[i];
        return '<div class="m-parts" data-owner="'+i+'"><button class="m-row" data-entry="'+i+'" title="Locate '+esc(d.title)+'"><div>'+
          esc(d.abbr)+'</div><span class="m-qty">'+fmt(words)+'</span><i><b style="width:'+(n?words/n*100:0)+'%"></b></i></button>'+
          '<a href="https://alexrajcoomar.net/'+esc(url)+'" aria-label="Read this heading in '+esc(d.title)+'" target="_blank" rel="noopener">Read</a></div>';
      }).join('')+'<div class="m-sum">Pooled weight <strong>'+fmt(n)+'</strong></div>'+
         '<p class="m-hint">Select a title to locate its document. Read opens the matching heading on Alex’s site.</p>';
    } else {
      list=p.owners.map(i=>row(docs[i])).join('');
      sub=shared?'Owners · document words':'Source · document words';
    }
    const view=(p.doc?'document':p.url.includes('#')?'passage':'work');
    $('info').innerHTML='<div class="m-label m-small">'+heading+'<span class="m-co">'+coords(p)+'</span></div>'+
      '<h2 tabindex="-1">'+esc(brief(p.title,180))+'</h2>'+metric+
      (shared?'':'<a class="m-cta" href="'+href+'" target="_blank" rel="noopener">Read '+view+' on Alex’s site</a>')+
      '<div class="m-sub m-small '+(shared?'m-compact':'')+'">'+sub+'</div>'+list+
      (!p.doc?'<div class="m-sub m-small">Largest marks · words</div>'+heavy.slice(0,5).filter(q=>q!==p).slice(0,4).map(v=>row(v,true)).join(''):'');
    const carry=document.createElement('a');
    carry.href=passage;carry.textContent='Follow in Passage';carry.className='m-cta';
    $('info').append(carry);
    $('info').parentElement.scrollTop=0;
    $('live').textContent=brief(p.title,100)+'. '+fmt(n)+' '+text+'.';
    schedule();
  }
  for(const name of ['pointerover','focusin','pointerout','focusout'])$('info').addEventListener(name,e=>{
    const row=e.target.closest('[data-owner]');
    if(!row)return;
    hoveredOwner=name.endsWith('out')?null:Number(row.dataset.owner);
    schedule();
  });
  let travel=0,settler=0;
  function limit(v){
    v.z=clamp(v.z,1,14);
    if (v.z===1)v.x=v.y=0;
    v.y=clamp(v.y,-south,south);
    const width=project(pi,Math.asin(clamp(-v.y/south,-1,1)))[0];
    v.x=clamp(v.x,-width,width);
    return v;
  }
  function stop(){
    cancelAnimationFrame(travel);
    clearTimeout(settler);
    interpolating=false;
  }
  function fly(target) {
    stop();
    limit(target);
    const start=performance.now(),from=cam;
    $('tip').hidden=true;
    function tick(now){
      const p=stationary.matches?1:clamp((now-start)/520,0,1);
      const t=p*p*(3-2*p);
      cam={x:from.x+(target.x-from.x)*t,y:from.y+(target.y-from.y)*t,z:from.z*(target.z/from.z)**t};
      interpolating=p<1;
      if(interpolating)travel=requestAnimationFrame(tick);
      schedule();
    }
    tick(start);
  }
  function zoom(p){
    inspect(p);
    fly({x:p.x,y:p.y,z:p.doc?3.25:5});
  }
  function reset(){inspect(heavy[0]);fly({x:0,y:0,z:1})}
  function moving(){
    stop();interpolating=true;
    settler=setTimeout(()=>{interpolating=false;schedule()},160);
    schedule();
  }
  function scaleBy(f,x=W/2,y=H/2) {
    const z=clamp(cam.z*f,1,14), diff=(1/cam.z-1/z)/scale;
    cam=limit({x:cam.x+(x-W/2)*diff,y:cam.y+(y-H/2)*diff,z});
    moving();
  }
  function chooseLayer(i){
    layer=i;cache=null;
    $('marks').setAttribute('aria-pressed',String(layer===1));
    $('words').setAttribute('aria-pressed',String(layer===0));
    schedule();
  }
  $('words').onclick=()=>chooseLayer(0);
  $('marks').onclick=()=>chooseLayer(1);
  $('out').onclick=()=>scaleBy(1/1.55);
  $('in').onclick=()=>scaleBy(1.55);
  $('fit').onclick=()=>fly({z:1,x:0,y:0});
  $('home').onclick=reset;
  const searchable=pool.map(p=>p.title.toLowerCase());
  function find(){
    const q=$('search').value.trim().toLowerCase();
    const hits=pool.filter((p,i)=>!q||searchable[i].includes(q));
    $('count').textContent=fmt(hits.length)+(hits.length===1?' result':' results')+' · words';
    const list=$('found');
    list.innerHTML='';list.scrollTop=0;
    let n=0;
    function append(){
      list.querySelector('[data-more]')?.remove();
      list.insertAdjacentHTML('beforeend',hits.slice(n,n+80).map(p=>row(p,true)).join(''));
      n+=80;
      if(n<hits.length){
        list.insertAdjacentHTML('beforeend','<button data-more>Show more</button>');
        list.querySelector('[data-more]').onclick=()=>{let last=list.children[n-1];append();last.nextElementSibling.focus()};
      }
    }
    append();
    if(!hits.length)list.textContent='No matches. Try a shorter phrase.';
  }
  $('search').oninput=find;
  $('find').onclick=()=>{
    $('index').showModal();$('search').value='';find();$('search').focus();
  };
  $('how').onclick=()=>$('guide').showModal();
  for(const btn of document.querySelectorAll('.mer [data-close]'))btn.onclick=()=>btn.closest('dialog').close();
  for(const el of [$('found'),$('info')]){
    el.onclick=e=>{
      const btn=e.target.closest('[data-entry]');
      if(!btn)return;
      $('index').close();
      zoom(pool[Number(btn.dataset.entry)]);
      if(!e.detail)$('info').querySelector('h2').focus({preventScroll:true});
      if(matchMedia('(max-width:960px)').matches&&map.getBoundingClientRect().top<0)
        document.querySelector('.m-chart').scrollIntoView({block:'start'});
    };
  }
  function hit(x,y,near) {
    if(cam.z>1.45&&x>W-(W<510?86:125)&&y>H-(W<510?48:67))return null;
    const label=labels.find(l=>l.l<=x&&l.r>=x&&l.t<=y&&l.bottom>=y);
    if(label)return label.p;
    let target=null;
    for(const p of marks){
      const [a,b]=toScreen(p);
      const d=Math.hypot(a-x,b-y);
      if(d<near){near=d;target=p}
    }
    return target;
  }
  const pointer=e=>{
    const r=map.getBoundingClientRect();
    return {x:e.clientX-r.left,y:e.clientY-r.top};
  };
  const fingers=new Map();
  let origin,drag=false;
  function gesture() {
    const [a,b]=fingers.values();
    return b?{x:(a.x+b.x)/2,y:(a.y+b.y)/2,gap:Math.max(8,Math.hypot(a.x-b.x,a.y-b.y))}:{...a,gap:1};
  }
  map.onpointerdown=e=>{
    if(e.button!==0||fingers.size>1)return;
    stop();
    $('tip').hidden=true;
    map.setPointerCapture(e.pointerId);
    fingers.set(e.pointerId,pointer(e));
    origin={...gesture(),cam};drag=fingers.size>1;
    map.style.cursor='grabbing';
  };
  map.onpointermove=e=>{
    const {x,y}=pointer(e);
    if(!fingers.has(e.pointerId)){
      if(e.pointerType!=='mouse'||fingers.size)return;
      const p=hit(x,y,8);
      map.style.cursor=p?'pointer':'grab';
      const tip=$('tip');
      tip.hidden=!p;
      if(p){
        tip.textContent=brief(p.title,65);
        tip.style.left=clamp(x+14,4,W-tip.offsetWidth-2)+'px';
        tip.style.top=clamp(y+18,4,H-tip.offsetHeight-2)+'px';
      }
      return;
    }
    fingers.set(e.pointerId,{x,y});
    const g=gesture();
    if(!drag&&Math.hypot(g.x-origin.x,g.y-origin.y)<4)return;
    drag=true;
    const z=clamp(origin.cam.z*g.gap/origin.gap,1,14);
    cam=limit({z,x:origin.cam.x+(origin.x-W/2)/scale/origin.cam.z-(g.x-W/2)/scale/z,
      y:origin.cam.y+(origin.y-H/2)/scale/origin.cam.z-(g.y-H/2)/scale/z});
    moving();
  };
  function release(e) {
    if(!fingers.delete(e.pointerId))return;
    if(fingers.size){
      origin={...gesture(),cam};drag=true;return;
    }
    if(!drag&&e.type==='pointerup'){
      const {x,y}=pointer(e),p=hit(x,y,e.pointerType==='mouse'?11:21);
      if(cam.z>1.45&&x>W-(W<510?86:125)&&y>H-(W<510?48:67)){
        const w=W<510?78:117,h=w*south/east;
        fly({z:cam.z,x:(x-W+6+w/2)*2*east/w,y:(y-H+6+h/2)*2*south/h});
      }else if(p) {
        if(p===picked||p.doc)zoom(p);else inspect(p);
      }
    }
    map.style.cursor='grab';schedule();
  }
  map.onpointerup=map.onpointercancel=map.onlostpointercapture=release;
  map.onpointerleave=()=>{$('tip').hidden=true};
  map.addEventListener('wheel',e=>{
    if(e.deltaY>0&&cam.z===1&&!e.ctrlKey)return;
    e.preventDefault();
    const {x,y}=pointer(e);
    $('tip').hidden=true;
    scaleBy(Math.exp(-e.deltaY*(e.deltaMode? .09:.0028)),x,y);
  },{passive:false});
  map.onkeydown=e=>{
    if(e.altKey||e.ctrlKey||e.metaKey)return;
    const delta={ArrowRight:[1,0],ArrowLeft:[-1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];
    if(delta){
      const z=Math.max(1.5,cam.z);
      cam=limit({x:cam.x+delta[0]*85/scale/z,y:cam.y+delta[1]*85/scale/z,z});
      moving();
    }else if(e.key==='Enter')$('find').click();
    else if(e.key==='-'||e.key==='_')scaleBy(1/1.5);
    else if(e.key==='+'||e.key==='=')scaleBy(1.5);
    else if(e.key==='0')reset();
    else return;
    e.preventDefault();
  };
  readTheme();size();
  window.addEventListener('studio-theme',()=>{readTheme();schedule()});
  new ResizeObserver(size).observe(map);
  document.fonts.ready.then(schedule);
  const slug=new URLSearchParams(location.search).get('doc');
  const start=docs.find(d=>d.slug===slug);
  const cursor=new URLSearchParams(location.search).get('mark');
  const found=cursor!==null&&start&&marks.find(p=>p.d===start&&p.ordinal===Number(cursor));
  if(found){inspect(found);cam={x:found.x,y:found.y,z:5}}
  else if(start){inspect(start);cam={x:start.x,y:start.y,z:3.25}}
  else inspect(heavy[0]);
})();
