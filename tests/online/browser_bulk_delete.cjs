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

  const opac = (n) => page.$eval(`.card[data-sel="${n}"] .sel-box`, (e) => getComputedStyle(e).opacity);
  const box = (n) => page.click(`.card[data-sel="${n}"] .sel-box`);
  await page.setViewportSize({ width: 1100, height: 800 });     // hover needs a mouse-sized page

  // Films: hover shows one box; ticking it shows them all; dismiss the confirm, then accept it
  await page.goto(`${base}/#/films`);
  await page.waitForSelector(".card .sel-box");
  out.filmsBefore = await names();
  out.noSelectButton = await page.locator("#sel-start").count() === 0;
  out.barHiddenAtStart = await page.isHidden("#sel-bar");
  await page.mouse.move(0, 0);
  await page.waitForTimeout(200);
  out.boxHidden = await opac("film-a");
  await page.hover('.card[data-sel="film-a"]');
  await page.waitForTimeout(200);
  out.boxOnHover = await opac("film-a");
  await box("film-a");
  await page.mouse.move(0, 0);
  await page.waitForTimeout(200);
  out.othersShown = [await opac("film-b"), await opac("film-c")];
  out.barShown = await page.isVisible("#sel-bar");
  for (const n of ["film-b", "film-c"]) await page.click(`.card[data-sel="${n}"] strong`);   // while selecting, a card click ticks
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

  // Styles: tick one, Select all, untick back to none → back to normal; then select all and delete
  await page.goto(`${base}/#/styles`);
  await page.waitForSelector(".card .sel-box");
  await box("style-a");
  await page.click("#sel-all");
  out.stylesCount = await page.textContent("#sel-count");
  await page.click("#sel-cancel");
  out.ticksAfterCancel = await page.locator(".card.picked").count();
  out.barHiddenAfterCancel = await page.isHidden("#sel-bar");
  await page.click(".card[data-sel='style-a'] strong");      // not selecting: opens the style
  await page.waitForURL(/#\/styles\/style-a$/);
  await page.waitForSelector("text=STYLE.md");                // let the style page finish before going back
  out.openedStyle = true;
  await page.goto(`${base}/#/styles`);
  await page.waitForSelector(".card .sel-box");
  await box("style-b");
  await box("style-b");                                       // untick the only one → not selecting any more
  out.barHiddenAtZero = await page.isHidden("#sel-bar");
  await box("style-a");
  await page.click("#sel-all");
  answers = [true];
  await page.click("#sel-del");
  await page.waitForSelector("#sel-msg");
  out.stylesMsg = (await page.textContent("#sel-msg")).replace(/\s+/g, " ").trim();
  out.stylesAfter = await names();
  await page.setViewportSize({ width: 360, height: 740 });
  out.wide = await page.evaluate(() => document.documentElement.scrollWidth);
  out.dialogs = dialogs;
  out.errors = errors;
  await browser.close();
  console.log(JSON.stringify(out));
})().catch((e) => { console.error(e); process.exit(1); });
