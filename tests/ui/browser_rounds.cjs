// specs/076 wave 2: the Approve button of a step reviewed in rounds (Camera scenes, Actions) follows the server's rule
// (reviews._round): open once one item is approved; it then approves the others sent in this round. Later rounds wait.
//   node browser_rounds.cjs <base>   (exit 77 = no browser)
let pw;
try { pw = require("playwright-core"); } catch { process.exit(77); }
const [base] = process.argv.slice(2);
(async () => {
  let browser;
  try { browser = await pw.chromium.launch(process.env.STUDIO_CHROME ? { executablePath: process.env.STUDIO_CHROME } : {}); }
  catch { process.exit(77); }
  const p = await browser.newPage();
  const errors = [];
  p.on("pageerror", (e) => errors.push(String(e)));
  await p.goto(`${base}/`);
  await p.waitForFunction(() => typeof rmcamBar === "function" && typeof rmactBar === "function", null, { timeout: 20000 });
  const out = await p.evaluate(() => {
    const later = Array.from({ length: 70 }, (_, i) => ({ id: `K${String(i + 6).padStart(2, "0")}`, state: "not_reached" }));
    const run = (/** @type {string} */ kind, /** @type {any} */ block) => {
      RAIL.data = { review: { id: "r-x", kind }, points: { [kind]: { fingerprint: "f" } }, ...block };
      const body = document.createElement("div");
      document.body.append(body);
      if (kind === "camera") rmcamBar(body); else rmactBar(body);
      const b = /** @type {HTMLButtonElement} */ (body.querySelector("#approve"));
      const why = body.querySelector("#approve-why")?.textContent || "";
      body.remove();
      return { disabled: b.disabled, why, label: b.textContent };
    };
    const cam = (/** @type {any[]} */ sc) => run("camera", { rmcamera: { scenes: [...sc, ...later], notes: {} } });
    const act = (/** @type {any[]} */ a) => run("actions", { rmactions: { actions: a, notes: {} } });
    return {
      camOneApproved: cam([{ id: "K01", state: "approved" }]),
      camOneWaiting: cam([{ id: "K01", state: "approved" }, { id: "K02", state: "waiting" }]),
      camNoneApproved: cam([{ id: "K01", state: "ready" }]),
      camAllWaiting: cam([{ id: "K01", state: "waiting" }, { id: "K02", state: "waiting" }]),
      actApproved: act([{ id: "coin", label: "tung xu", state: "approved" }, { id: "walk", label: "đi", state: "not_reached" }]),
      actWaiting: act([{ id: "coin", label: "tung xu", state: "approved" }, { id: "sit", label: "ngồi", state: "waiting" }]),
    };
  });
  out.errors = errors;
  console.log(JSON.stringify(out));
  await browser.close();
})().catch((e) => { console.error(String(e)); process.exit(1); });
