// npm Playwright and Chromium. Test all five static entry points without a server.
const {chromium}=require('playwright'),path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
const base='https://instruments.test/', dist=path.join(__dirname,'../dist');
const capture=process.argv.includes('--capture'),out=path.join(__dirname,'../previews');
const faults=[];
async function run(browser,width,height,light=false){
 const mobile=width<700;
 const p=await browser.newPage({viewport:{width,height},deviceScaleFactor:mobile?2:1,hasTouch:mobile,isMobile:mobile,reducedMotion:mobile?'reduce':'no-preference'});
 p.setDefaultTimeout(6500);
 p.on('pageerror',e=>faults.push(e.message));p.on('console',e=>{if(e.type()==='error')faults.push(e.text())});
 await p.addInitScript(l=>{localStorage.setItem('ar-theme',l?'light':'dark');const f=window.requestAnimationFrame;window.requested=0;window.requestAnimationFrame=a=>{requested++;return f.call(window,a)}},light);
 await p.route('**/*',r=>{
   const u=new URL(r.request().url()),file=path.join(dist,u.pathname);
   if(u.origin!==base.slice(0,-1)||!fs.existsSync(file)){faults.push(u.href);return r.abort()}
   return r.fulfill({path:file});
 });
 const load=async url=>{await p.goto(base+url);await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(800)};
 const check=async tag=>{
   const [sw,f]=await p.evaluate(()=>[document.documentElement.scrollWidth,requested]);assert(sw<=width,tag+': overflow '+sw+' vs '+width);
   if(capture&&[390,1440].includes(width)){fs.mkdirSync(out,{recursive:true});await p.screenshot({path:path.join(out,tag+'-'+width+'-'+(light?'light':'dark')+'.png')})}
   await p.waitForTimeout(1000);assert.equal(await p.evaluate(()=>requested),f,tag+' idle');console.log('ok',tag,width,light?'light':'dark')
 };
 const tap=selector=>mobile?p.tap(selector):p.click(selector);
 for(const [name,dir] of Object.entries({sphere:'',passage:'passage/',meridian:'atlas/',threshold:'proof/',resonance:'echo/'})){
   await load(dir+'index.html');await check(name);
   await tap('.ar-grid');assert.equal(await p.locator('#gallery a[data-to]').count(),5);await p.keyboard.press('Escape');
   await tap('#ar-theme');assert.equal(await p.getAttribute('html','data-theme'),light?'dark':'light');await tap('#ar-theme');
   if(name==='sphere'){
     await tap('#guide');await tap('#key button');
     for(const [id,n] of await p.evaluate(()=>CORPUS.roles.map(r=>[r.id,r.pieces.length]))){await p.selectOption('#lens',id);assert.equal(await p.locator('.entry').count(),n)}
     await p.selectOption('#lens','audit');await p.waitForTimeout(700);await p.focus('canvas');await p.keyboard.press('Enter');assert(await p.isVisible('#peek'));await p.keyboard.press('Escape');
     await tap('.entry:nth-child(2)');await p.waitForURL('**/passage/index.html*');assert(p.url().includes('doc=flagged-in-hindsight&lens=audit'));await tap('#shelf');assert.equal(await p.textContent('#fraction'),'02 / 12');
   }else if(name==='passage'){
     await tap('#advance');await p.locator('#scrub').focus();await p.keyboard.press('Home');for(let n=0;n<10;n++)await p.keyboard.press('ArrowRight');await tap('#advance');await p.waitForTimeout(700);assert((await p.textContent('h2')).includes('Sino-Forest'));
     await check('section');await p.goBack();assert.equal(await p.textContent('h2'),'Flagged in Hindsight');await tap('#text');await tap('#onAtlas');await p.waitForTimeout(450);
     assert((await p.textContent('#m-info h2')).includes('Sino-Forest'));
     await tap('.ar-grid');await tap('#gallery [data-to=passage]');await p.waitForURL('**/passage/index.html*');assert((await p.textContent('h2')).includes('Sino-Forest'));
     await tap('#find');await p.fill('#query','five shall paragraphs');await tap('#results button:first-child');assert((await p.textContent('h2')).includes('Five Shall'));
   }else if(name==='meridian'){
     assert((await p.textContent('#m-info')).includes('34,062'));await tap('#m-marks');await tap('#m-in');await p.waitForTimeout(650);assert((await p.textContent('#m-fit'))!=='1.0×')
   }else if(name==='threshold'){
     await tap('.presets button:first-child');assert.equal(await p.textContent('#cut-value'),'−2.22');assert((await p.textContent('#judgment')).includes('above'));
   }else{
     await tap('#play');await p.waitForTimeout(200);await tap('#play');await tap('#compare');assert.equal(await p.getAttribute('#compare','aria-expanded'),'true')
   }
 }
 await load('research.html');assert.equal(await p.locator('img').count(),4);
 await p.close()
}
(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/chromium'});
 try{await Promise.all([run(b,390,844),run(b,1440,900),run(b,1440,900,true),run(b,390,844,true)]);assert.deepEqual(faults,[])}finally{await b.close()}
})().catch(e=>{console.error(e,faults);process.exitCode=1})
