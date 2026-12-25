/* Render one link-preview card per piece, plus the site card.

   Every social platform, every chat app and every search result that shows a
   picture reads og:image. Without one, a link to this site pastes as a bare
   grey rectangle. The card is drawn from content/pieces.json in the site's own
   typography, so editing a title in the editor updates the card too. A piece
   whose page draws its own record shows that drawing beside its title.

   Only cards whose inputs changed are redrawn, on the same principle as the
   measurement step: the browser is expensive, so it opens for work that
   actually needs doing.

   The site card is the home page's own globe and two lines of type: the name
   and the headline content/pieces.json records. The globe is not redrawn for
   the card. The home page is opened from this tree, its globe is given a box
   of the size the card wants, and the canvas site.js paints is taken as it
   stands: the same marks, the same camera, the same ring, contours, labels
   and leader.

   The card is sealed like every page: the typefaces are the self-hosted
   subsets, read from disk and embedded as data URIs, and the mark on a
   piece's card is the monogram's card reduction, read from
   cards/mark-card.svg, which the build writes from build/marks.py and the
   repository carries (this step runs before the build, so it reads the file
   rather than the module). A request for anything outside this tree is
   refused and the card is not recorded. A card is recorded only once every
   face it embeds has actually loaded, so a card can no longer be set in a
   system fallback and still be called current.

   usage: node build/cards.js          draw the cards that are stale
          node build/cards.js --plan   print the stale cards as JSON, draw nothing */
const crypto = require('crypto');
const fs = require('fs');
const path = require('path');

const ROOT  = path.dirname(__dirname);
const CARDS = path.join(ROOT, 'cards');
const STAMP = path.join(ROOT, 'content', 'cards.json');
const HOME  = path.join(ROOT, 'index.html');
const MARK  = path.join(CARDS, 'mark-card.svg');

const content = JSON.parse(fs.readFileSync(path.join(ROOT, 'content', 'pieces.json'), 'utf8'));
const site = content.site;
const pieces = content.pieces;
const HOST = new URL(site.url).host;

function readJSON(p, fallback) {
  try { return JSON.parse(fs.readFileSync(p, 'utf8')); } catch (e) { return fallback; }
}
function sha256(buf) { return crypto.createHash('sha256').update(buf).digest('hex'); }
function readOr(p) { try { return fs.readFileSync(p); } catch (e) { return null; } }

/* every face a card is set in, by the name its record uses. A piece's card
   takes the serif for its title and Inter for the rest; the site card takes
   the serif and its italic, and the globe's numerals bring the mono. */
const FACES = {
  font:   'InterVariable-sub.woff2',
  serif:  'fonts/sourceserif4-chrome.woff2',
  italic: 'fonts/sourceserif4-chrome-italic.woff2',
  mono:   'fonts/ibmplexmono-chrome-500.woff2'
};
const PIECE_FACES = ['font', 'serif'], SITE_FACES = ['font', 'serif', 'italic', 'mono'];
const faceBytes = {}, FACE_SHA = {};
for (const k of Object.keys(FACES)) {
  faceBytes[k] = readOr(path.join(ROOT, FACES[k]));
  FACE_SHA[k] = faceBytes[k] ? sha256(faceBytes[k]) : '';
}
const markBytes = readOr(MARK);
const MARK_SHA = markBytes ? sha256(markBytes) : '';

/* What the globe on the site card depends on: the list of documents on it and
   the code that draws it, from the mark in site.js to the end mark. A section
   that moves inside a document moves the picture by less than a reader could
   see at any size a card is shown, so it does not force a redraw; a piece
   added or taken away does. The home page read here is the one the last build
   wrote, because this step runs before the build. */
