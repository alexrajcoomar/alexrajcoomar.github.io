(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  if (typeof filing==='undefined') { $('failure').hidden=false; return; }
  const {t,p,weights,terms,reference,intercept,names} = filing;
  const order = ['DSRI','GMI','AQI','SGI','DEPI','SGAI','LVGI','TATA'];
  const fmt = (x,d=2,signed=false) => (x<0 ? '−' : signed ? '+' : '') + Math.abs(x).toFixed(d);
  const n = x => x.toLocaleString('en-CA');
  const titles = ['Cash-flow accruals','Working capital','Working capital','Timber as a hard asset'];
  const subtitles = ['Recorded model','Excluding timber depletion','Including timber depletion','Cash-flow accruals'];
  const reasons = () => [
    'Operating cash flow exceeded income from continuing operations. The resulting negative accruals pull the score down.',
    'Leaving timber depletion out of the working-capital calculation turns accruals positive and raises the score.',
    'Deducting timber depletion in the working-capital calculation lowers the score by '+fmt(models[1].M-models[2].M)+' points compared with leaving it out.',
    'Counting timber alongside property in both years raises the asset quality index from '+fmt(models[0].AQI)+' to '+fmt(models[3].AQI)+'. Accruals stay fixed.'
  ];
  const letter = i => 'ABCD'[i];
  let selected = 0, term = 'TATA', cut = -1.78;
  const diff = k => t[k]-p[k];
  const gross = y => (y.sales-y.cogs)/y.sales;
  const rate = y => y.dep/(y.dep+y.ppe);
  const lev = y => (y.cl+y.ltd)/y.ta;
  const asset = (y,hard) => 1-(y.ca+y.ppe+(hard ? y.timber : 0))/y.ta;
  const accruals = (diff('ca')-diff('cash'))-(diff('cl')-diff('cur_ltd')-diff('tax'))-t.dep;
  function compute(i,income=t.ico){
    const model = {
      DSRI: (t.ar/t.sales)/(p.ar/p.sales),
      GMI: gross(p)/gross(t), AQI: asset(t,i===3)/asset(p,i===3), SGI:t.sales/p.sales,
      DEPI:rate(p)/rate(t), SGAI:(t.sga/t.sales)/(p.sga/p.sales), LVGI:lev(t)/lev(p),
      TATA: (i===1 ? accruals : i===2 ? accruals-t.depletion : income-t.cfo)/t.ta
    };
    model.M = intercept + order.reduce((s,k)=>s+model[k]*weights[k],0);
    return model;
  }
  // Full precision is authoritative, even when the dial's two decimals coincide.
  const models = titles.map((_,i)=>compute(i));
  if (models.some((model,i)=>Object.keys(model).some(k=>!(Math.abs(model[k]-reference[i][k])<1e-10)))) {
    $('failure').hidden=false; return;
  }
  const face = $('face');
  const pi = Math.PI;
  // One linear scale. The left stop is -2.40, the right stop -1.20.
  const theta = v => pi*(v+1.20)/1.20;
  const pt = (v,r) => [330 + Math.cos(theta(v))*r, 325 + Math.sin(theta(v))*r].map(v=>v.toFixed(2)).join(' ');
  const arc = (start,end,r) => 'M'+pt(start,r)+' A'+r+' '+r+' 0 0 1 '+pt(end,r);
  const radial = (v,r1,r2)=>'M'+pt(v,r1)+' L'+pt(v,r2);
  const textAt = (v,r,value,cls) => '<text transform="translate('+pt(v,r)+')" class="'+cls+'">'+value+'</text>';
  function drawScale(){
    let ticks = '', subdivisions = '', grids = '', labels = '';
    for(let i=0; i<=120; i++){
      const val = (i-240)/100;
      ticks += radial(val,300,i%10===0?272:i%5===0?279:289);
      if(i%10===0) {
        grids += radial(val,136,236);
        labels += textAt(val,255,fmt(val,1),'graduation '+(i%20?'minor':''));
      }
      if(i<120) for(let a=1;a<5;a++) subdivisions += radial(val+.002*a,311,307);
    }
    face.innerHTML = `
    <defs>
      <radialGradient id="wash" cx=".5" cy="1" r=".55" gradientTransform="translate(0 -1) scale(1 2)">
        <stop offset=".43" stop-color="var(--blue)" stop-opacity=".01"/>
        <stop offset=".77" stop-color="var(--blue)" stop-opacity=".09"/>
        <stop offset="1" stop-color="var(--blue)" stop-opacity=".015"/>
      </radialGradient>
      <pattern id="shade" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(35)">
        <path d="M0 0V6" stroke="var(--gold)" stroke-width="2" opacity=".56"/>
      </pattern>
    </defs>
    <path d="${arc(-2.4,-1.2,312)} Z" fill="url(#wash)"/>
    <g fill="none" stroke="var(--muted)">
      <path d="${subdivisions}" stroke-width=".8" opacity=".7"/>
      <path d="${ticks}" stroke-width="1.3"/>
      <path d="${grids}" opacity=".48" stroke-dasharray="2 4"/>
      <path d="${[133,139,201,212,226,238,272,301,315].map(r=>arc(-2.4,-1.2,r)).join('')}" opacity=".55"/>
      <path d="M15 325H58 M92 325H197 M463 325H568 M602 325H645" />
    </g>
    <path id="zone" fill="url(#shade)"/>
    <path id="edge" fill="none" stroke="var(--gold)" stroke-width="2"/>
    <path id="selection" fill="none" stroke="var(--blue)" stroke-width="2.5"/>
    <g id="hand">
      <path d="M-3 -137 L-2 -237 H2 L3 -137Z M-2 -272 L-1 -301 H1 L2 -272Z M-9 -321H9L0 -302Z" fill="var(--gold)"/>
      <circle cx="0" cy="-137" r="5.5" fill="var(--bg)" stroke="var(--gold)" stroke-width="3"/>
    </g>
    ${labels}
    ${models.map(({M},i)=>`<g class="point" id="point${i}" transform="translate(${pt(M,222)})">
      <circle r="15" fill="var(--blue)" class="halo"/>
      <circle r="6.5" fill="var(--bg)" stroke="currentColor" stroke-width="3"/>
    </g>${textAt(M,180,letter(i),'letter code'+i)}`).join('')}
    <text x="330" y="230" class="descriptor" id="model"></text>
    <text x="330" y="275" id="score"></text>
    <text x="330" y="321" id="result"></text>`;
  }
  function drawCut(){
    cut = Number($('cut').value);
    const {M} = models[selected], flagged = M>cut;
    const hits = models.filter(m=>m.M>cut).length;
    $('hand').setAttribute('transform','translate(330 325) rotate('+((cut+1.8)*150)+')');
    $('zone').setAttribute('d',arc(cut,-1.2,237)+' L'+pt(-1.2,202)+' A202 202 0 0 0 '+pt(cut,202)+'Z');
    $('edge').setAttribute('d',arc(cut,-1.2,237));
    $('cut-value').textContent=fmt(cut);
    const overlap=models.findIndex(m=>fmt(m.M)===fmt(cut));
    $('hint').textContent=overlap<0 ? 'Drag for a custom cut-off. Tap A–D to compare.' :
      letter(overlap)+' rounds to this cut-off. Its score is '+fmt(models[overlap].M,6)+'.';
    $('score').textContent=fmt(M,selected===overlap?4:2);
    $('score').classList.toggle('precise',selected===overlap);

    $('cut').setAttribute('aria-valuetext',fmt(cut));
    $('result').textContent=flagged?'FLAG':'NO FLAG';
    $('result').style.fill=flagged?'var(--gold)':'var(--ink)';
    $('count').textContent=hits+' of 4 flagged';
    $('judgment').textContent=fmt(M,4)+' is '+fmt(Math.abs(M-cut),4)+' '+(flagged?'above':'below')+' the cut-off.';
    $('summary').textContent=titles[selected]+', '+subtitles[selected]+'. '+$('judgment').textContent+' '+$('result').textContent+'. '+$('count').textContent+'.';
    document.querySelectorAll('.proof .presets button').forEach(b=>b.setAttribute('aria-pressed',Number(b.value)===cut));
    models.forEach(({M},i)=>{
      const hit = M>cut;
      $('status'+i).textContent=hit?'Flag':'No flag';
      $('status'+i).classList.toggle('flag',hit);
    });
  }
  function select(i){
    selected=i;
    const {M} = models[i];
    $('model').textContent=letter(i)+' / M-SCORE';
    $('reason').textContent=reasons()[i];
    $('selection').setAttribute('d', radial(M,198,237)+radial(M,272,315));
    models.forEach((_,j)=>{
      $('point'+j).classList.toggle('current',j===i);
      face.querySelector('.code'+j).classList.toggle('current',j===i);
      $('pick'+j).setAttribute('aria-pressed',j===i);
    });
    drawCut();
    ledger(i===3?'AQI':'TATA');
  }
  function ledger(k){
    term = k;
    const m = models[selected];
    $('treatment').textContent=titles[selected]+' · '+subtitles[selected]+'.';
    $('total').textContent=fmt(m.M,6);
    order.forEach(key=>{
      const v=m[key]*weights[key], button=$('term-'+key);
      button.setAttribute('aria-pressed',term===key);
      button.querySelector('.ratio').textContent=fmt(m[key],4);
      button.querySelector('.weight').textContent=fmt(weights[key],3,true);
      button.querySelector('.value').textContent=fmt(v,4,true);
      button.querySelector('i').style.cssText='width:'+Math.abs(v)*47+'%;'+(v<0?'right:67%':'left:33%')+';background:'+(v<0?'var(--gold)':'var(--blue)');
    });
    const hard = selected===3;
    const wc = selected===1 || selected===2;
    const inc = selected===2;
    const frac=(y,a,b)=>'('+n(y[a])+' ÷ '+n(y[b])+')';
    const gm=y=>'[('+n(y.sales)+' − '+n(y.cogs)+') ÷ '+n(y.sales)+']';
    const aq=y=>'[1 − ('+n(y.ca)+' + '+n(y.ppe)+(hard?' + '+n(y.timber):'')+') ÷ '+n(y.ta)+']';
    const dp=y=>'['+n(y.dep)+' ÷ ('+n(y.dep)+' + '+n(y.ppe)+')]';
    const lv=y=>'[('+n(y.cl)+' + '+n(y.ltd)+') ÷ '+n(y.ta)+']';
    const equation = {
      DSRI:['ar sales','Receivables per dollar of sales in 2010 divided by the same ratio in 2009.',frac(t,'ar','sales')+' ÷ '+frac(p,'ar','sales')],
      GMI:['sales cogs','Prior gross margin divided by current gross margin.',gm(p)+' ÷ '+gm(t)],
      AQI:['ca ppe '+(hard?'timber ':'')+'ta','Compare the fraction of assets left after removing current assets and net capital assets'+(hard?' plus timber holdings.':'.'),aq(t)+' ÷ '+aq(p),'Current assets already include short-term deposits. Counting them again would distort this ratio.'],
      SGI:['sales','Divide current revenue by prior revenue.',n(t.sales)+' ÷ '+n(p.sales)],
      DEPI:['dep ppe','Prior depreciation rate divided by current rate. All four readings keep timber depletion out of this term.',dp(p)+' ÷ '+dp(t)],
      SGAI:['sga sales','Selling, general and administrative costs per dollar of sales, current over prior.',frac(t,'sga','sales')+' ÷ '+frac(p,'sga','sales')],
      LVGI:['cl ltd ta','Current liabilities plus long-term debt as a share of assets, current over prior.',lv(t)+' ÷ '+lv(p)],
      TATA:wc ? ['ca cash cl cur_ltd tax dep '+(inc?'depletion ':'')+'ta',
        'Subtract the changes in cash and adjusted current liabilities from the change in current assets. Deduct depreciation'+(inc?' and timber depletion':'')+', then divide by total assets.',
        '[('+n(diff('ca'))+' − '+n(diff('cash'))+') − ('+n(diff('cl'))+' − '+n(diff('cur_ltd'))+' − '+n(diff('tax'))+') − '+n(t.dep)+(inc?' − '+n(t.depletion):'')+'] ÷ '+n(t.ta),
        'Each change is FY2010 less FY2009. Adjusted current liabilities exclude current debt and tax payable. Depreciation, any depletion and total assets use FY2010 alone.'] :
        ['ico cfo ta','Subtract operating cash flow from income from continuing operations. Divide by total assets, all in FY2010.',
         '('+n(t.ico)+' − '+n(t.cfo)+') ÷ '+n(t.ta),
         'The model uses US$'+(t.ico/1000).toFixed(3)+' million from continuing operations. Net income of US$'+(t.net_income/1000).toFixed(3)+' million would give a different result.']
    }[k];
    $('term-name').textContent=k+' / '+terms[k];
    $('definition').textContent=equation[1];
    $('calculation').innerHTML=equation[2]+' ≈ '+fmt(m[k],6)+'<br>× '+fmt(weights[k],3)+' ≈ '+fmt(m[k]*weights[k],6,true)+' points';
    $('amounts').innerHTML=equation[0].split(' ').map(key=>'<tr><td>'+names[key]+'</td><td>'+n(t[key])+'</td><td>'+(p[key]===undefined?'Unused':n(p[key]))+'</td></tr>').join('');
    $('extra').textContent=equation[3]||'FY2009 amounts come from the comparative column of the FY2010 release.';
  }
  $('options').innerHTML = models.map(({M},i)=>`<button type="button" id="pick${i}">
    <span class="badge">${letter(i)}</span><span class="title">${titles[i]}<small>${subtitles[i]}</small></span>
    <span class="value">${fmt(M)}</span><span class="status" id="status${i}"></span></button>`).join('');
  models.forEach((_,i)=>$('pick'+i).onclick=()=>select(i));
  $('terms').innerHTML=order.map(k=>`<button type="button" id="term-${k}" class="line">
    <span>${k}</span><span class="ratio"></span><span class="weight"></span><span class="bar" aria-hidden="true"><i></i></span><span class="value"></span></button>`).join('');
  order.forEach(k=>$('term-'+k).onclick=()=>{
    ledger(k);
    if(window.matchMedia('(max-width:980px)').matches){
      $('source-detail').focus({preventScroll:true});
      $('source-detail').scrollIntoView({block:'start'});
    }
  });
  const fields=['net_income','ico'];
  $('candidates').innerHTML=fields.map(key=>'<button type="button" aria-pressed="false" id="try-'+key+'"><span>'+names[key]+'</span>'+n(t[key])+'</button>').join('');
  fields.forEach(key=>$('try-'+key).onclick=()=>{
    const trial=compute(0,t[key]);
    const pass=trial.M.toFixed(6)===reference[0].M.toFixed(6);
    fields.forEach(k=>$('try-'+k).setAttribute('aria-pressed',k===key));
    $('check-heading').textContent=(pass?'Match':'Mismatch')+' · '+fmt(trial.M,6);
    $('check-heading').style.color=pass?'var(--blue)':'var(--gold)';
    $('check-details').textContent=pass?'The cash-flow formula calls for income from continuing operations. All six decimals agree with the recorded score.':
       'Net income adds US$'+n((t.net_income-t.ico)*1000)+' to the numerator. The score moves by '+fmt(trial.M-reference[0].M,6,true)+' points. A check on the two flags alone would miss the error.';
  });
  $('challenge').hidden=false;
  document.querySelectorAll('.proof .presets button').forEach(b=>b.onclick=()=>{ $('cut').value=b.value; drawCut(); });
  $('cut').oninput=drawCut;
  let drag=null, hit=-1, startX, startY, rect;
  function place(e){
    const f=660/rect.width;
    const dx=(e.clientX-rect.left)*f-330, dy=(e.clientY-rect.top)*f-325;
    if(Math.hypot(dx,dy)<125) return;
    const angle=Math.atan2(Math.min(-0.001,dy),dx);
    const value=(-1.2+1.2*angle/pi).toFixed(2);
    if(Number(value)===cut) return;
    $('cut').value=value;
    drawCut();
  }
  face.onpointerdown=e=>{
    if(!e.isPrimary||e.button!==0) return;
    face.setPointerCapture(e.pointerId); drag=e.pointerId;
    startX=e.clientX; startY=e.clientY;
    rect=face.getBoundingClientRect();
    const f=660/rect.width;
    const x=(startX-rect.left)*f, y=(startY-rect.top)*f;
    hit=models.findIndex(({M})=>{
      const [mx,my]=pt(M,201).split(' ').map(Number);
      return Math.hypot(x-mx,y-my)<34;
    });
    if(hit<0) place(e);
  };
  face.onpointermove=e=>{
    if(e.pointerId!==drag) return;
    if(hit>=0 && Math.hypot(e.clientX-startX,e.clientY-startY)<6) return;
    hit=-1; place(e);
  };
  face.onpointerup=e=>{
    if(e.pointerId!==drag) return;
    if(hit>=0) select(hit);
    drag=null;
  };
  face.onlostpointercapture=e=>{if(e.pointerId===drag) drag=null;};
  window.addEventListener("resize",()=>{drag=null;});
  drawScale(); select(0); $('instrument').hidden=false;
})();
