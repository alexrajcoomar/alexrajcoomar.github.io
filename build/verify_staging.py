#!/usr/bin/env python3
"""Verify the Long Room staging branch.

Checks the generator, the em dash rule, token contrast, sealed origin,
idle frames, and a Playwright pass across widths and themes.

usage: python3 build/verify_staging.py
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "content" / "staging-verify.json"


def run(cmd, cwd=ROOT):
    proc = subprocess.run(cmd, cwd=cwd, text=True, capture_output=True)
    return proc.returncode, proc.stdout, proc.stderr


def rel_luminance(hex_color):
    hex_color = hex_color.lstrip("#")
    rgb = [int(hex_color[i : i + 2], 16) / 255 for i in (0, 2, 4)]

    def chan(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = [chan(c) for c in rgb]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    l1, l2 = rel_luminance(a), rel_luminance(b)
    lighter, darker = max(l1, l2), min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


def tokens_from_css():
    css = (ROOT / "working-file.css").read_text(encoding="utf-8")
    light = {}
    dark = {}
    block = re.search(r":root\{(.*?)\n\}", css, re.S).group(1)
    for name, value in re.findall(r"--([a-z0-9-]+):\s*(#[0-9a-fA-F]{6})", block):
        light[name] = value
    dark_block = re.search(r':root\[data-theme="dark"\]\{(.*?)\n\}', css, re.S).group(1)
    dark = dict(light)
    for name, value in re.findall(r"--([a-z0-9-]+):\s*(#[0-9a-fA-F]{6})", dark_block):
        dark[name] = value
    return light, dark


def contrast_report():
    light, dark = tokens_from_css()
    pairs = [
        ("ink", "paper", 4.5),
        ("ink-2", "paper", 4.5),
        ("ink-3", "paper", 4.5),
        ("ink", "panel", 4.5),
        ("ink-2", "panel", 4.5),
        ("ink-3", "panel", 4.5),
        ("carbon", "paper", 4.5),
        ("pencil", "paper", 4.5),
        ("edge", "paper", 3.0),
        ("edge", "panel", 3.0),
    ]
    rows = []
    ok = True
    for theme, tokens in (("light", light), ("dark", dark)):
        for fg, bg, floor in pairs:
            ratio = contrast(tokens[fg], tokens[bg])
            passed = ratio + 1e-9 >= floor
            ok = ok and passed
            rows.append(
                {
                    "theme": theme,
                    "fg": fg,
                    "bg": bg,
                    "ratio": round(ratio, 2),
                    "floor": floor,
                    "pass": passed,
                }
            )
    return ok, rows


def emdash_scan():
    dash = "\u2014"
    owned = [
        "STAGING_REVIEW.md",
        "working-file.css",
        "working-file.js",
        "working-file-chrome.css",
        "build/working_file.py",
        "build/verify_staging.py",
        "index.html",
        "library.html",
        "selected.html",
        "about.html",
        "resume.html",
        "research.html",
        "coursework.html",
        "tools.html",
        "404.html",
    ]
    hits = []
    for name in owned:
        path = ROOT / name
        if path.exists() and dash in path.read_text(encoding="utf-8"):
            hits.append(name)
    code, out, err = run([sys.executable, "build/emdash.py"])
    return code == 0 and not hits, {"owned_hits": hits, "emdash_py": out.strip(), "stderr": err.strip()}


def generator_idempotent():
    code1, out1, err1 = run([sys.executable, "build/working_file.py"])
    code2, out2, err2 = run([sys.executable, "build/working_file.py"])
    ok = code1 == 0 and code2 == 0 and "rewrote: nothing" in out2
    return ok, {"first": out1.strip(), "second": out2.strip(), "err": (err1 + err2).strip()}


PLAYWRIGHT = r"""
const { chromium } = require(process.env.WF_PW);
const base = process.env.WF_BASE;
const widths = [320, 390, 768, 1440];
const themes = ["dark", "light"];
const pages = ["index.html", "library.html", "selected.html", "resume.html", "about.html"];

