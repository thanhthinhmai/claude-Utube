// The sign-in page in a real browser (specs/090). Called by test_us4.py. argv: base owner password member newPassword.
let pw;
try { pw = require("playwright-core"); } catch { process.exit(77); }
const [base, owner, password, member, newPassword] = process.argv.slice(2);
(async () => {
  let browser;
  try { browser = await pw.chromium.launch(process.env.STUDIO_CHROME ? { executablePath: process.env.STUDIO_CHROME } : {}); }
  catch { process.exit(77); }
  const page = await browser.newPage({ viewport: { width: 360, height: 740 } });
  page.setDefaultTimeout(8000);
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("dialog", (d) => { errors.push(`browser dialog: ${d.message()}`); d.dismiss(); });
  const wide = async () => page.evaluate(() => document.documentElement.scrollWidth);
  for (const old of ["forgot", "reset/abc"]) {                   // FR-001: old addresses lead to sign-in
    await page.goto(`${base}/#/${old}`);
    await page.waitForFunction(() => location.hash === "#/login");
    await page.waitForSelector("text=Ask the studio owner.");
    await page.goto("about:blank");
  }
  await page.goto(`${base}/#/settings/users`);                   // FR-007: asked for a page, not signed in
  await page.waitForFunction(() => location.hash.startsWith("#/login?next="));
  await page.waitForSelector("text=app reset-password");
  if (await page.locator('a[href*="forgot"]').count()) errors.push("the forgot link is still there");
  let w = await wide();
  if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/login.png` });
  const signIn = async (email, pass) => {
    await page.fill("#email", email); await page.fill("#password", pass); await page.click("button[type=submit]");
  };
  await signIn(owner, password);
  await page.waitForSelector(".users li[data-id]");                       // back on the page asked for
  if (await page.evaluate(() => location.hash) !== "#/settings/users") errors.push("not back on the page asked for");
  const row = page.locator(".users li", { hasText: member });
  const open = async () => { await row.locator("summary").click(); await row.locator("button[data-act=password]").click(); };
  await open();
  await page.waitForSelector("dialog[open] #ask-pw[type=password]");
  await page.keyboard.press("Escape");                           // cancelled: nothing is sent
  await page.waitForSelector("dialog", { state: "detached" });
  await open();
  await page.fill("#ask-pw", newPassword);
  if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/dialog.png` });
  await page.keyboard.press("Enter");
  await page.waitForSelector("text=New password set for");
  w = Math.max(w, await wide());
  await page.goto(`${base}/#/login`);                            // FR-011: signed in already
  await page.waitForFunction(() => location.hash === "#/");
  await page.goto(`${base}/#/settings/users`);
  await page.waitForSelector(".users li[data-id]");
  await page.click("#acct summary.user-btn");
  await page.click("#acct [data-logout]");                       // FR-012: signing out forgets the page
  await page.waitForFunction(() => location.hash === "#/login" && !!document.getElementById("password"));
  await signIn(member, newPassword);
  await page.waitForSelector("#acct >> text=films left this month");
  await page.goto(`${base}/#/settings`);                         // FR-013: a member on the owner's page
  await page.waitForSelector("text=Only the owner can open this");
  if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/member.png` });
  await page.click("text=Back to the studio");
  await page.waitForFunction(() => location.hash === "#/");
  await page.click("#acct summary.user-btn");
  await page.click("#acct [data-logout]");
  await page.waitForFunction(() => location.hash === "#/login" && !!document.getElementById("password"));
  for (let i = 0; i < 5; i++) {
    await signIn("nobody@example.com", "wrong password!");
    await page.waitForSelector("#msg >> text=Wrong email or password.");
    await page.evaluate(() => { document.getElementById("msg").textContent = ""; });
  }
  await signIn("nobody@example.com", "wrong password!");
  await page.waitForSelector("#msg >> text=Try again in 1");       // 15 or 16 minutes
  if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/locked.png` });
  await browser.close();
  console.log(JSON.stringify({ errors, wide: w }));
})().catch((e) => { console.error(e); process.exit(1); });
