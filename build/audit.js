/* Measure in a browser what the generated pages claim about themselves.

   The register on the controls page prints these results beside the claims
   they test. Each page is measured against a fingerprint of its inputs, computed
   by build/claims.py so the browser and the build agree on what "the same
   page" means; a page whose inputs moved since its record is measured again,
   the rest are kept. Results go to content/audit.json.

   Per page (every listed piece, the transcripts and the generated pages):
     ext    requests made, and how many left this origin
     idle   frames requested, and canvas drawing calls made, in the second
            after the page settled
     fit    whether the document is wider than a 320px viewport, at load
            and again after the page has been scrolled to its foot, or cuts
            off content at the window's edge where it clips its own overflow
     errors console errors and uncaught exceptions, counted in every
            browser the page is opened in by this audit, not only the first
   The editor (admin.html), hand-maintained, on its own terms:
     admin  console errors, uncaught exceptions and failed requests, served
            from this tree with no connection saved; the tabs, the search and
            the theme button; what the connection form stores and where; then,
            connected through a stub of GitHub's API that serves this tree's
            content and refuses every write, the list, the search, the editor,
            an edit, the guard without a token, the files and the site text
   On the home page:
     descent   each role link under "Work by role" pressed, at 1440 and at
               390: the page lands on that role's scene with its
               heading in view and uncovered, the side locator names that
               role and the sphere faces the scene's document (where the
               locator is shown), its drawing says the answer the page was
               written with, though the reader never scrolled through it,
               the sphere is as large at the top as it was on arrival,
               and once the scroll has stopped no frame is requested and no
               canvas is drawn
     idle      (the home page's part) the second after each role link has
               landed, frames and canvas calls
     lens      a role chosen in the address (?lens=) at eight widths: its
               beacons placed, clear of each other, inside the sphere's box
     scenes    each drawing the page is made of, photographed alone in both
               themes at 1440 and at 390: the globe, the audit forest (and
               each of its four marked trees), the tax zero, the FP&A map,
               the price steps, the sampling dial and the flat map that ends
               the page. A drawing that is missing, hidden or
               blank (a canvas a script error left empty) has no detail
               and fails, whether or not anything reached the console
     contrast  every line of text over the audit forest, both themes, 1440
               and 390: its colour against the pixels actually drawn under
               its glyphs, the forest photographed with the text made
               transparent; the ground behind 99 in 100 of a line's glyph
               pixels must give 4.5:1 (the single worst pixel is recorded)
     jump      under prefers-reduced-motion each role link pressed at 1440
               and at 390: one jump to the scene, no position between, no
               animation running, and no frame or canvas call after it
     hands     the controls a reader works, the headline's word and the digit
               its four lines let a reader change, a second reading of the
               audit, the zero pulled apart, and each side of the price test
               counted equally, at 1440 and at 390: each reaches its end
               state and asks for no frame once it has; and at 1440 under
               prefers-reduced-motion each arrives with no frame at all
     held      the globe in the reader's hand, by mouse, key and finger: the
               place taken hold of stays under the pointer, a throw is one
               movement that ends on a piece and names it, a hand that rests
               throws nothing, and the page's own scroll is never caught
     lamp      the light a turn of the globe ends in: there after the button,
               a key, a role and a throw, in both themes, out within a second
               and a half, no frame left running, and the picture after it the
               one a reader who asked for less motion has at once; none on
               load, none for a scroll alone, none under reduced motion
     gate      the opening beside the globe that leads to the islands, at 2000,
               1440 and 1024 wide: shut it is small and stands clear of every
               word; pointed at it opens, let go it shuts, each within two
               seconds and with no frame asked of the page; none of it is ever
               drawn on the globe's face or keeps the hand from it; nothing of
               the islands is fetched before it is pointed at; a press goes
               through to them with the last picture of the way standing until
               the page has drawn its own, which is the same picture; and a press
               on one of the four goes to that one. By key the same; for less motion it
               is open or shut with nothing between; it stands right after a
               turn, a page opened half way down and the enlarged globe, and
               without the graphics there is none and the link is a link; on a phone it is small
               and stands in its row beside the words, and a tap goes through
     worked    each drawing that scrolling works, at 1440 and at 390, walked
               through the window in steps: it stands on its question until a
               third of it is on screen (a quarter, for one that nearly fills
               the window), and comes to its answer, exactly what the page was
               written with, while all of it is, or as much as the window
               holds, with 120 pixels of scroll before its top leaves; walked
               back it says the same at every place, down to its question. A
               turn of a wheel, 100 pixels at once, is followed in at least
               three steps, the last within 300 ms. Jumped to, it says its
               answer at once and keeps it, until the reader has gone back
               past its start; a second after, no frame is requested. At
               rest anywhere on the way every word of its scene is there or
               is not: none is left part faded. Under prefers-reduced-motion
               it says the answer at every step
   On the home page and the research page:
     figband   every figure whole, its frame not scrolling, at 1280, 1440
               and 1920 wide: on the home page the scenes' figures, on
               the research page the shelf's lifted figures
     inked     on About, Resume, Selected, Work and the shelves: the lines that
               take ink as they are reached, read off the screen's pixels, and
               the print beside About's short version, and on Selected the seven
               plates, from question to answer and back
     woven     on Work: the curves drawn in the margins for the links between
               the pieces, one for each link the Atlas's own page records,
               every end on its row; the row a hand points at or the keyboard
               reaches; and the names a press opens
   Per generated page, which share site.css and site.js:
     theme     two named states, one pressed; the button's own glow: once on a
               first visit, over within two seconds, not on a second visit and
               not under prefers-reduced-motion; nothing else moving by
               itself; a switch that settles; a focus ring from the keyboard
     keyboard  Tab stops, and how many had no visible focus ring
     print     under print media: sticky elements still pinned, blocks of
               text left hidden, figures allowed to break across pages
     motion    animations running under prefers-reduced-motion
   Once, for the worker:
     offline   files held before and after a simulated publish, and whether
               the page that changed was refreshed in the saved copy

   Falsified (--falsify): each runtime claim is made false on a copy of a
   page at its source (an image from another origin, a frame loop, a
   stylesheet that removes the focus ring, a print rule that lets figures
   break, an animation under reduced motion, a 900px block, a build-owned
   block carrying words, a syntax error in the editor, a stylesheet the
   editor cannot find, the editor's token written to long-term storage, a
   worker that forgets the saved copy, a worker that stores the editor; on
   the home page a script error in the forest code, a forest that silently
   draws nothing, the tax zero's strokes lost, the globe hidden, a role link
   pointing at the wrong scene, a locator naming the wrong role, faded
   labels over the forest, a smooth scroll under reduced motion, a timer
   that redraws a canvas without a frame, a 400px element), the same
   measurements are taken, and the results go to content/negatives.json
   under "runtime", where the register grades them with the same rule it
   grades the real pages by. A falsification the rule does not fail is a
   claim the register prints as untested.

   Graded here too: after measuring, every record measured on this run is
   held to the rule for its measure (the same rules build/claims.py prints
   in the register, and the rules for the measures it does not print yet),
   each failure is named, and the run exits 1 if any fails. --grade grades
   the whole record in content/audit.json without measuring, which is how
   two shards are judged once merged. --falsify exits 1 if a falsification
   is not caught; --falsify --cases a,b runs only the cases whose key or
   page is named.

   usage: node build/audit.js [--all] [--no-offline] [--only a.html,b.html] [--grade]
                              [--falsify [--cases key,page.html] [--from N] [--part k/n]]
                              [--join part.json,part.json]
   CI installs playwright beside the site; a machine with its own copy can
   point at it with PW_MODULE, and at a browser with PW_CHROMIUM. */
const fs = require('fs');
const os = require('os');
const path = require('path');
const http = require('http');
const { execFileSync } = require('child_process');

const ROOT = path.dirname(__dirname);
const OUT_PATH = path.join(ROOT, 'content', 'audit.json');
const ALL = process.argv.includes('--all');
const ONLY = (() => { const i = process.argv.indexOf('--only'); return i > -1 ? process.argv[i + 1].split(',') : null; })();
const NO_OFFLINE = process.argv.includes('--no-offline');
const FALSIFY = process.argv.includes('--falsify');
const GRADE_ONLY = process.argv.includes('--grade');
const FROM = (() => { const i = process.argv.indexOf('--from'); return Number(i > -1 ? process.argv[i + 1] : process.env.AUDIT_FROM) || 0; })();
// --part 2/5 plants every fifth falsification, beginning with the second, and writes them
// to a file of their own; --join puts the parts together, and only a whole set is the record
const PART = (() => { const i = process.argv.indexOf('--part'); return i > -1 ? process.argv[i + 1].split('/').map(Number) : null; })();
const JOIN = (() => { const i = process.argv.indexOf('--join'); return i > -1 ? process.argv[i + 1].split(',') : null; })();
const CASES = (() => { const i = process.argv.indexOf('--cases'); return i > -1 ? process.argv[i + 1].split(',') : null; })();
const NEG_PATH = path.join(ROOT, 'content', 'negatives.json');
const { chromium } = require(process.env.PW_MODULE || 'playwright');
const LAUNCH = Object.assign({ args: ['--no-sandbox'] },
  process.env.PW_CHROMIUM ? { executablePath: process.env.PW_CHROMIUM } : {});

const TYPES = { '.html': 'text/html; charset=utf-8', '.css': 'text/css', '.js': 'text/javascript',
                '.json': 'application/json', '.webmanifest': 'application/manifest+json',
                '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml',
                '.woff2': 'font/woff2', '.pdf': 'application/pdf', '.md': 'text/markdown',
                '.csv': 'text/csv', '.py': 'text/plain', '.txt': 'text/plain' };

function serve(root) {
  const server = http.createServer((req, res) => {
    const rel = decodeURIComponent(req.url.split('?')[0]).replace(/^\/+/, '') || 'index.html';
    const file = path.join(root, rel);
    if (!file.startsWith(root) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) {
      res.writeHead(404); res.end('not found'); return;
    }
    res.writeHead(200, { 'content-type': TYPES[path.extname(file).toLowerCase()] || 'application/octet-stream',
                         'cache-control': 'no-store' });
    fs.createReadStream(file).pipe(res);
  });
  return server;
}

function listen(server, port) {
  return new Promise((resolve, reject) => {
    server.once('error', reject);
    server.listen(port || 0, '127.0.0.1', () => resolve(server.address().port));
  });
}

function readJSON(p, fallback) {
  try { return JSON.parse(fs.readFileSync(p, 'utf8')); } catch (e) { return fallback; }
}

/* The fingerprints come from the build's own module, so the build and the
   audit cannot disagree about which record belongs to which page. */
function digests() {
  const out = execFileSync('python3', [path.join(ROOT, 'build', 'claims.py'), '--digests'], { encoding: 'utf8' });
  return JSON.parse(out);
}

function git(args) {
  try { return execFileSync('git', args, { cwd: ROOT, encoding: 'utf8' }).trim(); } catch (e) { return ''; }
}

/* Counts the frames a page requests and the drawing calls it makes on any
   2D canvas (every method of the context's prototype, so a timer that
   redraws without asking for a frame is counted as well). __rafReset
   zeroes both. __running counts the CSS and web animations running. The
   site's one exception, the undersky, the faint ground behind the pages, is
   drawn by a worker and shows up in none of these: what it may hold and do
   is its own measure's to say (undersky). Only its fading in, once, as the
   page opens, is left out here. For a reader who asked for less motion
   nothing is left out: the measures of reduced motion count every animation
   themselves. */
const COUNTERS = `(function(){var n=0,c=0,o=window.requestAnimationFrame;
  window.requestAnimationFrame=function(cb){n++;return o.call(window,cb)};
  [window.CanvasRenderingContext2D,window.OffscreenCanvasRenderingContext2D].forEach(function(K){
    var P=K&&K.prototype;if(!P)return;
    Object.getOwnPropertyNames(P).forEach(function(k){var d=Object.getOwnPropertyDescriptor(P,k);
      if(k==='constructor'||!d||typeof d.value!=='function')return;var f=d.value;
      P[k]=function(){c++;return f.apply(this,arguments)};});});
  window.__running=function(){var u=document.querySelector('body[data-undersky]>.undersky[data-substrate="alive"]:first-child');
    return document.getAnimations().filter(function(a){var e=a.effect&&a.effect.target;
      return a.playState==='running'&&!(u&&e===u&&a instanceof CSSTransition)}).length};
  window.__rafReset=function(){n=0;c=0};window.__pageRaf=function(){return n};window.__pageCanvas=function(){return c};})();`;
/* The theme button glows once, on a first visit. Its own measure looks at that
   visit; every other one opens the page in a browser that has been here, so the
   glow is counted once, where it is graded, and not wherever it happens to fall. */
const RAF_COUNTER = COUNTERS + `try{localStorage.setItem('theme.seen','1')}catch(e){}`;
/* The glow, looked at every 25 ms: how often something on the theme button ran,
   and for how long in all. A wait before it begins is not counted. */
const GLOW_WATCH = `(function(){var g=window.__glow={runs:0,ms:0},was=0;
  window.__onTheme=function(){return document.getAnimations().filter(function(a){var e=a.effect&&a.effect.target;return a.playState==='running'&&e&&e.closest&&e.closest('#themesel')})};
  setInterval(function(){var now=performance.now(),on=window.__onTheme().some(function(a){var t=a.effect.getComputedTiming();return t.localTime>=t.delay&&t.localTime<t.endTime});
    if(on){if(was)g.ms+=now-was;else g.runs++}was=on?now:0},25)})();`;

/* A settled page over a stretch of time: frames requested, canvas calls, and
   the most CSS and web animations seen running at once, looked at every
   100ms. An animation asks for no frame and draws on no canvas, so only this
   last one sees it. */
const IDLE_MS = 3000;
function quiet(page, ms) {
  return page.evaluate(async ms => {
    const running = window.__running;
    window.__rafReset(); let most = running();
    for (const until = performance.now() + ms; performance.now() < until;) { await new Promise(r => setTimeout(r, 100)); most = Math.max(most, running()); }
    return { frames: window.__pageRaf(), canvas: window.__pageCanvas(), animations: most }; }, ms || 1000)
    .catch(() => ({ frames: 99, canvas: 99, animations: 99 }));
}

/* Waits for the page's first drawing to be finished: 400ms in which no canvas
   was drawn on, or five seconds. The forest is drawn in pieces between other
   work, so on a busy machine it can still be going when the page has loaded. A
   page that never stops drawing is not waited for: its five seconds run out
   and the three after them count it. */
async function drawn(page) {
  await page.evaluate(async () => {
    let last = -1, since = performance.now();
    for (const until = since + 5000; performance.now() < until && performance.now() - since < 400;) {
      const n = window.__pageCanvas(); if (n !== last) { last = n; since = performance.now(); }
      await new Promise(r => setTimeout(r, 50));
    }
  }).catch(() => {});
}

/* Gives the answer to the last press time to end: a second in which nothing
   was asked for, drawn or running, or five seconds. A row that slides under a
   pointer that lies still is answered when the browser gets to it, and a busy
   machine gets to it late. What never ends is not waited for: its five seconds
   run out and the count that follows sees it. */
async function answered(page) {
  await page.evaluate(async () => {
    window.__rafReset();
    let last = 0, since = performance.now();
    for (const until = since + 5000; performance.now() < until && performance.now() - since < 1000;) {
      const n = window.__pageRaf() + window.__pageCanvas();
      if (n !== last || window.__running()) { last = n; since = performance.now(); }
      await new Promise(r => setTimeout(r, 50));
    }
  }).catch(() => {});
}

/* Waits for the page to stop scrolling: three readings 100ms apart that
   agree, or six seconds. A smooth scroll is the browser's, not a frame the
   page requests, so it is waited out rather than counted. */
async function scrollSettled(page) {
  let last = null, same = 0;
  for (let i = 0; i < 60 && same < 3; i++) {
    const y = await page.evaluate(() => Math.round(scrollY)).catch(() => null);
    same = y === last ? same + 1 : 0; last = y;
    await page.waitForTimeout(100);
  }
  return same >= 3;
}

/* Console errors and uncaught exceptions, for every page this audit opens
   for one document: a fault that throws only on a click, or only at a
   phone width, counts as much as one that throws on load. */
function errorWatch() {
  const w = { n: 0, text: [] };
  w.note = s => { w.n++; s = String(s).slice(0, 200); if (w.text.length < 4 && !w.text.includes(s)) w.text.push(s); };
  w.on = page => {
    page.on('console', m => { if (m.type() === 'error') w.note('console: ' + m.text()); });
    page.on('pageerror', e => w.note('uncaught: ' + (e && e.message)));
    return page;
  };
  return w;
}

/* The editor, admin.html, is hand-maintained and talks to GitHub, so it is
   measured on its own terms rather than under the rows the generated pages
   share. Served from this tree with no connection saved, it must load with
   no console error, no uncaught exception and no failed request, ask nothing
   of another origin, request no frame while idle, and its tabs and search
   must answer before a connection exists. Then, connected through a stub of
   GitHub's API on the same page (this tree's content/pieces.json and file
   list served back, every write refused), its controls must respond and
   nothing may be written; the repository stays in this browser and the token
   in this tab's session only. At 320px nothing may overflow. The numbers it
   is held to (the pieces, the files, a search's matches) are the tree's own. */
const EDITOR = 'admin.html';
const ISLES = 'isles.html';
async function measureEditor(browser, base) {
  const rec = {};
  const content = readJSON(path.join(ROOT, 'content', 'pieces.json'), { pieces: [], site: {} });
  const files = fs.readdirSync(ROOT).filter(f => { try { return fs.statSync(path.join(ROOT, f)).isFile(); } catch (e) { return false; } });
  const a = { errors: 0, failed: 0, requests: 0, external: 0, stubbed: 0, writes: 0, idleFrames: -1,
              tabs: 0, switched: 0, threwUnconnected: 0, themeSwitched: false, themeStored: false,
              cfgSaved: false, tokenInSession: false, tokenInLocal: true, rows: -1, pieces: (content.pieces || []).length,
              searched: -1, searchExpected: -1, editorOpened: false, editEnabledPublish: false, promptShown: false,
              forgotten: false, guardHeld: false, files: -1, filesExpected: -1, siteFields: 0, scrollWidth: 0, overflow: true };
  const watch = page => {
    page.on('console', m => { if (m.type() === 'error') a.errors++; });
    page.on('pageerror', () => { a.errors++; });
    page.on('response', r => { if (r.status() >= 400) a.failed++; });
    page.on('requestfailed', () => { a.failed++; });
    page.on('request', r => { const u = r.url(); a.requests++; if (!u.startsWith(base) && !u.startsWith('data:') && !u.startsWith('https://api.github.com/')) a.external++; });
    return page.route('https://api.github.com/**', route => {
      const req = route.request(); const u = new URL(req.url());
      if (req.method() !== 'GET') { a.writes++; return route.fulfill({ status: 500, contentType: 'application/json', body: '{"message":"the audit refuses writes"}' }); }
      a.stubbed++;
      if (u.pathname.endsWith('/contents/content/pieces.json')) return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ content: fs.readFileSync(path.join(ROOT, 'content', 'pieces.json')).toString('base64') }) });
      if (u.pathname.indexOf('/git/trees/') >= 0) return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ tree: files.map(f => ({ path: f, type: 'blob' })) }) });
      return route.fulfill({ status: 404, contentType: 'application/json', body: '{"message":"Not Found"}' });
    });
  };
  {
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
    const page = await ctx.newPage();
    await page.addInitScript(RAF_COUNTER);
    await watch(page);
    page.on('dialog', d => { if (d.type() === 'prompt') a.promptShown = true; if (d.type() === 'confirm') d.accept(); else d.dismiss(); });
    try { await page.goto(base + '/' + EDITOR, { waitUntil: 'networkidle', timeout: 60000 }); } catch (e) { a.errors++; }
    await page.waitForTimeout(700);
    const still = await quiet(page, IDLE_MS);
    a.idleFrames = still.frames; a.idleCanvas = still.canvas; a.idleAnimations = still.animations;
    // the tabs and the search, before any connection exists
    const before = a.errors;
    for (const t of ['files', 'text', 'setup', 'pieces']) {
      a.tabs++;
      await page.click('.etab[data-tab="' + t + '"]').catch(() => {});
      await page.waitForTimeout(60);
      const ok = await page.evaluate(t => {
        const on = [...document.querySelectorAll('.etab[aria-selected="true"]')].map(b => b.dataset.tab);
        const panel = document.getElementById('tab-' + t); const shown = !!panel && getComputedStyle(panel).display !== 'none';
        const others = ['pieces', 'add', 'files', 'text', 'setup'].filter(x => x !== t).every(x => { const p = document.getElementById('tab-' + x); return !p || getComputedStyle(p).display === 'none'; });
        return on.length === 1 && on[0] === t && shown && others;
      }, t).catch(() => false);
      if (ok) a.switched++;
    }
    await page.fill('#search', 'x').catch(() => {}); await page.waitForTimeout(60);
    await page.fill('#search', '').catch(() => {}); await page.waitForTimeout(60);   // cleared, or the list below is counted through this filter
    a.threwUnconnected = a.errors - before;
    // the theme button switches the theme and remembers it
    const t0 = await page.evaluate(() => document.documentElement.getAttribute('data-theme') || '').catch(() => '');
    await page.click('#themebtn').catch(() => {}); await page.waitForTimeout(60);
    const t1 = await page.evaluate(() => [document.documentElement.getAttribute('data-theme') || '', (() => { try { return localStorage.getItem('theme') || ''; } catch (e) { return ''; } })()]).catch(() => ['', '']);
    a.themeSwitched = !!t1[0] && t1[0] !== t0; a.themeStored = !!t1[0] && t1[1] === t1[0];
    // the connection form: the repository stays in this browser, the token in this tab
    await page.click('.etab[data-tab="setup"]').catch(() => {});
    await page.fill('#owner', 'owner').catch(() => {}); await page.fill('#repo', 'repo').catch(() => {});
    await page.fill('#branch', 'main').catch(() => {}); await page.fill('#tok', 'github_pat_AUDIT_ONLY').catch(() => {});
    await page.click('#save-setup').catch(() => {});
    await page.waitForFunction(() => /Connected to|Could not/.test((document.getElementById('status') || {}).textContent || ''), null, { timeout: 15000 }).catch(() => {});
    const st = await page.evaluate(() => { try { const l = localStorage.getItem('siteeditor.v1') || ''; return { cfg: /"owner":"owner"/.test(l) && /"repo":"repo"/.test(l), tokenInLocal: /github_pat/.test(l), tokenInSession: sessionStorage.getItem('siteeditor.token') === 'github_pat_AUDIT_ONLY' }; } catch (e) { return { cfg: false, tokenInLocal: true, tokenInSession: false }; } }).catch(() => ({ cfg: false, tokenInLocal: true, tokenInSession: false }));
    a.cfgSaved = st.cfg; a.tokenInLocal = st.tokenInLocal; a.tokenInSession = st.tokenInSession;
    // the list, the search, the editor, an edit, Publish and its guard
    a.rows = await page.$$eval('#plist .prow', els => els.length).catch(() => -1);
    const q = 'afm 291';
    a.searchExpected = (content.pieces || []).filter(p => [p.t, p.s, p.c, p.k, (p.tags || []).join(' ')].join(' ').toLowerCase().indexOf(q) >= 0).length;
    await page.fill('#search', q).catch(() => {}); await page.waitForTimeout(60);
    a.searched = await page.$$eval('#plist .prow', els => els.length).catch(() => -1);
    await page.fill('#search', '').catch(() => {}); await page.waitForTimeout(60);
    await page.click('#plist .prow >> nth=0').catch(() => {});
    const first = (content.pieces || [])[0] || {};
    a.editorOpened = (await page.$eval('#f_t', el => el.value).catch(() => null)) === first.t;
    await page.fill('#f_t', (first.t || '') + ' x').catch(() => {}); await page.waitForTimeout(60);
    a.editEnabledPublish = await page.evaluate(() => !document.getElementById('publish').disabled && !!document.querySelector('#plist .prow[aria-current="true"] .badge.edit') && !document.getElementById('pending').classList.contains('hide')).catch(() => false);
    await page.click('#publish').catch(() => {}); await page.waitForTimeout(300);   // the note it asks for is declined: nothing is written
    await page.click('.etab[data-tab="setup"]').catch(() => {}); await page.click('#forget').catch(() => {}); await page.waitForTimeout(60);
    a.forgotten = await page.evaluate(() => { try { return sessionStorage.getItem('siteeditor.token') === null && document.getElementById('publish').disabled; } catch (e) { return false; } }).catch(() => false);
    await page.click('.etab[data-tab="pieces"]').catch(() => {}); await page.click('#plist .prow >> nth=0').catch(() => {});
    await page.fill('#f_t', (first.t || '') + ' xy').catch(() => {}); await page.waitForTimeout(60);
    await page.click('#publish').catch(() => {}); await page.waitForTimeout(300);
    const guard = await page.evaluate(() => /token/i.test(document.getElementById('status').textContent) && getComputedStyle(document.getElementById('tab-setup')).display !== 'none').catch(() => false);
    a.guardHeld = guard && a.writes === 0;
    // the files and the site text
    await page.click('.etab[data-tab="files"]').catch(() => {}); await page.waitForTimeout(60);
    a.filesExpected = files.filter(f => !/^(\.|build\/|\.github\/|content\/)/.test(f)).length;
    a.files = await page.$$eval('#repolist tr', els => els.length).catch(() => -1);
    await page.click('.etab[data-tab="text"]').catch(() => {}); await page.waitForTimeout(60);
    a.siteFields = await page.evaluate(s => { const i = document.getElementById('s_short'); return i && i.value === s ? document.querySelectorAll('#siteform input').length : 0; }, (content.site || {}).short || '').catch(() => 0);
    await ctx.close();
  }
  {
    const ctx = await browser.newContext({ viewport: { width: 320, height: 844 }, isMobile: true, deviceScaleFactor: 1 });
    const page = await ctx.newPage();
    try { await page.goto(base + '/' + EDITOR, { waitUntil: 'networkidle', timeout: 60000 }); } catch (e) { /* measured anyway */ }
    await page.waitForTimeout(400);
    a.scrollWidth = await page.evaluate(() => document.documentElement.scrollWidth).catch(() => 0);
    a.overflow = a.scrollWidth > 320;
    await ctx.close();
  }
  rec.ext = { requests: a.requests, external: a.external };
  rec.idle = { frames: a.idleFrames, canvas: a.idleCanvas, animations: a.idleAnimations };
  rec.errors = a.errors;
  rec.fit = { scrollWidth: a.scrollWidth, overflow: a.overflow };
  rec.admin = a;
  return rec;
}

/* The islands, isles.html: a page of its own beside Home, and the one page on
   which a drawing may move while the reader does nothing, and there only the
   cloud. Measured: that it moves no faster than thirteen pictures a second and
   only over the cloud, and not at all under it, in a tab nobody is looking at,
   or for a reader who asked for less motion; that the arrow keys bring round
   every one of the islands; that a chip that cannot keep up is given fewer dots;
   that the words are all there without the script, without the drawing and on
   paper; that it fits a phone; and that Home asks for no part of it until a
   scene's link is pressed, which then opens that scene's own island. */
async function measureIsles(browser, base) {
  const r = { errors: 0, failed: 0, requests: 0, external: 0, up: false, words: false, isles: 0, turned: 0, wide: [] };
  const watch = page => {
    page.on('console', m => { if (m.type() === 'error') r.errors++; });
    page.on('pageerror', () => { r.errors++; });
    page.on('response', q => { if (q.status() >= 400) r.failed++; });
    page.on('request', q => { const u = q.url(); r.requests++; if (!u.startsWith(base) && !u.startsWith('data:') && !u.startsWith('blob:')) r.external++; });
    return page;
  };
  // drawn: whether a drawing is to be waited for; without one there is nothing to wait for
  const open = async (extra, before, drawn = true) => {
    const ctx = await browser.newContext(Object.assign({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 }, extra));
    const page = watch(await ctx.newPage());
    if (before) await page.addInitScript(before);
    try { await page.goto(base + '/' + ISLES, { waitUntil: 'networkidle', timeout: 60000 }); } catch (e) { r.errors++; }
    if (drawn) await page.waitForSelector('.plate.up', { state: 'attached', timeout: 45000 }).catch(() => {});
    await page.waitForTimeout(700);
    return page;
  };
  const frames = (page, ms) => page.evaluate(async ms => { const a = window.isles ? isles.frames() : 0; await new Promise(q => setTimeout(q, ms)); return window.isles ? isles.frames() - a : 0; }, ms).catch(() => 999);
  const words = page => page.evaluate(() => {
    const seen = e => { const c = getComputedStyle(e), b = e.getBoundingClientRect(); return c.display !== 'none' && c.visibility !== 'hidden' && b.width > 0 && b.height > 0; };
    return { line: document.body.innerText.replace(/\s+/g, ' ').includes('Tax Associate (Co-op) at Taxwide Inc.: worked on 200+ client files.'),
             isles: [...document.querySelectorAll('.isle')].filter(a => [...a.querySelectorAll('.lay h2, .lay h3')].every(seen)).length };
  }).catch(() => ({ line: false, isles: 0 }));

  let page = await open();
  r.up = await page.evaluate(() => !!document.querySelector('.plate.up'));
  r.words = (await words(page)).line;
  r.above = await frames(page, 2000);
  // sixteen late pictures cost a fifth of the dots a side, and never more than half in all;
  // asked before a key is pressed, so that a machine which really is slow has given up none yet
  r.dots = await page.evaluate(() => { const was = isles.dots(), once = () => { for (let i = 0; i < 16; i++) isles.late(40); return +(isles.dots() / was).toFixed(3); }; const a = once(); let b = a; for (let i = 0; i < 9; i++) b = once(); return [a, b]; }).catch(() => [1, 1]);
  // and in a small window with half the dots, where a chip that draws in software keeps up too:
  // the pace is then the page's own and not the machine's
  await page.setViewportSize({ width: 480, height: 320 }); await page.waitForTimeout(900);
  r.above = Math.max(r.above, await frames(page, 2000));
  await page.setViewportSize({ width: 1440, height: 900 }); await page.waitForTimeout(900);
  // the keys: every island comes round, one press each, and back to the first
  const many = ROLES().length;
  for (let i = 1; i <= many; i++) {
    await page.keyboard.press('ArrowRight'); await page.waitForTimeout(1500);
    const f = await page.evaluate(() => ({ i: isles.front().i, at: [...document.querySelectorAll('.isle')].findIndex(a => a.classList.contains('at')) })).catch(() => ({ i: -1 }));
    if (f.i === i % many && f.at === i % many) r.turned++;
  }
  // under the cloud nothing moves until the reader does
  await page.evaluate(() => scrollTo({ top: isles.geo.y[2] + 200, behavior: 'instant' })).catch(() => {});
  await page.waitForTimeout(900); r.below = await frames(page, 1500);
  // the walk: scrolling alone brings all of them, one after another, each with its own words, the camera at one depth,
  // with no jump on the way and nothing moving at a stop; and scrolled back it goes back
  const walks = p => p.evaluate(async () => {
    const H = innerHeight, g = isles.geo, go = y => { scrollTo({ top: y, behavior: 'instant' }); return new Promise(q => setTimeout(q, 420)); }, o = { seen: [], jump: 0, turn: 0, wrong: 0, moves: 0 }; let was = null;
    for (let p = g.hold - H; p <= g.ground + H * 0.5; p += 4) { const w = isles.walk(p); if (was) { o.jump = Math.max(o.jump, Math.abs(w.s - was.s)); o.turn = Math.max(o.turn, Math.abs(w.n - was.n)); if (w.s < was.s - 1e-6 || w.n < was.n - 1e-6) o.wrong++; } was = w; }
    await go(g.hold); o.seen.push(isles.front().i); const deep = isles.walk(g.stops[0]).s;
    for (const y of g.stops) { await go(y); const i = isles.front().i, e = document.querySelectorAll('.stand')[i], b = e && e.querySelector('.say').getBoundingClientRect(), says = e && e.innerText.replace(/\s+/g, ' '); if (e && !e.hidden && b.top >= 0 && b.top < H * 0.6 && says.includes(document.querySelectorAll('.tabs a')[i].textContent) && says.includes(document.querySelectorAll('.isle')[i].querySelector('.l-number .fig').textContent)) o.seen.push(i); if (Math.abs(isles.walk(y).s - deep) > 1) o.wrong++; const f = isles.frames(); await new Promise(q => setTimeout(q, 260)); o.moves += isles.frames() - f; }
    await go(g.hold); o.back = isles.front().i === o.seen[0]; await go(0); return { seen: new Set(o.seen).size, jump: +o.jump.toFixed(2), turn: +o.turn.toFixed(4), wrong: o.wrong, moves: o.moves, back: o.back };
  }).catch(() => ({}));
  r.walk = [await walks(page)];
  // in a tab nobody is looking at, nothing moves above it either
  await page.evaluate(() => { scrollTo({ top: 0, behavior: 'instant' }); }); await page.waitForTimeout(500);
  await page.evaluate(() => { Object.defineProperty(document, 'hidden', { configurable: true, get: () => true }); document.dispatchEvent(new Event('visibilitychange')); });
  await page.waitForTimeout(300); r.unseen = await frames(page, 1200);
  await page.evaluate(() => { delete document.hidden; document.dispatchEvent(new Event('visibilitychange')); });
  await page.emulateMedia({ media: 'print' }); await page.waitForTimeout(300); r.printed = (await words(page)).isles;
  await page.context().close();

  page = await open({ reducedMotion: 'reduce' }); r.reduced = await frames(page, 1500); await page.context().close();
  page = await open({ javaScriptEnabled: false }, null, false).catch(() => null);
  if (page) { const t = await page.content(); r.plain = (t.match(/<article class="isle"/g) || []).length; await page.context().close(); }
  page = await open({}, () => { const was = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (k) { return k === 'webgl2' ? null : was.apply(this, arguments); }; }, false);
  r.undrawn = (await words(page)).isles; await page.context().close();
  for (const w of [320, 390]) {
    page = await open({ viewport: { width: w, height: 844 }, isMobile: true, hasTouch: true });
    // held to the width asked for: a phone's innerWidth grows with a page too wide for it
    r.wide.push(await page.evaluate(w => Math.max(0, document.documentElement.scrollWidth - w), w).catch(() => 99)); if (w === 390) r.walk.push(await walks(page)); await page.context().close();
  }
  // Home asks for no part of it, and each scene's link opens its own island
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } }), home = await ctx.newPage(); let early = 0;
  const count = q => { if (/\/isles\./.test(q.url())) early++; };
  home.on('request', count);
  try { await home.goto(base + '/index.html', { waitUntil: 'networkidle', timeout: 60000 }); } catch (e) { r.errors++; }
  const links = await home.$$eval('a.to-isle', xs => xs.map(a => [a.closest('.exhibit').id, a.getAttribute('href')])).catch(() => []);
  await home.evaluate(() => { const a = document.querySelector('a.to-isle'); if (a) a.scrollIntoView({ block: 'center', behavior: 'instant' }); }); await home.waitForTimeout(500);
  await home.hover('a.to-isle').catch(() => {}); await home.waitForTimeout(400);
  r.early = early; home.off('request', count); r.links = links.length; r.led = 0;
  for (const [role, href] of links) {
    // from an empty page each time: between two islands only the hash differs, and nothing would be opened
    await home.goto('about:blank'); await home.goto(base + '/' + href, { waitUntil: 'networkidle' }).catch(() => {});
    await home.waitForSelector('.plate.up', { state: 'attached', timeout: 45000 }).catch(() => {}); await home.waitForTimeout(300);
    const got = await home.evaluate(() => (document.querySelector('.isle.at') || document.querySelector('.isle')).id).catch(() => '');
    if (got === 'isle-' + role) r.led++;
  }
  await ctx.close();
  return { ext: { requests: r.requests, external: r.external }, idle: { frames: r.below + r.reduced, canvas: 0, animations: 0 }, errors: r.errors,
           fit: { scrollWidth: 320 + r.wide[0], overflow: r.wide.some(w => w > 0) }, isles: r };
}

/* ------------------------------------------------------- the home page --
   The roles. "Work by role" lists them as links to their scenes
   (a.pick[data-role], href="#<role>"); each scene is a section.exhibit with
   that id, its heading #<role>-h, and data-url naming the document the
   sphere faces while it is read. Beside the scenes, at 1024 and wider, the
   sphere shrinks to a locator: a.[data-rail] links, the current one
   marked aria-current, and the sphere's host carries data-facing, the
   faced document's title from the payload #atlasmini-docs. */
const ROLE_SHAPES = [{ key: 'wide', vp: { width: 1440, height: 900 }, touch: false },
                     { key: 'phone', vp: { width: 390, height: 844 }, touch: true }];

async function newShape(browser, shape, errs, extra) {
  const ctx = await browser.newContext(Object.assign({ viewport: shape.vp, hasTouch: shape.touch, isMobile: shape.touch, deviceScaleFactor: 1 }, extra || {}));
  const page = errs.on(await ctx.newPage());
  await page.addInitScript(RAF_COUNTER);
  return { ctx, page };
}

/* Where the page stands after a role link was pressed: whether it landed
   on that role's scene (the address names it, the scene's top is where
   the browser puts a fragment's target, or the page is at its foot, and
   its heading is in the window and not under anything), what the locator
   names, and what the sphere faces. */
function readStop(page, role) {
  return page.evaluate(({ role, titles }) => {
    const sec = document.getElementById(role), h = document.getElementById(role + '-h');
    const out = { role, hash: location.hash, landed: false, railShown: 0, named: [], namedText: [], facing: null, want: null };
    if (!sec || !h) return out;
    const sr = sec.getBoundingClientRect(), hr = h.getBoundingClientRect();
    const margin = parseFloat(getComputedStyle(sec).scrollMarginTop) || 0;
    const atFoot = scrollY + innerHeight >= document.documentElement.scrollHeight - 2;
    const top = Math.abs(sr.top - margin) <= 3 || (atFoot && sr.top > margin && sr.top < innerHeight * 0.5);
    const inView = hr.top >= 0 && hr.bottom <= innerHeight && hr.height > 0;
    const hit = inView ? document.elementFromPoint(Math.min(innerWidth - 1, hr.left + Math.min(12, hr.width / 2)), hr.top + hr.height / 2) : null;
    const clear = !!hit && h.contains(hit);
    out.landed = location.hash === '#' + role && top && inView && clear;
    out.top = Math.round(sr.top); out.head = Math.round(hr.top);
    const rail = [...document.querySelectorAll('a[data-rail]')];
    out.railShown = rail.filter(a => { const r = a.getBoundingClientRect(); const cs = getComputedStyle(a); return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && parseFloat(cs.opacity) > 0; }).length;
    const cur = rail.filter(a => a.hasAttribute('aria-current'));
    out.named = cur.map(a => a.getAttribute('data-rail'));
    out.namedText = cur.map(a => (a.textContent || '').trim());
    const pick = document.querySelector('#lens a.pick[data-role="' + role + '"] .ls-role');
    out.roleName = pick ? pick.textContent.trim() : null;
    const host = document.getElementById('atlasmini');
    out.facing = host ? host.getAttribute('data-facing') : null;
    // the title the record gives the scene's document, not the sphere's own
    // payload: a payload that names the wrong document is what is tested
    out.want = titles[sec.getAttribute('data-url')] || null;
    return out;
  }, { role, titles: TITLES() }).catch(() => ({ role, landed: false, railShown: 0, named: [], namedText: [] }));
}

/* the roles the site declares, in their order: each has a link, a scene and an island */
let _roles = null;
function ROLES() {
  if (!_roles) _roles = ((readJSON(path.join(ROOT, 'content', 'pieces.json'), {}).lenses || {}).roles || []).map(r => r.id);
  return _roles;
}
/* the record's title for each piece, by the file it is published as */
let _titles = null;
function TITLES() {
  if (!_titles) {
    _titles = {};
    for (const p of readJSON(path.join(ROOT, 'content', 'pieces.json'), { pieces: [] }).pieces || []) _titles[p.url || p.slug + '.html'] = p.t;
  }
  return _titles;
}

function stopHolds(s) {
  if (!s.landed) return false;
  if (!s.railShown) return true;                 // no locator at this width
  return s.named.length === 1 && s.named[0] === s.role && s.namedText[0] === s.roleName
    && !!s.want && s.facing === s.want;
}

async function roleLinks(page) {
  return page.$$eval('#lens a.pick[data-role]', xs => xs.map(x => ({ role: x.getAttribute('data-role'), href: x.getAttribute('href') }))).catch(() => []);
}

/* descent: each role link pressed from the top of the page, at 1440 and at
   390. Kept in the record's old shape (rows, aimed, faced, frames) so the
   register grades it by its existing rule: a row is now a scene, aimed is
   a press whose scroll came to rest, faced is a stop that holds. */
async function measureRoleStops(browser, base, name, errs) {
  const out = { wide: null, phone: null };
  for (const shape of ROLE_SHAPES) {
    const { ctx, page } = await newShape(browser, shape, errs);
    try { await page.goto(base + '/' + name, { waitUntil: 'networkidle', timeout: 60000 }); } catch (e) { /* measured anyway */ }
    await page.waitForTimeout(600);
    const scenes = await page.$$eval('.exhibits section.exhibit[data-role]', xs => xs.map(x => x.id)).catch(() => []);
    const links = await roleLinks(page);
    // the sphere on the first screen: the size it is drawn at, and the size it is seen at
    const sphere = () => page.evaluate(() => { const c = document.querySelector('#atlasmini canvas'), b = c && c.getBoundingClientRect(); return b ? [c.width, c.height, Math.round(b.width), Math.round(b.height)].join(' ') : 'none'; }).catch(() => 'none');
    const large = await sphere();
    const sh = { rows: scenes.length, links: links.length, aimed: 0, faced: 0, framesSettle: 0, framesAfter: 0, canvasAfter: 0, framesAtTop: 0, canvasAtTop: 0, answered: 0, stops: [] };
    for (const role of scenes) {
      await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' })).catch(() => {});
      await page.waitForTimeout(700);
      const clicked = await page.click('#lens a.pick[data-role="' + role + '"]', { timeout: 5000 }).then(() => true, () => false);
      if (clicked && await scrollSettled(page)) sh.aimed++;
      // the globe's spring settles within 700ms of the last scroll; what it
      // takes is recorded, and in the second after it none may follow
      const s1 = await quiet(page, 700);
      const s2 = await quiet(page, 1000);
      sh.framesSettle += s1.frames; sh.framesAfter += s2.frames; sh.canvasAfter += s2.canvas;
      const st = await readStop(page, role);
      st.ok = clicked && stopHolds(st);
      if (st.ok) sh.faced++;
      // the scene's drawing, never scrolled through, is at the answer the page was written with
      const w = WORKED.find(x => x.sec === '#' + role);
      if (w) {
        st.want = await page.evaluate(`fetch(location.pathname).then(r => r.text()).then(t => (${w.read})(new DOMParser().parseFromString(t, 'text/html')))`).catch(() => null);
        st.says = await page.evaluate(`(${w.read})(document)`).catch(() => 'nothing');
        if (st.want && st.says === st.want) sh.answered++;
      }
      sh.stops.push(st);
    }
    // links that lead nowhere the scenes are: counted as rows that did not hold
    for (const l of links) if (!scenes.includes(l.role)) { sh.rows++; sh.stops.push({ role: l.role, ok: false, href: l.href }); }
    if (links.length < scenes.length) sh.rows = Math.max(sh.rows, scenes.length);
    // and back up a wheel turn at a time, as a reader goes: the sphere is as large as it was
    for (let i = 0; i < 400 && await page.evaluate(() => { scrollBy({ top: -120, behavior: 'instant' }); return scrollY > 0; }).catch(() => false); i++) await page.waitForTimeout(16);
    await page.waitForTimeout(900);
    sh.sphere = [large, await sphere()];
    const t = await quiet(page);
    sh.framesAtTop = t.frames; sh.canvasAtTop = t.canvas;
    out[shape.key] = sh;
    await ctx.close();
  }
  return out;
}

/* lens: a role chosen in the address, as an application links to the site
   (?lens=audit), at every width from a phone to a wide screen. From 64rem
   up each beacon of the chosen role must be placed, clear of every other,
   inside the sphere's box, and below 64rem none may show; the page may not
   scroll sideways; and once the sphere has settled no frame may follow. */
async function measureLens(browser, base, name, errs) {
  const LENS_WIDTHS = [320, 360, 390, 768, 1024, 1280, 1440, 1920];
  const lens = { roles: 0, widths: LENS_WIDTHS, expected: 0, placed: 0, overlap: 0, outside: 0, wider: 0, framesAfter: 0, canvasAfter: 0 };
  for (const w of LENS_WIDTHS) {
    const touch = w < 768;
    const { ctx, page } = await newShape(browser, { vp: { width: w, height: touch ? 844 : 900 }, touch }, errs);
    try { await page.goto(base + '/' + name, { waitUntil: 'networkidle', timeout: 60000 }); } catch (e) { /* measured anyway */ }
    const roles = (await roleLinks(page)).map(l => l.role);
    lens.roles = Math.max(lens.roles, roles.length);
    let wider = false;
    for (const v of roles) {
      await page.evaluate(() => { try { sessionStorage.clear(); } catch (e) {} }).catch(() => {});
      try { await page.goto(base + '/' + name + '?lens=' + encodeURIComponent(v), { waitUntil: 'networkidle', timeout: 60000 }); } catch (e) { /* measured anyway */ }
      await page.waitForTimeout(900);
      const r = await page.evaluate(id => {
        const set = document.querySelector('.bcn-set[data-lens="' + id + '"]');
        const host = document.getElementById('atlasmini');
        const wide = matchMedia('(min-width:64rem)').matches;
        const out = { expected: set && wide ? set.querySelectorAll('a.bcn').length : 0, placed: 0, overlap: 0, outside: 0 };
        if (!set || !host) return out;
        const hb = host.getBoundingClientRect();
        const boxes = [...set.querySelectorAll('a.bcn')].filter(a => !a.hidden && getComputedStyle(a).display !== 'none' && !set.hidden)
          .map(a => a.getBoundingClientRect()).filter(b => b.width > 0 && b.height > 0);
        out.placed = boxes.length;
        for (const b of boxes) if (b.left < hb.left - 1 || b.top < hb.top - 1 || b.right > hb.right + 1 || b.bottom > hb.bottom + 1) out.outside++;
        for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
          const a = boxes[i], b = boxes[j];
          if (a.right > b.left + 0.5 && a.left < b.right - 0.5 && a.bottom > b.top + 0.5 && a.top < b.bottom - 0.5) out.overlap++;
        }
        return out;
      }, v).catch(() => ({ expected: 1, placed: 0, overlap: 0, outside: 0 }));
      lens.expected += r.expected; lens.placed += r.placed; lens.overlap += r.overlap; lens.outside += r.outside;
      const q = await quiet(page);
      lens.framesAfter += q.frames; lens.canvasAfter += q.canvas;
      const sw = await page.evaluate(() => document.documentElement.scrollWidth).catch(() => 0);
      if (sw > w) wider = true;
    }
    if (wider) lens.wider++;
    await ctx.close();
  }
  return lens;
}

/* The pictures are read in a page of their own, so decoding them never
   counts as a drawing call on the page being measured. */
const DECODERS = new WeakMap();
async function decoder(browser) {
  if (!DECODERS.has(browser)) {
    const ctx = await browser.newContext();
    DECODERS.set(browser, await ctx.newPage());
  }
  return DECODERS.get(browser);
}

/* Detail in a picture: the share of its pixels at an edge, where the
   lightness steps by more than 24 (of 255) to the next pixel across or
   down. A drawing has thousands; a blank plate, a flat ground or a smooth
   gradient (the sky the forest is drawn into, with no trees) has none.
   strips: boxes inside the picture, each read the same way. */
async function detail(browser, png, strips) {
  const dp = await decoder(browser);
  return dp.evaluate(async ({ b64, strips }) => {
    const img = new Image(); img.src = 'data:image/png;base64,' + b64; await img.decode();
    const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
    const g = c.getContext('2d'); g.drawImage(img, 0, 0);
    const W = c.width, H = c.height, d = g.getImageData(0, 0, W, H).data;
    const L = new Float32Array(W * H);
    for (let i = 0; i < W * H; i++) L[i] = 0.2126 * d[4 * i] + 0.7152 * d[4 * i + 1] + 0.0722 * d[4 * i + 2];
    const edgeIn = (x0, y0, x1, y1) => {
      x0 = Math.max(0, Math.floor(x0)); y0 = Math.max(0, Math.floor(y0)); x1 = Math.min(W - 1, Math.ceil(x1)); y1 = Math.min(H - 1, Math.ceil(y1));
      let e = 0, n = 0;
      for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) {
        const i = y * W + x; n++;
        if (Math.abs(L[i] - L[i + 1]) + Math.abs(L[i] - L[i + W]) > 24) e++;
      }
      return n ? e / n : 0;
    };
    return { w: W, h: H, edges: +edgeIn(0, 0, W, H).toFixed(4), strips: (strips || []).map(s => +edgeIn(s[0], s[1], s[2], s[3]).toFixed(4)) };
  }, { b64: png.toString('base64'), strips }).catch(e => ({ w: 0, h: 0, edges: 0, strips: [], err: String(e).slice(0, 120) }));
}

/* Contrast against the drawn pixels. A: the window as drawn. B: the same
   window with every text made transparent. A glyph's pixels are where A and
   B differ inside a line's boxes; each is read against B there, the text's
   colour laid over it at the text's own opacity, by the WCAG luminance
   formula. A line that leaves no trace at all (its colour is the ground's)
   is read against every pixel of its boxes. A line is graded by the ground
   behind 99 in 100 of its glyph pixels, so a single lit needle crossing one
   letter does not decide it; the single worst pixel is recorded beside. */
async function contrastOf(browser, a, b, runs) {
  const dp = await decoder(browser);
  return dp.evaluate(async ({ a, b, runs }) => {
    const read = async b64 => { const img = new Image(); img.src = 'data:image/png;base64,' + b64; await img.decode();
      const c = document.createElement('canvas'); c.width = img.width; c.height = img.height; const g = c.getContext('2d'); g.drawImage(img, 0, 0);
      return { W: c.width, H: c.height, d: g.getImageData(0, 0, c.width, c.height).data }; };
    const A = await read(a), B = await read(b);
    const lin = v => { v /= 255; return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    const lum = (r, g, bb) => 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(bb);
    return runs.map(run => {
      const [cr, cg, cb, ca] = run.color;
      const px = [], all = [];
      for (const [x, y, w, h] of run.rects) {
        for (let yy = Math.max(0, Math.floor(y)); yy < Math.min(B.H, Math.ceil(y + h)); yy++)
          for (let xx = Math.max(0, Math.floor(x)); xx < Math.min(B.W, Math.ceil(x + w)); xx++) {
            const i = 4 * (yy * B.W + xx);
            all.push(i);
            if (Math.abs(A.d[i] - B.d[i]) + Math.abs(A.d[i + 1] - B.d[i + 1]) + Math.abs(A.d[i + 2] - B.d[i + 2]) > 30) px.push(i);
          }
      }
      const use = px.length ? px : all;
      let worst = Infinity; const ks = [];
      for (const i of use) {
        const br = B.d[i], bg = B.d[i + 1], bb = B.d[i + 2];
        const fr = cr * ca + br * (1 - ca), fg = cg * ca + bg * (1 - ca), fb = cb * ca + bb * (1 - ca);
        const l1 = lum(fr, fg, fb), l2 = lum(br, bg, bb);
        const k = (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
        if (k < worst) worst = k;
        ks.push(k);
      }
      ks.sort((x, y) => x - y);
      const pc = q => ks.length ? +ks[Math.min(ks.length - 1, Math.floor(q * ks.length))].toFixed(2) : 0;
      // ratio: the line's grade, what the ground behind 99 in 100 of its
      // glyph pixels gives; worstPixel: the single worst, kept beside it
      return { text: run.text, glyphs: px.length, ratio: pc(0.01), worstPixel: use.length ? +worst.toFixed(2) : 0, median: pc(0.5) };
    });
  }, { a: a.toString('base64'), b: b.toString('base64'), runs }).catch(e => runs.map(r => ({ text: r.text, glyphs: 0, ratio: 0, err: String(e).slice(0, 120) })));
}

/* The drawings, each with the element whose box is photographed and the
   selector left visible while everything else on the page is hidden. */
const DRAWINGS = [
  { key: 'globe', box: '#atlasmini', show: '#atlasmini canvas' },
  { key: 'forest', box: '#audit .wood', show: '#audit .wood, #audit .wood canvas', aim: '#audit .wd-box' },
  // the zero's strokes only: its axis line alone is a drawing of nothing
  { key: 'zero', box: '#tax .z-box svg', show: '#tax .z-box svg, #tax .z-box .z-over, #tax .z-box .z-over *, #tax .z-box .z-under, #tax .z-box .z-under *' },
  { key: 'map', box: '#fpa .rl-stage', show: '#fpa .rl-stage canvas' },
  { key: 'strokes', box: '#data .ps', show: '#data .ps svg, #data .ps svg *' },
  { key: 'dial', box: '#sample .dl-face', show: '#sample .dl-face svg, #sample .dl-face svg *' },
  { key: 'flat', box: '#flat .fa-map', show: '#flat .fa-map canvas' },
];
// the least detail a drawing may show: the thinnest of them, the light
// theme's data strokes, measures several times this
const MIN_DETAIL = 0.004;
const MIN_CONTRAST = 4.5;
const HIDE_TEXT = '*{color:transparent!important;-webkit-text-fill-color:transparent!important;text-shadow:none!important;text-decoration-color:transparent!important;transition:none!important;animation:none!important}';

/* AUDIT_SHOTS=<folder> keeps every picture the scenes and contrast read */
function keep(png, label) {
  if (png && process.env.AUDIT_SHOTS) { fs.mkdirSync(process.env.AUDIT_SHOTS, { recursive: true }); fs.writeFileSync(path.join(process.env.AUDIT_SHOTS, label + '.png'), png); }
}

async function aimAt(page, sel) {
  return page.evaluate(sel => {
    const el = document.querySelector(sel); if (!el) return false;
    const r = el.getBoundingClientRect();
    window.scrollTo({ top: Math.max(0, scrollY + r.top + r.height / 2 - innerHeight / 2), behavior: 'instant' });
    return true;
  }, sel).catch(() => false);
}

/* How many trees the forest draws, and how many stand over each of the two
   cut-off lines, read off the canvas calls themselves: a trunk opens with a
   short level stroke at its tip, and no other shape does. The scene is asked
   to draw itself again, as it does when the theme changes, and every tree of
   that drawing is counted, on whichever sheet it is laid. What to expect is
   worked out here from the ratios on the page and the four printed scores. */
function countTrees(page) {
  return page.evaluate(async () => {
    const sec = document.querySelector('#audit'), num = e => +e.textContent.replace('\u2212', '-');
    const D = JSON.parse(document.getElementById('wd-data').textContent), P = CanvasRenderingContext2D.prototype;
    const move = P.moveTo, to = P.lineTo, tips = new Map(), at = new WeakMap(), ours = g => /\bwd-/.test(g.canvas.className);
    P.moveTo = function (x, y) { if (ours(this)) at.set(this, [x, y]); return move.call(this, x, y); };
    P.lineTo = function (x, y) {
      const a = at.get(this);
      if (a && y === a[1] && x - a[0] > 0.9 && x - a[0] < 1.3) tips.set(((x + a[0]) / 2).toFixed(2) + ' ' + y.toFixed(2), y);
      if (a) at.delete(this);
      return to.call(this, x, y);
    };
    const old = sec.querySelector('canvas.wd-far'), root = document.documentElement;
    try {
      root.setAttribute('data-theme', root.getAttribute('data-theme'));
      for (let i = 0; i < 160 && (sec.querySelector('canvas.wd-far') === old || !old); i++) await new Promise(r => setTimeout(r, 50));
    } finally { P.moveTo = move; P.lineTo = to; }
    const plate = sec.querySelector('.wood').getBoundingClientRect(), box = sec.querySelector('.wd-box').getBoundingClientRect();
    const line = q => box.top - plate.top + parseFloat(sec.querySelector(q).style.getPropertyValue('--y')) / 100 * box.height - 0.5;
    const n = D.ratios.length, want = [...sec.querySelectorAll('.wd-t b')].map(num);
    for (let h = 1; h < 1 << n; h++) want.push(D.ratios.reduce((s, q, i) => s + q[1] * (h >> i & 1 ? q[3] : q[2]), D.const));
    const all = [...tips.values()], over = q => all.filter(y => y < line(q)).length, wanted = q => want.filter(s => s > num(sec.querySelector(q + ' b'))).length;
    const std = '.wd-cut:not(.loose)', low = '.wd-cut.loose';
    return { tips: tips.size, tipsWanted: want.length, over: over(std), overWanted: wanted(std), overLow: over(low), overLowWanted: wanted(low) };
  }).catch(e => ({ tips: 0, err: String(e.message).slice(0, 160) }));
}

function clipOf(page, sel) {
  return page.evaluate(sel => {
    const el = document.querySelector(sel); if (!el) return null;
    const r = el.getBoundingClientRect();
    const x0 = Math.max(0, r.left), y0 = Math.max(0, r.top), x1 = Math.min(innerWidth, r.right), y1 = Math.min(innerHeight, r.bottom);
    return x1 - x0 >= 8 && y1 - y0 >= 8 ? { x: Math.floor(x0), y: Math.floor(y0), width: Math.floor(x1 - x0), height: Math.floor(y1 - y0) } : null;
  }, sel).catch(() => null);
}

/* The text over a drawing, line by line, against what is drawn under it. The
   window goes down the whole drawing, so that every line is read in it. */
async function textOver(browser, page, shape, at, sel, skip) {
  // the text over the forest, read against what the forest drew under
  // it: the window steps down the whole plate, overlapping, and a line
  // is read in a window that holds it whole
  const c = { lines: 0, below: 0, worst: null, worstText: null, worstPixel: null, worstPixelText: null, windows: 0 };
  const seen = new Map();
  const span = await page.evaluate(sel => { const p = document.querySelector(sel); if (!p) return null; const r = p.getBoundingClientRect(); return { top: scrollY + r.top, bottom: scrollY + r.bottom, vh: innerHeight }; }, sel).catch(() => null);
  for (let y = span ? span.top - (shape.key === 'phone' ? 64 : 0) : 0, k = 0; span && k < 8 && (k === 0 || y - span.vh + 120 + span.vh < span.bottom); y += span.vh - 120, k++) {
    await page.evaluate(y => window.scrollTo({ top: y, behavior: 'instant' }), Math.max(0, y)).catch(() => {});
    await page.waitForTimeout(450);
    const clip = await clipOf(page, sel);
    if (!clip) continue;
    c.windows++;
    const runs = await page.evaluate(([c, skip]) => {
      // on a phone the header's first row stands over the top of the
      // window: a line under it is hidden there, and is read in the
      // window before, which holds it clear
      // (a long piece's list of sections does the same)
      const bar = [...document.querySelectorAll('header.top, #__long-idx')].find(e => /fixed|sticky/.test(getComputedStyle(e).position) && e.getBoundingClientRect().top <= 1 && e.getBoundingClientRect().width > innerWidth / 2);
      const lid = bar ? bar.getBoundingClientRect().bottom : 0;
      const out = [], plate = { left: c.x, top: c.y, right: c.x + c.width, bottom: c.y + c.height };
      const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), range = document.createRange();
      // a colour mixed in the style sheet is given as color(srgb r g b), from 0 to 1
      const parse = s => { const m = s.match(/(rgba?|color)\((?:srgb )?([^)]+)\)/); if (!m) return null; const v = m[2].split(/[ ,/]+/).filter(Boolean).map(Number), k = m[1] === 'color' ? 255 : 1; return [v[0] * k, v[1] * k, v[2] * k, v.length > 3 ? v[3] : 1]; };
      for (let t = walk.nextNode(); t; t = walk.nextNode()) {
        if (!t.nodeValue.trim()) continue;
        const el = t.parentElement;
        if (!el || el.closest('svg, script, style, noscript, dialog:not([open]), [hidden]') || (skip && el.closest(skip)) || (lid && bar.contains(el))) continue;
        const cs = getComputedStyle(el);
        // text in a closed disclosure, or otherwise not drawn, is not read
        if (cs.visibility === 'hidden' || (el.checkVisibility && !el.checkVisibility({ contentVisibilityAuto: true, visibilityProperty: true }))) continue;
        let op = 1; for (let e = el; e; e = e.parentElement) op *= parseFloat(getComputedStyle(e).opacity);
        if (op < 0.02) continue;
        // words kept for a screen reader are cut to a 1px box: nothing of
        // them is drawn, so there is no contrast to read
        let cut = false;
        for (let e = el; e && !cut; e = e.parentElement) { const b = e.getBoundingClientRect(); cut = b.width <= 1 && b.height <= 1 && getComputedStyle(e).overflow !== 'visible'; }
        if (cut) continue;
        range.selectNodeContents(t);
        const all = [...range.getClientRects()].filter(r => r.width >= 2 && r.height >= 4);
        // read only where the whole line is in this window
        if (!all.length || all.some(r => r.top < lid || r.bottom > innerHeight)) continue;
        const rects = all.map(r => ({ l: Math.max(r.left, plate.left), t: Math.max(r.top, plate.top), r: Math.min(r.right, plate.right), b: Math.min(r.bottom, plate.bottom) }))
          .filter(r => r.r - r.l >= 2 && r.b - r.t >= 4);
        if (!rects.length) continue;
        const col = parse(cs.color); if (!col) continue;
        col[3] *= op;
        out.push({ text: t.nodeValue.trim().slice(0, 48), at: Math.round(scrollY + all[0].top) + ':' + Math.round(all[0].left), color: col, rects: rects.map(r => [r.l - c.x, r.t - c.y, r.r - r.l, r.b - r.t]) });
      }
      return out;
    }, [clip, skip]).catch(() => []);
    const shotA = await page.screenshot({ clip, animations: 'disabled' }).catch(() => null);
    const tag = await page.addStyleTag({ content: HIDE_TEXT }).catch(() => null);
    await page.waitForTimeout(80);
    const shotB = await page.screenshot({ clip, animations: 'disabled' }).catch(() => null);
    if (tag) await tag.evaluate(n => n.remove()).catch(() => {});
    keep(shotA, at + '-text-' + k); keep(shotB, at + '-under-text-' + k);
    if (!shotA || !shotB || !runs.length) continue;
    const res = await contrastOf(browser, shotA, shotB, runs);
    res.forEach((r, i) => { const key = r.text + '|' + runs[i].at; const o = seen.get(key); if (!o || r.ratio < o.ratio) seen.set(key, r); });
  }
  const res = [...seen.values()];
  c.lines = res.length;
  for (const r of res) {
    if (r.ratio < MIN_CONTRAST) c.below++;
    if (c.worst === null || r.ratio < c.worst) { c.worst = r.ratio; c.worstText = r.text; }
    if (c.worstPixel === null || r.worstPixel < c.worstPixel) { c.worstPixel = r.worstPixel; c.worstPixelText = r.text; }
  }
  c.failing = res.filter(r => r.ratio < MIN_CONTRAST).slice(0, 4);
  if (process.env.AUDIT_SHOTS) fs.writeFileSync(path.join(process.env.AUDIT_SHOTS, at + '-lines.json'), JSON.stringify(res, null, 1));
  return c;
}

/* scenes and contrast, at 1440 (opened dark, then switched to light by its
   own control) and at 390 (opened light, then switched to dark), so each
   theme is seen both as first drawn and as redrawn after a switch. */
async function measureScenes(browser, base, name, errs) {
  const scenes = {}, contrast = { min: MIN_CONTRAST };
  for (const shape of ROLE_SHAPES) {
    const first = shape.key === 'wide' ? 'dark' : 'light', second = first === 'dark' ? 'light' : 'dark';
    const { ctx, page } = await newShape(browser, shape, errs, { colorScheme: first });
    await page.addInitScript(t => { try { localStorage.setItem('theme', t); localStorage.setItem('theme.seen', '1'); } catch (e) {} }, first);
    try { await page.goto(base + '/' + name, { waitUntil: 'networkidle', timeout: 60000 }); } catch (e) { /* measured anyway */ }
    await page.waitForTimeout(1500);
    for (const theme of [first, second]) {
      if (theme === second) {
        await page.evaluate(t => { const b = document.querySelector('#themesel .tsel[data-pick="' + t + '"]'); if (b) b.click(); }, theme).catch(() => {});
        await page.waitForTimeout(900);
      }
      const shown = await page.evaluate(() => document.documentElement.getAttribute('data-theme')).catch(() => null);
      const at = shape.key + '.' + theme;
      scenes[at] = { theme: shown };
      for (const dr of DRAWINGS) {
        await aimAt(page, dr.aim || dr.box); await page.waitForTimeout(450);
        const clip = await clipOf(page, dr.box);
        if (!clip) { scenes[at][dr.key] = { present: false, edges: 0 }; continue; }
        const strips = dr.key === 'forest' ? await page.evaluate(c => [...document.querySelectorAll('#audit .wd-t')].map(li => {
          const r = li.getBoundingClientRect(), box = document.querySelector('#audit .wd-box').getBoundingClientRect();
          return [r.left - 8 - c.x, r.top - c.y, r.left + 8 - c.x, box.bottom - c.y];   // the tree stands at the mark's left edge, its crown at the mark's top
        }), clip).catch(() => []) : [];
        const tag = await page.addStyleTag({ content: 'body *{visibility:hidden!important;transition:none!important;animation:none!important}' + dr.show + '{visibility:visible!important}' }).catch(() => null);
        await page.waitForTimeout(60);
        const png = await page.screenshot({ clip, animations: 'disabled' }).catch(() => null);
        if (tag) await tag.evaluate(n => n.remove()).catch(() => {});
        keep(png, at + '-' + dr.key);
        const got = png ? await detail(browser, png, strips) : { edges: 0, strips: [] };
        const rec = { present: true, w: clip.width, h: clip.height, edges: got.edges };
        if (dr.key === 'forest') Object.assign(rec, await countTrees(page));
        if (dr.key === 'forest') { rec.trees = got.strips.filter(e => e >= MIN_DETAIL).length; rec.marked = got.strips.length; rec.treeDetail = got.strips; }
        scenes[at][dr.key] = rec;
      }
      contrast[at] = await textOver(browser, page, shape, at, '#audit .wood');
    }
    await ctx.close();
  }
  return { scenes, contrast };
}

/* jump: with prefers-reduced-motion, each role link pressed from the top.
   The scroll position is read every few milliseconds from the moment of
   the press: one jump is one position after the start and none between.
   A tenth of a second later nothing may be animating, and from then on no
   frame may be requested and no canvas drawn. */
async function measureJump(browser, base, name, errs) {
  const out = {};
  for (const shape of ROLE_SHAPES) {
    const { ctx, page } = await newShape(browser, shape, errs, { reducedMotion: 'reduce' });
    try { await page.goto(base + '/' + name, { waitUntil: 'networkidle', timeout: 60000 }); } catch (e) { /* measured anyway */ }
    await page.waitForTimeout(600);
    const links = await roleLinks(page);
    const sh = { stops: links.length, jumped: 0, landed: 0, between: 0, animations: 0, framesAfter: 0, canvasAfter: 0 };
    for (const { role } of links) {
      // the row is brought on screen first, as a reader brings it: on a phone the
      // list stands under the globe. Only what the press does is recorded
      await page.evaluate(r => { window.scrollTo({ top: 0, behavior: 'instant' });
        const a = document.querySelector('#lens a.pick[data-role="' + r + '"]'), b = a.getBoundingClientRect(); if (b.top < 0 || b.bottom > innerHeight) a.scrollIntoView({ block: 'center', behavior: 'instant' }); }, role).catch(() => {});
      await page.waitForTimeout(500);
      await page.evaluate(() => {
        window.__ys = []; const t0 = performance.now();
        (function s() { window.__ys.push(Math.round(scrollY)); if (performance.now() - t0 < 700) setTimeout(s, 4); })();
      }).catch(() => {});
      await page.click('#lens a.pick[data-role="' + role + '"]', { timeout: 5000 }).catch(() => {});
      await page.waitForTimeout(100);
      const an = await page.evaluate(() => document.getAnimations().filter(a => a.playState === 'running').length).catch(() => 99);
      const q = await quiet(page, 1000);
      const ys = await page.evaluate(() => window.__ys).catch(() => []);
      const moved = [...new Set(ys.filter(y => y !== ys[0]))];
      if (moved.length === 1) sh.jumped++;
      sh.between += Math.max(0, moved.length - 1);
      sh.animations += an; sh.framesAfter += q.frames; sh.canvasAfter += q.canvas;
      if ((await readStop(page, role)).landed) sh.landed++;
    }
    out[shape.key] = sh;
    await ctx.close();
  }
  return out;
}

/* What a reader can work on the home page. Each control is pressed as a
   reader would, its end state is read off the page, and the second after it
   must ask for nothing. Under reduced motion the end state must be there at
   once, with no frame asked for on the way. */
const HANDS = [
  // the headline's word: its four lines open in the introduction's room, so
  // the list of roles under it stays where it was
  { at: '.intro', press: '.aw-word',
    set: () => { window.__roles = document.getElementById('lens').getBoundingClientRect().top + scrollY; },
    done: () => { const b = document.getElementById('aw'); return !b.hidden && document.querySelector('.aw-word').getAttribute('aria-expanded') === 'true'
      // on a phone the globe stands between the headline and the list: there the four lines must open straight
      // under the word that was pressed and be seen whole without scrolling
      && (innerWidth < 760 ? (a => a.top >= document.querySelector('h1').getBoundingClientRect().bottom - 2 && a.top < document.querySelector('#atlasmini').getBoundingClientRect().top && a.bottom <= innerHeight && scrollY === 0)(b.getBoundingClientRect())
        : Math.abs(document.getElementById('lens').getBoundingClientRect().top + scrollY - window.__roles) < 1.5); } },
  { at: '.intro', press: '.aw-turn',
    done: () => { const b = document.getElementById('aw'), f = b.querySelector('.aw-fig').textContent;
      return f === b.getAttribute('data-wrong') && f !== document.querySelector('.pick[data-role="data"] .ls-fig').textContent && /check 65/.test(b.querySelector('.aw-says').textContent); } },
  { at: '#audit', press: '#audit .wd-t:nth-child(2) .wd-b',
    done: () => { const t = document.querySelectorAll('#audit .wd-t'); return t[1].classList.contains('on') && !t[0].classList.contains('on')
      && document.querySelector('#audit .ex-fig b').textContent === t[1].querySelector('b').textContent
      && document.querySelector('#audit .ex-v').textContent === t[1].dataset.say; } },
  // scrolled to, the nought stands open: the blue words close it, and a
  // press on the drawing opens it again
  { at: '#tax', press: '#tax .z-go',
    done: () => { const z = document.querySelector('#tax .z-pull'); return +z.value === 0 && z.getAttribute('aria-valuetext') === z.dataset.shut; } },
  { at: '#tax', press: '#tax .fig-zero svg', where: { x: 12, y: 40 },
    done: () => { const z = document.querySelector('#tax .z-pull'); return +z.value === 100 && z.getAttribute('aria-valuetext') === z.dataset.open; } },
  // the four ways to average: Neither counts both sides equally, Sales
  // counts the purchases equally and weights the sales by units
  { at: '#data', press: '#data .pw-o[data-at="0"]', done: () => window.__side('c') && window.__side('s')
      && document.querySelector('#data .pw-o[data-at="0"]').getAttribute('aria-checked') === 'true' },
  { at: '#data', press: '#data .pw-o[data-at="2"]', done: () => window.__side('c') && !window.__side('s')
      && document.querySelector('#data .pw-o[data-at="2"]').getAttribute('aria-checked') === 'true' },
  // a skill pressed: the finding that stands beside it is the piece's own
  { at: '#statement', press: '#statement [data-skills="data"] [data-to="brittle-network"]', done: () => {
    const r = [...document.querySelectorAll('#statement tr[data-piece]')].filter(x => { const c = getComputedStyle(x); return c.display !== 'none' && c.visibility === 'visible'; });
    return r.length === 1 && r[0].dataset.piece === 'brittle-network' && r[0].querySelector('td b').textContent === document.querySelector('.sk-a[aria-pressed="true"] b').textContent
      && r[0].querySelector('th a').getAttribute('href') === 'brittle-network.html' && +r[0].querySelector('.tly').style.getPropertyValue('--p') === 1; } },
  // a tree pointed at says its score, and where that stands against the two
  // cut-offs, worked out here from the record
  { at: '#audit', press: '#audit .wd-box', point: async page => {
    const b = await page.evaluate(() => { const r = document.querySelector('#audit .wood').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; });
    for (let i = 1; i < 60; i++) {
      await page.mouse.move(b[0] + b[2] * (0.3 + 0.45 * i / 60), b[1] + b[3] * 0.55);
      if (await page.evaluate(() => !document.querySelector('.wd-tip').hidden)) return;
    }
  }, done: () => {
    const tip = document.querySelector('.wd-tip'), d = JSON.parse(document.getElementById('wd-data').textContent), s = parseFloat(tip.querySelector('b').textContent.replace('\u2212', '-'));
    const want = s > d.cuts[1] ? 'over both cut-offs' : s > d.cuts[0] ? 'over ' + d.cuts[0].toFixed(2).replace('-', '\u2212') + ', under ' + d.cuts[1].toFixed(2).replace('-', '\u2212') : 'under both cut-offs';
    return !tip.hidden && isFinite(s) && tip.querySelector('span').textContent === want; } },
];
// a side counted equally: its average line stands at the plain average of its lines
const SIDE_PROBE = () => {
  window.__side = k => {
    const d = JSON.parse(document.getElementById('iv-data').textContent), i = [...document.querySelectorAll('.iv-p')].findIndex(b => b.getAttribute('aria-pressed') === 'true');
    const r = d.rows[i], l = r[k === 'c' ? 2 : 3], ps = r[2].concat(r[3]).map(x => x[1]), lo = Math.min(...ps), hi = Math.max(...ps);
    const top = hi + 0.06 * (hi - lo), foot = lo - 0.36 * (hi - lo), av = l.reduce((a, x) => a + x[1], 0) / l.length;
    // and the average printed beside the steps is this product's own
    return Math.abs(parseFloat(document.querySelector('.ps').style.getPropertyValue('--' + k)) - (top - av) / (top - foot)) < 1e-3
      && document.querySelector(k === 'c' ? '.ps-ca b' : '.ps-sa b').textContent === '$' + (av / 100).toFixed(2);
  };
};
async function measureHands(browser, base, name, errs) {
  const out = {};
  for (const shape of [...ROLE_SHAPES, { ...ROLE_SHAPES[0], key: 'reduced' }]) {
    const red = shape.key === 'reduced';
    const { ctx, page } = await newShape(browser, shape, errs, red ? { reducedMotion: 'reduce' } : {});
    try { await page.goto(base + '/' + name, { waitUntil: 'networkidle', timeout: 60000 }); } catch (e) { /* measured anyway */ }
    await page.waitForTimeout(600);
    await page.evaluate(SIDE_PROBE).catch(() => {});
    const sh = { controls: HANDS.length, done: 0, frames: 0, framesAfter: 0 };
    for (const h of HANDS) {
      await page.evaluate(q => document.querySelector(q).scrollIntoView({ behavior: 'instant', block: 'center' }), h.press).catch(() => {});
      await page.waitForTimeout(450);
      if (h.set) await page.evaluate(h.set).catch(() => {});
      await page.evaluate(() => window.__rafReset()).catch(() => {});
      if (h.point) await h.point(page).catch(() => {});
      else await page.click(h.press, { timeout: 4000, position: h.where }).catch(() => {});
      await page.waitForTimeout(red ? 60 : 800);
      if (red) sh.frames += await page.evaluate(() => window.__pageRaf()).catch(() => 99);
      if (await page.evaluate(h.done).catch(() => false)) sh.done++;
      sh.framesAfter += (await quiet(page, 1000)).frames;
    }
    out[shape.key] = sh;
    await ctx.close();
  }
  return out;
}

/* worked: the drawings the scroll works. read gives what a drawing says, on
   the live page and in the document as the build wrote it (doc), which is
   what a reader without a script is given: the answer. The unrolled globe
   prints nothing as it turns, so its state is read off its pixels: how many
   times wider than tall it is, against the Equal Earth map's own shape. */
const WORKED = [
  { key: 'forest', sec: '#audit', el: '#audit .wd-box', read: d => [...d.querySelectorAll('#audit .wd-say:not(.wd-twin) :is(b, span)')].map(e => e.textContent).join(' ') },
  { key: 'dial', sec: '#sample', el: '#sample .dl-face', read: d => d.querySelector('#sample .dl-read b').textContent + ' ' + d.querySelector('#sample .dl-state').textContent },
  { key: 'zero', sec: '#tax', el: '#tax .z-box', read: d => (z => z.value > 99 ? 'open' : z.value < 1 ? 'whole' : 'between')(d.querySelector('#tax .z-pull')) },
  { key: 'map', sec: '#fpa', el: '#fpa .rl-stage', read: d => {
    // the words the point stands under: the growth and the value. As built,
    // what the handle says
    const two = t => t.match(/[\d.]+%|\$[\d.]+/g).join(' ');
    if (d !== document) return two(d.querySelector('#fpa .rl-grip').getAttribute('aria-valuetext'));
    const g = d.querySelector('#fpa .rl-grip').getBoundingClientRect(), x = g.left + g.width / 2, y = g.top + g.height / 2;
    const near = [...d.querySelectorAll('#fpa .rl-flag')].filter(f => +getComputedStyle(f).opacity > 0.9)
      .map(f => { const r = f.getBoundingClientRect(); return [Math.hypot(Math.max(r.left - x, 0, x - r.right), Math.max(r.top - y, 0, y - r.bottom)), f]; }).sort((a, b) => a[0] - b[0])[0];
    return near ? two(near[1].textContent) : 'nothing';
  } },
  { key: 'steps', sec: '#data', el: '#data .ps', read: d => d.querySelector('#data .ex-fig').textContent.trim() + ' ' + d.querySelector('#data .pw-o[aria-checked="true"]').textContent },
  { key: 'flat', sec: '#flat', el: '#flat .fa-map', read: d => {
    if (d !== document) return 'flat';
    const cv = d.querySelector('#flat canvas'), w = cv.width, h = cv.height, px = cv.getContext('2d').getImageData(0, 0, w, h).data;
    let x0 = w, x1 = 0, y0 = h, y1 = 0;
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (px[(y * w + x) * 4 + 3] > 40) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
    const shape = (x1 - x0) / (y1 - y0);
    return Math.abs(shape - 2.0547) < 0.03 ? 'flat' : shape < 1.2 ? 'round' : 'between';
  } },
];
/* the quiet ones, after the scenes: lines that take their ink as they come up
   the window. Each is all faint at the foot of it, part drawn on the way, whole
   at a third of the way down, faint again on the way back, and whole at once
   for a reader who jumps past it or asked for less motion. They are small, so
   where a large drawing begins, lands and settles is not asked of them. */
const QUIET_ONES = [
  // the count drawn for the finding that stands beside the skills: how much of
  // its ink shows. As the build wrote it, all of it
  { key: 'tally', el: '#statement .vc-found', read: d => {
    const p = d.querySelector(d === document ? '#statement tr.on .tly' : '#statement tr.item .tly').style.getPropertyValue('--p');
    return p === '' || +p >= 1 ? 'inked' : +p <= 0 ? 'faint' : 'part';
  } },
  // the two returns the team compared: how far across their lines are drawn
  { key: 'returns', el: '.vc-team .roa-plot', read: d => {
    const p = d.querySelector('.vc-team .roa').style.getPropertyValue('--p');
    return p === '' || +p >= 1 ? 'drawn' : +p <= 0 ? 'faint' : 'part';
  } },
];
/* What the hand in site.js asks of each drawing and what it gives it, seen
   from outside: follow() is wrapped as the script defines it, so every p that
   reaches a drawing passes here first, with the time it came. */
const HAND_SEEN = `(function(){var H,R=window.__hands=[];Object.defineProperty(window,'hand',{configurable:true,get:function(){return H},set:function(v){
  var f=v.follow;v.follow=function(el,o){var r={el:el,p:null,n:0,t:0},s=o.set;R.push(r);
    r.f=f.call(v,el,Object.assign({},o,{set:function(p){r.p=p;r.n++;r.t=performance.now();s(p)}}));return r.f};H=v}})})();`;
/* The least share of a drawing on screen when it starts to move, and how much
   scroll its answer has, whole, before its top leaves. A phone's header row
   stays over the page. A drawing that nearly fills the window starts with a
   quarter of itself in it. */
/* The words of a scene that are drawn part faded: their own opacity times that
   of everything they stand in. Between .05 and .9 a word is neither there nor
   gone. Nothing on Home is quieter than that by design; a word that is has to
   be named here, by selector, to be left out. */
const QUIET_WORDS = [];
const PALE = ([sec, quiet]) => [...document.querySelector(sec).querySelectorAll('*')].filter(e => {
  if (![...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()) || quiet.some(q => e.closest(q)) || /^(SCRIPT|STYLE|TITLE)$/i.test(e.tagName)) return false;
  const r = e.getBoundingClientRect(), s = getComputedStyle(e);
  if (!r.width || !r.height || s.visibility === 'hidden' || r.bottom < 0 || r.top > innerHeight) return false;
  let o = 1; for (let a = e; a; a = a.parentElement) o *= +getComputedStyle(a).opacity;
  return o > 0.05 && o < 0.9;
}).map(e => e.textContent.trim().slice(0, 30));
const STARTS = 1 / 3, STARTS_TALL = 1 / 4, TALL = 0.7, STAYS = 120, ROW = 56;
async function measureWorked(browser, base, name, errs) {
  const out = {};
  const one = async shape => {
    const red = shape.key === 'reduced';
    const { ctx, page } = await newShape(browser, shape, errs, red ? { reducedMotion: 'reduce' } : {});
    await page.addInitScript(HAND_SEEN);
    try { await page.goto(base + '/' + name, { waitUntil: 'networkidle', timeout: 60000 }); } catch (e) { /* measured anyway */ }
    await page.waitForTimeout(500);
    const sh = { drawings: WORKED.length + QUIET_ONES.length, large: WORKED.length, asked: 0, changed: 0, answered: 0, back: 0, jumped: 0, begun: 0, whole: 0, settled: 0, clear: 0, framesAfter: 0, runs: {}, wrong: [] };
    for (const w of WORKED) {
      const read = () => page.evaluate(`(${w.read})(document)`);
      const to = async (y, ms) => { await page.evaluate(y => scrollTo({ top: y, behavior: 'instant' }), Math.round(y)); await page.waitForTimeout(ms); };
      try {
        const want = await page.evaluate(`fetch(location.pathname).then(r => r.text()).then(t => (${w.read})(new DOMParser().parseFromString(t, 'text/html')))`);
        await page.evaluate(q => document.querySelector(q).scrollIntoView({ behavior: 'instant' }), w.sec);
        await page.waitForTimeout(w.key === 'forest' ? 1500 : 350);   // the forest is drawn in pieces, once
        // window scroll with the drawing's top at the foot of the window, and with its scene's top at the top
        const [under, top] = await page.evaluate(([e, s]) => [e, s].map((q, i) => document.querySelector(q).getBoundingClientRect().top + scrollY - (i ? 0 : innerHeight * 1.02)), [w.el, w.sec]);
        const said = [], bad = [];
        const tick = (k, ok, what) => { if (ok) sh[k]++; else bad.push(k + ': ' + what); };
        await to(under, 320);
        said.push(await read());
        if (red) {
          for (let i = 1; i <= 8; i++) { await to(under + (top - under) * i / 8, 70); said.push(await read()); }
          const all = said.every(s => s === want);
          tick('asked', all, said[0]); tick('changed', all, said.join(' / ')); tick('answered', said[8] === want, said[8]);
          await to(under, 70); const b = await read(); tick('back', b === want, b);
          await to(top, 70); const j = await read(); tick('jumped', j === want, j);
        } else {
          // down in short steps: where the p asked of it leaves 0 and where it comes to 1
          const run = await page.evaluate(async ([q, y0]) => {
            const e = document.querySelector(q), r = window.__hands.find(x => x.el === e), H = innerHeight;
            const seen = b => Math.max(0, Math.min(H, b.bottom) - Math.max(0, b.top)) / Math.min(b.height, H);
            let from = null, end = null;
            for (let y = y0; y < y0 + 2 * H && end === null; y += 12) {
              scrollTo({ top: y, behavior: 'instant' });
              await new Promise(d => requestAnimationFrame(() => requestAnimationFrame(d)));
              const b = e.getBoundingClientRect();
              if (from === null && r.f.asked > 0) from = { y: scrollY, seen: seen(b), tall: b.height / H };
              if (r.f.asked === 1) end = { y: scrollY, seen: seen(b), top: b.top, room: H - b.height };
            }
            return { from, end, H };
          }, [w.el, under]);
          const { from, end, H } = run, row = shape.touch ? ROW : 0, share = from.tall > TALL ? STARTS_TALL : STARTS;
          sh.runs[w.key] = [Math.round(from.y), Math.round(end.y), +from.seen.toFixed(2), +end.seen.toFixed(2), Math.round(end.top)];
          tick('begun', from.seen >= share - 0.005, 'starts with ' + from.seen.toFixed(2) + ' of it on screen');
          // whole, or all that the window holds under the scroll its answer is owed
          tick('whole', (end.seen > 0.995 || end.top <= STAYS + row + 24) && end.top - row >= STAYS, 'lands with ' + end.seen.toFixed(2) + ' of it on screen and its top at ' + Math.round(end.top));
          // what it says at rest: at the start still its question, at the end the answer, and between them, down and up, the same way;
          // a word that changes on the way has changed by then, and is there or is not
          const at = [from.y - 24, ...[1, 2, 3, 4, 5, 6, 7, 8].map(k => from.y + (end.y - from.y) * k / 9), end.y + 2], up = [], pale = new Set();
          const rest = async y => { await to(y, 460); (await page.evaluate(PALE, [w.sec, QUIET_WORDS])).forEach(t => pale.add(t)); return read(); };
          for (const y of at) said.push(await rest(y));
          for (const y of at.filter((y, i) => i % 3 === 0 && i < 9).reverse()) up.unshift(await rest(y));
          tick('asked', said[0] !== want && said[1] === said[0], said[0] + ' / ' + said[1]);
          tick('changed', new Set(said).size > 1, said.join(' / '));
          tick('answered', said[10] === want, said[10]);
          tick('back', up.every((s, i) => s === said[3 * i + 1]), up.join(' / ') + ' against ' + said.join(' / '));
          tick('clear', !pale.size, 'left part faded: ' + [...pale].join(', '));
          // a turn of a wheel in the middle: the drawing comes after it in more than one step, and is there within 300 ms
          // the Mac may stall for a tenth of a second under a run of its own: a drawing that is late is late three times
          let set;
          for (let go = 0; go < 3; go++) {
          await to(from.y + (end.y - from.y) * 0.4, 1000);
          set = await page.evaluate(async q => {
            const r = window.__hands.find(x => x.el === document.querySelector(q)), n = r.n;
            scrollBy({ top: 100, behavior: 'instant' }); const t0 = performance.now();
            await new Promise(d => setTimeout(d, 300));
            const there = r.p === r.f.asked && r.f.asked > 0 && r.f.asked < 1, steps = r.n - n, last = r.t - t0;
            await new Promise(d => setTimeout(d, 500));
            return { steps, last: Math.round(last), there, more: r.n - n - steps };
          }, w.el);
          if (set.there && set.steps >= 3 && set.last <= 300 && set.more === 0) break;
          }
          sh.runs[w.key].push(set.steps, set.last);
          tick('settled', set.there && set.steps >= 3 && set.last <= 300 && set.more === 0, JSON.stringify(set));
          // jumped to, from above: the answer at once, and kept while the reader looks round; gone back past the start, it is asked again
          await to(Math.max(0, under - H), 320);
          await to(top, 60);
          const j = [await read()]; await to(top - 60, 320); j.push(await read()); await to(under, 320); j.push(await read()); await to(from.y - 24, 320); j.push(await read());
          tick('jumped', j[0] === want && j[1] === want && j[2] === said[0] && j[3] === said[0], j.join(' / '));
          await to(top, 0);
        }
        await page.waitForTimeout(900);   // the small globe beside the scenes finishes turning to this one
        const f = (await quiet(page, 1000)).frames; sh.framesAfter += f;
        if (f) bad.push(f + ' frames after it');
        if (bad.length) sh.wrong.push((w.key + ' | ' + want + ' | ' + bad.join(' | ')).slice(0, 400));
      } catch (e) { sh.wrong.push(w.key + ': ' + String(e.message).split('\n')[0].slice(0, 160)); }
    }
    for (const w of QUIET_ONES) {
      const at = async (share, ms) => {
        await page.evaluate(([q, k]) => scrollTo({ top: Math.round(document.querySelector(q).getBoundingClientRect().top + scrollY - k * innerHeight), behavior: 'instant' }), [w.el, share]);
        await page.waitForTimeout(ms); return page.evaluate(`(${w.read})(document)`);
      };
      try {
        const want = await page.evaluate(`fetch(location.pathname).then(r => r.text()).then(t => (${w.read})(new DOMParser().parseFromString(t, 'text/html')))`);
        const said = [];
        for (const k of [1.02, 0.9, 0.75, 0.6, 0.45, 0.33]) said.push(await at(k, 320));
        const back = await at(1.02, 320); await at(2.2, 320);
        const jumped = await at(0.33, 60);
        const got = { asked: red ? said[0] === want : said[0] !== want, changed: red ? said.every(s => s === want) : said.includes('part'),
          answered: said[5] === want, back: back === said[0], jumped: jumped === want };
        for (const k of Object.keys(got)) if (got[k]) sh[k]++;
        await page.waitForTimeout(400);
        const f = (await quiet(page, 1000)).frames; sh.framesAfter += f;
        if (f || Object.values(got).some(v => !v)) sh.wrong.push([w.key, want, said.join(' '), back, jumped, f].join(' | '));
      } catch (e) { sh.wrong.push(w.key + ': ' + String(e.message).split('\n')[0].slice(0, 160)); }
    }
    // the skills are counted with them: every skill with a figure is pressed in
    // turn, and the one finding that stands must be the one it names, with the
    // figure printed beside the skill, its count drawn whole, and that skill
    // alone marked. A project done in a team is lit where it stands; on a
    // narrow screen its line is a plain link to it and is not pressed here
    try {
      sh.drawings++;
      const n = await page.evaluate(() => document.querySelectorAll('.sk-a').length), narrow = await page.evaluate(() => innerWidth < 1024);
      let right = n > 0, pressed = 0;
      for (let i = 0; i < n; i++) {
        const team = await page.evaluate(k => /^team-/.test(document.querySelectorAll('.sk-a')[k].dataset.to), i);
        if (team && narrow) continue;
        await page.evaluate(k => { const a = document.querySelectorAll('.sk-a')[k]; a.scrollIntoView({ behavior: 'instant', block: 'center' }); a.click(); }, i);
        await page.waitForTimeout(red ? 60 : 440);   // longer than the count takes to be ruled
        pressed++;
        const got = await page.evaluate(k => {
          const all = [...document.querySelectorAll('.sk-a')], a = all[k], to = a.dataset.to, fig = a.querySelector('b').textContent;
          const marked = all.filter(x => x.getAttribute('aria-pressed') === 'true').map(x => all.indexOf(x)).join(), lit = [...document.querySelectorAll('.vc-team li.lit')].map(x => x.id).join();
          if (/^team-/.test(to)) return marked === String(k) && lit === to ? '' : 'marked ' + marked + ', lit ' + lit;
          const seen = [...document.querySelectorAll('#statement tr[data-piece]')].filter(r => { const c = getComputedStyle(r); return c.display !== 'none' && c.visibility === 'visible'; });
          const r = seen[0], b = r && r.querySelector('td b'), box = b && b.getBoundingClientRect();
          return seen.length === 1 && r.dataset.piece === to && b.textContent === fig && box.height > 0 && +r.querySelector('.tly').style.getPropertyValue('--p') === 1 && marked === String(k) && lit === ''
            ? '' : 'marked ' + marked + ', shows ' + seen.map(x => x.dataset.piece + ' ' + x.querySelector('td b').textContent).join(' and ') + ' for ' + to + ' ' + fig;
        }, i);
        if (got) { right = false; sh.wrong.push('skills | ' + i + ' | ' + got); break; }
      }
      const f = (await quiet(page, 1000)).frames; sh.framesAfter += f;
      if (right && pressed > 12 && !f) { sh.asked++; sh.changed++; sh.answered++; sh.back++; sh.jumped++; }
    } catch (e) { sh.wrong.push('skills: ' + String(e.message).split('\n')[0].slice(0, 160)); }
    out[shape.key] = sh;
    await ctx.close();
  };
  await Promise.all([...ROLE_SHAPES, { ...ROLE_SHAPES[0], key: 'reduced' }].map(one));
  return out;
}

/* undersky: the ground behind the pages, beside the islands' cloud the one thing on the site that moves
   with nobody touching it, so it is held to more than anything else here. At
   2000 by 1200 with two dots to a pixel, the size of screen it costs most on:
   there is one of it, one canvas and nothing else, with no words, hidden from
   a screen reader, behind the page and out of the pointer's way. Photographed
   alone, no dot of it has more ink than the page allows it in the open, at
   most twenty parts in a hundred, and the average over the window is five or
   less. Then, down the page at five places in both themes, the places of
   everything that is read are taken (each line of text, each drawing and
   control) and no dot of it behind any of them has more than the page's own
   five parts or less (each to the rounding of a screen's 256 steps). Left
   alone it moves in the photograph, lets its lines widen by a step in so many
   seconds, at ten to fifteen pictures a second, and the page itself asks for
   no frame and draws nothing. A scroll, the pointer, a press and a role each
   reach it, a role changes the photograph, and two seconds after each it is
   back at its slow pace with nothing left of the answer. In a hidden tab it
   draws nothing, it is not printed, what its script does on the page's side for
   one event stays under two milliseconds in 95 events of 100 and so does what
   its worker does for a picture. For a reader who asked for less motion
   nothing they do changes the photograph by a dot; on the home page, where the
   globe itself goes up a little with the page, it is the photograph with the
   page back at its head that is held.

   And it is the far side of the globe. The strong dots of a photograph are
   laid back on the globe by undoing the stereographic projection, about a
   middle, a radius and a facing worked out here from the page itself: the
   globe's own box and the way it says it faces, the print's box and the north
   pole, or the column's and the turn the build gave the set the page shows. At
   each the density is worked out from the marks, and it must have a whole
   level there. That is asked of the still picture, and then again of the
   moving one after the reader has turned the globe by hand, or, where there is
   none, chosen a role: with the level the tide has reached by then the same
   dots must lie on whole levels by the new facing, and must not by the old
   one. So the ground follows the globe, and the measure can tell when it does
   not. The parallels and meridians and the marks, which are not levels, are
   left out by their place, and so on the home page is what lies within the
   reach of the opening to the islands, where the lines are bent round it: that
   has a measure of its own (gate). Past its reach they are where they were. */
const UNDERSKY = 'body[data-undersky]>.undersky[data-substrate="alive"]:first-child';
/* what the ground costs the page itself: its listeners, and since a scroll is read
   once a picture, also every callback it asks an animation frame for */
const LISTENER_COST = `(function(){var add=EventTarget.prototype.addEventListener,raf=window.requestAnimationFrame,inside=0;window.__cost=[];
  function mine(){var s=document.currentScript;return inside>0||!!s&&s.src.indexOf('undersky.js')>=0}
  function timed(f){return function(){var a=performance.now();inside++;try{return f.apply(this,arguments)}
    finally{inside--;__cost.push(performance.now()-a)}}}
  EventTarget.prototype.addEventListener=function(t,f,o){return add.call(this,t,typeof f==='function'&&mine()?timed(f):f,o)};
  window.requestAnimationFrame=function(f){return raf.call(window,typeof f==='function'&&mine()?timed(f):f)};})();`;
const SKY_ALONE = 'body>*:not(.undersky){visibility:hidden!important}';
/* two pictures compared, or one read: the most ink of any dot, and the share of dots that differ */
const SKY_READ = async ({ a, b, ink, paper, rects, discs }) => {
  const get = async s => { const i = new Image(); i.src = 'data:image/png;base64,' + s; await i.decode(); const c = document.createElement('canvas'); c.width = i.width; c.height = i.height; const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(i, 0, 0); return x.getImageData(0, 0, c.width, c.height).data; };
  const rgb = s => s.match(/[\d.]+/g).slice(0, 3).map(Number), I = rgb(ink), P = rgb(paper), whole = I.reduce((s, v, k) => s + Math.abs(v - P[k]), 0);
  const x = await get(a), y = b ? await get(b) : null; let most = 0, other = 0, sum = 0, read = 0;
  const wide = rects ? await (async () => { const i = new Image(); i.src = 'data:image/png;base64,' + a; await i.decode(); return i.width; })() : 0;
  const far = i => Math.abs(x[i] - P[0]) + Math.abs(x[i + 1] - P[1]) + Math.abs(x[i + 2] - P[2]);
  for (const [l, t, r, b2] of rects || []) for (let Y = Math.max(0, Math.floor(t)); Y < Math.min(x.length / 4 / wide, Math.ceil(b2)); Y++) for (let X = Math.max(0, Math.floor(l)); X < Math.min(wide, Math.ceil(r)); X++) {
    /* a round drawing is read where it is, not at the corners of its box */
    if ((discs || []).some(([cx, cy, R, L, T]) => l === L && t === T && Math.hypot(X - cx, Y - cy) > R)) continue;
    const d = far((Y * wide + X) * 4); if (d > read) read = d;
  }
  for (let i = 0; i < x.length; i += 4) {
    const d = far(i); if (d > most) most = d; sum += d;
    if (y && Math.abs(x[i] - y[i]) + Math.abs(x[i + 1] - y[i + 1]) + Math.abs(x[i + 2] - y[i + 2]) > 5) other++;
  }
  return { ink: most / whole, moved: other / (x.length / 4), tone: sum / (x.length / 4) / whole, read: read / whole };
};
/* where everything that is read stands in the window: each line of text, each
   drawing, picture and control. A thing as wide as the window is a ground the
   words stand on, not something read, and is left out; its own words are not */
const SKY_PLACES = () => {
  const rects = [], discs = [], W = innerWidth, H = innerHeight;
  const shown = e => e.checkVisibility ? e.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true }) : getComputedStyle(e).visibility !== 'hidden';
  const add = (r, box) => { if (r.width > 1 && r.height > 1 && r.bottom > 0 && r.top < H && r.right > 0 && r.left < W && (!box || r.width < W * 0.98)) rects.push([r.left, r.top, r.right, r.bottom]); };
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n = walk.nextNode(); n; n = walk.nextNode()) {
    const e = n.parentElement;
    if (!n.data.trim() || !e || e.closest('.undersky,script,style,noscript,.sr,.sr-only,.visually-hidden') || !shown(e)) continue;
    const range = document.createRange(); range.selectNodeContents(n);
    for (const r of range.getClientRects()) add(r, false);
  }
  for (const e of document.querySelectorAll('main img,main svg,main canvas,main input,main select,main button,header button,.totop')) {
    if (e.closest('.undersky,[hidden]') || !shown(e) || e.closest('#atlasmini')) continue;
    add(e.getBoundingClientRect(), true);
  }
  const g = document.querySelector('#atlasmini');
  if (g) { const r = g.getBoundingClientRect(); if (r.bottom > 0 && r.top < H) { add(r, true); discs.push([r.left + r.width / 2, r.top + r.height / 2, r.width * 0.49, r.left, r.top]); } }
  return { rects, discs };
};
/* where this page's ground stands: the middle and the radius of the circle the
   far side begins at, and which way it faces, worked out here from the page */
const SKY_STAND = ({ turns, set }) => {
  const look = document.body.getAttribute('data-undersky-look'), s = getComputedStyle(document.querySelector('main .shell')), c = document.querySelector('main .shell').getBoundingClientRect();
  const g = look === 'globe' && document.querySelector('#atlasmini'), f = look === 'print' && document.querySelector('svg.tpr');
  /* the axes of the reader, right, up and towards, each as a place on the globe */
  const facing = (y, p) => [[Math.cos(y), 0, Math.sin(y)], [Math.sin(y) * Math.sin(p), Math.cos(p), -Math.cos(y) * Math.sin(p)], [-Math.sin(y) * Math.cos(p), Math.sin(p), Math.cos(y) * Math.cos(p)]];
  if (g) {
    const r = g.getBoundingClientRect(), fill = +g.getAttribute('data-fill'), W = g.clientWidth, R = Math.min(W, g.clientHeight) * (W < 530 ? Math.min(0.42, fill + 0.015) : fill), way = g.__face();
    if (Math.abs(way.yaw - g.getAttribute('data-yaw')) > 0.001 || Math.abs(way.pitch - g.getAttribute('data-pitch')) > 0.001) throw new Error('the globe says it faces two ways');
    return { x: r.left + r.width / 2, y: r.top + r.height / 2, R: R * r.width / W, axes: facing(way.yaw, way.pitch) };
  }
  if (f) { const r = f.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2, R: r.height / 2, axes: facing(0, Math.PI / 2) }; }
  const l = c.left + parseFloat(s.paddingLeft), e = c.right - parseFloat(s.paddingRight);
  const q = turns[set || (look === 'far' ? 'selected' : 'independent')], long = Math.hypot(...q), [w, x, y, z] = q.map(v => v / long);
  return { x: (l + e) / 2, y: innerHeight / 2, R: Math.max(684, (e - l) / 2), axes: [[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]] };
};
/* the strong dots of a picture of the ground, how many of them the density of
   the marks has a whole level at, and how many of the grey ones the heaviest
   lines, a level in four */
const SKY_TRUE = async ({ a, marks, stand, sunk, W, H }) => {
  const i = new Image(); i.src = 'data:image/png;base64,' + a; await i.decode();
  const c = document.createElement('canvas'); c.width = i.width; c.height = i.height; const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(i, 0, 0);
  const d = x.getImageData(0, 0, c.width, c.height).data, { R, axes } = stand, k = c.width / W;
  /* the Atlas's own kernel, as the home page states it */
  const level = v => { let s = 0; for (const m of marks) { const q = 1 - v[0] * m[0] - v[1] * m[1] - v[2] * m[2]; if (q < 0.048) s += Math.exp(-110 * q) + 1.5 * Math.exp(-720 * q); } return 2.95 * Math.sqrt(s) + sunk; };
  const place = (X, Y) => { const p = (X - stand.x) / R, q = (stand.y - Y) / R, s = 1 + p * p + q * q, r = [2 * p / s, 2 * q / s, (2 - s) / s]; return [0, 1, 2].map(n => r[0] * axes[0][n] + r[1] * axes[1][n] + r[2] * axes[2][n]); };
  const spots = marks.map(m => { const r = axes.map(e => e[0] * m[0] + e[1] * m[1] + e[2] * m[2]); return r[2] < -0.999 ? [1e9, 1e9] : [stand.x + r[0] / (1 + r[2]) * R, stand.y - r[1] / (1 + r[2]) * R]; }).filter(p => p[0] > -9 && p[0] < W + 9 && p[1] > -9 && p[1] < H + 9);
  const near = new Set(); for (const p of spots) for (let Y = -6; Y <= 6; Y++) for (let X = -6; X <= 6; X++) near.add((Math.round(p[1]) + Y) * 4096 + Math.round(p[0]) + X);
  const ruled = (v, X, Y) => { const q = ((X - stand.x) ** 2 + (Y - stand.y) ** 2) / R / R, deg = R * (1 + q) / 2 * Math.PI / 180, la = Math.asin(Math.max(-1, Math.min(1, v[1]))) * 180 / Math.PI, lo = Math.atan2(v[0], v[2]) * 180 / Math.PI, off = t => Math.abs((((t + 15) % 30) + 30) % 30 - 15);
    return off(la) * deg < 2.5 || off(lo) * Math.cos(la * Math.PI / 180) * deg < 2.5; };
  const back = [d[0], d[1], d[2]], far = n => Math.abs(d[n] - back[0]) + Math.abs(d[n + 1] - back[1]) + Math.abs(d[n + 2] - back[2]);
  let most = 0; const all = []; for (let n = 0; n < d.length; n += 4) most = Math.max(most, far(n));
  for (let Y = 3; Y < H - 3; Y++) for (let X = 3; X < W - 3; X++) { const n = (Math.floor((Y + 0.5) * k) * c.width + Math.floor((X + 0.5) * k)) * 4; if (far(n) >= most * 0.8 && !near.has(Y * 4096 + X) && !(stand.bent && Math.hypot(X - stand.bent[0], Y - stand.bent[1]) < stand.bent[2])) all.push([X + 0.5, Y + 0.5, n]); }
  /* four thousand of them, taken evenly */
  let strong = 0, on = 0, grey = 0, fourth = 0; const step = Math.max(1, Math.floor(all.length / 4000));
  for (let n = 0; n < all.length; n += step) {
    const [X, Y, at] = all[n], v = place(X, Y); if (ruled(v, X, Y)) continue;
    const f = level(v); if (!(f - sunk > 1.2)) continue;
    const allow = 0.03 + 1.15 * Math.hypot(level(place(X + 1, Y)) - f, level(place(X, Y + 1)) - f);
    strong++; if (Math.abs(f - Math.round(f)) <= allow) on++;
    if (Math.abs((d[at + 2] - back[2]) - (d[at] - back[0])) < 6) { grey++; if (Math.abs(f - 4 * Math.round(f / 4)) <= allow) fourth++; }
  }
  return { strong, on, grey, fourth };
};
/* what the ground is drawn from, read back out of its script: the marks as
   places on the globe, and the turn the build gave each set. Check 77 holds
   both to the Atlas */
function skyPack() {
  const p = JSON.parse(fs.readFileSync(path.join(ROOT, 'undersky.js'), 'utf8').match(/PACK = (\{.*?\});/)[1]), raw = require('zlib').inflateSync(Buffer.from(p.q, 'base64')), marks = [];
  for (let n = 0; n < raw.length; n += 6) { const lo = raw.readUInt16LE(n) / 65535 * 2 * Math.PI - Math.PI, la = raw.readUInt16LE(n + 2) / 65535 * Math.PI - Math.PI / 2; marks.push([Math.cos(la) * Math.sin(lo), Math.sin(la), Math.cos(la) * Math.cos(lo)]); }
  return { marks, turns: Object.fromEntries(p.names.map((n, k) => [n, p.turns[k]])), stars: p.stars, links: p.links };
}
/* the ground's worker keeps its own time and draws its own lots. Here both are
   put in the hand of this measure, from outside, before the page's script runs:
   its clock can be sent ten times as fast to live through a quarter of an hour, or all
   but stopped for a photograph, and a lot can be given. The page's clock too. */
const SKY_CLOCK = `(()=>{const PRE='(()=>{const real=performance.now.bind(performance);let r=1,t0=real(),v0=t0;performance.now=()=>v0+(real()-t0)*r;const st=self.setTimeout.bind(self),lot=Math.random;self.setTimeout=(f,ms)=>st(f,(ms||0)/Math.max(r,1));'+
  'addEventListener("message",e=>{const d=e.data;if(d&&d.__rate!==undefined){v0=performance.now();t0=real();r=d.__rate;Math.random=d.__lot===undefined?lot:()=>d.__lot;e.stopImmediatePropagation()}});'+(window.__lot===undefined?'':'Math.random=()=>'+window.__lot+';')+'})();';
  const B=window.Blob,F=function(p,o){return new B(o&&o.type==='text/javascript'?[PRE].concat(p):p,o)};F.prototype=B.prototype;window.Blob=F;
  const W=window.Worker;window.Worker=function(u,o){return window.__sky=new W(u,o)};window.Worker.prototype=W.prototype;
  window.__skyRate=(rate,lot)=>__sky.postMessage({__rate:rate,__lot:lot});})();`;
/* the strokes of a shooting star the reader sent, read at every frame while it
   is there: where it began and ended, how near it came to a word that shows, how
   long it was there, and how many there were at once */
const SKY_FLIGHT = () => {
  window.__flight = { at: [], over: 0, most: 0, from: 0, till: 0 };
  const shown = e => e.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true });
  const words = [...document.querySelectorAll('.gp-name,.gp-say,.gp-go a,.gp-go button,.facing,.rail-nav a,.globe-go a,.globe-t,.globe-roles button')];
  (function look() {
    const all = document.querySelectorAll('.skyflight'), f = window.__flight, now = performance.now();
    if (!f) return;
    f.most = Math.max(f.most, all.length);
    if (all.length) {
      f.from = f.from || now; f.till = now;
      const boxes = words.filter(shown).map(e => { const r = document.createRange(); r.selectNodeContents(e); return r.getBoundingClientRect(); });
      for (const p of all[0].querySelectorAll('path')) {
        const q = (p.getAttribute('d') || '').match(/-?[\d.]+/g); if (!q) continue; const [a, b, c, d] = q.map(Number);
        if (boxes.some(r => [[a, b], [c, d]].some(([x, y]) => x > r.left && x < r.right && y > r.top && y < r.bottom))) f.over++;
        if (Math.hypot(a - c, b - d) > 0.05) f.at.push([a, b, c, d]);
      }
    }
    requestAnimationFrame(look);
  })();
};
/* stars: the pieces on the ground, and the links that shoot between them. On
   the home page, at 2000 by 1200:
     places  each star that stands in the open is drawn where the projection
             puts its piece, worked out here; those this browser has opened, and
             no others, are filled
     shot    with the clock run fast for a quarter of an hour or more: every
             streak is a link of the pieces, none begins within fifteen seconds
             of the end of the one before, and the average wait is as stated
     seen    five of them photographed twice on their way: between the two what
             changes most, by three times and more, is the great circle between
             the two pieces, with nothing of it behind what is read, and no dot
             has more than the most ink there may be
     named   the pointer on a star shows the name the globe calls the piece, in
             the open, and draws its links; a press turns the globe to it
     sent    a press on a star, and at 390 on each role under the globe, sends one:
             from there to the middle of the globe, over no word, never two at
             once, gone within a second and a half, with no frame after. Pointing
             at a role sends none. With less motion the globe goes there and
             nothing is sent. In a hidden tab none goes by
   and on the selected-work page a press on a star opens the piece. */
async function measureStars(browser, base, name, errs, pack) {
  const r = {}, ask = p => p.evaluate(q => document.querySelector(q).ask(), UNDERSKY);
  const open = async (extra, lot, trail) => {
    const ctx = await browser.newContext(Object.assign({ viewport: { width: 2000, height: 1200 }, deviceScaleFactor: 1 }, extra)), page = errs.on(await ctx.newPage());
    await page.addInitScript(`${lot === undefined ? '' : 'window.__lot=' + lot + ';'}${trail ? `try{localStorage.setItem('atlas.trail',${JSON.stringify(JSON.stringify(trail))})}catch(e){}` : ''}`);
    await page.addInitScript(SKY_CLOCK); await page.addInitScript(RAF_COUNTER);
    try { await page.goto(base + '/' + name, { waitUntil: 'load', timeout: 60000 }); } catch (e) { /* measured anyway */ }
    await page.waitForSelector(UNDERSKY + '.drawn', { state: 'attached', timeout: 8000 }); await page.waitForTimeout(1800);
    return { ctx, page };
  };
  const urls = pack.stars.map(s => s[5]), linked = new Set(pack.links.map(([a, b]) => urls[a] + '>' + urls[b]));
  const place = (stand, v) => { const q = stand.axes.map(e => e[0] * v[0] + e[1] * v[1] + e[2] * v[2]); return [stand.x + q[0] / (1 + q[2]) * stand.R, stand.y - q[1] / (1 + q[2]) * stand.R, q[2]]; };
  const reach = async (page, m) => { /* the pointer comes to a star and rests there */
    await page.mouse.move(m.x + 60, m.y + 40); await page.mouse.move(m.x + 2, m.y + 2, { steps: 6 }); await page.waitForTimeout(450);
    return page.evaluate(() => { const t = document.querySelector('.skyname'); if (!t || t.hidden) return null; const b = t.querySelector('b').getBoundingClientRect(), i = t.querySelector('i').getBoundingClientRect(); const e = document.elementFromPoint(t.getBoundingClientRect().left + 26, t.getBoundingClientRect().top + 26);
      return { name: t.querySelector('b').textContent, url: t.getAttribute('href'), tab: t.tabIndex, hit: !!e && t.contains(e), size: Math.min(parseFloat(getComputedStyle(t.querySelector('b')).fontSize), parseFloat(getComputedStyle(t.querySelector('i')).fontSize)), box: [Math.min(b.left, i.left), b.top, Math.max(b.right, i.right), i.bottom] }; });
  };
  if (name !== 'index.html') {
    const { ctx, page } = await open({}, 0.999), s = (await ask(page)).stars.filter(q => q.open > 0.8 && q.z < 0).sort((a, b) => b.open - a.open)[0];
    r.open = 0;
    if (s) { const t = await reach(page, s), n = pack.stars[urls.indexOf(s.url)][6]; r.open = t && t.name === n && t.hit ? 1 : 0; await page.mouse.click(s.x + 2, s.y + 2); await page.waitForTimeout(900); r.open += new URL(page.url()).pathname.slice(1) === s.url ? 1 : 0; }
    r.good = r.open === 2; await ctx.close(); return r;
  }
  /* five parts; SKYPART names the ones to run, for proving one planted fault quickly */
  const want = k => !process.env.SKYPART || process.env.SKYPART.split(',').includes(k), good = {}, star = {}; let w, page, stand, said, f;
  const tones = { }, alone = async p => { const tag = await p.addStyleTag({ content: SKY_ALONE }), png = await p.screenshot({ animations: 'allow' }); await tag.evaluate(n => n.remove()); return png.toString('base64'); };
  /* the piece that is nearest to the middle of the globe, worked out from the way it faces */
  const faced = ([y, p]) => { const to = [-Math.sin(y) * Math.cos(p), Math.sin(p), Math.cos(y) * Math.cos(p)], d = pack.stars.map(s => s[0] * to[0] + s[1] * to[1] + s[2] * to[2]), i = d.indexOf(Math.max(...d)); return d[i] > 0.99995 ? urls[i] : ''; };
  const flown = async p => p.evaluate(() => { const f = window.__flight, h = document.querySelector('#atlasmini'), g = h.getBoundingClientRect(), w = h.__face(), c = [g.left + g.width / 2, g.top + g.height * w.y], a = f.at; window.__flight = null;
    return { faces: [w.yaw, w.pitch], start: a.length ? a[0].slice(0, 2) : null, near: a.length ? Math.min(...a.map(q => Math.hypot(q[2] - c[0], q[3] - c[1]))) : 999, over: f.over, most: f.most, lasts: f.till - f.from }; });
  const colours = p => p.evaluate(() => { const p = document.createElement('i'); document.body.appendChild(p); p.style.color = 'var(--ink)'; const ink = getComputedStyle(p).color; p.style.color = 'var(--paper)'; const paper = getComputedStyle(p).color; p.remove(); return { ink, paper }; });
  /* the star the hand goes to: the most open one that has links */
  const pick = stars => stars.filter((q, i) => q.open > 0.85 && q.z < 0 && pack.links.some(l => l.includes(i))).sort((a, b) => b.open - a.open)[0];
  r.over = 0;
  if (want('places')) {
  // places, and the filled ones: every second piece has been opened
  const trail = {}; urls.forEach((u, i) => { if (i % 2) trail[u + (i % 3 ? '#part' : '')] = 1; });
  w = await open({ deviceScaleFactor: 2 }, 0.999, trail); page = w.page;
  const blank = await w.ctx.newPage();
  Object.assign(tones, await colours(page));
  stand = await page.evaluate(SKY_STAND, { turns: pack.turns }); said = await ask(page);
  const spots = pack.stars.map(s => place(stand, s));
  r.stars = said.stars.length; r.off = +Math.max(...spots.map((p, i) => p[2] < 0 && p[2] > -0.9 ? Math.hypot(p[0] - said.stars[i].x, p[1] - said.stars[i].y) : 0)).toFixed(2);
  const inOpen = said.stars.map((q, i) => i).filter(i => said.stars[i].open > 0.6 && spots[i][2] < 0);
  const lit = await blank.evaluate(async ({ a, at, ink, paper }) => {
    const i = new Image(); i.src = 'data:image/png;base64,' + a; await i.decode(); const c = document.createElement('canvas'); c.width = i.width; c.height = i.height; const x = c.getContext('2d'); x.drawImage(i, 0, 0);
    const rgb = s => s.match(/[\d.]+/g).slice(0, 3).map(Number), I = rgb(ink), P = rgb(paper), whole = I.reduce((s, v, k) => s + Math.abs(v - P[k]), 0), k = i.width / 2000;
    const dot = (X, Y) => { const d = x.getImageData(Math.round(X * k), Math.round(Y * k), 1, 1).data; return (Math.abs(d[0] - P[0]) + Math.abs(d[1] - P[1]) + Math.abs(d[2] - P[2])) / whole; };
    return at.map(([X, Y]) => { let ring = 0; for (let n = 0; n < 16; n++) ring += dot(X + 2.1 * Math.cos(n * Math.PI / 8), Y + 2.1 * Math.sin(n * Math.PI / 8)) / 16; return [dot(X, Y), ring]; });
  }, Object.assign({ a: await alone(page), at: inOpen.map(i => spots[i]) }, tones));
  r.drawn = inOpen.length; r.missing = lit.filter(l => !(l[1] > 0.05)).length;
  r.filled = inOpen.filter((i, n) => (i % 2 === 1) !== (lit[n][0] > 0.6 * lit[n][1])).length + said.stars.filter((q, i) => q.read !== (i % 2 === 1)).length;
  // the name, and a press
  Object.assign(star, pick(said.stars)); const before = await alone(page);
  const label = await reach(page, star), rects = (await page.evaluate(SKY_PLACES)).rects;
  r.named = !!label && label.url === star.url && label.name === pack.stars[urls.indexOf(star.url)][6] && label.hit && label.tab === -1 && label.size >= 12
    && !rects.some(q => q[2] - q[0] < 900 && q[0] < label.box[2] && q[2] > label.box[0] && q[1] < label.box[3] && q[3] > label.box[1] && !(q[0] >= label.box[0] - 60 && q[2] <= label.box[2] + 60 && q[1] >= label.box[1] - 60 && q[3] <= label.box[3] + 60));
  await page.waitForTimeout(500);
  const links = await blank.evaluate(SKY_READ, Object.assign({ a: await alone(page), b: before }, tones)); r.links = +links.moved.toFixed(4); r.linkInk = +links.ink.toFixed(4);
  await page.evaluate(SKY_FLIGHT); await page.mouse.click(star.x + 2, star.y + 2); await page.waitForTimeout(2300);
  f = await flown(page);
  r.sent = faced(f.faces) === star.url && !!f.start && Math.hypot(f.start[0] - star.x, f.start[1] - star.y) < 8 && f.near < 4 && f.most === 1 && f.lasts < 1500 ? 1 : 0; r.lasts = Math.round(f.lasts); r.over += f.over;
  const q = await quiet(page, 1200); r.after = q.frames;
  // pointing at a role sends none
  const flights = async p => (await ask(p)).flights.length, had = await flights(page), row = await page.evaluate(() => { const b = document.querySelector('#lens a[data-role="data"]').getBoundingClientRect(); return [b.left + b.width / 2, b.top + b.height / 2]; });
  await page.mouse.move(row[0], row[1], { steps: 4 }); await page.waitForTimeout(700); r.pointed = (await flights(page)) - had;
  await w.ctx.close();
  good.places = r.stars === urls.length && r.off < 1.5 && r.drawn >= 3 && r.missing === 0 && r.filled === 0 && r.named === true && r.links > 0.0004 && r.linkInk <= 0.204 && r.sent === 1 && r.after === 0 && r.pointed === 0;
  }
  if (want('waits')) {
  // the waits, and that each is a real link
  w = await open({}); page = w.page; const shot = new Map();
  await page.evaluate(() => __skyRate(40));
  for (let i = 0; i < 280; i++) { for (const s of (await ask(page)).streaks) shot.set(s.at.toFixed(3), s); await page.waitForTimeout(90); }
  const line = [...shot.values()].sort((a, b) => a.at - b.at), gaps = line.slice(1).map((s, i) => s.at - line[i].till);
  r.shot = line.length; r.gap = gaps.length ? +Math.min(...gaps).toFixed(1) : 0; r.mean = gaps.length ? +(gaps.reduce((a, b) => a + b, 0) / gaps.length).toFixed(1) : 0;
  r.unreal = line.filter(s => !linked.has(s.from + '>' + s.to)).length;
  // hidden: none goes by
  await page.evaluate(() => { Object.defineProperty(document, 'hidden', { configurable: true, get: () => true }); document.dispatchEvent(new Event('visibilitychange')); }); await page.waitForTimeout(200);
  const h0 = (await ask(page)).streaks.slice(-1)[0]; await page.waitForTimeout(6000); const h1 = (await ask(page)).streaks.slice(-1)[0]; r.hidden = (h0 && h0.at) === (h1 && h1.at) ? 0 : 1;
  await w.ctx.close();
  good.waits = r.shot >= 12 && r.gap >= 15 && r.mean > 25 && r.mean < 60 && r.unreal === 0 && r.hidden === 0;
  }
  if (want('seen')) {
  // five on their way
  r.seen = 0; r.read = 0; r.ink = 0; const see = await browser.newPage();
  for (const lot of [0.08, 0.27, 0.46, 0.65, 0.84]) {
    w = await open({}, lot); page = w.page; stand = await page.evaluate(SKY_STAND, { turns: pack.turns }); Object.assign(tones, await colours(page)); const where = await page.evaluate(SKY_PLACES);
    const wait = 15 - 25 * Math.log(1 - lot), s0 = await ask(page); await page.evaluate(l => __skyRate(30, l), lot); await page.waitForTimeout(Math.max(0, (wait - 5) / 30 * 1000)); await page.evaluate(l => __skyRate(1, l), lot);
    let s; for (let i = 0; i < 1500; i++) { s = await ask(page); if (s.streak) break; await page.waitForTimeout(8); }
    if (!s.streak) { await w.ctx.close(); continue; }
    await page.evaluate(l => __skyRate(0.001, l), lot); const way = s.streaks[s.streaks.length - 1], shots = [];
    for (const part of [0.35, 0.6]) {
      for (let i = 0; i < 400; i++) { s = await ask(page); const left = way.at + (way.till - way.at) * part - s.now; if (left <= 0) break; await page.evaluate(async ([l, ms]) => { __skyRate(1, l); await new Promise(f => setTimeout(f, ms)); __skyRate(0.001, l); }, [lot, Math.min(20, left * 1000)]); }
      await page.waitForTimeout(150); shots.push(await alone(page));
    }
    const A = pack.stars[urls.indexOf(way.from)], B = pack.stars[urls.indexOf(way.to)], arc = [], om = Math.acos(A[0] * B[0] + A[1] * B[1] + A[2] * B[2]);
    for (let i = 0; i <= 1500; i++) { const t = i / 1500, k = Math.sin((1 - t) * om) / Math.sin(om), l = Math.sin(t * om) / Math.sin(om); arc.push(place(stand, [0, 1, 2].map(n => A[n] * k + B[n] * l))); }
    const got = await see.evaluate(async ({ a, b, arc, rects, discs, ink, paper }) => {
      const get = async s => { const i = new Image(); i.src = 'data:image/png;base64,' + s; await i.decode(); const c = document.createElement('canvas'); c.width = i.width; c.height = i.height; const x = c.getContext('2d'); x.drawImage(i, 0, 0); return x.getImageData(0, 0, c.width, c.height); };
      const p = await get(a), q = await get(b), W = p.width, H = p.height, near = new Uint8Array(W * H), rgb = s => s.match(/[\d.]+/g).slice(0, 3).map(Number), I = rgb(ink), P = rgb(paper), whole = I.reduce((s, v, k) => s + Math.abs(v - P[k]), 0);
      for (let n = 0; n < arc.length - 1; n++) { const [x, y] = arc[n], [u, v] = arc[n + 1], parts = Math.min(400, Math.ceil(Math.hypot(u - x, v - y)) + 1); for (let m = 0; m < parts; m++) { const X = Math.round(x + (u - x) * m / parts), Y = Math.round(y + (v - y) * m / parts); for (let j = -4; j <= 4; j++) for (let i = -4; i <= 4; i++) if (X + i >= 0 && X + i < W && Y + j >= 0 && Y + j < H) near[(Y + j) * W + X + i] = 1; } }
      const word = (X, Y) => rects.some(([l, t, r, b]) => X >= l && X < r && Y >= t && Y < b && !discs.some(([cx, cy, R, L, T]) => l === L && t === T && Math.hypot(X - cx, Y - cy) > R));
      let on = 0, stray = 0, read = 0, most = 0, along = 0; const far = (d, i) => (Math.abs(d[i] - P[0]) + Math.abs(d[i + 1] - P[1]) + Math.abs(d[i + 2] - P[2])) / whole;
      for (let i = 0; i < W * H; i++) { const k = i * 4, f = far(p.data, k), g = far(q.data, k); most = Math.max(most, f, g); along += near[i];
        if (Math.abs(p.data[k] - q.data[k]) + Math.abs(p.data[k + 1] - q.data[k + 1]) + Math.abs(p.data[k + 2] - q.data[k + 2]) < 24) continue;
        if (near[i]) { on++; if (word(i % W, Math.floor(i / W))) read++; } else stray++; }
      return { on, clear: on / along / Math.max(1e-6, stray / (W * H - along)), read, most };
    }, Object.assign({ a: shots[0], b: shots[1], arc }, where, tones));
    if (process.env.SKYDBG) console.error(way.from, way.to, JSON.stringify(got));
    if (got.on > 40 && got.clear > 3) r.seen++; r.read += got.read; r.ink = +Math.max(r.ink, got.most).toFixed(4);
    await w.ctx.close();
  }
  await see.close(); good.seen = r.seen === 5 && r.read === 0 && r.ink <= 0.204;
  }
  if (want('phone')) {
  // a phone: each role under the globe
  w = await open({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true }, 0.999); page = w.page; r.roles = 0; r.asked = 0;
  for (const role of await page.evaluate(() => [...document.querySelectorAll('.globe-roles button[data-role]')].map(b => b.getAttribute('data-role')))) {
    const at = await page.evaluate(v => { const b = document.querySelector('.globe-roles button[data-role="' + v + '"]').getBoundingClientRect(); return [b.left + b.width / 2, b.top + b.height / 2, b.width, document.querySelector('.exhibit[data-role="' + v + '"]').getAttribute('data-url')]; }, role);
    await page.evaluate(SKY_FLIGHT); await page.touchscreen.tap(at[0], at[1]); await page.waitForTimeout(2200); f = await flown(page); r.asked++; r.over += f.over;
    if (process.env.SKYDBG) console.error(role, JSON.stringify(f));
    if (faced(f.faces) === at[3] && f.start && Math.hypot(f.start[0] - at[0], f.start[1] - at[1]) < 50 && f.near < 4 && f.most === 1 && f.lasts < 1500) r.roles++;
  }
  await w.ctx.close(); good.phone = r.asked === ROLES().length && r.roles === r.asked;
  }
  if (want('still')) {
  // less motion
  w = await open({ reducedMotion: 'reduce' }); page = w.page; await page.evaluate(() => __skyRate(30)); await page.waitForTimeout(4000);
  said = await ask(page); await page.evaluate(SKY_FLIGHT); const calm = pick(said.stars); await reach(page, calm); await page.mouse.click(calm.x + 2, calm.y + 2); await page.waitForTimeout(700);
  f = await flown(page); r.still = said.streaks.length === 0 && f.most === 0 && faced(f.faces) === calm.url; good.still = r.still; await w.ctx.close();
  }
  r.good = r.over === 0 && Object.values(good).every(q => q === true) && (!!process.env.SKYPART || Object.keys(good).length === 5);
  return r;
}
async function measureUndersky(browser, base, name, errs) {
  const ask = page => page.evaluate(q => document.querySelector(q).ask(), UNDERSKY);
  const press = page => page.evaluate(() => {
    const a = document.querySelector('header a[href]'), r = a.getBoundingClientRect();
    a.addEventListener('click', e => e.preventDefault(), { once: true });
    a.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, clientX: r.left + r.width / 2, clientY: r.top + r.height / 2 }));
  });
  const lens = (page, v) => page.evaluate(v => { document.documentElement.setAttribute('data-lens', v); document.dispatchEvent(new CustomEvent('lenschange', { detail: v })); }, v);
  const open = async extra => {
    const ctx = await browser.newContext(Object.assign({ viewport: { width: 2000, height: 1200 }, deviceScaleFactor: 2 }, extra));
    const page = errs.on(await ctx.newPage()), blank = await ctx.newPage();
    /* the lot is drawn so that no shooting star goes by here: they have a part of their own */
    await page.addInitScript('window.__lot=0.999;'); await page.addInitScript(SKY_CLOCK);
    await page.addInitScript(RAF_COUNTER); await page.addInitScript(LISTENER_COST);
    try { await page.goto(base + '/' + name, { waitUntil: 'networkidle', timeout: 60000 }); } catch (e) { /* measured anyway */ }
    await page.addStyleTag({ content: 'html{scroll-behavior:auto!important}' });
    await page.waitForSelector(UNDERSKY + '.drawn', { state: 'attached', timeout: 8000 });
    await page.waitForTimeout(1500);
    return { ctx, page, blank };
  };
  const alone = async (page, extra) => {
    const tag = await page.addStyleTag({ content: SKY_ALONE + (extra || '') });
    const png = await page.screenshot({ animations: 'allow', scale: 'css' });
    await tag.evaluate(n => n.remove());
    return png.toString('base64');
  };
  const r = { answers: {}, settles: {} }, pack = skyPack(), bent = q => q.gate && q.gate[3] > 0 ? [q.gate[0], q.gate[1], q.reach + 2] : null;
  try {
    const { ctx, page, blank } = await open({});
    Object.assign(r, await page.evaluate(q => {
      const u = document.querySelector(q), cs = getComputedStyle(u);
      let over = 0;
      for (let x = 40; x < innerWidth; x += 160) for (let y = 40; y < innerHeight; y += 120) if (document.elementsFromPoint(x, y).some(e => u.contains(e))) over++;
      return { many: document.querySelectorAll('.undersky,[data-substrate]').length, parts: [...u.querySelectorAll('*')].map(e => e.tagName.toLowerCase()).join(' '),
        words: u.textContent.trim().length, quietly: u.getAttribute('aria-hidden') === 'true', behind: cs.position === 'fixed' && +cs.zIndex < 0 && over === 0 };
    }, UNDERSKY));
    const colours = await page.evaluate(() => { const p = document.createElement('i'); document.body.appendChild(p); p.style.color = 'var(--ink)'; const ink = getComputedStyle(p).color; p.style.color = 'var(--paper)'; const paper = getComputedStyle(p).color; p.remove(); return { ink, paper }; });
    const read = (a, b) => blank.evaluate(SKY_READ, Object.assign({ a, b }, colours));
    Object.assign(r, await page.evaluate(() => ({ quiet: +document.body.getAttribute('data-undersky'), wide: +document.body.getAttribute('data-undersky-open'), look: document.body.getAttribute('data-undersky-look') })));
    // behind what is read, down the page, in both themes
    r.read = 0; r.places = 0;
    const theme0 = await page.evaluate(() => document.documentElement.getAttribute('data-theme'));
    for (const theme of ['dark', 'light']) {
      await page.evaluate(t => document.documentElement.setAttribute('data-theme', t), theme);
      await page.waitForTimeout(500);
      const tones = await page.evaluate(() => { const p = document.createElement('i'); document.body.appendChild(p); p.style.color = 'var(--ink)'; const ink = getComputedStyle(p).color; p.style.color = 'var(--paper)'; const paper = getComputedStyle(p).color; p.remove(); return { ink, paper }; });
      for (const at of [0, 0.12, 0.35, 0.65, 1]) {
        await page.evaluate(f => scrollTo(0, (document.documentElement.scrollHeight - innerHeight) * f), at);
        await page.waitForTimeout(900);
        const where = await page.evaluate(SKY_PLACES), shot = await alone(page);
        const got = await blank.evaluate(SKY_READ, Object.assign({ a: shot }, tones, where));
        r.places += where.rects.length;
        if (got.read > r.read) r.read = +got.read.toFixed(4);
        r.tone = +Math.max(r.tone || 0, got.tone).toFixed(4);
      }
    }
    await page.evaluate(t => t ? document.documentElement.setAttribute('data-theme', t) : document.documentElement.removeAttribute('data-theme'), theme0);
    await page.evaluate(() => scrollTo(0, 0));
    await page.waitForTimeout(2200);
    if (process.env.SKYDBG) console.error(await page.evaluate(q => [document.querySelector(q).style.cssText, getComputedStyle(document.querySelector(q)).opacity, document.querySelector(q).className, scrollY, document.documentElement.getAttribute("data-theme")].join(), UNDERSKY), JSON.stringify(await ask(page)));
    // left alone. A shooting star is drawn at full pace for a second; if one crossed, the ground is
    // looked at again at once, within the fifteen seconds in which no second one can come
    const alight = async () => { const a = await alone(page), s0 = await ask(page), t0 = Date.now(), q = await quiet(page, IDLE_MS), s1 = await ask(page); return { a, s0, q, s1, secs: (Date.now() - t0) / 1000, b: await alone(page) }; };
    let look = await alight(); if ((look.s1.frames - look.s0.frames) / look.secs >= 17) look = await alight();
    const { a, s0, q, s1, secs, b } = look;
    const by = (from, to, round) => ((to - from) % round + round) % round;
    r.tide = +(secs / Math.max(1e-9, by(s0.sunk, s1.sunk, 4))).toFixed(1);
    r.pace = +((s1.frames - s0.frames) / secs).toFixed(1); r.price = +s1.dear.toFixed(1);
    r.frames = q.frames; r.canvas = q.canvas; r.others = q.animations;
    const rest = await read(a, b); r.moved = +rest.moved.toFixed(4); r.ink = +rest.ink.toFixed(4); r.tone = +Math.max(r.tone, rest.tone).toFixed(4);
    // the reader's hand: each reaches it, and two seconds later there is nothing left of it
    // (a shooting star sets out only once the ground has settled, and may be on its way just then: it is let go by)
    const over = async key => { await page.waitForTimeout(2100); let s = await ask(page); if (s.streak) { await page.waitForTimeout(1300); s = await ask(page); } r.settles[key] = !s.going && s.high === 0 && s.rings === 0; return s; };
    const far = Math.min(500, await page.evaluate(() => document.documentElement.scrollHeight - innerHeight));
    for (let i = 1; i <= 20; i++) { await page.evaluate(y => scrollTo(0, y), far * i / 20); await page.waitForTimeout(16); }
    r.answers.scroll = (await ask(page)).going; r.answers.scroll = r.answers.scroll && Math.abs((await over('scroll')).scroll - far) < 1;
    await page.evaluate(() => scrollTo(0, 0)); await page.waitForTimeout(1500);
    await page.mouse.move(1000, 600); await page.mouse.move(1800, 160, { steps: 30 }); await page.waitForTimeout(120);
    r.answers.pointer = (await ask(page)).high > 0.2; await over('pointer');
    await press(page); await page.waitForTimeout(200); r.answers.press = (await ask(page)).rings > 0; await over('press');
    const plain = await alone(page), was = await page.evaluate(SKY_STAND, { turns: pack.turns }), first = (await ask(page)).set; await lens(page, 'tax'); const held = await over('role'), taxed = await alone(page);
    r.role = +(await read(plain, taxed)).moved.toFixed(4);
    r.answers.role = first !== 'tax' && held.set === 'tax' && held.lit === 1 && r.role > 0.006;
    // the ground goes with the globe, or to the role
    const round = await page.evaluate(() => { const g = document.querySelector('#atlasmini'), b = g && g.getBoundingClientRect(); return b && [b.left + b.width / 2, b.top + b.height / 2, b.width]; });
    if (r.look === 'print') { await lens(page, 'all'); await page.waitForTimeout(2100); }
    if (round) { await lens(page, 'all'); await page.mouse.move(round[0] - 60, round[1] + 20); await page.mouse.down(); await page.mouse.move(round[0] + 90, round[1] - 30, { steps: 12 }); await page.waitForTimeout(80); await page.mouse.up(); await page.mouse.move(20, 20); await page.waitForTimeout(4600); }
    const tide = async () => { const s = await ask(page); return s.sunk + s.scroll / 900; }, t1 = await tide(), shot = await alone(page), t2 = await tide(), then = await page.evaluate(SKY_STAND, { turns: pack.turns, set: 'tax' }); then.bent = was.bent = bent(await ask(page));
    const laid = stand => blank.evaluate(SKY_TRUE, { a: shot, marks: pack.marks, stand, sunk: (t1 + t2) / 2, W: 2000, H: 1200 }), now = await laid(then), old = await laid(was);
    /* the reach of the opening takes a part of the window away on Home, so there a hundred dots are enough */
    const few = then.bent ? 100 : 300;
    r.follows = now.strong > few ? +(now.on / now.strong).toFixed(4) : 0; r.left = old.strong > few ? +(old.on / old.strong).toFixed(4) : 1;
    r.turned = +(Math.acos(Math.min(1, then.axes[2].reduce((s, v, n) => s + v * was.axes[2][n], 0))) * 180 / Math.PI).toFixed(1);
    if (process.env.SKYDBG) console.error(JSON.stringify({ now, old, then, was, t1, t2 }));
    await lens(page, 'all'); await page.waitForTimeout(2100);
    let s2 = await ask(page); await page.waitForTimeout(1000); let s3 = await ask(page);
    if (s3.frames - s2.frames > 17) { await page.waitForTimeout(1300); s2 = await ask(page); await page.waitForTimeout(1000); s3 = await ask(page); }
    if (s3.frames - s2.frames > 17 || s3.set !== first) r.settles.role = false;
    r.cost = +(await page.evaluate(() => __cost.length > 20 ? __cost.sort((a, b) => a - b)[Math.floor(__cost.length * 0.95)] : 99)).toFixed(1);
    r.draw = +(s3.spent / Math.max(1, s3.frames)).toFixed(2);
    // on paper, and in a hidden tab
    await page.emulateMedia({ media: 'print' });
    r.printed = await page.evaluate(q => getComputedStyle(document.querySelector(q)).display !== 'none', UNDERSKY);
    await page.emulateMedia({ media: 'screen' });
    await page.evaluate(() => { Object.defineProperty(document, 'hidden', { configurable: true, get: () => true }); document.dispatchEvent(new Event('visibilitychange')); });
    await page.waitForTimeout(250);
    const h0 = await ask(page); await page.waitForTimeout(1000); r.hidden = (await ask(page)).frames - h0.frames;
    await ctx.close();
    // less motion
    const s = await open({ reducedMotion: 'reduce', deviceScaleFactor: 1 });
    const photo = () => alone(s.page, '.undersky{opacity:1!important}'), c0 = await photo(), n0 = (await ask(s.page)).frames, where = await s.page.evaluate(SKY_STAND, { turns: pack.turns }); where.bent = bent(await ask(s.page));
    await s.page.evaluate(() => scrollTo(0, 300)); await s.page.mouse.move(300, 200, { steps: 5 }); await press(s.page); await lens(s.page, 'audit'); await s.page.waitForTimeout(500);
    const globe = await s.page.evaluate(() => !!document.querySelector('#atlasmini'));
    if (globe) { await lens(s.page, 'all'); await s.page.evaluate(() => scrollTo(0, 0)); await s.page.waitForTimeout(500); }
    const c1 = await photo(), n1 = (await ask(s.page)).frames; await s.page.waitForTimeout(700);
    r.still = c0 === c1 && (await ask(s.page)).frames === n1 && (globe || n1 === n0);
    const t = await s.blank.evaluate(SKY_TRUE, { a: c0, marks: pack.marks, stand: where, sunk: 0, W: 2000, H: 1200 });
    /* a turn may leave few heavy lines at the edges. Where the ground has just been proved on three hundred dots or more, turned to a role,
       a hundred are enough for it at rest: on a wrong projection thirteen in a hundred of them are right by chance, and 97 are asked for */
    const least = where.bent ? [150, 100] : r.follows >= 0.97 ? [100, 100] : [400, 200];
    r.dots = t.strong; r.true = t.strong > least[0] ? +(t.on / t.strong).toFixed(4) : 0; r.fourth = t.grey > least[1] ? +(t.fourth / t.grey).toFixed(4) : 0;
    if (process.env.SKYDBG) console.error(JSON.stringify(t));
    await s.ctx.close();
    if (r.look !== 'weave') r.stars = await measureStars(browser, base, name, errs, pack);
  } catch (e) { r.err = String(e.message).split('\n')[0].slice(0, 200); }
  return r;
}

/* gate: the opening beside the globe on the home page, and the way through it.
   What is drawn is read from photographs of its own sheet alone, where it
   stands from its worker, and what the hand would touch from the page. */
/* the link over it is only made clear and not taken away, or the pointer would be over nothing and the gate would begin to shut */
const GATE_ALONE = 'body>*:not(.gate):not(.gate-over){visibility:hidden!important}.gate-over{opacity:0!important}';
/* the last picture of the way and the first one of the page it leads to, laid over each other there: how far apart
   they are before the drawing makes room for the words, from 0 to 1, a cell to twenty-four dots, on the whole and at the worst tenth;
   and, in patches of seventy-two dots, the worst one of all. Most of the picture is sea and sky, which look the same wherever the
   rocks are: the first two numbers do not see a rock that stands in one picture and is missing in the other, and the third one does */
const GATE_SEAM = async () => {
  const w = window.gateWay, v = window.__view; if (!w || !v || !window.isles) return [1, 1, 1];
  const i = new Image(); i.src = v.replace(/^url\(["']?/, '').replace(/["']?\)$/, ''); await i.decode();
  const cv = document.getElementById('plate'), W = innerWidth, H = innerHeight, m = (parseFloat(cv.style.height) - H) / 2, k = cv.width / W, c = document.createElement('canvas'), x = c.getContext('2d', { willReadFrequently: true }); c.width = W; c.height = H;
  const cells = N => { const d = x.getImageData(0, 0, W, H).data, o = []; for (let Y = 0; Y + N <= H; Y += N) for (let X = 0; X + N <= W; X += N) { const s = [0, 0, 0]; for (let y = 0; y < N; y += 2) for (let u = 0; u < N; u += 2) for (let j = 0; j < 3; j++) s[j] += d[((Y + y) * W + X + u) * 4 + j]; o.push(s.map(q => q / (N * N / 4) / 255)); } return o; };
  const apart = (a, b) => a.map((p, n) => Math.max(...p.map((q, j) => Math.abs(q - b[n][j])))).sort((p, q) => q - p);
  x.drawImage(i, 0, 0, W, H); const a = [cells(24), cells(72)]; isles.draw(scrollY, w.t, 0); x.drawImage(cv, 0, m * k, cv.width, H * k, 0, 0, W, H); const b = [cells(24), cells(72)];
  const far = apart(a[0], b[0]); return [far.reduce((p, q) => p + q, 0) / far.length, far[Math.floor(far.length / 10)], apart(a[1], b[1])[0]].map(q => +q.toFixed(4));
};
/* one photograph of it: the most ink of any dot, of any behind something read, and of any on the
   globe's face; and how far the words' own colour stands from 99 in 100 of the dots round them */
const GATE_READ = async ({ a, under, rects, face, said, paper }) => {
  const get = async q => { const i = new Image(); i.src = 'data:image/png;base64,' + q; await i.decode(); const c = document.createElement('canvas'); c.width = i.width; c.height = i.height; const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(i, 0, 0); return [x.getImageData(0, 0, c.width, c.height).data, c]; };
  const [d, c] = await get(a), u = under ? (await get(under))[0] : d, W = c.width, P = paper.match(/[\d.]+/g).slice(0, 3).map(Number);
  const far = n => Math.max(Math.abs(d[n] - P[0]), Math.abs(d[n + 1] - P[1]), Math.abs(d[n + 2] - P[2])) / 255, lum = v => { const q = v.map(u => (u /= 255) <= 0.04045 ? u / 12.92 : ((u + 0.055) / 1.055) ** 2.4); return 0.2126 * q[0] + 0.7152 * q[1] + 0.0722 * q[2]; };
  const over = ([l, t, r, b], f) => { for (let Y = Math.max(0, Math.floor(t)); Y < Math.min(c.height, Math.ceil(b)); Y++) for (let X = Math.max(0, Math.floor(l)); X < Math.min(W, Math.ceil(r)); X++) f((Y * W + X) * 4, X, Y); };
  let all = 0, read = 0, onFace = 0; const near = []; for (let n = 0; n < d.length; n += 4) all = Math.max(all, far(n));
  for (const q of rects) over(q, n => { read = Math.max(read, far(n)); });
  over([face[0] - face[2], face[1] - face[2], face[0] + face[2], face[1] + face[2]], (n, X, Y) => { if (Math.hypot(X + 0.5 - face[0], Y + 0.5 - face[1]) < face[2] * 0.985) onFace = Math.max(onFace, far(n)); });
  let words = 99; for (const [q, tone] of said) { near.length = 0; const t = lum(tone.match(/[\d.]+/g).slice(0, 3).map(Number)); over(q, n => { const l = lum([u[n], u[n + 1], u[n + 2]]); near.push((Math.max(l, t) + 0.05) / (Math.min(l, t) + 0.05)); }); near.sort((p, q) => p - q); if (near.length) words = Math.min(words, near[Math.floor(near.length * 0.01)]); }
  return { all, read, face: onFace, words };
};
const GATE_PAGE = () => {
  const g = document.getElementById('atlasmini'), r = g.getBoundingClientRect(), f = g.__face(), x = r.left + r.width / 2, y = r.top + r.height * f.y, R = r.width * f.r, w = document.querySelector('.gate-way'), s = document.querySelector('.isles-go'), b = e => { const q = e.getBoundingClientRect(); return [q.left, q.top, q.right, q.bottom]; };
  let touch = 0; for (const q of [0.35, 0.7, 0.97]) for (let n = 0; n < 12; n++) { const e = document.elementFromPoint(x + Math.cos(n * Math.PI / 6) * R * q, y + Math.sin(n * Math.PI / 6) * R * q); if (e && g.contains(e)) touch++; }
  const p = document.createElement('i'); document.body.appendChild(p); p.style.color = 'var(--paper)'; const paper = getComputedStyle(p).color; p.remove();
  return { face: [x, y, R], way: w && !w.hidden && getComputedStyle(w).visibility !== 'hidden' ? b(w) : null, said: s.checkVisibility({ checkVisibilityCSS: true, checkOpacity: true }) ? b(s) : null, names: w ? [...w.querySelectorAll('span')].filter(e => e.checkVisibility({ checkVisibilityCSS: true, checkOpacity: true })).map(b) : [], tones: w ? [...w.querySelectorAll('span')].filter(e => e.checkVisibility({ checkVisibilityCSS: true, checkOpacity: true })).map(e => getComputedStyle(e).color) : [], head: b(document.querySelector('body>header'))[3], apart: getComputedStyle(s).position === 'absolute', touch, tone: getComputedStyle(s).color, paper, wide: document.documentElement.scrollWidth - innerWidth };
};
async function measureGate(browser, base, name) {
  const errs = [], r = { sizes: 3, up: 0, read: 0, face: 0, touch: 0, words: 99, opens: [], shuts: [], wider: [], names: [], sideways: 0, rests: 0, gone: 0, early: 0, fetched: 0, frames: 0, canvas: 0, others: 0, printed: 0, way: {}, key: {}, less: {}, phone: {} };
  const open = async (extra, theme) => {
    const ctx = await browser.newContext(Object.assign({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 }, extra)), page = await ctx.newPage(), asked = [];
    page.on('pageerror', e => errs.push(e.message.slice(0, 160))); page.on('console', m => { if (m.type() === 'error') errs.push(m.text().slice(0, 160)); }); page.on('request', q => { if (/isles/.test(q.url())) asked.push(q.url()); });
    await page.addInitScript(RAF_COUNTER); await page.addInitScript(t => { try { localStorage.setItem('theme', t); } catch (e) {} addEventListener('DOMContentLoaded', () => { window.__came = document.documentElement.classList.contains('came'); window.__view = document.documentElement.style.getPropertyValue('--view'); }); }, theme || 'dark');
    try { await page.goto(base + '/' + name, { waitUntil: 'networkidle', timeout: 60000 }); } catch (e) { /* measured anyway */ }
    await page.waitForSelector(UNDERSKY + '.drawn', { state: 'attached', timeout: 8000 }); await page.waitForTimeout(2600);
    return { ctx, page, asked };
  };
  const ask = page => page.evaluate(q => document.querySelector(q).ask(), UNDERSKY), until = async (page, f, most) => { const t = Date.now(); while (Date.now() - t < most) { if (f(await ask(page))) return Date.now() - t; await page.waitForTimeout(40); } return 9999; };
  const middle = q => [(q[0] + q[2]) / 2, (q[1] + q[3]) / 2], there = async (page, most) => { const t = Date.now(); try { await page.waitForURL('**/isles.html*', { timeout: most, waitUntil: 'commit' }); return Date.now() - t; } catch (e) { return 9999; } };
  const rests = async page => { const q = await quiet(page); r.frames += q.frames; r.canvas += q.canvas; r.others += q.animations; };
  const one = async ([width, height, theme], n) => {
    const { ctx, page, asked } = await open({ viewport: { width, height } }, theme), blank = await ctx.newPage(); await page.bringToFront();
    const look = async state => {
      const at = await page.evaluate(GATE_PAGE), places = (await page.evaluate(SKY_PLACES)).rects, own = q => q[3] <= at.head + 1 || [at.said, ...at.names].some(m => m && q[0] >= m[0] - 2 && q[2] <= m[2] + 2 && q[1] >= m[1] - 2 && q[3] <= m[3] + 2), globe = q => Math.abs((q[0] + q[2]) / 2 - at.face[0]) < 2 && q[2] - q[0] > at.face[2];
      const tag = await page.addStyleTag({ content: GATE_ALONE }), a = (await page.screenshot({ animations: 'allow', scale: 'css' })).toString('base64'); await tag.evaluate(e => e.remove());
      const bare = at.apart || at.names.length ? await page.addStyleTag({ content: '.isles-go,.gate-way span{color:transparent!important}' }) : null, under = bare && (await page.screenshot({ animations: 'allow', scale: 'css' })).toString('base64'); if (bare) await bare.evaluate(e => e.remove());
      const got = await blank.evaluate(GATE_READ, { a, under, rects: places.filter(q => !own(q) && !globe(q)), face: at.face, said: [at.apart && at.said ? [at.said, at.tone] : null, ...at.names.map((q, i) => [q, at.tones[i]])].filter(Boolean), paper: at.paper });
      r.read = Math.max(r.read, got.read); r.face = Math.max(r.face, got.face); r.touch += at.touch; r.words = Math.min(r.words, got.words); r.sideways = Math.max(r.sideways, at.wide); return { at, got };
    };
    const s0 = await ask(page), shut = await look(); if (s0.gate[3] === 1 && shut.at.way && shut.at.said && shut.got.all > 0.3) r.up++;
    await rests(page); if (n === 0) r.early = asked.length;
    if (shut.at.way) {
      const p = middle(shut.at.way); await page.mouse.move(p[0], p[1] - 6); await page.mouse.move(p[0], p[1], { steps: 3 }); r.opens.push(await until(page, s => s.ajar >= 0.98, 3000)); await page.waitForTimeout(1200);
      const s1 = await ask(page); r.wider.push(+(s1.gate[2] / s0.gate[2]).toFixed(2)); r.names.push((await look()).at.names.length); await rests(page); if (n === 0) r.fetched = asked.length;
      await page.mouse.move(width * 0.3, height * 0.6, { steps: 3 }); r.shuts.push(await until(page, s => s.ajar <= 0.02, 3000)); await page.waitForTimeout(2200); const s2 = await ask(page); if (!s2.going || s2.streak) r.rests++;
    }
    await page.evaluate(() => scrollTo({ top: 520, behavior: 'instant' })); await page.waitForTimeout(1500); const far = await look(); if (far.got.all < 0.01 && !far.at.way) r.gone++;
    r.touch -= far.at.touch; await page.emulateMedia({ media: 'print' }); if (await page.evaluate(() => { const g = document.querySelector('.gate'); return !!g && getComputedStyle(g).display !== 'none'; })) r.printed++;
    await ctx.close();
  };
  const passage = async () => {
    const { ctx, page } = await open({}); let at = await page.evaluate(GATE_PAGE); if (!at.way) return ctx.close(); const p = middle(at.way);
    await page.mouse.move(p[0] + 4, p[1]); await page.mouse.move(p[0], p[1]); await page.waitForTimeout(900); await page.mouse.down(); await page.mouse.up(); r.way.ms = await there(page, 5000); await page.waitForLoadState('domcontentloaded'); r.way.came = await page.evaluate(() => window.__came === true);
    let left = 9999; const t = Date.now(); while (Date.now() - t < 9000) { if (await page.evaluate(() => !document.documentElement.classList.contains('came') && document.querySelector('.plate').classList.contains('up'))) { left = Date.now() - t; break; } await page.waitForTimeout(100); }
    r.way.seam = await page.evaluate(GATE_SEAM); r.way.left = left; r.way.kept = await page.evaluate(() => sessionStorage.getItem('gate.view') !== null || document.documentElement.style.getPropertyValue('--view') !== '');
    await page.goBack({ waitUntil: 'load' }); await page.waitForTimeout(2600); const s = await ask(page); r.way.back = s.ajar === 0 && s.dive === 0 && await page.evaluate(() => getComputedStyle(document.querySelector('main')).opacity === '1' && !document.documentElement.classList.contains('through')); await ctx.close();
  };
  /* a press on one of the four goes to that one: its name says its figure when it is pointed at, the address is its own,
     its rock stands in front, its words are read, and the two pictures are one there too */
  const isle = async () => {
    const { ctx, page } = await open({ viewport: { width: 2000, height: 1200 } }), p = middle((await page.evaluate(GATE_PAGE)).way); await page.mouse.move(p[0] + 4, p[1]); await page.mouse.move(p[0], p[1]); await until(page, s => s.ajar >= 0.99 && s.rich >= 1, 6000); await page.waitForTimeout(700);
    const q = await page.evaluate(() => { const b = document.querySelectorAll('.gate-way span')[1].getBoundingClientRect(); return [b.left + b.width / 2, b.bottom + 14]; }); await page.mouse.move(q[0], q[1], { steps: 4 }); await page.waitForTimeout(500);
    r.isle = { says: await page.evaluate(() => { const e = document.querySelectorAll('.gate-way span'); return e[1].innerText.replace(/\s+/g, ' ').trim() + (e[0].querySelector('i').checkVisibility() ? ' and more' : ''); }) }; await page.mouse.down(); await page.mouse.up(); r.isle.ms = await there(page, 5000);
    await page.waitForSelector('.plate.up', { state: 'attached', timeout: 20000 }).catch(() => {}); await page.waitForTimeout(1600); Object.assign(r.isle, await page.evaluate(() => ({ url: location.hash, front: isles.front().i, words: getComputedStyle(document.querySelector('#isle-audit')).visibility === 'visible' && Math.abs(document.querySelector('#h-audit').getBoundingClientRect().top - innerHeight * 0.13) < innerHeight * 0.12 && getComputedStyle(document.querySelector('main')).opacity === '1' })).catch(() => ({}))); r.isle.seam = await page.evaluate(GATE_SEAM); await ctx.close();
  };
  const key = async () => {
    const { ctx, page } = await open({ viewport: { width: 1600, height: 1000 } }); await page.keyboard.press('Tab'); await page.focus('.isles-go'); r.key.stays = await page.evaluate(() => document.activeElement.classList.contains('isles-go')); r.key.opens = await until(page, s => s.ajar >= 0.98, 3000); await page.keyboard.press('Enter'); r.key.ms = await there(page, 5000); await ctx.close();
    /* and in a window so low that the words are under its edge, where the key brings them up */
    const w = await open({}); await w.page.keyboard.press('Tab'); await w.page.focus('.isles-go'); await w.page.waitForTimeout(900); r.key.low = await w.page.evaluate(() => { const e = document.activeElement, b = e.getBoundingClientRect(); return e.classList.contains('isles-go') && b.top >= 0 && b.bottom <= innerHeight && b.height > 0; }); await w.ctx.close();
  };
  /* a tablet turned while the page is scrolled, a page opened again half way down, and the enlarged globe
     put away by the turn: back at its head each time the gate stands where it should, and the ground has its lines */
  const turns = async () => {
    const top = p => p.evaluate(() => scrollTo({ top: 0, behavior: 'instant' })), good = async p => { await p.waitForTimeout(1500); const s = await ask(p), at = await p.evaluate(GATE_PAGE), m = at.way && middle(at.way); return s.gate[3] === 1 && s.gate[2] > 20 && !!m && Math.hypot(m[0] - s.gate[0], m[1] - s.gate[1]) < 3 && !!at.said; };
    r.turned = {}; let w = await open({ viewport: { width: 820, height: 1180 } });
    await w.page.evaluate(() => scrollTo({ top: 700, behavior: 'instant' })); await w.page.waitForTimeout(300); await w.page.setViewportSize({ width: 1180, height: 820 }); await w.page.waitForTimeout(700); await top(w.page); r.turned.tablet = await good(w.page);
    await w.page.focus('.isles-go', { preventScroll: true }); await w.page.keyboard.press('Shift+Tab'); await w.page.keyboard.press('Tab'); r.turned.words = await until(w.page, s => s.ajar >= 0.98, 3000) <= 2000; await w.ctx.close();
    w = await open({ viewport: { width: 1440, height: 900 } }); await w.page.evaluate(() => scrollTo({ top: 900, behavior: 'instant' })); await w.page.waitForTimeout(400); await w.page.reload({ waitUntil: 'networkidle' }); await w.page.waitForTimeout(2600); r.turned.from = await w.page.evaluate(() => scrollY > 300); await top(w.page); r.turned.again = await good(w.page); await w.ctx.close();
    w = await open({ viewport: { width: 820, height: 1180 } }); await w.page.evaluate(() => { document.getElementById('sphere-expand-btn').click(); }); await w.page.waitForTimeout(400); await w.page.setViewportSize({ width: 1180, height: 820 }); await w.page.waitForTimeout(700); await top(w.page); r.turned.large = await good(w.page); await w.ctx.close();
  };
  /* a machine whose worker is given no graphics: there is no gate, the words lead there as any link does, and the page is never taken away */
  const bare = async () => {
    const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } }), page = await ctx.newPage(); page.on('pageerror', e => errs.push(e.message.slice(0, 160)));
    await page.addInitScript(() => { const B = window.Blob; window.Blob = function (parts, o) { return new B(o && o.type === 'text/javascript' ? ['OffscreenCanvas.prototype.getContext=function(){return null};'].concat(parts) : parts, o); }; addEventListener('click', () => setTimeout(() => { window.__faded = getComputedStyle(document.querySelector('main')).opacity; sessionStorage.setItem('faded', window.__faded); }, 250)); });
    await page.goto(base + '/' + name, { waitUntil: 'networkidle', timeout: 60000 }); await page.waitForTimeout(1500); const at = await page.evaluate(GATE_PAGE);
    r.bare = { way: !!at.way, ground: await page.evaluate(() => document.documentElement.classList.contains('no-ground')) }; await page.route('**/isles.html', async q => { await new Promise(f => setTimeout(f, 500)); await q.continue(); });
    await page.click('.isles-go'); r.bare.ms = await there(page, 4000); r.bare.faded = await page.evaluate(() => sessionStorage.getItem('faded')); await ctx.close();
  };
  const less = async () => {
    const { ctx, page } = await open({ reducedMotion: 'reduce' }), n0 = (await ask(page)).frames; await page.waitForTimeout(900); const n1 = (await ask(page)).frames, at = await page.evaluate(GATE_PAGE); if (!at.way) return ctx.close(); const p = middle(at.way);
    await page.mouse.move(p[0], p[1]); await page.waitForTimeout(300); const a = await ask(page); await page.waitForTimeout(700); const b = await ask(page); await page.mouse.move(300, 600); await page.waitForTimeout(500); const c = await ask(page);
    r.less = { alone: n1 - n0, open: a.ajar, drawn: b.frames - n1, shut: c.ajar }; await page.mouse.move(p[0], p[1]); const f0 = (await ask(page)).frames; for (let i = 0; i < 12; i++) { await page.mouse.move(p[0] + i % 5, p[1] + i % 3); await page.waitForTimeout(16); } r.less.many = (await ask(page)).frames - f0; await page.mouse.move(p[0], p[1]); await page.mouse.down(); await page.mouse.up(); r.less.ms = await there(page, 3000); await page.waitForLoadState('domcontentloaded'); r.less.came = await page.evaluate(() => window.__came === true); await ctx.close();
  };
  /* on a phone it stands in its row beside the words, clear of them, and a tap on either goes through */
  const phone = async () => {
    const { ctx, page } = await open({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true }), blank = await ctx.newPage(); await page.bringToFront();
    await page.evaluate(() => { const e = document.querySelector('.isles-go').getBoundingClientRect(); scrollTo({ top: scrollY + e.top - innerHeight * 0.5, behavior: 'instant' }); }); await page.waitForTimeout(1800);
    const at = await page.evaluate(GATE_PAGE), s = await ask(page), places = (await page.evaluate(SKY_PLACES)).rects.filter(q => q[3] > at.head + 1 && !(Math.abs((q[0] + q[2]) / 2 - at.face[0]) < 2 && q[2] - q[0] > at.face[2]));
    const tag = await page.addStyleTag({ content: GATE_ALONE }), a = (await page.screenshot({ animations: 'allow', scale: 'css' })).toString('base64'); await tag.evaluate(e => e.remove());
    const got = await blank.evaluate(GATE_READ, { a, rects: places, face: at.face, said: [], paper: at.paper });
    r.phone = { gate: s.gate[3], isles: s.rich, drawn: got.all > 0.3, read: +got.read.toFixed(4), way: !!at.way, wide: at.wide, words: !!at.said && at.said[3] - at.said[1] >= 24 && at.said[0] >= 0 && at.said[2] <= 390 };
    await page.touchscreen.tap(s.gate[0], s.gate[1]); r.phone.ms = await there(page, 5000); await page.waitForLoadState('domcontentloaded'); r.phone.came = await page.evaluate(() => window.__came === true); await ctx.close();
  };
  try { await Promise.all([one([2000, 1200, 'dark'], 0), less()]); await Promise.all([one([1440, 900, 'light'], 1), phone()]); await Promise.all([one([1024, 768, 'dark'], 2), key()]); await Promise.all([passage(), turns()]); await Promise.all([bare(), isle()]); } catch (e) { r.err = String(e.message).split('\n')[0].slice(0, 200); }
  r.read = +r.read.toFixed(4); r.face = +r.face.toFixed(4); r.words = +r.words.toFixed(2); r.errors = errs.length; if (errs.length) r.what = errs[0];
  return r;
}

/* held: the globe on the home page in the reader's hand. The hand is worked
   through the browser's own input, with the time of every event set, so the
   same throw can be made with sixty reports a second and with a hundred and
   twenty. Where the globe stands is read from the way it says it faces; where
   a place on it is drawn, and which piece is nearest to the middle, are
   worked out here from the page's own payload, never asked of the script.
     grip    a place taken hold of stays within two pixels of the pointer
             over whole drags that go out to .8 of the radius
     thrown  twenty throws, ten of them with a role chosen: each leaves at
             the hand's own speed, never turns back, stops with a piece at
             the very middle, one of the role's if there is a role, and the
             page names that piece, says something of it and links to it.
             The pieces at the poles are reached from any side, and which
             side a throw comes from is chance: so each is also turned to
             from twelve sides, and one side from which it stops beside the
             middle takes a throw off the count
     same    the same throws at 60 and at 120 reports a second end alike
     rested  a hand that stops for 150 thousandths of a second and then lets
             go has thrown nothing: the globe settles on the piece nearest
             to where it was left
     reduced for a reader who asked for less motion the drag works, and the
             same throw ends on the same piece with nothing in between
     keys    each arrow goes to a piece on that side, says its name once it is
             there, and Enter opens it
     role    pointing at a role, or reaching it by key, turns the globe to its
             piece with one row lit, passing over a row does not, and leaving
             puts everything back
     finger  at 390, a swipe up that starts on the globe scrolls the page as
             far as one that starts beside it and turns nothing; one that is
             mostly sideways turns it and scrolls nothing; a role pressed under
             the globe is answered on the same screen
     cost    the time of a frame while it turns, at 1440 and two dots a pixel
   and once it has come to rest it asks for nothing. */
const HELD_PAGE = () => {
  const o = window.requestAnimationFrame; window.__turns = []; window.__took = [];
  window.requestAnimationFrame = f => o.call(window, t => { const a = performance.now(); f(t); const d = performance.now() - a; if (window.__timing) __took.push(d); });
  window.__stand = () => {
    const g = document.getElementById('atlasmini'), r = g.getBoundingClientRect(), f = g.__face(), p = document.getElementById('globe-plate'), w = document.querySelector('.descent-globe');
    const a = p && p.querySelector('.gp-open'), say = p && p.querySelector('.gp-say');
    return { yaw: f.yaw, pitch: f.pitch, x: r.left + r.width / 2, y: r.top + r.height * f.y, R: r.width * f.r, scroll: scrollY, name: p && p.querySelector('.gp-name').textContent, open: a && a.getAttribute('href'),
      says: say && getComputedStyle(say).opacity === '1' ? say.textContent.trim().length : 0, value: document.getElementById('globe-hold').getAttribute('aria-valuetext'), turning: w.classList.contains('globe-turning'), lens: document.documentElement.getAttribute('data-lens') };
  };
  /* every time the globe tells the ground behind the page which way it faces */
  window.__watch = () => { const g = document.getElementById('atlasmini'), was = g.__moved; g.__moved = function () { const f = g.__face(); __turns.push([performance.now(), f.yaw, f.pitch]); if (was) was.apply(this, arguments); }; };
};
async function measureHeld(browser, base, name) {
  const J = JSON.parse(fs.readFileSync(path.join(ROOT, name), 'utf8').match(/id="atlasmini-docs">(.*?)<\/script>/s)[1]);
  const roles = JSON.parse(fs.readFileSync(path.join(ROOT, name), 'utf8').match(/id="lens-roles">(.*?)<\/script>/s)[1]);
  const names = Object.keys(roles), long = Math.hypot, docs = J.docs.map(d => ({ u: d.u, c: d.p.map(v => v / long(...d.p)) }));
  const look = s => { const cy = Math.cos(s.yaw), sy = Math.sin(s.yaw), cp = Math.cos(s.pitch), sp = Math.sin(s.pitch); return [[cy, 0, sy], [sy * sp, cp, -cy * sp], [-sy * cp, sp, cy * cp]]; };
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  /* the place on the globe drawn at a point of the window, and back */
  const at = (s, x, y) => { const X = (x - s.x) / s.R, Y = (s.y - y) / s.R, v = [X, Y, Math.sqrt(1 - X * X - Y * Y)], A = look(s); return [0, 1, 2].map(n => v[0] * A[0][n] + v[1] * A[1][n] + v[2] * A[2][n]); };
  const drawn = (s, v) => { const A = look(s); return [s.x + dot(A[0], v) * s.R, s.y - dot(A[1], v) * s.R]; };
  const near = (s, only) => { const z = look(s)[2]; let best = null, most = -2; for (const d of docs) if (!only || only.includes(d.u)) { const q = dot(z, d.c); if (q > most) { most = q; best = d; } } return { u: best.u, off: Math.acos(Math.min(1, most)) }; };
  /* the very middle: within two pixels of it at 1440 */
  const r = {}, errs = [], MIDDLE = 0.008;
  const open = async extra => {
    const ctx = await browser.newContext(Object.assign({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 }, extra));
    const page = await ctx.newPage(); page.on('pageerror', e => errs.push(e.message.slice(0, 160)));
    await page.addInitScript(RAF_COUNTER); await page.addInitScript(HELD_PAGE);
    try { await page.goto(base + '/' + name, { waitUntil: 'networkidle', timeout: 60000 }); } catch (e) { /* measured anyway */ }
    await page.waitForTimeout(1200); await page.evaluate(() => __watch());
    const cdp = await ctx.newCDPSession(page), stand = () => page.evaluate(() => __stand());
    const still = async () => { await page.evaluate(async () => { for (let n = 0, was = ''; n < 6;) { const f = __stand(), now = [f.yaw, f.pitch, f.turning].join(); n = now === was ? n + 1 : 0; was = now; await new Promise(k => setTimeout(k, 40)); } }); return stand(); };
    const mouse = (type, x, y, t) => cdp.send('Input.dispatchMouseEvent', { type, x, y, button: 'left', buttons: type === 'mouseReleased' ? 0 : 1, clickCount: 1, timestamp: t });
    /* a throw: from a place on the globe, a way in radii over so many
       thousandths of a second, gathering speed as a hand does */
    const toss = async (from, way, ms, rate, hold) => {
      const s = await stand(), n = Math.round(ms / 1000 * rate), t0 = Date.now() / 1000, x0 = s.x + from[0] * s.R, y0 = s.y - from[1] * s.R;
      await page.evaluate(() => { __turns.length = 0; });
      await mouse('mousePressed', x0, y0, t0);
      for (let i = 1; i <= n; i++) { const p = Math.pow(i / n, 1.5); await mouse('mouseMoved', x0 + way[0] * p * s.R, y0 - way[1] * p * s.R, t0 + i / rate); }
      if (hold) await page.waitForTimeout(hold);
      const left = await stand();
      await page.evaluate(() => { __turns.push(['let go', performance.now()]); });
      await mouse('mouseReleased', x0 + way[0] * s.R, y0 - way[1] * s.R, t0 + ms / 1000 + (hold || 4) / 1000);
      const to = await still(), all = await page.evaluate(() => __turns.slice());
      return { left, to, path: all.slice(all.findIndex(e => e[0] === 'let go') + 1) };
    };
    return { ctx, page, cdp, stand, still, mouse, toss };
  };
  try {
    let w = await open({});
    const { page } = w;
    /* grip: out and round, each path starting where the globe is level */
    r.grip = 0; r.asked = 0;
    for (const drag of [[[0, 0.1], [0.62, 0], [0.55, 0.45], [-0.3, 0.6], [-0.7, 0.1], [-0.5, -0.5], [0.2, -0.3]], [[-0.4, -0.1], [0.3, 0.3], [0.74, 0.2], [0.2, -0.55], [-0.7, -0.3]]]) {
      let s = await w.still(); const level = -Math.sin(s.pitch), t0 = Date.now() / 1000; let k = 0, px = drag[0][0], py = drag[0][1] + level;
      await w.mouse('mousePressed', s.x + px * s.R, s.y - py * s.R, t0); await page.waitForTimeout(260);
      s = await w.stand(); const v = at(s, s.x + px * s.R, s.y - py * s.R);
      for (const [X, Y] of drag.slice(1)) for (let i = 1; i <= 10; i++) {
        const x = s.x + (px + (X - px) * i / 10) * s.R, y = s.y - (py + (Y - py) * i / 10) * s.R;
        await w.mouse('mouseMoved', x, y, t0 + 0.3 + 0.012 * ++k);
        const p = drawn(await w.stand(), v), off = long(p[0] - x, p[1] - y); r.asked++; if (off > r.grip) r.grip = +off.toFixed(3);
        if (i === 10) { px = X; py = Y; }
      }
      await page.waitForTimeout(200);
      await w.mouse('mouseReleased', s.x + px * s.R, s.y - py * s.R, t0 + 2);
    }
    /* thrown */
    const ways = [[0.7, 0.1], [-0.8, 0.05], [0.5, -0.35], [-0.45, 0.3], [0.25, 0.08], [-0.3, -0.12], [0.9, -0.1], [-0.6, -0.4], [0.15, 0.3], [-0.95, 0]];
    r.thrown = 0; r.back = 0; r.leaves = []; r.ran = []; r.where = [];
    for (let i = 0; i < 20; i++) {
      const role = i < 10 ? null : names[i % names.length], from = [ways[i % 10][0] > 0 ? -0.35 : 0.35, 0.05];
      if (i >= 10) await page.evaluate(v => document.getElementById('lens').__choose(v), role), await w.still();
      const t = await w.toss(from, ways[i % 10], 160, 120), z = t.to, n = near(z, role && roles[role]), want = docs.find(d => d.u === n.u);
      /* the speed the hand had, over its last 90 thousandths: worked out from the path it was sent along */
      const c = Math.cos(t.left.pitch), P = t.path, sp = (a, b) => [(b[1] - a[1]) * c / (b[0] - a[0]) * 1000, (b[2] - a[2]) / (b[0] - a[0]) * 1000];
      const v0 = P.length > 4 ? sp(P[0], P[3]) : [0, 0], fast = long(...v0); let back = 0;
      for (let k = 4; k < P.length; k++) { const v = sp(P[k - 1], P[k]); if ((v[0] * v0[0] + v[1] * v0[1]) / Math.max(1e-6, fast) < -0.02) back++; }
      const ran = long((z.yaw - t.left.yaw) * c, z.pitch - t.left.pitch);
      r.back += back; r.ran.push(+ran.toFixed(2)); r.leaves.push(+fast.toFixed(1)); r.where.push(n.u.replace('.html', ''));
      if (n.off < MIDDLE && P.length > 8 && fast > 0.5 && z.open === want.u && z.says > 8 && z.value === z.name && near(t.left).off > 0.01) r.thrown++;
    }
    await page.evaluate(() => document.getElementById('lens').__choose('all')); await w.still();
    /* the same hand, twice as many reports */
    r.same = 0; const ends = [];
    for (const [k, way] of [[0.7, 0.1], [-0.5, 0.25], [0.35, -0.2], [-0.9, -0.05]].entries()) {
      const got = [];
      for (const rate of [60, 120]) { await page.evaluate(() => document.getElementById('atlasmini').__turnTo('flagged-in-hindsight.html')); await w.still(); const t = await w.toss([way[0] > 0 ? -0.35 : 0.35, 0], way, 200, rate); got.push(near(t.to).u); }
      if (got[0] === got[1]) r.same++; ends.push(got[0]);
    }
    /* a hand that rests has thrown nothing */
    r.rested = 0;
    for (const way of [[0.6, 0.1], [-0.5, -0.2], [0.3, 0.25]]) { await page.evaluate(() => document.getElementById('atlasmini').__turnTo('flagged-in-hindsight.html')); await w.still(); const t = await w.toss([way[0] > 0 ? -0.3 : 0.3, 0], way, 160, 120, 150); if (near(t.to).u === near(t.left).u && near(t.to).off < MIDDLE) r.rested++; }
    /* keys */
    r.keys = 0;
    await page.evaluate(() => { const a = document.querySelector('header a[href]'); a.focus({ preventScroll: true }); });
    /* on the way the roles are passed, and a key that rests on one turns the
       globe to it: so the globe may still be turning back when it is reached,
       and what it says it is set to is read once it stands */
    for (let k = 0; k < 40 && !r.reached; k++) {
      await page.keyboard.press('Tab');
      if (!await page.evaluate(() => document.activeElement.id === 'globe-hold')) continue;
      await page.waitForTimeout(200); await w.still();
      r.reached = await page.evaluate(() => { const a = document.activeElement; return a.id === 'globe-hold' && !a.closest('[aria-hidden="true"]') && a.getAttribute('role') === 'slider' && a.getAttribute('aria-valuetext') === document.querySelector('.gp-name').textContent; });
      break;
    }
    for (const [key, side] of [['ArrowRight', [1, 0]], ['ArrowUp', [0, 1]], ['ArrowLeft', [-1, 0]], ['ArrowDown', [0, -1]]]) {
      const s = await w.still(), A = look(s); await page.keyboard.press(key); const z = await w.still(), n = near(z), d = docs.find(e => e.u === n.u), X = dot(A[0], d.c), Y = dot(A[1], d.c);
      if (n.off < MIDDLE && X * side[0] + Y * side[1] > 0.02 && z.value === z.name && z.open === n.u) r.keys++;
    }
    const last = await w.still(); await Promise.all([page.waitForURL('**/' + last.open, { timeout: 8000 }).then(() => { r.opened = true; }, () => { r.opened = false; }), page.keyboard.press('Enter')]);
    await w.ctx.close();
    /* pointing at a role, and the time a frame takes with two dots a pixel */
    w = await open({}); const p2 = w.page; r.role = {};
    const row = k => p2.evaluate(k => { const b = document.querySelectorAll('#lens .pick')[k].getBoundingClientRect(); return [b.left + b.width / 2, b.top + b.height / 2]; }, k);
    const lit = () => p2.evaluate(() => [...document.querySelectorAll('#lens .pick')].filter(a => getComputedStyle(a).backgroundColor !== 'rgba(0, 0, 0, 0)').map(a => a.getAttribute('data-role')).join());
    const own = await p2.evaluate(() => Object.fromEntries([...document.querySelectorAll('.exhibit[data-role]')].map(e => [e.dataset.role, e.dataset.url])));
    await p2.evaluate(() => document.getElementById('lens').__choose(document.querySelector('#lens .pick').dataset.role)); const home = await w.still();
    const [x1, y1] = await row(1), [x3, y3] = await row(3);
    /* the page takes 120 thousandths of a second on a row for pointing at it. A
       busy machine can hold this hand up for as long, and then it has pointed
       and not passed: so the page's own clock says how long it was on each row,
       and a pass that was no pass is made again */
    await p2.evaluate(() => { let at = 0; window.__longest = 0; document.querySelectorAll('#lens .pick').forEach(a => { a.addEventListener('pointerenter', () => { at = performance.now(); }); a.addEventListener('pointerleave', () => { __longest = Math.max(__longest, performance.now() - at); }); }); });
    r.role.passing = false;
    for (r.role.passes = 1; r.role.passes <= 16; r.role.passes++) {
      const from = await w.still(); await p2.evaluate(() => { __longest = 0; });
      for (let y = y1 - 60; y < y3 + 90; y += 24) { await p2.mouse.move(x1, y); await p2.waitForTimeout(16); } await p2.mouse.move(20, 20); await p2.waitForTimeout(300);
      const passed = await w.stand(), on = await p2.evaluate(() => __longest); r.role.slowest = Math.round(on);
      if (on > 0 && on < 110) { r.role.passing = passed.yaw === from.yaw && passed.pitch === from.pitch; break; }
      await p2.waitForTimeout(1300);
    }
    await p2.mouse.move(x3, y3); await p2.waitForTimeout(1300); const on = await w.still(); r.role.pointed = near(on).u === own[names[3]] && near(on).off < MIDDLE && await lit() === names[3];
    await p2.mouse.move(20, 20); await p2.waitForTimeout(1300); const off = await w.still(); r.role.left = long(off.yaw - home.yaw, off.pitch - home.pitch) < 0.002 && await lit() === names[0];
    await p2.evaluate(() => document.querySelector('#lens .pick').focus()); await p2.keyboard.press('Tab'); await p2.waitForTimeout(1300); const tab = await w.still(); r.role.keyed = near(tab).u === own[names[1]] && await lit() === names[1];
    await p2.evaluate(() => { document.activeElement.blur(); document.getElementById('lens').__choose('all'); }); await p2.waitForTimeout(400); await w.still();
    await p2.evaluate(() => { __timing = true; __took.length = 0; });
    for (let k = 0; k < 3; k++) await w.toss([-0.35, 0.05], [0.8, 0.1], 400, 60);
    r.cost = await p2.evaluate(() => { __timing = false; const t = __took.filter(v => v > 0.3).sort((a, b) => a - b); return { frames: t.length, middle: +t[t.length >> 1].toFixed(2), most: +t[Math.floor(t.length * 0.95)].toFixed(2) }; });
    await p2.waitForTimeout(1500);   // the light the last throw ends in has a second and a half, and a measure of its own
    const q = await quiet(p2, IDLE_MS); r.frames = q.frames; r.canvas = q.canvas; r.animations = q.animations;
    await w.ctx.close();
    /* less motion */
    w = await open({ reducedMotion: 'reduce', deviceScaleFactor: 1 }); r.reduced = 0; r.between = 0;
    for (const [k, way] of [[0.7, 0.1], [-0.5, 0.25], [0.35, -0.2], [-0.9, -0.05]].entries()) {
      await w.page.evaluate(() => document.getElementById('atlasmini').__turnTo('flagged-in-hindsight.html')); const t = await w.toss([way[0] > 0 ? -0.35 : 0.35, 0], way, 200, 120);
      if (near(t.to).u === ends[k] && near(t.to).off < MIDDLE) r.reduced++;
      r.between = Math.max(r.between, new Set(t.path.map(e => e[1] + ' ' + e[2])).size);
    }
    /* the pieces at the poles, from twelve sides: with less motion the globe is there at once */
    const poles = docs.filter(d => long(d.c[0], d.c[2]) < 0.03), sides = docs.filter(d => Math.abs(d.c[1]) < 0.8).map(d => ({ u: d.u, a: Math.atan2(-d.c[0], d.c[2]) }));
    r.poles = { asked: 0, worst: 0 };
    for (const d of poles) for (let k = 0; k < 12; k++) {
      const a = (k - 5.5) * Math.PI / 6, side = sides.reduce((m, e) => Math.cos(e.a - a) > Math.cos(m.a - a) ? e : m);
      const s = await w.page.evaluate(([from, to]) => { const g = document.getElementById('atlasmini'); g.__turnTo(from); g.__turnTo(to); return __stand(); }, [side.u, d.u]), n = near(s);
      r.poles.asked++; r.poles.worst = Math.max(r.poles.worst, +n.off.toFixed(5));
      if (n.u !== d.u || n.off >= MIDDLE || s.open !== d.u) r.thrown--;
    }
    r.framesReduced = (await quiet(w.page)).frames; await w.ctx.close();
    /* a finger */
    w = await open({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, deviceScaleFactor: 1 }); const p3 = w.page; r.finger = {};
    const swipe = async (x, y, dx, dy) => {
      await p3.evaluate(() => scrollTo({ top: 0, behavior: 'instant' })); await p3.waitForTimeout(250); const s = await w.still(), t0 = Date.now() / 1000;
      await w.cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x, y }], timestamp: t0 });
      for (let i = 1; i <= 12; i++) { await w.cdp.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ x: x + dx * i / 12, y: y + dy * i / 12 }], timestamp: t0 + i * 0.016 }); await p3.waitForTimeout(16); }
      /* the finger rests before it leaves, so the page is not flung */
      await p3.waitForTimeout(200); await w.cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [], timestamp: t0 + 0.6 });
      await p3.waitForTimeout(500); const z = await w.still(); return { scroll: z.scroll, turned: long(z.yaw - s.yaw, z.pitch - s.pitch), to: near(z) };
    };
    const g = await w.stand(), foot = await p3.evaluate(() => document.querySelector('.gp-say').getBoundingClientRect().top + 8);
    const up = await swipe(g.x + 40, g.y + 60, 0, -260), beside = await swipe(g.x + 40, foot, 0, -260), lean = await swipe(g.x - 30, g.y + 60, 90, -240), over = await swipe(g.x + 90, g.y, -180, 20);
    r.finger = { up: up.scroll, beside: beside.scroll, upTurned: +up.turned.toFixed(3), leanTurned: +lean.turned.toFixed(3), leanScroll: lean.scroll, over: over.scroll, overTurned: +over.turned.toFixed(2), overOff: +over.to.off.toFixed(4) };
    /* the first screen of a phone, at 390 and at 360: the globe and its name whole */
    r.first = [];
    for (const width of [390, 360]) { await p3.setViewportSize({ width, height: 844 }); await p3.waitForTimeout(500); r.first.push(await p3.evaluate(() => { scrollTo({ top: 0, behavior: 'instant' }); const g = document.getElementById('atlasmini').getBoundingClientRect(), n = document.querySelector('.gp-name').getBoundingClientRect(), a = document.querySelector('.gp-open').getBoundingClientRect(); return [Math.round(g.width), Math.round(n.top), Math.round(a.bottom), innerHeight, document.documentElement.scrollWidth <= innerWidth]; })); }
    /* a role pressed under the globe is answered where the reader is looking */
    await p3.tap('.globe-roles button[data-role="tax"]'); await p3.waitForTimeout(1100); const tax = await w.still();
    r.finger.role = tax.scroll === 0 && tax.lens === 'tax' && near(tax).u === own.tax && await p3.evaluate(() => { const b = document.querySelector('.gp-name').getBoundingClientRect(); return b.top > 0 && b.bottom < innerHeight; });
    await p3.waitForTimeout(1500); r.finger.frames = (await quiet(p3)).frames;
    await w.ctx.close();
  } catch (e) { r.err = String(e.message).split('\n')[0].slice(0, 200); }
  r.errors = errs.length; if (errs.length) r.what = errs[0];
  return r;
}

/* lamp: the light that wells up from the piece the globe comes to rest on. What
   is read is the globe's own canvas: every time it is wiped, and which way the
   globe faces then. A drawing repeated while the globe stands still is the
   light, whatever the script says of itself; the longest such stretch is how
   long it lasted. The pictures are the canvas's own, with nothing behind them. */
const LAMP_PAGE = () => {
  window.__paints = [];
  const clear = CanvasRenderingContext2D.prototype.clearRect;
  CanvasRenderingContext2D.prototype.clearRect = function () {
    const g = this.canvas && this.canvas.parentNode;
    if (g && g.id === 'atlasmini' && g.__face) { const f = g.__face(); __paints.push([performance.now(), f.yaw + ' ' + f.pitch]); }
    return clear.apply(this, arguments);
  };
  window.__stood = from => { let most = 0, run = 0; for (let i = 1; i < __paints.length; i++) { const a = __paints[i - 1], b = __paints[i]; run = a[0] >= from && a[1] === b[1] && b[0] - a[0] <= 250 ? run + b[0] - a[0] : 0; most = Math.max(most, run); } return Math.round(most); };
  window.__globe = () => document.querySelector('#atlasmini canvas').toDataURL();
  window.__settled = async () => { const t0 = performance.now(); while (performance.now() - t0 < 7000) { await new Promise(k => setTimeout(k, 50)); const n = __paints.length; if (performance.now() - Math.max(t0, n ? __paints[n - 1][0] : 0) > 700) return; } };
  /* the globe so many thousandths of a second after it next comes to rest */
  window.__landed = ms => new Promise(ok => {
    const w = document.querySelector('.descent-globe'), done = () => { eye.disconnect(); ok(__globe()); }; let on = false;
    const eye = new MutationObserver(() => { if (w.classList.contains('globe-turning')) on = true; else if (on) { on = false; setTimeout(done, ms); } });
    eye.observe(w, { attributes: true, attributeFilter: ['class'] }); setTimeout(done, 6000);
  });
};
/* how many dots of two pictures are further apart than so many levels, both laid on one grey */
const LAMP_DIFF = async ([a, b, by]) => {
  const px = async u => { const i = new Image(); i.src = u; await i.decode(); const c = document.createElement('canvas'); c.width = i.width; c.height = i.height; const x = c.getContext('2d'); x.fillStyle = '#808080'; x.fillRect(0, 0, c.width, c.height); x.drawImage(i, 0, 0); return x.getImageData(0, 0, c.width, c.height).data; };
  const p = await px(a), q = await px(b); if (p.length !== q.length) return 1e9;
  let n = 0; for (let i = 0; i < p.length; i += 4) if (Math.max(Math.abs(p[i] - q[i]), Math.abs(p[i + 1] - q[i + 1]), Math.abs(p[i + 2] - q[i + 2])) > by) n++;
  return n;
};
async function measureLamp(browser, base, name) {
  const r = { acts: 0, lit: 0, longest: 0, load: 0, scroll: 0, reduced: 0, shown: [], same: [], over: [], frames: 0, canvas: 0 }, errs = [];
  const open = async (theme, extra) => {
    const ctx = await browser.newContext(Object.assign({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 }, extra)), page = await ctx.newPage();
    page.on('pageerror', e => errs.push(e.message.slice(0, 160)));
    await page.addInitScript(RAF_COUNTER); await page.addInitScript(LAMP_PAGE);
    await page.addInitScript(t => { try { localStorage.setItem('theme', t); } catch (e) {} }, theme);
    try { await page.goto(base + '/' + name, { waitUntil: 'networkidle', timeout: 60000 }); } catch (e) { /* measured anyway */ }
    await page.waitForTimeout(2500);
    return { ctx, page, since: () => page.evaluate(() => performance.now()), stood: t => page.evaluate(t => __stood(t), t), rest: () => page.evaluate(() => __settled()), globe: () => page.evaluate(() => __globe()) };
  };
  const rests = async page => { const q = await quiet(page); r.frames += q.frames; r.canvas += q.canvas; };
  try {
    const blank = await (await browser.newContext()).newPage(), apart = (a, b, by) => blank.evaluate(LAMP_DIFF, [a, b, by]);
    for (const theme of ['light', 'dark']) {
      const w = await open(theme), { page } = w;
      r.load = Math.max(r.load, await w.stood(0));
      const act = async f => { const t = await w.since(); await f(); await w.rest(); const s = await w.stood(t); r.acts++; r.longest = Math.max(r.longest, s); if (s > 400 && s <= 1500) r.lit++; };
      /* the button: a quarter of a second after the globe has come to rest, and once all is still */
      let mid; await act(async () => { const m = page.evaluate(() => __landed(250)); await page.click('.gp-next'); mid = await m; });
      const end = await w.globe(); r.shown.push(await apart(mid, end, 6)); await rests(page);
      /* again, and once more while that light is there */
      const m2 = page.evaluate(() => __landed(300)); await page.click('.gp-next'); await m2; await page.click('.gp-next'); await w.rest(); const again = await w.globe();
      if (theme === 'light') {
        await act(async () => { await page.focus('#globe-hold'); await page.keyboard.press('ArrowRight'); });
        await act(() => page.evaluate(() => document.getElementById('lens').__choose(document.querySelector('.exhibit[data-role]').dataset.role)));
        const b = await page.evaluate(() => { const b = document.querySelector('#atlasmini canvas').getBoundingClientRect(); return [b.left + b.width / 2, b.top + b.height / 2]; });
        await act(async () => { await page.mouse.move(b[0] - 60, b[1]); await page.mouse.down(); await page.mouse.move(b[0] + 120, b[1] + 8, { steps: 8 }); await page.mouse.up(); });
        await rests(page);
        /* the scroll alone, to the first scene and back, with the pointer off the globe */
        await page.evaluate(() => { document.activeElement.blur(); document.getElementById('lens').__choose('all'); }); await page.mouse.move(4, 450); await w.rest();
        const far = await page.evaluate(() => document.querySelector('.exhibit[data-role]').getBoundingClientRect().top - innerHeight * 0.4), t = await w.since();
        for (const way of [far, -far - 200]) { for (let i = 0; i < 4; i++) { await page.mouse.wheel(0, way / 4); await page.waitForTimeout(30); } await page.waitForTimeout(900); await w.rest(); }
        r.scroll = await w.stood(t);
      }
      await w.ctx.close();
      /* the same presses for a reader who asked for less motion */
      const s = await open(theme, { reducedMotion: 'reduce' });
      await s.page.click('.gp-next'); await s.rest(); r.same.push(await apart(end, await s.globe(), 24));
      await s.page.click('.gp-next'); await s.page.waitForTimeout(300); await s.page.click('.gp-next'); await s.rest(); r.over.push(await apart(again, await s.globe(), 24));
      r.reduced = Math.max(r.reduced, await s.stood(0)); await s.ctx.close();
    }
    await blank.context().close();
  } catch (e) { r.err = String(e.message).split('\n')[0].slice(0, 200); }
  r.errors = errs.length; if (errs.length) r.what = errs[0];
  return r;
}

/* Elements a page cuts off at the window's sideways edge: partly in the
   window and partly past it, clipped there by an ancestor as wide as the
   window (the page's own overflow clip), not by a box the reader can
   scroll and not by a smaller box inside the page. Hidden and decorative
   (aria-hidden) elements and fixed ones are left out, and so is anything
   wholly outside the window, such as a skip link waiting off-screen. */
const CUT_AT_EDGE = () => {
  const W = document.documentElement.clientWidth, what = [], roots = [];
  const wide = e => { const r = e.getBoundingClientRect(); return r.left <= 1 && r.right >= W - 1; };
  for (const el of document.querySelectorAll('body *')) {
    const r = el.getBoundingClientRect();
    if (r.width < 1 || r.height < 1) continue;
    const past = (r.right > W + 1 && r.left < W - 1) || (r.left < -1 && r.right > 1);
    if (!past) continue;
    const cs = getComputedStyle(el);
    if (cs.visibility === 'hidden' || cs.position === 'fixed' || el.closest('[aria-hidden="true"], [hidden], dialog:not([open]), svg *')) continue;
    for (let e = el.parentElement; e && e !== document.documentElement; e = e.parentElement) {
      const s = getComputedStyle(e);
      if (s.overflowX === 'visible' && s.clipPath === 'none' && s.contain.indexOf('paint') < 0) continue;
      if (s.overflowX !== 'auto' && s.overflowX !== 'scroll' && wide(e)) {
        // count the outermost element cut, not each of its descendants
        if (!roots.some(x => x.contains(el))) {
          roots.push(el);
          if (what.length < 4) what.push(el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + (el.classList.length ? '.' + [...el.classList].join('.') : '') + ' ' + Math.round(r.left) + ' to ' + Math.round(r.right) + 'px');
        }
      }
      break;
    }
  }
  return { n: roots.length, what };
};

/* state: a control on a piece answers at once. A link is pointed at and, on the
   desk and the exception, a scenario is run, with motion and with reduced
   motion. A quarter of a second after the hand each control must look as it
   will look a second later, and different from before it; with reduced motion
   it must look so two frames after. The rule beside a re-run figure must take
   the accent and give it back, and never light for a reader who asked for no
   motion. Then nothing may be running. */
const STATE_PAGES = {
  'disappearing-exception.html': { point: 'main p a[href$=".csv"]', press: 'button[data-how="units"]', mark: '#r-units-0 .recalc' },
  'dollarama-desk.html': { point: 'main p.desk-src a', press: '#desk-tg', key: 'ArrowRight', mark: '.desk-out.recalc' }
};
async function measureState(browser, base, name, errs) {
  const what = STATE_PAGES[name];
  const out = { controls: 0, inTime: 0, instant: 0, same: 0, marks: 0, lit: 0, letGo: 0, litReduced: 0, frames: 0, canvas: 0, animations: 0 };
  const look = s => { const e = document.querySelector(s); if (!e) return 'gone'; const c = getComputedStyle(e);
    return [c.color, c.backgroundColor, c.borderTopColor, c.textDecorationThickness].join('|'); };
  const ends = {};
  for (const reduced of [false, true]) {
    const ctx = await browser.newContext(Object.assign({ viewport: { width: 1440, height: 900 } }, reduced ? { reducedMotion: 'reduce' } : {}));
    const page = errs.on(await ctx.newPage());
    await page.addInitScript(RAF_COUNTER);
    try { await page.goto(base + '/' + name, { waitUntil: 'networkidle', timeout: 60000 }); } catch (e) { errs.note('load: ' + e.message); }
    await page.waitForTimeout(500);
    const frames2 = () => page.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))));
    for (const act of ['point', 'press']) {
      if (act === 'press' && what.key) continue;          // a slider changes a figure, not its own look
      const sel = what[act];
      await page.evaluate(s => { const e = document.querySelector(s); if (e) e.scrollIntoView({ behavior: 'instant', block: 'center' }); }, sel).catch(() => {});
      await page.mouse.move(2, 450);
      await page.waitForTimeout(400);
      const before = await page.evaluate(look, sel);
      if (act === 'point') await page.hover(sel, { timeout: 4000 }).catch(() => {});
      else await page.click(sel, { timeout: 4000 }).catch(() => {});
      if (reduced) await frames2(); else await page.waitForTimeout(250);
      const soon = await page.evaluate(look, sel);
      await page.waitForTimeout(1100);
      const end = await page.evaluate(look, sel);
      out.controls += reduced ? 0 : 1;
      const answered = soon === end && end !== before;
      if (!reduced) { ends[act] = end; if (answered) out.inTime++; }
      else { if (answered) out.instant++; if (ends[act] === end) out.same++; }
    }
    // the rule beside the figure the press has just worked
    const rest = () => page.evaluate(s => { const e = document.querySelector(s); return e ? getComputedStyle(e, '::before').backgroundColor : 'gone'; }, what.mark);
    await page.evaluate(s => { const e = document.querySelector(s); if (e) e.scrollIntoView({ behavior: 'instant', block: 'center' }); }, what.press).catch(() => {});
    if (what.key) await page.focus(what.press).catch(() => {});
    await page.mouse.move(2, 450);
    await page.waitForTimeout(1200);
    let quietColour;
    if (what.key) { quietColour = await rest(); await page.keyboard.press(what.key); }
    else {
      // back to the first answer and forward again, so the press is a fresh one
      await page.click('button[data-how="plain"]').catch(() => {});
      await page.waitForTimeout(1200);
      quietColour = await rest();
      await page.click(what.press).catch(() => {});
    }
    await page.waitForTimeout(60);
    const lit = await rest();
    await page.waitForTimeout(1500);
    const after = await rest();
    if (!reduced) { out.marks++; if (lit !== quietColour && lit !== 'gone') out.lit++; if (after === quietColour) out.letGo++; }
    else if (lit !== quietColour) out.litReduced++;
    const q = await quiet(page, 1000);
    out.frames += q.frames; out.canvas += q.canvas; out.animations += q.animations;
    await ctx.close();
  }
  return out;
}

/* papers: a drawing on Home stands in its own paper too, as the same drawing.
   Each is worked on Home by its own keys and its link is pressed, at desktop
   and phone widths. In the paper it must say what it said there; be drawn in
   the paper's first picture; set out from where it stood on Home, two of its
   points within two pixels; and not be pushed by anything that comes after
   it. Then each paper is worked by itself: the words over the wood are read
   with the cut-off at rest and at its lowest (where the numbers that stand on
   the lit trees have a halo of their own, which this measure cannot see, and
   are left out); every place of the desk's ring
   is held to the record, and the ring and the sliders to one another; the
   nought keeps what it hides until the reader has marked the file, and opens
   then; the price steps' total is the paper's own. With reduced motion the
   same states come at once. */
const PAPERS = {
  'flagged-in-hindsight.html': { sec: 'audit', pic: '.wood', grip: '.wd-grip', keys: ['ArrowDown', 'ArrowDown', 'PageDown'], press: '.wd-hold button[value="SGI"]',
    said: '.wd-say:not(.wd-twin) b,.wd-say:not(.wd-twin) span,.wd-hold button[aria-pressed="true"],.wd-t.on b,.ex-fig b' },
  'dollarama-desk.html': { sec: 'fpa', pic: '.rl-stage', grip: '.rl-grip', keys: ['ArrowLeft', 'ArrowLeft', 'ArrowLeft'], said: '.rl-flag:nth-child(3) i,.rl-flag:nth-child(3) b,.rl-big b' },
  'disappearing-exception.html': { sec: 'data', pic: '.ps', grip: '.pw-o[aria-checked="true"]', keys: ['ArrowLeft', 'ArrowLeft'], press: '.iv-p:nth-child(9)', said: '.pw-o[aria-checked="true"],.iv-p[aria-pressed="true"],.iv-read,.ex-fig,.ps-ca b,.ps-sa b' },
  'would-you-sign.html': { sec: 'tax' }
};
const PAPER_SAID = ([root, sel]) => [...document.querySelectorAll(root)].slice(0, 1).flatMap(o => [...o.querySelectorAll(sel)]).map(e => e.textContent.replace(/\s+/g, ' ').trim()).join(' | ');
/* what the reader's first picture of a paper holds, asked as it is shown */
const PAPER_FIRST = `addEventListener('pagereveal',e=>{const w=window.__first={via:!!e.viewTransition};if(!e.viewTransition)return;e.viewTransition.ready.then(()=>{const o=document.querySelector('.op'),d=o&&o.querySelector('.wood,.rl-stage,.ps'),
c=d&&(d.matches('.ps')?d.querySelector('svg path[d]'):d.querySelector('canvas'));w.up=!!c&&(!d.matches('.wood')||o.classList.contains('wooded'))&&(!d.matches('.rl-stage')||(()=>{const g=c.getContext('2d').getImageData(0,0,c.width,c.height).data;for(let i=3;i<g.length;i+=40)if(g[i])return true;return false;})());
w.from=document.documentElement.style.getPropertyValue('--from');w.is=o&&o.marks&&o.marks();const b=d&&d.getBoundingClientRect();w.box=b&&[b.left,b.top];w.y=scrollY;}).catch(()=>{});});`;
async function measurePapers(browser, base, name, errs) {
  const P = PAPERS[name], out = {}, home = '#' + P.sec, words = page => page.evaluate(PAPER_SAID, ['.op', P.said]);
  const calm = async page => { await page.waitForTimeout(1300); await page.waitForFunction(() => !document.getAnimations().length, null, { timeout: 5000 }).catch(() => {}); };
  const rest = async (page, sh) => { await calm(page); const q = await quiet(page, 700); sh.frames += q.frames; sh.canvas += q.canvas; sh.animations += q.animations; };
  for (const [key, shape, extra] of [['wide', ROLE_SHAPES[0], {}], ['phone', ROLE_SHAPES[1], {}], ['reduced', ROLE_SHAPES[0], { reducedMotion: 'reduce' }]]) {
    const { ctx, page } = await newShape(browser, shape, errs, extra), sh = out[key] = { frames: 0, canvas: 0, animations: 0 };
    await page.addInitScript(PAPER_FIRST);
    if (P.pic) {
      try { await page.goto(base + '/index.html', { waitUntil: 'networkidle', timeout: 60000 }); } catch (e) { /* measured anyway */ }
      await aimAt(page, home + ' ' + P.pic); await page.waitForTimeout(1200);
      await page.focus(home + ' ' + P.grip).catch(() => {}); for (const k of P.keys) { await page.keyboard.press(k); await page.waitForTimeout(60); }
      if (P.press) await page.evaluate(s => document.querySelector(s).click(), home + ' ' + P.press).catch(() => {});
      await page.waitForTimeout(700);
      const link = `${home} .links a[href^="${name}"]`; await page.locator(link).scrollIntoViewIfNeeded().catch(() => {}); await page.waitForTimeout(400);
      sh.left = await page.evaluate(PAPER_SAID, [home, P.said]);
      await page.click(link, { timeout: 5000 }).catch(e => errs.note('press: ' + e.message)); await page.waitForURL('**/' + name + '*', { timeout: 8000 }).catch(() => {}); await page.waitForLoadState('load'); await calm(page);
      sh.came = await words(page); sh.same = !!sh.left && sh.left === sh.came;
      Object.assign(sh, await page.evaluate(pic => {
        const w = window.__first || {}, n = JSON.parse(sessionStorage.getItem('from') || '{}'), was = n.set && n.set.marks, d = document.querySelector('.op ' + pic), b = d.getBoundingClientRect(), m = (w.from || '').match(/-?[\d.]+(?:e-?\d+)?/g);
        let off = null; if (m && was && w.is && w.box) { const at = (x, y) => [m[0] * (x - w.box[0]) + +m[4] + w.box[0], m[3] * (y - w.box[1]) + +m[5] + w.box[1]], p = at(w.is[0], w.is[1]), q = at(w.is[2], w.is[3]); off = Math.max(...[p[0] - was[0], p[1] - was[1], q[0] - was[2], q[1] - was[3]].map(Math.abs)); }
        return { via: !!w.via, up: !!w.up, off: off === null ? null : +off.toFixed(2), pushed: w.box ? +Math.abs(b.top + scrollY - w.box[1] - w.y).toFixed(1) : null };
      }, P.pic));
      await rest(page, sh);
    }
    const c2 = page;
    await c2.evaluate(() => { try { sessionStorage.clear(); localStorage.removeItem('sign-case.mark'); } catch (e) {} });
    if (P.sec !== 'tax') await c2.goto(base + '/' + name, { waitUntil: 'networkidle', timeout: 60000 }).catch(() => {});
    if (P.sec === 'audit' && key !== 'reduced') {
      sh.words = 99; sh.lines = 0;
      for (const theme of ['dark', 'light']) {
        await c2.evaluate(t => window.__theme(t), theme); await c2.waitForTimeout(900);
        for (const k of ['rest', 'Home']) {
          if (k === 'rest') await c2.evaluate(() => { const o = document.querySelector('.op'); o.take({ line: +o.querySelector('.wd-cut:not(.loose) b').textContent.replace('\u2212', '-') }); });
          else { await c2.focus('.op .wd-grip'); await c2.keyboard.press(k); await c2.evaluate(() => document.activeElement.blur()); }
          await c2.waitForTimeout(200);
          const c = await textOver(browser, c2, shape, name + '.' + key + '.' + theme + '.' + k, '.op .wood', k === 'Home' ? '.wd-t b' : null); sh.lines += c.lines; if (c.worst < sh.words) { sh.words = c.worst; sh.worst = c.worstText; }
        }
      }
    }
    if (P.sec === 'fpa') {
      Object.assign(sh, await c2.evaluate(() => {
        const m = JSON.parse(document.getElementById('desk-model').textContent), G = m.grid, tg = document.getElementById('desk-tg'), sl = document.getElementById('desk-sh'), S = G.share.concat(m.path.share).sort((a, b) => a - b);
        const money = c => '$' + Math.floor(c / 100) + '.' + String(c % 100).padStart(2, '0'); let stops = 0, right = 0;
        for (let k = 0; k <= +tg.max; k++) for (let j = 0; j <= +sl.max; j++) {
          tg.value = k; sl.value = j; tg.dispatchEvent(new Event('input')); const at = G.share.indexOf(S[j]), want = money(at < 0 ? m.path.values[k] : G.rows[k][at]), f = document.querySelector('.op .rl-flag:nth-child(3)'); stops++;
          if (document.getElementById('desk-v').textContent === want && f.lastChild.textContent === want && f.firstChild.textContent === (G.tg[k] / 10).toFixed(1) + '% growth' && document.querySelector('.op .rl-grip').getAttribute('aria-valuetext').includes(S[j] + '% growth share, ' + want)) right++;
        }
        tg.value = 5; sl.value = S.indexOf(m.path.share); tg.dispatchEvent(new Event('input')); return { stops, right, asked: G.tg.length * S.length };
      }));
      // the ring taken across the surface: the sliders go with it, and it stands under the hand
      await aimAt(c2, '.op .rl-stage'); await c2.waitForTimeout(300);
      const ring = () => c2.evaluate(() => { const b = document.querySelector('.op .rl-grip').getBoundingClientRect(); return [b.left + b.width / 2, b.top + b.height / 2]; }), said = () => c2.evaluate(() => ['desk-tg-at', 'desk-sh-at'].map(i => document.getElementById(i).textContent).join());
      const p = await ring(), w0 = await said(), d = shape.key === 'wide' ? [110, 22] : [46, 12]; await c2.mouse.move(p[0], p[1]); await c2.mouse.down(); await c2.mouse.move(p[0] + d[0], p[1] + d[1], { steps: 5 }); await c2.mouse.up();
      const q = await ring(), w1 = await said(); sh.drawn = [w0, w1].join(' to '); sh.both = w0.split(',').every((x, i) => x !== w1.split(',')[i]); sh.under = +Math.hypot(q[0] - p[0] - d[0], q[1] - p[1] - d[1]).toFixed(1);
    }
    if (P.sec === 'data') sh.total = await c2.evaluate(() => { const f = document.querySelector('.op .ex-fig b').textContent, a = document.querySelector('#r-units-0'); return !!a && a.textContent.includes(f) && document.querySelector('.op .pw-o[aria-checked="true"] b').textContent === f; });
    if (P.sec === 'tax') {
      await c2.goto(base + '/' + name, { waitUntil: 'networkidle', timeout: 60000 }).catch(() => {}); await c2.evaluate(() => { localStorage.removeItem('sign-case.mark'); }); await c2.reload({ waitUntil: 'networkidle' }).catch(() => {});
      const open = () => c2.evaluate(() => { const s = document.querySelector('#nought .scene'); return s ? +getComputedStyle(s).getPropertyValue('--o') : null; });
      sh.sealed = await open() === null && await c2.evaluate(() => !/keyed twice|never keyed|not keyed/.test(document.body.innerText));
      await c2.click('button[data-mark="withhold"]').catch(() => {}); await c2.waitForTimeout(250); sh.whole = await open(); await c2.waitForTimeout(1500); sh.open = await open();
      sh.halves = await c2.evaluate(() => [...document.querySelectorAll('#nought .z-a b,#nought .z-b b')].filter(e => e.checkVisibility({ opacityProperty: true })).map(e => e.textContent).join(' ')); await rest(c2, sh);
      await c2.reload({ waitUntil: 'networkidle' }).catch(() => {}); await c2.waitForTimeout(200); sh.again = await open();
    }
    await rest(c2, sh);
    sh.sideways = await c2.evaluate(() => document.documentElement.scrollWidth - innerWidth);
    await ctx.close();
  }
  return out;
}

async function measurePage(browser, base, name, shell, want) {
  if (name === EDITOR) return measureEditor(browser, base);
  if (name === ISLES) return measureIsles(browser, base);
  // want: the measures a falsification reads; the rest are skipped for it
  const need = k => !want || want.includes(k);
  const rec = {};
  const errs = errorWatch();
  // requests, idle frames and canvas calls, and console errors at a desktop size
  if (need('ext') || need('idle') || need('errors') || need('chrome') || need('print')) {
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
    const page = errs.on(await ctx.newPage());
    let requests = 0, external = 0;
    page.on('request', r => { requests++; const u = r.url(); if (!u.startsWith(base) && !u.startsWith('data:') && !u.startsWith('blob:')) external++; });
    await page.addInitScript(RAF_COUNTER);
    try { await page.goto(base + '/' + name, { waitUntil: 'networkidle', timeout: 60000 }); } catch (e) { errs.note('load: ' + e.message); }
    await page.waitForTimeout(700); await drawn(page);
    const q = await quiet(page, IDLE_MS);
    rec.ext = { requests, external };
    rec.idle = { frames: q.frames, canvas: q.canvas, animations: q.animations };
    // does the word count leave the chrome out: the count by the measurement's
    // own rule, against the count with every element the build injects removed
    // as well, named by the ids and classes the build's own blocks carry and
    // nothing a piece could carry itself (the Potter Ledger has a pl-key of
    // its own, so a plate's parts are named inside its head); the two must agree, or chrome is
    // being counted
    rec.chrome = await page.evaluate(() => {
      const count = extra => {
        const clone = document.body.cloneNode(true);
        clone.querySelectorAll('script,style,noscript,#__rb,#__rb-pill,#__rb-hire,#__rb-from,#__long-idx,.docfrom,.flow,.strip-key,.pl-head,header.top,footer.site,.docbar,.toc,nav.main,.cmdk' + (extra ? ',' + extra : ''))
             .forEach(n => n.remove());
        const txt = (clone.textContent || '').replace(/\s+/g, ' ').trim();
        return txt.split(' ').filter(w => /[A-Za-z0-9]/.test(w)).length;
      };
      return { a: count(''), b: count('.pl-head .pl-art,.pl-head .pl-key,[id^="__rb"],[id^="__long"],[id^="__meta"],#defs,.docfrom,footer.site,dialog.cmdk,dialog.keys,dialog.prov') };
    }).catch(() => null);
    if (name === 'index.html' && need('idle')) {
      // each role link pressed in turn: the page scrolls to the scene, the
      // sphere turns to its document once and shrinks to the locator, and
      // in the second after all of that has settled nothing may be
      // requested or drawn
      const roles = await page.$$eval('#lens a.pick[data-role]', xs => xs.map(x => x.getAttribute('data-role'))).catch(() => []);
      rec.idle.lenses = {}; rec.idle.lensesCanvas = {}; rec.idle.lensesAnimations = {};
      for (const v of roles) {
        await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' })).catch(() => {});
        await page.waitForTimeout(700);
        await page.click('#lens a.pick[data-role="' + v + '"]').catch(() => {});
        await scrollSettled(page); await page.waitForTimeout(800);
        const s = await quiet(page, IDLE_MS);
        rec.idle.lenses[v] = s.frames; rec.idle.lensesCanvas[v] = s.canvas; rec.idle.lensesAnimations[v] = s.animations;
      }
    }
    if (shell && need('print')) {
      // print media: nothing pinned, nothing hidden, figures unbroken
      await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' })).catch(() => {});
      await page.emulateMedia({ media: 'print' });
      await page.waitForTimeout(300);
      rec.print = await page.evaluate(() => {
        const vis = el => { const cs = getComputedStyle(el); const r = el.getBoundingClientRect(); return cs.display !== 'none' && cs.visibility !== 'hidden' && r.width > 0 && r.height > 0; };
        let stickyLeft = 0, hidden = 0, figures = 0, figuresBreakable = 0;
        document.querySelectorAll('body *').forEach(el => {
          if (el.closest('dialog, noscript, script, style, svg')) return;
          const cs = getComputedStyle(el);
          if ((cs.position === 'sticky' || cs.position === 'fixed') && vis(el)) stickyLeft++;
          if ((cs.opacity === '0' || cs.visibility === 'hidden') && cs.display !== 'none' && (el.textContent || '').trim().length > 20 && !el.closest('[hidden], [aria-hidden="true"], .cmdk, .keys')) hidden++;
        });
        document.querySelectorAll('figure, .spec, .plot').forEach(el => {
          if (!vis(el)) return;
          figures++;
          const cs = getComputedStyle(el);
          if (cs.breakInside !== 'avoid' && cs.pageBreakInside !== 'avoid') figuresBreakable++;
        });
        return { stickyLeft, hidden, figures, figuresBreakable };
      }).catch(() => null);
      await page.emulateMedia({ media: 'screen' });
    }
    await ctx.close();
  }
  // does it fit a 320px viewport: at load, and again once the page has been
  // scrolled to its foot and back, so a drawing laid out late is counted
  if (need('fit') || need('errors')) {
    const ctx = await browser.newContext({ viewport: { width: 320, height: 844 }, isMobile: true, deviceScaleFactor: 1 });
    const page = errs.on(await ctx.newPage());
    try { await page.goto(base + '/' + name, { waitUntil: 'networkidle', timeout: 60000 }); } catch (e) { /* measured anyway */ }
    await page.waitForTimeout(500);
    const sw0 = await page.evaluate(() => document.documentElement.scrollWidth).catch(() => 0);
    await page.evaluate(() => window.scrollTo({ top: document.documentElement.scrollHeight, behavior: 'instant' })).catch(() => {});
    await page.waitForTimeout(400);
    const sw1 = await page.evaluate(() => document.documentElement.scrollWidth).catch(() => 0);
    await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' })).catch(() => {});
    await page.waitForTimeout(200);
    const sw = Math.max(sw0, sw1);
    // a page that clips its own sideways overflow does not scroll, and cuts
    // off what does not fit instead: content that runs past the window's
    // edge where the page itself clips it is counted as not fitting
    const cut = await page.evaluate(CUT_AT_EDGE).catch(() => ({ n: 99, what: ['the measurement failed'] }));
    rec.fit = { scrollWidth: sw, cut: cut.n, overflow: sw > 320 || cut.n > 0 };
    if (cut.n) rec.fit.cutWhat = cut.what;
    await ctx.close();
  }
  if (need('undersky') && /<body[^>]* data-undersky=/.test(fs.readFileSync(path.join(ROOT, name), 'utf8'))) rec.undersky = await measureUndersky(browser, base, name, errs);
  if (STATE_PAGES[name] && need('state')) rec.state = await measureState(browser, base, name, errs);
  if (PAPERS[name] && need('papers')) rec.papers = await measurePapers(browser, base, name, errs);
  if (name === 'index.html') {
    if (need('descent')) rec.descent = await measureRoleStops(browser, base, name, errs);
    if (need('lens')) rec.lens = await measureLens(browser, base, name, errs);
    if (need('scenes') || need('contrast')) Object.assign(rec, await measureScenes(browser, base, name, errs));
    if (need('jump')) rec.jump = await measureJump(browser, base, name, errs);
    if (need('hands')) rec.hands = await measureHands(browser, base, name, errs);
    if (need('held')) rec.held = await measureHeld(browser, base, name);
    if (need('lamp')) rec.lamp = await measureLamp(browser, base, name);
    if (need('gate')) rec.gate = await measureGate(browser, base, name);
    if (need('worked')) rec.worked = await measureWorked(browser, base, name, errs);
  }
  if (INKED_PAGES.includes(name) && need('inked')) rec.inked = await measureInked(browser, base, name, errs);
  if (WOVEN_PAGES.includes(name) && need('woven')) rec.woven = await measureWoven(browser, base, name, errs);
  if ((name === 'index.html' || name === 'research.html') && need('figband')) {
    // the figures: at three desktop viewports, every figure on the home
    // page's scenes and on the research shelf shows whole, no wider in
    // content than in box (a pixel of rounding allowed), so nothing has to
    // be scrolled to be read
    rec.figband = { viewports: [] };
    for (const vp of [{ width: 1280, height: 800 }, { width: 1440, height: 900 }, { width: 1920, height: 1080 }]) {
      const ctx = await browser.newContext({ viewport: vp });
      const page = errs.on(await ctx.newPage());
      try { await page.goto(base + '/' + name, { waitUntil: 'networkidle', timeout: 60000 }); } catch (e) { /* measured anyway */ }
      await page.waitForTimeout(300);
      // a frame that scrolls must not need to; a frame that lets its content
      // overflow must have it land inside whatever clips it, and the window
      const got = await page.evaluate(() => [...document.querySelectorAll('.exhibit .scene .fig, .stmt-list .spec .frame, .stmt-list .specimen .fig')]
        .map(f => {
          const cs = getComputedStyle(f), r = f.getBoundingClientRect();
          if (cs.overflowX !== 'visible') return { over: Math.max(0, f.scrollWidth - f.clientWidth - 1) };
          let right = document.documentElement.clientWidth;
          for (let e = f.parentElement; e && e !== document.documentElement; e = e.parentElement) {
            const es = getComputedStyle(e);
            if (es.overflowX !== 'visible' || es.clipPath !== 'none') right = Math.min(right, e.getBoundingClientRect().right);
          }
          return { over: Math.max(0, Math.round(r.left + f.scrollWidth - right - 1)) };
        })).catch(() => []);
      const over = got.filter(f => f.over > 0);
      rec.figband.viewports.push({ width: vp.width, height: vp.height, frames: got.length, whole: got.length - over.length,
                                   widest: over.reduce((m, f) => Math.max(m, f.over), 0) });
      await ctx.close();
    }
  }
  if (shell) {
    // keyboard: real Tab presses, a ring on every stop
    if (need('keyboard')) {
      const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
      const page = errs.on(await ctx.newPage());
      try { await page.goto(base + '/' + name, { waitUntil: 'networkidle', timeout: 60000 }); } catch (e) { /* measured anyway */ }
      // how each element is drawn at rest, in the ways a focus mark can
      // change it. An outline that is there without focus marks nothing.
      await page.evaluate(() => {
        const clear = c => c === 'transparent' || /,\s*0\)$/.test(c);
        window.__look = el => {
          const cs = getComputedStyle(el), hit = el.querySelector('.cf-hit'), fill = hit ? getComputedStyle(hit).fill : 'none';
          return [
            parseFloat(cs.outlineWidth) > 0 && cs.outlineStyle !== 'none' && !clear(cs.outlineColor) ? [cs.outlineStyle, cs.outlineWidth, cs.outlineColor, cs.outlineOffset].join(' ') : '',
            cs.boxShadow !== 'none' ? cs.boxShadow : '',
            parseFloat(cs.borderBottomWidth) >= 2 && !clear(cs.borderBottomColor) ? [cs.borderBottomStyle, cs.borderBottomWidth, cs.borderBottomColor].join(' ') : '',
            fill !== 'none' && !clear(fill) ? fill : ''];
        };
        window.__rest = new WeakMap();
        for (const el of document.querySelectorAll('body *')) window.__rest.set(el, window.__look(el));
      }).catch(() => {});
      const seen = [], bare = []; let noRing = 0;
      const readStop = () => page.evaluate(() => {
          const el = document.activeElement; if (!el || el === document.body) return null;
          const cs = getComputedStyle(el); const r = el.getBoundingClientRect();
          const rest = window.__rest && window.__rest.get(el), now = window.__look ? window.__look(el) : [];
          const ring = !!rest && now.some((v, i) => v !== '' && v !== rest[i]);
          const name = (el.id ? '#' + el.id : el.tagName.toLowerCase() + '.' + String(el.getAttribute('class') || '').split(' ')[0]) + '|' + (el.getAttribute('href') || '') + '|' + (el.textContent || '').trim().slice(0, 30);
          const visible = cs.visibility !== 'hidden' && cs.opacity !== '0' && r.width > 0 && r.height > 0;
          return { name, ok: ring && visible };
        }).catch(() => null);
      for (let i = 0; i < 400; i++) {
        await page.keyboard.press('Tab');
        await page.waitForTimeout(120);
        let info = await readStop();
        if (!info) break;
        if (seen.length && seen[0] === info.name && i > 5) break;
        seen.push(info.name);
        // a ring that arrives on a transition is read again after it has
        // had time to; only a stop still without one after that counts
        if (!info.ok) { await page.waitForTimeout(250); const again = await readStop(); if (again && again.name === info.name) info = again; }
        if (!info.ok) { noRing++; if (bare.length < 6) bare.push(info.name); }
      }
      rec.keyboard = { stops: seen.length, noRing, bare };
      await ctx.close();
    }
    // the theme selector: two named states, one of them pressed; on a first
    // visit one glow on the button and nothing else moving by itself; none on
    // a second visit, and none for a reader who asked for less motion; a
    // switch that changes the theme and requests no frame once it has settled;
    // a focus ring on the offer when reached from the keyboard
    if (need('theme')) {
      const visit = async (ctx, ms) => {
        const page = errs.on(await ctx.newPage());
        await page.addInitScript(COUNTERS); await page.addInitScript(GLOW_WATCH);
        try { await page.goto(base + '/' + name, { waitUntil: 'networkidle', timeout: 60000 }); } catch (e) { /* measured anyway */ }
        // the most animations seen running at once anywhere else on the page,
        // looked at from its load on, before the reader has touched anything
        const moved = await page.evaluate(async ms => {
          let most = 0;
          for (let i = 0; i < ms / 100; i++) {
            most = Math.max(most, window.__running() - window.__onTheme().length);
            await new Promise(r => setTimeout(r, 100));
          }
          return most;
        }, ms).catch(() => 99);
        const glow = await page.evaluate(() => ({ runs: window.__glow.runs, ms: Math.round(window.__glow.ms) })).catch(() => ({ runs: 99, ms: 99999 }));
        return { page, moved, glow };
      };
      const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
      const { page, moved, glow } = await visit(ctx, 4000);
      const theme = { options: 0, pressed: 0, moved: 99, glow, again: 99, reduced: 99, switched: false, framesAfterSwitch: -1, focusRing: false };
      const less = await browser.newContext({ viewport: { width: 1280, height: 800 }, reducedMotion: 'reduce' });
      const two = await Promise.all([visit(ctx, 2600), visit(less, 2600)]);
      theme.again = two[0].glow.runs; theme.reduced = two[1].glow.runs;
      await two[0].page.close(); await less.close(); await page.bringToFront();
      const sel = await page.evaluate(() => {
        const g = document.getElementById('themesel'); if (!g) return null;
        const opts = [...g.querySelectorAll('.tsel')];
        return { options: opts.length, pressed: opts.filter(o => o.getAttribute('aria-pressed') === 'true').length };
      }).catch(() => null);
      if (sel) {
        theme.options = sel.options; theme.pressed = sel.pressed; theme.moved = moved;
        for (let i = 0; i < 16; i++) {
          await page.keyboard.press('Tab'); await page.waitForTimeout(60);
          const on = await page.evaluate(() => { const el = document.activeElement; if (!el || !el.classList.contains('tsel') || el.getAttribute('aria-pressed') === 'true') return null; const cs = getComputedStyle(el); return (parseFloat(cs.outlineWidth) > 0 && cs.outlineStyle !== 'none') || (cs.boxShadow && cs.boxShadow !== 'none'); }).catch(() => null);
          if (on !== null) { theme.focusRing = !!on; break; }
        }
        const before = await page.evaluate(() => document.documentElement.getAttribute('data-theme') || '');
        await page.click('#themesel .tsel[aria-pressed="false"]').catch(() => {});
        await page.waitForTimeout(500);
        const after = await page.evaluate(() => document.documentElement.getAttribute('data-theme') || '');
        theme.switched = !!after && after !== before;
        theme.framesAfterSwitch = await page.evaluate(async () => { window.__rafReset(); await new Promise(r => setTimeout(r, 1000)); return window.__pageRaf(); }).catch(() => 99);
      }
      rec.theme = theme;
      await ctx.close();
    }
    // reduced motion: nothing animating after load
    if (need('motion')) {
      const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 }, reducedMotion: 'reduce' });
      const page = errs.on(await ctx.newPage());
      try { await page.goto(base + '/' + name, { waitUntil: 'networkidle', timeout: 60000 }); } catch (e) { /* measured anyway */ }
      await page.waitForTimeout(1000);
      const animations = await page.evaluate(() => document.getAnimations().filter(a => a.playState === 'running').length).catch(() => -1);
      rec.motion = { animations };
      await ctx.close();
    }
  }
  if (need('errors')) rec.errors = errs.n;
  if (errs.n) rec.errorText = errs.text;
  return rec;
}

/* A publish, simulated: save the full copy from this tree, then serve a copy
   of the tree in which one page changed and the worker and manifest were
   regenerated, on the same origin, and see what the saved copy holds. */
function copyTree(src, dst) {
  fs.mkdirSync(dst, { recursive: true });
  for (const f of fs.readdirSync(src)) {
    if (f === '.git' || f === 'node_modules' || f === 'cards' || f === '__pycache__') continue;
    fs.cpSync(path.join(src, f), path.join(dst, f), { recursive: true });
  }
}

/* The published copy: one page changes, and the worker and the manifest
   follow it. A falsification may edit the copy first. */
function publish(copy, mutate) {
  const idx = path.join(copy, 'index.html');
  fs.writeFileSync(idx, fs.readFileSync(idx, 'utf8').replace('</body>', '<!-- audit: a publish changed this page --></body>'));
  // the editor changes too: it must be the published one on the next visit
  const adm = path.join(copy, EDITOR);
  if (fs.existsSync(adm)) fs.writeFileSync(adm, fs.readFileSync(adm, 'utf8').replace('</body>', '<!-- audit: a publish changed the editor --></body>'));
  if (mutate) mutate(copy);
  execFileSync('python3', [path.join(copy, 'build', 'build_site.py'), '--offline-only'], { encoding: 'utf8' });
}

async function measureOffline(port, mutate) {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'audit-'));
  const profile = path.join(tmp, 'profile');
  const copy = path.join(tmp, 'site');
  copyTree(ROOT, copy);
  publish(copy, mutate);

  const base = 'http://127.0.0.1:' + port;
  const ctx = await chromium.launchPersistentContext(profile, Object.assign({ serviceWorkers: 'allow', viewport: { width: 1280, height: 800 } }, LAUNCH));
  const page = ctx.pages()[0] || await ctx.newPage();
  const held = () => page.evaluate(async () => {
    // the worker names its caches after its own registration scope, so the
    // probe asks the page which worker it has rather than guessing a name:
    // a worker that namespaced them wrongly is a worker this finds nothing for
    const reg = await navigator.serviceWorker.getRegistration();
    const ns = reg ? 'site[' + new URL(reg.scope).pathname + ']pages-' : null;
    const ks = await caches.keys(); const k = ns && ks.find(x => x.indexOf(ns) === 0);
    if (!k) return { files: 0, marker: false };
    const c = await caches.open(k); const man = await c.match('offline-manifest.json');
    const files = man ? (await man.json()).files : [];
    let n = 0; for (const f of files) if (await c.match(f)) n++;
    const r = await c.match('index.html'); const t = r ? await r.text() : '';
    return { files: n, of: files.length, marker: t.indexOf('audit: a publish changed this page') >= 0 };
  });
  // the editor under the worker: reached over the network on every visit and
  // held in no cache, before the publish and after it
  const editor = { stored: null, fresh: null };
  const stored = () => page.evaluate(async () => { for (const k of await caches.keys()) { const c = await caches.open(k); if (await c.match('admin.html')) return true; } return false; }).catch(() => null);
  let before = null, after = null;
  const server1 = serve(ROOT);
  await listen(server1, port);
  try {
    await page.goto(base + '/colophon.html', { waitUntil: 'networkidle' });
    await page.evaluate(() => navigator.serviceWorker.ready);
    await page.click('#offline-save');
    await page.waitForFunction(() => /is on this device|failed|Could not/.test(document.getElementById('offline-status').textContent), null, { timeout: 180000 });
    await page.waitForTimeout(1500);
    before = await held();
    await page.goto(base + '/' + EDITOR, { waitUntil: 'networkidle' }); await page.waitForTimeout(500);
    editor.stored = await stored();
    await page.goto(base + '/colophon.html', { waitUntil: 'networkidle' });
  } finally {
    await new Promise(r => server1.close(r));
  }
  const server2 = serve(copy);
  await listen(server2, port);
  try {
    await page.reload({ waitUntil: 'networkidle' }); await page.waitForTimeout(3000);
    await page.reload({ waitUntil: 'networkidle' }); await page.waitForTimeout(4000);
    after = await held();
    await page.goto(base + '/' + EDITOR, { waitUntil: 'networkidle' }); await page.waitForTimeout(500);
    editor.fresh = await page.evaluate(() => document.documentElement.outerHTML.indexOf('audit: a publish changed the editor') >= 0).catch(() => false);
    editor.stored = (await stored()) || editor.stored;
  } finally {
    await new Promise(r => server2.close(r));
  }
  await ctx.close();
  fs.rmSync(tmp, { recursive: true, force: true });
  return { before: before.files, of: before.of, after: after.files, refreshed: after.marker, editor };
}

/* inked: the pages that are not Home take the scroll's hand as well. Two kinds
   of line are read off the screen, by their pixels: a section's own hairline,
   and on the shelves the line under a row, as long as its piece. Each must be
   all but blank of ink as it comes in at the foot of the window, part drawn on
   the way up, whole above the middle, part drawn again on the way back, whole
   at once for a reader who asked for less motion, and no frame may be asked
   for once the scroll has stopped. What is in the first window is whole as the
   page opens. On About, the print beside the short version lights exactly the
   pieces the records put behind each row; on Work, the two groups of choices
   are one Tab stop each, a press sends the background its one signal, and a
   sorted list is as finished, and as unfinished, as the first one. On
   Selected, each of the seven plates is true from the first moment and then
   inked. Its shapes are the same at every place the reader can stop: read from
   the styles in force, and off the screen's pixels at rest with the whole
   plate in the window, where every mark of the finished drawing is already
   there and each line of the first plate ends at its figure, at 1440 by 900,
   on a phone and at 2000 by 1200. Only the tone follows the scroll: not yet
   inked at the foot of the window, part way on the way up, as the page was
   written once its middle is above the window's, back by the same way, and
   seen to change. */
const INKED_PAGES = ['about.html', 'resume.html', 'selected.html', 'library.html', 'research.html', 'coursework.html', 'tools.html'];
const INKED_RULES = '.sechead,.grouphead,.facts-l,.review-console-head,.support-console-head,.review-handoff';
/* what each connected row of the short version stands on, from the records */
function inkedAnswers() {
  const c = readJSON(path.join(ROOT, 'content', 'pieces.json'), {});
  const tax = ((((c.lenses || {}).roles) || []).find(r => r.id === 'tax') || {}).pieces || [];
  const of = f => (c.pieces || []).filter(f).map(p => p.slug).sort().join(' ');
  return { p: of(p => String(p.c || '').startsWith('AFM ')), c: of(p => tax.includes(p.slug)),
           f: of(p => p.c === 'AFM 291' || tax.includes(p.slug)) };
}
async function measureInked(browser, base, name, errs) {
  const out = {};
  const blank = await browser.newPage();   // decodes the screenshots, apart from the page measured
  for (const shape_ of [...ROLE_SHAPES, { ...ROLE_SHAPES[0], key: 'reduced' }]) {
    const red = shape_.key === 'reduced';
    const { ctx, page } = await newShape(browser, shape_, errs, Object.assign({ deviceScaleFactor: 2 }, red ? { reducedMotion: 'reduce' } : {}));
    await page.addInitScript(() => { window.__pulses = 0; addEventListener('field:pulse', () => window.__pulses++); });
    const sh = { asked: 0, held: 0, framesAfter: 0, wrong: [] };
    const ask = (ok, what) => { sh.asked++; if (ok) sh.held++; else sh.wrong.push(what.slice(0, 200)); };
    const settle = () => page.waitForTimeout(420);
    /* there by steps, as a reader scrolls: a jump is another thing, after
       which a drawing is allowed to stand finished */
    const walk = async (selector, share, below) => {
      await page.evaluate(async ([sel, s, under]) => {
        const e = document.querySelector(sel), r = e.getBoundingClientRect();
        const to = Math.max(0, Math.min(document.documentElement.scrollHeight - innerHeight, (under ? r.bottom : r.top) + scrollY - s * innerHeight));
        for (let n = 0; n < 600 && Math.abs(to - scrollY) > 1; n++) {
          const was = scrollY;
          scrollTo({ top: was + Math.max(-0.4 * innerHeight, Math.min(0.4 * innerHeight, to - was)), behavior: 'instant' });
          await new Promise(done => setTimeout(done, 25));
          if (scrollY === was) break;
        }
      }, [selector, share, below]);
      await settle();
    };
    /* how much of a marked line stands in full ink, as a share of its own length */
    const inked = async mark => {
      const g = await page.evaluate(m => {
        const e = document.querySelector('[data-inked="' + m + '"]'), r = e.getBoundingClientRect(), row = e.matches('li[data-words]');
        const probe = document.createElement('i');
        document.body.appendChild(probe);
        probe.style.color = row ? 'var(--accent)' : 'var(--ink)';
        const ink = getComputedStyle(probe).color;
        probe.style.color = 'var(--paper)';
        const paper = getComputedStyle(probe).color;
        probe.remove();
        const y = row ? r.bottom - 2 : e.matches('.facts-l,.review-handoff') ? r.top : r.bottom - 1;
        return { x: r.left, y, w: r.width, full: r.width * (row ? parseFloat(e.style.getPropertyValue('--wl')) : 1), ink, paper };
      }, mark);
      const png = await page.screenshot({ clip: { x: g.x, y: g.y - 2, width: g.w, height: 5 }, animations: 'allow' });
      const last = await blank.evaluate(async ({ b64, ink, paper }) => {
        const img = new Image(); img.src = 'data:image/png;base64,' + b64; await img.decode();
        const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
        const x = c.getContext('2d'); x.drawImage(img, 0, 0);
        const d = x.getImageData(0, 0, c.width, c.height).data;
        const rgb = s => s.match(/\d+/g).slice(0, 3).map(Number), a = rgb(ink), b = rgb(paper);
        const far = (p, q) => Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]), near = 0.45 * far(a, b);
        for (let col = c.width - 1; col >= 0; col--) for (let row = 0; row < c.height; row++) {
          const i = (row * c.width + col) * 4;
          if (far([d[i], d[i + 1], d[i + 2]], a) < near) return (col + 1) / c.width;
        }
        return 0;
      }, { b64: png.toString('base64'), ink: g.ink, paper: g.paper });
      return Math.min(1.2, last * g.w / g.full);
    };
    /* put a marked line at this share of the window's height */
    const at = async (mark, share) => {
      const sel = '[data-inked="' + mark + '"]';
      await walk(sel, share, await page.evaluate(s => !document.querySelector(s).matches('.facts-l,.review-handoff'), sel));
    };
    try {
      try { await page.goto(base + '/' + name, { waitUntil: 'networkidle', timeout: 60000 }); } catch (e) { /* measured anyway */ }
      await page.waitForTimeout(600);
      const found = await page.evaluate(q => {
        const H = innerHeight, seen = e => !!e.offsetParent;
        const below = e => seen(e) && e.getBoundingClientRect().top > H + 40;
        const all = [...document.querySelectorAll(q + ',li[data-words]')];
        const share = e => parseFloat(e.style.getPropertyValue('--wl')) || 0;
        const rule = [...document.querySelectorAll(q)].find(below);
        const row = [...document.querySelectorAll('li[data-words]')].filter(below).sort((a, b) => share(b) - share(a))[0];
        const first = all.find(e => seen(e) && e.getBoundingClientRect().top > 0 && e.getBoundingClientRect().bottom < H - 8 && !e.matches('.facts-l,.review-handoff'));
        if (rule) rule.dataset.inked = 'rule';
        if (row) row.dataset.inked = 'row';
        if (first) first.dataset.inked = 'first';
        // what was written on every line as the page opened
        const k = e => e.style.getPropertyValue(e.matches('li[data-words]') ? '--inkrow' : '--ink-k');
        const late = all.filter(below), early = all.filter(e => seen(e) && e.getBoundingClientRect().top < H);
        return { rule: !!rule, row: row ? share(row) : 0, first: !!first, rows: document.querySelectorAll('li[data-words]').length,
                 late: late.length, unfaint: late.filter(e => k(e) === '' || +k(e) > 0).length,
                 undone: early.filter(e => k(e) !== '' && +k(e) < 1).length };
      }, INKED_RULES);
      if (!red) {
        ask(found.undone === 0, `${found.undone} lines in the first window were unfinished as the page opened`);
        ask(found.late > 0 && found.unfaint === 0, `${found.unfaint} of ${found.late} lines below the window were already inked as the page opened`);
      }
      if (found.first) { const l = await inked('first'); ask(l > 0.96, `a line in the first window shows ${l.toFixed(2)} of itself`); }
      for (const t of [['rule', found.rule, 0.99, 0.8], ['row', found.row >= 0.25, 0.995, 1 - 0.17 * found.row]]) {
        const [mark, there, low, mid] = t;
        if (!there) continue;
        await at(mark, low); const a = await inked(mark);
        await at(mark, mid); const b = await inked(mark);
        await at(mark, 0.4); const c = await inked(mark);
        await at(mark, mid); const d = await inked(mark);
        const got = [a, b, c, d].map(v => v.toFixed(2)).join(' ');
        if (red) ask([a, b, c, d].every(v => v > 0.96), `${mark} with less motion asked for: ${got}, whole expected throughout`);
        else {
          ask(a < 0.12, `${mark} at the foot of the window: ${got}`);
          ask(b > 0.2 && b < 0.85, `${mark} on the way up: ${got}`);
          ask(c > 0.96, `${mark} above the middle: ${got}`);
          ask(Math.abs(d - b) < 0.05, `${mark} on the way back: ${got}`);
        }
        const q = await quiet(page, 800);
        sh.framesAfter += q.frames + q.canvas;
      }
      if (name === 'about.html' && shape_.key === 'phone') {
        ask(await page.evaluate(() => { const f = document.querySelector('.fpbeside'); return !!f && getComputedStyle(f).display === 'none'; }), 'the small print is shown on a phone');
      } else if (name === 'about.html') {
        const want = inkedAnswers();
        const lit = () => page.evaluate(() => {
          const probe = document.createElement('i'); probe.style.color = 'var(--accent)'; document.body.appendChild(probe);
          const accent = getComputedStyle(probe).color; probe.remove();
          const s = [...document.querySelectorAll('.fpbeside .fpb-s')];
          return { strokes: s.length, lit: s.filter(p => getComputedStyle(p).stroke === accent).map(p => p.dataset.s).sort().join(' '),
                   figure: +document.querySelector('.fpbeside figcaption b').textContent };
        });
        const table = async top => {
          await walk('.facts-l', top, false);
          return lit();
        };
        const n = k => want[k].split(' ').length;
        for (const [k, share] of [['p', 1 / 6], ['c', 1 / 2], ['f', 5 / 6]]) {
          const g = await table(0.6 - 0.6 * share), expect = red ? 'f' : k;
          ask(g.lit === want[expect] && g.figure === n(expect), `row ${k}: ${g.lit.split(' ').length} strokes lit and ${g.figure} printed, ${n(expect)} on record`);
        }
        const rest = await table(1.3), total = readJSON(path.join(ROOT, 'content', 'pieces.json'), { pieces: [] }).pieces.length;
        ask(rest.strokes === total && (red ? rest.lit === want.f : rest.lit === '' && rest.figure === total), `before the table: ${rest.strokes} strokes, ${rest.lit ? rest.lit.split(' ').length : 0} lit, ${rest.figure} printed`);
        await table(0.4);
        await page.click('.facts-l .say-row >> nth=1');
        await settle();
        const held = await table(0.6 - 0.6 * 5 / 6);
        ask(held.lit === want.c && held.figure === n('c'), 'a pressed row is not kept when the page scrolls on');
      }
      if (name === 'selected.html') {
        const n = await page.evaluate(() => document.querySelectorAll('.pl').length);
        /* what the scroll can change of a plate: its marks' clip, turn, size,
           dashes and colour, as the page has them now, or as it would have
           them with the plate at its question or as the page was written */
        const marks = (i, as) => page.evaluate(([i, as]) => {
          const pl = document.querySelectorAll('.pl')[i], was = pl.style.getPropertyValue('--p');
          if (as === 'question') pl.style.setProperty('--p', '0'); else if (as === 'written') pl.style.removeProperty('--p');
          const read = (e, pseudo) => { const c = getComputedStyle(e, pseudo); return [c.clipPath, c.transform, c.height, c.strokeDasharray, c.stroke, c.borderTopColor, c.backgroundColor].join('|'); };
          const out = [...pl.querySelectorAll('.pl-art path,.pl-art i')].map(e => read(e) + read(e, '::before')).join(';');
          if (as) { if (was) pl.style.setProperty('--p', was); else pl.style.removeProperty('--p'); }
          return out;
        }, [i, as]);
        /* everything about a plate's marks but their tone */
        const shape = (i, as) => page.evaluate(([i, as]) => {
          const pl = document.querySelectorAll('.pl')[i], was = pl.style.getPropertyValue('--p');
          if (as === 'question') pl.style.setProperty('--p', '0'); else if (as === 'written') pl.style.removeProperty('--p');
          const read = (e, pseudo) => { const c = getComputedStyle(e, pseudo); return [c.clipPath, c.transform, c.width, c.height, c.strokeDasharray, c.strokeWidth, c.opacity, c.visibility, c.display].join('|'); };
          const out = [...pl.querySelectorAll('.pl-art *')].map(e => { const b = e.getBoundingClientRect(), o = pl.getBoundingClientRect(); return [read(e), read(e, '::before'), read(e, '::after'), Math.round(b.left - o.left), Math.round(b.top - o.top), Math.round(b.width), Math.round(b.height)].join(' '); }).join(';');
          if (as) { if (was) pl.style.setProperty('--p', was); else pl.style.removeProperty('--p'); }
          return out;
        }, [i, as]);
        /* at rest, with the plate as low as it can stand and be whole in the
           window: how many marks of the finished drawing are not yet on the
           screen, and on the first plate how far each line ends from its
           figure. A mark counts as there when it stands out from the paper at
           least a third as far as it will when inked */
        const rest = async i => {
          await page.evaluate(async i => {
            const b = () => document.querySelectorAll('.pl')[i].getBoundingClientRect();
            const to = Math.round(scrollY + (b().height > innerHeight - 16 ? b().top - 8 : b().bottom - innerHeight + 8));
            scrollTo({ top: Math.max(0, to - innerHeight), behavior: 'instant' });
            await new Promise(done => setTimeout(done, 40));
            for (let k = 0; k < 400 && Math.abs(scrollY - to) > 1; k++) {
              const was = scrollY;
              scrollTo({ top: was + Math.min(0.3 * innerHeight, to - was), behavior: 'instant' });
              await new Promise(done => setTimeout(done, 25));
              if (scrollY === was) break;
            }
          }, i);
          await settle();
          const g = await page.evaluate(i => {
            document.querySelectorAll('.undersky').forEach(e => { e.style.visibility = 'hidden'; });
            const pl = document.querySelectorAll('.pl')[i], art = pl.querySelector('.pl-art'), b = art.getBoundingClientRect();
            const probe = document.createElement('i'); document.body.appendChild(probe);
            probe.style.color = 'var(--paper)'; const paper = getComputedStyle(probe).color;
            probe.style.color = 'var(--ink)'; const ink = getComputedStyle(probe).color; probe.remove();
            return { clip: { x: b.left, y: Math.max(0, b.top), width: b.width, height: Math.min(innerHeight, b.bottom) - Math.max(0, b.top) }, paper, ink, p: pl.style.getPropertyValue('--p') };
          }, i);
          const set = v => page.evaluate(([i, v]) => { const pl = document.querySelectorAll('.pl')[i]; if (v === '') pl.style.removeProperty('--p'); else pl.style.setProperty('--p', v); }, [i, v]);
          const take = async () => (await page.screenshot({ clip: g.clip, animations: 'allow' })).toString('base64');
          const here = await take(); await set('0'); const faint = await take(); await set(''); const done = await take(); await set(g.p);
          const missing = await blank.evaluate(async ({ pics, paper, ink }) => {
            const rgb = s => s.match(/\d+/g).slice(0, 3).map(Number), P = rgb(paper), I = rgb(ink);
            const D = Math.abs(P[0] - I[0]) + Math.abs(P[1] - I[1]) + Math.abs(P[2] - I[2]);
            const d = [];
            for (const b64 of pics) {
              const img = new Image(); img.src = 'data:image/png;base64,' + b64; await img.decode();
              const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
              const x = c.getContext('2d'); x.drawImage(img, 0, 0); d.push(x.getImageData(0, 0, c.width, c.height).data);
            }
            const far = (a, k) => Math.abs(a[k] - P[0]) + Math.abs(a[k + 1] - P[1]) + Math.abs(a[k + 2] - P[2]);
            return d.slice(0, 2).map(a => { let n = 0; for (let k = 0; k < d[2].length; k += 4) { const full = far(d[2], k); if (full > 0.3 * D && far(a, k) < 0.33 * full) n++; } return n; });
          }, { pics: [here, faint, done], paper: g.paper, ink: g.ink });
          let ends = [];
          if (i === 0) {
            const lanes = await page.evaluate(() => {
              const pl = document.querySelector('.pl'), f = pl.querySelector('.p1-field').getBoundingClientRect();
              const hide = document.createElement('style'); hide.id = 'only-runs';
              hide.textContent = '.p1-q,.p1-gate,.p1-zone,.p1 .pl-faint{visibility:hidden}'; document.head.appendChild(hide);
              return [...pl.querySelectorAll('.p1-field li')].map((li, k) => ({ b: li.querySelector('b.p1-m'), k })).filter(l => l.b).map(l => {
                const m = +l.b.textContent.replace('\u2212', '-');
                return { m, x: f.left, y: f.top + (l.k * 20 + 14.4) / 120 * f.height, w: f.width, at: (m + 4) / 3 * f.width };
              });
            });
            for (const l of lanes) {
              const png = (await page.screenshot({ clip: { x: l.x, y: l.y - 1.5, width: l.w, height: 3 }, animations: 'allow' })).toString('base64');
              const end = await blank.evaluate(async ({ png, paper, ink }) => {
                const img = new Image(); img.src = 'data:image/png;base64,' + png; await img.decode();
                const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
                const x = c.getContext('2d'); x.drawImage(img, 0, 0);
                const d = x.getImageData(0, 0, c.width, c.height).data, rgb = s => s.match(/\d+/g).slice(0, 3).map(Number), P = rgb(paper), I = rgb(ink);
                const far = (a, k) => Math.abs(a[k] - P[0]) + Math.abs(a[k + 1] - P[1]) + Math.abs(a[k + 2] - P[2]), D = far(I, 0);
                for (let col = c.width - 1; col >= 0; col--) for (let row = 0; row < c.height; row++) if (far(d, (row * c.width + col) * 4) > 0.27 * D) return (col + 1) / c.width;
                return 0;
              }, { png, paper: g.paper, ink: g.ink });
              ends.push({ m: l.m, off: Math.round((end * l.w - l.at) * 10) / 10 });
            }
            await page.evaluate(() => document.getElementById('only-runs').remove());
          }
          await page.evaluate(() => document.querySelectorAll('.undersky').forEach(e => { e.style.visibility = ''; }));
          return { missing, ends };
        };
        const whole = async (i, where) => {
          const r = await rest(i);
          ask(r.missing[0] <= 4 && r.missing[1] <= 4, `plate ${i + 1} ${where}, at rest and whole in the window: ${r.missing[0]} pixels of the finished drawing are not there, ${r.missing[1]} before any inking`);
          if (i === 0) ask(r.ends.length === 3 && r.ends.every(e => Math.abs(e.off) <= 2), `plate 1 ${where}: lines end ${r.ends.map(e => e.off + 'px from ' + e.m).join(', ')}`);
        };
        const put = async (i, share) => {
          await page.evaluate(async ([i, s]) => {
            const r = document.querySelectorAll('.pl')[i].getBoundingClientRect(), to = Math.round(r.top + r.height / 2 + scrollY - s * innerHeight);
            for (let k = 0; k < 400 && scrollY !== to; k++) {
              const was = scrollY;
              scrollTo({ top: was + Math.max(-0.4 * innerHeight, Math.min(0.4 * innerHeight, to - was)), behavior: 'instant' });
              await new Promise(done => setTimeout(done, 25));
              if (scrollY === was) break;
            }
          }, [i, share]);
          await settle();
        };
        const shot = async i => {
          const r = await page.evaluate(i => { const b = document.querySelectorAll('.pl-art')[i].getBoundingClientRect(); return { x: b.left, y: Math.max(0, b.top), width: b.width, height: Math.min(innerHeight, b.bottom) - Math.max(0, b.top) }; }, i);
          return (await page.screenshot({ clip: r, animations: 'allow' })).toString('base64');
        };
        /* pixels clearly not the same in two pictures of one plate, the
           nearly invisible ground behind the page apart */
        const moved = (a, b) => blank.evaluate(async pair => {
          const d = [];
          for (const b64 of pair) {
            const img = new Image(); img.src = 'data:image/png;base64,' + b64; await img.decode();
            const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
            const x = c.getContext('2d'); x.drawImage(img, 0, 0); d.push(x.getImageData(0, 0, c.width, c.height));
          }
          if (Math.abs(d[0].height - d[1].height) > 2) return -1;
          let k = 0;
          for (let i = 0; i < Math.min(d[0].data.length, d[1].data.length); i += 4)
            if (Math.abs(d[0].data[i] - d[1].data[i]) + Math.abs(d[0].data[i + 1] - d[1].data[i + 1]) + Math.abs(d[0].data[i + 2] - d[1].data[i + 2]) > 150) k++;
          return k;
        }, [a, b]);
        ask(n === 7, `${n} plates on the page`);
        for (let i = 0; i < n; i++) {
          const question = await marks(i, 'question'), written = await marks(i, 'written');
          await put(i, 0.98);
          const low = await marks(i);
          if (red) { ask(low === written, `plate ${i + 1} with less motion asked for is not as the page was written`); continue; }
          await put(i, 0.73); const mid = await marks(i), before = await shot(i);
          await put(i, 0.5); const up = await marks(i), after = await shot(i);
          await put(i, 0.73); const back = await marks(i), again = await shot(i);
          ask(low === question && question !== written, `plate ${i + 1} is not on its question at the foot of the window`);
          ask(mid !== question && mid !== written, `plate ${i + 1} is not part way there on the way up`);
          ask(up === written, `plate ${i + 1} is not as the page was written above the middle`);
          ask(back === mid, `plate ${i + 1} does not go back by the way it came`);
          const still = await shape(i, 'written');
          ask(await shape(i, 'question') === still && await shape(i) === still, `plate ${i + 1}: the scroll changes more than the tone of its marks`);
          const seen = await moved(before, after), left = await moved(before, again);
          ask(seen > 60 && left >= 0 && left < seen / 8, `plate ${i + 1}: ${seen} pixels change on the way to the answer, ${left} are left over on the way back`);
          const q = await quiet(page, 300);
          sh.framesAfter += q.frames + q.canvas;
        }
        if (!red) {
          const size = page.viewportSize(), where = `at ${size.width} by ${size.height}`;
          for (let i = 0; i < n; i++) await whole(i, where);
          if (shape_.key === 'wide') {
            await page.setViewportSize({ width: 2000, height: 1200 });
            await page.waitForTimeout(600);
            for (let i = 0; i < n; i++) await whole(i, 'at 2000 by 1200');
            await page.setViewportSize(size);
          }
        }
      }
      if (name === 'library.html') {
        await page.evaluate(() => scrollTo({ top: 0, behavior: 'instant' }));
        for (const id of ['chips', 'chips-surface']) {
          const read = () => page.evaluate(q => { const c = [...document.querySelectorAll('#' + q + ' .chip')]; return { stops: c.filter(b => b.tabIndex === 0).length, at: c.indexOf(document.activeElement), stop: c.findIndex(b => b.tabIndex === 0), n: c.length }; }, id);
          await page.focus('#' + id + ' .chip[tabindex="0"]').catch(() => {});
          await page.keyboard.press('ArrowRight'); const a = await read();
          await page.keyboard.press('End'); const b = await read();
          await page.keyboard.press('Home'); const c = await read();
          ask(a.stops === 1 && a.at === 1 && a.stop === 1 && b.at === b.n - 1 && c.at === 0 && c.stops === 1, `${id}: not one Tab stop that the arrows move in: ${JSON.stringify([a, b, c])}`);
        }
        const before = await page.evaluate(() => window.__pulses);
        await page.click('#chips .chip[data-f="essay"]');
        await page.click('#chips .chip[data-f="all"]');
        ask(await page.evaluate(() => window.__pulses) === before + 2, 'two filter presses did not send two signals');
        await page.selectOption('#sort', 'short');
        await page.selectOption('#sort', 'long');
        await page.waitForTimeout(500);
        const s = await page.evaluate(() => {
          const rows = [...document.querySelectorAll('.lgroup ol.index > li[data-words]')], H = innerHeight;
          const k = e => e.style.getPropertyValue('--inkrow');
          const longest = [...document.querySelectorAll('.lgroup ol.index')].every(o => { const w = [...o.querySelectorAll(':scope > li[data-words]')].map(e => +e.dataset.words); return w.every((v, i) => !i || v <= w[i - 1]); });
          return { longest, undone: rows.filter(e => e.getBoundingClientRect().top < H && k(e) !== '' && +k(e) < 1).length,
                   waiting: rows.filter(e => e.getBoundingClientRect().top > 2 * H && k(e) === '0').length };
        });
        ask(s.longest && s.undone === 0 && (red || s.waiting > 0), `sorted by length: order ${s.longest}, ${s.undone} rows in the window unfinished, ${s.waiting} further down waiting`);
        const q = await quiet(page, 800);
        sh.framesAfter += q.frames + q.canvas;
      }
    } catch (e) { sh.asked++; sh.wrong.push(String(e.message).split('\n')[0].slice(0, 180)); }
    out[shape_.key] = sh;
    await ctx.close();
  }
  await blank.close();
  return out;
}

/* woven: the links between the pieces, on Work. What is recorded is read from
   the page the Atlas prints them on, not from the rows the drawing is made
   from. Every recorded link whose two rows are shown must be drawn once, on
   the side its direction has, from the one row's number to the other's within
   half a pixel: as published, after a kind is chosen, after each order, after
   a search, and after the names under a row have pushed the list down. The row
   under a moving pointer, and the one the keyboard reaches, takes exactly its
   own curves in the accent and marks exactly the rows they reach; the heading
   says its two counts first, then only names it is linked with, and how many
   more there are; nothing on the page moves for it, and it lets go. A press on
   "Linked pieces" opens exactly those names, as links, at both widths. On a
   phone nothing is drawn in the margins. No frame is asked for at rest. */
const WOVEN_PAGES = ['library.html'];
function wovenRecord() {
  const m = fs.readFileSync(path.join(ROOT, 'atlas.html'), 'utf8').match(/<script type="application\/json" id="afacts">([\s\S]*?)<\/script>/);
  return JSON.parse(m[1].replace(/<\\\//g, '</')).lk;
}
function readWoven({ links }) {
  const row = {}, rows = [...document.querySelectorAll('.lgroup li[data-kind]')];
  rows.forEach(li => { row[li.querySelector('[data-dossier]').dataset.dossier] = li; });
  const shown = s => row[s] && !!row[s].offsetParent;
  const mid = s => { const r = row[s].querySelector('.num').getBoundingClientRect(); return r.top + r.height / 2; };
  const want = new Set(links.filter(([a, b]) => shown(a) && shown(b)).map(l => l.join(' ')));
  const seen = new Set(), bad = [];
  let worst = 0, drawn = 0;
  document.querySelectorAll('.wv-rest path').forEach(p => {
    const key = p.dataset.link, [a, b] = key.split(' ');
    if (!p.getClientRects().length) return;
    drawn++;
    if (!want.has(key) || seen.has(key)) { bad.push(key); return; }
    seen.add(key);
    const m = p.getScreenCTM(), n = p.getTotalLength(), box = row[a].getBoundingClientRect();
    const s = p.getPointAtLength(0).matrixTransform(m), e = p.getPointAtLength(n).matrixTransform(m), h = p.getPointAtLength(n / 2).matrixTransform(m);
    worst = Math.max(worst, Math.abs(s.y - mid(a)), Math.abs(e.y - mid(b)));
    const left = mid(b) > mid(a), out = left ? h.x < s.x && s.x < box.left && h.x >= 0 : h.x > s.x && s.x > box.right && h.x <= document.documentElement.clientWidth;
    if (!out) bad.push(key + ' runs in the wrong margin');
  });
  const said = document.querySelector('.wv-key b');
  return { want: want.size, drawn, missing: [...want].filter(k => !seen.has(k)), bad, worst: +worst.toFixed(2), said: said ? said.textContent : '' };
}
/* the rows, the pointed one aside, whose titles stand in the accent */
function readTitled() {
  const probe = document.createElement('i'); probe.style.color = 'var(--accent)'; document.body.appendChild(probe);
  const accent = getComputedStyle(probe).color; probe.remove();
  return [...document.querySelectorAll('.lgroup li[data-kind]')].filter(li => !li.classList.contains('wv-here') && !li.matches(':hover') && getComputedStyle(li.querySelector('h3 a')).color === accent)
    .map(li => li.querySelector('[data-dossier]').dataset.dossier).sort().join(' ');
}
/* what is lit: the curves in the accent, the rows marked, and the heading's words */
function readLit() {
  const on = [...document.querySelectorAll('.wv-lit')].filter(p => p.getClientRects().length && (p.getAttribute('d') || '')).map(p => p.getAttribute('d')).join('');
  const slug = li => li.querySelector('[data-dossier]').dataset.dossier;
  const heads = [...document.querySelectorAll('.lgroup > .grouphead')];
  return { curves: (on.match(/M/g) || []).length, at: [...document.querySelectorAll('.lgroup li.wv-at')].map(slug).sort().join(' '), here: [...document.querySelectorAll('.lgroup li.wv-here')].map(slug).join(' '),
           notes: heads.map(h => h.querySelector('.gnote').textContent.replace(/\s+/g, ' ').trim()), cut: heads.some(h => { const g = h.querySelector('.gnote'); return g.scrollWidth > g.clientWidth + 1; }),
           place: heads.map(h => h.offsetHeight).concat([...document.querySelectorAll('.lgroup li[data-kind]')].map(li => li.offsetTop)).join(' ') };
}
async function measureWoven(browser, base, name, errs) {
  const links = wovenRecord(), out = {};
  const title = Object.fromEntries((readJSON(path.join(ROOT, 'content', 'pieces.json'), { pieces: [] }).pieces).map(p => [p.slug, p.t]));
  const url = Object.fromEntries((readJSON(path.join(ROOT, 'content', 'pieces.json'), { pieces: [] }).pieces).map(p => [p.slug, p.url]));
  const to = s => links.filter(l => l[0] === s).map(l => l[1]), from = s => links.filter(l => l[1] === s).map(l => l[0]);
  const near = s => [...new Set(to(s).concat(from(s)))].sort();
  const most = Object.keys(title).sort((a, b) => near(b).length - near(a).length);
  const bare = Object.keys(title).find(s => !near(s).length);
  for (const shape of [...ROLE_SHAPES, { ...ROLE_SHAPES[0], key: 'reduced' }]) {
    const red = shape.key === 'reduced', phone = shape.key === 'phone';
    const { ctx, page } = await newShape(browser, shape, errs, red ? { reducedMotion: 'reduce' } : {});
    const sh = { asked: 0, held: 0, framesAfter: 0, worst: 0, drawn: 0, wrong: [] };
    const ask = (ok, what) => { sh.asked++; if (ok) sh.held++; else sh.wrong.push(what.slice(0, 220)); };
    const rowSel = s => `.lgroup li:has([data-dossier="${s}"])`;
    const whole = async (when, filtered) => {
      await page.waitForTimeout(180);
      const g = await page.evaluate(readWoven, { links });
      sh.worst = Math.max(sh.worst, g.worst); sh.drawn = Math.max(sh.drawn, g.drawn);
      const said = filtered ? `${g.want} of ${links.length}` : String(links.length);
      ask(!g.missing.length && !g.bad.length && g.drawn === g.want && g.worst <= 0.5 && g.said === said && (filtered || g.want === links.length),
        `${when}: ${g.drawn} of ${g.want} links drawn, ${g.missing.length} missing, ${g.bad.length} wrong (${g.bad[0] || ''}), ends within ${g.worst} px, "${g.said}" printed`);
    };
    const lit = async (s, how, rest) => {
      const g = await page.evaluate(readLit), n = near(s), a = to(s).length, b = from(s).length;
      const at = await page.evaluate(sel => [...document.querySelectorAll('.lgroup')].indexOf(document.querySelector(sel).closest('.lgroup')), rowSel(s));
      // the count the row prints, and the parts that add up to it
      const both = to(s).filter(x => from(s).includes(x)).length;
      const head = `Linked pieces: ${n.length} ` + (both ? `Both ways: ${both} ` : '') + (a > both ? `Links to: ${a - both} ` : '') + (b > both ? `Linked from: ${b - both} ` : ''), note = g.notes[at] + ' ';
      let tail = note.slice(head.length).trim(), more = +(tail.match(/ and (\d+) more$/) || [0, 0])[1];
      tail = tail.replace(/ and \d+ more$/, '');
      // take the names off one at a time: a title may hold a comma of its own
      const left = n.map(x => title[x]).sort((x, y) => y.length - x.length);
      let named = 0;
      while (tail) { const i = left.findIndex(x => tail === x || tail.startsWith(x + ', ')); if (i < 0) break; tail = tail.slice(left[i].length).replace(/^, /, ''); left.splice(i, 1); named++; }
      ask(g.here === s && g.curves === a + b && g.at === n.join(' '), `${how} ${s}: ${g.curves} of ${a + b} curves lit, rows marked: ${g.at}`);
      const titled = await page.evaluate(readTitled);
      ask(titled === n.join(' '), `${how} ${s}: the titles in the accent are ${titled || 'none'}`);
      ask(note.startsWith(head) && !tail && named > 0 && named + more === n.length && !g.cut && g.notes.every((t, i) => i === at || t === rest.notes[i]), `${how} ${s}: the heading says "${note.trim()}"`);
      ask(g.place === rest.place, `${how} ${s}: something on the page moved`);
    };
    const gone = async (what, rest) => {
      const g = await page.evaluate(readLit);
      ask(!g.curves && !g.at && !g.here && g.notes.join('|') === rest.notes.join('|'), `${what}: ${g.curves} curves still lit, "${g.notes.join(' | ')}"`);
      ask(await page.evaluate(readTitled) === '', `${what}: titles still in the accent`);
    };
    try {
      try { await page.goto(base + '/' + name, { waitUntil: 'networkidle', timeout: 60000 }); } catch (e) { /* measured anyway */ }
      await page.waitForTimeout(500);
      if (phone) {
        const g = await page.evaluate(readWoven, { links });
        ask(g.drawn === 0, `${g.drawn} curves drawn on a phone`);
      } else {
        await whole('as published', false);
        if (!red) {
          await page.click('#chips .chip[data-f="reference"]'); await whole('references only', true);
          await page.selectOption('#sort', 'az'); await whole('references, A to Z', true);
          await page.click('#chips .chip[data-f="all"]'); await whole('A to Z', false);
          for (const v of ['long', 'short', 'figs']) { await page.selectOption('#sort', v); await whole('order: ' + v, false); }
          await page.fill('#q', 'crucible'); await whole('a search', true);
          await page.fill('#q', ''); await page.selectOption('#sort', 'default'); await whole('back as published', false);
        }
        const rest = await page.evaluate(readLit);
        for (const s of [most[0], most[most.length >> 3], most.find(x => to(x).length && !from(x).length)]) {
          await page.evaluate(q => document.querySelector(q).scrollIntoView({ block: 'center', behavior: 'instant' }), rowSel(s));
          const box = await page.evaluate(q => { const r = document.querySelector(q + ' h3').getBoundingClientRect(); return { x: r.left + 30, y: r.top + 8 }; }, rowSel(s));
          await page.mouse.move(box.x, box.y + 4); await page.mouse.move(box.x + 3, box.y + 5);
          await page.waitForTimeout(150);
          await lit(s, 'pointing at', rest);
        }
        await page.evaluate(q => document.querySelector(q).scrollIntoView({ block: 'center', behavior: 'instant' }), rowSel(bare));
        const b = await page.evaluate(q => { const r = document.querySelector(q + ' h3').getBoundingClientRect(); return { x: r.left + 30, y: r.top + 8 }; }, rowSel(bare));
        await page.mouse.move(b.x, b.y); await page.waitForTimeout(150);
        await gone('on a row with no links', rest);
        await page.evaluate(q => { const a = document.querySelector(q + ' h3 a'), all = [...document.querySelectorAll('a[href],button,input,select')].filter(e => e.offsetParent && e.tabIndex >= 0); all[all.indexOf(a) - 1].focus(); }, rowSel(most[1]));
        await page.mouse.move(4, 4);
        await page.keyboard.press('Tab'); await page.waitForTimeout(200);
        await lit(most[1], 'the keyboard on', rest);
        await page.evaluate(() => document.activeElement.blur()); await page.waitForTimeout(150);
        await gone('after the focus left', rest);
      }
      for (const s of [most[0], most[2]]) {
        const b = rowSel(s) + ' button[aria-expanded]';
        const read = () => page.evaluate(q => { const e = document.querySelector(q), box = e && document.getElementById(e.getAttribute('aria-controls')); const r = e && e.getBoundingClientRect();
          return { says: e ? e.textContent.trim() : '', open: e ? e.getAttribute('aria-expanded') : '', h: r ? r.height : 0, names: box && box.offsetParent ? [...box.querySelectorAll('a[href]')].map(a => [a.textContent, a.getAttribute('href'), a.getBoundingClientRect().height]) : [] }; }, b);
        const shut = await read();
        await page.click(b, { timeout: 4000 }).catch(() => {}); await page.waitForTimeout(150);
        const open = await read();
        const names = l => l.map(x => x.join(' ')).sort().join('|');
        ask(shut.open === 'false' && !shut.names.length && shut.says === 'Linked pieces: ' + near(s).length, `${s}: shut it says "${shut.says}", aria-expanded ${shut.open}`);
        ask(open.open === 'true' && names(open.names.map(x => x.slice(0, 2))) === names(near(s).map(x => [title[x], url[x]])), `${s}: a press opened ${open.names.length} of ${near(s).length} names`);
        if (phone) {
          ask(open.h >= 44 && open.names.every(x => x[2] >= 44), `${s}: a target under 44 px`);
          const titled = await page.evaluate(readTitled);
          ask(titled === near(s).join(' '), `${s}: with its names open the titles in the accent are ${titled || 'none'}`);
        }
        else if (s === most[0]) await whole('with the names open', false);
        await page.click(b, { timeout: 4000 }).catch(() => {}); await page.waitForTimeout(100);
        ask((await read()).open === 'false', `${s}: a second press did not shut the names`);
      }
      await answered(page);
      const q = await quiet(page, 900);
      sh.framesAfter += q.frames + q.canvas + (q.animations || 0);
    } catch (e) { sh.asked++; sh.wrong.push(String(e.message).split('\n')[0].slice(0, 180)); }
    out[shape.key] = sh;
    await ctx.close();
  }
  return out;
}

/* The runtime falsifications: a page made false at its source, on a copy of
   the tree served on its own port, measured exactly as the real page is. */
const FALSIFICATIONS = [
  { key: 'ext', page: 'about.html', what: 'the page loads an image from another origin',
    apply: h => h.replace('</body>', '<img src="https://not-this-origin.invalid/x.png" alt=""></body>') },
  { key: 'idle', page: 'about.html', what: 'a script requests a new frame on every frame after load',
    apply: h => h.replace('</body>', '<script>(function f(){requestAnimationFrame(f)})()</script></body>') },
  { key: 'idle', page: 'about.html', what: 'an animation that never ends starts three seconds in, with no frame requested and no canvas drawn',
    apply: h => h.replace('</body>', '<script>setTimeout(function(){document.body.animate([{opacity:1},{opacity:.9}],{duration:900,iterations:Infinity})},3200)</script></body>') },
  { key: 'keyboard', page: 'about.html', what: 'a stylesheet removes the focus ring from every element',
    apply: h => h.replace('</head>', '<style>*:focus,*:focus-visible{outline:none!important;box-shadow:none!important;border-bottom-width:0!important}</style></head>') },
  { key: 'keyboard', page: 'about.html', what: 'every control wears an outline all the time, so focus changes nothing',
    apply: h => h.replace('</head>', '<style>a,button,input,select,textarea,summary,[tabindex]{outline:2px solid #c00!important;box-shadow:none!important;border-bottom-width:0!important}</style></head>') },
  { key: 'print', page: 'index.html', what: 'under print media the figures may break across pages and the header stays pinned',
    apply: h => h.replace('</head>', '<style>@media print{figure,.spec,.plot{break-inside:auto!important;page-break-inside:auto!important}header.top{position:sticky!important;top:0;display:block!important}}</style></head>') },
  { key: 'motion', page: 'about.html', what: 'the site\'s name in the header turns under reduced motion',
    apply: h => h.replace('</head>', '<style>@keyframes neg-spin{to{transform:rotate(1turn)}}.brand{display:inline-block;animation:neg-spin 2s linear infinite!important}</style></head>') },
  { key: 'fit', page: 'about.html', what: 'a 900px block that no declaration allows',
    apply: h => h.replace('</body>', '<div style="width:900px;height:2px"></div></body>') },
  { key: 'chrome', page: 'positive-vs-normative.html', what: 'a block the build owns carries words the count would include',
    apply: h => h.replace('</body>', '<p id="__meta-negative">words the count must leave out</p></body>') },
  { key: 'descent', page: 'index.html', what: 'a script keeps requesting frames after the scroll has stopped',
    apply: h => h.replace('</body>', '<script>addEventListener("scroll",function(){(function f(){requestAnimationFrame(f)})()},{passive:true})</script></body>') },
  { key: 'theme', page: 'index.html', file: 'site.css', what: "the theme button's glow repeats",
    apply: s => s.replace('animation:tsel-glow 1.6s ease-in-out .5s 1}', 'animation:tsel-glow 1.6s ease-in-out .5s infinite}') },
  { key: 'theme', page: 'index.html', file: 'site.js', what: "the theme button's glow comes back on a second visit",
    apply: s => s.replace('try { first = !localStorage.getItem(SEEN);', 'try { first = true;') },
  { key: 'theme', page: 'index.html', file: 'site.css', what: 'the theme button glows for a reader who asked for less motion',
    apply: s => s.replace('@media (prefers-reduced-motion:reduce){.tsel::before{display:none}}', '') },
  { key: 'theme', page: 'index.html', what: 'something else on the page moves by itself on a first visit',
    apply: h => h.replace('</head>', '<style>@keyframes ng{50%{opacity:.6}}.brand{animation:ng 1.6s .9s 2 both}</style></head>') },
  { key: 'theme', page: 'index.html', what: 'a switch of theme starts a loop that keeps requesting frames',
    apply: h => h.replace('</body>', '<script>document.addEventListener("click",function(e){if(e.target.closest&&e.target.closest(".tsel"))(function f(){requestAnimationFrame(f)})()})</script></body>') },
  { key: 'figband', page: 'index.html', what: 'the value map is given a fixed width wider than its scene, so its frame scrolls sideways',
    apply: h => h.replace('</head>', '<style>.exhibit .fig-vm{overflow-x:auto!important}.exhibit .fig-vm .rl{min-width:1600px!important}</style></head>') },
  { key: 'figband', page: 'research.html', what: "the shelf's lifted figures are inset by 100px a side, so each frame loses 200px and the widest figures scroll",
    apply: h => h.replace('</head>', '<style>.stmt-list .spec{margin-inline:100px!important}</style></head>') },
  { key: 'descent', page: 'index.html', what: "the sphere's document payload swaps the documents of the Audit and Tax scenes, so the sphere faces the wrong one",
    apply: h => h.replace('"u":"flagged-in-hindsight.html"', '"u":"__swap__"').replace('"u":"would-you-sign.html"', '"u":"flagged-in-hindsight.html"').replace('"u":"__swap__"', '"u":"would-you-sign.html"') },
  { key: 'lens', page: 'index.html', what: 'a stylesheet stacks every beacon at the corner of the sphere\'s box, one over another',
    apply: h => h.replace('</head>', '<style>.bcn{transform:none!important}</style></head>') },
  { key: 'lens', page: 'index.html', what: 'a role chosen in the address starts a loop that keeps requesting frames after the sphere has turned',
    apply: h => h.replace('</body>', '<script>addEventListener("load",function(){if(document.documentElement.getAttribute("data-lens")!=="all")(function f(){requestAnimationFrame(f)})()})</script></body>') },
  { key: 'idle', page: 'index.html', what: 'choosing a role starts a loop that keeps requesting frames while the reader is idle',
    apply: h => h.replace('</body>', '<script>document.addEventListener("lenschange",function(){if(window.__spin)return;window.__spin=1;(function f(){requestAnimationFrame(f)})()})</script></body>') },
  { key: 'descent', page: 'index.html', what: 'the Tax role link points at the FP&A scene',
    apply: h => h.replace('href="#tax" data-role="tax"', 'href="#fpa" data-role="tax"') },
  { key: 'descent', page: 'index.html', what: 'the side locator carries the FP&A mark on its Tax entry, so it names the wrong role',
    apply: h => h.replace('data-rail="tax">Tax', 'data-rail="fpa">Tax') },
  { key: 'errors', page: 'index.html', file: 'home.js', what: 'a script error in the forest code, the fault of 21 December',
    apply: h => h.replace('function version(g, t, P, C, mask, lit) {', 'function version(g, t, P, C, mask, lit) { undefinedGround.y;') },
  { key: 'scenes', page: 'index.html', file: 'home.js', what: 'a script error in the forest code leaves the sky drawn and no tree',
    apply: h => h.replace('function version(g, t, P, C, mask, lit) {', 'function version(g, t, P, C, mask, lit) { undefinedGround.y;') },
  { key: 'scenes', page: 'index.html', file: 'home.js', what: 'the forest returns before drawing anything, with no error anywhere',
    apply: h => h.replace('sec.classList.add("worded");', 'return;') },
  { key: 'scenes', page: 'index.html', file: 'home.js', what: 'the mountain is drawn a fifth of a point too high, so trees that score under a cut-off stand over its line',
    apply: h => h.replace('t.top = Y(t.s);', 't.top = Y(t.s + 0.2);') },
  { key: 'scenes', page: 'index.html', what: "the tax zero's strokes are lost from the page, with no error anywhere",
    apply: h => h.replace(/<path id="z-up" d="[^"]*"/, '<path id="z-up" d=""') },
  { key: 'scenes', page: 'index.html', what: 'a stylesheet hides the globe',
    apply: h => h.replace('</head>', '<style>#atlasmini canvas{opacity:0!important}</style></head>') },
  { key: 'contrast', page: 'index.html', what: 'the reading labels over the forest are faded to 35% opacity',
    apply: h => h.replace('</head>', '<style>#audit .wd-t span{opacity:.35}</style></head>') },
  // beside the exemption for words cut to a 1px box: the same size of box, but
  // its words spill out of it and are drawn, so they must still be read
  { key: 'contrast', page: 'index.html', what: 'faint words over the forest spill from a box one pixel square, and are drawn',
    apply: h => h.replace('<div class="ex-head"><p class="ex-role">Audit</p>', '<div style="width:1px;height:1px;overflow:visible;white-space:nowrap;opacity:.25">faint words from a one pixel box</div><div class="ex-head"><p class="ex-role">Audit</p>') },
  { key: 'jump', page: 'index.html', what: 'the page scrolls smoothly to a role for a reader who asked for no motion',
    apply: h => h.replace('</head>', '<style>@media (prefers-reduced-motion:reduce){html{scroll-behavior:smooth!important}}</style></head>') },
  { key: 'hands', page: 'index.html', what: "changing a digit in the headline's trail changes nothing",
    apply: h => h.replace(/data-wrong="[^"]*"/, 'data-wrong="$2,512.20"') },
  { key: 'hands', page: 'index.html', file: 'home.js', what: 'a tree that is pointed at asks for a name nothing defines, and says nothing',
    apply: h => h.replace('return s > STD ? "over both', 'return s > CUT ? "over both') },
  { key: 'hands', page: 'index.html', what: 'the zero has no control, so it cannot be pulled apart',
    apply: h => h.replace('<input class="hand z-pull jsonly"', '<input class="hand z-gone jsonly"') },
  { key: 'hands', page: 'index.html', file: 'home.js', what: "the averages printed beside one product's steps are another product's",
    apply: h => h.replace('var r = rows[sel], v = [ratio(', 'var r = rows[0], v = [ratio(') },
  { key: 'held', page: 'index.html', file: 'site.js', what: "the speed of a throw is the last report's distance alone, so a mouse that reports twice as often throws half as hard",
    apply: s => s.replace('from = Math.max(p[0][0], end - 90);', 'from = p[n - 2][0]; end = from + 16;') },
  { key: 'held', page: 'index.html', file: 'site.js', what: 'a hand that rests before it lets go still throws',
    apply: s => s.replace('Math.max(0, now - last[0] - 35)', '0') },
  { key: 'held', page: 'index.html', file: 'site.js', what: 'the globe turns by the distance the hand goes, and the place taken hold of slips out from under it',
    apply: s => s.replace('if (a <= EDGE) return Math.asin(u);', 'if (a <= EDGE) return u;') },
  { key: 'held', page: 'index.html', file: 'site.js', what: 'the globe stops where the throw runs out, between two pieces',
    apply: s => s.replace('dy: a.dy, dp: a.dp, vy: a.vy', 'dy: a.dy + 0.06, dp: a.dp, vy: a.vy') },
  { key: 'held', page: 'index.html', file: 'site.js', what: 'a piece at a pole is faced as if the globe always stood the same way round, and stops beside the middle',
    apply: s => s.replace('pitch: Math.atan2(c[1], c[2] * Math.cos(y) - c[0] * Math.sin(y)) };', 'pitch: clamp(Math.atan2(c[1], h), -PITCH_MAX, PITCH_MAX) };') },
  { key: 'held', page: 'index.html', file: 'site.js', what: 'a throw runs past its piece and comes back to it',
    apply: s => s.replace('T: clamp(3 * on / v, SHORTEST, LONGEST)', 'T: 3') },
  { key: 'held', page: 'index.html', file: 'site.js', what: "with a role chosen the globe comes to rest on a piece that is not the role's",
    apply: s => s.replace('for (i = 0; i < docs.length; i++) {\n          if (lensLit && !lensLit[i]) continue;\n          for (n', 'for (i = 0; i < docs.length; i++) {\n          for (n') },
  { key: 'held', page: 'index.html', file: 'site.js', what: 'the name under the globe opens another piece than the one it names',
    apply: s => s.replace('pOpen.href = D.u;', 'pOpen.href = docs[(d + 1) % docs.length].u;') },
  { key: 'held', page: 'index.html', file: 'site.js', what: 'a throw travels for a reader who asked for less motion',
    apply: s => s.replace('if (reduced) {\n        yaw += a.dy;', 'if (false) {\n        yaw += a.dy;') },
  { key: 'held', page: 'index.html', file: 'site.js', what: 'the globe goes on asking for frames once it has come to rest',
    apply: s => s.replace('else { lastT = 0; if (!grip && !waits) rest(', 'else { kick(); if (!grip && !waits) rest(') },
  { key: 'held', page: 'index.html', file: 'site.js', what: 'passing over the roles on the way to something else spins the globe',
    apply: s => s.replace('else { preview = null; light(back.lens); go(back.d); }\n      }, 120);', 'else { preview = null; light(back.lens); go(back.d); }\n      }, 0);') },
  { key: 'held', page: 'index.html', file: 'site.css', what: 'the role pointed at and the role chosen both look lit',
    apply: s => s.replace('.picks:has(.pick:hover) .pick:not(:hover){background:none}', '.picks:has(.pick:hover) .pick:not(:hover){color:inherit}') },
  { key: 'held', page: 'index.html', file: 'site.js', what: 'the keyboard cannot reach the globe',
    apply: s => s.replace('knob.tabIndex = 0;', 'knob.tabIndex = -1;') },
  { key: 'held', page: 'index.html', file: 'site.css', what: 'a finger that means to scroll the page is caught by the globe',
    apply: s => s.split('touch-action:pan-y').join('touch-action:none') },
  { key: 'held', page: 'index.html', file: 'site.js', what: 'a finger cannot turn the globe on a phone',
    apply: s => s.replace('if (ax > 1.2 * ay) {', 'if (false) {') },
  { key: 'held', page: 'index.html', file: 'site.css', what: 'on a phone the globe stands under the list of roles, below the first screen',
    apply: s => s.replace('.home>.descent-globe{order:4;', '.home>.descent-globe{order:8;') },
  { key: 'lamp', page: 'index.html', file: 'site.js', what: 'the globe settles on a piece and no light answers',
    apply: s => s.replace('f.lit = true; strike(f.d);', 'f.lit = true;') },
  { key: 'lamp', page: 'index.html', file: 'site.js', what: 'the light comes up by itself when the page has loaded',
    apply: s => s.replace('\n    bootTeaser();\n', '\n    bootTeaser(); setTimeout(function () { strike(homeDoc); }, 1500);\n') },
  { key: 'lamp', page: 'index.html', file: 'site.js', what: 'the light comes up when a scroll alone has turned the globe',
    apply: s => s.replace('if (settled) { yaw = sYawT; pitch = sPitchT; sVy = sVp = 0; springOn = false; }', 'if (settled) { yaw = sYawT; pitch = sPitchT; sVy = sVp = 0; springOn = false; setTimeout(function () { strike(faced); }, 400); }') },
  { key: 'lamp', page: 'index.html', file: 'site.js', what: 'the light takes four seconds to die away',
    apply: s => s.replace('var LAMP_MS = 1300,', 'var LAMP_MS = 4000,') },
  { key: 'lamp', page: 'index.html', file: 'site.js', what: 'the light is out and the globe goes on being drawn',
    apply: s => s.replace('alone = true; paint(); alone = false;\n        if (lamp) burn();', 'alone = true; paint(); alone = false;\n        burn();') },
  { key: 'lamp', page: 'index.html', file: 'site.js', what: 'the light stops half way and stays on the picture',
    apply: s => s.replace('alone = true; paint(); alone = false;\n        if (lamp) burn();', 'alone = true; paint(); alone = false;\n        if (lamp && performance.now() - lamp.t < 700) burn();') },
  { key: 'lamp', page: 'index.html', file: 'site.js', what: 'a reader who asked for less motion is given the light',
    apply: s => s.replace('paint(); rest(d, how.say);\n        return;', 'strike(d); paint(); rest(d, how.say);\n        return;') },
  { key: 'gate', page: 'index.html', file: 'undersky.js', what: 'the opening beside the globe never shuts again',
    apply: s => s.replace('go.on = 0; point(-1); place2(); tell({ ajar: 0, still: still.matches }); }, 140)', 'go.on = 0; point(-1); place2(); }, 140)') },
  { key: 'gate', page: 'index.html', file: 'undersky.js', what: "the opening's link lies over the globe, and the hand can no longer take hold of it there",
    apply: s => s.replace("way.style.clipPath = 'path(", "way.title = 'path(") },
  { key: 'gate', page: 'index.html', file: 'undersky.js', what: "the opened gate is drawn over the globe's own face",
    apply: s => s.replace('if (globe() > 1) {', 'if (0) {') },
  { key: 'gate', page: 'index.html', file: 'undersky.js', what: 'the gate opens by itself when the page has loaded',
    apply: s => s.replace('born.to = 1;', 'born.to = 1; ajar.to = 1;') },
  { key: 'gate', page: 'index.html', file: 'undersky.js', what: "a part of the islands' page is fetched before anybody comes near the gate",
    apply: s => s.replace('root.ask = function', 'go = { on: 0 }; fetchAhead(); root.ask = function') },
  { key: 'gate', page: 'index.html', file: 'undersky.js', what: "the gate's gold lines run on behind the words",
    apply: s => s.replace('mix(quiet*(1.-min(door,1.)),1.,o)', 'mix(quiet*(1.-min(door,1.)),1.,max(o,min(door,1.)))') },
  { key: 'gate', page: 'index.html', file: 'undersky.js', what: 'the gate stays where it was when the page has been scrolled past it',
    apply: s => s.replace('Math.max(p ? (p[1] > -3 * p[2] && p[1] < seen.h + 3 * p[2] ? 1 : 0) : 1 - ramp(60, 330, seen.at < 0 ? scroll.x : seen.at), e)', '1').replace('mark("past", scrollY > 60)', 'mark("past", false)') },
  { key: 'gate', page: 'index.html', file: 'undersky.js', what: 'a reader who asked for less motion is taken through the moving passage',
    apply: s => s.replace('!gate || resting() || (scrollY > 60', '!gate || (scrollY > 60') },
  { key: 'gate', page: 'index.html', file: 'undersky.js', what: "the picture of the way does not go with the reader, and the islands' page stands empty until it has drawn",
    apply: s => s.replace('if (view) sessionStorage.setItem', 'if (0) sessionStorage.setItem') },
  { key: 'gate', page: 'index.html', file: 'undersky.js', what: 'a tablet turned half way down the page takes the small gate of the column for the wide one, and the ground loses its lines',
    apply: s => s.replace('if (!gate || lies.row || lies.w !== innerWidth || lies.h !== innerHeight)', 'if (!gate)') },
  { key: 'gate', page: 'index.html', file: 'undersky.js', what: 'without the graphics a press still fades the page and leaves it empty',
    apply: s => s.replace('{ none(); shutOff = true; gate = null; place2(); sky = null; }', '{ none(); ready = true; }') },
  { key: 'gate', page: 'index.html', file: 'isles.html', what: "the picture of the way stays on the islands' page for good",
    apply: h => h.replace('r.classList.remove("came");r.style.removeProperty("--view")', '') },
  { key: 'gate', page: 'index.html', file: 'undersky.js', what: 'the islands behind the gate stand a fifth closer together at the end of the way than on their own page, so a rock is gone from the picture when the page changes',
    apply: s => s.replace('b.near = 1;', 'b.near = 0.8;').replace('if (e >= 1) { b.f = land.f;', 'if (e >= 1) { b.near = 0.8; b.f = land.f;') },
  { key: 'gate', page: 'index.html', file: 'isles.js', what: "the gate has the cloud on the islands' page at another height than that page has it",
    apply: s => s.replace('7.9, 2.348]', '7.9, 2.25]') },
  { key: 'gate', page: 'index.html', file: 'undersky.js', what: 'a press on an island goes to the head of the page while the address names the island',
    apply: s => s.replace('tell({ ajar: 1, dive: 1, aim: i });', 'tell({ ajar: 1, dive: 1 });') },
  { key: 'gate', page: 'index.html', file: 'undersky.js', what: 'pointing at one island names the figure of another',
    apply: s => s.replace('n.classList.toggle("at", j === i);', 'n.classList.toggle("at", j === (i + 1) % 4);') },
  { key: 'gate', page: 'index.html', file: 'site.css', what: 'the opened gate makes the page scroll sideways',
    apply: h => h.replace('z-index:3;overflow:hidden;pointer-events:none}', 'z-index:3;pointer-events:none}') },
  { key: 'hands', page: 'index.html', what: "on a phone the headline's word opens its lines under the globe, where the reader does not see them",
    apply: h => h.replace('</head>', '<style>@media (max-width:47.49rem){.home .aw{order:5!important}}</style></head>') },
  { key: 'hands', page: 'index.html', what: 'weighting a side starts a loop that keeps asking for frames',
    apply: h => h.replace('</body>', '<script>document.addEventListener("click",function(e){if(e.target.closest(".pw-o"))(function f(){requestAnimationFrame(f)})()})</script></body>') },
  { key: 'worked', page: 'index.html', file: 'site.js', what: 'the scroll no longer works the drawings, and each stands on its answer from the start',
    apply: h => h.replace('f.asked = still.matches || printing || f.kept ? 1 : p;', 'f.asked = 1;') },
  { key: 'worked', page: 'index.html', file: 'home.js', what: 'the needle stops one dollar short of the start the page was written with',
    apply: h => h.replace('set(J - 2 - way(p) * (J - 2 - S));', 'set(J - 2 - way(p) * (J - 102 - S));') },
  { key: 'worked', page: 'index.html', file: 'site.js', what: 'a reader who asked for less motion is given the drawings half worked',
    apply: h => h.replace(/still\.matches \|\| printing/g, 'printing') },
  { key: 'worked', page: 'index.html', file: 'home.css', what: 'a word that has given way to another is left standing pale behind it',
    apply: h => h.replace('.word.off{opacity:0!important', '.word.off{opacity:.3!important') },
  { key: 'worked', page: 'index.html', file: 'site.js', what: 'a drawing starts to move while all of it is still below the window',
    apply: h => h.replace('H - r.height * (r.height > 0.7 * H ? 0.25 : 1 / 3)', 'H') },
  { key: 'worked', page: 'index.html', file: 'site.js', what: 'a drawing comes to its answer only as its top leaves the window',
    apply: h => h.replace('room = Math.max(phone.matches ? 188 : 132, val(f.room) || 0)', 'room = 40').replace('a - f.span * H', 'a - 1.4 * H') },
  { key: 'worked', page: 'index.html', file: 'site.js', what: 'a turn of the wheel throws each drawing to its new place in one step',
    apply: h => h.replace('QUICK = 34', 'QUICK = 3400') },
  { key: 'worked', page: 'index.html', file: 'site.js', what: 'each drawing drifts on for most of a second after the scroll has stopped',
    apply: h => h.replace('QUICK = 34, REST = 240', 'QUICK = 6, REST = 900') },
  { key: 'worked', page: 'index.html', file: 'site.js', what: 'a reader who jumps to a scene is left with its drawing half worked',
    apply: h => h.replace('still.matches || printing || f.kept ? 1 : p', 'still.matches || printing ? 1 : p') },
  { key: 'descent', page: 'index.html', file: 'site.js', what: 'a role link lands on a drawing that stands part of the way to its answer',
    apply: h => h.replace('still.matches || printing || f.kept ? 1 : p', 'still.matches || printing ? 1 : p') },
  { key: 'descent', page: 'index.html', file: 'site.js', what: 'the sphere on the first screen stays small when the reader comes back up to it',
    apply: h => h.replace('host.clientWidth);', 'host.getBoundingClientRect().width);') },
  { key: 'worked', page: 'index.html', file: 'home.js', what: 'the count drawn beside the skills stands inked, and scrolling never rules it across',
    apply: h => h.replace('t.style.setProperty("--p"', 't.style.setProperty("--unread"') },
  { key: 'worked', page: 'index.html', file: 'home.js', what: 'the two returns under the team work stand drawn, and scrolling never draws them across',
    apply: h => h.replace('fig.style.setProperty("--p"', 'fig.style.setProperty("--unread"') },
  { key: 'worked', page: 'index.html', file: 'home.js', what: 'whatever skill is pressed, the finding beside it stays the first one',
    apply: h => h.replace('rows[k].classList.toggle("on", k === key)', 'rows[k].classList.toggle("on", k === "five-shall-paragraphs")') },
  { key: 'hands', page: 'index.html', file: 'home.js', what: 'a skill is pressed and nothing beside it answers',
    apply: h => h.replace('if (row) Object.keys(rows)', 'if (false) Object.keys(rows)') },
  { key: 'papers', page: 'flagged-in-hindsight.html', what: "the paper forgets where the cut-off was left on Home",
    apply: h => h.replace("if(n&&n.set&&o&&o.take)o.take(n.set)", () => "if(n&&n.set&&o&&o.take)n=null") },
  { key: 'papers', page: 'flagged-in-hindsight.html', file: 'home.js', what: "Home sends the reader on without a word of how the drawing was set",
    apply: h => h.replace("set: sec.leave && sec.leave()", () => "set: null") },
  { key: 'papers', page: 'flagged-in-hindsight.html', what: "the wood comes a moment after the page it stands in",
    apply: h => h.replace("o.setAttribute(\"data-now\",\"\");", () => "") },
  { key: 'papers', page: 'flagged-in-hindsight.html', what: "the wood sets out from another place than it had on Home",
    apply: h => h.replace("x * (b.left - is[0]) + was[0] - b.left", () => "x * (b.left - is[0]) - b.left") },
  { key: 'papers', page: 'flagged-in-hindsight.html', what: "the strip that lists the sections pushes the wood down once it is drawn",
    apply: h => h.replace("{margin-bottom:45px}", () => "{}") },
  { key: 'papers', page: 'flagged-in-hindsight.html', what: "the opening words are grey over the lit trees",
    apply: h => h.replace("#audit .standfirst{color:var(--ink)", () => "#audit .standfirst{color:color-mix(in srgb,var(--ink) 34%,var(--wood-far))") },
  { key: 'papers', page: 'dollarama-desk.html', what: "the ring is taken across the surface and the sliders stay where they were",
    apply: h => h.replace("tg.value=k;sh.value=n;tg.dispatchEvent(new Event('input',{bubbles:true}));", () => "show({at:k,share:stops[n],values:values(stops[n])});") },
  { key: 'papers', page: 'dollarama-desk.html', what: "at the published share the surface prints the values of the next recorded one",
    apply: h => h.replace("return j<0?m.path.values[k]:m.grid.rows[k][j];})}}", () => "return m.grid.rows[k][j<0?12:j];})}}") },
  { key: 'papers', page: 'disappearing-exception.html', what: "the product chosen on Home is forgotten on the way",
    apply: h => h.replace("if (tiles[n.product]) show(n.product);", () => "") },
  { key: 'papers', page: 'would-you-sign.html', what: "the two errors stand in the tax case before the reader has marked it",
    apply: h => h.replace("<template id=\"nought-of\">", () => "<div id=\"nought-of\">") },
  { key: 'papers', page: 'would-you-sign.html', what: "the nought stays shut when the reader has marked the file",
    apply: h => h.replace("if(+pull.value===0)go.click();", () => "") },
  { key: 'papers', page: 'would-you-sign.html', what: "a reader who comes back to a marked file finds the nought shut",
    apply: h => h.replace("pull.value=now?0:100;", () => "pull.value=0;") },
  { key: 'papers', page: 'would-you-sign.html', what: "the nought opens by itself for a reader who asked for less motion",
    apply: h => h.replace("now=fresh&&!window.hand.still.matches", () => "now=fresh") },
  { key: 'state', page: 'disappearing-exception.html', what: 'a control takes nearly a second to change, with motion and without',
    apply: h => h.replace('</head>', '<style>a,button{transition:color .9s linear,background-color .9s linear,text-decoration-thickness .9s linear!important}</style></head>') },
  { key: 'state', page: 'dollarama-desk.html', what: 'running a scenario leaves an animation that never ends',
    apply: h => h.replace('</body>', '<script>document.getElementById("desk-tg").addEventListener("input",function(){document.body.animate([{opacity:1},{opacity:.99}],{duration:900,iterations:Infinity})})</script></body>') },
  { key: 'hands', page: 'index.html', file: 'home.js', what: 'the controls travel for a reader who asked for reduced motion',
    apply: h => h.replace(/if \(still\.matches\)/g, 'if (false)') },
  { key: 'idle', page: 'index.html', what: "a timer redraws a corner of the globe's canvas every tenth of a second without asking for a frame",
    apply: h => h.replace('</body>', '<script>setInterval(function(){var c=document.querySelector("#atlasmini canvas");if(c)c.getContext("2d").clearRect(0,0,1,1)},100)</script></body>') },
  { key: 'fit', page: 'index.html', what: 'a 400px wide element in the audit scene, which the page clips rather than scrolls',
    apply: h => h.replace('<div class="ex-head"><p class="ex-role">Audit</p>', '<div style="width:400px;height:2px;background:currentColor"></div><div class="ex-head"><p class="ex-role">Audit</p>') },
  { key: 'idle', page: 'resume.html', what: 'a second moving thing puts on the name of the one that may move',
    apply: h => h.replace('</main>', '<style>@keyframes second-thing{to{transform:rotate(1turn)}}</style><div class="undersky" data-substrate="alive"><span style="animation:second-thing 9s linear infinite"></span></div></main>') },
  { key: 'undersky', page: 'about.html', file: 'site.css', what: 'the ground behind the page is given forty parts of ink',
    apply: h => h.replace('.undersky.drawn{opacity:var(--undersky,0)}', '.undersky.drawn{opacity:.4}') },
  { key: 'undersky', page: 'about.html', file: 'undersky.js', what: 'the ground keeps its full ink behind what is read',
    apply: h => h.replace('return c*mix(quiet*(1.-min(door,1.)),1.,o)*', 'return c*') },
  { key: 'undersky', page: 'about.html', file: 'undersky.js', what: 'the ground goes on moving in a hidden tab',
    apply: h => h.replace('return !document.hidden && ', 'return ') },
  { key: 'undersky', page: 'about.html', file: 'undersky.js', what: 'the ground moves for a reader who asked for less motion',
    apply: h => h.replace(' && !resting() && share', ' && share') },
  { key: 'undersky', page: 'about.html', file: 'undersky.js', what: 'a second moving thing is put inside the one that may move',
    apply: h => h.replace('root.appendChild(c);', 'root.appendChild(c); root.appendChild(document.createElement("i")).animate([{ opacity: 0 }, { opacity: 1 }], { duration: 900, iterations: Infinity });') },
  { key: 'undersky', page: 'about.html', file: 'undersky.js', what: 'the page itself is asked for a frame for as long as it is open',
    apply: h => h.replace('root.appendChild(c);', 'root.appendChild(c); (function f() { requestAnimationFrame(f); })();') },
  { key: 'undersky', page: 'about.html', file: 'undersky.js', what: 'the ring of a press never dies away',
    apply: h => h.replace('now - q.t < 1700', 'now > q.t') },
  { key: 'undersky', page: 'about.html', file: 'undersky.js', what: 'the ground stays up after the pointer has stopped, and the drawing never goes back to its slow pace',
    apply: h => h.replace('high.to = 0; wake();', 'wake();') },
  { key: 'undersky', page: 'about.html', file: 'undersky.js', what: 'the ground stands completely still when nobody touches it',
    apply: h => h.replace('if (!going) timer = setTimeout(tick, REST);', 'if (!going) return;') },
  { key: 'undersky', page: 'about.html', file: 'undersky.js', what: 'a role that is chosen changes nothing on the ground',
    apply: h => h.replace('var i = pack.names.indexOf(set),', 'var i = has,') },
  { key: 'undersky', page: 'about.html', file: 'undersky.js', what: 'the ground is drawn by another projection than the one it is said to be in, equal in area, so its lines leave their levels',
    apply: h => h.replace('vec3 v=vec3(2.*p,1.-q)/(1.+q)', 'vec3 v=vec3(p*sqrt(max(0.,2.-q)),1.-q)') },
  { key: 'undersky', page: 'index.html', file: 'undersky.js', what: 'the ground stays where it was while the reader turns the globe, so it is no longer the far side of it',
    apply: h => h.replace('delete seen.again; stand(m.seen, !seen.on);', 'delete seen.again;') },
  { key: 'undersky', page: 'selected.html', file: 'undersky.js', what: 'a chosen role lights its lines, and the ground is not turned to bring them into the margins',
    apply: h => h.replace('if (j >= 0) turnTo(', 'if (j >= 0 && now) turnTo(') },
  { key: 'undersky', page: 'index.html', file: 'undersky.js', part: 'places', what: 'every star is drawn nine dots beside its piece',
    apply: h => h.replace('vec2 x=mid+vec2(v.x,-v.y)/(1.+v.z)*R;if(x.x<-20.', () => 'vec2 x=mid+vec2(v.x,-v.y)/(1.+v.z)*R+vec2(9.,0.);if(x.x<-20.') },
  { key: 'undersky', page: 'index.html', file: 'undersky.js', part: 'places', what: 'every star is filled, as if the reader had opened all the pieces',
    apply: h => h.replace('return [q[4], read[i] ? 1 : 0];', () => 'return [q[4], 1];') },
  { key: 'undersky', page: 'index.html', file: 'undersky.js', part: 'places', what: 'a star says the name of the piece after its own',
    apply: h => h.replace('s[6]; say.lastChild', () => 'PACK.stars[(m.star + 1) % PACK.stars.length][6]; say.lastChild') },
  { key: 'undersky', page: 'index.html', file: 'undersky.js', part: 'places', what: 'pointing at a role already sends a shooting star',
    apply: h => h.replace('if (host) document.addEventListener("click", role);', () => 'if (host) { document.addEventListener("click", role); document.addEventListener("pointerover", function (e) { if (e.target.closest("#lens a[data-role]")) fly(PACK.stars[0], null, [9, 9]); }); }') },
  { key: 'undersky', page: 'index.html', file: 'undersky.js', part: 'waits', what: 'one shooting star follows straight on another',
    apply: h => h.replace('{ streak = null; wait(now); }', () => '{ streak = null; }') },
  { key: 'undersky', page: 'index.html', file: 'undersky.js', part: 'waits', what: 'a second shooting star sets out before the first has ended',
    apply: h => h.replace('if (!streak && seen.stars && !busy', () => 'if ((!streak || now - streak.t > 200) && seen.stars && !busy') },
  { key: 'undersky', page: 'index.html', file: 'undersky.js', part: 'waits', what: 'a shooting star goes to a piece that the first does not link to',
    apply: h => h.replace('b: c[0][1],', () => 'b: (c[0][1] + 5) % stars.length,') },
  { key: 'undersky', page: 'index.html', file: 'undersky.js', part: 'seen', what: 'the shooting stars run on behind what is read',
    apply: h => h.replace('a=clear(allow(x))*al*much', () => 'a=al*much') },
  { key: 'undersky', page: 'index.html', file: 'undersky.js', part: 'seen', what: 'a shooting star has half as much ink again as a line may have',
    apply: h => h.replace('vec4(mix(tint,ink*base,tail)*a,a*mix(1.,base,tail))', () => 'vec4(mix(tint,ink*base*1.5,tail)*a,min(1.,a*mix(1.,base*1.5,tail)))') },
  { key: 'undersky', page: 'index.html', file: 'undersky.js', part: 'seen', what: 'a shooting star leaves the great circle between its two pieces',
    apply: h => h.replace('return turn*(sin((1.-t)*w)*a+sin(t*w)*b)/sin(w);', () => 'return turn*normalize(mix(a,b,t)+vec3(0.,.3*sin(3.1416*t),0.));') },
  { key: 'undersky', page: 'index.html', file: 'undersky.js', part: 'phone', what: 'the one a role sends goes straight up through the words under the globe',
    apply: h => h.replace('b = [(b - 0.216 * a[0] - 0.064 * e[0]) / 0.72, a[1]];', () => 'b = a;').replace('over(a, l) || over(b, l) ? "" : ', () => '') },
  { key: 'undersky', page: 'index.html', file: 'undersky.js', part: 'phone', what: 'the one a role sends takes four times as long',
    apply: h => h.replace('LASTS = 590', () => 'LASTS = 2360') },
  { key: 'undersky', page: 'index.html', file: 'undersky.js', part: 'still', what: 'a press on a star sends one for a reader who asked for less motion',
    apply: h => h.replace('if (resting() || !sky) return;\n    var me', () => 'if (!sky) return;\n    var me') },
  { key: 'inked', page: 'library.html', file: 'site.js', what: 'the lines under the rows never wait for the reader and stand whole as the page opens',
    apply: h => h.replace('(H - top - ends[i]) / (H * 0.34)', '1') },
  { key: 'inked', page: 'library.html', file: 'site.css', what: 'a reader who asked for less motion is left with the lines unfinished',
    apply: h => h.replace(/@media \(prefers-reduced-motion:reduce\)\{\s*\.stmt-list > li\[data-words\]::after\{background:var\(--accent\)\}\s*\}/, '') },
  { key: 'inked', page: 'about.html', file: 'site.css', what: 'on the Program row the print beside the short version lights the Tax pieces instead',
    apply: h => h.replace('.fpbeside[data-show="p"] .fpb-p', '.fpbeside[data-show="p"] .fpb-c') },
  { key: 'woven', page: 'library.html', file: 'site.js', what: 'the curves on Work are not drawn again when the list is put in another order',
    apply: h => h.replace('var list = new MutationObserver(queue)', 'var list = new MutationObserver(function () {})') },
  { key: 'woven', page: 'library.html', file: 'site.js', what: 'the row a hand points at names one piece fewer than it is linked with, and says nothing of it',
    apply: h => h.replace('" and " + (n - k) + " more"', '" and " + (n - k - 1) + " more"') },
  { key: 'woven', page: 'library.html', file: 'site.css', what: 'the rows a pointed row reaches keep their titles in ink, and only the curves say which they are',
    apply: h => h.replace('li.wv-at h3 a{color:var(--accent);', 'li.wv-at h3 a{') },
  { key: 'woven', page: 'library.html', file: 'site.js', what: 'on a phone the names open under a row and no row further down is marked',
    apply: h => h.replace('if (r && !wide.matches && (r.to.length || r.from.length)) {', 'if (false) {') },
  { key: 'woven', page: 'library.html', file: 'site.css', what: 'the small drawing of the row under the pointer goes on breathing for as long as the pointer lies there',
    apply: h => h + '\n@keyframes neg-breathe{50%{opacity:.6}}\nhtml.shelf-page .shelf .stmt-list > li:hover .sr-f .fp{animation:neg-breathe 1.2s ease-in-out infinite !important}\n' },
  { key: 'inked', page: 'selected.html', file: 'site.css', what: 'on the first plate each line is drawn out by the scroll, so a reader who stops sees it end short of its score',
    apply: h => h.replace('.pl-art .p1-run{', '.pl-art .p1-run{clip-path:inset(-9px calc(100% - 100%*clamp(0,(var(--p) - .12*var(--i))/.72,1)) -9px -2px);') },
  { key: 'inked', page: 'selected.html', file: 'site.css', what: 'on the plate of the two totals the crossing line swings to its slip as the page is scrolled, and stops at the wrong one',
    apply: h => h.replace('.pl-art .p4-x{', '.pl-art .p4-x{transform:scaleY(var(--p));') },
  { key: 'inked', page: 'selected.html', file: 'site.css', what: 'the plates are written inked and the scroll has nothing left to do to them',
    apply: h => h.replace('.pl{--t-ink:', '.pl{--p:1!important;--t-ink:') },
  { key: 'isles', page: 'isles.html', file: 'isles.js', what: 'the cloud goes on being drawn under the cloud, where nothing moves',
    apply: h => h.replace('var airy = !still.matches && s < G.cloud + H * .6;', 'var airy = !still.matches;') },
  { key: 'isles', page: 'isles.html', file: 'isles.js', what: 'the cloud moves for a reader who asked for less motion',
    apply: h => h.replace('var airy = !still.matches && s <', 'var airy = s <') },
  { key: 'isles', page: 'isles.html', file: 'isles.js', what: 'the islands go on being drawn in a tab nobody is looking at',
    apply: h => h.replace('if (document.hidden || !made) return;', 'if (!made) return;') },
  { key: 'isles', page: 'isles.html', file: 'isles.js', what: 'the cloud is drawn as fast as the screen allows',
    apply: h => h.replace('rest = setTimeout(ask, 80)', 'rest = setTimeout(ask, 0)') },
  { key: 'isles', page: 'isles.html', file: 'isles.js', what: 'a chip that cannot keep up is asked for every dot all the same',
    apply: h => h.replace('if (half > 21 && Q > .5)', 'if (half > 2100 && Q > .5)') },
  { key: 'isles', page: 'isles.html', file: 'isles.js', what: 'the right arrow key turns two islands on',
    apply: h => h.replace('(e.key === "ArrowRight" ? 1 : -1)', '(e.key === "ArrowRight" ? 2 : -1)') },
  { key: 'isles', page: 'isles.html', file: 'isles.js', what: 'in the walk the camera goes on sinking while the ring turns',
    apply: h => h.replace('b <= 0 ? hold :', 'b <= 0 ? hold + (p - hold) * .2 :') },
  { key: 'isles', page: 'isles.html', file: 'isles.js', what: 'the walk passes the first claim again and never comes to the last',
    apply: h => h.replace('walked = still.matches ? Math.round(w.n) : w.n;', 'walked = Math.min(2, still.matches ? Math.round(w.n) : w.n);') },
  { key: 'isles', page: 'isles.html', file: 'isles.css', what: 'the islands are wider than a phone',
    apply: h => h + '\n.hero{min-width:470px}\n' },
  { key: 'isles', page: 'isles.html', file: 'index.html', what: 'Home fetches the islands before anybody asks for them',
    apply: h => h.replace('</head>', '<link rel="prefetch" href="isles.js"></head>') },
  { key: 'isles', page: 'isles.html', file: 'index.html', what: "a scene's link opens another scene's island",
    apply: h => h.replace('href="isles.html#isle-data"', 'href="isles.html#isle-tax"') },
  { key: 'admin', page: 'admin.html', what: "a syntax error in the editor's script",
    apply: h => h.replace('"use strict";', '"use strict"; this is not javascript;') },
  { key: 'admin', page: 'admin.html', what: 'the editor links a stylesheet that does not exist',
    apply: h => h.replace('href="site.css"', 'href="site-editor.css"') },
  { key: 'admin', page: 'admin.html', what: "the editor writes the token to long-term storage beside the repository",
    apply: h => h.replace('{ owner: cfg.owner, repo: cfg.repo, branch: cfg.branch }', '{ owner: cfg.owner, repo: cfg.repo, branch: cfg.branch, token: cfg.token }') },
];
const SW_FALSIFICATIONS = [
  { what: 'the new worker neither carries the saved copy across nor syncs it, so a publish empties it',
    mutate: copy => {
      const bp = path.join(copy, 'build', 'build_site.py');
      let src = fs.readFileSync(bp, 'utf8');
      const a = '    await migrate();\n', b = '    if (await c.match(MANIFEST)) await sync(broadcast, false);\n';
      if (!src.includes(a) || !src.includes(b)) throw new Error('the worker template has moved; the offline falsification cannot be applied');
      fs.writeFileSync(bp, src.replace(a, '').replace(b, ''));
    } },
  { what: 'the worker stores the editor like any other page, so a visit leaves it in the cache',
    mutate: copy => {
      const bp = path.join(copy, 'build', 'build_site.py');
      const src = fs.readFileSync(bp, 'utf8');
      const a = 'const NEVER_STORED = ["admin.html"];';
      if (!src.includes(a)) throw new Error('the worker template has moved; the editor falsification cannot be applied');
      fs.writeFileSync(bp, src.replace(a, 'const NEVER_STORED = [];'));
    } },
];

/* ------------------------------------------------------------ grading --
   One rule per measure for one page's record: true when it holds, false
   when it fails, null when the record has no such measurement. For the
   measures the register already prints (build/claims.py page_ok) the rule
   is that one, with the canvas calls this audit now also counts; the rest
   are the rules for the measures it does not print yet. */
const SHAPES_OK = (r, f) => ['wide', 'phone'].every(k => r[k] && f(r[k]));
function grade(key, r, page, declared) {
  if (r === undefined || r === null) return null;
  const decl = declared || [];
  switch (key) {
    case 'ext': return r.external === 0;
    case 'idle': return r.frames === 0 && (r.canvas || 0) === 0 && (r.animations || 0) === 0
      && [r.lenses, r.lensesCanvas, r.lensesAnimations].every(o => Object.values(o || {}).every(v => v === 0));
    case 'errors': return r === 0;
    case 'keyboard': return (r.noRing || 0) === 0;
    case 'print': return !r.stickyLeft && !r.hidden && !r.figuresBreakable;
    case 'motion': return (r.animations || 0) === 0;
    // a page declared wider than 320px must still need the exception
    case 'fit': return decl.includes(page) ? !!r.overflow : !r.overflow;
    case 'chrome': return r.a === r.b;
    case 'descent': return SHAPES_OK(r, sh => sh.rows > 0 && sh.links === sh.rows && sh.aimed === sh.rows && sh.faced === sh.rows && sh.answered === sh.rows
      && (sh.sphere || []).length === 2 && sh.sphere[0] !== 'none' && sh.sphere[0] === sh.sphere[1]
      && sh.framesAfter === 0 && (sh.canvasAfter || 0) === 0 && sh.framesAtTop === 0 && (sh.canvasAtTop || 0) === 0);
    case 'figband': return (r.viewports || []).length > 0 && r.viewports.every(v => v.frames > 0 && v.whole === v.frames);
    case 'lens': return r.roles > 0 && (r.widths || []).length > 0 && r.placed === r.expected && r.overlap === 0
      && r.outside === 0 && r.wider === 0 && r.framesAfter === 0 && (r.canvasAfter || 0) === 0;
    // one glow on a first visit, two seconds at the most, and never again
    case 'theme': return r.options === 2 && r.pressed === 1 && r.moved === 0
      && !!r.glow && r.glow.runs === 1 && r.glow.ms > 0 && r.glow.ms <= 2000 && r.again === 0 && r.reduced === 0
      && !!r.switched && r.framesAfterSwitch === 0 && !!r.focusRing;
    case 'hands': return ['wide', 'phone', 'reduced'].every(k => r[k] && r[k].controls > 0 && r[k].done === r[k].controls && r[k].framesAfter === 0)
      && r.reduced.frames === 0;
    case 'held': return !r.err && r.errors === 0 && r.asked > 90 && r.grip <= 2 && r.thrown === 20 && r.back === 0 && r.same === 4 && r.rested === 3
      && r.reduced === 4 && r.between <= 1 && r.framesReduced === 0 && r.reached === true && r.keys === 4 && r.opened === true
      && ['passing', 'pointed', 'left', 'keyed'].every(k => r.role[k] === true)
      && r.frames === 0 && r.canvas === 0 && r.animations === 0 && r.cost.frames > 60 && r.cost.middle < 8
      && Math.abs(r.finger.up - r.finger.beside) <= 1 && r.finger.up > 150 && r.finger.upTurned === 0 && r.finger.leanTurned === 0 && r.finger.leanScroll > 100
      && r.finger.over === 0 && r.finger.overTurned > 0.2 && r.finger.overOff < 0.008 && r.finger.role === true && r.finger.frames === 0
      && r.first.length === 2 && r.first.every(f => f[0] >= 0.94 * [390, 360][r.first.indexOf(f)] && f[2] <= f[3] && f[4]);
    // a stretch of drawing while the globe stands: under .4 s is the page settling, over it is the light
    case 'lamp': return !r.err && r.errors === 0 && r.acts === 5 && r.lit === r.acts && r.longest <= 1500
      && r.load <= 400 && r.scroll <= 400 && r.reduced <= 400 && r.shown.length === 2 && r.shown.every(n => n >= 400)
      && r.same.length === 2 && r.same.every(n => n <= 40) && r.over.length === 2 && r.over.every(n => n <= 40)
      && r.frames === 0 && r.canvas === 0;
    case 'gate': return !r.err && r.errors === 0 && r.up === r.sizes && r.read <= 0.054 && r.face <= 0.02 && r.touch === 36 * 2 * r.sizes && r.words >= 4.5
      && ['opens', 'shuts'].every(k => r[k].length === r.sizes && r[k].every(v => v <= 2000)) && r.wider.length === r.sizes && r.wider.every(v => v >= 1.8) && r.sideways <= 0
      && r.rests === r.sizes && r.gone === r.sizes && r.early === 0 && r.fetched > 0 && r.frames === 0 && r.canvas === 0 && r.others === 0 && r.printed === 0
      && r.way.ms <= 2600 && r.way.came === true && r.way.left <= 8000 && r.way.kept === false && r.way.back === true && SEAM.every((q, n) => r.way.seam[n] <= q)
      && r.names.length === r.sizes && r.names[0] === ROLES().length && !!r.isle && r.isle.says === 'Audit \u22121.95' && r.isle.url === '#isle-audit' && r.isle.front === 1 && r.isle.words === true && r.isle.ms <= 2600 && SEAM.every((q, n) => r.isle.seam[n] <= q)
      && r.key.stays === true && r.key.opens <= 2000 && r.key.ms <= 2600 && r.key.low === true
      && r.less.alone === 0 && r.less.open === 1 && r.less.drawn <= 2 && r.less.shut === 0 && r.less.ms <= 1500 && r.less.came === false
      && r.phone.gate === 1 && r.phone.drawn === true && r.phone.read <= 0.054 && r.phone.way === false && r.phone.words === true && r.phone.wide <= 0 && r.phone.ms <= 2600 && r.phone.came === true && r.phone.isles === 1
      && ['tablet', 'words', 'from', 'again', 'large'].every(k => (r.turned || {})[k] === true) && !!r.bare && r.bare.way === false && r.bare.ground === true && r.bare.ms <= 2000 && r.bare.faded === '1' && r.less.many <= 2;
    case 'worked': return ['wide', 'phone', 'reduced'].every(k => r[k] && r[k].drawings > 0 && r[k].framesAfter === 0
      && ['asked', 'changed', 'answered', 'back', 'jumped'].every(q => r[k][q] === r[k].drawings)
      && (k === 'reduced' || (r[k].large > 0 && ['begun', 'whole', 'settled', 'clear'].every(q => r[k][q] === r[k].large))));
    case 'undersky': return !r.err && r.many === 1 && r.parts === 'canvas' && r.words === 0 && !!r.quietly && !!r.behind
      && r.quiet > 0 && r.quiet <= 0.05 && r.wide >= r.quiet && r.wide <= 0.2 && r.ink > 0 && r.ink <= r.wide + 0.004
      && r.places > 100 && r.read <= r.quiet + 0.004 && r.tone <= 0.05 && r.frames === 0 && r.canvas === 0 && r.others === 0 && r.moved > 0.004
      && r.follows >= 0.97 && (r.look === 'print' ? r.turned < 0.1 : r.turned > 8 && r.left < 0.75) && r.fourth >= 0.97 && r.tide > 38 && r.tide < 42 && r.pace > 8 && r.pace < 17
      && ['scroll', 'pointer', 'press', 'role'].every(k => (r.answers || {})[k] === true && (r.settles || {})[k] === true)
      && r.cost < 2 && r.draw < 2 && r.printed === false && r.hidden === 0 && r.still === true && r.true >= 0.97
      && (r.look === 'weave' || (!!r.stars && r.stars.good === true));
    case 'isles': return r.errors === 0 && r.failed === 0 && r.external === 0 && r.up === true && r.words === true
      && r.above > 0 && r.above <= 28 && r.below === 0 && r.unseen === 0 && r.reduced === 0 && r.turned === ROLES().length
      && r.dots[0] < 0.85 && r.dots[1] >= 0.499 && r.dots[1] < 0.55 && ['printed', 'plain', 'undrawn', 'links', 'led'].every(k => r[k] === ROLES().length)
      && r.wide.length === 2 && r.wide.every(w => w === 0) && r.early === 0
      && r.walk.length === 2 && r.walk.every(w => w.seen === ROLES().length && w.jump <= 4.01 && w.turn > 0 && w.turn <= 0.03 && w.wrong === 0 && w.moves === 0 && w.back === true);
    case 'admin': return r.errors === 0 && r.failed === 0 && r.external === 0 && r.idleFrames === 0 && r.tabs > 0 && r.switched === r.tabs
      && r.threwUnconnected === 0 && r.themeSwitched && r.themeStored && r.cfgSaved && r.tokenInSession && !r.tokenInLocal
      && r.pieces > 0 && r.rows === r.pieces && r.searched === r.searchExpected && r.editorOpened && r.editEnabledPublish
      && r.promptShown && r.forgotten && r.guardHeld && r.files > 0 && r.files === r.filesExpected && r.siteFields > 0
      && r.writes === 0 && !r.overflow;
    case 'scenes': {
      const at = ['wide.dark', 'wide.light', 'phone.light', 'phone.dark'];
      return at.every(k => r[k] && r[k].theme === k.split('.')[1] && DRAWINGS.every(d => {
        const x = r[k][d.key];
        return x && x.present && x.edges >= MIN_DETAIL && (d.key !== 'forest' || (x.marked > 0 && x.trees === x.marked
          && x.tips > 0 && x.tips === x.tipsWanted && x.over > 0 && x.over === x.overWanted
          && x.overLow > x.over && x.overLow === x.overLowWanted));
      }));
    }
    case 'contrast': return ['wide.dark', 'wide.light', 'phone.light', 'phone.dark'].every(k => r[k] && r[k].lines > 0 && r[k].below === 0);
    case 'papers': return ['wide', 'phone', 'reduced'].every(k => { const s = r[k] || {};
      return s.frames === 0 && s.canvas === 0 && s.animations === 0 && s.sideways <= 0
        && (page === 'would-you-sign.html' ? s.sealed === true && s.whole === (k === 'reduced' ? 1 : 0) && s.open === 1 && s.again === 1 && s.halves === '+$450 \u2212$450'
          : s.same === true && (k === 'reduced' || (s.via === true && s.up === true && s.pushed !== null && s.pushed <= 1 && (page === 'disappearing-exception.html' || (s.off !== null && s.off <= 2)))))
        && (page !== 'flagged-in-hindsight.html' || k === 'reduced' || (s.lines > 60 && s.words >= MIN_CONTRAST))
        && (page !== 'dollarama-desk.html' || (s.stops === s.asked && s.right === s.stops && s.both === true && s.under <= 34))
        && (page !== 'disappearing-exception.html' || s.total === true); });
    case 'state': return r.controls > 0 && r.inTime === r.controls && r.instant === r.controls && r.same === r.controls
      && r.marks > 0 && r.lit === r.marks && r.letGo === r.marks && r.litReduced === 0
      && r.frames === 0 && r.canvas === 0 && r.animations === 0;
    case 'inked': return ['wide', 'phone', 'reduced'].every(k => r[k] && r[k].asked > 0 && r[k].held === r[k].asked && r[k].framesAfter === 0);
    case 'woven': return ['wide', 'phone', 'reduced'].every(k => r[k] && r[k].asked > 0 && r[k].held === r[k].asked && r[k].framesAfter === 0);
    case 'jump': return SHAPES_OK(r, sh => sh.stops > 0 && sh.jumped === sh.stops && sh.landed === sh.stops && sh.between === 0
      && sh.animations === 0 && sh.framesAfter === 0 && sh.canvasAfter === 0);
  }
  return null;
}
/* how far the two pictures at the gate may be apart: on the whole, in the worst tenth of their cells, and in the worst patch */
const SEAM = [0.03, 0.07, 0.12];
const GRADED = ['papers', 'ext', 'idle', 'errors', 'keyboard', 'print', 'motion', 'fit', 'chrome', 'descent', 'figband', 'lens', 'theme', 'hands', 'held', 'lamp', 'gate', 'worked', 'undersky', 'admin', 'isles', 'scenes', 'contrast', 'jump', 'state', 'inked', 'woven'];

function offlineOk(off) {
  const ed = (off || {}).editor || {};
  return !!off && off.before > 0 && off.after >= off.before && off.refreshed === true && ed.stored === false && ed.fresh === true;
}

/* Grades the records of the pages named; prints each failure with what was
   recorded, and returns how many failed. */
function report(pages, names, offline, shell) {
  const declared = (readJSON(path.join(ROOT, 'content', 'declared.json'), {}).overflow) || [];
  let failed = 0, held = 0;
  for (const nm of names) {
    const rec = pages[nm] || {};
    for (const k of GRADED) {
      if (k === 'chrome' && (shell || []).includes(nm)) continue;   // the shell is the chrome
      const ok = grade(k, k === 'errors' ? rec.errors : rec[k], nm, declared);
      if (ok === null) continue;
      if (ok) { held++; continue; }
      failed++;
      const what = k === 'errors' ? { errors: rec.errors, text: rec.errorText } : rec[k];
      console.log(`FAILED ${k} on ${nm}: ${JSON.stringify(what).slice(0, 900)}`);
    }
  }
  if (offline !== undefined) {
    if (offline && offlineOk(offline)) held++;
    else if (offline) { failed++; console.log('FAILED offline: ' + JSON.stringify(offline)); }
  }
  console.log(`graded ${names.length} page records: ${held} measures held, ${failed} failed`);
  return failed;
}

/* A falsification is planted whole or not at all: one that makes two changes,
   of which one no longer finds its place, tests less than it says. */
function whole(c, text) {
  const replace = String.prototype.replace, lost = [];
  String.prototype.replace = function (x, y) {
    const s = String(this), found = typeof x === 'string' ? s.includes(x) : s.search(x) > -1;
    if (!found) lost.push(String(x).slice(0, 80));
    return replace.call(s, x, y);
  };
  let out;
  try { out = c.apply(text); } finally { String.prototype.replace = replace; }
  if (lost.length) throw new Error('falsification ' + c.key + ' (' + c.what + ') no longer finds ' + lost.join(' and '));
  return out;
}

async function falsify(dig) {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'falsify-'));
  const copy = path.join(tmp, 'site');
  copyTree(ROOT, copy);
  const cases = [];
  const server = serve(copy);
  const port = await listen(server, 0);
  const base = 'http://127.0.0.1:' + port;
  const browser = await chromium.launch(LAUNCH);
  const declared = (readJSON(path.join(ROOT, 'content', 'declared.json'), {}).overflow) || [];
  let chosen = FALSIFICATIONS.filter(c => !CASES || CASES.includes(c.key) || CASES.includes(c.page));
  if (PART) chosen = chosen.filter((c, i) => i % PART[1] === PART[0] - 1);
  // --from N begins with the Nth case and comes round to the ones before it, so
  // that what an earlier run did not reach is seen first; the record keeps the order
  if (FROM > 0 && FROM < chosen.length) chosen.push(...chosen.splice(0, FROM));
  let missed = 0;
  try {
    for (const c of chosen) {
      // one falsification at a time on its file, restored afterwards, so two
      // falsifications of the same page do not measure each other; only the
      // measure the falsification is about is taken
      const fp = path.join(copy, c.file || c.page);
      const orig = fs.readFileSync(fp, 'utf8');
      const mutated = whole(c, orig);
      if (mutated === orig) throw new Error('falsification ' + c.key + ' changed nothing in ' + (c.file || c.page));
      fs.writeFileSync(fp, mutated);
      let rec;
      try { rec = await measurePage(browser, base, c.page, dig.shell.includes(c.page), [c.key]); }
      finally { fs.writeFileSync(fp, orig); }
      const ok = grade(c.key, rec[c.key], c.page, declared);
      if (ok !== false) missed++;
      cases.push({ key: c.key, page: c.page, what: c.what, rec: { [c.key]: rec[c.key] } });
      process.stdout.write(`${ok === false ? 'caught' : 'MISSED'} ${c.key} on ${c.page} (${c.what}): ${JSON.stringify(rec[c.key]).slice(0, 600)}\n`);
    }
  } finally {
    await browser.close();
    await new Promise(r => server.close(r));
    fs.rmSync(tmp, { recursive: true, force: true });
  }
  cases.sort((a, b) => FALSIFICATIONS.findIndex(c => c.key === a.key && c.what === a.what) - FALSIFICATIONS.findIndex(c => c.key === b.key && c.what === b.what));
  if (!NO_OFFLINE && (!CASES || CASES.includes('offline')) && (!PART || PART[0] === PART[1])) {
    for (const sw of SW_FALSIFICATIONS) {
      const r = await measureOffline(port, sw.mutate);
      cases.push({ key: 'offline', page: 'sw.js', what: sw.what, rec: r });
      if (offlineOk(r)) missed++;
      process.stdout.write(`${offlineOk(r) ? 'MISSED' : 'caught'} offline: ${r.before} held before, ${r.after} after, the editor ${r.editor && r.editor.stored ? 'stored' : 'not stored'}, ${r.editor && r.editor.fresh ? 'fresh' : 'stale'}\n`);
    }
  }
  if (PART) {
    const to = path.join(ROOT, 'content', `falsified-${PART[0]}-of-${PART[1]}.json`);
    fs.writeFileSync(to, JSON.stringify({ code: dig.runtime_code, cases }, null, 1) + '\n');
    console.log(`falsified ${cases.length} runtime claims (part ${PART[0]} of ${PART[1]}); ${cases.length - missed} caught, ${missed} missed; written to ${to}`);
  } else if (CASES) {
    // a partial run is not the record: the record holds every falsification
    // measured against one state of the code, or it would claim more than it did
    console.log(`falsified ${cases.length} runtime claims (only ${CASES.join(', ')}); ${cases.length - missed} caught, ${missed} missed; content/negatives.json left as it was`);
  } else {
    const neg = readJSON(NEG_PATH, {});
    neg.runtime = {
      meta: { tool: 'build/audit.js --falsify', date: new Date().toISOString().slice(0, 10),
              commit: git(['rev-parse', '--short', 'HEAD']) || 'unknown', code: dig.runtime_code },
      cases,
    };
    if (!neg.note) neg.note = 'Written by build/negatives.py and build/audit.js --falsify: for each check and each runtime claim, a falsification and what caught it.';
    fs.writeFileSync(NEG_PATH, JSON.stringify(neg, null, 1) + '\n');
    console.log(`falsified ${cases.length} runtime claims; ${cases.length - missed} caught, ${missed} missed; the register grades them by the rule it grades the pages by`);
  }
  return missed;
}

/* The parts of one run as the record: every falsification once, all against the
   code as it stands, in the order of the list. Anything short of that is refused. */
function join(dig) {
  const parts = JOIN.map(f => readJSON(f, {})), got = parts.flatMap(p => p.cases || []);
  const wrong = parts.filter(p => p.code !== dig.runtime_code).length;
  if (wrong) throw new Error(wrong + ' of ' + parts.length + ' parts were run against other code');
  const declared = (readJSON(path.join(ROOT, 'content', 'declared.json'), {}).overflow) || [], cases = [];
  let missed = 0;
  for (const c of FALSIFICATIONS.concat(SW_FALSIFICATIONS.map(w => ({ key: 'offline', page: 'sw.js', what: w.what })))) {
    const mine = got.filter(g => g.key === c.key && g.page === c.page && g.what === c.what);
    if (mine.length !== 1) throw new Error(c.key + ' (' + c.what + ') was run ' + mine.length + ' times');
    const held = c.key === 'offline' ? offlineOk(mine[0].rec) : grade(c.key, mine[0].rec[c.key], c.page, declared) !== false;
    if (held) { missed++; console.log(`MISSED ${c.key} on ${c.page} (${c.what})`); }
    cases.push(mine[0]);
  }
  if (got.length !== cases.length) throw new Error((got.length - cases.length) + ' cases in the parts are not in the list');
  const neg = readJSON(NEG_PATH, {});
  neg.runtime = {
    meta: { tool: 'build/audit.js --falsify', date: new Date().toISOString().slice(0, 10),
            commit: git(['rev-parse', '--short', 'HEAD']) || 'unknown', code: dig.runtime_code },
    cases,
  };
  fs.writeFileSync(NEG_PATH, JSON.stringify(neg, null, 1) + '\n');
  console.log(`falsified ${cases.length} runtime claims in ${parts.length} parts; ${cases.length - missed} caught, ${missed} missed; the register grades them by the rule it grades the pages by`);
  return missed;
}

async function main() {
  const t0 = Date.now();
  const dig = digests();
  if (JOIN) return join(dig) ? 1 : 0;
  if (FALSIFY) return (await falsify(dig)) ? 1 : 0;
  const audit = readJSON(OUT_PATH, {});
  const pages = audit.pages || {};
  const names = Object.keys(dig.pages);
  if (GRADE_ONLY) {
    const current = names.filter(nm => pages[nm] && pages[nm].inputs === dig.pages[nm]);
    const stale = names.filter(nm => !current.includes(nm));
    if (stale.length) console.log(`NOT MEASURED for these inputs: ${stale.length} page(s): ${stale.slice(0, 12).join(', ')}${stale.length > 12 ? ', ...' : ''}`);
    const off = audit.offline && audit.offline.inputs === dig.sw ? audit.offline : null;
    if (!off && !NO_OFFLINE) console.log('NOT MEASURED for these inputs: the offline copy');
    const failed = report(pages, current, off || undefined, dig.shell);
    return failed || stale.length || (!off && !NO_OFFLINE) ? 1 : 0;
  }
  const stale = names.filter(nm => ALL || (ONLY && ONLY.includes(nm)) || !pages[nm] || pages[nm].inputs !== dig.pages[nm]);
  const server = serve(ROOT);
  const port = await listen(server, 0);
  const base = 'http://127.0.0.1:' + port;
  const browser = await chromium.launch(LAUNCH);
  const version = browser.version();
  let done = 0;
  try {
    for (const nm of stale) {
      const rec = await measurePage(browser, base, nm, dig.shell.includes(nm));
      rec.inputs = dig.pages[nm];
      rec.measured = new Date().toISOString().slice(0, 10);
      pages[nm] = rec;
      done++;
      process.stdout.write(`measured ${nm}: ${rec.ext.requests} requests, ${rec.ext.external} external, ${rec.idle.frames} idle frames, ${rec.idle.canvas || 0} idle canvas calls, ${rec.idle.animations || 0} running animations, ${rec.errors || 0} errors, fit ${rec.fit.overflow ? 'no' : 'yes'}` +
        (rec.keyboard ? `, ${rec.keyboard.stops} stops, ${rec.keyboard.noRing} without a ring` : '') + '\n');
    }
  } finally {
    await browser.close();
    await new Promise(r => server.close(r));
  }
  // records for pages that no longer exist leave
  for (const nm of Object.keys(pages)) if (!names.includes(nm)) delete pages[nm];

  let offline = audit.offline || null;
  const offlineStale = !offline || offline.inputs !== dig.sw;
  let offlineRan = false;
  if (!NO_OFFLINE && !ONLY && (ALL || offlineStale)) {
    const r = await measureOffline(port);
    offline = Object.assign(r, { inputs: dig.sw, measured: new Date().toISOString().slice(0, 10) });
    offlineRan = true;
    process.stdout.write(`offline: ${r.before} files held before a publish, ${r.after} after, the changed page ${r.refreshed ? 'refreshed' : 'not refreshed'}; the editor ${r.editor && r.editor.stored === false ? 'held in no cache' : 'stored'}, ${r.editor && r.editor.fresh ? 'fresh after the publish' : 'stale'}\n`);
  }

  const out = {
    note: 'Written by build/audit.js: what a headless browser measured on each page, with the fingerprint of the inputs it measured. The register on the controls page prints these results; a page whose inputs moved since is not yet measured for that build. meta.runs is appended by build/claims.py --record-run on every publish.',
    meta: Object.assign({}, audit.meta || {}, { tool: 'build/audit.js', browser: 'Chromium ' + version, date: new Date().toISOString().slice(0, 10), commit: git(['rev-parse', '--short', 'HEAD']) || 'unknown' }),
    pages: Object.fromEntries(Object.keys(pages).sort().map(k => [k, pages[k]])),
    offline,
  };
  fs.writeFileSync(OUT_PATH, JSON.stringify(out, null, 1) + '\n');
  const total = names.length;
  const ext = Object.values(pages).reduce((a, r) => a + (r.ext ? r.ext.external : 0), 0);
  const idle = Object.values(pages).reduce((a, r) => a + (r.idle ? r.idle.frames : 0), 0);
  const overflow = Object.entries(pages).filter(([, r]) => r.fit && r.fit.overflow).map(([k]) => k);
  console.log(`audited ${done} of ${total} pages (${total - done} kept from the record); ${ext} external requests, ${idle} idle frames over all; ` +
              `${overflow.length} page(s) wider than 320px${overflow.length ? ': ' + overflow.join(', ') : ''}`);
  // the verdict, on what this run measured
  const failed = report(pages, stale, offlineRan ? offline : undefined, dig.shell);
  console.log(`took ${Math.round((Date.now() - t0) / 1000)}s`);
  return failed ? 1 : 0;
}

if (require.main === module) {
  main().then(code => process.exit(code), e => { console.error(e); process.exit(1); });
} else {
  module.exports = { measurePage, measureRoleStops, measureLens, measureScenes, measureJump, grade, serve, listen, chromium, LAUNCH };
}