function globeKey() {
  const page = String(readOr(HOME) || ''), code = String(readOr(path.join(ROOT, 'site.js')) || '');
  const m = page.match(/<script type="application\/json" id="atlasmini-docs">([\s\S]*?)<\/script>/);
  const c = code.match(/\/\* globe: drawn from here[\s\S]*?\/\* globe: to here \*\//);
  if (!m || !c) return '';
  return sha256(JSON.stringify([JSON.parse(m[1]).docs.map(d => d.u), c[0]]));
}

// the record per card: the key it was drawn under, and the host and faces it
// was drawn with, which check 45 in build/build_site.py holds to the site
const oldRec = readJSON(STAMP, {});
const old = (oldRec && typeof oldRec.cards === 'object') ? oldRec.cards : {};

/* A piece whose page draws its own record shows that drawing on its card, cut
   large by the edge and by the rule. The drawing is not redrawn here: it is the
   SVG the page carries, taken as it stands, so the two cannot disagree. Its
   digest is recorded, and check 45 holds it to the page. */
const ART = {
  'would-you-pass': { cls: 'wg-svg', at: 'width:760px;left:690px;top:-30px', css: `
    .wf,.wb,.wo,.wv{stroke:currentColor;stroke-linejoin:round}
    .wf{stroke-width:1.5;stroke-opacity:.8}.wf0{stroke-opacity:.6}.wb{stroke-width:2.2}.wo{stroke-width:3}.wv{stroke-width:3.2}
    .wg-dr{color:#8fb6ee}.wg-cr{color:#d98d76}.wg-rule{display:none}` },
  'afm321-baby-us-investing': { cls: 'rg-svg', at: 'width:1200px;left:650px;top:-40px', css: `
    .rg-e{stroke:#f3f3f0;stroke-width:1.9}.rg-f{stroke:#8f929a;stroke-width:.6;stroke-opacity:.8}.rg-open{stroke:#8fb6ee;stroke-width:3}
    .rg-lead,.rg-dot,.rg-ref,.rg-halo,.rg-hl{display:none}` },
  /* the wood is painted by a script on the home page, so it is photographed
     there: the stand over the cut-off, between the two readings over it. what:
     the scale, where the second reading stands and where the line runs */
  'flagged-in-hindsight': { home: { scale: 1.5, x: 720, y: 331 }, css: `
    .art{-webkit-mask-image:linear-gradient(90deg,transparent 520px,#000 760px)}
    .art img{position:absolute}.art i{position:absolute;left:0;right:0;height:1.5px;background:rgba(238,244,255,.8)}` }
};
/* what the wood is drawn from, and the code that draws it */
function woodKey() {
  const data = String(readOr(HOME) || '').match(/<script type="application\/json" id="wd-data">([\s\S]*?)<\/script>/);
  const code = String(readOr(path.join(ROOT, 'home.js')) || '').match(/\/\* ---- the forest behind the audit readings\.[\s\S]*?\n\}\)\(\);\n/);
  return data && code ? { data: sha256(data[1]), code: sha256(code[0]) } : null;
}
function art(p) {
  const a = ART[p.slug];
  if (!a) return null;
  if (a.home) { const w = woodKey(); return w && { home: a.home, sha: w.data, code: w.code, css: a.css }; }
  const m = String(readOr(path.join(ROOT, p.url)) || '').match(new RegExp('<svg class="' + a.cls + '"[\\s\\S]*?</svg>'));
  return m ? { svg: m[0], sha: sha256(m[0]), at: a.at, css: a.css } : null;
}

/* what a card depends on, and nothing else forces a redraw: its words, its
   faces, its mark or its globe, and the layout below that sets them */
function key(p) {
  const of = p.says
    ? ['site', p.says, site.headline, GLOBE, globeKey(), SITE_FACES.map(k => FACE_SHA[k]), BASE, String(siteCardHTML)]
    : [p.t, p.s, p.k, p.c, p.d, p.surface, site.short, HOST, MARK_SHA,
       PIECE_FACES.map(k => FACE_SHA[k]), BASE, String(cardHTML)].concat(ART[p.slug] ? [(art(p) || {}).sha || '', (art(p) || {}).code || '', ART[p.slug], String(artCardHTML)] : []);
  return crypto.createHash('sha1').update(JSON.stringify(of)).digest('hex').slice(0, 12);
}

