/* Render one link-preview card per piece, plus the site card.

   Every social platform, every chat app and every search result that shows a
   picture reads og:image. Without one, a link to this site pastes as a bare
   grey rectangle. The card is drawn from content/pieces.json in the site's own
   typography, so editing a title in the editor updates the card too.

   Only cards whose inputs changed are redrawn, on the same principle as the
   measurement step: the browser is expensive, so it opens for work that
   actually needs doing.

   The card is sealed like every page: the typeface is the self-hosted subset,
   read from disk and embedded as a data URI, and the mark is the monogram's
   card reduction, read from cards/mark-card.svg, which the build writes from
   build/marks.py and the repository carries (this step runs before the build,
   so it reads the file rather than the module). Any request the card page
   tries to make is refused and the card is not recorded. A card is recorded
   only once the embedded face has actually loaded, so a card can no longer be
   set in a system fallback and still be called current.

   usage: node build/cards.js          draw the cards that are stale
          node build/cards.js --plan   print the stale cards as JSON, draw nothing */
const crypto = require('crypto');
const fs = require('fs');
const path = require('path');

const ROOT  = path.dirname(__dirname);
const CARDS = path.join(ROOT, 'cards');
const STAMP = path.join(ROOT, 'content', 'cards.json');
const FONT  = path.join(ROOT, 'InterVariable-sub.woff2');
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

const fontBytes = readOr(FONT);
const markBytes = readOr(MARK);
const FONT_SHA = fontBytes ? sha256(fontBytes) : '';
const MARK_SHA = markBytes ? sha256(markBytes) : '';

// the record per card: the key it was drawn under, and the host and font it
// was drawn with, which check 45 in build/build_site.py holds to the site
const oldRec = readJSON(STAMP, {});
const old = (oldRec && typeof oldRec.cards === 'object') ? oldRec.cards : {};

/* what a card depends on, and nothing else forces a redraw */
function key(p) {
  // the site card's proof line joins the key only where there is one, so
  // every piece's card keeps the key it was drawn under
  return crypto.createHash('sha1')
    .update(JSON.stringify([p.t, p.s, p.k, p.c, p.d, site.short, site.url, site.coop_term,
                            MARK_SHA, FONT_SHA, 'v3'].concat(p.proof ? [p.proof] : [])))
    .digest('hex').slice(0, 12);
}

const SURFACE = { independent: 'Independent work', course: 'Coursework', personal: 'Personal interest' };

