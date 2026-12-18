// usage: node shot.js jobs.json outdir
// job: {name, page, sel?, text?, widths:[..], themes:[..], pad?, full?, scroll?, before?}
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const [, , jobsFile, outDir] = process.argv;
const jobs = JSON.parse(fs.readFileSync(jobsFile, 'utf8'));
fs.mkdirSync(outDir, { recursive: true });
(async () => {
  const browser = await chromium.launch({ executablePath: process.env.PW_CHROMIUM });
  for (const j of jobs) {
    for (const theme of j.themes || ['light', 'dark']) {
      for (const w of j.widths || [1280]) {
        const ctx = await browser.newContext({ viewport: { width: w, height: 900 }, deviceScaleFactor: j.dpr || 1, colorScheme: theme, reducedMotion: 'reduce' });
        await ctx.addInitScript(t => { try { localStorage.setItem('theme', t); localStorage.setItem('theme.seen', '1'); } catch (e) {} }, theme);
        // Reproduce the same randomized exercise in both Study System captures.
        if (j.seed) await ctx.addInitScript(seed => {
          Math.random = () => ((seed = (Math.imul(1664525, seed) + 1013904223) >>> 0) / 4294967296);
        }, j.seed);
        const page = await ctx.newPage();
        await page.goto('http://127.0.0.1:' + (process.env.PORT || '8765') + '/' + j.page, { waitUntil: 'load' });
        await page.evaluate(t => document.documentElement.setAttribute('data-theme', t), theme).catch(() => {});
        if (j.before) await page.evaluate(j.before);
        await page.waitForTimeout(j.wait || 600);
        const file = path.join(outDir, `${j.name}-${theme}-${w}.png`);
        try {
          let loc = null;
          if (j.sel) loc = page.locator(j.sel).nth(j.nth || 0);
          else if (j.text) loc = page.getByText(j.text, { exact: false }).first();
          if (loc) {
            await loc.scrollIntoViewIfNeeded({ timeout: 5000 });
            await page.waitForTimeout(300);
            const b = await loc.boundingBox();
            const pad = j.pad ?? 16;
            const up = j.up ?? pad, down = j.down ?? pad;
            if (j.elementOnly) await loc.screenshot({ path: file });
            else {
              const sx = await page.evaluate(() => [scrollX, scrollY]);
              const clip = { x: 0, y: Math.max(0, b.y + sx[1] - up), width: w, height: Math.min(b.height + up + down, 3000) };
              await page.screenshot({ path: file, clip, fullPage: true });
            }
          } else {
            await page.screenshot({ path: file, fullPage: !!j.full });
          }
          console.log('ok', file);
        } catch (e) { process.exitCode = 1; console.log('FAIL', file, e.message.split('\n')[0]); }
        await ctx.close();
      }
    }
  }
  await browser.close();
})();