const SURFACE = { independent: 'Independent work', course: 'Coursework', personal: 'Personal interest' };

function esc(s) {
  return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;')
    .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

const FAMILY = {
  font:   'font-family:"InterVar";font-weight:100 900',
  serif:  'font-family:"SourceSerif4";font-weight:400 640',
  italic: 'font-family:"SourceSerif4";font-style:italic;font-weight:400',
  mono:   'font-family:"IBMPlexMono";font-weight:500'
};
function faceCSS(keys) {
  return keys.map(k => `@font-face{${FAMILY[k]};font-display:block;` +
    `src:url("data:font/woff2;base64,${faceBytes[k].toString('base64')}") format("woff2")}`).join('\n  ');
}
// the file is a whole SVG document; inline, only the element itself is wanted
const MARK_SVG = markBytes ? (String(markBytes).match(/<svg\b[\s\S]*<\/svg>/) || [''])[0] : '';

/* Both cards share one ground, one margin and one place for the name, so a
   piece's card reads as the same hand as the site's. The colours are the dark
   theme's own tokens in site.css. */
const BASE = `
  *{box-sizing:border-box;margin:0}
  body{position:relative;width:1200px;height:630px;overflow:hidden;background:#0d0e11;color:#f3f3f0;
    font-family:"InterVar",sans-serif}
  .name{position:absolute;left:64px;top:56px;font:400 48px/1.1 "SourceSerif4",serif;letter-spacing:-.012em}
  h1{font-family:"SourceSerif4",serif;font-weight:400;line-height:1.07;letter-spacing:-.028em;text-wrap:balance}
  em{letter-spacing:-.02em}`;

/* The card is a page rather than an image file so the type is set by the same
   engine that sets it everywhere else. */
function cardHTML(p) {
  const about = [p.k, p.c || SURFACE[p.surface], p.d].filter(Boolean).map(esc).join(' &middot; ');
  const n = String(p.t).length;
  return `<!DOCTYPE html><html><head><meta charset="utf-8">
<style>
  ${faceCSS(PIECE_FACES)}${BASE}
  .mark{position:absolute;right:64px;top:58px;width:48px;height:48px;color:#f3f3f0}
  .mark svg{display:block}
  .title{position:absolute;left:64px;right:64px;bottom:132px}
  h1{margin-left:-3px;font-size:${n > 46 ? 80 : n > 28 ? 92 : 108}px;max-width:1040px}
  .sub{font-size:32px;line-height:1.4;color:#b9bbc1;max-width:1000px;margin-top:24px;text-wrap:balance}
  .foot{position:absolute;left:64px;right:64px;bottom:48px;display:flex;justify-content:space-between;
    border-top:1px solid #2c2f36;padding-top:22px;font-size:25px;line-height:1.3;color:#9a9da5}
</style></head><body>
  <p class="name">${esc(site.short)}</p><span class="mark">${MARK_SVG}</span>
  <div class="title"><h1>${esc(p.t)}</h1>${p.s ? `<p class="sub">${esc(p.s)}</p>` : ''}</div>
  <div class="foot"><span>${about}</span><span>${esc(HOST)}</span></div>
</body></html>`;
}

/* A card with its piece's own drawing: the words keep to the left half. */
function artCardHTML(p, a) {
  const about = [p.k, p.c || SURFACE[p.surface], p.d].filter(Boolean).map(esc).join(' &middot; ');
  return `<!DOCTYPE html><html><head><meta charset="utf-8">
<style>
  ${faceCSS(PIECE_FACES)}${BASE}
  .art{position:absolute;left:0;top:0;width:1200px;height:527px;overflow:hidden}
  .art svg{position:absolute;display:block;fill:none;overflow:visible;${a.at || ''}}${a.css}
  .title{position:absolute;left:64px;bottom:132px}
  h1{margin-left:-3px;font-size:${String(p.t).length > 28 ? 84 : 104}px;max-width:640px}
  .sub{font-size:30px;line-height:1.35;color:#b9bbc1;max-width:600px;margin-top:22px;text-wrap:balance}
  .foot{position:absolute;left:64px;right:64px;bottom:48px;display:flex;justify-content:space-between;
    border-top:1px solid #2c2f36;padding-top:22px;font-size:25px;line-height:1.3;color:#9a9da5}
</style></head><body>
  <div class="art">${a.svg}</div><p class="name">${esc(site.short)}</p>
  <div class="title"><h1>${esc(p.t)}</h1>${p.s ? `<p class="sub">${esc(p.s)}</p>` : ''}</div>
  <div class="foot"><span>${about}</span><span>${esc(HOST)}</span></div>
</body></html>`;
}

/* The site card is what a link to the home page, the about page or the
   selected work shows before anyone clicks it. It carries three lines and
   nothing else: the name, the co-op term and the headline, all from
   content/pieces.json, beside the globe the first screen opens on. Nothing is
   typed here. The same lines are derived by preview_says() in build/build_site.py, and check
   48 holds the record written below to them, so a headline that moves without
   a redraw is named. */
const plain = h => String(h || '').replace(/<[^>]+>/g, '').trim();
const term = String(site.coop_term || '').trim() && 'Accounting and finance co-op, ' + String(site.coop_term).trim();
const siteCard = { slug: '__site', says: [String(site.short || '').trim(), term, plain(site.headline)].filter(Boolean) };

/* The globe on the card: painted in a box this many pixels wide, shown at this
   width, with its centre here. The box is smaller than the picture so lines
   and marks keep enough weight to read when the card is shown 300 wide. */
const GLOBE = { box: 600, shown: 1000, x: 1190, y: 324 };

function siteCardHTML(globe) {
  const line = esc(site.headline).replace(/&lt;(\/?)em&gt;/g, '<$1em>');
  return `<!DOCTYPE html><html><head><meta charset="utf-8">
<style>
  ${faceCSS(['font', 'serif', 'italic'])}${BASE}
  img{position:absolute;width:${GLOBE.shown}px;height:${GLOBE.shown}px;
    left:${GLOBE.x - GLOBE.shown / 2}px;top:${GLOBE.y - GLOBE.shown / 2}px}
  h1{position:absolute;left:61px;bottom:56px;width:640px;font-size:88px}
  em{color:#8fb6ee}
  .term{position:absolute;left:65px;top:122px;font:450 29px/1.3 "InterVar",sans-serif;letter-spacing:-.006em;color:#b9bbc1}
</style></head><body>
  <img src="${globe}" alt=""><p class="name">${esc(site.short)}</p>${term ? `<p class="term">${esc(term)}</p>` : ''}<h1>${line}</h1>
</body></html>`;
}

/* The home page's own globe and wood, as site.js and home.js paint them. Every request is
   answered from this tree or refused, so nothing here reaches the network. */
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json',
                '.svg': 'image/svg+xml', '.png': 'image/png', '.woff2': 'font/woff2', '.webmanifest': 'application/json' };
