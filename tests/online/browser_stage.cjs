// specs/087 T021: New film with 3D scenes and Settings → Blender in a real browser. argv: base email password shot.png
let pw;
try { pw = require("playwright-core"); } catch { process.exit(77); }
const [base, email, password, shot] = process.argv.slice(2);
(async () => {
  let browser;
  try { browser = await pw.chromium.launch(process.env.STUDIO_CHROME ? { executablePath: process.env.STUDIO_CHROME } : {}); }
  catch { process.exit(77); }
  const page = await browser.newPage({ viewport: { width: 1100, height: 900 } });
  const errors = [], out = {};
  page.on("pageerror", (e) => errors.push(String(e)));
  await page.goto(`${base}/#/login`);
  await page.fill("#email", email);
  await page.fill("#password", password);
  await page.click("button[type=submit]");
  await page.waitForSelector("#acct summary.user-btn", { state: "attached" });
  await page.goto(`${base}/#/settings/general`);
  await page.waitForSelector("#blender-box");
  out.state = await page.textContent("#bl-state");
  await page.click("#bl-test");
  await page.waitForFunction(() => (document.getElementById("bl-msg")?.textContent || "").length > 3 || document.getElementById("bl-state"));
  await page.waitForTimeout(500);
  out.msg = await page.textContent("#bl-msg");
  if (shot) await (await page.$("#blender-box")).screenshot({ path: shot + "-settings.png" });
  await page.goto(`${base}/#/new`);
  await page.waitForSelector('input[name="engine"][value="remotion"]', { state: "attached" });
  await page.evaluate(() => /** @type {any} */ (document.querySelector('input[name="engine"][value="remotion"]')).click());
  await page.waitForSelector("#rm-stage", { state: "attached" });
  out.enabled = await page.isEnabled("#rm-stage");
  if (out.enabled) {
    await page.check("#rm-stage");
    out.renderers = await page.$$eval('input[type=radio][value="fframes"], input[type=radio][value="remotion"][name*="render"]',
      (xs) => xs.map((x) => [x.value, x.checked, x.disabled]));
  } else out.why = await page.textContent("#rm-stage-why");
  if (shot) await page.screenshot({ path: shot + "-new.png", fullPage: true });
  await page.setViewportSize({ width: 360, height: 740 });
  out.wide = await page.evaluate(() => document.documentElement.scrollWidth);
  await browser.close();
  console.log(JSON.stringify({ errors, ...out }));
})().catch((e) => { console.error(e); process.exit(1); });
