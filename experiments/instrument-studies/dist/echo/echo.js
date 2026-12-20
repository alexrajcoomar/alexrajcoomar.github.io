(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const pieces = resonanceWorks;
  const terms = Object.keys(pieces[0].hits);
  const plot = $('plot'), ctx = plot.getContext('2d');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const duration = 24;
  let term = terms[0], active = 3, chosen = 12;
  let points = [], events = [], elapsed = 0;
  let audio, bus, startTime, frame, playing = false, nextEvent = 0;
  let pending = 0, pinned = null, nextStrike = 0;
  const strikes = pieces.map((_,i) => {
    const light = document.createElement('span');
    light.className='strike';
    light.style.top=(i+.56)/pieces.length*100+'%';
    $('chart').appendChild(light);
    return {light,time:-1,lit:false};
  });
  const bells = new Map();
  const clamp = n => Math.max(0, Math.min(1, n));
  const property = k => getComputedStyle($('echo')).getPropertyValue('--'+k).trim();
  const pct = n => (100*n).toFixed(1)+'%';

  // Display the recorded paragraph context unchanged. Never interpret it as HTML.
  function inspect(i, j, seek = true) {
    const piece = pieces[i], list = piece.hits[term];
    if (!list.length) return;
    active = i;
    chosen = (j + list.length) % list.length;
    const [offset, , anchor, before, target, after] = list[chosen];
    $('voice').dataset.fraction = offset/piece.n;
    const mark = document.createElement('mark');
    mark.textContent = target;
    $('quote').replaceChildren(before, mark, after);
    $('voice').textContent = piece.pitch+' · '+pct(offset/piece.n)+' through';
    $('source').textContent = piece.title;
    $('source').href = 'https://alexrajcoomar.net/'+piece.url+(anchor?'#'+encodeURIComponent(anchor):'');
    $('source').setAttribute('aria-label', 'Open '+piece.title+' online in a new tab');
    $('match').textContent = (chosen+1)+' / '+list.length;
    $('previous').disabled = $('next').disabled = list.length === 1;
    for(const [k,row] of rows.entries()) row.setAttribute('aria-pressed', String(k===i));
    if(seek) {
      stop();
      position(offset/piece.n*duration);
    }
    draw();
  }

  const rows = pieces.map((piece,i) => {
    const row = document.createElement('button');
    row.className = 'row';
    row.innerHTML = '<span class="row-name"><span class="pitch"></span><span class="name"></span></span><span class="total"></span>';
    row.querySelector('.name').textContent = piece.label;
    row.querySelector('.pitch').textContent = piece.pitch;
    row.title = piece.title;
    row.addEventListener('click', e => {
      const r = plot.getBoundingClientRect();
      const x = e.detail ? (e.clientX - r.left) / r.width : 0;
      const hits = points[i];
      const j = hits.reduce((best,f,k) => Math.abs(f-x)<Math.abs(hits[best]-x)?k:best,0);
      inspect(i,j);
    });
    row.addEventListener('keydown', e => {
      const step = e.key==='ArrowLeft' ? -1 : e.key==='ArrowRight' ? 1 : 0;
      if(!step) return;
      e.preventDefault();
      inspect(i,active===i?chosen+step:step===1?0:-1);
    });
    $('rows').appendChild(row);
    return row;
  });
  const selectors = terms.map(key => {
    const button = document.createElement('button');
    button.textContent = key;
    button.addEventListener('click', () => changeTerm(key));
    $('words').appendChild(button);
    return button;
  });

  function changeTerm(key, initial = false) {
    stop();
    position(0);
    term = key;
    events = [];
    selectors.forEach((b,i)=>b.setAttribute('aria-pressed',String(terms[i]===term)));
    points = pieces.map((piece,i) => {
      const hits = piece.hits[term];
      const row = rows[i];
      row.querySelector('.total').textContent = hits.length;
      row.disabled = !hits.length;
      row.setAttribute('aria-label', piece.label+', '+piece.title+', '+piece.pitch+', '+hits.length+(hits.length===1?' match':' matches')+' for '+term);
      return hits.map(([offset]) => {
        const f = offset/piece.n;
        events.push({ time:f*duration, row:i });
        return f;
      });
    });
    events.sort((a,b)=>a.time-b.time);
    $('tally').textContent = events.length+' exact matches';
    // Preserve the reader's document and relative position when comparing words.
    const old = Number($('voice').dataset.fraction || 0);
    const i = points[active].length ? active : points.findIndex(p => p.length);
    const nearest = points[i].reduce((k,x,n) => Math.abs(x-old)<Math.abs(points[i][k]-old)?n:k, 0);
    inspect(i, initial ? 12 : nearest, false);
  }

  // A broad and a narrow Gaussian envelope share the same spatial scale on every row.
  // Each fine line is a contour inside that envelope, never a separate observation.
  function draw() {
    const {width:w,height:h} = plot.getBoundingClientRect();
    if(!w || !h || !points.length) return;
    const dpr = Math.min(2,window.devicePixelRatio || 1);
    plot.width = Math.round(w*dpr);
    plot.height = Math.round(h*dpr);
    ctx.setTransform(dpr,0,0,dpr,0,0);
    const rowH = h/pieces.length;
    const lit = property('aqua'), low = property('quiet'), ink = property('metre');
    const gold = property('gold'), line = property('line');
    ctx.strokeStyle = line;
    ctx.lineWidth = 1;
    for(let i=0;i<=100;i++){
      const x = Math.round(i*w/100)+.5;
      ctx.globalAlpha = i%25===0 ? .67 : i%5===0 ? .33 : .87;
      ctx.beginPath();
      ctx.moveTo(x,0); ctx.lineTo(x, i%5===0?h:4);
      ctx.moveTo(x,h); ctx.lineTo(x,h-4);
      ctx.stroke();
    }
    const res = Math.ceil(w*dpr);
    const nLines = w<400 ? 8 : 13;
    for(let i=0;i<points.length;i++){
      const selected = active===i;
      const color = selected ? gold : lit;
      const y = rowH*(i+.56);
      const peaks = new Float32Array(res+1), halos = new Float32Array(res+1);
      const sigma = Math.max(.006*w, 2.2);
      for(const p of points[i]) {
        const mid = p*res;
        const spread = sigma * res/w;
        const end = Math.min(res,Math.ceil(mid+spread*11));
        for(let j=Math.max(0, Math.floor(mid-spread*11));j<=end;j++) {
          const t = (j-mid)/spread;
          peaks[j] += Math.exp(-.5*t*t);
          halos[j] += Math.exp(-t*t/20);
        }
      }
      for(let j=0;j<=res;j++) {
        // Smooth saturation preserves compact clusters without clipping peak tips.
        peaks[j] = rowH*.477*(1-Math.exp(-(.68*peaks[j]+.088*halos[j])));
        halos[j] = rowH*.31*(1-Math.exp(-.27*halos[j]));
      }
      ctx.lineWidth=1;
      ctx.strokeStyle = selected?gold:low;
      ctx.globalAlpha = .55;
      ctx.beginPath(); ctx.moveTo(0,y);ctx.lineTo(w,y);ctx.stroke();
      if(!points[i].length) continue;
      ctx.fillStyle = color;
      ctx.globalAlpha = .06;
      ctx.beginPath();ctx.moveTo(0,y);
      for(let j=0;j<=res;j++) ctx.lineTo(j*w/res,y-peaks[j]);
      for(let j=res;j>=0;j--) ctx.lineTo(j*w/res,y+peaks[j]*.66);
      ctx.closePath(); ctx.fill();
      for(let k=0;k<=nLines;k++){
        const t = k/nLines;
        ctx.beginPath();
        ctx.strokeStyle = selected?gold:(k>nLines*.6?lit:low);
        ctx.lineWidth = k===nLines?1.2:.75;
        ctx.globalAlpha = k===nLines?.96:k===0?.7:.37;
        for(let j=0;j<=res;j++) {
          if(peaks[j]<.32 && halos[j]<.3) {continue;}
          const x = j*w/res;
          const spread = Math.sin(Math.PI*t)*halos[j]*.73;
          const offset = spread*Math.sin(2*Math.PI*(x/sigma*.105 + .86*t));
          const val = y-(t*1.66-.66)*peaks[j]+offset;
          if(!j || (peaks[j-1]<.32 && halos[j-1]<.3)) ctx.moveTo(x,val);
          else ctx.lineTo(x,val);
        }
        ctx.stroke();
      }
      for(let k=0;k<points[i].length;k++){
        const f=points[i][k], x=f*w, top=y-peaks[Math.round(f*res)];
        ctx.strokeStyle=color;ctx.globalAlpha=.53;ctx.lineWidth=.8;
        ctx.beginPath();ctx.moveTo(x,top);ctx.lineTo(x,y+(y-top)*.66);ctx.stroke();
        ctx.fillStyle=selected?gold:ink;ctx.globalAlpha=1;
        ctx.beginPath();ctx.arc(x,top,selected&&chosen===k?3.5:w>500?2.1:1.7,0,Math.PI*2); ctx.fill();
        if(selected&&chosen===k){
          $('focus-spot').style.left=x+'px';
          $('focus-spot').style.top=top+'px';
          $('focus-spot').hidden=false;
        }
      }
    }
    ctx.globalAlpha=1;
  }

  // Hold one passage while finding the closest occurrence in a different work.
  // This compares narrative position only. No thematic similarity is assumed.
  function compare() {
    if(pinned) {
      pinned = null;
    } else {
      const f = points[active][chosen];
      let best, distance = Infinity;
      points.forEach((row,i) => {
        if(i===active) return;
        row.forEach((x,j) => {
          if(Math.abs(x-f)<distance) {
            distance = Math.abs(x-f);
            best = [i,j];
          }
        });
      });
      if(!best) return;
      pinned = {term,active,chosen};
      $('pinned-meta').textContent = 'Pinned · '+$('voice').textContent;
      $('pinned-source').textContent = $('source').textContent;
      $('pinned-source').href = $('source').href;
      $('pinned-quote').replaceChildren(...Array.from($('quote').childNodes, n=>n.cloneNode(true)));
      inspect(...best);
    }
    $('pinned').hidden = !pinned;
    $('compare').textContent = pinned ? 'End comparison' : 'Compare passages';
    $('compare').setAttribute('aria-expanded',String(Boolean(pinned)));
    if(pinned) $('pinned').scrollIntoView({block:'nearest'});
  }
  $('compare').onclick = compare;
  $('restore').onclick = () => {
    changeTerm(pinned.term);
    inspect(pinned.active, pinned.chosen);
    compare();
    $('compare').focus();
  };

  // Prepare seven short bell samples once. Playback runs on the audio clock.
  function bell(i) {
    if(bells.has(i)) return bells.get(i);
    const rate = audio.sampleRate, f = 440*Math.pow(2,(pieces[i].midi-69)/12);
    const buffer = audio.createBuffer(1,Math.ceil(rate*1.5),rate);
    const sample = buffer.getChannelData(0);
    for(let j=0;j<sample.length;j++) {
      const t = j/rate, a = Math.PI*2*f*t;
      const body = Math.sin(a)+.19*Math.sin(2.004*a)*Math.exp(-5*t)+.11*Math.sin(3.98*a)*Math.exp(-9*t);
      sample[j] = body*Math.exp(-5*t)*Math.min(1,t/.006)*Math.min(1,(sample.length-1-j)/300);
    }
    bells.set(i,buffer);
    return buffer;
  }
  function position(t) {
    elapsed = Math.max(0,Math.min(duration,t));
    const f = elapsed/duration;
    $('position').value = Math.round(f*1000);
    $('position').style.setProperty('--progress',100*f+'%');
    $('position').setAttribute('aria-valuetext',elapsed.toFixed(1)+' seconds of '+duration);
    $('clock').textContent = '0:'+String(Math.floor(elapsed)).padStart(2,'0')+' / 0:'+duration;
    $('needle').hidden = !f||reduced.matches;
    $('needle').style.left = 100*f+'%';
  }
  function setPlaying(on) {
    playing = on;
    $('play').querySelector('span').textContent = on ? 'Pause' : 'Play score';
    $('play').querySelector('path').setAttribute('d',on?'M4 3h4v14H4zm8 0h4v14h-4z':'M4 2 L18 10 L4 18Z');
  }
  function stop(finished=false) {
    pending++;
    if(!playing) return;
    cancelAnimationFrame(frame);
    strikes.forEach(s=>{s.light.style.opacity=0;s.lit=false;});
    const finalBus = bus, now = audio.currentTime;
    if(!finished) {
      position(now-startTime);
      finalBus.gain.setTargetAtTime(0,now,.008);
    }
    setTimeout(()=>finalBus.disconnect(),finished?1600:70);
    setPlaying(false);
  }
  function tick() {
    if(!playing) return;
    const current = audio.currentTime-startTime;
    while(nextEvent<events.length && events[nextEvent].time<current+.15){
      const {time,row} = events[nextEvent++];
      const note = audio.createBufferSource();
      note.buffer=bell(row);
      note.connect(bus);
      note.start(startTime+time);
    }
    if(!reduced.matches) {
      while(nextStrike<events.length && events[nextStrike].time <= current) {
        const {time,row} = events[nextStrike++];
        const s = strikes[row];
        s.time = time;
        s.lit = true;
        s.light.style.left = (100*time/duration)+'%';
        s.light.dataset.active=String(active===row);
      }
      for(const s of strikes) if(s.lit) {
        const opacity = Math.max(0,1-(current-s.time)/.5);
        s.light.style.opacity = opacity*opacity;
        s.lit = opacity>0;
      }
    }
    if(!reduced.matches || Math.floor(current)!==Math.floor(elapsed)) position(current);
    if(current>=duration) { position(duration); stop(true); return; }
    frame=requestAnimationFrame(tick);
  }
  async function play() {
    if(playing) { stop(); return; }
    const run=++pending;
    try {
      if (!audio) audio = new (window.AudioContext || window.webkitAudioContext)();
      await audio.resume();
      if(run!==pending) return;
      pieces.forEach((_,i)=>bell(i));
      $('status').textContent='';
      bus=audio.createGain();bus.gain.value=.085;
      bus.connect(audio.destination);
      if(elapsed>=duration) position(0);
      startTime=audio.currentTime-elapsed+.035;
      nextEvent=events.findIndex(e=>e.time>=elapsed-.0001);
      if(nextEvent<0) nextEvent=events.length;
      nextStrike = nextEvent;
      setPlaying(true);
      tick();
    } catch {
      stop();
      $('status').textContent='This browser could not start audio. All passages are still available.';
    }
  }

  $('previous').onclick=()=>inspect(active,chosen-1);
  $('next').onclick=()=>inspect(active,chosen+1);
  $('play').onclick=play;
  $('reset').onclick=()=>{ stop(); position(0); };
  $('position').oninput=e=>{ stop(); position(duration*e.target.value/1000); };
  $('help').onclick=()=>{ stop(); $('guide').showModal(); };
  document.addEventListener('visibilitychange',()=>{ if(document.hidden) stop(); });
  window.addEventListener('pagehide',()=>stop());
  window.addEventListener('studio-theme',draw);
  new ResizeObserver(draw).observe(plot);
  changeTerm(term,true);
})();