async function atHome(browser, take) {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2,
    reducedMotion: 'reduce', colorScheme: 'dark', serviceWorkers: 'block' });
  try {
    const origin = new URL(site.url).origin, refused = [];
    await ctx.route('**/*', route => {
      const u = new URL(route.request().url());
      const file = path.join(ROOT, path.normalize(decodeURIComponent(u.pathname)));
      const body = u.origin === origin && file.startsWith(ROOT + path.sep) ? readOr(file) : null;
      if (!body) { refused.push(u.href); return route.abort(); }
      return route.fulfill({ body, contentType: TYPES[path.extname(file)] || 'application/octet-stream' });
    });
    const page = await ctx.newPage();
    await page.addInitScript(() => { try { localStorage.setItem('theme', 'dark'); } catch (e) {} });
    await page.goto(origin + '/index.html', { waitUntil: 'load' });
    const got = await take(page);
    if (refused.length) throw new Error('the home page asked for ' + refused[0]);
    return got;
  } finally { await ctx.close(); }
}

function takeGlobe(browser) {
  return atHome(browser, async page => {
    await page.waitForFunction(() => {
      const g = document.getElementById('atlasmini');
      return g && g.__repaint && g.hasAttribute('data-contours-ms');
    }, null, { timeout: 20000 });
    const png = await page.evaluate(async ({ box }) => {
      const g = document.getElementById('atlasmini');
      await Promise.all(["500 9.5px 'IBMPlexMono'", "600 10px 'IBMPlexMono'"].map(f => document.fonts.load(f)));
      for (const k of ['width', 'height']) g.style.setProperty(k, box + 'px', 'important');
      g.style.setProperty('max-width', 'none', 'important');
      g.style.setProperty('aspect-ratio', 'auto', 'important');
      g.__repaint();
      const c = g.querySelector('canvas');
      return c.width === box * 2 && c.height === box * 2 ? c.toDataURL('image/png') : '';
    }, GLOBE);
    if (!png) throw new Error('the globe did not take the box the card asks for');
    return png;
  });
}

