// PW_MODULE for supplemental runs of build/audit.js --all in disposable
// site archives. Keep the native audit record separate. Every page already
// gets 1280 and 320 contexts. Also load it at 390 in a fresh context.
const { chromium } = require('playwright');
const theme = process.env.AUDIT_THEME;
if (!['light', 'dark'].includes(theme)) throw Error('Set AUDIT_THEME to light or dark');

async function setTheme(ctx) {
  await ctx.addInitScript(t => {
    try {
      if (!localStorage.getItem('theme')) localStorage.setItem('theme', t);
    } catch {}
  }, theme);
  return ctx;
}

exports.chromium = {
  async launchPersistentContext(dir, opts) {
    return setTheme(await chromium.launchPersistentContext(dir, { ...opts, colorScheme: theme }));
  },
  async launch(opts) {
    const browser = await chromium.launch(opts);
    const newContext = browser.newContext.bind(browser);
    browser.newContext = async options => {
      const themed = { ...options, colorScheme: theme };
      const ctx = await setTheme(await newContext(themed));
      if (options?.viewport?.width === 320) {
        const close = ctx.close.bind(ctx);
        ctx.close = async () => {
          const url = ctx.pages()[0].url();
          await close();
          const phone = await setTheme(await newContext({
            ...themed, viewport: { width: 390, height: 844 }
          }));
          const page = await phone.newPage();
          const errors = [];
          page.on('pageerror', error => errors.push(error.message));
          const response = await page.goto(url, { waitUntil: 'networkidle' });
          await page.waitForTimeout(500);
          const [width, scheme] = await page.evaluate(() => [
            document.documentElement.scrollWidth, document.documentElement.dataset.theme
          ]);
          const record = { page: new URL(url).pathname, theme, scheme, width, errors, status: response.status() };
          console.log('phone', JSON.stringify(record));
          if (!response.ok() || width > 390 || !width || errors.length || (scheme && scheme !== theme))
            process.exitCode = 1;
          await phone.close();
        };
      }
      return ctx;
    };
    return browser;
  }
};
