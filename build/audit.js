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
     descent   each of the five role links under "Work by role" pressed, at
               1440 and at 390: the page lands on that role's scene with its
               heading in view and uncovered, the side locator names that
               role and the sphere faces the scene's document (where the
               locator is shown), and once the scroll has stopped no frame
               is requested and no canvas is drawn
     idle      (the home page's part) the second after each role link has
               landed, frames and canvas calls
     lens      a role chosen in the address (?lens=) at eight widths: its
               beacons placed, clear of each other, inside the sphere's box
     scenes    each drawing the page is made of, photographed alone in both
               themes at 1440 and at 390: the globe, the audit forest (and
               each of its four marked trees), the tax zero, the FP&A map
               and the data strokes. A drawing that is missing, hidden or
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
   On the home page and the research page:
     figband   every figure whole, its frame not scrolling, at 1280, 1440
               and 1920 wide: on the home page the five scenes' figures, on
               the research page the shelf's lifted figures
   Per generated page, which share site.css and site.js:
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
                              [--falsify [--cases key,page.html]]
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
   zeroes both. */
const RAF_COUNTER = `(function(){var n=0,c=0,o=window.requestAnimationFrame;
  window.requestAnimationFrame=function(cb){n++;return o.call(window,cb)};
  [window.CanvasRenderingContext2D,window.OffscreenCanvasRenderingContext2D].forEach(function(K){
    var P=K&&K.prototype;if(!P)return;
    Object.getOwnPropertyNames(P).forEach(function(k){var d=Object.getOwnPropertyDescriptor(P,k);
      if(k==='constructor'||!d||typeof d.value!=='function')return;var f=d.value;
      P[k]=function(){c++;return f.apply(this,arguments)};});});
  window.__rafReset=function(){n=0;c=0};window.__pageRaf=function(){return n};window.__pageCanvas=function(){return c};})();`;

/* The second after a page has settled: frames requested and canvas calls. */
function quiet(page, ms) {
  return page.evaluate(async ms => { window.__rafReset(); await new Promise(r => setTimeout(r, ms)); return { frames: window.__pageRaf(), canvas: window.__pageCanvas() }; }, ms || 1000)
    .catch(() => ({ frames: 99, canvas: 99 }));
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
    a.idleFrames = await page.evaluate(async () => { window.__rafReset(); await new Promise(r => setTimeout(r, 1000)); return window.__pageRaf(); }).catch(() => 99);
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
  rec.idle = { frames: a.idleFrames };
  rec.errors = a.errors;
  rec.fit = { scrollWidth: a.scrollWidth, overflow: a.overflow };
  rec.admin = a;
  return rec;
}

/* ------------------------------------------------------- the home page --
   The five roles. "Work by role" lists them as links to their scenes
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
    const sh = { rows: scenes.length, links: links.length, aimed: 0, faced: 0, framesSettle: 0, framesAfter: 0, canvasAfter: 0, framesAtTop: 0, canvasAtTop: 0, stops: [] };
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
      sh.stops.push(st);
    }
    // links that lead nowhere the scenes are: counted as rows that did not hold
    for (const l of links) if (!scenes.includes(l.role)) { sh.rows++; sh.stops.push({ role: l.role, ok: false, href: l.href }); }
    if (links.length < scenes.length) sh.rows = Math.max(sh.rows, scenes.length);
    await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' })).catch(() => {});
    await page.waitForTimeout(900);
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
  { key: 'map', box: '#fpa .vm-plot svg', show: '#fpa .vm-plot svg, #fpa .vm-plot svg *' },
  { key: 'strokes', box: '#data .iv-grid', show: '#data .iv-grid svg, #data .iv-grid svg *' },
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

function clipOf(page, sel) {
  return page.evaluate(sel => {
    const el = document.querySelector(sel); if (!el) return null;
    const r = el.getBoundingClientRect();
    const x0 = Math.max(0, r.left), y0 = Math.max(0, r.top), x1 = Math.min(innerWidth, r.right), y1 = Math.min(innerHeight, r.bottom);
    return x1 - x0 >= 8 && y1 - y0 >= 8 ? { x: Math.floor(x0), y: Math.floor(y0), width: Math.floor(x1 - x0), height: Math.floor(y1 - y0) } : null;
  }, sel).catch(() => null);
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
        if (dr.key === 'forest') { rec.trees = got.strips.filter(e => e >= MIN_DETAIL).length; rec.marked = got.strips.length; rec.treeDetail = got.strips; }
        scenes[at][dr.key] = rec;
      }
      // the text over the forest, read against what the forest drew under
      // it: the window steps down the whole plate, overlapping, and a line
      // is read in a window that holds it whole
      const c = { lines: 0, below: 0, worst: null, worstText: null, worstPixel: null, worstPixelText: null, windows: 0 };
      const seen = new Map();
      const span = await page.evaluate(() => { const p = document.querySelector('#audit .wood'); if (!p) return null; const r = p.getBoundingClientRect(); return { top: scrollY + r.top, bottom: scrollY + r.bottom, vh: innerHeight }; }).catch(() => null);
      for (let y = span ? span.top : 0, k = 0; span && k < 8 && (k === 0 || y - span.vh + 120 + span.vh < span.bottom); y += span.vh - 120, k++) {
        await page.evaluate(y => window.scrollTo({ top: y, behavior: 'instant' }), Math.max(0, y)).catch(() => {});
        await page.waitForTimeout(450);
        const clip = await clipOf(page, '#audit .wood');
        if (!clip) continue;
        c.windows++;
        const runs = await page.evaluate(c => {
          const out = [], plate = { left: c.x, top: c.y, right: c.x + c.width, bottom: c.y + c.height };
          const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), range = document.createRange();
          const parse = s => { const m = s.match(/rgba?\(([^)]+)\)/); if (!m) return null; const v = m[1].split(/[ ,/]+/).filter(Boolean).map(Number); return [v[0], v[1], v[2], v.length > 3 ? v[3] : 1]; };
          for (let t = walk.nextNode(); t; t = walk.nextNode()) {
            if (!t.nodeValue.trim()) continue;
            const el = t.parentElement;
            if (!el || el.closest('svg, script, style, noscript, dialog:not([open]), [hidden]')) continue;
            const cs = getComputedStyle(el);
            // text in a closed disclosure, or otherwise not drawn, is not read
            if (cs.visibility === 'hidden' || (el.checkVisibility && !el.checkVisibility({ contentVisibilityAuto: true, visibilityProperty: true }))) continue;
            let op = 1; for (let e = el; e; e = e.parentElement) op *= parseFloat(getComputedStyle(e).opacity);
            if (op < 0.02) continue;
            range.selectNodeContents(t);
            const all = [...range.getClientRects()].filter(r => r.width >= 2 && r.height >= 4);
            // read only where the whole line is in this window
            if (!all.length || all.some(r => r.top < 0 || r.bottom > innerHeight)) continue;
            const rects = all.map(r => ({ l: Math.max(r.left, plate.left), t: Math.max(r.top, plate.top), r: Math.min(r.right, plate.right), b: Math.min(r.bottom, plate.bottom) }))
              .filter(r => r.r - r.l >= 2 && r.b - r.t >= 4);
            if (!rects.length) continue;
            const col = parse(cs.color); if (!col) continue;
            col[3] *= op;
            out.push({ text: t.nodeValue.trim().slice(0, 48), at: Math.round(scrollY + all[0].top) + ':' + Math.round(all[0].left), color: col, rects: rects.map(r => [r.l - c.x, r.t - c.y, r.r - r.l, r.b - r.t]) });
          }
          return out;
        }, clip).catch(() => []);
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
      contrast[at] = c;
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
      await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' })).catch(() => {});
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

async function measurePage(browser, base, name, shell, want) {
  if (name === EDITOR) return measureEditor(browser, base);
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
    await page.waitForTimeout(700);
    const q = await quiet(page);
    rec.ext = { requests, external };
    rec.idle = { frames: q.frames, canvas: q.canvas };
    // does the word count leave the chrome out: the count by the measurement's
    // own rule, against the count with every element the build injects removed
    // as well, named by the ids and classes the build's own blocks carry and
    // nothing a piece could carry itself; the two must agree, or chrome is
    // being counted
    rec.chrome = await page.evaluate(() => {
      const count = extra => {
        const clone = document.body.cloneNode(true);
        clone.querySelectorAll('script,style,noscript,#__rb,#__rb-pill,#__rb-hire,#__rb-from,#__long-idx,.docfrom,.flow,.strip-key,header.top,footer.site,.docbar,.toc,nav.main,.cmdk' + (extra ? ',' + extra : ''))
             .forEach(n => n.remove());
        const txt = (clone.textContent || '').replace(/\s+/g, ' ').trim();
        return txt.split(' ').filter(w => /[A-Za-z0-9]/.test(w)).length;
      };
      return { a: count(''), b: count('[id^="__rb"],[id^="__long"],[id^="__meta"],#defs,.docfrom,footer.site,dialog.cmdk,dialog.keys,dialog.prov') };
    }).catch(() => null);
    if (name === 'index.html' && need('idle')) {
      // each role link pressed in turn: the page scrolls to the scene, the
      // sphere turns to its document once and shrinks to the locator, and
      // in the second after all of that has settled nothing may be
      // requested or drawn
      const roles = await page.$$eval('#lens a.pick[data-role]', xs => xs.map(x => x.getAttribute('data-role'))).catch(() => []);
      rec.idle.lenses = {}; rec.idle.lensesCanvas = {};
      for (const v of roles) {
        await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' })).catch(() => {});
        await page.waitForTimeout(700);
        await page.click('#lens a.pick[data-role="' + v + '"]').catch(() => {});
        await scrollSettled(page); await page.waitForTimeout(800);
        const s = await quiet(page);
        rec.idle.lenses[v] = s.frames; rec.idle.lensesCanvas[v] = s.canvas;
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
  if (name === 'index.html') {
    if (need('descent')) rec.descent = await measureRoleStops(browser, base, name, errs);
    if (need('lens')) rec.lens = await measureLens(browser, base, name, errs);
    if (need('scenes') || need('contrast')) Object.assign(rec, await measureScenes(browser, base, name, errs));
    if (need('jump')) rec.jump = await measureJump(browser, base, name, errs);
  }
  if ((name === 'index.html' || name === 'research.html') && need('figband')) {
    // the figures: at three desktop viewports, every figure on the home
    // page's five scenes and on the research shelf shows whole, no wider in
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
      const seen = []; let noRing = 0;
      const readStop = () => page.evaluate(() => {
          const el = document.activeElement; if (!el || el === document.body) return null;
          const cs = getComputedStyle(el); const r = el.getBoundingClientRect();
          let ring = (parseFloat(cs.outlineWidth) > 0 && cs.outlineStyle !== 'none') || (cs.boxShadow && cs.boxShadow !== 'none') || (parseFloat(cs.borderBottomWidth) >= 2);
          if (!ring) { const hit = el.querySelector('.cf-hit'); if (hit) { const hs = getComputedStyle(hit); ring = hs.fill !== 'rgba(0, 0, 0, 0)' && hs.fill !== 'transparent' && hs.fill !== 'none'; } }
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
        if (!info.ok) noRing++;
      }
      rec.keyboard = { stops: seen.length, noRing };
      await ctx.close();
    }
    // the theme selector: two named states, one of them pressed; a pulse on
    // the first visit that ends, and none on the second; a switch that
    // changes the theme and requests no frame once it has settled; a
    // focus ring on the offer when reached from the keyboard
    if (need('theme')) {
      const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
      const page = errs.on(await ctx.newPage());
      await page.addInitScript(RAF_COUNTER);
      try { await page.goto(base + '/' + name, { waitUntil: 'networkidle', timeout: 60000 }); } catch (e) { /* measured anyway */ }
      const theme = { options: 0, pressed: 0, pulsed: false, pulseEnded: false, repeated: true, switched: false, framesAfterSwitch: -1, focusRing: false };
      const sel = await page.evaluate(() => {
        const g = document.getElementById('themesel'); if (!g) return null;
        const opts = [...g.querySelectorAll('.tsel')];
        return { options: opts.length, pressed: opts.filter(o => o.getAttribute('aria-pressed') === 'true').length, pulsed: g.getAttribute('data-pulse') === '1' };
      }).catch(() => null);
      if (sel) {
        theme.options = sel.options; theme.pressed = sel.pressed; theme.pulsed = sel.pulsed;
        await page.waitForTimeout(3000);
        theme.pulseEnded = await page.evaluate(() => !document.getElementById('themesel').hasAttribute('data-pulse') && document.getAnimations().filter(a => a.playState === 'running').length === 0).catch(() => false);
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
        try { await page.reload({ waitUntil: 'networkidle', timeout: 60000 }); } catch (e) { /* measured anyway */ }
        theme.repeated = await page.evaluate(() => document.getElementById('themesel').getAttribute('data-pulse') === '1').catch(() => true);
      }
      rec.theme = theme;
      await ctx.close();
    }
    /* The header mark: the letters at rest, the construction under a pointer
       or a keyboard focus, and the page still at rest the frame after it
       settles. Opacity only, so the brand's box may not move by a pixel. */
    if (need('inspect')) {
      const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
      const page = errs.on(await ctx.newPage());
      await page.addInitScript(RAF_COUNTER);
      try { await page.goto(base + '/' + name, { waitUntil: 'networkidle', timeout: 60000 }); } catch (e) { /* measured anyway */ }
      const ins = { layers: 0, rest: -1, hover: -1, focus: -1, ms: -1, moved: -1, framesAfter: -1, reducedMs: -1 };
      const has = await page.evaluate(() => !!document.querySelector('.brand .mk-ins'));
      if (has) {
        const read = () => page.evaluate(() => {
          const el = document.querySelector('.brand .mk-ins');
          const b = document.querySelector('.brand').getBoundingClientRect();
          return { o: parseFloat(getComputedStyle(el).opacity),
                   ms: (parseFloat(getComputedStyle(el).transitionDuration) || 0) * 1000,
                   box: [Math.round(b.width), Math.round(b.height)] };
        });
        ins.layers = await page.evaluate(() => document.querySelectorAll('.brand .mk-nom, .brand .mk-ins').length);
        const a = await read();
        ins.rest = a.o; ins.ms = Math.round(a.ms);
        await page.hover('.brand'); await page.waitForTimeout(600);
        const b = await read();
        ins.hover = b.o;
        ins.moved = (a.box[0] === b.box[0] && a.box[1] === b.box[1]) ? 0 : 1;
        ins.framesAfter = await page.evaluate(async () => { window.__rafReset(); await new Promise(r => setTimeout(r, 1000)); return window.__pageRaf(); }).catch(() => 99);
        await page.mouse.move(0, 0); await page.waitForTimeout(400);
        for (let i = 0; i < 6; i++) {
          await page.keyboard.press('Tab'); await page.waitForTimeout(80);
          const on = await page.evaluate(() => document.activeElement && document.activeElement.classList.contains('brand'));
          if (on) { await page.waitForTimeout(500); ins.focus = (await read()).o; break; }
        }
      }
      await ctx.close();
      const rc = await browser.newContext({ viewport: { width: 1280, height: 800 }, reducedMotion: 'reduce' });
      const rp = errs.on(await rc.newPage());
      try { await rp.goto(base + '/' + name, { waitUntil: 'networkidle', timeout: 60000 }); } catch (e) { /* measured anyway */ }
      ins.reducedMs = await rp.evaluate(() => {
        const el = document.querySelector('.brand .mk-ins');
        return el ? Math.round((parseFloat(getComputedStyle(el).transitionDuration) || 0) * 1000) : -1;
      }).catch(() => -1);
      await rc.close();
      rec.inspect = ins;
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
    /* The thumb index, on a page that carries one. Every tab is pressed at a
       desktop width and a phone width. After each press, and at the top of
       the page, the tab that is pulled must be the one the rule stated here
       picks (the last heading at or above the reading line, 48px under the
       header, or under the top of the window once a header that does not
       pin has scrolled away, or at the foot of the page the last heading in
       view); the
       pressed tab's heading must be in view and clear of the header; the
       index at rest must cover no text the page shows, clipped where the page
       clips it; and once a stop has settled no frame may be requested. Under
       reduced motion a press must run no transition in the index and still
       pull the right tab. */
    if (need('thumbs')) {
      const THUMB_LEAD = 48;
      const readThumbs = pg => pg.evaluate(lead => {
        const nav = document.querySelector('nav.thumbs');
        if (!nav) return null;
        const tabs = [...nav.querySelectorAll('a[href^="#"]')];
        const heads = tabs.map(a => document.getElementById(a.getAttribute('href').slice(1)));
        // the header's lower edge, or the top of the window once a header
        // that does not pin has scrolled away above it
        const hb = Math.max(0, (document.querySelector('header.top') || { getBoundingClientRect: () => ({ bottom: 0 }) }).getBoundingClientRect().bottom);
        let want = -1;
        heads.forEach((h, i) => { if (h && h.getBoundingClientRect().top <= hb + lead) want = i; });
        if (scrollY + innerHeight >= document.documentElement.scrollHeight - 2) {
          for (let i = heads.length - 1; i > want; i--) { if (heads[i] && heads[i].getBoundingClientRect().top < innerHeight) { want = i; break; } }
        }
        const pulled = tabs.map((a, i) => a.hasAttribute('aria-current') ? i : -1).filter(i => i > -1);
        return { tabs: tabs.length, want, pulled, hb, tops: heads.map(h => h ? Math.round(h.getBoundingClientRect().top) : null) };
      }, THUMB_LEAD).catch(() => null);
      const covered = pg => pg.evaluate(() => {
        const nav = document.querySelector('nav.thumbs');
        if (!nav) return -1;
        const boxes = [...nav.querySelectorAll('a')].map(a => a.getBoundingClientRect()).filter(r => r.width > 0 && r.height > 0);
        const hit = (r, b) => r.right > b.left + 0.5 && r.left < b.right - 0.5 && r.bottom > b.top + 0.5 && r.top < b.bottom - 0.5;
        const clipCache = new Map();
        const clipOf = el => {
          if (clipCache.has(el)) return clipCache.get(el);
          let box = { left: -1e9, top: -1e9, right: 1e9, bottom: 1e9 };
          for (let e = el; e && e !== document.documentElement; e = e.parentElement) {
            const cs = getComputedStyle(e);
            if (cs.overflowX !== 'visible' || cs.overflowY !== 'visible' || cs.clipPath !== 'none') {
              const b = e.getBoundingClientRect();
              box = { left: Math.max(box.left, b.left), top: Math.max(box.top, b.top), right: Math.min(box.right, b.right), bottom: Math.min(box.bottom, b.bottom) };
            }
          }
          clipCache.set(el, box);
          return box;
        };
        let n = 0;
        const walk = document.createTreeWalker(document.querySelector('main') || document.body, NodeFilter.SHOW_TEXT);
        const range = document.createRange();
        for (let t = walk.nextNode(); t; t = walk.nextNode()) {
          if (!t.nodeValue.trim() || nav.contains(t)) continue;
          const el = t.parentElement;
          if (!el || el.closest('[hidden], [aria-hidden="true"], dialog:not([open])')) continue;
          range.selectNodeContents(t);
          const all = range.getBoundingClientRect();
          if (!boxes.some(b => hit(all, b))) continue;
          const cs = getComputedStyle(el);
          if (cs.visibility === 'hidden' || cs.opacity === '0') continue;
          const clip = clipOf(el);
          for (const r of range.getClientRects()) {
            const v = { left: Math.max(r.left, clip.left), top: Math.max(r.top, clip.top), right: Math.min(r.right, clip.right), bottom: Math.min(r.bottom, clip.bottom) };
            if (v.right - v.left < 1 || v.bottom - v.top < 1) continue;
            if (boxes.some(b => hit(v, b))) n++;
          }
        }
        return n;
      }).catch(() => -1);
      const th = { tabs: 0, wide: null, phone: null, reduced: null };
      for (const shape of [{ key: 'wide', vp: { width: 1440, height: 900 }, touch: false }, { key: 'phone', vp: { width: 390, height: 844 }, touch: true }]) {
        const ctx = await browser.newContext({ viewport: shape.vp, hasTouch: shape.touch, isMobile: shape.touch, deviceScaleFactor: 1 });
        const page = errs.on(await ctx.newPage());
        await page.addInitScript(RAF_COUNTER);
        try { await page.goto(base + '/' + name, { waitUntil: 'networkidle', timeout: 60000 }); } catch (e) { /* measured anyway */ }
        await page.addStyleTag({ content: 'html{scroll-behavior:auto!important}' });
        await page.waitForTimeout(400);
        const sh = { stops: 0, positions: 0, matched: 0, landed: 0, covered: 0, framesAfter: 0 };
        const settle = async () => {
          // a stop is read once the page has come to rest: on the home page
          // the globe's own spring takes up to 700ms after a scroll, and that
          // is the descent's to measure, not the index's. Then the pointer
          // leaves the index for the margin, so the tab it pressed folds back.
          await page.waitForTimeout(800);
          await page.mouse.move(8, shape.vp.height / 2); await page.waitForTimeout(300);
          const r = await readThumbs(page);
          sh.positions++;
          if (r && r.pulled.length === (r.want > -1 ? 1 : 0) && (r.want === -1 || r.pulled[0] === r.want)) sh.matched++;
          const cv = await covered(page);
          sh.covered += cv < 0 ? 99 : cv;
          sh.framesAfter += await page.evaluate(async () => { window.__rafReset(); await new Promise(r => setTimeout(r, 1000)); return window.__pageRaf(); }).catch(() => 99);
          return r;
        };
        const first = await readThumbs(page);
        if (!first) { await ctx.close(); break; }          // a page with no index
        th.tabs = first.tabs;
        await settle();                                    // the top of the page
        for (let k = 0; k < th.tabs; k++) {
          await page.click('nav.thumbs li:nth-child(' + (k + 1) + ') a').catch(() => {});
          const r = await settle();
          sh.stops++;
          if (r && r.tops[k] !== null && r.tops[k] >= Math.floor(r.hb) - 1 && r.tops[k] < shape.vp.height) sh.landed++;
        }
        th[shape.key] = sh;
        await ctx.close();
      }
      if (th.wide) {
        const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: 'reduce' });
        const page = errs.on(await ctx.newPage());
        try { await page.goto(base + '/' + name, { waitUntil: 'networkidle', timeout: 60000 }); } catch (e) { /* measured anyway */ }
        await page.waitForTimeout(300);
        const k = Math.min(2, Math.max(1, th.tabs));
        await page.click('nav.thumbs li:nth-child(' + k + ') a').catch(() => {});
        await page.waitForTimeout(120);
        const animations = await page.evaluate(() => { const n = document.querySelector('nav.thumbs'); return n ? n.getAnimations({ subtree: true }).filter(a => a.playState === 'running').length : -1; }).catch(() => -1);
        await page.mouse.move(8, 450); await page.waitForTimeout(300);
        const r = await readThumbs(page);
        th.reduced = { animations, matched: !!(r && r.want > -1 && r.pulled.length === 1 && r.pulled[0] === r.want) };
        await ctx.close();
      }
      if (th.wide) rec.thumbs = th;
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