function takeWood(browser, at) {
  return atHome(browser, async page => {
    await page.waitForSelector('#audit.wooded', { state: 'attached', timeout: 20000 });
    return page.evaluate(({ scale, x, y }) => {
      /* the wood is four canvases: the mountain and the four great trees, each
         dark, and each lit, clipped at the cut-off. All are laid on one sheet */
      const plate = document.querySelector('#audit .wood'), o = plate.getBoundingClientRect();
      const q = Math.min(2, window.devicePixelRatio || 1);
      const out = document.createElement('canvas'); out.width = Math.round(o.width * q); out.height = Math.round(o.height * q);
      const g = out.getContext('2d');
      for (const cv of plate.querySelectorAll('canvas')) {
        const c = cv.getBoundingClientRect(), m = /inset\(0(?:px)? 0(?:px)? ([\d.]+)px/.exec(cv.style.clipPath || '');
        const cut = m ? parseFloat(m[1]) : 0, keep = c.height - cut;
        if (keep <= 0 || !cv.width || !cv.height) continue;
        g.drawImage(cv, 0, 0, cv.width, cv.height * keep / c.height, (c.left - o.left) * q, (c.top - o.top) * q, c.width * q, keep * q);
      }
      const tree = document.querySelectorAll('#audit .wd-t')[1].getBoundingClientRect().left - o.left;
      const line = document.querySelector('#audit .wd-cut:not(.loose)').getBoundingClientRect().bottom - o.top;
      return '<img alt="" src="' + out.toDataURL('image/png') + '" style="width:' + o.width * scale + 'px;left:' + (x - tree * scale) +
        'px;top:' + (y - line * scale) + 'px"><i style="top:' + (y - 1) + 'px"></i>';
    }, at);
  });
}

function plan() {
  const wanted = {};
  const todo = [];
  for (const p of pieces.concat([siteCard])) {
    const k = key(p);
    wanted[p.slug] = k;
    const out = p.slug === '__site'
      ? path.join(ROOT, 'og-card.png')
      : path.join(CARDS, p.slug + '.png');
    const was = old[p.slug] || {};
    if (was.key !== k || !fs.existsSync(out)) todo.push({ p, out });
  }
  return { wanted, todo };
}

function record(cards, order) {
  const out = {
    note: 'Written by build/cards.js, never by hand: for each link-preview card, the key it was drawn ' +
          'under, the host a piece\'s card prints and the digest of each face it was set in. Check 45 in ' +
          'build/build_site.py holds every host to the site address and every digest to the font file shipped.',
    cards: {}
  };
  // in the order the pieces are listed, so an identical run writes identical bytes
  for (const slug of order) if (cards[slug]) out.cards[slug] = cards[slug];
  fs.writeFileSync(STAMP, JSON.stringify(out, null, 1) + '\n');
}

(async () => {
  const { wanted, todo } = plan();
  if (process.argv.includes('--plan')) {
    process.stdout.write(JSON.stringify(todo.map(x => x.p.slug)) + '\n');
    return;
  }
  const lack = Object.keys(FACES).filter(k => !faceBytes[k]).map(k => FACES[k] + ' is missing');
  if (!markBytes) lack.push('cards/mark-card.svg is missing, run python3 build/build_site.py first');
  if (!globeKey()) lack.push('index.html or site.js does not carry the globe where this file looks for it');
  if (lack.length) {
    console.log('cannot draw cards: ' + lack.join('; '));
    process.exit(1);
  }
  fs.mkdirSync(CARDS, { recursive: true });
  // a card already current keeps its record as it stands
  const next = {};
  for (const slug of Object.keys(wanted)) {
    if (old[slug] && old[slug].key === wanted[slug]) next[slug] = old[slug];
  }

  // a card for a piece that no longer exists is dead weight in the repository
  for (const f of fs.readdirSync(CARDS)) {
    if (f.endsWith('.png') && !(f.replace(/\.png$/, '') in wanted)) {
      fs.unlinkSync(path.join(CARDS, f));
      console.log('removed stale card ' + f);
    }
  }

  if (!todo.length) {
    record(next, Object.keys(wanted));
    console.log('every card is current, nothing drawn');
    return;
  }

  const { chromium } = require('playwright');
  const browser = await chromium.launch(
    process.env.PW_CHROMIUM ? { executablePath: process.env.PW_CHROMIUM } : {});
  const ctx = await browser.newContext({
    viewport: { width: 1200, height: 630 }, deviceScaleFactor: 1
  });
  // the card is sealed: anything it asks the network for is refused, and
  // a card that asked is not recorded
  let asked = [];
  await ctx.route('**/*', route => { asked.push(route.request().url()); return route.abort(); });
  const page = await ctx.newPage();
  let drawn = 0;
  for (const { p, out } of todo) {
    try {
      asked = [];
      const drawing = art(p);
      if (ART[p.slug] && !drawing) throw new Error('its page no longer carries the drawing the card shows');
      if (drawing && drawing.home) drawing.svg = await takeWood(browser, drawing.home);
      await page.setContent(p.says ? siteCardHTML(await takeGlobe(browser)) : drawing ? artCardHTML(p, drawing) : cardHTML(p), { waitUntil: 'load' });
      await page.evaluate(() => Promise.all([document.fonts.ready].concat([...document.images].map(i => i.decode()))));
      const face = await page.evaluate(() => Array.from(document.fonts).map(f => f.status));
      if (face.length !== (p.says ? 3 : 2) || face.some(x => x !== 'loaded')) {
        throw new Error('an embedded face did not load (' + (face.join(', ') || 'no face') + ')');
      }
      if (asked.length) throw new Error('the card asked for ' + asked[0]);
      // type that no longer fits its place is a fault in the card, not a card
      const fits = await page.evaluate(() => {
        const n = (document.querySelector('.term') || document.querySelector('.name')).getBoundingClientRect(), h = document.querySelector('h1').getBoundingClientRect();
        return h.top >= n.bottom + 24 && document.querySelector('h1').scrollWidth <= document.querySelector('h1').clientWidth;
      });
      if (!fits) throw new Error('its words no longer fit');
      await page.screenshot({ path: out });
      next[p.slug] = { key: wanted[p.slug] };
      if (!p.says) next[p.slug].host = HOST;
      for (const k of p.says ? SITE_FACES : PIECE_FACES) next[p.slug][k] = FACE_SHA[k];
      // the site card records the words it drew, which check 48 reads back
      if (p.says) next[p.slug].says = p.says;
      else if (drawing) next[p.slug].art = drawing.sha;
      else next[p.slug].mark = MARK_SHA;
      drawn++;
    } catch (e) {
      console.log('could not draw a card for ' + p.slug + ': ' + e.message);
      // no record: try again next run rather than record a lie
    }
  }
  await browser.close();
  record(next, Object.keys(wanted));
  console.log(`drew ${drawn} card(s) of ${pieces.length + 1}`);
  if (drawn !== todo.length) process.exit(1);
})();