(async () => {
  const browser = await chromium.launch({
    executablePath: process.env.WF_CHROME,
    args: ["--no-sandbox", "--disable-gpu"],
  });
  const errors = [];
  const external = [];
  let idleFrames = 0;

  for (const theme of themes) {
    for (const width of widths) {
      for (const path of pages) {
        const page = await browser.newPage({ viewport: { width, height: 860 } });
        page.on("pageerror", (err) => errors.push(path + " " + theme + " " + width + " pageerror " + err.message));
        page.on("console", (msg) => {
          if (msg.type() === "error") errors.push(path + " " + theme + " " + width + " console " + msg.text());
        });
        page.on("request", (req) => {
          const url = req.url();
          if (!url.startsWith(base) && !url.startsWith("data:")) external.push(url);
        });
        const res = await page.goto(base + "/" + path + "?theme=" + theme, { waitUntil: "networkidle" });
        if (!res || !res.ok()) errors.push(path + " status " + (res && res.status()));
        const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
        if (overflow > 1) errors.push("overflow " + width + " " + theme + " " + path + " " + overflow);
        await page.close();
      }
    }
  }

  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  page.on("pageerror", (err) => errors.push("e2e pageerror " + err.message));
  page.on("console", (msg) => { if (msg.type() === "error") errors.push("e2e console " + msg.text()); });
  page.on("request", (req) => {
    const url = req.url();
    if (!url.startsWith(base) && !url.startsWith("data:")) external.push(url);
  });

  await page.addInitScript(() => {
    window.__raf = 0;
    const orig = window.requestAnimationFrame;
    window.requestAnimationFrame = function (cb) {
      window.__raf += 1;
      return orig.call(window, cb);
    };
  });
  await page.goto(base + "/index.html?desk=audit", { waitUntil: "networkidle" });
  const desk = await page.getAttribute('[data-desk="audit"]', "aria-selected");
  if (desk !== "true") errors.push("desk=audit did not select");
  const brief = await page.locator('[data-brief="audit"]').isVisible();
  if (!brief) errors.push("audit briefing hidden");

  await page.click('[data-claim="dollarama"] .claim-open');
  const chain = await page.locator("#chain-dollarama").isVisible();
  const chainText = await page.locator("#chain-dollarama").innerText();
  if (!chain || !chainText.includes("62.46")) errors.push("dollarama chain missing 62.46");

  await page.click('[data-claim="sino-forest"] .claim-open');
  const sino = await page.locator("#chain-sino-forest").innerText();
  if (!sino.includes("-1.95") && !sino.includes("1.95")) errors.push("sino chain missing score");

  await page.keyboard.press("/");
  await page.fill("#wf-q", "audit");
  const hit = await page.locator("#wf-hits a").first().textContent();
  if (!hit) errors.push("palette empty");
  await page.keyboard.press("Escape");

  await page.goto(base + "/library.html?theme=light", { waitUntil: "networkidle" });
  await page.focus("#wf-map");
  await page.keyboard.press("ArrowRight");
  const inspector = await page.locator("#wf-map-card h3").innerText();
  if (!inspector || inspector === "Inspector") errors.push("keyboard map did not inspect");
  const hop = page.locator("#wf-map-card .hop").first();
  if (await hop.count()) {
    const before = inspector;
    await hop.click();
    const after = await page.locator("#wf-map-card h3").innerText();
    if (after === before) errors.push("inspector hop did not change piece");
  }
  await page.click('[data-filter="kind"][data-value="tool"]');
  const shown = await page.locator(".card:not([hidden])").count();
  if (shown !== 12) errors.push("tool filter showed " + shown);

  await page.goto(base + "/index.html", { waitUntil: "networkidle" });
  await page.waitForTimeout(400);
  await page.evaluate(() => { window.__raf = 0; });
  await page.waitForTimeout(1000);
  idleFrames = await page.evaluate(() => window.__raf || 0);
  if (idleFrames !== 0) errors.push("idle frames " + idleFrames);

  await browser.close();
  const result = { errors, external: [...new Set(external)], idleFrames };
  process.stdout.write(JSON.stringify(result));
  process.exit(errors.length || result.external.length ? 1 : 0);
})().catch((err) => {
  console.error(err);
  process.exit(1);
});
"""


def ensure_playwright():
    marker = Path("/tmp/wf-pw/node_modules/playwright-core")
    if marker.exists():
        return str(marker)
    Path("/tmp/wf-pw").mkdir(parents=True, exist_ok=True)
    subprocess.check_call(
        ["npm", "install", "--no-fund", "--no-audit", "playwright-core@1.49.1"],
        cwd="/tmp/wf-pw",
    )
    return str(marker)


def browser_checks():
    ensure_playwright()
    server = subprocess.Popen(
        [sys.executable, "-m", "http.server", "8766"],
        cwd=ROOT,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    time.sleep(0.4)
    env = os.environ.copy()
    env["WF_PW"] = "/tmp/wf-pw/node_modules/playwright-core"
    env["WF_BASE"] = "http://127.0.0.1:8766"
    env["WF_CHROME"] = "/usr/bin/google-chrome"
    try:
        proc = subprocess.run(
            ["node", "-e", PLAYWRIGHT],
            cwd=ROOT,
            text=True,
            capture_output=True,
            env=env,
        )
    finally:
        server.terminate()
        try:
            server.wait(timeout=3)
        except subprocess.TimeoutExpired:
            server.kill()
    payload = {}
    if proc.stdout.strip():
        try:
            payload = json.loads(proc.stdout)
        except json.JSONDecodeError:
            payload = {"raw": proc.stdout, "stderr": proc.stderr}
    else:
        payload = {"stderr": proc.stderr, "code": proc.returncode}
    ok = proc.returncode == 0
    return ok, payload


def main():
    report = {"checks": {}}
    ok_gen, gen = generator_idempotent()
    report["checks"]["generator"] = {"pass": ok_gen, **gen}
    ok_dash, dash = emdash_scan()
    report["checks"]["emdash"] = {"pass": ok_dash, **dash}
    ok_con, rows = contrast_report()
    report["checks"]["contrast"] = {"pass": ok_con, "pairs": rows}
    ok_br, browser = browser_checks()
    report["checks"]["browser"] = {"pass": ok_br, **browser}
    report["pass"] = ok_gen and ok_dash and ok_con and ok_br
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"pass": report["pass"], "generator": ok_gen, "emdash": ok_dash, "contrast": ok_con, "browser": ok_br}, indent=2))
    if not ok_con:
        for row in rows:
            if not row["pass"]:
                print("contrast fail", row)
    if not ok_br:
        print(json.dumps(browser, indent=2)[:4000])
    return 0 if report["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
