// specs/058: choose several films or styles and delete them. argv: base email password.
let pw;
try { pw = require("playwright-core"); } catch { process.exit(77); }
const [base, email, password] = process.argv.slice(2);
(async () => {
  let browser;
  try { browser = await pw.chromium.launch(process.env.STUDIO_CHROME ? { executablePath: process.env.STUDIO_CHROME } : {}); }
  catch { process.exit(77); }
  const page = await browser.newPage({ viewport: { width: 360, height: 740 } });
  const errors = [], dialogs = [];
  let answers = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("dialog", async (d) => { dialogs.push(d.message()); (answers.shift() ? d.accept() : d.dismiss()); });
  await page.goto(`${base}/#/login`);
  await page.fill("#email", email);
  await page.fill("#password", password);
  await page.click("button[type=submit]");
  await page.waitForSelector("#acct summary.user-btn");
  const out = {};
  const names = () => page.$$eval(".grid .card[data-sel]", (cs) => cs.map((c) => c.dataset.sel));

  // Films: tick three, dismiss the confirm, then accept it
  await page.goto(`${base}/#/films`);
  await page.waitForSelector("#sel-start");
  out.filmsBefore = await names();
  out.barHiddenAtStart = await page.isHidden("#sel-bar");
  await page.click("#sel-start");
  out.delDisabledAtZero = await page.isDisabled("#sel-del");
  for (const n of ["film-a", "film-b", "film-c"]) await page.click(`.card[data-sel="${n}"]`);
  out.stayedOnFilms = page.url().endsWith("#/films");
  out.delText = await page.textContent("#sel-del");
  answers = [false];
  await page.click("#sel-del");
  await page.waitForTimeout(300);
  out.filmsAfterCancel = await names();
  answers = [true];
  await page.click("#sel-del");
  await page.waitForSelector("#sel-msg");
  out.filmsMsg = (await page.textContent("#sel-msg")).replace(/\s+/g, " ").trim();
  out.filmsAfter = await names();

  // Styles: select all, cancel the bar, then select all and delete
  await page.goto(`${base}/#/styles`);
  await page.waitForSelector("#sel-start");
  await page.click("#sel-start");
  await page.click("#sel-all");
  out.stylesCount = await page.textContent("#sel-count");
  await page.click("#sel-cancel");
  out.ticksAfterCancel = await page.locator(".card.picked").count();
  await page.click(".card[data-sel='style-a'] strong");      // not selecting: opens the style
  await page.waitForURL(/#\/styles\/style-a$/);
  await page.waitForSelector("text=STYLE.md");                // let the style page finish before going back
  out.openedStyle = true;
  await page.goto(`${base}/#/styles`);
  await page.waitForSelector("#sel-start");
  await page.click("#sel-start");
  await page.click("#sel-all");
  answers = [true];
  await page.click("#sel-del");
  await page.waitForSelector("#sel-msg");
  out.stylesMsg = (await page.textContent("#sel-msg")).replace(/\s+/g, " ").trim();
  out.stylesAfter = await names();
  out.wide = await page.evaluate(() => document.documentElement.scrollWidth);
  out.dialogs = dialogs;
  out.errors = errors;
  await browser.close();
  console.log(JSON.stringify(out));
})().catch((e) => { console.error(e); process.exit(1); });