function esc(s) {
  return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;')
    .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

const FONT_B64 = fontBytes ? fontBytes.toString('base64') : '';
// the file is a whole SVG document; inline, only the element itself is wanted
const MARK_SVG = markBytes ? (String(markBytes).match(/<svg\b[\s\S]*<\/svg>/) || [''])[0] : '';

/* The card is a page rather than an image file so the type is set by the same
   engine that sets it everywhere else, with the same fallback stack. */
function cardHTML(p) {
  const kicker = [p.k, p.c || SURFACE[p.surface], p.d].filter(Boolean).map(esc).join(' &middot; ');
  const title = esc(p.t || site.short);
  const sub = esc(p.s || '');
  const proof = esc(p.proof || '');
  return `<!DOCTYPE html><html><head><meta charset="utf-8">
<style>
  @font-face{font-family:"InterVar";font-weight:100 900;font-display:block;
    src:url("data:font/woff2;base64,${FONT_B64}") format("woff2")}
  *{box-sizing:border-box;margin:0}
  body{width:1200px;height:630px;background:#faf9f6;color:#16150f;
    font-family:"InterVar",-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;
    display:flex;flex-direction:column;justify-content:space-between;
    padding:72px 80px;border-left:16px solid #16150f}
  .kicker{font-size:23px;font-weight:650;letter-spacing:.13em;text-transform:uppercase;color:#6f6c63}
  h1{font-size:${title.length > 46 ? 68 : title.length > 28 ? 82 : 96}px;line-height:1.04;
     letter-spacing:-.03em;font-weight:700;max-width:15ch}
  .sub{font-size:31px;line-height:1.35;color:#55524a;max-width:30ch;margin-top:26px;font-weight:400}
  .proof{font-size:25px;line-height:1.35;color:#16150f;margin-top:18px;padding-left:18px;
    border-left:4px solid #16150f;font-weight:520}
  .foot{display:flex;align-items:center;gap:18px;border-top:1px solid #ddd9cf;padding-top:26px}
  .mark{display:block;width:48px;height:48px;background:#16150f;color:#faf9f6;flex:none}
  .mark svg{display:block}
  .who{font-size:27px;font-weight:640}
  .host{margin-left:auto;font-size:24px;color:#6f6c63}
</style></head><body>
  <div><p class="kicker">${kicker}</p></div>
  <div><h1>${title}</h1>${sub ? `<p class="sub">${sub}</p>` : ''}${proof ? `<p class="proof">${proof}</p>` : ''}</div>
  <div class="foot">
    <span class="mark">${MARK_SVG}</span>
    <span class="who">${esc(site.short)}</span>
    <span class="host">${esc(HOST)}</span>
  </div>
</body></html>`;
}

/* The site card is what a link to the home page, the about page or the
   selected work shows before anyone clicks it, so it says who is available
   and for when, and the paid work the resume leads with: the eyebrow and the
   co-op term from content/pieces.json, the first experience carrying a proof
   in content/resume.json, in the resume's own words. Nothing is typed here.
   The same four lines are derived by preview_says() in build/build_site.py,
   and check 46 holds the record written below to them, so a term or a proof
   that moves without a redraw is named. */
const resume = readJSON(path.join(ROOT, 'content', 'resume.json'), {});
function siteSays() {
  const kicker = String(site.eyebrow || '').replace(/<[^>]+>/g, '').trim() || 'Portfolio';
  const term = String(site.coop_term || '').trim();
  const sub = term ? 'Available for co-op, ' + term : 'Research, interactive study tools and references';
  let proof = '';
  for (const e of (resume.experience || [])) {
    const pr = e.proof || {};
    if (pr.value && pr.unit) {
      const role = [String(e.title || '').trim(), String(e.employer || '').trim()].filter(Boolean).join(', ');
      let fig = String(pr.value).trim() + ' ' + String(pr.unit).trim();
      if (String(pr.when || '').trim()) fig += ', ' + String(pr.when).trim();
      proof = [role, fig].filter(Boolean).join(' \u00b7 ');
      break;
    }
  }
  return [kicker, site.short, sub, proof];
}
const SAYS = siteSays();
const siteCard = {
  t: SAYS[1], s: SAYS[2], proof: SAYS[3], says: SAYS,
  k: SAYS[0], c: '', d: '', surface: '', slug: '__site'
};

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
          'under and the host and typeface it was drawn with. Check 45 in build/build_site.py holds ' +
          'every host to the site address and every font digest to the shipped InterVariable-sub.woff2.',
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
  if (!fontBytes || !markBytes) {
    console.log('cannot draw cards: ' + (fontBytes ? '' : 'InterVariable-sub.woff2 is missing; ') +
                (markBytes ? '' : 'cards/mark-card.svg is missing, run python3 build/build_site.py first'));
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
      await page.setContent(cardHTML(p), { waitUntil: 'load' });
      await page.evaluate(() => document.fonts.ready);
      const face = await page.evaluate(() =>
        Array.from(document.fonts).filter(f => f.family.replace(/"/g, '') === 'InterVar').map(f => f.status));
      if (face.length !== 1 || face[0] !== 'loaded') {
        throw new Error('the embedded face did not load (' + (face.join(', ') || 'no face') + ')');
      }
      if (asked.length) throw new Error('the card asked for ' + asked[0]);
      await page.screenshot({ path: out });
      next[p.slug] = { key: wanted[p.slug], host: HOST, font: FONT_SHA, mark: MARK_SHA };
      // the site card records the words it drew, which check 46 reads back
      if (p.says) next[p.slug].says = p.says;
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