/* The runtime falsifications: a page made false at its source, on a copy of
   the tree served on its own port, measured exactly as the real page is. */
const FALSIFICATIONS = [
  { key: 'ext', page: 'about.html', what: 'the page loads an image from another origin',
    apply: h => h.replace('</body>', '<img src="https://not-this-origin.invalid/x.png" alt=""></body>') },
  { key: 'idle', page: 'about.html', what: 'a script requests a new frame on every frame after load',
    apply: h => h.replace('</body>', '<script>(function f(){requestAnimationFrame(f)})()</script></body>') },
  { key: 'keyboard', page: 'about.html', what: 'a stylesheet removes the focus ring from every element',
    apply: h => h.replace('</head>', '<style>*:focus,*:focus-visible{outline:none!important;box-shadow:none!important;border-bottom-width:0!important}</style></head>') },
  { key: 'print', page: 'index.html', what: 'under print media the figures may break across pages and the header stays pinned',
    apply: h => h.replace('</head>', '<style>@media print{figure,.spec,.plot{break-inside:auto!important;page-break-inside:auto!important}header.top{position:sticky!important;top:0;display:block!important}}</style></head>') },
  { key: 'motion', page: 'about.html', what: 'the brand mark spins under reduced motion',
    apply: h => h.replace('</head>', '<style>@keyframes neg-spin{to{transform:rotate(1turn)}}.brand .mk{animation:neg-spin 2s linear infinite!important}</style></head>') },
  { key: 'fit', page: 'about.html', what: 'a 900px block that no declaration allows',
    apply: h => h.replace('</body>', '<div style="width:900px;height:2px"></div></body>') },
  { key: 'chrome', page: 'positive-vs-normative.html', what: 'a block the build owns carries words the count would include',
    apply: h => h.replace('</body>', '<p id="__meta-negative">words the count must leave out</p></body>') },
  { key: 'descent', page: 'index.html', what: 'a script keeps requesting frames after the scroll has stopped',
    apply: h => h.replace('</body>', '<script>addEventListener("scroll",function(){(function f(){requestAnimationFrame(f)})()},{passive:true})</script></body>') },
  { key: 'theme', page: 'index.html', what: 'the first-visit pulse repeats on every visit',
    apply: h => h.replace('<script src="site.js', '<script>try{localStorage.removeItem("theme.seen")}catch(e){}</script><script src="site.js') },
  { key: 'theme', page: 'index.html', what: 'a switch of theme starts a loop that keeps requesting frames',
    apply: h => h.replace('</body>', '<script>document.addEventListener("click",function(e){if(e.target.closest&&e.target.closest(".tsel"))(function f(){requestAnimationFrame(f)})()})</script></body>') },
  { key: 'figband', page: 'index.html', what: 'the value map is given a fixed width wider than its scene, so its frame scrolls sideways',
    apply: h => h.replace('</head>', '<style>.exhibit .fig-vm{overflow-x:auto!important}.exhibit .fig-vm .vm-box{min-width:1600px!important}</style></head>') },
  { key: 'figband', page: 'research.html', what: "the shelf's lifted figures are inset by 100px a side, so each frame loses 200px and the widest figures scroll",
    apply: h => h.replace('</head>', '<style>.stmt-list .spec{margin-inline:100px!important}</style></head>') },
  { key: 'descent', page: 'index.html', what: "the sphere's document payload swaps the documents of the Audit and Consulting scenes, so the sphere faces the wrong one",
    apply: h => h.replace('"u":"flagged-in-hindsight.html"', '"u":"__swap__"').replace('"u":"crucible-cockpit.html"', '"u":"flagged-in-hindsight.html"').replace('"u":"__swap__"', '"u":"crucible-cockpit.html"') },
  { key: 'lens', page: 'index.html', what: 'a stylesheet stacks every beacon at the corner of the sphere\'s box, one over another',
    apply: h => h.replace('</head>', '<style>.bcn{transform:none!important}</style></head>') },
  { key: 'lens', page: 'index.html', what: 'a role chosen in the address starts a loop that keeps requesting frames after the sphere has turned',
    apply: h => h.replace('</body>', '<script>addEventListener("load",function(){if(document.documentElement.getAttribute("data-lens")!=="all")(function f(){requestAnimationFrame(f)})()})</script></body>') },
  { key: 'idle', page: 'index.html', what: 'choosing a role starts a loop that keeps requesting frames while the reader is idle',
    apply: h => h.replace('</body>', '<script>document.addEventListener("lenschange",function(){if(window.__spin)return;window.__spin=1;(function f(){requestAnimationFrame(f)})()})</script></body>') },
  { key: 'inspect', page: 'about.html', what: 'the construction layer is drawn at rest, so the mark has one state and not two',
    apply: h => h.replace('</head>', '<style>.mk-ins{opacity:1!important}</style></head>') },
  { key: 'inspect', page: 'about.html', what: 'the transition runs past the 260ms cap and keeps running for a reader who asked for no motion',
    apply: h => h.replace('</head>', '<style>.mk-ins{transition:opacity 900ms linear!important}@media (prefers-reduced-motion:reduce){.mk-ins{transition:opacity 900ms linear!important}}</style></head>') },
  { key: 'thumbs', page: 'resume.html', what: 'a script pulls the tab after the part being read',
    apply: h => h.replace('</body>', '<script>addEventListener("scroll",function(){setTimeout(function(){var t=[].slice.call(document.querySelectorAll("nav.thumbs a")),i=t.findIndex(function(a){return a.hasAttribute("aria-current")});if(i>-1&&i<t.length-1){t[i].removeAttribute("aria-current");t[i+1].setAttribute("aria-current","location")}},0)},{passive:true})</script></body>') },
  { key: 'thumbs', page: 'resume.html', what: 'the index is widened at rest until it lies over the text column',
    apply: h => h.replace('</head>', '<style>.thumbs a{min-width:3rem!important}</style></head>') },
  { key: 'thumbs', page: 'resume.html', what: 'the pulled tab keeps its transition for a reader who asked for no motion',
    apply: h => h.replace('</head>', '<style>@media (prefers-reduced-motion:reduce){.thumbs a{transition:padding 900ms linear,background 900ms linear!important}}</style></head>') },
  { key: 'thumbs', page: 'resume.html', what: 'a pressed tab starts a loop that keeps requesting frames after the stop',
    apply: h => h.replace('</body>', '<script>document.addEventListener("click",function(e){if(e.target.closest&&e.target.closest("nav.thumbs"))(function f(){requestAnimationFrame(f)})()})</script></body>') },
  { key: 'descent', page: 'index.html', what: 'the Tax role link points at the FP&A scene',
    apply: h => h.replace('href="#tax" data-role="tax"', 'href="#fpa" data-role="tax"') },
  { key: 'descent', page: 'index.html', what: 'the side locator carries the FP&A mark on its Tax entry, so it names the wrong role',
    apply: h => h.replace('data-rail="tax">Tax', 'data-rail="fpa">Tax') },
  { key: 'errors', page: 'index.html', file: 'site.js', what: 'a script error in the forest code, the fault of 21 December',
    apply: h => h.replace('var low = by + b.height * 0.94, N = 5;', 'var low = by + b.height * 0.94 + undefinedGround.y, N = 5;') },
  { key: 'scenes', page: 'index.html', file: 'site.js', what: 'a script error in the forest code leaves the sky drawn and no tree',
    apply: h => h.replace('var low = by + b.height * 0.94, N = 5;', 'var low = by + b.height * 0.94 + undefinedGround.y, N = 5;') },
  { key: 'scenes', page: 'index.html', file: 'site.js', what: 'the forest returns before drawing anything, with no error anywhere',
    apply: h => h.replace('if (!W || !H) return;', 'return;') },
  { key: 'scenes', page: 'index.html', what: "the tax zero's strokes are lost from the page, with no error anywhere",
    apply: h => h.replace(/<path id="z-up" d="[^"]*"/, '<path id="z-up" d=""') },
  { key: 'scenes', page: 'index.html', what: 'a stylesheet hides the globe',
    apply: h => h.replace('</head>', '<style>#atlasmini canvas{opacity:0!important}</style></head>') },
  { key: 'contrast', page: 'index.html', what: 'the reading labels over the forest are faded to 35% opacity',
    apply: h => h.replace('</head>', '<style>#audit .wd-t span{opacity:.35}</style></head>') },
  { key: 'jump', page: 'index.html', what: 'the page scrolls smoothly to a role for a reader who asked for no motion',
    apply: h => h.replace('</head>', '<style>@media (prefers-reduced-motion:reduce){html{scroll-behavior:smooth!important}}</style></head>') },
  { key: 'idle', page: 'index.html', what: "a timer redraws a corner of the globe's canvas every tenth of a second without asking for a frame",
    apply: h => h.replace('</body>', '<script>setInterval(function(){var c=document.querySelector("#atlasmini canvas");if(c)c.getContext("2d").clearRect(0,0,1,1)},100)</script></body>') },
  { key: 'fit', page: 'index.html', what: 'a 400px wide element in the audit scene, which the page clips rather than scrolls',
    apply: h => h.replace('<div class="ex-head"><p class="ex-role">Audit</p>', '<div style="width:400px;height:2px;background:currentColor"></div><div class="ex-head"><p class="ex-role">Audit</p>') },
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
    case 'idle': return r.frames === 0 && (r.canvas || 0) === 0
      && Object.values(r.lenses || {}).every(v => v === 0) && Object.values(r.lensesCanvas || {}).every(v => v === 0);
    case 'errors': return r === 0;
    case 'keyboard': return (r.noRing || 0) === 0;
    case 'print': return !r.stickyLeft && !r.hidden && !r.figuresBreakable;
    case 'motion': return (r.animations || 0) === 0;
    // a page declared wider than 320px must still need the exception
    case 'fit': return decl.includes(page) ? !!r.overflow : !r.overflow;
    case 'chrome': return r.a === r.b;
    case 'descent': return SHAPES_OK(r, sh => sh.rows > 0 && sh.links === sh.rows && sh.aimed === sh.rows && sh.faced === sh.rows
      && sh.framesAfter === 0 && (sh.canvasAfter || 0) === 0 && sh.framesAtTop === 0 && (sh.canvasAtTop || 0) === 0);
    case 'figband': return (r.viewports || []).length > 0 && r.viewports.every(v => v.frames > 0 && v.whole === v.frames);
    case 'lens': return r.roles > 0 && (r.widths || []).length > 0 && r.placed === r.expected && r.overlap === 0
      && r.outside === 0 && r.wider === 0 && r.framesAfter === 0 && (r.canvasAfter || 0) === 0;
    case 'theme': return r.options === 2 && r.pressed === 1 && !!r.pulsed && !!r.pulseEnded && !r.repeated
      && !!r.switched && r.framesAfterSwitch === 0 && !!r.focusRing;
    case 'inspect': return r.layers === 2 && r.rest === 0 && r.hover === 1 && r.focus === 1 && r.ms > 0 && r.ms <= 260
      && r.reducedMs === 0 && r.moved === 0 && r.framesAfter === 0;
    case 'thumbs': {
      const red = r.reduced || {};
      return r.tabs > 0 && SHAPES_OK(r, sh => sh.stops === r.tabs && sh.positions === sh.stops + 1 && sh.matched === sh.positions
        && sh.landed === sh.stops && sh.covered === 0 && sh.framesAfter === 0) && red.animations === 0 && red.matched === true;
    }
    case 'admin': return r.errors === 0 && r.failed === 0 && r.external === 0 && r.idleFrames === 0 && r.tabs > 0 && r.switched === r.tabs
      && r.threwUnconnected === 0 && r.themeSwitched && r.themeStored && r.cfgSaved && r.tokenInSession && !r.tokenInLocal
      && r.pieces > 0 && r.rows === r.pieces && r.searched === r.searchExpected && r.editorOpened && r.editEnabledPublish
      && r.promptShown && r.forgotten && r.guardHeld && r.files > 0 && r.files === r.filesExpected && r.siteFields > 0
      && r.writes === 0 && !r.overflow;
    case 'scenes': {
      const at = ['wide.dark', 'wide.light', 'phone.light', 'phone.dark'];
      return at.every(k => r[k] && r[k].theme === k.split('.')[1] && DRAWINGS.every(d => {
        const x = r[k][d.key];
        return x && x.present && x.edges >= MIN_DETAIL && (d.key !== 'forest' || (x.marked > 0 && x.trees === x.marked));
      }));
    }
    case 'contrast': return ['wide.dark', 'wide.light', 'phone.light', 'phone.dark'].every(k => r[k] && r[k].lines > 0 && r[k].below === 0);
    case 'jump': return SHAPES_OK(r, sh => sh.stops > 0 && sh.jumped === sh.stops && sh.landed === sh.stops && sh.between === 0
      && sh.animations === 0 && sh.framesAfter === 0 && sh.canvasAfter === 0);
  }
  return null;
}
const GRADED = ['ext', 'idle', 'errors', 'keyboard', 'print', 'motion', 'fit', 'chrome', 'descent', 'figband', 'lens', 'theme', 'inspect', 'thumbs', 'admin', 'scenes', 'contrast', 'jump'];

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
  const chosen = FALSIFICATIONS.filter(c => !CASES || CASES.includes(c.key) || CASES.includes(c.page));
  let missed = 0;
  try {
    for (const c of chosen) {
      // one falsification at a time on its file, restored afterwards, so two
      // falsifications of the same page do not measure each other; only the
      // measure the falsification is about is taken
      const fp = path.join(copy, c.file || c.page);
      const orig = fs.readFileSync(fp, 'utf8');
      const mutated = c.apply(orig);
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
  if (!NO_OFFLINE && (!CASES || CASES.includes('offline'))) {
    for (const sw of SW_FALSIFICATIONS) {
      const r = await measureOffline(port, sw.mutate);
      cases.push({ key: 'offline', page: 'sw.js', what: sw.what, rec: r });
      if (offlineOk(r)) missed++;
      process.stdout.write(`${offlineOk(r) ? 'MISSED' : 'caught'} offline: ${r.before} held before, ${r.after} after, the editor ${r.editor && r.editor.stored ? 'stored' : 'not stored'}, ${r.editor && r.editor.fresh ? 'fresh' : 'stale'}\n`);
    }
  }
  if (CASES) {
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

async function main() {
  const t0 = Date.now();
  const dig = digests();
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
      process.stdout.write(`measured ${nm}: ${rec.ext.requests} requests, ${rec.ext.external} external, ${rec.idle.frames} idle frames, ${rec.idle.canvas || 0} idle canvas calls, ${rec.errors || 0} errors, fit ${rec.fit.overflow ? 'no' : 'yes'}` +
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
