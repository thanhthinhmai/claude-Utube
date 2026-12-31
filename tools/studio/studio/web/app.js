// @ts-check
// Film Studio: track jobs and review them (specs/003-studio-ui). Plain JavaScript, no build step.
"use strict";
const API = "/api/v1";
const $app = document.getElementById("app");
const STATUS = {
  queued: "In queue", running: "Running", waiting_review: "Needs review", waiting_resume: "Waiting to resume", done: "Done",
  failed: "Failed", stopped: "Stopped", inactive: "Inactive",
};
const KIND = { learn: "Learn a style", film: "Make a film", topics: "Score topics" };
const REVIEW = { "style-1": "Review 1: style draft", "style-2": "Review 2: proof frame", question: "Question from the studio",
  treatment: "Treatment review", script: "Script review", cast: "Cast review", camera: "Camera review", board: "Board review", design: "Design review", video: "Video review", voice: "Voice review", animatic: "Animatic review", shots: "Shots review", mix: "Mix review",
  publish: "Publish review" };
// Online mode (specs/007): the same page serves many customers; MODE comes from GET /health
let MODE = "local";
/** @type {any} */
let ME = null;
const DECISION = { approve: "Approve", revise: "Request changes", accept_anyway: "Accept anyway", stop: "Stop" };
const SOURCE = { ui: "the studio", chat: "the chat", api: "the API", reviewer: "the reviewer", autopilot: "the autopilot" };

// ---------- helpers ----------
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const when = (iso) => (iso ? new Date(iso).toLocaleString("en-GB", { dateStyle: "medium", timeStyle: "short" }) : "");
const num = (v, d = 3) => (v === null || v === undefined ? "–"
  : typeof v === "number" ? v.toLocaleString("en-US", { maximumFractionDigits: d }) : esc(v));
const METRIC = {
  luma_p50: "Brightness (median, 0–1)", luma_p2: "Brightness of the darkest areas", luma_p98: "Brightness of the brightest areas",
  contrast_p50: "Contrast", sat_p50: "Color saturation", dark_p50: "Share of very dark pixels", bright_p50: "Share of very bright pixels",
  still_ratio: "Share of frames with a still camera", motion720_p50: "Camera movement (px/frame, median)",
  motion720_p90: "Fast camera movement (px/frame)", shot_len_median: "Shot length (s, median)",
  shot_len_mean: "Shot length (s, mean)", cuts_per_min: "Cuts per minute",
  flashes_per_min: "Flashes per minute", lufs: "Loudness (LUFS)", lra: "Loudness range (LU)",
  silence_per_min: "Silence (s per minute)", first_voice_t: "First voice at (s)",
  speech_rate: "Speech rate (words/s)",
};
const head = (eyebrow, title, lead) => `<p class="eyebrow">${eyebrow}</p><h1>${title}</h1>${lead ? `<p class="lead">${lead}</p>` : ""}`;
const back = (href, text) => `<a class="back" href="${href}">← ${text}</a>`;
const SPARK = '<svg viewBox="0 0 24 24"><path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"/><path d="M19 15l.8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8z"/></svg>';
const PROMPTS = [
  ["Learn a channel's style", "Learn the style of the channel https://www.youtube.com/@channel-name, last 5 videos."],
  ["Learn from your own videos", "Learn the style from the videos in references/my-set/videos, name the set my-set."],
  ["A film in a learned style", "Make a 30-second film in the Quiet Night style about a late-night bánh mì stall."],
  ["A film in a library style", "Make a 40-second watercolor film about my family's coffee shop."],
];
const ERR = {
  // specs/008: the owner account and the AI accounts
  already_set_up: "The studio already has an owner. Sign in instead.",
  last_owner: "The studio needs at least one owner who is switched on.",
  studio_not_ready: "The studio has no Claude account ready right now. Please try again later.",
  self: "You cannot do this to your own account here.",
  email_taken_password: "This email already has an account with another password. Use that password to make it the owner.",
  max_accounts: "There are 5 Claude accounts already: remove one to add another.",
  first_account: "The first Claude account cannot be removed. Sign it out instead.",
  no_login: "This sign-in is no longer waiting (it ends after 10 minutes). Press Sign in again.",
  bad_code: "Claude did not accept that code. Press Sign in again to get a new link.",
  login_failed: "Claude Code did not start the sign-in. Try again in a minute.",
  not_found: "Not found.", bad_name: "Invalid file name.", invalid: "Invalid request.", finished: "This job has already finished.",
  already_decided: "This review was already decided elsewhere.", note_required: "Add a note (at least 3 characters) before requesting changes.",
  value_not_allowed: "That choice is not allowed for this review.", csrf: "Request blocked (missing studio header).",
  bad_host: "Request blocked (wrong host).", not_local: "Request blocked (not from this machine).",
  auth_required: "Please log in.", locked: "This account is turned off. Ask the studio owner.",
  bad_login: "Wrong email or password.", email_taken: "This email already has an account. Log in instead.",
  weak_password: "Use at least 10 characters, not one character repeated.", terms_required: "Please accept the terms of use.",
  signup_closed: "There is no public sign-up. Ask the studio owner to add you.", token_expired: "This link was already used or has expired.",
  rate_limited: "Too many tries. Please wait a little and try again.", unverified: "Confirm your email first: open the link we sent you.",
  quota_exceeded: "You have used all your films for this month.",
  too_many_queued: "You already have 3 jobs in progress. Wait for one to finish.", too_long: "The film is too long.",
  content_rejected: "The studio cannot make this idea.", style_not_found: "This style does not exist any more.",
  in_use: "A job is still using this.", rights_required: "Please confirm your right to use the channel's videos.",
  bad_image: "Only PNG, JPEG or WebP pictures can be added.", forbidden: "You can only read this.",
  changed: "Someone else just changed these notes.",
  too_many_questions: "The studio already asked 3 questions.", too_many_videos: "Too many videos for one style.", too_large: "The file is too large.", bad_video: "This file is not a video the studio can read.",
};
const errText = (body, status) => {
  const e = body?.error || {};
  let t = ERR[e.code] || e.message || `Error ${status}`;      // the server's reason (checks_not_passed…), not a bare code
  if (e.code === "quota_exceeded" && e.resets_at) t += ` Your films come back on ${when(e.resets_at)}.`;
  if (e.code === "rate_limited" && e.retry_after) {
    const min = Math.max(1, Math.ceil(e.retry_after / 60));
    t = `Too many tries. Try again in ${min} minute${min === 1 ? "" : "s"}.`;
  }
  if (e.code === "content_rejected" && e.reason) t += ` ${e.reason}`;
  return t;
};
const fold = (s) => String(s ?? "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
const stylePrompt = (name) => `Make a 40-second film in the ${name} style about …`;
const useBtn = (name, slug = "") => (MODE === "online" && slug
  ? `<a class="button primary" href="#/new?style=${encodeURIComponent(slug)}">Make a film in this style</a>`
  : `<button class="primary use" data-name="${esc(name)}">Use this style</button>`);
async function copyPrompt(btn) {
  const text = stylePrompt(btn.dataset.name);
  const box = btn.parentElement;
  box.querySelector(".copied, .prompt-box")?.remove();
  try {
    await navigator.clipboard.writeText(text);
    btn.insertAdjacentHTML("afterend", '<span class="copied">✓ Copied: paste it into Claude Code</span>');
  } catch {   // clipboard blocked: show the prompt so it can be copied by hand
    btn.insertAdjacentHTML("afterend", `<textarea class="prompt-box" readonly rows="2" aria-label="Prompt to copy">${esc(text)}</textarea>`);
    const t = box.querySelector(".prompt-box"); t.focus(); t.select();
  }
}
function wireUse(root) {
  root.querySelectorAll("button.use").forEach((b) => b.addEventListener("click", (e) => { e.preventDefault(); e.stopPropagation(); copyPrompt(b); }));
}
const badge = (s) => `<span class="badge s-${esc(s)}">${esc(STATUS[s] || s)}</span>`;
function failed(r, body) {
  if (MODE === "online" && r.status === 401 && body?.error?.code === "auth_required" && !location.hash.startsWith("#/login")) {
    ME = null; location.hash = loginHash();
  }
  const e = /** @type {Error & {code?: string}} */ (new Error(errText(body, r.status))); e.code = body?.error?.code;
  return e;
}
async function get(path) {
  const r = await fetch(API + path);
  const body = await r.json().catch(() => ({}));
  if (!r.ok) throw failed(r, body);
  return body;
}
async function send(method, path, data) {
  const r = await fetch(API + path, { method, headers: { "Content-Type": "application/json", "X-Studio": "1" },
    body: data === undefined ? undefined : JSON.stringify(data) });
  const body = await r.json().catch(() => ({}));
  if (!r.ok) throw failed(r, body);
  return body;
}
const post = (path, data) => send("POST", path, data);
function zoomable(root) {
  root.querySelectorAll("img[data-zoom]").forEach((img) => img.addEventListener("click", () => {
    const lb = document.getElementById("lightbox"); lb.querySelector("img").src = img.src; lb.hidden = false;
  }));
}
document.getElementById("lightbox").addEventListener("click", (e) => { /** @type {HTMLElement} */ (e.currentTarget).hidden = true; });

// ---------- pages ----------
async function pageJobs() {
  const params = new URLSearchParams(location.hash.split("?")[1] || "");
  const st = params.get("status") || "", kd = params.get("kind") || "";
  const q = new URLSearchParams(); if (st) q.set("status", st); if (kd) q.set("kind", kd);
  const { jobs } = await get("/jobs" + (q.toString() ? "?" + q : ""));
  const opt = (map, cur) => Object.entries(map).map(([k, v]) => `<option value="${k}" ${k === cur ? "selected" : ""}>${v}</option>`).join("");
  const items = jobs.map((j) => {
    const p = j.progress ? `<div class="bar"><i style="width:${Math.round((100 * j.progress.done) / j.progress.total)}%"></i></div>` : "";
    return `<li><a class="panel job ${j.status === "waiting_review" ? "waiting" : ""}" href="#/jobs/${esc(j.id)}">
      <strong>${esc(j.name)}</strong> ${badge(j.status)}
      <span class="muted">${esc(KIND[j.kind] || j.kind)} · ${esc(j.step)}</span>
      <span class="muted">${when(j.updated_at)}</span>${p}</a></li>`;
  }).join("");
  if (!jobs.length && !st && !kd) return emptyJobs();
  $app.innerHTML = `${head("Track", "Jobs", "Everything Claude is doing for you: learning styles and making films. Jobs that need your review are highlighted in purple.")}
    ${MODE === "online" ? '<p><a class="button primary" href="#/new">New film</a></p>' : ""}
    <div class="row filters">
      <label>Status <select id="f-status"><option value="">All</option>${opt(STATUS, st)}</select></label>
      <label>Type <select id="f-kind"><option value="">All</option>${opt(KIND, kd)}</select></label>
    </div>
    ${jobs.length ? `<ul class="jobs">${items}</ul>` : `<p class="panel muted">No jobs match these filters.</p>`}`;
  const go = () => {
    const nq = new URLSearchParams();
    const s = (/** @type {HTMLInputElement} */ (document.getElementById("f-status"))).value, k = (/** @type {HTMLInputElement} */ (document.getElementById("f-kind"))).value;
    if (s) nq.set("status", s); if (k) nq.set("kind", k);
    location.hash = "#/" + (nq.toString() ? "?" + nq : "");
  };
  document.getElementById("f-status").onchange = go;
  document.getElementById("f-kind").onchange = go;
}

function emptyJobs() {
  if (MODE === "online") {
    $app.innerHTML = `<div class="empty"><span class="spark">${SPARK}</span><h1>What should we make today?</h1>
      <p class="muted">Pick a style, describe your idea, and the studio makes the film for you. You can follow every step here.</p>
      <p><a class="button primary" href="#/new">Make a film</a> <a class="button" href="#/learn">Learn a style</a></p></div>`;
    return;
  }
  $app.innerHTML = `<div class="empty"><span class="spark">${SPARK}</span>
      <h1>What should we make today?</h1>
      <p class="muted">Open Claude Code in the project folder and say what you want. Jobs show up here, with the steps that need your review.</p></div>
    <div class="prompts">${PROMPTS.map(([t, x]) => `<div class="panel prompt" tabindex="0" data-text="${esc(x)}">
      <strong>${esc(t)}</strong><p>${esc(x)}</p></div>`).join("")}</div>
    <p class="muted" style="text-align:center;margin-top:16px">Click a card to copy the example prompt.</p>`;
  (/** @type {NodeListOf<HTMLElement>} */ ($app.querySelectorAll(".prompt"))).forEach((el) => {
    const copy = async () => {
      try { await navigator.clipboard.writeText(el.dataset.text); } catch { return; }
      el.querySelector(".copied")?.remove();
      el.insertAdjacentHTML("beforeend", '<p class="copied">✓ Copied: paste it into Claude Code</p>');
    };
    el.onclick = copy; el.onkeydown = (e) => { if (e.key === "Enter") copy(); };
  });
}

// ---------- Quality: script scores and film measures (specs/010 US3) ----------
/** @type {Array<[string, string, (v: any) => string, (v: any) => boolean, string]>} */
const QC_ROWS = [
  ["silence_ratio", "Silence in the narration", (v) => `${Math.round(v * 100)}%`, (v) => v <= 0.2, "≤ 20%"],
  ["long_pauses_bad", "Long pauses inside a paragraph", (v) => String(v.length), (v) => !v.length, "none"],
  ["cuts_bad", "Cuts too close to a sentence", (v) => String(v.length), (v) => !v.length, "none"],
  ["key_shots_bad", "Short closing shots", (v) => String(v.length), (v) => !v.length, "none (≥ 2.5 s)"],
  ["tail_s", "Time after the last word", (v) => `${num(v, 1)} s`, (v) => v <= 1.5, "≤ 1.5 s"],
  ["stills_bad", "Still pictures", (v) => String(v.length), (v) => !v.length, "none over the style's limit"],
  ["missing_glyphs", "Characters with no font", (v) => String(v.length), (v) => !v.length, "none"],
];
/** @param {any} qa */
function qualityHtml(qa) {
  if (!qa || (!qa.script && !qa.film && qa.lufs === undefined)) return "";
  const ok = (/** @type {boolean} */ good) => `<span class="${good ? "pass" : "fail"}">${good ? "pass" : "fail"}</span>`;
  const s = qa.script;
  const script = !s ? "" : s.verdict === "skipped"
    ? `<p class="muted">Script: skipped (${esc(s.skip_reason || "no narration")})</p>`
    : `<p><strong>Script:</strong> ${esc(s.verdict)} · machine check ${s.machine_score ?? "–"}/10 · editor ${s.editor_score ?? "–"}/10
        · fix rounds ${s.fix_rounds}${s.model ? ` · editor model ${esc(s.model)}` : ""}</p>
      <table class="qa"><tr><th>Round</th><th>Editor</th><th>P1</th><th>P2</th><th>P3</th></tr>${(s.rounds || []).map((/** @type {any} */ r) =>
        `<tr><td>${r.round}${r.customer_round ? " (your changes)" : ""}</td><td>${r.score ?? "no answer"}</td><td>${r.p1}</td><td>${r.p2}</td><td>${r.p3}</td></tr>`).join("")}</table>`;
  const m = qa.film && typeof qa.film === "object" ? qa.film.measures || {} : null;
  const rows = [
    qa.lufs !== undefined && qa.lufs !== null ? `<tr><td>Loudness</td><td>${num(qa.lufs, 1)} LUFS</td><td>−14 ± 1</td><td>${ok(Math.abs(qa.lufs + 14) <= 1)}</td></tr>` : "",
    qa.peak_db !== undefined && qa.peak_db !== null ? `<tr><td>True peak</td><td>${num(qa.peak_db, 1)} dB</td><td>≤ −1 dB</td><td>${ok(qa.peak_db <= -1)}</td></tr>` : "",
    qa.readcheck && qa.readcheck !== "not_checked" ? `<tr><td>Reading time of on-screen text</td><td>${esc(qa.readcheck)}</td><td>enough time</td><td>${ok(qa.readcheck === "pass")}</td></tr>` : "",
    ...(m ? QC_ROWS.filter(([k]) => m[k] !== undefined).map(([k, label, show, good, rule]) =>
      `<tr><td>${label}</td><td>${show(m[k])}</td><td>${rule}</td><td>${ok(good(m[k]))}</td></tr>`) : []),
  ].join("");
  return `<div class="panel" id="quality"><p class="section-title">Quality</p>${script}
    ${rows ? `<table class="qa"><tr><th>Measure</th><th>Value</th><th>Rule</th><th></th></tr>${rows}</table>` : ""}
    ${m && m.texts_checked === false ? `<p class="muted">On-screen text was not checked for missing characters (only subtitles).</p>` : ""}
    ${qa.film === "not_checked" ? `<p class="muted">The film could not be measured.</p>` : ""}</div>`;
}

// ---------- channels and lessons (specs/012) ----------
const lines = (/** @type {string} */ v) => v.split("\n").map((x) => x.trim()).filter(Boolean);
/** @param {any[]} ls @param {string} base @param {boolean} canEdit */
function lessonsTable(ls, base, canEdit) {
  if (!ls.length) return `<p class="muted">No lessons yet.</p>`;
  return `<div class="table-wrap"><table class="qa lessons"><tr><th>#</th><th>State</th><th>What went wrong</th><th>How to stop it</th><th>Checked by</th><th></th></tr>
    ${ls.map((x) => `<tr class="l-${esc(x.status)}"><td>${x.n}</td><td>${esc(x.status)}</td><td>${esc(x.what)}<br><small class="muted">${esc(x.why)}</small></td>
      <td>${esc(x.stop)}</td><td>${x.rule ? `<code>${esc(x.rule)}</code>${x.rule_valid === false ? " (cannot be read)" : ""}` : "—"}</td>
      <td class="row">${x.status === "draft" && canEdit ? `<button data-act="approve" data-n="${x.n}">Approve</button><button data-act="edit" data-n="${x.n}">Edit</button>` : ""}
        ${x.status !== "retired" ? `<button data-act="retire" data-n="${x.n}">Retire</button>` : ""}</td></tr>`).join("")}</table></div>`;
}
const LESSON_FORM = `<details class="panel"><summary><strong>Add a lesson</strong></summary><div class="form" id="lesson-form">
  <label>What went wrong<input id="l-what" maxlength="400"></label><label>Why it was not caught<input id="l-why" maxlength="400"></label>
  <label>How to stop it next time<input id="l-stop" maxlength="400"></label>
  <label>Machine rule <span class="hint">Optional: phrase:&lt;words never to use&gt;, max_sentence_words:N or max_title_chars:N</span><input id="l-rule" maxlength="120"></label>
  <div><button class="primary" id="l-add">Add the lesson</button></div><p id="l-msg" class="muted" role="status"></p></div></details>`;
/** @param {string} base API path of the lesson list @param {() => void} again */
function wireLessons(base, again) {
  $app.querySelectorAll("table.lessons button").forEach((el) => {
    const b = /** @type {HTMLButtonElement} */ (el);
    b.onclick = async () => {
      try {
        if (b.dataset.act === "edit") {
          const what = prompt("What went wrong", ""), stop = prompt("How to stop it next time", "");
          if (what === null || stop === null) return;
          await send("PUT", `${base}/${b.dataset.n}`, { ...(what ? { what } : {}), ...(stop ? { stop } : {}) });
        } else await post(`${base}/${b.dataset.n}/${b.dataset.act}`);
        again();
      } catch (e) { alert(e.message); }
    };
  });
  const add = document.getElementById("l-add");
  if (add) add.onclick = async () => {
    const msg = document.getElementById("l-msg");
    try {
      const rule = field("l-rule").value.trim();
      await post(base, { what: field("l-what").value.trim(), why: field("l-why").value.trim(), stop: field("l-stop").value.trim(), ...(rule ? { rule } : {}) });
      again();
    } catch (e) { msg.className = "fail"; msg.textContent = e.message; }
  };
}

async function pageChannels() {
  const [{ channels }, lib, mine] = await Promise.all([get("/channels"), get("/library"), get("/styles")]);
  const styles = [...mine.styles.map((/** @type {any} */ s) => [s.slug, `${s.en || s.slug} (yours)`]), ...(lib.styles || []).map((/** @type {any} */ s) => [s.slug, s.en])];
  $app.innerHTML = `${head("Make", "Channels", "Your own YouTube channels: what you decided for each one, and the lessons the studio must not forget.")}
    ${channels.length ? `<div class="table-wrap"><table class="qa"><tr><th>Channel</th><th>Language</th><th>Length</th><th>Style</th><th>Lessons</th></tr>
      ${channels.map((/** @type {any} */ c) => `<tr><td><a href="#/channels/${esc(c.slug)}">${esc(c.name)}</a></td><td>${esc(c.language)}</td><td>${c.seconds} s</td>
        <td>${esc(c.style)}</td><td>${c.lessons_active}${c.lessons_draft ? ` · ${c.lessons_draft} to approve` : ""}</td></tr>`).join("")}</table></div>` : `<p class="muted">No channels yet.</p>`}
    <form class="form panel"><p class="section-title">New channel</p>
      <label>Name<input id="c-name" maxlength="80" required></label>
      <label>Short id <span class="hint">Lowercase letters, digits and dashes, e.g. science-for-kids</span><input id="c-slug" maxlength="40" pattern="[a-z0-9\\-]+" required></label>
      <label>Language <span class="hint">A code such as en or vi</span><input id="c-language" maxlength="3" value="en" required></label>
      <label>Length in seconds<input id="c-seconds" type="number" min="5" max="900" value="45" required></label>
      <label>Style<select id="c-style">${styles.map(([v, l]) => `<option value="${esc(v)}">${esc(l)}</option>`).join("")}</select></label>
      <div><button class="primary" type="submit">Create the channel</button></div></form><p id="msg" class="muted" role="status"></p>`;
  onSubmit(async () => {
    const c = await post("/channels", { name: field("c-name").value.trim(), slug: field("c-slug").value.trim(), language: field("c-language").value.trim(),
      seconds: Number(field("c-seconds").value), style: /** @type {HTMLSelectElement} */ (document.getElementById("c-style")).value });
    location.hash = `#/channels/${c.slug}`;
    return "";
  });
}

const POINTS = [["script", "Script"], ["cast", "Cast (After Effects films)"], ["camera", "Camera (After Effects films)"], ["board", "Board (before video)"], ["voice", "Voice"], ["animatic", "Animatic (After Effects films)"], ["shots", "Shots (before render)"], ["mix", "Mix"], ["publish", "Publish"]];
/** Five boxes: where a film stops for this person's review (specs/026). @param {string} id @param {string[]} on */
const pointBoxes = (id, on) => `<fieldset class="points" id="${id}"><legend>Stop for my review at <span class="hint">You can change and approve each one on the job page</span></legend>
  ${POINTS.map(([k, l]) => `<label class="check"><input type="checkbox" value="${k}" ${on.includes(k) ? "checked" : ""}> <span>${l}</span></label>`).join("")}</fieldset>`;
/** a channel's review points; a list saved before specs/034 (035) never chose about Cast (Animatic), so it shows ticked
 * @param {any} c */
const reviewsOf = (c) => {
  if (!c.reviews) return ["script", "cast", "camera", "animatic", "shots"];
  const r = c.cast_chosen || c.reviews.includes("cast") ? c.reviews : [...c.reviews, "cast"];
  const r2 = c.animatic_chosen || r.includes("animatic") ? r : [...r, "animatic"];
  return c.camera_chosen || r2.includes("camera") ? r2 : [...r2, "camera"];       // specs/039: Camera, the same way
};
const pointsOf = (/** @type {string} */ id) => Array.from(document.querySelectorAll(`#${id} input:checked`)).map((x) => /** @type {HTMLInputElement} */ (x).value);

async function pageChannel(slug) {
  const c = await get(`/channels/${encodeURIComponent(slug)}`);
  const base = `/channels/${encodeURIComponent(slug)}/lessons`;
  const t = (/** @type {string} */ k, /** @type {string} */ label, /** @type {string} */ hint = "") =>
    `<label>${label}${hint ? ` <span class="hint">${hint}</span>` : ""}<input id="p-${k}" value="${esc(c[k] ?? "")}"></label>`;
  const a = (/** @type {string} */ k, /** @type {string} */ label, /** @type {string} */ hint) =>
    `<label>${label} <span class="hint">${hint}</span><textarea id="p-${k}">${esc(Array.isArray(c[k]) ? c[k].join("\n") : c[k] || "")}</textarea></label>`;
  $app.innerHTML = `${back("#/channels", "Channels")}${head("Channel", esc(c.name), `<a class="button primary" href="#/new?channel=${esc(c.slug)}">New film for this channel</a>`)}
    <form class="form panel" id="profile"><p class="section-title">Profile</p>
      ${t("name", "Name")}${t("niche", "Niche")}${t("audience", "Audience")}${t("language", "Language")}${t("seconds", "Length in seconds")}
      ${t("style", "Style")}${t("voice", "Voice", "A voice of the library, e.g. af_bella")}${t("speed", "Speed", "0.5 to 2")}
      ${a("title_rules", "Title rules", "In your own words")}${t("title_max", "Longest title", "20–100 characters, or empty")}
      ${a("thumbnail_rules", "Thumbnail rules", "In your own words")}
      ${a("hashtags", "Hashtags always used", "One per line, like #science; at most 5")}${a("banned", "Words never used", "One per line")}
      ${pointBoxes("p-reviews", reviewsOf(c))}
      <div><button class="primary" type="submit">Save the profile</button></div></form><p id="msg" class="muted" role="status"></p>
    <div class="panel" id="ch-voices"><p class="section-title">Voices</p><p class="muted">Loading…</p></div>
    <div class="panel"><p class="section-title">Decisions</p>
      ${(c.decisions || []).length ? `<ul>${c.decisions.map((/** @type {any} */ d) => `<li>${esc(d.date)}: ${esc(d.text)}</li>`).join("")}</ul>` : `<p class="muted">None yet.</p>`}
      <div class="row"><input id="d-text" maxlength="300" placeholder="Something you decided for this channel"><button id="d-add">Add</button></div></div>
    <div class="panel"><p class="section-title">Lessons</p>${lessonsTable(c.lessons || [], base, true)}</div>${LESSON_FORM}
    <div class="panel" id="topics"><p class="section-title">Topics</p><p class="muted">Loading…</p></div>`;
  const again = () => pageChannel(slug);
  fillTopics(slug);
  fillChannelVoices(slug);
  onSubmit(async () => {
    const num = (/** @type {string} */ k) => field(`p-${k}`).value.trim() === "" ? null : Number(field(`p-${k}`).value);
    await send("PUT", `/channels/${encodeURIComponent(slug)}`, {
      name: field("p-name").value.trim(), niche: field("p-niche").value.trim(), audience: field("p-audience").value.trim(),
      language: field("p-language").value.trim(), seconds: num("seconds"), style: field("p-style").value.trim(),
      voice: field("p-voice").value.trim() || null, speed: num("speed") ?? 1, title_rules: field("p-title_rules").value.trim(),
      title_max: num("title_max"), thumbnail_rules: field("p-thumbnail_rules").value.trim(),
      hashtags: lines(field("p-hashtags").value), banned: lines(field("p-banned").value), reviews: pointsOf("p-reviews") });
    return "Saved.";
  });
  /** @type {HTMLButtonElement} */ (document.getElementById("d-add")).onclick = async () => {
    try { await post(`/channels/${encodeURIComponent(slug)}/decisions`, { text: field("d-text").value.trim() }); again(); }
    catch (e) { alert(e.message); }
  };
  wireLessons(base, again);
}

// ---------- the channel's narrator and side-part voices (specs/036 T038) ----------
const ROLE_NAMES = { boy: "Boy", girl: "Girl", woman: "Woman", man: "Man", old_man: "Old man", old_woman: "Old woman" };
/** @param {string} slug */
async function fillChannelVoices(slug) {
  const box = document.getElementById("ch-voices");
  if (!box) return;
  const url = `/channels/${encodeURIComponent(slug)}/voice`;
  let v;
  try { v = await get(url); } catch (e) { box.innerHTML = `<p class="section-title">Voices</p><p class="fail">${esc(e.message)}</p>`; return; }
  /** one editable voice row: the first setting of a role, or the narrator @param {string} key @param {string} label @param {any} st @param {boolean} narr */
  const row = (key, label, st, narr) => {
    st = st || {};
    return `<tr data-vrole="${esc(key)}"><th scope="row">${esc(label)}</th><td>${esc(voiceText(st.mode || st.voice ? st : null))}</td><td><div class="row">
      ${narr ? "" : `<select data-f="mode" aria-label="Who plays ${esc(label)}"><option value="narrator"${st.mode !== "own" ? " selected" : ""}>The narrator plays it</option><option value="own"${st.mode === "own" ? " selected" : ""}>Own voice</option></select>`}
      <select data-f="voice" aria-label="Voice of ${esc(label)}">${voiceOptions(v, st.voice || "")}</select>${LISTEN_BTN}
      ${narr ? "" : `<label class="small">Pitch <input data-f="pitch" type="number" min="-6" max="6" step="0.5" value="${Number(st.pitch || 0)}" style="width:5em"></label>`}
      <label class="small">Speed <input data-f="speed" type="number" min="0.7" max="1.3" step="0.05" value="${Number(st.speed || 1)}" style="width:5em"></label>
      <button class="btn small" data-vsave>Save</button></div></td></tr>`;
  };
  box.innerHTML = `<p class="section-title">Voices</p>
    <p class="muted small">The narrator reads every film of this channel. A side part without its own voice is played by the role's voice; the narrator pitched up or down is free.</p>
    <table class="voice-roles"><tbody>${row("narrator", "Narrator", v.narrator, true)}
    ${(v.roles_order || Object.keys(v.roles || {})).map((/** @type {string} */ r) => row(r, ROLE_NAMES[r] || r, (v.roles[r] || [])[0], false)).join("")}</tbody></table>
    <p class="small" id="ch-voice-msg" role="status"></p>`;
  box.querySelectorAll("[data-vsave]").forEach((b) => { /** @type {HTMLButtonElement} */ (b).onclick = async () => {
    const tr = /** @type {HTMLElement} */ (b.closest("tr"));
    const key = tr.dataset.vrole || "";
    const f = (/** @type {string} */ n) => /** @type {HTMLInputElement|null} */ (tr.querySelector(`[data-f="${n}"]`));
    const mode = f("mode") ? f("mode").value : "own";
    /** @type {any} */ const st = { mode, speed: Number(f("speed").value || 1) };
    if (mode === "own") st.voice = f("voice").value;
    if (f("pitch") && Number(f("pitch").value)) st.pitch = Number(f("pitch").value);
    const msg = /** @type {HTMLElement} */ (document.getElementById("ch-voice-msg"));
    try {
      if (key === "narrator") await send("PUT", url, { narrator: st });
      else await send("PUT", url, { role: key, settings: [st, ...((v.roles[key] || []).slice(1))] });
      fillChannelVoices(slug);
    } catch (e) { msg.className = "small fail"; msg.textContent = e.message; }
  }; });
}

// ---------- topics of a channel (specs/013) ----------
const VERDICT_CLASS = { PRIORITY: "pass", GO: "pass", HOLD: "muted", DROP: "fail" };
/** @param {string} slug */
async function fillTopics(slug) {
  const box = document.getElementById("topics");
  if (!box) return;
  const base = `/channels/${encodeURIComponent(slug)}`;
  const [d, refs] = await Promise.all([get(`${base}/topics`), get(`${base}/references`)]);
  const byN = Object.fromEntries(d.topics.map((/** @type {any} */ t) => [t.n, t]));
  const row = (/** @type {any} */ t) => {
    const s = t.scores || {}, v = (t.evidence || {}).top_video;
    const url = v && /^https:\/\/www\.youtube\.com\/watch\?v=[\w-]+$/.test(v.url) ? v.url : "";
    return `<tr><td>${t.n}</td><td class="${VERDICT_CLASS[t.verdict] || ""}">${esc(t.verdict)}${d.stale.includes(t.n) ? " (stale)" : ""}</td>
      <td>${esc(t.text)}${t.source === "suggested" ? ' <small class="muted">suggested</small>' : ""}${t.note ? `<br><small class="muted">${esc(t.note)}</small>` : ""}</td>
      <td>${t.total}</td><td>${s.demand}</td><td>${s.heat}</td><td>${s.competition}</td><td>${s.overlap}</td>
      <td><input class="t-fit" data-n="${t.n}" type="number" min="0" max="10" value="${s.fit ?? ""}" aria-label="Fit"></td>
      <td><select class="t-type" data-n="${t.n}" aria-label="Type">${["explainer", "comparison", "list", "true story", "q&a", "other"].map((k) =>
        `<option${k === t.type ? " selected" : ""}>${k}</option>`).join("")}</select></td>
      <td>${url ? `<a href="${url}" target="_blank" rel="noopener noreferrer">${esc(v.title.slice(0, 50))}</a><br><small class="muted">${num(v.views, 0)} views · ${v.age_days} d</small>` : "—"}</td></tr>`;
  };
  const queued = d.queue.map((/** @type {number} */ n) => byN[n]);
  const others = d.topics.filter((/** @type {any} */ t) => !d.queue.includes(t.n));
  box.innerHTML = `<p class="section-title">Topics</p>
    <p class="muted">Score ideas with YouTube numbers: demand, heat, competition, overlap with your films, and fit. ${d.usage.today} of ${d.usage.limit} topics scored today.</p>
    <div class="form"><label>Topics <span class="hint">One per line, up to 20</span><textarea id="t-new" placeholder="why honey never spoils"></textarea></label>
      <label class="check"><input id="t-suggest" type="checkbox"> <span>Suggest up to 10 more for this channel</span></label>
      <div class="row"><button class="primary" id="t-score">Score</button></div><p id="t-msg" class="muted" role="status"></p></div>
    ${queued.length ? `<p class="section-title" style="margin-top:12px">Queue</p>
      <p class="row"><a class="button primary" id="t-make" href="#/new?channel=${esc(slug)}&topic=${queued[0].n}">Make a film from #${queued[0].n}</a>
        <button id="t-recheck">Check the queue again</button></p>` : ""}
    ${d.topics.length ? `<div class="table-wrap"><table class="qa topics"><tr><th>#</th><th>Verdict</th><th>Topic</th><th>Total</th><th>Demand</th><th>Heat</th>
      <th>Competition</th><th>Overlap</th><th>Fit</th><th>Type</th><th>Strongest video</th></tr>${[...queued, ...others].map(row).join("")}</table></div>` : ""}
    <details><summary class="muted">Reference channels (${refs.channels.length})</summary>
      <div class="form"><label>Channel ids <span class="hint">One per line, like UC…; topics they posted in the last 30 days are not taken</span>
        <textarea id="t-refs">${esc(refs.channels.map((/** @type {any} */ r) => r.id).join("\n"))}</textarea></label>
        <div><button id="t-refs-save">Save</button></div></div></details>`;
  /** @type {HTMLButtonElement} */ (document.getElementById("t-score")).onclick = async () => {
    const msg = document.getElementById("t-msg");
    try {
      const j = await post(`${base}/topics/score`, { topics: lines(field("t-new").value), suggest: field("t-suggest").checked });
      msg.className = "muted"; msg.innerHTML = `Scoring… <a href="#/jobs/${esc(j.id)}">follow the job</a>; this page updates when it is done.`;
    } catch (e) { msg.className = "fail"; msg.textContent = e.message; }
  };
  const recheck = document.getElementById("t-recheck");
  if (recheck) recheck.onclick = async () => {        // FR-010: numbers change fast; YouTube's cache keeps a same-day recheck free
    const msg = document.getElementById("t-msg");
    try {
      const j = await post(`${base}/topics/score`, { topics: queued.slice(0, 20).map((/** @type {any} */ t) => t.text) });
      msg.className = "muted"; msg.innerHTML = `Checking again… <a href="#/jobs/${esc(j.id)}">follow the job</a>.`;
    } catch (e) { msg.className = "fail"; msg.textContent = e.message; }
  };
  box.querySelectorAll(".t-type").forEach((el) => { /** @type {HTMLSelectElement} */ (el).onchange = async () => {
    const s = /** @type {HTMLSelectElement} */ (el);
    try { await post(`${base}/topics/${s.dataset.n}/type`, { type: s.value }); } catch (e) { alert(e.message); }
  }; });
  box.querySelectorAll(".t-fit").forEach((el) => { /** @type {HTMLInputElement} */ (el).onchange = async () => {
    const i = /** @type {HTMLInputElement} */ (el);
    try { await post(`${base}/topics/${i.dataset.n}/fit`, { score: Number(i.value) }); fillTopics(slug); } catch (e) { alert(e.message); }
  }; });
  /** @type {HTMLButtonElement} */ (document.getElementById("t-refs-save")).onclick = async () => {
    try { await send("PUT", `${base}/references`, { channels: lines(field("t-refs").value) }); fillTopics(slug); } catch (e) { alert(e.message); }
  };
}

/** @param {string} top */
async function settingsLessons(top) {
  const { lessons } = await get("/lessons/shared");
  $app.innerHTML = `${top}<div class="panel"><p class="section-title">Shared lessons</p>
    <p class="muted">Lessons for every channel of every member. Members do not see them unless one stops their film.</p>
    ${lessonsTable(lessons, "/lessons/shared", false)}</div>${LESSON_FORM}`;
  wireLessons("/lessons/shared", () => settingsLessons(top));
}

const ANGLE = { curiosity: "Curiosity", number: "Number", question: "Question" };
/** The Publish block of a finished film job (specs/011 contracts/api.md). @param {string} film @param {any} sum */
async function fillPublish(film, sum) {
  const box = document.getElementById("publish");
  if (!box) return;
  const base = `${API}/films/${encodeURIComponent(film)}/publish`;
  let p;
  try { p = await get(`/films/${encodeURIComponent(film)}/publish`); }
  catch { box.innerHTML = `<p class="section-title">Publish</p><p class="muted">${sum.cut ? `The publish step was stopped: ${esc(sum.cut)}` : "No publish pack for this film."}</p>`; return; }
  const check = p.check.cut ? `The publish step was stopped: ${esc(p.check.cut)}`
    : p.check.pass ? "Publish check: pass" : `Publish check: ${p.check.problems.length} problem${p.check.problems.length === 1 ? "" : "s"}`;
  const blocked = (sum.blocked_by_lesson || []).map((/** @type {number} */ n) => `#${n}`).join(", ");
  box.innerHTML = `<p class="section-title">Publish</p>
    ${blocked ? `<p class="error">⚠ Do not publish yet: repeats lesson ${blocked}.</p>` : ""}
    <div class="pub-grid">${p.titles.map((/** @type {any} */ t, /** @type {number} */ i) => `<div class="pub-card">
      ${t.thumbnail ? `<img loading="lazy" src="${base}/${encodeURIComponent(t.thumbnail)}" alt="Thumbnail ${i + 1}">` : `<div class="pub-none muted">No picture</div>`}
      <p class="muted">${esc(ANGLE[t.angle] || t.angle)}${t.thumb_text ? ` · on the picture: “${esc(t.thumb_text)}”` : ""}</p>
      <p class="pub-title">${esc(t.text)}</p>
      <button class="copy" data-copy="t${i}">Copy title</button></div>`).join("")}</div>
    <p class="section-title" style="margin-top:14px">Description</p>
    <pre class="pub-desc" id="pub-desc">${esc(p.description)}</pre>
    <div class="row"><button class="copy" data-copy="desc">Copy description</button>
      ${p.subtitles ? `<a class="button" href="${base}/subtitles.srt">Download subtitles</a>` : ""}
      <a class="button" href="${base}.zip">Download pack</a></div>
    <p class="${p.check.pass && !p.check.cut ? "pass" : "muted"}" style="margin-top:10px">${check}</p>
    ${p.check.problems.length ? `<ul class="muted">${p.check.problems.map((/** @type {string} */ x) => `<li>${esc(x)}</li>`).join("")}</ul>` : ""}`;
  const texts = /** @type {Record<string, string>} */ ({ desc: p.description });
  p.titles.forEach((/** @type {any} */ t, /** @type {number} */ i) => { texts[`t${i}`] = t.text; });
  box.querySelectorAll("button.copy").forEach((el) => {
    const b = /** @type {HTMLButtonElement} */ (el);
    b.onclick = async () => {
      const text = texts[b.dataset.copy || ""] || "";
      try { await navigator.clipboard.writeText(text); }
      catch {                                    // no clipboard: select the description so it can be copied by hand
        const r = document.createRange(); r.selectNodeContents(/** @type {Node} */ (document.getElementById("pub-desc")));
        const sel = window.getSelection(); if (sel) { sel.removeAllRanges(); sel.addRange(r); }
        return;
      }
      const old = b.textContent; b.textContent = "Copied";
      setTimeout(() => { b.textContent = old; }, 2000);
    };
  });
}

// ---------- the parts of a film already done (specs/025) ----------
/** @param {any} j */
/** "3 min", "40 s" from seconds. @param {number} s */
const ageText = (s) => (s < 60 ? `${Math.max(1, Math.round(s))} s` : s < 3600 ? `${Math.round(s / 60)} min` : `${Math.floor(s / 3600)} h ${Math.round((s % 3600) / 60)} min`);
/** What the studio is doing now, in plain words (specs/081). @param {any} j */
function nowHtml(j) {
  const n = j.now;
  const ago = (/** @type {string} */ t) => (Date.now() - new Date(t).getTime()) / 1000;
  const quiet = n.quiet_s !== null && n.quiet_s !== undefined && n.quiet_s > 300;
  return `<div class="row spread"><p class="section-title">Now</p><span class="muted small">updates by itself</span></div>
    <div class="now-box"><span class="now-dot${quiet ? " quiet" : ""}" aria-hidden="true"></span><div>
      <p class="step-name">${n.stage ? `${esc(n.stage)}` : esc(j.step || "Working")}</p>
      <p class="now-doing">${quiet ? `No new activity for ${ageText(n.quiet_s)}: Claude may be thinking through a long step.`
        : n.doing ? `${esc(n.doing)}<span class="muted"> · for ${ageText(ago(n.since))}</span>` : "Starting…"}</p>
      ${n.drawing ? `<p class="now-drawing" id="now-drawing">${esc(n.drawing)}</p>` : ""}
      ${(n.recent || []).length ? `<p class="muted small now-recent">Just before: ${n.recent.map((/** @type {any} */ r) =>
        `${esc(r.doing)} <span class="num">(${ageText(ago(r.at))} ago)</span>`).join(" · ")}</p>` : ""}</div></div>`;
}
function stepHtml(j) {
  if (j.status === "running" && j.now) return nowHtml(j);
  const pct = j.progress && j.progress.total ? Math.round((100 * j.progress.done) / j.progress.total) : null;
  return `<p class="section-title">Current step</p>
    <div class="step-row"><p class="step-name">${esc(j.step)}</p>${pct !== null ? `<span class="muted num">${j.progress.done}/${j.progress.total}</span>` : ""}</div>
    ${pct !== null ? `<div class="bar"><i style="width:${pct}%"></i></div>` : ""}`;
}
/** The kind of the review the person opened from the list: the job page opens that step (specs/081). @type {string | null} */
let WANT_REVIEW = null, WANT_SCROLL = false;
/** @type {any} */
const DONE = { job: null, data: null, tab: null, group: 0, respelled: false, sheet: 1, shotMode: "sheet", shotCount: 24,
  lines: null, dur: null, labels: null, audio: null, playing: null, drawn: {}, flipFrame: 0, rmcScene: null, rmcPin: null, rmaPin: null, rmxAct: null, rmxPin: null, rmxFrame: 0, rmxPlay: false, rmxTimer: 0 };
const fileUrl = (/** @type {string} */ path) => `${API}/jobs/${encodeURIComponent(DONE.job.id)}/files/${path.split("/").map(encodeURIComponent).join("/")}`;
const mmss = (/** @type {number} */ s) => `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, "0")}`;
const shotFile = (/** @type {string} */ id) => `.check/shots/${id}.jpg`;

/** @param {any} j */
async function doneOpen(j) {
  if (!DONE.job || DONE.job.id !== j.id) Object.assign(DONE, { tab: null, group: 0, respelled: false, sheet: 1, shotMode: "sheet",
    shotCount: 24, lines: null, dur: null, labels: null, drawn: {}, follow: true });
  DONE.job = j;
  DONE.drawn = {};
  RAIL.editing = {}; RAIL.last = {};
  await railRefresh();
  const rv = RAIL.data && RAIL.data.review;
  if (rv && !rv.decision && !WANT_REVIEW) WANT_REVIEW = rv.kind;   // open on the step that waits for this person (its section:
                                                       // rmanimatic, rmcamera, rmactions on a Remotion film)
  await doneRefresh();
}
/** @param {boolean} [clicked] a click on a step: always draw it (live updates leave a playing section alone) */
async function doneRefresh(clicked = false) {
  const slot = document.getElementById("done-slot");
  if (!slot || !DONE.job) return;
  let d;
  try { d = await get(`/jobs/${encodeURIComponent(DONE.job.id)}/done`); } catch { return; }
  DONE.data = d;
  if (!d.film) { slot.hidden = true; return; }
  slot.hidden = false;
  const usable = d.steps.filter((/** @type {any} */ s) => d.sections[s.key]);
  let opened = false;
  if (WANT_REVIEW) {                                  // came from a review in the list: open its step's section
    const tab = Object.keys(TAB_POINT).find((t) => TAB_POINT[t] === WANT_REVIEW && d.sections[t]);
    WANT_REVIEW = null;
    if (tab) { DONE.tab = tab; opened = true; }
  }
  const wfNow = wfOf(RAIL.data);                     // specs/081: a running job follows the step Claude works on
  const nowTab = wfNow && DONE.job.status === "running" && wfAt(wfNow) ? WF_TAB[wfAt(wfNow)] : null;
  if (!opened && DONE.follow && nowTab && d.sections[nowTab]) DONE.tab = nowTab;
  if (!DONE.tab || !d.sections[DONE.tab]) DONE.tab = usable.length ? usable[0].key : null;
  if (opened && WANT_SCROLL) requestAnimationFrame(() => slot.scrollIntoView({ behavior: "smooth", block: "start" }));
  WANT_SCROLL = false;
  if (!slot.querySelector("#done-steps")) {
    slot.innerHTML = `<p class="section-title">Done so far</p><ul class="stages" id="done-steps" role="tablist"></ul><div id="done-now"></div><div id="done-body"></div>`;
  }
  const dn = slot.querySelector("#done-now");
  if (dn) {
    const lab = nowTab && DONE.tab !== nowTab ? (wfNow.steps.find((/** @type {any} */ x) => x.id === wfAt(wfNow)) || {}).label : null;
    dn.innerHTML = lab ? `<p class="notice now-note"><span class="now-dot" aria-hidden="true"></span> Now: <b>${esc(lab)}</b>. Claude is working on it;
      ${d.sections[nowTab] ? `<button class="btn small" id="done-follow">Show ${esc(lab)}</button>` : "it opens here by itself when there is something to see."}</p>` : "";
    const fb = dn.querySelector("#done-follow");
    if (fb) /** @type {HTMLElement} */ (fb).onclick = () => { DONE.follow = true; DONE.tab = nowTab; DONE.drawn = {}; doneRefresh(true); railMarks(); };
  }
  const wfv = wfOf(RAIL.data);
  const order = wfv ? wfv.steps.map((/** @type {any} */ s) => WF_TAB[s.id]) : [];
  const tabs = wfv ? d.steps.filter((/** @type {any} */ s) => d.sections[s.key])                 // specs/081
    .sort((/** @type {any} */ a, /** @type {any} */ b) => (order.indexOf(a.key) + 1 || 99) - (order.indexOf(b.key) + 1 || 99)) : d.steps;
  slot.querySelector("#done-steps").innerHTML = tabs.map((/** @type {any} */ s) => {
    const can = !!d.sections[s.key];
    const pct = s.progress ? ` ${Math.round((100 * s.progress.done) / s.progress.total)}%` : "";
    return `<li><button role="tab" data-t="${s.key}" class="st-${s.state}" ${can ? "" : "disabled"} aria-selected="${DONE.tab === s.key}">
      <span class="dot"></span>${esc(s.label)}${pct}</button></li>`;
  }).join("");
  slot.querySelectorAll("#done-steps button:not([disabled])").forEach((b) => {
    /** @type {HTMLElement} */ (b).onclick = () => { DONE.tab = /** @type {HTMLElement} */ (b).dataset.t; DONE.follow = false; doneRefresh(true); };
  });
  const sec = DONE.tab && d.sections[DONE.tab];
  const body = /** @type {HTMLElement} */ (slot.querySelector("#done-body"));
  if (!sec) { body.innerHTML = `<p class="muted">Nothing done yet.</p>`; return; }
  const key = `${DONE.tab}:${sec.version}`;
  if (DONE.drawn.key === key) return;                 // same content: keep what is open (and what is playing)
  if (!clicked && DONE.playing && body.contains(DONE.playing)) return;
  DONE.drawn.key = key;
  railMarks();                                        // "If you change …" follows the step shown
  stopAudio();
  await ({ script: doneScript, cast: doneCast, camera: doneCamera, rmcamera: doneRmCamera, rmanimatic: doneRmAnimatic, rmactions: doneRmActions, board: doneBoard, design: doneDesign, video: doneVideo, voice: doneVoice, animatic: doneAnimatic, shots: doneShots, mix: doneMix, render: doneRender, publish: donePublish }[DONE.tab] || (() => {}))(body, sec);
  await editPanel(body);
}
/** specs/026: the edit part of the open section. @param {HTMLElement} body */
async function editPanel(body) {
  if (!RAIL.data) return;
  const pt = TAB_POINT[DONE.tab];
  if (!pt) return;
  if (MODE === "online" && ["running", "queued"].includes(DONE.job.status)) {
    const n = document.createElement("p"); n.className = "muted small"; n.textContent = "Edits open when the film stops for your review.";
    body.prepend(n);
  }
  if (pt === "cast") { castBar(body); return; }
  if (pt === "animatic" && DONE.tab === "rmanimatic") { rmanimBar(body); return; }
  if (pt === "actions") { rmactBar(body); return; }
  if (pt === "animatic") { animaticBar(body); return; }
  if (pt === "camera" && DONE.tab === "rmcamera") { rmcamBar(body); return; }
  if (pt === "camera") { cameraBar(body); return; }
  if (pt === "board") { boardBar(body); wfStepBar(body); return; }
  if (pt === "design") { designBar(body); return; }
  if (pt === "video") { videoBar(body); return; }
  if (pt === "mix" && RAIL.data.sound) { editSound(body); return; }
  if (pt === "mix" && DONE.data && DONE.data.sections.mix && DONE.data.sections.mix.video) { approveBar(body, "mix"); return; }   // specs/081: Remotion
  const edit = { script: async () => { const sc = body.querySelector(".script"); if (sc) sc.remove(); await editScript(body); },
    voice: async () => { body.querySelectorAll(".tbl, .done-actions").forEach((x) => x.remove()); if (await editVoice(body) === false) approveBar(body, "voice"); },
    mix: async () => editMix(body),
    publish: async () => editPublish(body),
    shots: async () => {
      body.querySelectorAll(".thumbs, .sheet-img, .done-actions.spread, .sheet-img + p, #done-more-shots").forEach((x) => x.remove());
      await editShots(body);
    } }[pt];
  if (edit && (pendingFor(pt) || RAIL.open === pt)) { await edit(); return; }
  if (edit && canEdit(pt)) {                          // not waiting: the read-only view stays, with a way in
    const btn = document.createElement("button");
    btn.className = "btn"; btn.id = "open-edit";
    btn.textContent = { script: "Edit paragraphs", shots: "Change shots", voice: "Change the voice", mix: "Change the mix",
      publish: "Change the publish pack" }[pt];
    btn.onclick = () => { RAIL.open = pt; DONE.drawn = {}; doneRefresh(true); };
    body.prepend(btn);
  }
  approveBar(body, pt);
}
function stopAudio() {
  if (DONE.audio) { DONE.audio.pause(); DONE.audio = null; }
  if (DONE.playing) { DONE.playing.classList.remove("on"); DONE.playing.textContent = "▶"; DONE.playing = null; }
}
const facts = (/** @type {string[]} */ xs) => `<div class="facts">${xs.filter(Boolean).map((x) => `<span>${x}</span>`).join("")}</div>`;
const b = (/** @type {any} */ v) => `<b>${v ?? "—"}</b>`;

/** @param {HTMLElement} body @param {any} s */
function doneScript(body, s) {
  const ed = s.editor;
  body.innerHTML = facts([s.machine != null ? `Machine ${b(s.machine)}/10` : "",
    ed ? `Editor ${b(ed.score)}/10 after ${b(ed.fix_rounds)} fix round${ed.fix_rounds === 1 ? "" : "s"}` : "",
    `${b(num(s.words, 0))} words`, `${b(s.paragraphs)} paragraphs`, s.target_seconds ? `Target ${b(mmss(s.target_seconds))}` : "",
    `${b(s.sources)} sources`])
    + `<div class="script">${s.title ? `<p class="script-title">${esc(s.title)}</p>` : ""}
      ${s.excerpt.map((/** @type {any} */ x) => x.kind === "dir" ? `<p class="dir">${esc(x.text)}</p>`
        : `<p><span class="pid">${esc(x.id)}</span>${esc(x.text)}</p>`).join("")}
      ${s.paragraphs > 9 ? `<p class="muted">… ${s.paragraphs - 9} more paragraphs</p>` : ""}</div>
    <div class="row done-actions"><button class="btn" data-open="SCRIPT.md">Open the full script</button>
      <button class="btn" data-open="SOURCES.md">Sources (${s.sources})</button>
      ${s.rounds.map((/** @type {number} */ n) => `<button class="btn" data-review="${n}">Editor notes, round ${n}</button>`).join("")}</div>
    <div id="done-more"></div>`;
  body.querySelectorAll("[data-open]").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = async () => {
    const r = await fetch(fileUrl(/** @type {HTMLElement} */ (el).dataset.open), { credentials: "same-origin" });
    document.getElementById("done-more").innerHTML = `<pre class="doc">${esc(await r.text())}</pre>`;
  }; });
  body.querySelectorAll("[data-review]").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = async () => {
    const n = /** @type {HTMLElement} */ (el).dataset.review;
    const r = await (await fetch(fileUrl(`.check/review-r${n}.json`), { credentials: "same-origin" })).json();
    document.getElementById("done-more").innerHTML = `<div class="doc"><p><b>Round ${esc(n)}</b> · score ${esc(r.score)}/10${r.model ? ` · ${esc(r.model)}` : ""}</p>
      <ul>${(r.issues || []).map((/** @type {any} */ i) => `<li><b>${esc(i.level)}</b> ${esc(i.para)}: ${esc(i.reason)}</li>`).join("") || "<li>No issues.</li>"}</ul></div>`;
  }; });
}

/** @param {HTMLElement} body @param {any} s */
/** specs/076: a Remotion film's voice, one track cut by chapter: play each chapter and read its lines. */
function doneRmVoice(body, /** @type {any} */ s) {
  const src = `${fileUrl(s.audio)}?v=${esc(s.version || "")}`;
  const fmt = (/** @type {number} */ x) => `${Math.floor(x / 60)}:${String(Math.floor(x % 60)).padStart(2, "0")}`;
  body.innerHTML = `<p class="muted small">${s.chapters.length > 1 ? `${s.chapters.length} chapters · ` : ""}${fmt(s.seconds || 0)}${s.words ? ` · ${s.words} words` : ""} · ${s.chars} characters${s.model ? ` · ${esc(s.model)}` : ""}${s.engine ? ` · ${esc(s.engine)}` : ""}</p>
    <audio id="rm-voice" controls preload="metadata" src="${src}" style="width:100%;max-width:960px"></audio>
    <ol class="rm-chapters">${s.chapters.map((/** @type {any} */ c) => `<li><div class="row spread"><b>${esc(c.id)}${c.title ? ` · ${esc(c.title)}` : ""}</b>
        <span class="row"><span class="muted small">${fmt(c.s)}–${fmt(c.e)}</span> <button class="btn small" data-from="${c.s}" data-to="${c.e}" aria-label="Play ${esc(c.id)}">▶ Play</button></span></div>
      <p class="small">${esc(c.text)}</p></li>`).join("")}</ol>
    <p class="hint muted small">Listen to each chapter. To change a line or a pause, use "Request changes…" with what to change; reading again costs ElevenLabs credit, which Claude asks for first.</p>`;
  const a = /** @type {HTMLAudioElement} */ (body.querySelector("#rm-voice"));
  let stopAt = 0;
  a.ontimeupdate = () => { if (stopAt && a.currentTime >= stopAt) { a.pause(); stopAt = 0; } };
  body.querySelectorAll("[data-from]").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = () => {
    const e = /** @type {HTMLElement} */ (el);
    a.currentTime = Number(e.dataset.from); stopAt = Number(e.dataset.to) || 0; a.play();
  }; });
}
async function doneVoice(body, s) {
  if (s && s.remotion) { doneRmVoice(body, s); return; }
  if (!DONE.lines || DONE.drawn.linesVersion !== s.version) {
    try {
      DONE.lines = await (await fetch(fileUrl("lines.json"), { credentials: "same-origin" })).json();
      DONE.dur = await (await fetch(fileUrl("voices/dur.json"), { credentials: "same-origin" })).json().catch(() => ({}));
    } catch { DONE.lines = []; DONE.dur = {}; }
    DONE.drawn.linesVersion = s.version;
  }
  const paras = s.paras || [];
  const groups = [];
  for (let i = 0; i < paras.length; i += 10) groups.push(paras.slice(i, i + 10));
  if (DONE.group >= groups.length) DONE.group = 0;
  const inGroup = new Set(groups[DONE.group] || []);
  const rows = (DONE.lines || []).filter((/** @type {any} */ l) => DONE.respelled ? l.say : inGroup.has(l.para));
  const has = new Set(Object.keys(DONE.dur || {}));
  body.innerHTML = facts([`${b(s.lines)} lines`, s.voice ? `Voice ${b(esc(s.voice))} · speed ${b(s.speed)}` : "",
    `Voice check: ${b(s.pass ? "pass" : s.pass === false ? "not yet" : "—")}`, `${b(s.respelled)} lines read with a respelling`])
    + `<div class="row done-actions"><span class="seg"><button data-f="all" aria-pressed="${!DONE.respelled}">All lines</button>
        <button data-f="say" aria-pressed="${DONE.respelled}">Respelled only</button></span>
      ${DONE.respelled ? "" : `<label class="muted">Paragraphs <select id="done-group">${groups.map((g, i) =>
        `<option value="${i}"${i === DONE.group ? " selected" : ""}>${esc(g[0])}–${esc(g[g.length - 1])}</option>`).join("")}</select></label>`}</div>
    <div class="tbl"><table class="lines"><thead><tr><th></th><th>Line</th><th>Text</th><th>Length</th></tr></thead><tbody>
    ${rows.map((/** @type {any} */ l) => `<tr><td><button class="play" data-a="${esc(l.id)}" aria-label="Play ${esc(l.id)}" ${has.size && !has.has(l.id) ? "disabled" : ""}>▶</button></td>
      <td class="num">${esc(l.id)} · ${esc(l.para || "")}</td><td>${esc(l.text)}${l.say ? `<span class="say">Read as: “${esc(l.say)}”</span>` : ""}</td>
      <td class="num">${DONE.dur && DONE.dur[l.id] != null ? `${Number(DONE.dur[l.id]).toFixed(1)} s` : "—"}</td></tr>`).join("") || `<tr><td colspan="4" class="muted">No lines.</td></tr>`}
    </tbody></table></div>`;
  body.querySelectorAll(".seg button").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = () => {
    DONE.respelled = /** @type {HTMLElement} */ (el).dataset.f === "say"; doneVoice(body, s);
  }; });
  const g = /** @type {HTMLSelectElement | null} */ (body.querySelector("#done-group"));
  if (g) g.onchange = () => { DONE.group = Number(g.value); doneVoice(body, s); };
  body.querySelectorAll(".play[data-a]").forEach((el) => { /** @type {HTMLButtonElement} */ (el).onclick = () => {
    const was = DONE.playing === el;
    stopAudio();
    if (was) return;
    const a = new Audio(fileUrl(`voices/${/** @type {HTMLElement} */ (el).dataset.a}.wav`));
    DONE.audio = a; DONE.playing = el; el.classList.add("on"); el.textContent = "❚❚";
    a.onended = () => stopAudio();
    a.play().catch(() => stopAudio());
  }; });
}

/** @param {HTMLElement} body @param {any} s */
async function doneShots(body, s) {
  if (s.labels && !DONE.labels) {
    try { DONE.labels = (await (await fetch(fileUrl(".check/labels.json"), { credentials: "same-origin" })).json()).labels || {}; }
    catch { DONE.labels = {}; }
  }
  const ids = Array.from({ length: s.shots }, (_, i) => `S${String(i + 1).padStart(3, "0")}`);
  if (DONE.sheet > s.sheets) DONE.sheet = 1;
  const grid = DONE.shotMode === "grid";
  body.innerHTML = facts([`${b(s.shots)} shots`, `Plan check ${b(s.plan_pass ? "pass" : s.plan_pass === false ? "not yet" : "—")}`,
    `Shot check ${b(s.shots_pass ? "pass" : s.shots_pass === false ? "not yet" : "—")}${s.warnings ? ` · ${s.warnings} style warning${s.warnings === 1 ? "" : "s"}${s.accepted ? " accepted" : ""}` : ""}`,
    s.extras ? `${b(s.extras)} extra frames (speech bubbles, cards)` : ""])
    + `<div class="row done-actions spread"><span class="seg" id="done-mode"><button data-m="sheet" aria-pressed="${!grid}">Contact sheets</button>
        <button data-m="grid" aria-pressed="${grid}">Shot by shot</button></span>
      ${grid ? "" : `<span class="seg">${Array.from({ length: s.sheets }, (_, i) => `<button data-s="${i + 1}" aria-pressed="${DONE.sheet === i + 1}">${i + 1}</button>`).join("")}</span>`}</div>
    ${grid ? `<div class="thumbs">${ids.slice(0, DONE.shotCount).map((id) => {
        const l = (DONE.labels || {})[id] || {};
        return `<figure class="thumb"><img src="${fileUrl(shotFile(id))}" alt="${id}" loading="lazy"><figcaption><code>${id}</code><span class="muted">${esc([l.scale, l.place].filter(Boolean).join(" · "))}</span></figcaption></figure>`;
      }).join("")}</div>${DONE.shotCount < ids.length ? `<p><button class="btn" id="done-more-shots">Show more (${ids.length - DONE.shotCount} left)</button></p>` : ""}`
      : `<img class="sheet-img" src="${fileUrl(`.check/shots/sheet-${DONE.sheet}.jpg`)}" alt="Contact sheet ${DONE.sheet}">
         <p class="muted small">Sheet ${DONE.sheet} of ${s.sheets} · click to enlarge</p>`}
    ${s.accepted ? `<p class="muted small">Accepted: ${esc(s.accepted)}</p>` : ""}`;
  body.querySelectorAll("#done-mode button").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = () => {
    DONE.shotMode = /** @type {HTMLElement} */ (el).dataset.m; doneShots(body, s);
  }; });
  body.querySelectorAll("[data-s]").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = () => {
    DONE.sheet = Number(/** @type {HTMLElement} */ (el).dataset.s); doneShots(body, s);
  }; });
  const more = document.getElementById("done-more-shots");
  if (more) more.onclick = () => { DONE.shotCount += 24; doneShots(body, s); };
  body.querySelectorAll(".sheet-img, .thumb img").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = () => {
    const lb = document.createElement("div"); lb.className = "done-zoom"; lb.setAttribute("role", "dialog");
    lb.innerHTML = `<img src="${/** @type {HTMLImageElement} */ (el).src}" alt="">`;
    lb.onclick = () => lb.remove(); document.body.append(lb);
  }; });
}

/** @param {HTMLElement} body @param {any} s */
function doneMix(body, s) {
  body.innerHTML = facts([s.seconds ? `Length ${b(mmss(s.seconds))}` : "", s.video ? "The final film: voice + music + sound" : "Voice + music + sound"])
    + (s.video ? `<video class="done-video" controls preload="metadata" playsinline style="width:100%" src="${fileUrl(s.video)}?v=${esc(s.version)}"></video>`
      : `<audio controls preload="metadata" src="${fileUrl("out/mix.wav")}"></audio>`);
  const a = /** @type {HTMLMediaElement} */ (body.querySelector("video, audio"));
  a.onplay = () => { DONE.playing = a; };
  a.onpause = () => { if (DONE.playing === a) DONE.playing = null; };
}

/** specs/081: the Publish tab; the edit panel below lists the titles with their thumbnails. @param {HTMLElement} body @param {any} s */
function donePublish(body, s) {
  body.innerHTML = facts([`${b(s.titles)} title${s.titles === 1 ? "" : "s"} with a thumbnail each`, "Pick one, then approve"]);
}

/** @param {HTMLElement} body @param {any} s */
function doneRender(body, s) {
  const total = s.chunks_total || 0, done = s.chunks_done || 0, w = s.workers || 1;
  body.innerHTML = facts([`${b(done)} of ${b(total)} chunks`, s.mode ? `${b(s.mode === "gpu" ? "GPU" : "Software")}${s.workers ? ` · ${s.workers} workers` : ""}` : ""])
    + `<div class="chunks" aria-label="${done} of ${total} chunks done">${Array.from({ length: total }, (_, i) =>
      `<i class="${i < done ? "d" : i < done + w && done < total ? "r" : ""}"></i>`).join("")}</div>`;
}

// ---------- review points and edits (specs/026) ----------
/** @type {any} */
const RAIL = { data: null, editing: {}, last: {}, msg: {} };
const STATE_LABEL = { done: "Done", running: "Running", waiting: "Waiting for you", todo: "Not yet", stale: "Must run again", skipped: "Skipped" };
const STEP_TAB = { Script: "script", Cast: "cast", Camera: "camera", Board: "board", Voice: "voice", Animatic: "animatic", Shots: "shots", Mix: "mix", Render: "render", "Self-check": "selfcheck", Publish: "publish" };
const TAB_POINT = { script: "script", cast: "cast", camera: "camera", rmcamera: "camera", rmanimatic: "animatic", rmactions: "actions", design: "design", board: "board", video: "video", voice: "voice", animatic: "animatic", shots: "shots", mix: "mix", publish: "publish" };
const POINT_STEP = { script: "Script", cast: "Cast", camera: "Camera", actions: "Actions", design: "Design", board: "Board", video: "Video", voice: "Voice", animatic: "Animatic", shots: "Shots", mix: "Mix", publish: "Publish" };

/** specs/081: a film on the full workflow (specs/076) shows its own ten steps everywhere on the job page.
 * The Done-so-far section of each workflow step. */
const WF_TAB = { script: "script", voice: "voice", design: "design", animatic: "rmanimatic", camera: "rmcamera", actions: "rmactions",
  board: "board", video: "video", mix: "mix", publish: "publish" };
/** @param {any} v the /steps view */
const wfOf = (v) => (v && v.workflow && (v.workflow.steps || []).length ? v.workflow : null);
/** The step a running job works on (its `now.stage`), else the first step not passed: a step whose approval went stale
 * behind the running one is not the one at work. @param {any} wf */
const wfAt = (wf) => { const n = DONE.job && DONE.job.now, s = n && wf.steps.find((/** @type {any} */ x) => x.label === n.stage); return s ? s.id : wf.next; };
/** The Steps bar of a workflow film. @param {any} v @param {any} wf */
function wfRailHtml(v, wf) {
  const running = DONE.job && DONE.job.status === "running";
  const hm = (/** @type {string} */ t) => new Date(t).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" });
  return `<ol class="rail wf" role="tablist">${wf.steps.map((/** @type {any} */ s, i) => {
    const pt = v.points[s.id] || {};
    const waiting = v.review && !v.review.decision && v.review.kind === s.id;
    const working = s.id === wfAt(wf) && !waiting && running;
    const [st, note] = waiting ? ["waiting", "Waiting for you"] : working ? ["running", "Working now"]
      : s.state === "approved" ? ["done", pt.approved_at ? `Approved ${hm(pt.approved_at)}` : "Approved"]
      : s.passed ? ["done", "Approved so far"] : s.state === "soon" ? ["skipped", "Soon"]
      : !s.open ? ["todo", "Locked"] : s.state === "stale" || s.state === "must_run_again" ? ["stale", STATE_LABEL.stale]
      : s.state === "rejected" ? ["stale", "Sent back"] : s.id === wf.next ? ["todo", "Next"] : ["todo", "Not yet"];
    const tab = WF_TAB[s.id];
    return `<li><button class="rs st-${st}" data-tab="${esc(tab || "")}" ${tab && (s.open || working) && s.state !== "soon" ? "" : "disabled"}
        aria-selected="${tab === DONE.tab}" title="${esc(note)}">
      <span class="n"><span>${i + 1}</span>${pt.on ? `<span class="gate">REVIEW</span>` : ""}</span>
      <span class="t">${working ? '<span class="now-dot" aria-hidden="true"></span>' : ""}${esc(s.label)}</span><span class="s">${esc(note)}</span></button></li>`;
  }).join("")}</ol>`;
}
async function railRefresh() {
  const slot = document.getElementById("rail-slot");
  if (!slot || !DONE.job) return;
  let v;
  try { v = await get(`/jobs/${encodeURIComponent(DONE.job.id)}/steps`); } catch { slot.hidden = true; return; }
  RAIL.data = v;
  slot.hidden = false;
  const wait = v.review && !v.review.decision ? POINT_STEP[v.review.kind] : null;
  const wf = wfOf(v);
  slot.innerHTML = `<div class="rail-head"><p class="section-title">Steps</p>
      ${wait ? `<span class="badge s-waiting_review">Waiting for you: ${esc(wait)}</span>` : v.busy ? `<span class="badge">Busy: ${esc(v.busy.step)}</span>` : ""}</div>
    ${wf ? wfRailHtml(v, wf) : `<ol class="rail" role="tablist">${v.steps.map((/** @type {any} */ s, i) => `<li><button class="rs st-${s.state}" data-step="${esc(s.name)}"
        ${STEP_TAB[s.name] ? "" : "disabled"} aria-selected="${STEP_TAB[s.name] === DONE.tab}">
        <span class="n"><span>${i + 1}</span>${s.review_on ? `<span class="gate">REVIEW</span>` : ""}</span>
        <span class="t">${esc(s.label || s.name)}</span><span class="s">${esc(s.state === "stale" ? STATE_LABEL.stale : s.approved_at
          ? `Approved ${new Date(s.approved_at).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" })}`
          : s.note || STATE_LABEL[s.state] || s.state)}</span></button></li>`).join("")}</ol>`}
    <div id="impact"></div>
    <div class="point-toggles" id="point-toggles"><span class="muted small">Stop for my review at:</span>
      ${(wf ? wf.steps.filter((/** @type {any} */ x) => x.state !== "soon" && v.points[x.id]).map((/** @type {any} */ x) => [x.id, x.label])
        : POINTS.filter(([k]) => v.points[k] && !(["cast", "camera", "board", "animatic", "shots"].includes(k) && v.points[k].state === "skipped"))).map(([k, l]) => {
        const pt = v.points[k], locked = ["approved", "waiting", "skipped"].includes(pt.state) || ["done", "failed", "stopped"].includes(DONE.job.status);
        return `<label class="check small" title="${locked ? esc(`${l}: ${pt.state}`) : ""}"><input type="checkbox" value="${k}" ${pt.on ? "checked" : ""} ${locked ? "disabled" : ""}> <span>${esc(l.replace(" (before render)", "").replace(" (After Effects films)", ""))}</span></label>`;
      }).join("")}<span class="msg small" id="points-msg"></span></div>`;
  slot.querySelectorAll("#point-toggles input").forEach((el) => { /** @type {HTMLInputElement} */ (el).onchange = async () => {
    const on = Array.from(slot.querySelectorAll("#point-toggles input:checked")).map((x) => /** @type {HTMLInputElement} */ (x).value);
    try { await send("PUT", `/jobs/${encodeURIComponent(DONE.job.id)}/points`, { on }); await railRefresh(); }
    catch (err) { const m = document.getElementById("points-msg"); if (m) m.textContent = /** @type {Error} */ (err).message; }
  }; });
  slot.querySelectorAll("button[data-tab]:not([disabled])").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = () => {
    const tab = /** @type {HTMLElement} */ (el).dataset.tab || "";
    if (DONE.data && DONE.data.sections[tab]) { DONE.tab = tab; DONE.follow = false; DONE.drawn = {}; doneRefresh(true); railMarks(); }
    else { const m = document.getElementById("points-msg"); if (m) m.textContent = "Nothing to show for this step yet."; }
  }; });
  slot.querySelectorAll("button[data-step]:not([disabled])").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = () => {
    const tab = STEP_TAB[/** @type {HTMLElement} */ (el).dataset.step];
    if (DONE.data && DONE.data.sections[tab]) { DONE.tab = tab; DONE.drawn = {}; doneRefresh(true); railMarks(); }
  }; });
  railMarks();
}
function railMarks() {
  const v = RAIL.data, box = document.getElementById("impact");
  if (!v || !box) return;
  document.querySelectorAll("#rail-slot button[data-step]").forEach((el) =>
    el.setAttribute("aria-selected", String(STEP_TAB[/** @type {HTMLElement} */ (el).dataset.step] === DONE.tab)));
  document.querySelectorAll("#rail-slot button[data-tab]").forEach((el) =>
    el.setAttribute("aria-selected", String(/** @type {HTMLElement} */ (el).dataset.tab === DONE.tab)));
  const pt = TAB_POINT[DONE.tab];
  const wf = wfOf(v);
  if (wf) {                                           // a workflow film: the later steps already reached run again
    const at = wf.steps.findIndex((/** @type {any} */ s) => s.id === pt);
    const later = at < 0 ? [] : wf.steps.slice(at + 1).filter((/** @type {any} */ s) => !["not_reached", "soon"].includes(s.state));
    box.innerHTML = at < 0 ? "" : `<p class="impact"><b>If you change ${esc(wf.steps[at].label)}:</b> ${later.length
      ? later.map((/** @type {any} */ s) => `<span class="chip">↻ ${esc(s.label)}</span>`).join(" ") + ` <span class="muted">run again, and their approvals stop counting.</span>`
      : `<span class="muted">no later step has been made yet.</span>`}</p>`;
    return;
  }
  const hit = pt ? v.impact[pt] : null;
  box.innerHTML = pt ? `<p class="impact"><b>If you change ${esc(POINT_STEP[pt])}:</b> ${hit.length
    ? hit.map((/** @type {string} */ x) => `<span class="chip">↻ ${esc((v.steps.find((/** @type {any} */ st) => st.name === x) || {}).label || x)}</span>`).join(" ") + ` <span class="muted">run again, and their approvals stop counting.</span>`
    : `<span class="muted">nothing else runs again.</span>`}</p>` : "";
}
/** The point is waiting for this person's review. @param {string} pt */
const pendingFor = (pt) => RAIL.data && RAIL.data.review && !RAIL.data.review.decision && RAIL.data.review.kind === pt ? RAIL.data.review : null;
/** Edits are open while the job is not finished and the step is not busy. @param {string} pt */
function canEdit(pt) {
  const v = RAIL.data;
  if (!v || !DONE.job || ["done", "failed", "stopped"].includes(DONE.job.status)) return false;
  if (MODE === "online" && !["waiting_review", "waiting_resume"].includes(DONE.job.status)) return false;   // edits run while it waits
  if (v.busy && (v.busy.step === POINT_STEP[pt] || (v.impact[pt] || []).includes(v.busy.step))) return false;
  return v.points[pt] && v.points[pt].state !== "skipped";
}
// One edit at a time: the next one reads its base only when the one before has finished (specs/039: picking options
// shot after shot faster than an edit finishes sent the old fingerprint and came back "conflict").
/** @type {Promise<any>} */
let EDIT_Q = Promise.resolve();
/** Send one edit and wait for its result (the page never writes a file itself). @param {string} point @param {string} op @param {any} args @param {string} [base] another fingerprint (037: the sound plan or its notes) */
function sendEdit(point, op, args, base) {
  const run = EDIT_Q.then(() => sendEditNow(point, op, args, base));
  EDIT_Q = run.catch(() => {});
  return run;
}
/** @param {string} point @param {string} op @param {any} args @param {string} [base] @param {boolean} [retried] @returns {Promise<any>} */
async function sendEditNow(point, op, args, base, retried) {
  const fp = base || RAIL.data.points[point].fingerprint;
  const a = await post(`/jobs/${encodeURIComponent(DONE.job.id)}/actions`, { point, op, args, base: fp });
  for (let i = 0; i < 1200; i++) {
    await new Promise((r) => setTimeout(r, i < 20 ? 300 : 1000));
    const x = await get(`/jobs/${encodeURIComponent(DONE.job.id)}/actions/${a.id}`);
    if (["queued", "running"].includes(x.status)) continue;
    if (x.result && x.result.fingerprint && RAIL.data.points[point]) RAIL.data.points[point].fingerprint = x.result.fingerprint;
    await railRefresh();
    // choosing a shot's option sets one whole value: after a conflict it is safe to send it once more on the new base
    if (x.status === "conflict" && op === "camera-choose" && !base && !retried) return sendEditNow(point, op, args, base, true);
    return x;
  }
  throw new Error("The edit is taking long; its result will show in the log.");
}
const editMsg = (/** @type {any} */ x) => x.status === "conflict" ? "Changed since you opened it: reload the page."
  : x.status === "busy" ? (x.result && x.result.error) || "Busy: try again when the running step ends."
  : x.status === "invalid" || x.status === "failed" ? (x.result && x.result.error) || "The edit was not saved."
  : x.result && x.result.code === 1 ? "Saved, but the check does not pass yet." : "Saved.";
/** Approve / request changes for the point shown. @param {HTMLElement} body @param {string} pt @param {string} [blocked] why approve is off */
function approveBar(body, pt, blocked) {
  const r = pendingFor(pt);
  const old = body.querySelector(".approve-bar"); if (old) old.remove();
  if (!r) return;
  const bar = document.createElement("div");
  bar.className = "approve-bar";
  bar.innerHTML = `<div class="row spread"><span class="muted" id="approve-why">${esc(blocked || `Approving lets the film go on after ${POINT_STEP[pt]}.`)}</span>
      <span class="row"><button class="btn" id="ask-changes">Request changes…</button>
      <button class="primary" id="approve" ${blocked ? "disabled" : ""}>Approve ${esc(POINT_STEP[pt].toLowerCase())}</button></span></div>
    <div id="changes-box" hidden><textarea id="changes-note" maxlength="4000" placeholder="What should change?"></textarea>
      <div class="row"><button class="btn" id="send-note">Send back with this note</button></div></div>
    <p class="muted small" id="approve-msg" role="status"></p>`;
  body.prepend(bar);
  const msg = /** @type {HTMLElement} */ (bar.querySelector("#approve-msg"));
  /** @type {HTMLElement} */ (bar.querySelector("#ask-changes")).onclick = () => { /** @type {HTMLElement} */ (bar.querySelector("#changes-box")).hidden = false; };
  /** @type {HTMLElement} */ (bar.querySelector("#approve")).onclick = async (e) => {
    const btn = /** @type {HTMLButtonElement} */ (e.currentTarget); btn.disabled = true;
    const any = /** @type {HTMLInputElement | null} */ (bar.querySelector("#approve-anyway"));
    try { await post(`/reviews/${encodeURIComponent(r.id)}/decision`, { value: "approve", base: RAIL.data.points[pt].fingerprint, ...(any && any.checked ? { anyway: true } : {}) }); DONE.follow = true; route(); }
    catch (err) { msg.className = "fail small"; msg.textContent = err.message; btn.disabled = false; }
  };
  /** @type {HTMLElement} */ (bar.querySelector("#send-note")).onclick = async () => {
    const note = /** @type {HTMLTextAreaElement} */ (bar.querySelector("#changes-note")).value.trim();
    if (note.length < 3) { msg.className = "fail small"; msg.textContent = "Say what should change (at least 3 characters)."; return; }
    try { await post(`/reviews/${encodeURIComponent(r.id)}/decision`, { value: "revise", note }); route(); }
    catch (err) { msg.className = "fail small"; msg.textContent = err.message; }
  };
}

// ---------- the Animatic of an After Effects film (specs/035) ----------
const ANIM_PAD = 0.25;                                  // a shot ends this long after its last word (research R3)
/** A file of the animatic, with its ?v= cache key kept. @param {string} u */
const animUrl = (u) => { const [p, q] = u.split("?"); return fileUrl(p) + (q ? `?${q}` : ""); };
const secs = (/** @type {number} */ x) => `${x < 0 ? "−" : "+"}${Math.abs(x).toFixed(2).replace(/0$/, "")} s`;
/** One fit edit (base: the shot lengths shown). @param {string} op @param {any} args */
async function animEdit(op, args) {
  const notes = op.startsWith("animatic-note-");        // notes ride on the notes' base, the rest on the shot lengths
  const base = notes ? RAIL.data.animatic.notes_base || undefined : RAIL.data.animatic.timing_base;
  const a = await post(`/jobs/${encodeURIComponent(DONE.job.id)}/actions`, { point: "animatic", op, args, base });
  for (let i = 0; i < 600; i++) {
    await new Promise((r) => setTimeout(r, i < 20 ? 250 : 1000));
    const x = await get(`/jobs/${encodeURIComponent(DONE.job.id)}/actions/${a.id}`);
    if (!["queued", "running"].includes(x.status)) { await railRefresh(); return x; }
  }
  throw new Error("The edit is taking long; its result will show in the log.");
}
/** All notes of one shot, in order (open first numbering: 1, 2, … as pinned). @param {any} a @param {string} id */
const animNotes = (a, id) => ((a.notes && a.notes.shots && a.notes.shots[id] && a.notes.shots[id].notes) || []);
/** The note box of the chosen shot: its clip, pins at the paused frame, the shot's notes and a general note. @param {any} a @param {boolean} can */
function animNoteBox(a, can) {
  const s = a.shots.find((/** @type {any} */ x) => x.id === DONE.animShot);
  if (!s) return `<p class="muted small" id="anim-note-hint">Click a shot to watch it and pin notes on it.</p>`;
  const len = s.t1 - s.t0, lot = new Set(((a.notes && a.notes.lot) || {}).notes || []);
  const open = animNotes(a, s.id).filter((/** @type {any} */ n) => !n.done), done = animNotes(a, s.id).filter((/** @type {any} */ n) => n.done && n.reply);
  const pin = DONE.animPin && DONE.animPin.shot === s.id ? DONE.animPin : null;
  const pins = open.map((/** @type {any} */ n, /** @type {number} */ i) => n.frame === "clip" && n.x != null
    ? `<i class="pin" data-at="${n.at}" style="left:${n.x}%;top:${n.y}%">${i + 1}</i>` : "").join("")
    + (pin ? `<i class="pin new" data-at="${pin.at}" style="left:${pin.x}%;top:${pin.y}%">${open.length + 1}</i>` : "");
  const li = (/** @type {any} */ n, /** @type {number} */ i) => `<li data-note="${esc(n.id)}"${n.at != null ? ` data-seek="${n.at}"` : ""}>
      <span><b>${n.done ? "✓" : i + 1}.</b> ${esc(n.text)} <span class="muted small">${n.frame === "clip" ? `at ${Number(n.at).toFixed(2)} s` : n.at != null ? `around ${Number(n.at).toFixed(2)} s` : "the whole shot"}${lot.has(n.id) ? " · sent to Claude" : ""}</span>
      ${n.reply ? `<br><span class="small reply">↳ ${esc(n.reply)}</span>` : ""}</span>
      ${can && !n.done && !lot.has(n.id) ? `<button class="btn small" data-ndel="${esc(n.id)}" aria-label="Delete note ${i + 1}">Delete</button>` : ""}</li>`;
  return `<div class="anim-note" id="anim-note" data-shot="${esc(s.id)}">
    <div class="row spread"><b>${esc(s.id)} · ${len.toFixed(1)} s</b><button class="btn small" id="anim-note-close">Close</button></div>
    <div class="clipwrap" id="anim-clipwrap">${s.clip_url ? `<video class="anim-clip" src="${animUrl(s.clip_url)}" playsinline preload="auto" autoplay></video>` : `<div class="anim-none muted">No clip yet: build the draft.</div>`}${pins}</div>
    <div class="row clipbar"><button class="btn small" id="anim-play">Pause</button>
      <input type="range" id="anim-seek" min="0" max="${len.toFixed(2)}" step="0.01" value="0" aria-label="Time in the shot">
      <span class="tabnum small" id="anim-time">0.00 s</span></div>
    <p class="muted small">${can ? "Pause on a frame, then click the picture to pin a note there." : "Notes can be added while the animatic waits for your review."}</p>
    ${pin ? `<div class="pinform"><label class="small" for="anim-pin-note">Note ${open.length + 1} at ${pin.at.toFixed(2)} s</label>
      <textarea id="anim-pin-note" rows="2" maxlength="2000" placeholder="What should change here?">${esc(pin.text || "")}</textarea>
      <div class="row"><button class="btn small accent" id="anim-pin-save">Save note</button><button class="btn small" id="anim-pin-cancel">Cancel</button></div>
      <p class="small fail" id="anim-pin-msg" role="status"></p></div>` : ""}
    ${open.length || done.length ? `<ol class="anim-notes">${open.map(li).join("")}${done.map(li).join("")}</ol>` : ""}
    ${can ? `<div class="row"><textarea id="anim-gen" rows="1" maxlength="2000" placeholder="A note on the whole shot"></textarea><button class="btn small" id="anim-gen-add">Add note</button></div>
      <p class="small fail" id="anim-gen-msg" role="status"></p>` : ""}</div>`;
}
/** Wire the note box. @param {HTMLElement} body @param {any} a @param {() => void} redraw */
function animNoteWire(body, a, redraw) {
  const box = /** @type {HTMLElement | null} */ (body.querySelector("#anim-note"));
  if (!box) return;
  const shot = /** @type {string} */ (box.dataset.shot);
  const v = /** @type {HTMLVideoElement | null} */ (box.querySelector("video.anim-clip"));
  const play = /** @type {HTMLButtonElement} */ (box.querySelector("#anim-play"));
  const seek = /** @type {HTMLInputElement} */ (box.querySelector("#anim-seek")), time = /** @type {HTMLElement} */ (box.querySelector("#anim-time"));
  const showPins = () => {
    const t = v ? v.currentTime : 0, still = !v || v.paused;
    box.querySelectorAll(".clipwrap .pin").forEach((p) => {
      const el = /** @type {HTMLElement} */ (p);
      el.hidden = !(el.classList.contains("new") || (still && Math.abs(Number(el.dataset.at) - t) <= 0.3));
    });
  };
  if (v) {
    stopAudio();
    const still = DONE.animPin && DONE.animPin.shot === shot ? DONE.animPin.at : DONE.animAt;   // a redraw keeps the paused frame
    if (still != null) { v.autoplay = false; v.addEventListener("loadedmetadata", () => { v.currentTime = still; }, { once: true }); }
    v.addEventListener("timeupdate", () => { seek.value = String(v.currentTime); time.textContent = `${v.currentTime.toFixed(2)} s`; showPins(); });
    v.addEventListener("play", () => { DONE.animAt = null; play.textContent = "Pause"; showPins(); });
    v.addEventListener("pause", () => { DONE.animAt = v.currentTime; play.textContent = "Play"; showPins(); });
    v.addEventListener("seeked", () => { if (v.paused) DONE.animAt = v.currentTime; showPins(); });
    if (still != null) play.textContent = "Play";
    play.onclick = () => { if (v.paused) v.play().catch(() => {}); else v.pause(); };
    seek.oninput = () => { v.pause(); v.currentTime = Number(seek.value); };
  } else play.disabled = true;
  showPins();
  const wrap = /** @type {HTMLElement} */ (box.querySelector("#anim-clipwrap"));
  wrap.onclick = (e) => {
    if (!v) return;
    if (!v.paused) { v.pause(); return; }
    if (!canEdit("animatic")) return;
    const r = v.getBoundingClientRect();
    const x = Math.min(100, Math.max(0, ((e.clientX - r.left) / r.width) * 100)), y = Math.min(100, Math.max(0, ((e.clientY - r.top) / r.height) * 100));
    const old = /** @type {HTMLTextAreaElement | null} */ (box.querySelector("#anim-pin-note"));
    DONE.animPin = { shot, at: Math.round(v.currentTime * 100) / 100, x: Math.round(x * 10) / 10, y: Math.round(y * 10) / 10, text: old ? old.value : "" };
    redraw();
    /** @type {HTMLElement | null} */ (body.querySelector("#anim-pin-note"))?.focus();
  };
  box.querySelectorAll("[data-seek]").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = (e) => {
    if (!v || /** @type {HTMLElement} */ (e.target).closest("button")) return;
    v.pause(); v.currentTime = Number(/** @type {HTMLElement} */ (el).dataset.seek);
  }; });
  /** @type {HTMLElement} */ (box.querySelector("#anim-note-close")).onclick = () => { DONE.animShot = null; DONE.animPin = null; DONE.animAt = null; redraw(); };
  const cancel = /** @type {HTMLElement | null} */ (box.querySelector("#anim-pin-cancel"));
  if (cancel) cancel.onclick = () => { DONE.animPin = null; redraw(); };
  /** @param {HTMLButtonElement} btn @param {HTMLElement} m @param {any} args @param {() => void} [after] */
  const add = async (btn, m, args, after) => {
    btn.disabled = true;
    try {
      const x = await animEdit("animatic-note-add", { shot, ...args });
      if (x.status !== "done") { m.textContent = editMsg(x); btn.disabled = false; return; }
      if (after) after();
      redraw();
    } catch (err) { m.textContent = /** @type {Error} */ (err).message; btn.disabled = false; }
  };
  const save = /** @type {HTMLButtonElement | null} */ (box.querySelector("#anim-pin-save"));
  if (save) save.onclick = () => {
    const text = /** @type {HTMLTextAreaElement} */ (box.querySelector("#anim-pin-note")).value.trim(), m = /** @type {HTMLElement} */ (box.querySelector("#anim-pin-msg"));
    if (!text) { m.textContent = "Write what should change."; return; }
    const p = DONE.animPin;
    add(save, m, { text, at: p.at, x: p.x, y: p.y }, () => { DONE.animPin = null; });
  };
  const gen = /** @type {HTMLButtonElement | null} */ (box.querySelector("#anim-gen-add"));
  if (gen) gen.onclick = () => {
    const text = /** @type {HTMLTextAreaElement} */ (box.querySelector("#anim-gen")).value.trim(), m = /** @type {HTMLElement} */ (box.querySelector("#anim-gen-msg"));
    if (!text) { m.textContent = "Write the note first."; return; }
    add(gen, m, { text });
  };
  box.querySelectorAll("[data-ndel]").forEach((el) => { /** @type {HTMLButtonElement} */ (el).onclick = async () => {
    /** @type {HTMLButtonElement} */ (el).disabled = true;
    try { const x = await animEdit("animatic-note-delete", { shot, note: /** @type {HTMLElement} */ (el).dataset.ndel }); if (x.status !== "done") alert(editMsg(x)); }
    catch (err) { alert(/** @type {Error} */ (err).message); }
    redraw();
  }; });
}
/** @param {HTMLElement} body @param {any} _s */
async function doneAnimatic(body, _s) {
  if (!RAIL.data || !RAIL.data.animatic) await railRefresh();
  const a = RAIL.data && RAIL.data.animatic;
  if (!a) { body.innerHTML = `<p class="muted">No animatic for this film.</p>`; return; }
  if (!a.started) { body.innerHTML = `<p class="muted">${esc(a.error || "The animatic starts after the voice is approved.")}</p>`; return; }
  const can = canEdit("animatic");
  const T = a.duration || 1, pct = (/** @type {number} */ x) => `${(100 * x / T).toFixed(3)}%`;
  const over = a.silence != null && a.silence > a.limit;
  const shots = a.shots.map((/** @type {any} */ s) => `<div class="sh" style="left:${pct(s.t0)};width:${pct(s.t1 - s.t0)}" title="${esc(s.id)} · ${(s.t1 - s.t0).toFixed(2)} s">${esc(s.id)}</div>`).join("");
  const lines = a.shots.flatMap((/** @type {any} */ s) => s.lines).map((/** @type {any} */ l) =>
    `<div class="vo" style="left:${pct(l.at)};width:${pct(Math.max(0.05, l.end - l.at))}" title="${esc(l.id)}: ${esc(l.text)}"></div>`).join("");
  const gaps = (a.gaps || []).map((/** @type {any} */ g) => `<div class="gap" style="left:${pct(g.t0)};width:${pct(g.length)}" title="${g.length.toFixed(2)} s silent in ${esc(g.shot)}"></div>`).join("");
  const sugg = a.shots.filter((/** @type {any} */ s) => s.fit && s.fit.state === "new");
  const fitRow = (/** @type {any} */ s) => { const f = s.fit;
    return `<li data-shot="${esc(s.id)}"><span><b>${esc(s.id)}:</b> ${secs(f.delta_s)} → ${f.head ? "lines start at the cut, " : ""}${f.hold ? `holds 2.5 s: the last words of ${esc(f.hold)}` : `ends ${ANIM_PAD} s after its last line`}${f.very_short ? ` <span class="chip warn">very short shot</span>` : ""}
      ${f.motions.length ? `<span class="motions">${f.motions.map((/** @type {any} */ m) => `<span class="chip ${m.effect === "squeeze" ? "acc" : "warn"}">${esc(m.name)}: ${m.effect === "drop" ? "lost" : m.effect === "clip" ? "cut short" : `squeezed ×${m.ratio}`}</span>`).join(" ")}
        <span class="muted small">Accepting cuts the motion; pin a note to have Claude retime it.</span></span>` : ""}</span>
      ${can ? `<span class="row"><button class="btn small" data-acc="${esc(s.id)}">Accept</button><button class="btn small" data-skip="${esc(s.id)}">Skip</button></span>` : ""}</li>`; };
  const d = a.draft, b = a.building;
  const player = d ? `<video class="anim-draft" controls preload="metadata" src="${animUrl(d.url)}"></video>
      ${d.current ? "" : `<p class="notice warn small">This draft is older than the shot lengths or the film's code${b ? "" : ": build it again to see the change"}.</p>`}`
    : `<div class="anim-none muted">${b ? "Building the draft…" : "No draft yet."}</div>`;
  body.innerHTML = `<div class="anim">
    <div class="phead"><span class="row"><span class="chip ${over ? "warn" : "ok"}" id="anim-silence">Silence ${Math.round(100 * (a.silence || 0))}% · limit ${Math.round(100 * a.limit)}%</span>
      <span class="chip tabnum" id="anim-total">${T.toFixed(1)} s</span>
      ${b ? `<span class="chip acc" id="anim-building">${b.running ? "Rebuilding" : "Waiting to rebuild"} ${esc(b.shots.join(", ") === "all" ? "the whole film" : b.shots.join(", "))}…</span>` : ""}</span>
      ${can && !b ? `<button class="btn small" id="anim-rebuild">Build the draft again</button>` : ""}</div>
    <div class="tl" role="img" aria-label="Shots and voice lines on one timeline">${shots}${gaps}${lines}</div>
    ${motionStrip(a.motion, can)}
    <div class="anim-legend"><span><i class="k-sh"></i>Shot</span><span><i class="k-vo"></i>Voice line</span>${gaps ? `<span><i class="k-gap"></i>Longest silences</span>` : ""}</div>
    ${player}
    ${sugg.length || a.can_undo ? `<div class="anim-fit"><div class="row spread"><b>Fit shots to the voice</b>
        <span class="row">${can && sugg.length > 1 ? `<button class="btn small accent" id="anim-acc-all">Accept all</button>` : ""}
        ${can && a.can_undo ? `<button class="btn small" id="anim-undo">Undo</button>` : ""}</span></div>
      ${!sugg.length ? `<p class="muted small">Each shot now ends ${ANIM_PAD} s after its last line.</p>` : ""}
      <ul class="anim-sugg">${sugg.map(fitRow).join("")}</ul><p class="msg small" id="anim-msg" role="status"></p></div>` : ""}
    ${animNoteBox(a, can)}
    <div class="shot-grid">${a.shots.map((/** @type {any} */ s) => {
      const long = s.fit && s.fit.delta_s < -1;
      return `<figure class="shot${long ? " long" : ""}${s.id === DONE.animShot ? " on" : ""}" data-pick="${esc(s.id)}" tabindex="0">
        ${s.frame_url ? `<img src="${animUrl(s.frame_url)}" alt="${esc(s.id)}" loading="lazy">` : `<div class="shot-none muted">${esc(s.id)}</div>`}
        <figcaption><span class="row spread"><b>${esc(s.id)}</b><span class="tabnum muted">${(s.t1 - s.t0).toFixed(1)} s${s.notes_open ? ` · <span class="chip warn">${s.notes_open} note${s.notes_open === 1 ? "" : "s"}</span>` : ""}</span></span>
          <span class="muted">${s.lines.map((/** @type {any} */ l) => esc(l.text)).join(" ")}</span>
          ${long ? `<span class="warnt">${(-s.fit.delta_s).toFixed(1)} s with no voice</span>` : ""}</figcaption></figure>`; }).join("")}</div>
    <div class="how"><strong>How Animatic works</strong>A quick quarter-size cut with the real voice. Every shot is timed to its lines, so check framing and rhythm here before the slow final build.
      Accepting a fit changes only that shot's length; later shots and their lines move with it, and only the changed shots are built again.
      Click a shot to watch it, pause and click the picture to pin a note; "Send notes to Claude" fixes only the shots with notes.</div></div>`;
  const msg = () => /** @type {HTMLElement} */ (body.querySelector("#anim-msg"));
  /** @param {string} op @param {any} args */
  const go = async (op, args) => {
    body.querySelectorAll(".anim button").forEach((x) => { /** @type {HTMLButtonElement} */ (x).disabled = true; });
    try {
      const x = await animEdit(op, args);
      if (x.status !== "done") { const m = msg(); if (m) { m.className = "fail small"; m.textContent = editMsg(x); } }
    } catch (err) { alert(/** @type {Error} */ (err).message); }
    DONE.drawn = {}; doneRefresh(true);
  };
  body.querySelectorAll("[data-acc]").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = () => go("animatic-fit-accept", { shots: /** @type {HTMLElement} */ (el).dataset.acc }); });
  body.querySelectorAll("[data-skip]").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = () => go("animatic-fit-skip", { shot: /** @type {HTMLElement} */ (el).dataset.skip }); });
  const all = /** @type {HTMLElement | null} */ (body.querySelector("#anim-acc-all")); if (all) all.onclick = () => go("animatic-fit-accept", { shots: "all" });
  const undo = /** @type {HTMLElement | null} */ (body.querySelector("#anim-undo")); if (undo) undo.onclick = () => go("animatic-fit-undo", {});
  const reb = /** @type {HTMLElement | null} */ (body.querySelector("#anim-rebuild"));
  if (reb) reb.onclick = async () => {
    reb.setAttribute("disabled", "");
    try { await post(`/jobs/${encodeURIComponent(DONE.job.id)}/actions`, { point: "animatic", op: "animatic-draft", args: {}, base: a.timing_base }); await railRefresh(); }
    catch (err) { alert(/** @type {Error} */ (err).message); }
    DONE.drawn = {}; doneRefresh(true);
  };
  const redraw = () => { DONE.drawn = {}; doneRefresh(true); };
  body.querySelectorAll(".shot[data-pick]").forEach((el) => {
    const pick = () => { DONE.animShot = /** @type {HTMLElement} */ (el).dataset.pick; DONE.animPin = null; DONE.animAt = null; redraw(); };
    /** @type {HTMLElement} */ (el).onclick = pick;
    /** @type {HTMLElement} */ (el).onkeydown = (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pick(); } };
  });
  animNoteWire(body, a, redraw);
  const waive = /** @type {HTMLButtonElement | null} */ (body.querySelector("#motion-waive"));
  if (waive) waive.onclick = async () => {
    const reason = (prompt("Why is this film allowed to move less than the rule (> 4 · ≤ 2 % · ≥ 3 · ≤ 5 %)?") || "").trim();
    if (!reason) return;
    waive.disabled = true;
    try { const x = await sendEdit("animatic", "motion-waive", { reason }); if (x.status !== "done") alert(editMsg(x)); }
    catch (err) { alert(/** @type {Error} */ (err).message); }
    redraw();
  };
  const unwaive = /** @type {HTMLButtonElement | null} */ (body.querySelector("#motion-unwaive"));
  if (unwaive) unwaive.onclick = async () => {
    unwaive.disabled = true;
    try { const x = await sendEdit("animatic", "motion-unwaive", {}); if (x.status !== "done") alert(editMsg(x)); }
    catch (err) { alert(/** @type {Error} */ (err).message); }
    redraw();
  };
  const notesLot = a.notes && a.notes.lot;
  if (notesLot && !b) setTimeout(() => { if (DONE.tab === "animatic" && !DONE.animPin) { railRefresh().then(() => { DONE.drawn = {}; doneRefresh(); }); } }, 5000);
  if (b) setTimeout(() => { if (DONE.tab === "animatic") { railRefresh().then(() => { DONE.drawn = {}; doneRefresh(); }); } }, 4000);
}
/** specs/045 US4: the four motion numbers of the draft, the weak shots with their hints, the style's numbers to
 * compare, and the user's waiver. @param {any} m @param {boolean} can @returns {string} */
function motionStrip(m, can) {
  if (!m) return "";
  if (!m.measured) return `<p class="notice small" id="anim-motion">Motion not measured yet${m.gate ? ": the Animatic waits for it (Claude runs animatic motion after each draft)" : ""}.</p>`;
  const f = new Set(m.failed || []), th = m.thresholds;
  const chip = (/** @type {string} */ k, /** @type {string} */ t) => `<span class="chip ${f.has(k) ? "fail" : "ok"}">${t}</span>`;
  const n = Object.keys(m.shots || {}).length;
  const weak = Object.entries(m.shots || {}).filter(([, x]) => /** @type {any} */ (x).weak);
  const st = m.style ? `<span class="muted small">style's videos: mean ${m.style.mean.toFixed(2)} · still ${(m.style.still_pct * 100).toFixed(1)}% · shot median ${m.style.shot_median.toFixed(2)} · weak ${(m.style.weak_pct * 100).toFixed(1)}%</span>` : "";
  const ex = m.exempt;
  return `<div class="anim-motion" id="anim-motion">
    <div class="row">${chip("mean", `Motion ${m.mean.toFixed(2)} (> ${th.mean_gt})`)}${chip("still", `Still ${(m.still_pct * 100).toFixed(1)}% (≤ ${th.still_max * 100}%)`)}
      ${chip("shot_median", `Shot median ${m.shot_median.toFixed(2)} (≥ ${th.shot_median_min})`)}${chip("weak", `Weak ${m.weak}/${n} (≤ ${th.weak_max * 100}%)`)}
      ${m.stale ? `<span class="chip warn">measured on an older draft</span>` : ""}
      ${!m.gate ? `<span class="muted small">reference only for this film</span>` : ""}</div>
    ${st}
    ${weak.length ? `<ul class="small">${weak.map(([sid, x]) => `<li><b>${esc(sid)}</b> ${/** @type {any} */ (x).mean.toFixed(2)}${/** @type {any} */ (x).hint ? ` — ${esc(/** @type {any} */ (x).hint)}` : ""}</li>`).join("")}</ul>` : ""}
    ${ex ? `<p class="small">Waived by you: ${esc(ex.reason)} ${can ? `<button class="btn small" id="motion-unwaive">Undo</button>` : ""}</p>`
      : m.gate && !m.pass && can ? `<p class="small"><button class="btn small" id="motion-waive">Waive the motion rule…</button> <span class="muted">only you can; the reason is kept</span></p>` : ""}
  </div>`;
}
/** The approve bar of the Animatic: open notes and a missing draft block it; over the silence limit asks "Approve anyway". @param {HTMLElement} body */
function animaticBar(body) {
  const a = RAIL.data && RAIL.data.animatic;
  if (!a || !a.started) return;
  const blocked = (a.problems || []).length ? (a.problems || []).join("; ") : a.building ? "Wait for the draft to finish building." : "";
  approveBar(body, "animatic", blocked);
  const bar = body.querySelector(".approve-bar");
  if (bar && a.silence != null && a.silence > a.limit && !blocked) {
    const lab = document.createElement("label");
    lab.className = "check small"; lab.id = "anyway-box";
    lab.innerHTML = `<input type="checkbox" id="approve-anyway"> <span>Approve anyway: silence is ${Math.round(100 * a.silence)}%, over the ${Math.round(100 * a.limit)}% limit</span>`;
    const btn = /** @type {HTMLButtonElement} */ (bar.querySelector("#approve"));
    btn.disabled = true;
    /** @type {HTMLInputElement} */ (lab.querySelector("input")).onchange = (e) => { btn.disabled = !/** @type {HTMLInputElement} */ (e.target).checked; };
    bar.append(lab);
  }
  const nNotes = a.shots.reduce((/** @type {number} */ k, /** @type {any} */ s) => k + (s.notes_open || 0), 0);
  const label = nNotes ? `Send ${nNotes} note${nNotes === 1 ? "" : "s"} to Claude` : "Send notes to Claude";
  const lot = a.notes && a.notes.lot, failed = !lot && a.notes && a.notes.failed_lot;
  const r = pendingFor("animatic");
  const ask = bar && /** @type {HTMLElement | null} */ (bar.querySelector("#ask-changes"));
  /** Send the open notes: the waiting review goes back (revise), or, with no film job waiting, a fix job (app only). */
  const send = async (/** @type {HTMLButtonElement} */ btn, /** @type {HTMLElement | null} */ msg) => {
    btn.disabled = true;
    try {
      if (r) await post(`/reviews/${encodeURIComponent(r.id)}/decision`, { value: "revise", note: "" });
      else await post(`/films/${encodeURIComponent(RAIL.data.film)}/animatic/fix`, {});
      route();
    } catch (err) { if (msg) { msg.className = "fail small"; msg.textContent = /** @type {Error} */ (err).message; } btn.disabled = false; }
  };
  if (r && ask) {                                   // "Request changes…" becomes "Send N notes to Claude"
    const b = document.createElement("button");
    b.className = "btn"; b.id = "anim-send"; b.disabled = !nNotes; b.textContent = label;
    b.onclick = () => send(b, bar.querySelector("#approve-msg"));
    ask.replaceWith(b);
  } else if (!r && !lot && nNotes && MODE === "online") {
    const p = document.createElement("div"); p.className = "row anim-sendrow";
    p.innerHTML = `<button class="btn" id="anim-send">${label}</button><span class="small fail" id="anim-send-msg" role="status"></span>`;
    const b = /** @type {HTMLButtonElement} */ (p.querySelector("button"));
    b.onclick = () => send(b, p.querySelector("#anim-send-msg"));
    body.append(p);
  }
  const anim = body.querySelector(".anim");
  if (lot && anim) {
    const p = document.createElement("p"); p.className = "notice small"; p.id = "anim-lot";
    p.textContent = `Claude is fixing the shots with notes (${lot.notes.length} note${lot.notes.length === 1 ? "" : "s"}). The draft and the answers show here when it is done; notes you add now wait for the next round.`;
    anim.prepend(p);
  }
  if (failed && anim) {
    const p = document.createElement("p"); p.className = "notice warn small"; p.id = "anim-failed";
    p.textContent = `The last fix did not finish (${failed.error}). Your notes are still open. `;
    if (nNotes && (r || MODE === "online")) {
      const b = document.createElement("button"); b.className = "btn small"; b.textContent = "Send again";
      b.onclick = () => send(b, p);
      p.append(b);
    }
    anim.prepend(p);
  }
}

// ---------- the Camera page of an After Effects film (specs/039 US3) ----------
const SIZE_EN = { ecu: "extreme close-up", cu: "close-up", med: "medium", wide: "wide", huge: "very wide" };
/** A reference frame of the camera library. @param {string} rel */
const camRef = (rel) => `${API}/jobs/${encodeURIComponent(DONE.job.id)}/camera-ref/${rel.split("/").map(encodeURIComponent).join("/")}`;
/** Open notes of one shot. @param {any} cb @param {string} id */
const camNotes = (cb, id) => ((cb.notes && cb.notes.shots && cb.notes.shots[id] && cb.notes.shots[id].notes) || []);
/** The end of the move as a CSS transform of the still (the still is the start window). @param {any} o */
function camEnd(o) {
  const k = 1 + (Number(o.zoom_pct) || 0) / 100, d = o.drift_px || [0, 0];
  const fx = (Number(d[0]) || 0) / 1920 / k, fy = (Number(d[1]) || 0) / 1080 / k;
  return `scale(${k.toFixed(4)}) translate(${(-100 * fx).toFixed(3)}%, ${(-100 * fy).toFixed(3)}%)`;
}
/** AE speed-0 ease (influences in %) as a CSS curve. @param {any} o */
const camCurve = (o) => o.ease_ae ? `cubic-bezier(${(o.ease_ae[0] / 100).toFixed(2)}, 0, ${(1 - o.ease_ae[1] / 100).toFixed(2)}, 1)` : "linear";
/** One option column. @param {any} cb @param {any} s @param {any} o @param {boolean} can */
function camOption(cb, s, o, can) {
  const open = camNotes(cb, s.id).filter((/** @type {any} */ n) => !n.done && n.option === o.n);
  const pin = DONE.camPin && DONE.camPin.shot === s.id && DONE.camPin.n === o.n ? DONE.camPin : null;
  const zoom = Number(o.zoom_pct) || 0, d = o.drift_px || [0, 0];
  const facts = [SIZE_EN[o.size] || o.size, o.move, o.move === "static" ? "" : `zoom ${zoom > 0 ? "+" : ""}${zoom.toFixed(1)}%`,
    Math.hypot(d[0], d[1]) >= 1 ? `drift ${Math.round(d[0])}, ${Math.round(d[1])} px` : "",
    o.ease ? `ease ${o.ease.map((/** @type {number} */ x) => x.toFixed(2)).join(" / ")}` : "", o.transition, o.engine === "blender" ? "Blender set" : "After Effects"].filter(Boolean);
  return `<div class="cam-opt${o.n === s.chosen ? " on" : ""}" data-n="${o.n}">
    <div class="row spread"><b>Option ${o.n}${o.n === s.recommended ? ` <span class="star" title="Recommended">★</span>` : ""}</b>
      ${o.n === s.chosen ? `<span class="chip ok">In use</span>` : can ? `<button class="btn small" data-use="${o.n}">Use this</button>` : ""}</div>
    <div class="cam-still" data-pinn="${o.n}">${o.still ? `<img src="${fileUrl(o.still)}" alt="${esc(s.id)} option ${o.n}" style="transform-origin:50% 50%">` : `<div class="anim-none muted">No still yet</div>`}
      ${open.map((/** @type {any} */ n, /** @type {number} */ i) => n.x != null ? `<i class="pin" style="left:${n.x}%;top:${n.y}%">${i + 1}</i>` : "").join("")}
      ${pin ? `<i class="pin new" style="left:${pin.x}%;top:${pin.y}%">${open.length + 1}</i>` : ""}</div>
    <div class="row"><button class="btn small" data-prev="${o.n}" ${o.still ? "" : "disabled"}>▶ Preview</button><span class="muted small tabnum">${Number(o.dur || s.dur || 0).toFixed(1)} s</span></div>
    ${pin ? `<div class="pinform"><textarea id="cam-pin-note" rows="2" maxlength="2000" placeholder="What should change in this camera?">${esc(pin.text || "")}</textarea>
      <div class="row"><button class="btn small accent" id="cam-pin-save">Save note</button><button class="btn small" id="cam-pin-cancel">Cancel</button></div>
      <p class="small fail" id="cam-pin-msg" role="status"></p></div>` : ""}
    ${(o.ref_frames || []).length ? `<div class="cam-ref" title="The reference shot: first and last frame">${o.ref_frames.slice(0, 2).map((/** @type {string} */ r) => `<img src="${camRef(r)}" alt="reference ${esc(o.ref || "")}" loading="lazy">`).join("")}</div>` : ""}
    <p class="small">${facts.map((x) => `<span class="chip">${esc(x)}</span>`).join(" ")}</p>
    ${o.reason ? `<p class="muted small">${esc(o.reason)}</p>` : ""}
    ${(o.notes || []).map((/** @type {string} */ x) => `<p class="small warnt">⚠ ${esc(x)}</p>`).join("")}</div>`;
}
/** A file of the angle storyboard (specs/043 US4). @param {string} rel */
const angFile = (rel) => `${API}/jobs/${encodeURIComponent(DONE.job.id)}/angles-file/${rel.split("/").map(encodeURIComponent).join("/")}`;
/** The storyboard of the shot angles: one row per scene, the top-view map then the shots in order, red at a bad cut.
 * @returns {Promise<string>} */
async function angleBoard() {
  let v;
  try {
    const r = await fetch(`${API}/jobs/${encodeURIComponent(DONE.job.id)}/angles`, { cache: "no-store" });
    v = await r.json();
    if (!r.ok) return `<p class="small fail">${esc((v && v.message) || "No storyboard")}</p>`;
  } catch (err) { return `<p class="small fail">${esc(/** @type {Error} */ (err).message)}</p>`; }
  if (v.map_missing) return `<p class="muted small" id="ang-none">No storyboard: this film has no blocking map (blocking.json).</p>`;
  const t = Date.now();
  return `<div class="ang-board" id="ang-board">${v.scenes.map((/** @type {any} */ sc) => `<div class="ang-scene" data-scene="${esc(sc.id)}">
    <p><b>Scene ${esc(sc.id)} · ${esc(sc.set)}</b> <a class="small" href="${angFile(sc.board)}?t=${t}" target="_blank" rel="noopener">Open board</a></p>
    <div class="row" style="align-items:flex-start;gap:8px;overflow-x:auto">
      <img src="${angFile(sc.map)}?t=${t}" alt="Top view of scene ${esc(sc.id)}" style="width:260px;flex:none">
      ${sc.shots.map((/** @type {any} */ x) => `<figure class="ang-shot${x.bad_cut ? " bad" : ""}" data-shot="${esc(x.shot)}" style="flex:none;width:200px;margin:0;${x.bad_cut ? "border-left:4px solid var(--fail,#d62728);padding-left:4px" : ""}">
        ${x.still ? `<img src="${angFile(x.still)}?t=${t}" alt="${esc(x.shot)}" loading="lazy" style="width:100%">` : `<div class="shot-none muted">${esc(x.shot)}</div>`}
        <figcaption class="small"><b>${esc(x.shot)}</b> ${esc([SIZE_EN[x.size] || x.size, x.height, x.framing, x.side ? `side ${x.side}` : ""].filter(Boolean).join(" · "))}
          ${(x.issues || []).filter((/** @type {any} */ i) => !i.excepted).map((/** @type {any} */ i) => `<br><span class="fail">⚠ ${esc(i.rule)} at ${esc(i.cut)}</span>`).join("")}</figcaption></figure>`).join("")}
    </div></div>`).join("")}
    ${(v.warnings || []).length ? `<p class="muted small">Grammar: ${esc(v.warnings.map((/** @type {any} */ w) => w.rule).join(", "))}</p>` : ""}</div>`;
}
/** @param {HTMLElement} body @param {any} _s */
async function doneCamera(body, _s) {
  if (!RAIL.data || RAIL.data.camera === undefined) await railRefresh();
  const cb = RAIL.data && RAIL.data.camera;
  if (!cb) { body.innerHTML = `<p class="muted">No camera page for this film.</p>`; return; }
  if (cb.state === "skipped" || cb.state === "off" && cb.skip_reason) { body.innerHTML = `<p class="muted">Camera: skipped (${esc(cb.skip_reason || "off")}).</p>`; return; }
  if (!cb.shots.length) { body.innerHTML = `<p class="muted">${esc(cb.error || "No camera options yet.")}</p>`; return; }
  const can = canEdit("camera");
  const s = cb.shots.find((/** @type {any} */ x) => x.id === DONE.camShot);
  const lot = new Set(((cb.notes && cb.notes.lot) || {}).notes || []);
  const notes = s ? camNotes(cb, s.id) : [];
  const li = (/** @type {any} */ n, /** @type {number} */ i) => `<li><span><b>${n.done ? "✓" : i + 1}.</b> ${esc(n.text)} <span class="muted small">option ${n.option}${lot.has(n.id) ? " · sent to Claude" : ""}</span>
      ${n.reply ? `<br><span class="small reply">↳ ${esc(n.reply)}</span>` : ""}</span>
      ${can && !n.done && !lot.has(n.id) ? `<button class="btn small" data-ndel="${esc(n.id)}" aria-label="Delete note ${i + 1}">Delete</button>` : ""}</li>`;
  body.innerHTML = `<div class="anim cam">
    <div class="phead"><span class="row"><span class="chip tabnum">${cb.shots.length} shots</span>
      ${cb.missing.length ? `<span class="chip warn" id="cam-missing">No still: ${esc(cb.missing.join(", "))}</span>` : ""}
      ${cb.source ? `<span class="chip">${esc(cb.source.replace("style:", "style ").replace("set:", "set "))}</span>` : ""}</span>
      <button class="btn small" id="cam-board" aria-pressed="${DONE.camBoard ? "true" : "false"}">${DONE.camBoard ? "Hide storyboard" : "Storyboard"}</button></div>
    ${DONE.camBoard ? `<div id="cam-board-box"><p class="muted small">Drawing the storyboard…</p></div>` : ""}
    ${s ? `<div class="anim-note cam-box" id="cam-box" data-shot="${esc(s.id)}">
      <div class="row spread"><b>${esc(s.id)} · ${Number(s.dur || 0).toFixed(1)} s</b><button class="btn small" id="cam-close">Close</button></div>
      <div class="cam-opts">${s.options.map((/** @type {any} */ o) => camOption(cb, s, o, can)).join("")}</div>
      <p class="muted small">${can ? "Click a still to pin a note on that option." : "Notes can be added while the camera waits for your review."}</p>
      ${notes.length ? `<ol class="anim-notes">${notes.filter((/** @type {any} */ n) => !n.done).map(li).join("")}${notes.filter((/** @type {any} */ n) => n.done).map(li).join("")}</ol>` : ""}</div>`
      : `<p class="muted small" id="cam-hint">Click a shot to see its camera options.</p>`}
    <div class="shot-grid">${cb.shots.map((/** @type {any} */ x) => {
      const o = x.options.find((/** @type {any} */ y) => y.n === x.chosen) || x.options[0] || {};
      return `<figure class="shot${x.id === DONE.camShot ? " on" : ""}" data-cam="${esc(x.id)}" tabindex="0">
        ${o.still ? `<img src="${fileUrl(o.still)}" alt="${esc(x.id)}" loading="lazy">` : `<div class="shot-none muted">${esc(x.id)}</div>`}
        <figcaption><span class="row spread"><b>${esc(x.id)}${x.chosen === x.recommended ? ` <span class="star" title="Recommended option">★</span>` : ""}</b>
          <span class="tabnum muted">${Number(x.dur || 0).toFixed(1)} s${x.open_notes ? ` <span class="dot-note" title="${x.open_notes} open note${x.open_notes === 1 ? "" : "s"}"></span>` : ""}</span></span>
          <span class="muted">${esc([SIZE_EN[o.size] || o.size, o.move, o.move === "static" ? "" : `${(Number(o.zoom_pct) || 0).toFixed(1)}%`].filter(Boolean).join(" · "))}</span></figcaption></figure>`; }).join("")}</div>
    <div class="how"><strong>How Camera works</strong>Each shot gets two or three camera options learned from the reference videos: the size, a slow 2D zoom with its ease, a small drift.
      The still shows where the shot starts; the yellow box shows where the move ends, and ▶ plays the move at its real speed.
      Pick one with "Use this" (★ is used where you pick nothing), or pin a note on a still; "Send notes to Claude" makes new options only for the shots with notes.</div></div>`;
  const redraw = () => { DONE.drawn = {}; doneRefresh(true); };
  body.querySelectorAll(".shot[data-cam]").forEach((el) => {
    const pick = () => { DONE.camShot = /** @type {HTMLElement} */ (el).dataset.cam; DONE.camPin = null; redraw(); };
    /** @type {HTMLElement} */ (el).onclick = pick;
    /** @type {HTMLElement} */ (el).onkeydown = (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pick(); } };
  });
  /** @type {HTMLElement} */ (body.querySelector("#cam-board")).onclick = () => { DONE.camBoard = !DONE.camBoard; redraw(); };
  const bb = /** @type {HTMLElement | null} */ (body.querySelector("#cam-board-box"));
  if (bb) angleBoard().then((h) => { bb.innerHTML = h; });
  const box = /** @type {HTMLElement | null} */ (body.querySelector("#cam-box"));
  if (!box || !s) return;
  /** @type {HTMLElement} */ (box.querySelector("#cam-close")).onclick = () => { DONE.camShot = null; DONE.camPin = null; redraw(); };
  box.querySelectorAll("[data-use]").forEach((el) => { /** @type {HTMLButtonElement} */ (el).onclick = async () => {
    /** @type {HTMLButtonElement} */ (el).disabled = true;
    try { const x = await sendEdit("camera", "camera-choose", { shot: s.id, n: Number(/** @type {HTMLElement} */ (el).dataset.use) }); if (x.status !== "done") alert(editMsg(x)); }
    catch (err) { alert(/** @type {Error} */ (err).message); }
    redraw();
  }; });
  box.querySelectorAll("[data-prev]").forEach((el) => { /** @type {HTMLButtonElement} */ (el).onclick = () => {
    const n = Number(/** @type {HTMLElement} */ (el).dataset.prev), o = s.options.find((/** @type {any} */ y) => y.n === n);
    const img = /** @type {HTMLImageElement | null} */ (box.querySelector(`.cam-opt[data-n="${n}"] .cam-still img`));
    if (!img || !o) return;
    img.style.transition = "none"; img.style.transform = "none";
    void img.offsetWidth;                              // start again from the first frame
    img.style.transition = `transform ${Math.max(0.3, Number(o.dur || s.dur || 1)).toFixed(2)}s ${camCurve(o)}`;
    img.style.transform = camEnd(o);
    img.dataset.playing = "1";
    img.addEventListener("transitionend", () => { delete img.dataset.playing; setTimeout(() => { img.style.transition = "none"; img.style.transform = "none"; }, 600); }, { once: true });
  }; });
  box.querySelectorAll(".cam-still").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = (e) => {
    if (!canEdit("camera")) return;
    const r = /** @type {HTMLElement} */ (el).getBoundingClientRect();
    const x = Math.min(100, Math.max(0, ((e.clientX - r.left) / r.width) * 100)), y = Math.min(100, Math.max(0, ((e.clientY - r.top) / r.height) * 100));
    const old = /** @type {HTMLTextAreaElement | null} */ (box.querySelector("#cam-pin-note"));
    DONE.camPin = { shot: s.id, n: Number(/** @type {HTMLElement} */ (el).dataset.pinn), x: Math.round(x * 10) / 10, y: Math.round(y * 10) / 10, text: old ? old.value : "" };
    redraw();
    /** @type {HTMLElement | null} */ (body.querySelector("#cam-pin-note"))?.focus();
  }; });
  const cancel = /** @type {HTMLElement | null} */ (box.querySelector("#cam-pin-cancel"));
  if (cancel) cancel.onclick = () => { DONE.camPin = null; redraw(); };
  const save = /** @type {HTMLButtonElement | null} */ (box.querySelector("#cam-pin-save"));
  if (save) save.onclick = async () => {
    const text = /** @type {HTMLTextAreaElement} */ (box.querySelector("#cam-pin-note")).value.trim(), m = /** @type {HTMLElement} */ (box.querySelector("#cam-pin-msg"));
    if (!text) { m.textContent = "Write what should change."; return; }
    const p = DONE.camPin; save.disabled = true;
    try {
      const x = await sendEdit("camera", "camera-note-add", { shot: s.id, option: p.n, x: p.x, y: p.y, text }, cb.notes_base || undefined);
      if (x.status !== "done") { m.textContent = editMsg(x); save.disabled = false; return; }
      DONE.camPin = null; redraw();
    } catch (err) { m.textContent = /** @type {Error} */ (err).message; save.disabled = false; }
  };
  box.querySelectorAll("[data-ndel]").forEach((el) => { /** @type {HTMLButtonElement} */ (el).onclick = async () => {
    /** @type {HTMLButtonElement} */ (el).disabled = true;
    try { const x = await sendEdit("camera", "camera-note-remove", { note: /** @type {HTMLElement} */ (el).dataset.ndel }, cb.notes_base || undefined); if (x.status !== "done") alert(editMsg(x)); }
    catch (err) { alert(/** @type {Error} */ (err).message); }
    redraw();
  }; });
  if (cb.notes && cb.notes.lot) setTimeout(() => { if (DONE.tab === "camera" && !DONE.camPin) { railRefresh().then(redraw); } }, 5000);
}
/** The Board opens the next part still to approve after an approval. */
const NEXT_PART = "\u0000next";
/** specs/045: the Board, one key frame per shot with its 11-item check and pinned notes. @param {HTMLElement} body @param {any} _s */
async function doneBoard(body, _s) {
  if (!RAIL.data || RAIL.data.board === undefined) await railRefresh();
  const bb = RAIL.data && RAIL.data.board;
  if (!bb) { body.innerHTML = `<p class="muted">No Board for this film.</p>`; return; }
  if (!bb.shots.length) { body.innerHTML = `<p class="muted">${esc(bb.error || "No Board stills yet.")}</p>`; return; }
  const can = canEdit("board");
  const rm = bb.engine === "remotion";
  const inParts = rm && (bb.parts || []).length > 0;                 // specs/075: a film in parts groups by part
  const gk = inParts ? "part" : "chapter";
  const groups = !rm ? [] : inParts ? bb.parts : (bb.chapters || []);
  if (DONE.boardGroup === NEXT_PART) {                 // after a part's approval: the next part still to approve
    const nx = groups.find((/** @type {any} */ g) => g.state && !["approved", "not_reached"].includes(g.state));
    DONE.boardGroup = nx ? nx.id : null; DONE.boardShot = null;
  }
  if (DONE.boardGroup && !groups.some((/** @type {any} */ g) => g.id === DONE.boardGroup)) DONE.boardGroup = null;
  const list = DONE.boardGroup ? bb.shots.filter((/** @type {any} */ x) => x[gk] === DONE.boardGroup) : bb.shots;
  const s = list.find((/** @type {any} */ x) => x.id === DONE.boardShot) || (rm ? list[0] : bb.shots.find((/** @type {any} */ x) => x.id === DONE.boardShot));
  const tally = (/** @type {any[]} */ xs) => { const bad = xs.filter((x) => x.block).length, warn = xs.filter((x) => !x.block && x.remind).length;
    return `${xs.length}${bad ? ` · <span class="fail">✗ ${bad}</span>` : ""}${warn ? ` · <span class="warnt">! ${warn}</span>` : ""}`; };
  const groupBar = groups.length > 1 ? `<div class="board-groups row" role="tablist" aria-label="Playlists">
      <button class="chipbtn${!DONE.boardGroup ? " on" : ""}" data-group="" role="tab" aria-selected="${!DONE.boardGroup}">All <span class="muted">${tally(bb.shots)}</span></button>
      ${groups.map((/** @type {any} */ g) => `<button class="chipbtn${DONE.boardGroup === g.id ? " on" : ""}${g.state ? ` st-${esc(g.state)}` : ""}" data-group="${esc(g.id)}" role="tab" aria-selected="${DONE.boardGroup === g.id}"${g.state ? ` title="${esc(PART_STATE[g.state] || g.state)}"` : ""}>${g.state ? `<span class="pmark">${PART_MARK[g.state] || ""}</span> ` : ""}${esc(inParts ? (g.title ? `${g.id} · ${g.title}` : g.id) : (g.title || g.id))} <span class="muted">${tally(bb.shots.filter((/** @type {any} */ x) => x[gk] === g.id))}</span></button>`).join("")}</div>` : "";
  const part = inParts && s ? bb.parts.find((/** @type {any} */ p) => p.id === s.part) : null;
  const partBar = part ? `<div class="part-bar row spread"><span>Part <b>${esc(part.id)}</b>${part.title ? ` · ${esc(part.title)}` : ""} · ${part.shots.length} shots · <span class="pmark">${PART_MARK[part.state] || ""}</span> ${esc(PART_STATE[part.state] || part.state)}${part.approved_at ? ` <span class="muted small">${esc(String(part.approved_at).slice(0, 16).replace("T", " "))}</span>` : ""}</span>
      ${part.state === "approved" ? "" : `<button class="btn small accent" id="part-approve" data-part="${esc(part.id)}" data-base="${esc(part.fingerprint || "")}"${can && !part.problems ? "" : " disabled"} title="${part.problems ? `${part.problems} problem(s) in this part: blocking items, unchecked shots or open notes` : can ? "" : "Parts can be approved while the Board waits for your review"}">Approve ${esc(part.id)}</button>`}</div>${part.actions_waiting && Object.keys(part.actions_waiting).length ? `<p class="small warn">Action not approved yet in ${Object.keys(part.actions_waiting).length} shot(s): ${esc(Object.keys(part.actions_waiting).slice(0, 20).join(", "))} (${esc([...new Set(Object.values(part.actions_waiting).flat())].join(", "))}). They change if the action changes.</p>` : ""}` : "";
  const notes = s ? camNotes(bb, s.id) : [];
  const lot = new Set(((bb.notes && bb.notes.lot) || {}).notes || []);
  const pin = DONE.boardPin && s && DONE.boardPin.shot === s.id ? DONE.boardPin : null;
  const badge = (/** @type {any} */ x) => x.state === "missing" ? `<span class="chip warn">no still</span>` : x.state === "stale" ? `<span class="chip warn">old</span>`
    : `${x.block ? `<span class="chip fail" title="Blocking items that fail">✗ ${x.block}</span>` : ""}${x.remind ? `<span class="chip warn" title="Reminders">! ${x.remind}</span>` : ""}${x.pending.length ? `<span class="chip" title="Items not looked at yet">… ${x.pending.length}</span>` : ""}${!x.block && !x.remind && !x.pending.length ? `<span class="chip ok">✓</span>` : ""}`;
  const items = (/** @type {any} */ x) => Object.entries(bb.items).map(([k, it]) => {
    const r = x.items[k];
    const mark = !r ? "…" : r.ok ? "✓" : "✗";
    return `<li class="${!r ? "muted" : r.ok ? "" : it.level === "block" ? "fail" : "warnt"}"><b>${mark}</b> ${esc(it.what)} <span class="muted small">${esc(it.level)}${r && r.by === "machine" ? " · measured" : ""}</span>${r && !r.ok && r.note ? `<br><span class="small">${esc(r.note)}</span>` : ""}</li>`; }).join("");
  const li = (/** @type {any} */ n, /** @type {number} */ i) => `<li><span><b>${n.done ? "✓" : i + 1}.</b> ${esc(n.text)}${lot.has(n.id) ? ` <span class="muted small">sent to Claude</span>` : ""}
      ${(n.images || []).length ? `<span class="sh-note-imgs">${n.images.map((/** @type {string} */ f) => `<a href="${fileUrl(`board/note-images/${f}`)}" target="_blank" rel="noopener"><img class="board-note-img" src="${fileUrl(`board/note-images/${f}`)}" alt="Picture of the note"></a>`).join("")}</span>` : ""}
      ${n.reply ? `<br><span class="small reply">↳ ${esc(n.reply)}</span>` : ""}</span>
      ${can && !n.done && !lot.has(n.id) ? `<button class="btn small" data-bdel="${esc(n.id)}" aria-label="Delete note ${i + 1}">Delete</button>` : ""}</li>`;
  body.innerHTML = `<div class="anim cam board">
    <div class="phead"><span class="row"><span class="chip tabnum">${bb.shots.length} shots</span>
      <span class="chip">${esc((bb.board && bb.board.state) || "")}</span>
      ${bb.board && bb.board.fg_blur && !bb.board.fg_blur.ok ? `<span class="chip warn">blurred foreground in ${Math.round(bb.board.fg_blur.share * 100)}% of Blender shots</span>` : ""}</span></div>
    ${groupBar}
    ${partBar}
    ${s ? `<div class="anim-note cam-box" id="board-box" data-shot="${esc(s.id)}">
      <div class="row spread"><b>${esc(s.id)}</b>${rm ? `<span class="muted small">${list.indexOf(s) + 1} / ${list.length} · ← → to move${s.line ? ` · ${esc(s.line)}` : ""}</span>` : `<button class="btn small" id="board-close">Close</button>`}</div>
      ${rm && s.still ? `<div class="flip-view"><div class="flip-stage"><canvas id="flip-canvas" aria-label="Frame of ${esc(s.id)}"></canvas><div class="flip-pins"></div>
        <button class="nav-arrow prev" data-step="-1" aria-label="Previous shot"${list.indexOf(s) === 0 ? " disabled" : ""}>‹</button><button class="nav-arrow next" data-step="1" aria-label="Next shot"${list.indexOf(s) === list.length - 1 ? " disabled" : ""}>›</button></div>
        <div class="row flip-ctl"><button class="btn small" id="flip-play" aria-label="Play the flipbook">▶ Play</button><span id="flip-btns" class="row"></span>
        <span class="muted small" id="flip-lab"></span></div></div>` : ""}
      ${rm && s.still ? "" : `<div class="cam-still board-still" style="position:relative">${s.still ? `<img src="${fileUrl(s.still)}" alt="Board ${esc(s.id)}">` : `<div class="shot-none muted">${esc(s.missing || "no still")}</div>`}${rm ? `<button class="nav-arrow prev" data-step="-1" aria-label="Previous shot"${list.indexOf(s) === 0 ? " disabled" : ""}>‹</button><button class="nav-arrow next" data-step="1" aria-label="Next shot"${list.indexOf(s) === list.length - 1 ? " disabled" : ""}>›</button>` : ""}</div>`}
      ${s.clip ? `<div class="board-clip"><video controls preload="metadata" playsinline src="${fileUrl(s.clip)}" aria-label="Clip of ${esc(s.id)}"></video><span class="muted small">Watch the motion of ${esc(s.id)} (sound included). Pin notes on the frames above.</span></div>` : ""}
      ${pin ? `<div class="pin-form"><textarea id="board-pin-note" rows="2" maxlength="2000" aria-label="Note" placeholder="What should change? Type it, or paste a screenshot with Ctrl+V.">${esc(pin.text || "")}</textarea>
        ${(pin.images || []).length ? `<div class="sh-pending">${pin.images.map((/** @type {string} */ f, /** @type {number} */ i) => `<span class="board-pic"><img src="${fileUrl(`board/note-images/${f}`)}" alt="Picture ${i + 1}"><button class="btn small" data-bpic="${i}" aria-label="Remove picture ${i + 1}">✕</button></span>`).join("")}</div>` : ""}
        <div class="row"><button class="btn small accent" id="board-pin-save">Save note</button><button class="btn small" id="board-pin-cancel">Cancel</button>
          <label class="button btn small">Add picture<input type="file" id="board-pin-file" accept="image/png,image/jpeg,image/webp" multiple hidden></label></div>
        <p class="small fail" id="board-pin-msg" role="status"></p></div>` : ""}
      ${rm ? `<div class="strip-wrap"><button class="strip-arrow" data-scroll="-1" aria-label="Scroll shots left">‹</button>${flipList({ shots: list }, badge, s.id, !!DONE.boardGroup, gk)}<button class="strip-arrow" data-scroll="1" aria-label="Scroll shots right">›</button></div>` : ""}
      <p class="muted small">${can ? (rm && s.still ? "Click the big frame to pin a note on that frame." : "Click the still to pin a note.") : "Notes can be added while the Board waits for your review."}</p>
      ${notes.length ? `<ol class="anim-notes">${notes.filter((/** @type {any} */ n) => !n.done).map(li).join("")}${notes.filter((/** @type {any} */ n) => n.done).map(li).join("")}</ol>` : ""}
      ${rm ? `<div class="board-copy row"><span class="small muted">Fix with Claude: copy, then paste (Ctrl+V) into the chat</span>
        <button class="btn small" id="board-copy-notes" title="The open notes with their shot, pin and picture path, to paste into Claude Code">Copy notes</button>
        <button class="btn small" id="board-copy-pic" title="This picture with its pins, to paste into the chat"${s.still ? "" : " disabled"}>Copy picture</button>
        <span class="small" id="board-copy-msg" role="status"></span></div>` : ""}
      <ul class="board-items small">${items(s)}</ul>
</div>`
      : `<p class="muted small" id="board-hint">Click a shot to see its check.</p>`}
    ${rm ? "" : `<div class="shot-grid">${bb.shots.map((/** @type {any} */ x) => `<figure class="shot${x.id === DONE.boardShot ? " on" : ""}" data-board="${esc(x.id)}" tabindex="0">
        ${x.still ? `<img src="${fileUrl(x.still)}" alt="${esc(x.id)}" loading="lazy">` : `<div class="shot-none muted">${esc(x.id)}</div>`}
        <figcaption><span class="row spread"><b>${esc(x.id)}</b><span>${badge(x)}${x.open_notes ? ` <span class="dot-note" title="${x.open_notes} open note${x.open_notes === 1 ? "" : "s"}"></span>` : ""}</span></span></figcaption></figure>`).join("")}</div>`}
    ${bb.engine === "remotion" ? `<div class="how"><strong>How Board works</strong>Before any video, every shot gets a flipbook: five frames from its start to its end, drawn with the real code.
      Claude looks at each one like a viewer and checks 15 items: the 11 What If points plus four physical ones (people touch what holds them, objects move only when a hand moves them, work is done the real way, furniture is where it belongs).
      Pin a note on a flipbook and "Send notes to Claude" (only those shots are redrawn, no video), or approve: render and fix wait for the Board.</div></div>`
      : `<div class="how"><strong>How Board works</strong>Before any motion, every shot gets one key frame drawn with the real set, characters and camera.
      Claude looks at each one like a viewer and checks 11 items: six block (perspective, floating things or missing contact shadows, hidden hands or face, continuity, two neighbouring shots alike, our character) and five remind.
      Pin a note on a still and "Send notes to Claude", or approve: the voice and the Animatic wait for the Board.</div></div>`}`;
  flipView(body, s, camNotes(bb, s ? s.id : "").filter((/** @type {any} */ n) => !n.done), pin);
  const redraw = () => { DONE.drawn = {}; doneRefresh(true); };
  const cpN = /** @type {HTMLButtonElement | null} */ (body.querySelector("#board-copy-notes"));
  const cpP = /** @type {HTMLButtonElement | null} */ (body.querySelector("#board-copy-pic"));
  const cpMsg = (/** @type {string} */ t) => { const m = body.querySelector("#board-copy-msg"); if (m) { m.textContent = t; setTimeout(() => { m.textContent = ""; }, 2500); } };
  if (cpN) cpN.onclick = async () => {
    const film = (DONE.job.links && DONE.job.links.film) || DONE.job.name;
    const open = bb.shots.flatMap((/** @type {any} */ x) => camNotes(bb, x.id).filter((/** @type {any} */ n) => !n.done).map((/** @type {any} */ n) => ({ x, n })));
    if (!open.length) { cpMsg("No open notes."); return; }
    const text = [`Sửa theo ghi chú Board ${film}`, ""].concat(open.map(({ x, n }, i) =>
      `${i + 1}. ${x.id}${x.part ? ` (part ${x.part})` : ""}, ghim ở ${Math.round(n.x)}%,${Math.round(n.y)}% — ảnh films/${film}/${x.still || `board/${x.id}.jpg`}\n   ${String(n.text).replace(/\n/g, "\n   ")}${(n.images || []).map((/** @type {string} */ f) => `\n   ảnh kèm: films/${film}/board/note-images/${f}`).join("")}`)).join("\n");
    try { await navigator.clipboard.writeText(text); cpMsg(`Copied ${open.length} note${open.length === 1 ? "" : "s"}.`); }
    catch { prompt("Copy this:", text); }
  };
  if (cpP && s && s.still) cpP.onclick = async () => {
    try {
      const img = new Image();
      img.src = fileUrl(s.still);
      await img.decode();
      const c = document.createElement("canvas");
      c.width = img.naturalWidth; c.height = img.naturalHeight;
      const g = /** @type {CanvasRenderingContext2D} */ (c.getContext("2d"));
      g.drawImage(img, 0, 0);
      const r = Math.max(14, Math.round(c.width / 90));
      camNotes(bb, s.id).filter((/** @type {any} */ n) => !n.done).forEach((/** @type {any} */ n, i) => {
        const px = n.x / 100 * c.width, py = n.y / 100 * c.height;
        g.beginPath(); g.arc(px, py, r, 0, 2 * Math.PI); g.fillStyle = "#7C3AED"; g.fill();
        g.lineWidth = Math.max(3, r / 5); g.strokeStyle = "#fff"; g.stroke();
        g.fillStyle = "#fff"; g.font = `700 ${Math.round(r * 1.1)}px system-ui, sans-serif`; g.textAlign = "center"; g.textBaseline = "middle";
        g.fillText(String(i + 1), px, py + 1);
      });
      const blob = await new Promise((res) => c.toBlob(res, "image/png"));
      await navigator.clipboard.write([new ClipboardItem({ "image/png": /** @type {Blob} */ (blob) })]);
      cpMsg("Picture copied.");
    } catch (err) { cpMsg(`The browser did not copy the picture (${/** @type {Error} */ (err).message}).`); }
  };
  const pa = /** @type {HTMLButtonElement | null} */ (body.querySelector("#part-approve"));
  if (pa) pa.onclick = async () => {
    pa.disabled = true;
    try {
      const x = await sendEdit("board", "board-part-approve", { part: pa.dataset.part, part_base: pa.dataset.base }, bb.notes_base || undefined);
      if (x.status !== "done") alert(editMsg(x)); else { DONE.follow = true; DONE.boardGroup = NEXT_PART; DONE.boardPin = null; }
    } catch (err) { alert(/** @type {Error} */ (err).message); }
    railRefresh().then(redraw);
  };
  body.querySelectorAll(".board-groups [data-group]").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = () => {
    DONE.boardGroup = /** @type {HTMLElement} */ (el).dataset.group || null; DONE.boardShot = null; DONE.boardPin = null; redraw(); }; });
  body.querySelectorAll(".shot[data-board]").forEach((el) => {
    const pick = () => { DONE.boardShot = /** @type {HTMLElement} */ (el).dataset.board; DONE.boardPin = null; redraw(); };
    /** @type {HTMLElement} */ (el).onclick = pick;
    /** @type {HTMLElement} */ (el).onkeydown = (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pick(); } };
  });
  const strip = /** @type {HTMLElement | null} */ (body.querySelector(".flip-list.strip"));
  if (strip && s) {
    const on = /** @type {HTMLElement | null} */ (strip.querySelector(".shot.on"));
    if (on) strip.scrollLeft += on.getBoundingClientRect().left - strip.getBoundingClientRect().left - (strip.clientWidth - on.offsetWidth) / 2;
    const step = (/** @type {number} */ d) => {
      const i = list.indexOf(s) + d;
      if (i < 0 || i >= list.length) return;
      DONE.boardShot = list[i].id; DONE.boardPin = null; redraw();
    };
    body.querySelectorAll(".nav-arrow[data-step]").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = (e) => { e.stopPropagation(); step(Number(/** @type {HTMLElement} */ (el).dataset.step)); }; });
    body.querySelectorAll(".strip-arrow[data-scroll]").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = () => strip.scrollBy({ left: Number(/** @type {HTMLElement} */ (el).dataset.scroll) * strip.clientWidth * 0.8 }); });
    BOARD_KEYS = (/** @type {KeyboardEvent} */ e) => {
      if (DONE.tab !== "board" || !document.body.contains(strip)) return;
      const t = /** @type {HTMLElement} */ (e.target);
      if (t && (t.tagName === "TEXTAREA" || t.tagName === "INPUT" || t.tagName === "SELECT" || t.isContentEditable)) return;
      if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
      e.preventDefault(); step(e.key === "ArrowRight" ? 1 : -1);
    };
  }
  const box = /** @type {HTMLElement | null} */ (body.querySelector("#board-box"));
  if (!box || !s) return;
  const close = /** @type {HTMLElement | null} */ (box.querySelector("#board-close"));
  if (close) close.onclick = () => { DONE.boardShot = null; DONE.boardPin = null; redraw(); };
  const still = /** @type {HTMLElement | null} */ (box.querySelector(".board-still"));
  if (still && s.still) still.onclick = (e) => {
    if (!canEdit("board")) return;
    const rc = still.getBoundingClientRect();
    const x = Math.min(100, Math.max(0, ((e.clientX - rc.left) / rc.width) * 100)), y = Math.min(100, Math.max(0, ((e.clientY - rc.top) / rc.height) * 100));
    const old = /** @type {HTMLTextAreaElement | null} */ (box.querySelector("#board-pin-note"));
    const was = DONE.boardPin && DONE.boardPin.shot === s.id ? DONE.boardPin.images || [] : [];
    DONE.boardPin = { shot: s.id, x: Math.round(x * 10) / 10, y: Math.round(y * 10) / 10, text: old ? old.value : "", images: was };
    redraw();
    /** @type {HTMLElement | null} */ (body.querySelector("#board-pin-note"))?.focus();
  };
  const pinTa = /** @type {HTMLTextAreaElement | null} */ (box.querySelector("#board-pin-note"));
  if (pinTa) pinTa.oninput = () => { if (DONE.boardPin) DONE.boardPin.text = pinTa.value; };
  /** Upload one picture for the note being pinned, then show it under the box. @param {File} file */
  const addPic = async (file) => {
    const m = /** @type {HTMLElement} */ (box.querySelector("#board-pin-msg")), p = DONE.boardPin;
    if (!p) return;
    p.images = p.images || [];
    if (p.images.length >= 4) { m.textContent = "A note can have up to 4 pictures."; return; }
    if (file.size > 10 * 1024 * 1024) { m.textContent = "The picture is larger than 10 MB."; return; }
    m.textContent = "Adding the picture…";
    const fd = new FormData();
    fd.append("file", file, file.name || "pasted.png");
    try {
      const r = await fetch(`${API}/jobs/${encodeURIComponent(DONE.job.id)}/board/notes/images`, { method: "POST", headers: { "X-Studio": "1" }, body: fd });
      const b = await r.json().catch(() => ({}));
      if (!r.ok) throw failed(r, b);
      if (pinTa) p.text = pinTa.value;
      p.images.push(b.file);
      redraw();
      /** @type {HTMLTextAreaElement | null} */ (body.querySelector("#board-pin-note"))?.focus();
    } catch (err) { m.textContent = /** @type {Error} */ (err).message; }
  };
  if (pinTa) pinTa.addEventListener("paste", (e) => {
    const its = Array.from(/** @type {ClipboardEvent} */ (e).clipboardData?.items || []).filter((it) => it.kind === "file" && it.type.startsWith("image/"));
    if (!its.length) return;                       // text goes into the box as usual
    e.preventDefault();
    its.forEach((it) => { const f = it.getAsFile(); if (f) addPic(f); });
  });
  const pinFile = /** @type {HTMLInputElement | null} */ (box.querySelector("#board-pin-file"));
  if (pinFile) pinFile.onchange = () => { Array.from(pinFile.files || []).forEach(addPic); pinFile.value = ""; };
  box.querySelectorAll("[data-bpic]").forEach((el) => { /** @type {HTMLButtonElement} */ (el).onclick = (e) => {
    e.stopPropagation();
    const p = DONE.boardPin; if (!p || !p.images) return;
    if (pinTa) p.text = pinTa.value;
    p.images.splice(Number(/** @type {HTMLElement} */ (el).dataset.bpic), 1); redraw(); }; });
  const cancel = /** @type {HTMLElement | null} */ (box.querySelector("#board-pin-cancel"));
  if (cancel) cancel.onclick = () => { DONE.boardPin = null; redraw(); };
  const save = /** @type {HTMLButtonElement | null} */ (box.querySelector("#board-pin-save"));
  if (save) save.onclick = async () => {
    const text = /** @type {HTMLTextAreaElement} */ (box.querySelector("#board-pin-note")).value.trim(), m = /** @type {HTMLElement} */ (box.querySelector("#board-pin-msg"));
    const p = DONE.boardPin, imgs = p.images || [];
    if (!text && !imgs.length) { m.textContent = "Write what should change, or paste a picture."; return; }
    save.disabled = true;
    try {
      const x = await sendEdit("board", "board-note-add", { shot: s.id, x: p.x, y: p.y, text, images: imgs }, bb.notes_base || undefined);
      if (x.status !== "done") { m.textContent = editMsg(x); save.disabled = false; return; }
      DONE.boardPin = null; redraw();
    } catch (err) { m.textContent = /** @type {Error} */ (err).message; save.disabled = false; }
  };
  box.querySelectorAll("[data-bdel]").forEach((el) => { /** @type {HTMLButtonElement} */ (el).onclick = async () => {
    /** @type {HTMLButtonElement} */ (el).disabled = true;
    try { const x = await sendEdit("board", "board-note-remove", { note: /** @type {HTMLElement} */ (el).dataset.bdel }, bb.notes_base || undefined); if (x.status !== "done") alert(editMsg(x)); }
    catch (err) { alert(/** @type {Error} */ (err).message); }
    redraw();
  }; });
  if (bb.notes && bb.notes.lot) setTimeout(() => { if (DONE.tab === "board" && !DONE.boardPin) { railRefresh().then(redraw); } }, 5000);
}
// ---------- the full workflow of a Remotion film: Design and Video per part (specs/076) ----------
const WF_STATE = { approved: ["ok", "approved"], stale: ["warn", "changed: approve again"], must_run_again: ["warn", "changed: approve again"],
  waiting: ["", "waiting for your review"], ready: ["", "not sent yet"], not_reached: ["", "not drawn yet"] };
const wfChip = (/** @type {string} */ st) => { const [k, l] = WF_STATE[st] || ["", st]; return `<span class="chip ${k}">${esc(l)}</span>`; };
const wfNotes = (/** @type {any} */ blk, /** @type {string} */ grp, /** @type {string} */ id) =>
  ((blk.notes && blk.notes[grp] && blk.notes[grp][id] && blk.notes[grp][id].notes) || []);
const wfTime = (/** @type {number} */ t) => `${Math.floor(t / 60)}:${(t % 60).toFixed(1).padStart(4, "0")}`;
const wfRedraw = () => railRefresh().then(() => { DONE.drawn = {}; doneRefresh(true); });
/** The pin form and note list shared by Design and Video. @param {any} pin @param {any[]} notes @param {string} imgDir @param {string} [extra] */
function wfPinHtml(pin, notes, imgDir, extra = "") {
  const form = pin ? `<div class="pin-form"><p class="small muted">${pin.t !== undefined && !pin.part ? `Note${extra}` : `Note at ${pin.x}%, ${pin.y}%${extra}`}</p>
      <textarea id="wf-pin-note" maxlength="2000" placeholder="What should change? Paste a picture with Ctrl+V.">${esc(pin.text || "")}</textarea>
      <div class="row">${(pin.images || []).map((/** @type {string} */ f, i) => `<span class="pic-chip"><img src="${fileUrl(`${imgDir}/${f}`)}" alt="" height="40"> <button class="linkbtn" data-wfpic="${i}" aria-label="Remove picture">×</button></span>`).join("")}</div>
      <div class="row"><input type="file" id="wf-pin-file" accept="image/png,image/jpeg,image/webp" multiple>
        <button class="btn" id="wf-pin-cancel">Cancel</button><button class="primary" id="wf-pin-save">Save note</button></div>
      <p class="fail small" id="wf-pin-msg" role="status"></p></div>` : "";
  const list = notes.length ? `<ol class="note-list">${notes.map((/** @type {any} */ n) => `<li class="${n.done ? "muted" : ""}">
      ${n.t !== undefined ? `<button class="linkbtn" data-wft="${n.t}">${wfTime(n.t)}</button> <span class="muted small">${esc(n.shot || "")}</span> ` : ""}${esc(n.text)}
      ${(n.images || []).map((/** @type {string} */ f) => `<a href="${fileUrl(`${imgDir}/${f}`)}" target="_blank" rel="noopener"><img src="${fileUrl(`${imgDir}/${f}`)}" alt="" height="32"></a>`).join("")}
      ${n.reply ? `<div class="small">↳ ${esc(n.reply.text || n.reply)}</div>` : ""}
      ${n.done ? " ✓" : `<button class="linkbtn" data-wfdel="${esc(n.id)}">Delete</button>`}</li>`).join("")}</ol>` : "";
  return form + list;
}
/** Wire the pin form: pictures (paste or file), save, cancel, delete. @param {HTMLElement} box */
function wfPinWire(box, /** @type {string} */ step, /** @type {any} */ blk, /** @type {() => any} */ getPin, /** @type {(p: any) => void} */ setPin,
  /** @type {(text: string, imgs: string[]) => Promise<any>} */ save, /** @type {string} */ delOp) {
  const ta = /** @type {HTMLTextAreaElement | null} */ (box.querySelector("#wf-pin-note"));
  const msg = () => /** @type {HTMLElement} */ (box.querySelector("#wf-pin-msg"));
  if (ta) ta.oninput = () => { const p = getPin(); if (p) p.text = ta.value; };
  const addPic = async (/** @type {File} */ file) => {
    const p = getPin(); if (!p) return;
    p.images = p.images || [];
    if (p.images.length >= 4) { msg().textContent = "A note can have up to 4 pictures."; return; }
    if (file.size > 10 * 1024 * 1024) { msg().textContent = "The picture is larger than 10 MB."; return; }
    const fd = new FormData(); fd.append("file", file, file.name || "pasted.png");
    try {
      const r = await fetch(`${API}/jobs/${encodeURIComponent(DONE.job.id)}/${step}/notes/images`, { method: "POST", headers: { "X-Studio": "1" }, body: fd });
      const b = await r.json().catch(() => ({}));
      if (!r.ok) throw failed(r, b);
      if (ta) p.text = ta.value;
      p.images.push(b.file); setPin(p);
    } catch (err) { msg().textContent = /** @type {Error} */ (err).message; }
  };
  if (ta) ta.addEventListener("paste", (e) => {
    const its = Array.from(/** @type {ClipboardEvent} */ (e).clipboardData?.items || []).filter((it) => it.kind === "file" && it.type.startsWith("image/"));
    if (!its.length) return;
    e.preventDefault(); its.forEach((it) => { const f = it.getAsFile(); if (f) addPic(f); });
  });
  const pf = /** @type {HTMLInputElement | null} */ (box.querySelector("#wf-pin-file"));
  if (pf) pf.onchange = () => { Array.from(pf.files || []).forEach(addPic); pf.value = ""; };
  box.querySelectorAll("[data-wfpic]").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = () => {
    const p = getPin(); if (!p) return; if (ta) p.text = ta.value; p.images.splice(Number(/** @type {HTMLElement} */ (el).dataset.wfpic), 1); setPin(p); }; });
  const cancel = box.querySelector("#wf-pin-cancel");
  if (cancel) /** @type {HTMLElement} */ (cancel).onclick = () => setPin(null);
  const sv = /** @type {HTMLButtonElement | null} */ (box.querySelector("#wf-pin-save"));
  if (sv) sv.onclick = async () => {
    const p = getPin(), text = ta ? ta.value.trim() : "";
    if (!text && !(p.images || []).length) { msg().textContent = "Write what should change, or paste a picture."; return; }
    sv.disabled = true;
    try { const x = await save(text, p.images || []); if (x.status !== "done") { msg().textContent = editMsg(x); sv.disabled = false; return; } setPin(null); wfRedraw(); }
    catch (err) { msg().textContent = /** @type {Error} */ (err).message; sv.disabled = false; }
  };
  box.querySelectorAll("[data-wfdel]").forEach((el) => { /** @type {HTMLButtonElement} */ (el).onclick = async () => {
    /** @type {HTMLButtonElement} */ (el).disabled = true;
    try { const x = await sendEdit(step, delOp, { note: /** @type {HTMLElement} */ (el).dataset.wfdel }, blk.notes_base || undefined); if (x.status !== "done") alert(editMsg(x)); }
    catch (err) { alert(/** @type {Error} */ (err).message); }
    wfRedraw();
  }; });
}
/** The step bar of a film on the full workflow, above the Done-so-far tabs. @param {HTMLElement} body */
function wfStepBar(body) {
  const wf = RAIL.data && RAIL.data.workflow;
  if (!wf || !wf.steps || !wf.steps.length) return;
  const rail = document.getElementById("rail-slot");
  if (rail && !rail.hidden) return;                   // specs/081: the Steps bar above shows these steps
  const el = document.createElement("ol"); el.className = "wf-steps row"; el.setAttribute("aria-label", "Steps of the film");
  const working = DONE.job && DONE.job.status === "running";        // specs/081: the step Claude works on now
  el.innerHTML = wf.steps.map((/** @type {any} */ s, i) => `<li class="wf-${esc(s.state)}${s.id === wf.next ? " on" : ""}" title="${esc(s.id === wf.next && working ? "Working on it now" : s.state)}">
    ${s.id === wf.next && working ? '<span class="now-dot" aria-label="working now"></span>' : ""}${i + 1}. ${esc(s.label)} ${s.state === "approved" ? "✓" : s.passed ? '✓ <span class="muted small">so far</span>' : s.state === "soon" ? '<span class="muted small">soon</span>' : s.open ? "" : '<span class="muted small">locked</span>'}</li>`).join("");
  body.prepend(el);
}
async function doneDesign(body, _s) {
  if (!RAIL.data || RAIL.data.design === undefined) await railRefresh();
  const db = RAIL.data && RAIL.data.design;
  if (!db || !Object.keys(db.groups || {}).length) { body.innerHTML = `<p class="muted">${esc((db && db.error) || "No Design sheets yet.")}</p>`; return; }
  const can = canEdit("design");
  const gids = Object.keys(db.groups);
  if (!DONE.designGroup || !db.groups[DONE.designGroup])           // after an approval: the next group still to approve
    DONE.designGroup = gids.find((k) => db.groups[k].state !== "approved") || gids[0];
  const g = db.groups[DONE.designGroup];
  const sh = g.sheets.find((/** @type {any} */ x) => x.id === DONE.designSheet) || g.sheets[0];
  const pin = DONE.designPin && sh && DONE.designPin.sheet === sh.id ? DONE.designPin : null;
  const notes = sh ? wfNotes(db, "sheets", sh.id) : [];
  body.innerHTML = `<div class="board-groups row" role="tablist" aria-label="Groups">${gids.map((k) => { const x = db.groups[k];
      return `<button class="chipbtn${k === DONE.designGroup ? " on" : ""}" data-dgroup="${esc(k)}" role="tab" aria-selected="${k === DONE.designGroup}">${esc(x.label || k)} <span class="muted">${x.sheets.length}</span> ${x.state === "approved" ? "✓" : ""}</button>`; }).join("")}</div>
    <div class="row spread"><span>${wfChip(g.state)} ${g.new && g.new.length ? `<span class="muted small">new: ${esc(g.new.join(", "))}</span>` : ""}
      ${g.changed && g.changed.length ? `<span class="warnt small">changed: ${esc(g.changed.join(", "))}</span>` : ""}</span>
      ${can && g.state !== "approved" ? `<button class="btn" id="design-approve" data-group="${esc(DONE.designGroup)}" data-base="${esc(g.fingerprint)}" ${g.sheets.some((/** @type {any} */ x) => x.open_notes) ? 'disabled title="Open notes: send them to Claude first"' : ""}>Approve ${esc((g.label || DONE.designGroup).toLowerCase())}</button>` : ""}</div>
    ${sh ? `<div id="design-box"><figure class="board-still design-sheet" style="position:relative">
        ${sh.png ? `<img src="${fileUrl(sh.png)}?v=${esc(g.fingerprint)}" alt="${esc(sh.name)}" style="width:100%">` : `<div class="shot-none muted">${esc(sh.id)} not drawn</div>`}
        ${notes.filter((/** @type {any} */ n) => !n.done).map((/** @type {any} */ n, i) => `<span class="pin" style="left:${n.x}%;top:${n.y}%">${i + 1}</span>`).join("")}
        ${pin ? `<span class="pin new" style="left:${pin.x}%;top:${pin.y}%">+</span>` : ""}
        <figcaption><b>${esc(sh.id)} · ${esc(sh.name)}</b> <span class="muted small">${esc(sh.item || "")}${sh.variant ? ` · ${esc(sh.variant)}` : ""} · used in ${sh.uses} shot${sh.uses === 1 ? "" : "s"}</span></figcaption></figure>
      ${wfPinHtml(pin, notes, "design/note-images")}</div>` : ""}
    <div class="strip-wrap"><button class="strip-arrow" data-scroll="-1" aria-label="Scroll sheets left">‹</button><div class="flip-list strip" aria-label="Sheets">${g.sheets.map((/** @type {any} */ x) => `<figure class="shot flip${sh && x.id === sh.id ? " on" : ""}" data-dsheet="${esc(x.id)}" tabindex="0">
      ${x.small ? `<img src="${fileUrl(x.small)}?v=${esc(g.fingerprint)}" alt="${esc(x.name)}" loading="lazy">` : `<div class="shot-none muted">${esc(x.id)}</div>`}
      <figcaption><b>${esc(x.id)}</b> <span class="small">${esc(x.name)}</span>${x.open_notes ? ' <span class="dot-note"></span>' : ""}${x.new ? ' <span class="chip">new</span>' : ""}${x.changed ? ' <span class="chip warn">changed</span>' : ""}</figcaption></figure>`).join("")}</div><button class="strip-arrow" data-scroll="1" aria-label="Scroll sheets right">›</button></div>
    <div class="hint muted small">Click a sheet to open it, click the picture to pin a note (paste pictures into the note), approve each group; "Send notes to Claude" redraws only the sheets with notes.</div>`;
  body.querySelectorAll("[data-dgroup]").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = () => { DONE.designGroup = /** @type {HTMLElement} */ (el).dataset.dgroup; DONE.designSheet = null; DONE.designPin = null; doneDesign(body, _s).then(() => designBar(body)); }; });
  body.querySelectorAll("[data-dsheet]").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = () => { DONE.designSheet = /** @type {HTMLElement} */ (el).dataset.dsheet; DONE.designPin = null; doneDesign(body, _s).then(() => designBar(body)); }; });
  const dstrip = /** @type {HTMLElement | null} */ (body.querySelector(".flip-list.strip"));
  if (dstrip) {
    body.querySelectorAll(".strip-arrow[data-scroll]").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = () => dstrip.scrollBy({ left: Number(/** @type {HTMLElement} */ (el).dataset.scroll) * dstrip.clientWidth * 0.8 }); });
    const on = /** @type {HTMLElement | null} */ (dstrip.querySelector(".shot.flip.on"));
    if (on) dstrip.scrollLeft = on.offsetLeft - dstrip.offsetLeft - (dstrip.clientWidth - on.offsetWidth) / 2;   // the open sheet in view, the page stays put
  }
  const ap = /** @type {HTMLButtonElement | null} */ (body.querySelector("#design-approve"));
  if (ap) ap.onclick = async () => {
    ap.disabled = true;
    try { const x = await sendEdit("design", "design-approve", { group: ap.dataset.group, group_base: ap.dataset.base }, db.notes_base || undefined); if (x.status !== "done") alert(editMsg(x)); else { DONE.follow = true; DONE.designGroup = null; DONE.designSheet = null; DONE.designPin = null; } }
    catch (err) { alert(/** @type {Error} */ (err).message); }
    wfRedraw();
  };
  const box = /** @type {HTMLElement | null} */ (body.querySelector("#design-box"));
  if (!box || !sh) return;
  const redrawHere = () => doneDesign(body, _s).then(() => designBar(body));
  const img = box.querySelector(".design-sheet img");
  if (img && can) /** @type {HTMLElement} */ (img).onclick = (e) => {
    const rc = /** @type {HTMLElement} */ (img).getBoundingClientRect();
    const x = Math.round(Math.min(100, Math.max(0, (e.clientX - rc.left) / rc.width * 100)) * 10) / 10, y = Math.round(Math.min(100, Math.max(0, (e.clientY - rc.top) / rc.height * 100)) * 10) / 10;
    DONE.designPin = { sheet: sh.id, x, y, text: (DONE.designPin && DONE.designPin.text) || "", images: (DONE.designPin && DONE.designPin.images) || [] };
    redrawHere().then(() => /** @type {HTMLElement | null} */ (body.querySelector("#wf-pin-note"))?.focus());
  };
  wfPinWire(box, "design", db, () => DONE.designPin, (p) => { DONE.designPin = p; redrawHere(); },
    (text, imgs) => sendEdit("design", "design-note-add", { sheet: sh.id, x: DONE.designPin.x, y: DONE.designPin.y, text, images: imgs }, db.notes_base || undefined), "design-note-remove");
}
/** Approve and "Send notes to Claude" for Design or Video. @param {HTMLElement} body @param {string} pt */
function wfBar(body, pt) {
  const blk = RAIL.data && RAIL.data[pt];
  if (!blk) return;
  const nNotes = Object.values((blk.notes && blk.notes[pt === "design" ? "sheets" : "parts"]) || {})
    .reduce((/** @type {number} */ k, /** @type {any} */ v) => k + (v.notes || []).filter((/** @type {any} */ n) => !n.done).length, 0);
  const notApproved = pt === "design" ? Object.values(blk.groups || {}).filter((/** @type {any} */ g) => g.state !== "approved").map((/** @type {any} */ g) => g.label || g.id)
    : (blk.parts || []).filter((/** @type {any} */ p) => p.state !== "approved").map((/** @type {any} */ p) => p.id);
  approveBar(body, pt, nNotes ? "Open notes: send them to Claude first." : notApproved.length ? `Approve each ${pt === "design" ? "group" : "part"} first: ${notApproved.join(", ")}.` : "");
  const bar = body.querySelector(".approve-bar"), r = pendingFor(pt);
  const ask = bar && /** @type {HTMLElement | null} */ (bar.querySelector("#ask-changes"));
  if (r && ask) {
    const b = document.createElement("button");
    b.className = "btn"; b.id = `${pt}-send`; b.disabled = !nNotes;
    b.textContent = nNotes ? `Send ${nNotes} note${nNotes === 1 ? "" : "s"} to Claude` : "Send notes to Claude";
    b.onclick = async () => {
      b.disabled = true;
      try { await post(`/reviews/${encodeURIComponent(r.id)}/decision`, { value: "revise", note: "" }); route(); }
      catch (err) { const m = /** @type {HTMLElement} */ (bar.querySelector("#approve-msg")); m.className = "fail small"; m.textContent = /** @type {Error} */ (err).message; b.disabled = false; }
    };
    ask.replaceWith(b);
  }
  wfStepBar(body);
}
const designBar = (/** @type {HTMLElement} */ body) => wfBar(body, "design");
// ---------- Camera of a Remotion film on the workflow v2 (specs/076 R10): Claude's plan in words beside the measured camera ----------
const RMC_MOVE = { still: "đứng yên", push: "đẩy vào", pull: "kéo ra", pan: "lia", tilt: "ngửa/cúi", track: "đi ngang", rail: "chạy ray",
  orbit: "lượn quanh", crane: "cẩu lên/xuống" };
/** The words of one planned shot. @param {any} i */
const RMC_DIR = { left: "sang trái", right: "sang phải", up: "lên", down: "xuống", in: "", out: "" };
const RMC_H = { low: "máy thấp", eye: "ngang tầm mắt", high: "máy cao" };
const RMC_CUT = { hard: "cắt thẳng", hidden: "cắt ẩn", bridge: "cầu nối", wipe: "lau hình" };
const rmcIntent = (i) => !i ? '<span class="muted">—</span>' : esc([`${RMC_MOVE[i.move] || i.move}${RMC_DIR[i.dir] ? ` ${RMC_DIR[i.dir]}` : ""}`,
  RMC_H[i.height] || i.height, i.look && `nhìn vào ${i.look}`, RMC_CUT[i.cut] || i.cut].filter(Boolean).join(", "));
/** @param {HTMLElement} body @param {any} _s */
async function doneRmCamera(body, _s) {
  if (!RAIL.data || RAIL.data.rmcamera === undefined) await railRefresh();
  const cb = RAIL.data && RAIL.data.rmcamera;
  if (!cb || !(cb.scenes || []).length) { body.innerHTML = `<p class="muted">${esc((cb && cb.error) || "No camera plan yet.")}</p>`; return; }
  const can = canEdit("camera");
  const sc = cb.scenes.find((/** @type {any} */ x) => x.id === DONE.rmcScene) || cb.scenes.find((/** @type {any} */ x) => x.state !== "approved" && x.plan) || cb.scenes[0];
  DONE.rmcScene = sc.id;
  const pin = DONE.rmcPin && DONE.rmcPin.scene === sc.id ? DONE.rmcPin : null;
  const notes = wfNotes(cb, "scenes", sc.id);
  const mis = new Map((sc.mismatch || []).map((/** @type {any} */ m) => [m.shot, m]));
  const rows = sc.shots.map((/** @type {string} */ s) => { const m = sc.measured[s] || {}, bad = mis.get(s);
    return `<tr class="${bad ? "rmc-bad" : ""}"><td><b>${esc(s)}</b></td><td>${rmcIntent(sc.intents[s])}</td>
      <td>${m.words ? esc(m.words) : '<span class="muted">not measured</span>'}${m.reliable === false ? ' <span class="chip warn" title="the picture changes inside the shot: the measure is not used">?</span>' : ""}
        ${bad ? `<div class="fail small">${esc(bad.why || bad.text || "")}</div>` : ""}</td>
      <td class="rmc-frames">${m.a ? `<img data-rmcpic="${esc(s)}" src="${fileUrl(m.a)}?v=${esc(sc.fingerprint)}" alt="${esc(s)} first frame" height="54"><img data-rmcpic="${esc(s)}" src="${fileUrl(m.b)}?v=${esc(sc.fingerprint)}" alt="${esc(s)} last frame" height="54">` : can ? `<button class="linkbtn" data-rmcpic="${esc(s)}">Note</button>` : ""}</td></tr>`; }).join("");
  body.innerHTML = `<div class="rmc-scenes row" role="tablist" aria-label="Camera scenes">${cb.scenes.map((/** @type {any} */ x) =>
      `<button class="chipbtn${x.id === sc.id ? " on" : ""}" data-rmcscene="${esc(x.id)}" role="tab" aria-selected="${x.id === sc.id}" title="${esc(x.kind || "")}">${esc(x.id)}${x.state === "approved" ? " ✓" : (x.mismatch || []).length ? " !" : ""}${x.open_notes ? ' <span class="dot-note"></span>' : ""}</button>`).join("")}</div>
    <div class="row spread"><span><b>${esc(sc.id)}</b> <span class="muted small">${esc(sc.shots[0] || "")}–${esc(sc.shots[sc.shots.length - 1] || "")} · ${cb.flat ? "2D" : "3D"}</span> ${wfChip(sc.state)}</span>
      ${can && sc.state !== "approved" && sc.plan ? `<button class="btn" id="rmc-approve" data-scene="${esc(sc.id)}" data-base="${esc(sc.fingerprint)}" ${(sc.problems || []).length ? `disabled title="${esc(sc.problems.join("; "))}"` : ""}>Approve ${esc(sc.id)}</button>` : ""}</div>
    <div class="rmc-plan"><p class="small muted">${esc(sc.kind || "")}</p><p><b>Claude:</b> ${sc.plan ? esc(sc.plan) : '<span class="muted">no plan yet</span>'}</p>
      ${sc.why ? `<p class="small"><b>Why:</b> ${esc(sc.why)}</p>` : ""}
      <p class="small muted">${sc.book && sc.book.length ? `Camera book: ${sc.book.map((/** @type {string} */ b) => esc(b)).join(", ")}` : sc.book_none ? `Camera book: none (${esc(sc.book_none)})` : ""}</p></div>
    ${(sc.problems || []).length ? `<ul class="fail small">${sc.problems.map((/** @type {string} */ p) => `<li>${esc(p)}</li>`).join("")}</ul>` : ""}
    ${cb.flat ? `<div class="rmc-board" id="rmc-board">
      <section><h4>1 · BỐ CỤC 2D <span>khung máy trên hình của shot · nét đứt = lúc vào shot · cam = lúc này</span></h4><canvas id="rmc-lay" width="640" height="360"></canvas></section>
      <section><h4>2 · PHIM <span>đúng khung của phim</span></h4><canvas id="rmc-film" width="640" height="360"></canvas></section>
      <section class="wide"><h4>3 · DÒNG THỜI GIAN <span>các shot của cảnh · độ zoom theo thời gian · mỗi màu một shot</span></h4>
        <div class="row"><button class="btn" id="rmc-play">▶ Play</button><b id="rmc-now"></b> <span class="muted small" id="rmc-nowm"></span></div>
        <canvas id="rmc-time" width="1200" height="170"></canvas></section></div>
      <h4 class="rmc-h4">4 · LỜI <span class="muted small">Claude viết · xưởng đo</span></h4>` : sc.board ? `<div class="rmc-board rmc-3d">
      <section class="wide"><h4>BẢNG MÁY 3D <span>1 · đường máy nhìn từ trên · 2 · bố cục 3D · 3 · phim · 4 · dòng thời gian độ cao máy</span></h4>
        <video controls loop playsinline preload="metadata" src="${fileUrl(sc.board)}?v=${esc(sc.fingerprint)}"></video></section></div>
      <h4 class="rmc-h4">LỜI <span class="muted small">Claude viết · xưởng đo</span></h4>` : `<p class="muted small">No camera board yet: measure the scene (sh bin/studio remotion camera measure ${esc(DONE.data ? DONE.data.film : "")} ${esc(sc.id)}).</p>`}
    <table class="tbl rmc-table"><thead><tr><th>Shot</th><th>Plan (Claude)</th><th>Measured (studio)</th><th>${cb.flat ? "First → last" : ""}</th></tr></thead><tbody>${rows}</tbody></table>
    <div id="rmc-box">${wfPinHtml(pin, notes, "design/note-images", pin && pin.shot ? ` · ${esc(pin.shot)}` : "")}</div>
    <div class="hint muted small">Read Claude's plan beside what the studio measured in the picture; a red row means they differ. Click a frame to write a note on that shot; approve each scene.</div>`;
  body.querySelectorAll("[data-rmcscene]").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = () => { DONE.rmcScene = /** @type {HTMLElement} */ (el).dataset.rmcscene; DONE.rmcPin = null; doneRmCamera(body, _s).then(() => rmcamBar(body)); }; });
  const redrawHere = () => doneRmCamera(body, _s).then(() => rmcamBar(body));
  if (can) body.querySelectorAll("[data-rmcpic]").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = (e) => {
    const rc = /** @type {HTMLElement} */ (el).getBoundingClientRect();
    const x = Math.round(Math.min(100, Math.max(0, (/** @type {MouseEvent} */ (e).clientX - rc.left) / rc.width * 100)) * 10) / 10;
    const y = Math.round(Math.min(100, Math.max(0, (/** @type {MouseEvent} */ (e).clientY - rc.top) / rc.height * 100)) * 10) / 10;
    DONE.rmcPin = { scene: sc.id, shot: /** @type {HTMLElement} */ (el).dataset.rmcpic, x, y, text: (DONE.rmcPin && DONE.rmcPin.text) || "", images: (DONE.rmcPin && DONE.rmcPin.images) || [] };
    redrawHere().then(() => /** @type {HTMLElement | null} */ (body.querySelector("#wf-pin-note"))?.focus());
  }; });
  if (cb.flat) rmcBoard(body, sc);
  const ap = /** @type {HTMLButtonElement | null} */ (body.querySelector("#rmc-approve"));
  if (ap) ap.onclick = async () => {
    ap.disabled = true;
    try { const x = await sendEdit("camera", "rmcam-approve", { scene: ap.dataset.scene, scene_base: ap.dataset.base }, cb.notes_base || undefined); if (x.status !== "done") alert(editMsg(x)); else { DONE.follow = true; DONE.rmcScene = null; DONE.rmcPin = null; } }
    catch (err) { alert(/** @type {Error} */ (err).message); }
    wfRedraw();
  };
  const box = /** @type {HTMLElement} */ (body.querySelector("#rmc-box"));
  wfPinWire(box, "camera", cb, () => DONE.rmcPin, (p) => { DONE.rmcPin = p; redrawHere(); },
    (text, imgs) => sendEdit("camera", "rmcam-note-add", { scene: sc.id, shot: DONE.rmcPin.shot || "", x: DONE.rmcPin.x, y: DONE.rmcPin.y, text, images: imgs }, cb.notes_base || undefined), "rmcam-note-remove");
}
const RMC_COLORS = ["#2e5a87", "#2f6b55", "#6b5434", "#5b3f7a", "#7a3a46", "#3fbfb0", "#8a6d2f", "#3a6e8a", "#6e8a3a", "#8a3a6e", "#4a4a8a", "#8a5a3a"];
/** The 2D camera board of a scene: the camera frame moving on the shot's picture, the film, the zoom timeline.
 * @param {HTMLElement} body @param {any} sc */
function rmcBoard(body, sc) {
  const lay = /** @type {HTMLCanvasElement | null} */ (body.querySelector("#rmc-lay"));
  const film = /** @type {HTMLCanvasElement | null} */ (body.querySelector("#rmc-film"));
  const tim = /** @type {HTMLCanvasElement | null} */ (body.querySelector("#rmc-time"));
  if (!lay || !film || !tim) return;
  const shots = sc.shots.map((/** @type {string} */ s, i) => { const m = sc.measured[s] || {};
    const t = m.t && m.t.length ? m.t : [0, 1];
    return { id: s, m, t, dur: t[t.length - 1] + 1 / 30, color: RMC_COLORS[i % RMC_COLORS.length], imgs: /** @type {HTMLImageElement[]} */ ([]) }; });
  let acc = 0;
  for (const sh of shots) { /** @type {any} */ (sh).t0 = acc; acc += sh.dur; }
  const total = acc;
  const load = (/** @type {string} */ f) => { const im = new Image(); im.src = `${fileUrl(f)}?v=${esc(sc.fingerprint)}`; im.onload = () => draw(); return im; };
  for (const sh of shots) sh.imgs = (sh.m.frames || []).map(load);
  // zoom (%) of the view at each measured moment, against the shot's first view
  const zoomOf = (/** @type {any} */ sh) => { const r = sh.m.view && sh.m.view.rects; if (!r) return sh.t.map(() => 0);
    const w0 = r[0][2] - r[0][0]; return r.map((/** @type {number[]} */ x) => (w0 / Math.max(1e-6, x[2] - x[0]) - 1) * 100); };
  const zs = shots.map(zoomOf), zmax = Math.max(5, ...zs.flat().map(Math.abs));
  let now = 0, playing = false, last = 0;
  const at = (/** @type {number} */ T) => { let sh = shots[shots.length - 1];
    for (const x of shots) if (T < /** @type {any} */ (x).t0 + x.dur) { sh = x; break; }
    const lt = Math.min(sh.dur, Math.max(0, T - /** @type {any} */ (sh).t0)); let i = 0;
    while (i < sh.t.length - 2 && sh.t[i + 1] <= lt) i++;
    const f = sh.t.length > 1 ? Math.min(1, Math.max(0, (lt - sh.t[i]) / Math.max(1e-6, sh.t[i + 1] - sh.t[i]))) : 0;
    return { sh, lt, i, f }; };
  const lerp = (/** @type {number[]} */ a, /** @type {number[]} */ b, /** @type {number} */ f) => a.map((v, k) => v + (b[k] - v) * f);
  function draw() {
    const { sh, lt, i, f } = at(now);
    const W = lay.width, H = lay.height, g = /** @type {CanvasRenderingContext2D} */ (lay.getContext("2d"));
    g.fillStyle = "#0f141c"; g.fillRect(0, 0, W, H);
    const v = sh.m.view, ref = v ? (v.ref === "b" ? sh.imgs[sh.imgs.length - 1] : sh.imgs[0]) : sh.imgs[0];
    // the picture sits in the middle with room around it, so a frame that leaves it still shows
    const pw = W * 0.78, ph = pw * 9 / 16, px = (W - pw) / 2, py = (H - ph) / 2;
    if (ref && ref.complete && ref.naturalWidth) { g.globalAlpha = 0.55; g.drawImage(ref, px, py, pw, ph); g.globalAlpha = 1; }
    g.strokeStyle = "#5a6475"; g.lineWidth = 1; g.strokeRect(px, py, pw, ph);
    const R = (/** @type {number[]} */ r) => /** @type {[number, number, number, number]} */ ([px + r[0] * pw, py + r[1] * ph, (r[2] - r[0]) * pw, (r[3] - r[1]) * ph]);
    if (v && v.rects && v.rects.length) {
      const rs = v.rects, cur = lerp(rs[i], rs[Math.min(i + 1, rs.length - 1)], f);
      g.setLineDash([6, 5]); g.strokeStyle = "#f0a640aa"; g.lineWidth = 1.5; g.strokeRect(...R(rs[0])); g.setLineDash([]);
      g.strokeStyle = "#4fd1c5"; g.lineWidth = 2; g.beginPath();                      // the path of the frame's middle
      rs.forEach((/** @type {number[]} */ r, k) => { const x = px + (r[0] + r[2]) / 2 * pw, y = py + (r[1] + r[3]) / 2 * ph; k ? g.lineTo(x, y) : g.moveTo(x, y); });
      g.stroke();
      const [cx, cy, cw, chh] = R(cur);
      g.fillStyle = "#f0a6401f"; g.fillRect(cx, cy, cw, chh);
      g.strokeStyle = "#f0a640"; g.lineWidth = 3; g.strokeRect(cx, cy, cw, chh);
      g.fillStyle = "#f0a640"; g.beginPath(); g.arc(cx + cw / 2, cy + chh / 2, 5, 0, 7); g.fill();
      g.font = "bold 13px sans-serif"; g.fillText("khung máy", cx + 6, cy + 16);
    }
    g.fillStyle = "#cfd6e0"; g.font = "13px sans-serif";
    g.fillText(sh.m.reliable === false ? `${sh.id} · không đo được (hình đổi trong shot)` : `${sh.id} · ${sh.m.words || "chưa đo"}`, 10, H - 10);
    const fg = /** @type {CanvasRenderingContext2D} */ (film.getContext("2d"));
    fg.fillStyle = "#000"; fg.fillRect(0, 0, film.width, film.height);
    const im = sh.imgs[Math.min(sh.imgs.length - 1, f > 0.5 ? i + 1 : i)];
    if (im && im.complete && im.naturalWidth) fg.drawImage(im, 0, 0, film.width, film.height);
    else { fg.fillStyle = "#888"; fg.fillText(`${sh.id} chưa đo`, 20, 30); }
    const tg = /** @type {CanvasRenderingContext2D} */ (tim.getContext("2d")), TW = tim.width, TH = tim.height, L = 46, Rr = 10, bar = 26;
    tg.fillStyle = "#0f141c"; tg.fillRect(0, 0, TW, TH);
    const X = (/** @type {number} */ T) => L + T / total * (TW - L - Rr), top = bar + 14, bot = TH - 18;
    const Y = (/** @type {number} */ z) => bot - (z + zmax) / (2 * zmax) * (bot - top);
    tg.font = "11px sans-serif"; tg.fillStyle = "#8b95a5";
    for (const z of [zmax, 0, -zmax]) { tg.fillText(`${z > 0 ? "+" : ""}${Math.round(z)} %`, 4, Y(z) + 4); tg.strokeStyle = "#1f2733"; tg.beginPath(); tg.moveTo(L, Y(z)); tg.lineTo(TW - Rr, Y(z)); tg.stroke(); }
    shots.forEach((x, k) => { const x0 = X(/** @type {any} */ (x).t0), x1 = X(/** @type {any} */ (x).t0 + x.dur);
      tg.fillStyle = x.color; tg.fillRect(x0 + 1, 4, x1 - x0 - 2, bar);
      tg.fillStyle = "#e8edf3"; tg.font = "bold 11px sans-serif"; if (x1 - x0 > 26) tg.fillText(x.id, x0 + 5, 21);
      if (x.m.reliable === false) { tg.setLineDash([4, 4]); }
      tg.strokeStyle = x.m.reliable === false ? "#8b95a5" : x.color === "#3fbfb0" ? "#4fd1c5" : x.color; tg.lineWidth = 2.5;
      tg.beginPath(); x.t.forEach((t, j) => { const xx = X(/** @type {any} */ (x).t0 + t), yy = Y(zs[k][j] || 0); j ? tg.lineTo(xx, yy) : tg.moveTo(xx, yy); }); tg.stroke(); tg.setLineDash([]); });
    tg.strokeStyle = "#fff"; tg.lineWidth = 1.5; tg.beginPath(); tg.moveTo(X(now), 2); tg.lineTo(X(now), TH - 4); tg.stroke();
    const k = shots.indexOf(sh), zNow = (zs[k][i] || 0) + ((zs[k][Math.min(i + 1, zs[k].length - 1)] || 0) - (zs[k][i] || 0)) * f;
    tg.fillStyle = "#fff"; tg.beginPath(); tg.arc(X(now), Y(zNow), 4.5, 0, 7); tg.fill();
    const nb = body.querySelector("#rmc-now"), nm = body.querySelector("#rmc-nowm");
    if (nb) nb.textContent = `${now.toFixed(2).replace(".", ",")} s · ${sh.id}`;
    if (nm) nm.textContent = `zoom ${zNow >= 0 ? "+" : ""}${zNow.toFixed(1).replace(".", ",")} % · shot ${lt.toFixed(2).replace(".", ",")} / ${sh.dur.toFixed(2).replace(".", ",")} s · cảnh ${total.toFixed(1).replace(".", ",")} s`;
  }
  const btn = /** @type {HTMLButtonElement} */ (body.querySelector("#rmc-play"));
  const tick = (/** @type {number} */ ts) => { if (!playing || !document.body.contains(tim)) { playing = false; return; }
    now += (ts - last) / 1000; last = ts; if (now >= total) { now = 0; playing = false; btn.textContent = "▶ Play"; }
    draw(); if (playing) requestAnimationFrame(tick); };
  btn.onclick = () => { playing = !playing; btn.textContent = playing ? "❚❚ Pause" : "▶ Play"; if (playing) { last = performance.now(); requestAnimationFrame(tick); } };
  const seek = (/** @type {MouseEvent} */ e) => { const rc = tim.getBoundingClientRect(); const x = (e.clientX - rc.left) / rc.width * tim.width;
    now = Math.min(total - 1e-3, Math.max(0, (x - 46) / (tim.width - 56) * total)); draw(); };
  tim.onclick = seek; tim.onmousemove = (e) => { if (e.buttons & 1) seek(e); };
  draw();
}
// ---------- Animatic of a Remotion film on the workflow v2 (specs/076 R9): one key frame per shot, voice and temp music ----------
/** @param {HTMLElement} body @param {any} _s */
async function doneRmAnimatic(body, _s) {
  if (!RAIL.data || RAIL.data.rmanimatic === undefined) await railRefresh();
  const ab = RAIL.data && RAIL.data.rmanimatic;
  if (!ab || !ab.video) { body.innerHTML = `<p class="muted">${esc((ab && ab.error) || "No animatic yet.")}</p>`; return; }
  const can = canEdit("animatic");
  const pin = DONE.rmaPin || null;
  const notes = Object.values((ab.notes && ab.notes.shots) || {}).flatMap((/** @type {any} */ v) => v.notes || [])
    .sort((/** @type {any} */ a, /** @type {any} */ b) => a.t - b.t);
  const total = ab.seconds || 1;
  body.innerHTML = `<div class="row spread"><span><b>Animatic</b> <span class="muted small">${ab.shots.length} shots · ${ab.seconds} s${ab.voice_seconds ? ` · voice ${ab.voice_seconds.toFixed(1)} s` : ""}</span> ${wfChip(ab.state === "ready" ? "waiting" : ab.state)}
      ${ab.fresh ? "" : '<span class="warnt small">older than the film: Claude builds it again</span>'}</span></div>
    ${(ab.problems || []).length ? `<ul class="fail small">${ab.problems.map((/** @type {string} */ p) => `<li>${esc(p)}</li>`).join("")}</ul>` : ""}
    <div id="rma-box"><video id="rma-video" controls preload="metadata" src="${fileUrl(ab.video)}?v=${esc(ab.fingerprint)}" style="width:100%"></video>
      <div class="rma-strip" id="rma-strip" aria-label="Shots">${ab.shots.map((/** @type {any} */ x, i) => `<button class="rma-shot" data-rmat="${x.t0}" style="left:${x.t0 / total * 100}%;width:${(x.t1 - x.t0) / total * 100}%;background:${RMC_COLORS[i % RMC_COLORS.length]}" title="${esc(x.id)} · ${(x.t1 - x.t0).toFixed(2)} s">${(x.t1 - x.t0) / total > 0.012 ? esc(x.id) : ""}</button>`).join("")}
        ${notes.filter((/** @type {any} */ n) => !n.done).map((/** @type {any} */ n) => `<span class="rma-mark" style="left:${n.t / total * 100}%" title="${esc(n.shot)} · ${esc(n.text)}"></span>`).join("")}
        <span class="rma-head" id="rma-head"></span></div>
      <div class="row"><b id="rma-now"></b>${can ? `<button class="btn" id="rma-note-here">Note at this moment</button><span class="muted small">Pause where the timing is wrong, then write the note: it goes to the shot playing then.</span>` : ""}</div>
      ${wfPinHtml(pin, notes, "design/note-images", pin ? ` · ${wfTime(pin.t)} · ${esc(pin.shot || "")}` : "")}</div>
    <div class="hint muted small">One key frame per shot, held for the shot's exact length, with the voice and the temp music: check the pacing and the length before any motion is made.</div>`;
  const redrawHere = () => doneRmAnimatic(body, _s).then(() => rmanimBar(body));
  const box = /** @type {HTMLElement} */ (body.querySelector("#rma-box"));
  const vid = /** @type {HTMLVideoElement} */ (box.querySelector("#rma-video"));
  DONE.playing = null;
  const shotAt = (/** @type {number} */ t) => (ab.shots.find((/** @type {any} */ x) => t >= x.t0 && t < x.t1) || ab.shots[ab.shots.length - 1]);
  const head = /** @type {HTMLElement} */ (box.querySelector("#rma-head")), nowEl = /** @type {HTMLElement} */ (box.querySelector("#rma-now"));
  const tickUi = () => { const t = vid.currentTime || 0, x = shotAt(t); head.style.left = `${t / total * 100}%`;
    nowEl.textContent = `${wfTime(t)} · ${x.id} (${(t - x.t0).toFixed(2)} / ${(x.t1 - x.t0).toFixed(2)} s)`;
    box.querySelectorAll(".rma-shot").forEach((b) => b.classList.toggle("on", Number(/** @type {HTMLElement} */ (b).dataset.rmat) === x.t0)); };
  vid.addEventListener("timeupdate", tickUi); vid.addEventListener("seeked", tickUi); tickUi();
  if (pin) vid.addEventListener("loadedmetadata", () => { vid.currentTime = pin.t; }, { once: true });
  box.querySelectorAll("[data-rmat]").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = () => { vid.currentTime = Number(/** @type {HTMLElement} */ (el).dataset.rmat) + 0.01; }; });
  box.querySelectorAll("[data-wft]").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = () => { vid.currentTime = Number(/** @type {HTMLElement} */ (el).dataset.wft); vid.pause(); }; });
  const here = /** @type {HTMLButtonElement | null} */ (box.querySelector("#rma-note-here"));
  if (here) here.onclick = () => { vid.pause(); const t = Math.round(vid.currentTime * 100) / 100;
    DONE.rmaPin = { t, shot: shotAt(t).id, x: 50, y: 50, text: "", images: [] };
    redrawHere().then(() => /** @type {HTMLElement | null} */ (body.querySelector("#wf-pin-note"))?.focus()); };
  wfPinWire(box, "animatic", ab, () => DONE.rmaPin, (p) => { DONE.rmaPin = p; redrawHere(); },
    (text, imgs) => sendEdit("animatic", "rmanim-note-add", { t: DONE.rmaPin.t, x: 50, y: 50, text, images: imgs }, ab.notes_base || undefined), "rmanim-note-remove");
}
// ---------- Actions of a Remotion film on the workflow v2 (specs/076 R11): one shared way per repeated action ----------
/** @param {HTMLElement} body @param {any} _s */
async function doneRmActions(body, _s) {
  if (!RAIL.data || RAIL.data.rmactions === undefined) await railRefresh();
  const xb = RAIL.data && RAIL.data.rmactions;
  if (!xb || !(xb.actions || []).length) { body.innerHTML = `<p class="muted">${esc((xb && xb.error) || "No actions declared yet.")}</p>`; return; }
  const can = canEdit("actions");
  const a = xb.actions.find((/** @type {any} */ x) => x.id === DONE.rmxAct) || xb.actions.find((/** @type {any} */ x) => x.state !== "approved") || xb.actions[0];
  DONE.rmxAct = a.id;
  const pin = DONE.rmxPin && DONE.rmxPin.action === a.id ? DONE.rmxPin : null;
  const fi = pin ? pin.frame : Math.min(xb.frames - 1, Math.max(0, DONE.rmxFrame || 0));
  const notes = wfNotes(xb, "actions", a.id);
  body.innerHTML = `<div class="board-groups row" role="tablist" aria-label="Actions">${xb.actions.map((/** @type {any} */ x) =>
      `<button class="chipbtn${x.id === a.id ? " on" : ""}" data-rmxact="${esc(x.id)}" role="tab" aria-selected="${x.id === a.id}">${esc(x.label)} <span class="muted small">${x.shots.length}</span>${x.state === "approved" ? " ✓" : x.state === "stale" ? " ↻" : ""}${x.open_notes ? ' <span class="dot-note"></span>' : ""}</button>`).join("")}</div>
    <div class="row spread"><span><b>${esc(a.label)}</b> <span class="muted small">${esc(a.id)} · ${a.shots.length} shots · sample ${esc(a.sample || "")}</span> ${wfChip(a.state)}</span>
      ${can && a.state !== "approved" && a.flip ? `<button class="btn" id="rmx-approve" data-action="${esc(a.id)}" data-base="${esc(a.fingerprint)}" ${(a.problems || []).length ? `disabled title="${esc(a.problems.join("; "))}"` : ""}>Approve ${esc(a.label)}</button>` : ""}</div>
    <p class="small"><b>How:</b> ${a.how.map((/** @type {string} */ h) => `<code>${esc(h)}</code>`).join(" ")} <span class="muted">· approving it approves how it is done in every shot that has it</span></p>
    ${(a.problems || []).length ? `<ul class="fail small">${a.problems.map((/** @type {string} */ p) => `<li>${esc(p)}</li>`).join("")}</ul>` : ""}
    <div id="rmx-box">${a.flip ? `<div class="rmx-view">
        <figure class="rmx-big"><div id="rmx-frame" role="img" aria-label="${esc(a.label)}: frame ${fi + 1} of ${xb.frames}" style="background-image:url('${fileUrl(a.flip)}?v=${esc(a.fingerprint)}');background-size:${(100 * (xb.frames * 388 - 4) / 384).toFixed(3)}% 100%;background-position:${(100 * fi / (xb.frames - 1)).toFixed(3)}% 0"></div>
          <figcaption class="row spread small"><span><button class="btn small" id="rmx-prev" aria-label="Previous frame">←</button>
            <b>Frame ${fi + 1} / ${xb.frames}</b> of ${esc(a.sample)}
            <button class="btn small" id="rmx-next" aria-label="Next frame">→</button>
            <button class="btn small" id="rmx-play">${DONE.rmxPlay ? "Stop" : "Flip"}</button></span>
            <span class="muted">${can ? "Click the picture to write a note on this frame" : ""}</span></figcaption></figure>
        ${a.clip ? `<figure class="rmx-clip"><video controls loop preload="metadata" src="${fileUrl(a.clip)}?v=${esc(a.fingerprint)}"></video>
          <figcaption class="small muted">${esc(a.sample)} as it plays, with its voice</figcaption></figure>` : '<p class="muted small rmx-clip">No clip yet: Claude draws it with the flipbook.</p>'}</div>
      <div class="rmx-thumbs" role="tablist" aria-label="Frames">${Array.from({ length: xb.frames }, (_, i) =>
        `<button class="rmx-thumb${i === fi ? " on" : ""}" data-rmxf="${i}" role="tab" aria-selected="${i === fi}" aria-label="Frame ${i + 1}" style="background-image:url('${fileUrl(a.flip)}?v=${esc(a.fingerprint)}');background-size:${(100 * (xb.frames * 388 - 4) / 384).toFixed(3)}% 100%;background-position:${(100 * i / (xb.frames - 1)).toFixed(3)}% 0"></button>`).join("")}</div>` : '<p class="muted">Not drawn yet.</p>'}
      <p class="small"><b>Shots:</b> ${a.shots.map((/** @type {string} */ x) => esc(x)).join(", ")}</p>
      ${wfPinHtml(pin, notes, "design/note-images", pin ? ` · frame ${pin.frame + 1}` : "")}</div>`;
  const redrawHere = () => doneRmActions(body, _s).then(() => rmactBar(body));
  body.querySelectorAll("[data-rmxact]").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = () => { DONE.rmxAct = /** @type {HTMLElement} */ (el).dataset.rmxact; DONE.rmxPin = null; redrawHere(); }; });
  const frameEl = /** @type {HTMLElement | null} */ (body.querySelector("#rmx-frame"));
  const go = (/** @type {number} */ i) => { DONE.rmxFrame = (i + xb.frames) % xb.frames; if (DONE.rmxPin) DONE.rmxPin = null; redrawHere(); };
  body.querySelectorAll("[data-rmxf]").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = () => go(Number(/** @type {HTMLElement} */ (el).dataset.rmxf)); });
  const prevB = body.querySelector("#rmx-prev"), nextB = body.querySelector("#rmx-next"), playB = body.querySelector("#rmx-play");
  if (prevB) /** @type {HTMLElement} */ (prevB).onclick = () => go(fi - 1);
  if (nextB) /** @type {HTMLElement} */ (nextB).onclick = () => go(fi + 1);
  clearInterval(DONE.rmxTimer);
  if (playB) /** @type {HTMLElement} */ (playB).onclick = () => { DONE.rmxPlay = !DONE.rmxPlay; redrawHere(); };
  if (DONE.rmxPlay && frameEl && !pin) {          // flip through the frames like a flipbook, on this element only
    let i = fi;
    DONE.rmxTimer = setInterval(() => {
      if (!document.body.contains(frameEl)) { clearInterval(DONE.rmxTimer); return; }
      i = (i + 1) % xb.frames; DONE.rmxFrame = i;
      frameEl.style.backgroundPosition = `${(100 * i / (xb.frames - 1)).toFixed(3)}% 0`;
      body.querySelectorAll("[data-rmxf]").forEach((el, k) => el.classList.toggle("on", k === i));
    }, 450);
  }
  if (frameEl && can) frameEl.onclick = (e) => { const rc = frameEl.getBoundingClientRect();
    const x = Math.round((e.clientX - rc.left) / rc.width * 1000) / 10, y = Math.round((e.clientY - rc.top) / rc.height * 1000) / 10;
    DONE.rmxPlay = false;
    DONE.rmxPin = { action: a.id, frame: DONE.rmxFrame || fi, x, y, text: (DONE.rmxPin && DONE.rmxPin.text) || "", images: (DONE.rmxPin && DONE.rmxPin.images) || [] };
    redrawHere().then(() => /** @type {HTMLElement | null} */ (body.querySelector("#wf-pin-note"))?.focus()); };
  const ap = /** @type {HTMLButtonElement | null} */ (body.querySelector("#rmx-approve"));
  if (ap) ap.onclick = async () => {
    ap.disabled = true;
    try { const x = await sendEdit("actions", "rmact-approve", { action: ap.dataset.action, action_base: ap.dataset.base }, xb.notes_base || undefined); if (x.status !== "done") alert(editMsg(x)); else { DONE.follow = true; DONE.rmxAct = null; DONE.rmxPin = null; } }
    catch (err) { alert(/** @type {Error} */ (err).message); }
    wfRedraw();
  };
  wfPinWire(/** @type {HTMLElement} */ (body.querySelector("#rmx-box")), "actions", xb, () => DONE.rmxPin, (p) => { DONE.rmxPin = p; redrawHere(); },
    (text, imgs) => sendEdit("actions", "rmact-note-add", { action: a.id, frame: DONE.rmxPin.frame, x: DONE.rmxPin.x, y: DONE.rmxPin.y, text, images: imgs }, xb.notes_base || undefined), "rmact-note-remove");
}
/** Approve and "Send notes to Claude" for the Actions. @param {HTMLElement} body */
function rmactBar(body) {
  const xb = RAIL.data && RAIL.data.rmactions;
  if (!xb) return;
  const nNotes = Object.values((xb.notes && xb.notes.actions) || {}).reduce((/** @type {number} */ k, /** @type {any} */ v) => k + (v.notes || []).filter((/** @type {any} */ n) => !n.done).length, 0);
  rmRoundBar(body, "actions", "action", (xb.actions || []).map((/** @type {any} */ x) => ({ id: x.label, state: x.state })), nNotes);
  const bar = body.querySelector(".approve-bar"), r = pendingFor("actions");
  const ask = bar && /** @type {HTMLElement | null} */ (bar.querySelector("#ask-changes"));
  if (r && ask) {
    const b = document.createElement("button");
    b.className = "btn"; b.id = "actions-send"; b.disabled = !nNotes;
    b.textContent = nNotes ? `Send ${nNotes} note${nNotes === 1 ? "" : "s"} to Claude` : "Send notes to Claude";
    b.onclick = async () => {
      b.disabled = true;
      try { await post(`/reviews/${encodeURIComponent(r.id)}/decision`, { value: "revise", note: "" }); route(); }
      catch (err) { const m = /** @type {HTMLElement} */ (bar.querySelector("#approve-msg")); m.className = "fail small"; m.textContent = /** @type {Error} */ (err).message; b.disabled = false; }
    };
    ask.replaceWith(b);
  }
  wfStepBar(body);
}
/** The approve bar of a step reviewed in rounds (specs/076 R10/R11), with the server's rule (reviews._round).
 * @param {HTMLElement} body @param {string} pt @param {string} what @param {{id: string, state: string}[]} its @param {number} nNotes */
function rmRoundBar(body, pt, what, its, nNotes) {
  const rest = its.filter((x) => x.state === "waiting").map((x) => x.id);
  const any = its.some((x) => x.state === "approved" || x.state === "waiting");
  approveBar(body, pt, nNotes ? "Open notes: send them to Claude first." : !any ? `No ${what} was sent for review yet.` : "");
  const b = /** @type {HTMLButtonElement | null} */ (body.querySelector(".approve-bar #approve"));
  const why = /** @type {HTMLElement | null} */ (body.querySelector(".approve-bar #approve-why"));
  if (b && !b.disabled && rest.length) {
    const all = !its.some((x) => x.state === "approved");
    b.textContent = all ? `Approve all ${rest.length} ${what}s` : `Approve ${POINT_STEP[pt].toLowerCase()} (also ${rest.slice(0, 6).join(", ")}${rest.length > 6 ? ` and ${rest.length - 6} more` : ""})`;
    if (why) why.textContent = `This approves every ${what} waiting in this round (${rest.slice(0, 8).join(", ")}${rest.length > 8 ? " …" : ""}); you can still approve them one by one. Later ${what}s come in their own round.`;
  }
}
/** Approve and "Send notes to Claude" for the Animatic. @param {HTMLElement} body */
function rmanimBar(body) {
  const ab = RAIL.data && RAIL.data.rmanimatic;
  if (!ab) return;
  const nNotes = Object.values((ab.notes && ab.notes.shots) || {}).reduce((/** @type {number} */ k, /** @type {any} */ v) => k + (v.notes || []).filter((/** @type {any} */ n) => !n.done).length, 0);
  approveBar(body, "animatic", nNotes ? "Open notes: send them to Claude first." : (ab.problems || []).length ? ab.problems[0] : "");
  const bar = body.querySelector(".approve-bar"), r = pendingFor("animatic");
  const ask = bar && /** @type {HTMLElement | null} */ (bar.querySelector("#ask-changes"));
  if (r && ask) {
    const b = document.createElement("button");
    b.className = "btn"; b.id = "animatic-send"; b.disabled = !nNotes;
    b.textContent = nNotes ? `Send ${nNotes} note${nNotes === 1 ? "" : "s"} to Claude` : "Send notes to Claude";
    b.onclick = async () => {
      b.disabled = true;
      try { await post(`/reviews/${encodeURIComponent(r.id)}/decision`, { value: "revise", note: "" }); route(); }
      catch (err) { const m = /** @type {HTMLElement} */ (bar.querySelector("#approve-msg")); m.className = "fail small"; m.textContent = /** @type {Error} */ (err).message; b.disabled = false; }
    };
    ask.replaceWith(b);
  }
  wfStepBar(body);
}
/** Approve and "Send notes to Claude" for the Camera scenes. @param {HTMLElement} body */
function rmcamBar(body) {
  const cb = RAIL.data && RAIL.data.rmcamera;
  if (!cb) return;
  const nNotes = Object.values((cb.notes && cb.notes.scenes) || {}).reduce((/** @type {number} */ k, /** @type {any} */ v) => k + (v.notes || []).filter((/** @type {any} */ n) => !n.done).length, 0);
  // the same rule as the server (reviews._round): one scene approved by you, then "Approve camera" approves the other
  // scenes sent in this round; scenes of later parts (not drawn or not sent yet) come in their own round
  rmRoundBar(body, "camera", "scene", (cb.scenes || []).map((/** @type {any} */ x) => ({ id: x.id, state: x.state })), nNotes);
  const bar = body.querySelector(".approve-bar"), r = pendingFor("camera");
  const ask = bar && /** @type {HTMLElement | null} */ (bar.querySelector("#ask-changes"));
  if (r && ask) {
    const b = document.createElement("button");
    b.className = "btn"; b.id = "camera-send"; b.disabled = !nNotes;
    b.textContent = nNotes ? `Send ${nNotes} note${nNotes === 1 ? "" : "s"} to Claude` : "Send notes to Claude";
    b.onclick = async () => {
      b.disabled = true;
      try { await post(`/reviews/${encodeURIComponent(r.id)}/decision`, { value: "revise", note: "" }); route(); }
      catch (err) { const m = /** @type {HTMLElement} */ (bar.querySelector("#approve-msg")); m.className = "fail small"; m.textContent = /** @type {Error} */ (err).message; b.disabled = false; }
    };
    ask.replaceWith(b);
  }
  wfStepBar(body);
}
/** specs/083 FR-010/FR-011: who draws this Remotion film's video, who drew the last one, and a switch.
 * @param {any} rb RAIL.data.renderer @returns {string} */
function rendererLine(rb) {
  if (!rb) return "";
  const name = (/** @type {string} */ r) => r === "fframes" ? "fframes (fast, GPU)" : "Remotion (Chrome)";
  const l = rb.last;
  const last = l ? `Last video drawn by ${esc(l.path)}${l.gpu ? ` · ${esc(l.gpu)}` : ""}${l.encoder ? ` · ${esc(l.encoder)}` : ""}${l.draw_s ? ` · ${Math.round(l.draw_s / 60) || "<1"} min` : ""}` : "No video drawn yet";
  const other = rb.renderer === "fframes" ? "remotion" : "fframes";
  const open = !!DONE.job && !["done", "failed", "stopped"].includes(DONE.job.status)
    && (MODE !== "online" || ["waiting_review", "waiting_resume"].includes(DONE.job.status));   // edits run while it waits
  const can = open && (other === "remotion" || rb.fast_ready);
  return `<p class="small row" id="renderer-line"><span>Renderer: <b>${esc(name(rb.renderer))}</b>. <span class="muted">${last}.</span></span>
    ${can ? `<button class="chipbtn" id="renderer-switch" data-to="${other}" title="The next render draws the whole video again">Switch to ${esc(name(other))}</button>` : ""}
    ${other === "fframes" && !rb.fast_ready && rb.fast_message ? `<span class="hint">${esc(rb.fast_message)}</span>` : ""}
    <span id="renderer-msg" class="small" role="status"></span></p>`;
}
/** @param {HTMLElement} body */
function wireRenderer(body) {
  const b = /** @type {HTMLButtonElement | null} */ (body.querySelector("#renderer-switch"));
  if (!b) return;
  b.onclick = async () => {
    const to = b.dataset.to || "remotion";
    if (!confirm(`Switch to ${to}? The next render draws the whole video again (nothing is rendered now).`)) return;
    b.disabled = true;
    const m = /** @type {HTMLElement} */ (body.querySelector("#renderer-msg"));
    try {
      await post(`/jobs/${encodeURIComponent(DONE.job.id)}/actions`, { point: "shots", op: "renderer-set", args: { renderer: to }, base: RAIL.data.renderer.base });
      m.className = "ok small"; m.textContent = "Switched. The next render draws the whole video again.";
      await railRefresh(); route();
    } catch (err) { m.className = "fail small"; m.textContent = /** @type {Error} */ (err).message; b.disabled = false; }
  };
}
const videoBar = (/** @type {HTMLElement} */ body) => wfBar(body, "video");
async function doneVideo(body, _s) {
  if (!RAIL.data || RAIL.data.video === undefined) await railRefresh();
  const vb = RAIL.data && RAIL.data.video;
  if (!vb || !(vb.parts || []).length) { body.innerHTML = `<p class="muted">${esc((vb && vb.error) || "No part videos yet.")}</p>`; return; }
  const can = canEdit("video");
  const p = vb.parts.find((/** @type {any} */ x) => x.id === DONE.videoPart) || vb.parts.find((/** @type {any} */ x) => x.video && x.state !== "approved")
    || vb.parts.find((/** @type {any} */ x) => x.video) || vb.parts[0];
  DONE.videoPart = p.id;
  const prev = !!DONE.videoPrev && !!p.prev;
  const pin = DONE.videoPin && DONE.videoPin.part === p.id ? DONE.videoPin : null;
  const notes = wfNotes(vb, "parts", p.id);
  body.innerHTML = `${rendererLine(RAIL.data.renderer)}<div class="board-groups row" role="tablist" aria-label="Parts">${vb.parts.map((/** @type {any} */ x) => `<button class="chipbtn${x.id === p.id ? " on" : ""}" data-vpart="${esc(x.id)}" role="tab" aria-selected="${x.id === p.id}" title="${esc(x.title || "")} ${esc(x.state)}">
      ${esc(x.id)} <span class="muted small">${x.seconds} s</span> ${x.state === "approved" ? "✓" : x.state === "stale" || x.state === "must_run_again" ? "↻" : x.video ? "" : "∅"}${x.open_notes ? ' <span class="dot-note"></span>' : ""}</button>`).join("")}</div>
    <div class="row spread"><span><b>${esc(p.id)}</b> ${esc(p.title || "")} <span class="muted small">${esc(p.shots)} · ${p.seconds} s · Board ${esc(p.board_state)}</span> ${wfChip(p.state)}
      ${p.drawing ? `<span class="muted small">${esc(p.drawing)}</span>` : ""}
      ${(p.stale_shots || []).length ? `<span class="warnt small">changed since the video: ${esc(p.stale_shots.join(", "))}</span>` : ""}</span>
      <span class="row">${p.prev ? `<label class="small"><input type="checkbox" id="video-prev" ${prev ? "checked" : ""}> Watch the previous version</label>` : ""}
      ${can && p.video && p.state !== "approved" ? `<button class="btn" id="video-approve" data-part="${esc(p.id)}" data-base="${esc(p.fingerprint)}" ${p.open_notes ? 'disabled title="Open notes: send them to Claude first"' : ""}>Approve ${esc(p.id)}</button>` : ""}</span></div>
    ${p.video ? `<div id="video-box"><div class="video-wrap" style="position:relative"><video id="part-video" controls preload="metadata" src="${fileUrl(prev ? p.prev : p.video)}?v=${esc(p.rendered_at || "")}" style="width:100%"></video>
        ${pin ? `<span class="pin new" style="left:${pin.x}%;top:${pin.y}%">+</span>` : ""}</div>
      ${can ? `<div class="row"><button class="btn" id="video-note-here">Note at this moment</button><span class="muted small">Pause, press it, then click the picture to place the pin.</span></div>` : ""}
      ${wfPinHtml(pin, notes, "out/parts/note-images", pin ? ` · ${wfTime(pin.t)} of ${esc(p.id)}` : "")}</div>`
      : `<p class="muted">No video of ${esc(p.id)} yet${p.board_state !== "approved" ? ": its Board is not approved." : "."}</p>`}
    <div class="hint muted small">Watch each part with its sound, note a moment (the shot is found from the second), approve each part; "Send notes to Claude" fixes only the shots with notes and draws that part again (the previous copy is kept).</div>`;
  const redrawHere = () => doneVideo(body, _s).then(() => videoBar(body));
  wireRenderer(body);
  body.querySelectorAll("[data-vpart]").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = () => { DONE.videoPart = /** @type {HTMLElement} */ (el).dataset.vpart; DONE.videoPin = null; DONE.videoPrev = false; redrawHere(); }; });
  const pv = /** @type {HTMLInputElement | null} */ (body.querySelector("#video-prev"));
  if (pv) pv.onchange = () => { DONE.videoPrev = pv.checked; redrawHere(); };
  const ap = /** @type {HTMLButtonElement | null} */ (body.querySelector("#video-approve"));
  if (ap) ap.onclick = async () => {
    ap.disabled = true;
    try { const x = await sendEdit("video", "video-approve", { part: ap.dataset.part, part_base: ap.dataset.base }, vb.notes_base || undefined); if (x.status !== "done") alert(editMsg(x)); else { DONE.follow = true; DONE.videoPart = null; DONE.videoPin = null; DONE.videoPrev = false; } }
    catch (err) { alert(/** @type {Error} */ (err).message); }
    wfRedraw();
  };
  const box = /** @type {HTMLElement | null} */ (body.querySelector("#video-box"));
  if (!box) return;
  const vid = /** @type {HTMLVideoElement} */ (box.querySelector("#part-video"));
  DONE.playing = null;
  if (pin && vid) vid.addEventListener("loadedmetadata", () => { vid.currentTime = pin.t; }, { once: true });
  box.querySelectorAll("[data-wft]").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = () => { vid.currentTime = Number(/** @type {HTMLElement} */ (el).dataset.wft); vid.pause(); }; });
  const here = /** @type {HTMLButtonElement | null} */ (box.querySelector("#video-note-here"));
  if (here) here.onclick = () => {
    vid.pause();
    DONE.videoPin = { part: p.id, t: Math.round(vid.currentTime * 100) / 100, x: 50, y: 50, text: "", images: [], placing: true };
    redrawHere();
  };
  if (pin && pin.placing && vid) {
    vid.controls = false; vid.style.cursor = "crosshair";
    vid.onclick = (e) => {
      const rc = vid.getBoundingClientRect();
      Object.assign(DONE.videoPin, { x: Math.round((e.clientX - rc.left) / rc.width * 1000) / 10, y: Math.round((e.clientY - rc.top) / rc.height * 1000) / 10, placing: false });
      redrawHere();
    };
  }
  wfPinWire(box, "video", vb, () => DONE.videoPin, (q) => { DONE.videoPin = q; redrawHere(); },
    (text, imgs) => sendEdit("video", "video-note-add", { part: p.id, t: DONE.videoPin.t, x: DONE.videoPin.x, y: DONE.videoPin.y, text, images: imgs }, vb.notes_base || undefined), "video-note-remove");
}
/** specs/075: how a part of the Board stands. */
const PART_STATE = { approved: "approved", stale: "changed: approve again", waiting: "waiting for your review", ready: "not sent yet", not_reached: "no flipbooks yet" };
const PART_MARK = { approved: "✓", stale: "↻", waiting: "…", ready: "•", not_reached: "∅" };
/** The arrow-key handler of the open Board (one listener on the page, replaced on each draw). @type {((e: KeyboardEvent) => void) | null} */
let BOARD_KEYS = null;
document.addEventListener("keydown", (e) => { if (BOARD_KEYS) BOARD_KEYS(e); });
/** specs/073: a Remotion film's flipbooks as a playlist: one thumbnail per shot in a row that scrolls sideways, the open shot big above it.
 * @param {any} bb @param {(x: any) => string} badge @param {string} [cur] @param {boolean} [oneGroup] a single playlist: no group labels
 * @param {string} [gk] the field that groups the shots: "chapter", or "part" for a film in parts (specs/075) */
function flipList(bb, badge, cur, oneGroup = false, gk = "chapter") {
  let last = null, out = "";
  for (const x of bb.shots) {
    if (!oneGroup && x[gk] && x[gk] !== last) { out += `<h4 class="flip-ch">${esc(x[gk])}</h4>`; last = x[gk]; }
    out += `<figure class="shot flip${x.id === cur ? " on" : ""}" data-board="${esc(x.id)}" tabindex="0">
      ${x.still ? `<img src="${fileUrl(x.still)}" alt="Flipbook ${esc(x.id)}" loading="lazy">` : `<div class="shot-none muted">${esc(x.id)}</div>`}
      <figcaption title="${esc(x.line || "")}"><span class="row spread"><span><b>${esc(x.id)}</b> <span class="muted small">${x.len !== undefined ? `${Number(x.len).toFixed(1)} s` : ""}</span></span>
        <span>${badge(x)}${x.open_notes ? ` <span class="dot-note" title="${x.open_notes} open note${x.open_notes === 1 ? "" : "s"}"></span>` : ""}</span></span></figcaption></figure>`;
  }
  return `<div class="flip-list strip" aria-label="Shots">${out}</div>`;
}
/** A flipbook strip (n frames of 480 px, 4 px apart, a 22 px label row) seen one frame at a time, big, with ▶ to flip.
 * A click pins a note; pins keep the strip's coordinates (x, y in % of the whole strip), so Claude reads them as before.
 * @param {HTMLElement} body @param {any} s the open shot @param {any[]} notes open notes @param {any} pin the note being written */
function flipView(body, s, notes, pin) {
  const cv = /** @type {HTMLCanvasElement | null} */ (body.querySelector("#flip-canvas"));
  if (!cv || !s || !s.still) return;
  const img = new Image();
  img.src = fileUrl(s.still);
  img.onload = () => {
    const W = img.naturalWidth, H = img.naturalHeight, n = Math.max(1, Math.round((W + 4) / 484));
    const fw = (W - 4 * (n - 1)) / n, fh = n === 1 ? H : H - 22;
    cv.width = Math.round(fw); cv.height = Math.round(fh);
    const g = /** @type {CanvasRenderingContext2D} */ (cv.getContext("2d"));
    const btns = /** @type {HTMLElement} */ (body.querySelector("#flip-btns")), lab = /** @type {HTMLElement} */ (body.querySelector("#flip-lab"));
    btns.innerHTML = Array.from({ length: n }, (_, i) => `<button class="btn small" data-frame="${i}">${i + 1}</button>`).join("");
    let at = Math.min(DONE.flipFrame || 0, n - 1), timer = 0;
    const layer = /** @type {HTMLElement} */ (body.querySelector(".flip-pins"));
    const frameOf = (/** @type {number} */ x) => Math.min(n - 1, Math.floor((x / 100 * W) / (fw + 4)));
    const pins = () => { layer.innerHTML = ""; };       // the owner asked for no dots on the picture: the note box is enough
    const pinFrames = new Set(notes.map((nn) => frameOf(nn.x)));
    if (pin && pin.shot === s.id) at = frameOf(pin.x);
    const show = (/** @type {number} */ i) => {
      at = (i + n) % n; DONE.flipFrame = at;
      g.drawImage(img, at * (fw + 4), 0, fw, fh, 0, 0, cv.width, cv.height);
      btns.querySelectorAll("button").forEach((b, k) => b.classList.toggle("has-note", pinFrames.has(k)));
      pins();
      btns.querySelectorAll("button").forEach((b, k) => b.classList.toggle("accent", k === at));
      lab.textContent = `frame ${at + 1} / ${n}`;
    };
    const play = /** @type {HTMLButtonElement} */ (body.querySelector("#flip-play"));
    const stop = () => { if (timer) clearInterval(timer); timer = 0; play.textContent = "▶ Play"; };
    play.onclick = () => { if (timer) { stop(); return; } play.textContent = "❚❚ Pause"; timer = window.setInterval(() => { if (!cv.isConnected) { stop(); return; } show(at + 1); }, 350); };
    btns.onclick = (e) => { const b = /** @type {HTMLElement} */ (e.target).closest("[data-frame]"); if (b) { stop(); show(Number(b.getAttribute("data-frame"))); } };
    cv.onclick = (e) => {
      stop();
      if (!canEdit("board")) { show(at + 1); return; }
      const rc = cv.getBoundingClientRect();
      const fx = Math.min(1, Math.max(0, (e.clientX - rc.left) / rc.width)), fy = Math.min(1, Math.max(0, (e.clientY - rc.top) / rc.height));
      const x = (at * (fw + 4) + fx * fw) / W * 100, y = fy * fh / H * 100;
      const old = /** @type {HTMLTextAreaElement | null} */ (body.querySelector("#board-pin-note"));
      const was = DONE.boardPin && DONE.boardPin.shot === s.id ? DONE.boardPin.images || [] : [];
      DONE.boardPin = { shot: s.id, x: Math.round(x * 10) / 10, y: Math.round(y * 10) / 10, text: old ? old.value : "", images: was };
      DONE.drawn = {}; doneRefresh(true);
      setTimeout(() => /** @type {HTMLElement | null} */ (document.querySelector("#board-pin-note"))?.focus(), 50);
    };
    show(at);
  };
}
/** The approve bar of the Board: a blocking item, an unchecked shot or an open note blocks it. @param {HTMLElement} body */
function boardBar(body) {
  const bb = RAIL.data && RAIL.data.board;
  if (!bb || !bb.shots.length) return;
  const nNotes = bb.shots.reduce((/** @type {number} */ k, /** @type {any} */ s) => k + (s.open_notes || 0), 0);
  const other = (bb.problems || []).filter((/** @type {string} */ p) => !p.includes("open Board note"));
  // specs/076: a film on the full workflow approves its Board part by part; the review closes once the parts sent are approved
  const wfParts = RAIL.data && RAIL.data.workflow && (bb.parts || []).length ? bb.parts : null;
  const waiting = wfParts ? wfParts.filter((/** @type {any} */ p) => p.state === "waiting").map((/** @type {any} */ p) => p.id) : [];
  const blocked = wfParts ? (waiting.length ? `Approve ${waiting.join(", ")} first (Approve on each part).`
      : !wfParts.some((/** @type {any} */ p) => p.state === "approved") ? "Approve a part first." : nNotes ? "Open notes: send them to Claude first." : "")
    : other.length ? other[0] : nNotes ? "Open notes: send them to Claude first." : "";
  approveBar(body, "board", blocked);
  if (wfParts) { const ap = /** @type {HTMLElement | null} */ (body.querySelector(".approve-bar #approve")); if (ap) ap.textContent = "Approve board parts · go to Video"; }
  const bar = body.querySelector(".approve-bar"), r = pendingFor("board");
  const ask = bar && /** @type {HTMLElement | null} */ (bar.querySelector("#ask-changes"));
  if (r && ask) {
    const b = document.createElement("button");
    b.className = "btn"; b.id = "board-send"; b.disabled = !nNotes;
    b.textContent = nNotes ? `Send ${nNotes} note${nNotes === 1 ? "" : "s"} to Claude` : "Send notes to Claude";
    b.onclick = async () => {
      b.disabled = true;
      try { await post(`/reviews/${encodeURIComponent(r.id)}/decision`, { value: "revise", note: "" }); route(); }
      catch (err) { const m = /** @type {HTMLElement} */ (bar.querySelector("#approve-msg")); m.className = "fail small"; m.textContent = /** @type {Error} */ (err).message; b.disabled = false; }
    };
    ask.replaceWith(b);
  }
}
/** The approve bar of the Camera page: a missing still or an open note blocks it. @param {HTMLElement} body */
function cameraBar(body) {
  const cb = RAIL.data && RAIL.data.camera;
  if (!cb || !cb.shots.length) return;
  const nNotes = cb.shots.reduce((/** @type {number} */ k, /** @type {any} */ s) => k + (s.open_notes || 0), 0);
  const blocked = cb.missing.length ? `No still yet for ${cb.missing.join(", ")}.` : nNotes ? "Open notes: send them to Claude first." : "";
  approveBar(body, "camera", blocked);
  const bar = body.querySelector(".approve-bar"), r = pendingFor("camera");
  const ask = bar && /** @type {HTMLElement | null} */ (bar.querySelector("#ask-changes"));
  if (r && ask) {                                   // "Request changes…" becomes "Send N notes to Claude"
    const b = document.createElement("button");
    b.className = "btn"; b.id = "cam-send"; b.disabled = !nNotes;
    b.textContent = nNotes ? `Send ${nNotes} note${nNotes === 1 ? "" : "s"} to Claude` : "Send notes to Claude";
    b.onclick = async () => {
      b.disabled = true;
      try { await post(`/reviews/${encodeURIComponent(r.id)}/decision`, { value: "revise", note: "" }); route(); }
      catch (err) { const m = /** @type {HTMLElement} */ (bar.querySelector("#approve-msg")); m.className = "fail small"; m.textContent = /** @type {Error} */ (err).message; b.disabled = false; }
    };
    ask.replaceWith(b);
  }
  const lot = cb.notes && cb.notes.lot, cam = body.querySelector(".cam");
  if (lot && cam) {
    const p = document.createElement("p"); p.className = "notice small"; p.id = "cam-lot";
    p.textContent = `Claude is making new options for the shots with notes (${lot.notes.length} note${lot.notes.length === 1 ? "" : "s"}); notes you add now wait for the next round.`;
    cam.prepend(p);
  }
}

// ---------- the Sound panel of an After Effects film (specs/037 US3) ----------
/** m:ss.s @param {number} t */
const sndT = (t) => { const m = Math.floor(t / 60), x = t - 60 * m; return `${m}:${x.toFixed(1).padStart(4, "0")}`; };
const SND_STATE = { placed: ["ok", "Placed"], missing: ["warn", "Not found"], dropped: ["warn", "Dropped"], off: ["", "Off"] };
/** @type {HTMLAudioElement | null} */ let SND_PREVIEW = null;
/** @type {HTMLButtonElement | null} */ let SND_BTN = null;
/** Stop the library sound that is playing and put its button back to ▶. */
function sndStop() {
  if (SND_PREVIEW) { SND_PREVIEW.pause(); SND_PREVIEW = null; }
  if (SND_BTN) { SND_BTN.textContent = "▶"; SND_BTN.classList.remove("playing"); SND_BTN.setAttribute("aria-pressed", "false"); SND_BTN = null; }
}
/** Play one library sound (≤ 30 s); its button shows ■ while it plays, and a second click stops it.
 * @param {string} id @param {HTMLButtonElement} [btn] */
function sndPreview(id, btn) {
  const again = !!btn && btn === SND_BTN;
  sndStop();
  if (again) return;
  SND_PREVIEW = new Audio(`${API}/sound/preview/${encodeURIComponent(id)}`);
  if (btn) { SND_BTN = btn; btn.textContent = "■"; btn.classList.add("playing"); btn.setAttribute("aria-pressed", "true"); }
  SND_PREVIEW.onended = sndStop;
  SND_PREVIEW.onerror = sndStop;
  SND_PREVIEW.play().catch(sndStop);
}
/** The Sound panel: shots with their sounds, play a shot, change / move / level / remove a sound, add one, the shot's
 * sound switch, notes per shot and "Send N notes to Claude".
 * ctx: {media: url (video, or the mix), video: bool, cues: may change sounds, notes: may write notes,
 *       edit(op, args, base) → Promise<string> message, noteAdd(shot, text), noteDel(shot, id), msg}
 * @param {HTMLElement} host @param {any} sb @param {any} ctx */
function soundPanel(host, sb, ctx) {
  const box = document.createElement("div");
  box.className = "sound-panel"; box.id = "sound-panel";
  const placed = sb.shots.reduce((/** @type {number} */ a, /** @type {any} */ s) => a + s.cues.filter((/** @type {any} */ c) => c.state === "placed").length, 0);
  const nNotes = sb.shots.reduce((/** @type {number} */ a, /** @type {any} */ s) => a + (s.notes_open || 0), 0);
  const notes = (sb.notes && sb.notes.shots) || {};
  const lot = sb.notes && sb.notes.lot, failedLot = sb.notes && sb.notes.failed_lot;
  const T = sb.length || (sb.shots.length ? sb.shots[sb.shots.length - 1].t1 : 1) || 1;
  const pct = (/** @type {number} */ x) => `${(100 * x / T).toFixed(3)}%`;
  const strip = sb.shots.length ? `<div class="tl" role="img" aria-label="Shots, voice lines and sounds on one timeline">${sb.shots.map((/** @type {any} */ s) =>
      `<div class="sh" style="left:${pct(s.t0)};width:${pct(s.t1 - s.t0)}" title="${esc(s.id)} · ${(s.t1 - s.t0).toFixed(2)} s">${esc(s.id)}</div>`
      + (s.lines || []).map((/** @type {any} */ l) => `<div class="vo" style="left:${pct(l.at)};width:${pct(Math.max(0.05, l.end - l.at))}" title="${esc(l.id)}: ${esc(l.text || "")}"></div>`).join("")
      + (s.silences || []).map((/** @type {any} */ x) => x.at != null ? `<div class="sil" style="left:${pct(x.at)};width:${pct(x.len_s || 0.1)}" title="silence"></div>` : "").join("")
      + s.cues.filter((/** @type {any} */ c) => c.at != null).map((/** @type {any} */ c) =>
        `<div class="fx${c.state === "placed" ? "" : " warn"}" style="left:${pct(c.at)};width:${pct(Math.max(0.15, c.len_s || 0.3))}" title="${esc(s.id)} · ${esc(c.action)}${c.sound ? ` → ${esc(c.sound.name)}` : ""}">${esc(c.action)}</div>`).join("")).join("")}</div>` : "";
  const pic = ctx.picture && !ctx.video && ctx.media ? `<video class="sound-pic" id="snd-pic" muted playsinline preload="metadata" src="${ctx.picture}" aria-label="The Animatic draft, in time with the mix"></video>` : "";
  const impact = sb.impact && sb.impact.length ? `<p class="muted small sound-impact">If you change this: ${sb.impact.map((/** @type {string} */ x) => esc(x === "Render" ? "Final render" : x)).join(", ")} run again.</p>` : "";
  const media = ctx.media ? (ctx.video ? `<video class="sound-media" id="snd-media" preload="metadata" controls playsinline src="${ctx.media}"></video>`
    : `<audio class="sound-media" id="snd-media" preload="metadata" controls src="${ctx.media}"></audio>`) : `<p class="muted">No mix yet.</p>`;
  box.innerHTML = `<p class="section-title">Sound</p>
    ${facts([`${b(placed)} sound${placed === 1 ? "" : "s"} on ${b(sb.shots.length)} shots`, sb.missing ? `${b(sb.missing)} not found` : "",
      sb.dropped ? `${b(sb.dropped)} dropped` : "", sb.library ? `Library ${b(sb.library.entries)}${sb.scope === "cc0" ? " (CC0)" : ""}` : ""])}
    ${sb.error ? `<p class="notice warn small">${esc(sb.error)}</p>` : ""}
    ${lot ? `<p class="notice small" id="snd-lot">Claude is answering ${lot.notes.length} sound note${lot.notes.length === 1 ? "" : "s"}. Notes you add now wait for the next round.</p>` : ""}
    ${failedLot ? `<p class="notice warn small">The last round did not finish: ${esc(failedLot.error)}. The notes are still open: send them again.</p>` : ""}
    ${impact}${strip}${pic}${media}
    <p class="msg small" id="snd-msg" role="status">${esc(ctx.msg || "")}</p>
    <div class="sound-shots">${sb.shots.map((/** @type {any} */ s) => {
      const ns = notes[s.id] || [];
      const cueRows = s.cues.map((/** @type {any} */ c) => {
        const [k, l] = SND_STATE[c.state] || ["", c.state];
        const at = c.at != null ? `${(c.at - s.t0).toFixed(2)} s` : "—";
        const tools = ctx.cues && s.on ? `<span class="row sc-tools">
            ${c.alts && c.alts.length ? `<button class="btn small" data-alt="${esc(c.id)}">Change</button>` : ""}
            <button class="btn small" data-move="${esc(c.id)}" data-d="-2" title="2 frames earlier">−2f</button>
            <button class="btn small" data-move="${esc(c.id)}" data-d="2" title="2 frames later">+2f</button>
            <button class="btn small" data-gain="${esc(c.id)}" data-d="-3" title="3 dB quieter">−3 dB</button>
            <button class="btn small" data-gain="${esc(c.id)}" data-d="3" title="3 dB louder">+3 dB</button>
            <button class="btn small danger" data-rm="${esc(c.id)}">Remove</button></span>` : "";
        const alts = ctx.cues && c.alts && c.alts.length ? `<ul class="plain sound-alts" id="alts-${esc(c.id)}" hidden>${c.alts.map((/** @type {any} */ a) =>
          `<li class="row"><button class="btn small" data-pre="${esc(a.id)}" aria-label="Listen to ${esc(a.name)}">▶</button>
            <span>${esc(a.name)} <span class="muted small">${esc(a.credit || "")}</span></span>
            <button class="btn small" data-use="${esc(c.id)}" data-entry="${esc(a.id)}">Use</button></li>`).join("")}</ul>` : "";
        return `<li class="sound-cue" data-cue="${esc(c.id)}"><div class="row spread"><span><b>${esc(c.action)}</b>
            <span class="muted">→ ${c.sound ? esc(c.sound.name) : "nothing found"}</span>
            ${c.sound ? `<button class="btn small" data-pre="${esc(c.sound.id)}" aria-label="Listen">▶</button>` : ""}
            <span class="chip small ${k}">${esc(l)}</span> <span class="muted small">at ${at} · ${c.gain_db} dB${c.why ? ` · ${esc(c.why)}` : ""}</span></span>
            ${tools}</div>${alts}</li>`;
      }).join("");
      const noteRows = ns.map((/** @type {any} */ n) => `<li class="sound-note${n.done ? " done" : ""}">${n.done ? "✓ " : ""}${esc(n.text)}
          ${n.reply ? `<span class="muted small">↳ ${esc(n.reply)}</span>` : ""}
          ${ctx.notes && !n.done ? `<button class="btn small" data-ndel="${esc(n.id)}" data-shot="${esc(s.id)}">Delete</button>` : ""}</li>`).join("");
      return `<section class="sound-shot${s.on ? "" : " off"}" data-shot="${esc(s.id)}">
        <div class="row spread"><span><b>${esc(s.id)}</b> <span class="muted small">${sndT(s.t0)}–${sndT(s.t1)}</span>
          ${s.notes_open ? ` <span class="chip warn small">${s.notes_open} note${s.notes_open === 1 ? "" : "s"}</span>` : ""}</span>
          <span class="row">${ctx.media ? `<button class="btn small" data-play="${esc(s.id)}">▶ Play</button>` : ""}
          ${ctx.cues ? `<label class="small"><input type="checkbox" data-on="${esc(s.id)}" ${s.on ? "checked" : ""}> Sound effects</label>` : (s.on ? "" : `<span class="muted small">Sound effects off</span>`)}</span></div>
        ${cueRows ? `<ul class="plain sound-cues">${cueRows}</ul>` : `<p class="muted small">${s.on ? "No sound effects." : "Sound effects are off for this shot."}</p>`}
        ${ctx.cues && s.on ? `<details class="sound-add"><summary class="small">Add a sound</summary>
          <div class="row"><input data-f="action" placeholder="What happens (door slams)" maxlength="80">
          <input data-f="at" type="number" min="0" step="0.05" placeholder="s into the shot" aria-label="Seconds into the shot"></div>
          <div class="row"><input data-f="query" type="search" placeholder="Search the library (door slam)" maxlength="120" data-q="${esc(s.id)}">
          <button class="btn small" data-search="${esc(s.id)}">Search</button>
          <button class="btn small" data-add="${esc(s.id)}" title="Add the best match without listening">Add best match</button></div>
          <ul class="plain sound-hits" data-hits="${esc(s.id)}" aria-live="polite"></ul></details>` : ""}
        ${noteRows ? `<ul class="plain sound-notes">${noteRows}</ul>` : ""}
        ${ctx.notes ? `<div class="row sound-note-new"><input data-note="${esc(s.id)}" maxlength="2000" placeholder="A note on the sound of ${esc(s.id)}" aria-label="Note on ${esc(s.id)}">
          <button class="btn small" data-nadd="${esc(s.id)}">Add note</button></div>` : ""}
      </section>`;
    }).join("")}</div>`;
  host.append(box);
  const msg = /** @type {HTMLElement} */ (box.querySelector("#snd-msg"));
  const m = /** @type {HTMLMediaElement | null} */ (box.querySelector("#snd-media"));
  /** @type {number} */ let stopAt = -1;
  if (m) m.addEventListener("timeupdate", () => { if (stopAt >= 0 && m.currentTime >= stopAt) { m.pause(); stopAt = -1; } });
  /** @type {HTMLButtonElement | null} */ let shotBtn = null;           // the shot whose ▶ Play is playing
  const shotReset = () => { if (shotBtn) { shotBtn.textContent = "▶ Play"; shotBtn.classList.remove("playing"); shotBtn.setAttribute("aria-pressed", "false"); shotBtn = null; } };
  if (m) { m.addEventListener("pause", () => { shotReset(); stopAt = -1; }); m.addEventListener("ended", shotReset); }
  const pv = /** @type {HTMLVideoElement | null} */ (box.querySelector("#snd-pic"));
  if (m && pv) {                                       // the draft's picture follows the mix (no final render yet)
    const sync = () => { if (Math.abs(pv.currentTime - m.currentTime) > 0.15) pv.currentTime = m.currentTime; };
    m.addEventListener("play", () => { sync(); pv.play().catch(() => {}); });
    m.addEventListener("pause", () => pv.pause());
    m.addEventListener("seeked", sync);
    m.addEventListener("timeupdate", sync);
  }
  const run = async (/** @type {HTMLButtonElement} */ btn, /** @type {() => Promise<string>} */ fn) => {
    box.querySelectorAll("button, input").forEach((x) => { /** @type {HTMLButtonElement} */ (x).disabled = true; });
    btn.textContent = "…"; msg.className = "msg small"; msg.textContent = "Saving and mixing again…";
    try { msg.textContent = await fn(); } catch (err) { msg.className = "fail small"; msg.textContent = /** @type {Error} */ (err).message; }
  };
  const cue = (/** @type {string} */ id) => sb.shots.flatMap((/** @type {any} */ s) => s.cues).find((/** @type {any} */ c) => c.id === id);
  box.querySelectorAll("button").forEach((el) => {
    const bt = /** @type {HTMLButtonElement} */ (el), d = bt.dataset;
    if (d.play) bt.onclick = () => { const s = sb.shots.find((/** @type {any} */ x) => x.id === d.play); if (!m || !s) return;
      if (shotBtn === bt && !m.paused) { m.pause(); return; }
      sndStop(); m.pause(); m.currentTime = s.t0; stopAt = s.t1;
      m.play().then(() => { shotBtn = bt; bt.textContent = "■ Stop"; bt.classList.add("playing"); bt.setAttribute("aria-pressed", "true"); }).catch(() => {}); };
    else if (d.pre) bt.onclick = () => { if (m && !m.paused) m.pause(); sndPreview(/** @type {string} */ (d.pre), bt); };
    else if (d.search) bt.onclick = () => sndSearch(/** @type {string} */ (d.search));
    else if (d.alt) bt.onclick = () => { const ul = /** @type {HTMLElement} */ (box.querySelector(`#alts-${CSS.escape(d.alt || "")}`)); ul.hidden = !ul.hidden; };
    else if (d.use) bt.onclick = () => run(bt, () => ctx.edit("cue-set", { cue: d.use, entry: d.entry }, sb.plan_base));
    else if (d.move) bt.onclick = () => { const c = cue(/** @type {string} */ (d.move));
      run(bt, () => ctx.edit("cue-set", { cue: d.move, offset_f: ((c.anchor && c.anchor.offset_f) || 0) + Number(d.d) }, sb.plan_base)); };
    else if (d.gain) bt.onclick = () => { const c = cue(/** @type {string} */ (d.gain));
      run(bt, () => ctx.edit("cue-set", { cue: d.gain, gain_db: Number(c.gain_db) + Number(d.d) }, sb.plan_base)); };
    else if (d.rm) bt.onclick = () => { if (confirm(`Remove ${cue(/** @type {string} */ (d.rm)).action}?`)) run(bt, () => ctx.edit("cue-rm", { cue: d.rm }, sb.plan_base)); };
    else if (d.add) bt.onclick = () => { const row = /** @type {HTMLElement} */ (bt.closest(".sound-add"));
      const v = (/** @type {string} */ f) => /** @type {HTMLInputElement} */ (row.querySelector(`[data-f="${f}"]`)).value.trim();
      if (!v("query")) { msg.className = "fail small"; msg.textContent = "Say what to look for."; return; }
      run(bt, () => ctx.edit("cue-add", { shot: d.add, action: v("action") || v("query"), query: v("query"), ...(v("at") ? { at: v("at") } : {}) }, sb.plan_base)); };
    else if (d.nadd) bt.onclick = () => { const inp = /** @type {HTMLInputElement} */ (box.querySelector(`[data-note="${CSS.escape(d.nadd || "")}"]`));
      if (!inp.value.trim()) return; run(bt, () => ctx.noteAdd(d.nadd, inp.value.trim())); };
    else if (d.ndel) bt.onclick = () => run(bt, () => ctx.noteDel(d.shot, d.ndel));
  });
  /** "Add a sound": search the library, list the hits with ▶ and Use (specs/037). @param {string} shot */
  const sndSearch = async (shot) => {
    const sec = /** @type {HTMLElement} */ (box.querySelector(`.sound-shot[data-shot="${CSS.escape(shot)}"]`));
    const f = (/** @type {string} */ k) => /** @type {HTMLInputElement} */ (sec.querySelector(`[data-f="${k}"]`));
    const ul = /** @type {HTMLElement} */ (sec.querySelector("[data-hits]"));
    const q = f("query").value.trim();
    if (!q) { f("query").focus(); return; }
    ul.innerHTML = `<li class="muted small">Searching…</li>`;
    let hits;
    try { hits = (await get(`/sound/search?q=${encodeURIComponent(q)}`)).results; }
    catch (err) { ul.innerHTML = `<li class="fail small">${esc(/** @type {Error} */ (err).message)}</li>`; return; }
    if (!hits.length) { ul.innerHTML = `<li class="muted small">No sound found for “${esc(q)}”. Try other words (what it is, not what it means: “glass shatter”, not “bad news”).</li>`; return; }
    ul.innerHTML = hits.map((/** @type {any} */ h) => `<li class="row"><button class="btn small" data-hpre="${esc(h.id)}" aria-label="Listen to ${esc(h.name)}">▶</button>
      <span class="grow">${esc(h.name)} <span class="muted small">${[h.category, h.duration != null ? `${Number(h.duration).toFixed(1)} s` : "", h.source === "freesound" ? "Freesound CC0" : h.source].filter(Boolean).map(esc).join(" · ")}</span></span>
      <button class="btn small" data-huse="${esc(h.id)}">Use</button></li>`).join("");
    ul.querySelectorAll("button").forEach((el) => { const hb = /** @type {HTMLButtonElement} */ (el);
      if (hb.dataset.hpre) hb.onclick = () => { if (m && !m.paused) m.pause(); sndPreview(/** @type {string} */ (hb.dataset.hpre), hb); };
      else hb.onclick = () => { sndStop(); const at = f("at").value.trim();
        run(hb, () => ctx.edit("cue-add", { shot, action: f("action").value.trim() || q, query: q, entry: hb.dataset.huse, ...(at ? { at } : {}) }, sb.plan_base)); };
    });
  };
  box.querySelectorAll("input[data-q]").forEach((el) => { const i = /** @type {HTMLInputElement} */ (el);
    i.onkeydown = (e) => { if (e.key === "Enter") { e.preventDefault(); sndSearch(/** @type {string} */ (i.dataset.q)); } }; });
  box.querySelectorAll("input[data-on]").forEach((el) => { const i = /** @type {HTMLInputElement} */ (el);
    i.onchange = () => run(/** @type {any} */ ({ set textContent(_x) {} }), () => ctx.edit("shot-set", { shot: i.dataset.on, on: i.checked ? "yes" : "no" }, sb.plan_base)); });
  return { box, nNotes };
}

/** The job page: the Sound panel in the Mix tab of an AE film (edits through the job's actions). @param {HTMLElement} body */
function editSound(body) {
  const sb = RAIL.data.sound;
  const can = canEdit("mix");
  const ctx = { media: sb.video ? fileUrl(sb.video) : sb.mix ? fileUrl(sb.mix.url) : "", video: !!sb.video, picture: sb.draft ? animUrl(sb.draft) : "", cues: can, notes: can,
    msg: RAIL.msg.sound || "",
    /** @param {string} op @param {any} args @param {string} base */
    edit: async (op, args, base) => { const x = await sendEdit("mix", op, args, base); RAIL.msg.sound = editMsg(x); DONE.drawn = {}; doneRefresh(true); return RAIL.msg.sound; },
    /** @param {string} shot @param {string} text */
    noteAdd: async (shot, text) => ctx.edit("sound-note-add", { shot, text }, sb.notes_base),
    /** @param {string} shot @param {string} note */
    noteDel: async (shot, note) => ctx.edit("sound-note-delete", { shot, note }, sb.notes_base) };
  body.querySelectorAll("audio").forEach((x) => x.remove());          // the panel plays the film itself
  const { nNotes } = soundPanel(body, sb, ctx);
  approveBar(body, "mix", nNotes ? `${nNotes} sound note${nNotes === 1 ? "" : "s"} to send: Claude changes those shots' sounds, then you approve.` : "");
  const bar = body.querySelector(".approve-bar"), r = pendingFor("mix");
  const ask = bar && /** @type {HTMLElement | null} */ (bar.querySelector("#ask-changes"));
  if (ask && r && nNotes) {                          // "Request changes…" becomes "Send N notes to Claude"
    const send = document.createElement("button");
    send.className = "btn"; send.id = "send-sound-notes";
    send.textContent = `Send ${nNotes} note${nNotes === 1 ? "" : "s"} to Claude`;
    send.onclick = async () => {
      send.disabled = true;
      const msg = /** @type {HTMLElement} */ (/** @type {HTMLElement} */ (bar).querySelector("#approve-msg"));
      try { await post(`/reviews/${encodeURIComponent(r.id)}/decision`, { value: "revise", note: "" }); route(); }
      catch (err) { msg.className = "fail small"; msg.textContent = /** @type {Error} */ (err).message; send.disabled = false; }
    };
    ask.replaceWith(send);
  }
}

/** The film page of a finished AE film: the Sound panel with notes and "Send notes to Claude" (a fix job, target sound).
 * @param {string} name */
async function filmSound(name) {
  const slot = document.getElementById("sound-slot");
  if (!slot) return;
  const path = `/films/${encodeURIComponent(name)}`;
  let sb;
  try { sb = await get(`${path}/sound`); } catch { slot.remove(); return; }
  if (!sb) { slot.remove(); return; }
  slot.innerHTML = "";
  const again = async (/** @type {string} */ m) => { await filmSound(name); const x = document.getElementById("snd-msg"); if (x) x.textContent = m; return m; };
  const can = MODE === "online";
  const ctx = { media: sb.video ? `${API}${path}/video` : "", video: true, cues: false, notes: can,
    edit: async () => "",
    /** @param {string} shot @param {string} text */
    noteAdd: async (shot, text) => { await post(`${path}/sound/notes`, { shot, text, base: sb.notes_base }); return again("Note saved."); },
    /** @param {string} shot @param {string} note */
    noteDel: async (shot, note) => { await send("DELETE", `${path}/sound/notes/${encodeURIComponent(shot)}/${encodeURIComponent(note)}?base=${sb.notes_base}`); return again("Note deleted."); } };
  const { box, nNotes } = soundPanel(slot, sb, ctx);
  box.classList.add("panel");
  if (can && !(sb.notes && sb.notes.lot)) {
    const row = document.createElement("div"); row.className = "row done-actions";
    row.innerHTML = `<button class="primary" id="snd-fix" ${nNotes ? "" : "disabled"}>${nNotes ? `Send ${nNotes} note${nNotes === 1 ? "" : "s"} to Claude` : "Send notes to Claude"}</button>
      <span class="muted small">Claude changes only the sounds of the shots with notes, mixes again and answers each note.</span>`;
    box.append(row);
    /** @type {HTMLElement} */ (row.querySelector("#snd-fix")).onclick = async (e) => {
      const btn = /** @type {HTMLButtonElement} */ (e.currentTarget); btn.disabled = true;
      try { const r = await post(`${path}/sound/fix`, {}); await again(`Sent: job ${r.job}.`); }
      catch (err) { const x = document.getElementById("snd-msg"); if (x) { x.className = "fail small"; x.textContent = /** @type {Error} */ (err).message; } btn.disabled = false; }
    };
  }
}

// ---------- the Cast step of an After Effects film (specs/034) ----------
const CAST_GROUPS = [["turn", "Turnaround"], ["group", "Group"], ["expr", "Expressions"], ["pose", "Poses"], ["walk", "Walk loop"]];
const CAST_STATE = { new: ["acc", "New"], ready: ["acc", "Ready to review"], approved: ["ok", "Approved"], changed: ["warn", "Changed since approval"] };
const CAST_ROLE = { hero: "Hero", support: "Support", background: "Background" };
/** @param {any} c */
const castChip = (c) => { const [k, l] = c.state === "approved" && c.source !== "film" ? ["ok", "From the channel, approved"] : CAST_STATE[c.state] || ["", c.state]; return `<span class="chip ${k}">${esc(l)}</span>`
  + (c.notes_open ? ` <span class="chip warn">${c.notes_open} note${c.notes_open === 1 ? "" : "s"}</span>` : ""); };
/** @param {any} c @param {string} f @param {boolean} [prev] */
const castFile = (c, f, prev) => fileUrl(`cast/sheets/${c.id}${prev ? ".prev" : ""}/${f}`);
/** The open notes of one character, in order (numbered 1, 2, … on the page). @param {string} id */
const castNotes = (id) => {
  const n = RAIL.data && RAIL.data.cast && RAIL.data.cast.notes;
  return ((n && n.characters && n.characters[id] && n.characters[id].notes) || []).filter((/** @type {any} */ x) => !x.done);
};
// a picture is shown cropped (object-fit: cover); pins are stored in percent of the whole picture
/** @param {HTMLImageElement} img */
function coverBox(img) {
  const W = img.clientWidth, H = img.clientHeight, nw = img.naturalWidth || W, nh = img.naturalHeight || H;
  const s = Math.max(W / nw, H / nh);
  return { W, H, dw: nw * s, dh: nh * s, ox: (nw * s - W) / 2, oy: (nh * s - H) / 2 };
}
/** element % → picture % @param {HTMLImageElement} img @param {number} ex @param {number} ey */
function toPicture(img, ex, ey) {
  const k = coverBox(img);
  return [Math.min(100, Math.max(0, ((ex / 100) * k.W + k.ox) / k.dw * 100)), Math.min(100, Math.max(0, ((ey / 100) * k.H + k.oy) / k.dh * 100))];
}
/** picture % → element % (null when cropped away) @param {HTMLImageElement} img @param {number} x @param {number} y */
function toElement(img, x, y) {
  const k = coverBox(img);
  const ex = ((x / 100) * k.dw - k.ox) / k.W * 100, ey = ((y / 100) * k.dh - k.oy) / k.H * 100;
  return ex < 0 || ex > 100 || ey < 0 || ey > 100 ? null : [ex, ey];
}
/** Pins of the open notes on one picture. @param {string} id @param {string} key @param {any} [extra] a pin being placed */
function castPins(id, key, extra) {
  const pins = castNotes(id).map((/** @type {any} */ n, /** @type {number} */ i) => n.frame === key && n.x != null
    ? `<i class="pin" data-x="${n.x}" data-y="${n.y}">${i + 1}</i>` : "").join("");
  return pins + (extra ? `<i class="pin new" data-x="${extra.x}" data-y="${extra.y}">${castNotes(id).length + 1}</i>` : "");
}
/** Place the pins of a box (data-x/y in picture %) on its image. @param {HTMLElement} root */
function placePins(root) {
  root.querySelectorAll(".imgwrap").forEach((w) => {
    const img = /** @type {HTMLImageElement | null} */ (w.querySelector("img"));
    if (!img) return;
    const put = () => w.querySelectorAll(".pin").forEach((p) => {
      const el = /** @type {HTMLElement} */ (p);
      const big = w.classList.contains("big");
      const at = big ? [Number(el.dataset.x), Number(el.dataset.y)] : toElement(img, Number(el.dataset.x), Number(el.dataset.y));
      el.hidden = !at;
      if (at) { el.style.left = `${at[0]}%`; el.style.top = `${at[1]}%`; }
    });
    if (img.complete) put(); else img.addEventListener("load", put, { once: true });
  });
}
/** Send one cast note edit on the notes' base. @param {string} op @param {any} args */
async function castNoteEdit(op, args) {
  const a = await post(`/jobs/${encodeURIComponent(DONE.job.id)}/actions`, { point: "cast", op, args, base: RAIL.data.cast.notes_base || undefined });
  for (let i = 0; i < 600; i++) {
    await new Promise((r) => setTimeout(r, i < 20 ? 250 : 1000));
    const x = await get(`/jobs/${encodeURIComponent(DONE.job.id)}/actions/${a.id}`);
    if (!["queued", "running"].includes(x.status)) { await railRefresh(); return x; }
  }
  throw new Error("The edit is taking long; its result will show in the log.");
}

/** A voice setting in words (specs/036). @param {any} st */
function voiceText(st) {
  if (!st) return "no voice yet";
  const who = st.mode === "narrator" ? "the narrator plays it" : String(st.voice || "?").replace(/^kokoro:/, "");
  const p = Number(st.pitch || 0), sp = Number(st.speed || 1);
  return who + (p ? ` · pitch ${p > 0 ? "+" : ""}${p}` : "") + (sp !== 1 ? ` · speed ${sp}` : "");
}

/** The Voice part of the Cast panel (specs/036 T033): Claude's choices with a reason and the real line to listen to,
 * another voice of either provider, pitch and speed when the narrator plays it. @param {any} c @param {boolean} can */
function castVoiceBox(c, can) {
  if (c.kind === "group" || !(c.speaks || c.voice || (c.voice_options || []).length)) return "";
  const v = RAIL.data || {};
  const opts = (c.voice_options || []).map((/** @type {any} */ o, /** @type {number} */ i) => `<li>
      <span><b>${i + 1}. ${esc(voiceText(o.setting))}</b> <span class="muted small">${esc(o.why || "")}</span>
      ${o.sample ? `<br><audio controls preload="none" src="${fileUrl(`cast/${o.sample}`)}" aria-label="Listen to choice ${i + 1}"></audio>` : `<br><small class="muted">No sample yet (Claude reads one with <code>voice cast … sample</code>).</small>`}</span>
      ${can ? `<button class="btn small" data-vopt="${i + 1}">Use this voice</button>` : ""}</li>`).join("");
  const cur = c.voice || {};
  const need = c.speaks && !c.voice ? `<p class="small warn">${esc(c.name || c.id)} speaks ${c.speaks} line${c.speaks === 1 ? "" : "s"}: choose a voice before approving.</p>` : "";
  return `<div class="cast-voice"><h3>Voice</h3>
    <p class="small">Now: <b>${esc(voiceText(c.voice))}</b>${c.speaks ? ` <span class="muted">· ${c.speaks} line${c.speaks === 1 ? "" : "s"}</span>` : ""}</p>${need}
    ${opts ? `<ul class="voice-opts">${opts}</ul>` : ""}
    ${can ? `<details class="voice-other"><summary class="small">Another voice</summary><div class="row">
      <select id="cv-mode" aria-label="Who plays it"><option value="own"${cur.mode !== "narrator" ? " selected" : ""}>Own voice</option><option value="narrator"${cur.mode === "narrator" ? " selected" : ""}>The narrator plays it</option></select>
      <select id="cv-voice" aria-label="Voice">${voiceOptions(v, cur.voice || "")}</select>${LISTEN_BTN}
      <label class="small">Pitch <input id="cv-pitch" type="number" min="-6" max="6" step="0.5" value="${Number(cur.pitch || 0)}" style="width:5em"></label>
      <label class="small">Speed <input id="cv-speed" type="number" min="0.7" max="1.3" step="0.05" value="${Number(cur.speed || 1)}" style="width:5em"></label>
      <button class="btn small" id="cv-save">Save voice</button></div></details>` : ""}
    <p class="small fail" id="cv-msg" role="status"></p></div>`;
}

/** @param {HTMLElement} body @param {any} c @param {() => void} redraw */
function castVoiceWire(body, c, redraw) {
  const msg = body.querySelector("#cv-msg");
  const send = async (/** @type {any} */ args) => {
    try {
      const x = await sendEdit("cast", "cast-voice", { character: c.id, ...args });
      if (x.status !== "done" || x.result.code) { if (msg) msg.textContent = editMsg(x); return; }
      redraw();
    } catch (e) { if (msg) msg.textContent = /** @type {Error} */ (e).message; }
  };
  const rows = (RAIL.data && RAIL.data.voice_rows) || [];
  const clonedOk = (/** @type {string} */ id) => {          // the first time a cloned voice is used: confirm the right
    const r = rows.find((/** @type {any} */ x) => x.id === id);
    if (!r || !r.cloned || (c.voice && c.voice.voice === id && c.voice.cloned_ok)) return {};
    return confirm("This is a cloned voice. Confirm you have the right to use this person's voice in the film.") ? { cloned_ok: 1 } : null;
  };
  body.querySelectorAll("[data-vopt]").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = () => {
    const n = Number(/** @type {HTMLElement} */ (el).dataset.vopt), o = (c.voice_options || [])[n - 1] || {};
    const ok = clonedOk((o.setting || {}).voice || "");
    if (ok) send({ option: n, ...ok });
  }; });
  const save = /** @type {HTMLButtonElement | null} */ (body.querySelector("#cv-save"));
  if (save) save.onclick = () => {
    const mode = field("cv-mode").value, voice = field("cv-voice").value;
    const ok = mode === "own" ? clonedOk(voice) : {};
    if (ok) send({ mode, ...(mode === "own" ? { voice } : {}), pitch: field("cv-pitch").value, speed: field("cv-speed").value, ...ok });
  };
}

/** @param {HTMLElement} body @param {any} s */
function doneCast(body, s) {
  const cb = RAIL.data && RAIL.data.cast;
  if (!cb) { body.innerHTML = `<p class="muted">This film has no cast review.</p>`; return; }
  if (cb.error) { body.innerHTML = `<p class="fail">cast/cast.json cannot be read: ${esc(cb.error)}</p>`; return; }
  const chars = cb.characters;
  if (!chars.length) { body.innerHTML = `<p class="muted">No characters in this film${cb.skip ? ` (${esc(cb.skip)})` : ""}.</p>`; return; }
  if (!DONE.castWho || !chars.some((/** @type {any} */ c) => c.id === DONE.castWho)) DONE.castWho = chars[0].id;
  const c = chars.find((/** @type {any} */ x) => x.id === DONE.castWho);
  const can = canEdit("cast");
  const pin = DONE.castPin && DONE.castPin.who === c.id ? DONE.castPin : null;
  const notes = castNotes(c.id);
  const thumb = (/** @type {any} */ x) => {
    const f = x.sheet && x.sheet.frames.find((/** @type {any} */ r) => r.file && r.file.endsWith(".jpg"));
    return f ? `<img src="${castFile(x, f.file)}" alt="" loading="lazy">` : `<span class="cast-noimg" aria-hidden="true"></span>`;
  };
  const list = chars.map((/** @type {any} */ x) => `<button role="tab" aria-selected="${x.id === c.id}" data-who="${esc(x.id)}">${thumb(x)}
      <span><b>${esc(x.name || x.id)}</b><small class="muted">${esc(CAST_ROLE[x.role] || x.role || "")}${x.kind === "group" ? ` · group of ${(x.members || []).length}` : ""}</small><br>${castChip(x)}</span></button>`).join("");
  const frames = (c.sheet && c.sheet.frames) || [];
  const noted = (/** @type {string} */ k) => notes.some((/** @type {any} */ n) => n.frame === k);
  const tile = (/** @type {any} */ f) => {
    if (!f.file) {
      const asked = notes.some((/** @type {any} */ n) => n.kind === "view" && n.frame === f.key);
      return `<div class="fr missing ${asked ? "noted" : ""}"><b>${esc(f.label)}</b><span>${asked ? "Requested: Claude will draw it" : "No picture yet"}</span>
        ${f.missing_reason && !asked ? `<small class="muted">${esc(f.missing_reason)}</small>` : ""}
        ${can ? `<button class="btn small" data-ask="${esc(f.key)}">${asked ? "Undo" : "Request this view"}</button>` : ""}</div>`;
    }
    const tall = f.group === "pose" || f.group === "walk";
    const cls = `fr ${tall ? "tall" : ""} ${f.group === "group" ? "wide" : ""} ${noted(f.key) ? "noted" : ""} ${pin && pin.frame === f.key ? "sel" : ""}`;
    const cap = `<figcaption>${esc(f.label)}${f.para ? ` <span class="muted">${esc(f.para)}</span>` : ""}</figcaption>`;
    if (f.file.endsWith(".mp4")) return `<figure class="${cls}"><video src="${castFile(c, f.file)}" autoplay muted loop playsinline aria-label="${esc(f.label)}"></video>${cap}</figure>`;
    return `<figure class="${cls}"><span class="imgwrap" ${can ? `data-pick="${esc(f.key)}" data-file="${esc(f.file)}" role="button" tabindex="0" aria-label="Pin a note on ${esc(f.label)}"` : ""}>
      <img src="${castFile(c, f.file)}" alt="${esc(f.label)}" loading="lazy">${castPins(c.id, f.key)}</span>${cap}</figure>`;
  };
  const pinbox = () => pin ? `<div class="pinbox"><div class="imgwrap big" data-repin><img src="${castFile(c, pin.file)}" alt="${esc(pin.label)}, larger">${castPins(c.id, pin.frame, pin)}</div>
      <div class="form"><p><b>Note ${notes.length + 1} on ${esc(pin.label)}</b> · ${esc(c.name || c.id)}</p>
        <p class="muted small">Click the big picture to move the pin.</p>
        <textarea id="pin-note" maxlength="2000" placeholder="e.g. Hair: bigger curls that fall over the forehead" aria-label="Note text">${esc(pin.text || "")}</textarea>
        <div class="row"><button class="primary small" id="pin-save">Add note</button><button class="btn small" id="pin-cancel">Cancel</button></div>
        <p class="small fail" id="pin-msg" role="status"></p></div></div>` : "";
  const groups = CAST_GROUPS.map(([g, l]) => {
    const fs = frames.filter((/** @type {any} */ f) => f.group === g);
    return fs.length ? `<h3>${esc(l)}</h3><div class="frames">${fs.map(tile).join("")}${pin && fs.some((/** @type {any} */ f) => f.key === pin.frame) ? pinbox() : ""}</div>` : "";
  }).join("");
  const paras = [...new Set([...(c.needs?.expressions || []), ...(c.needs?.poses || [])].map((/** @type {any} */ r) => r.para).filter(Boolean))];
  const look = (c.palette || []).map((/** @type {any} */ [k, h]) => `<dt>${esc(k)}</dt><dd><span class="sw" style="background:${esc(h)}"></span><span class="muted num">${esc(h)}</span></dd>`).join("");
  const done = chars.filter((/** @type {any} */ x) => x.state === "approved").length;
  const errs = (cb.errors || []).filter((/** @type {any} */ e) => !e.character || e.character === c.id);
  const label = (/** @type {any} */ n) => !n.frame ? "Whole character" : (frames.find((/** @type {any} */ f) => f.key === n.frame) || {}).label || n.frame;
  const noteList = notes.length ? `<ul class="cast-notes">${notes.map((/** @type {any} */ n, /** @type {number} */ i) => `<li><b>${i + 1} · ${esc(label(n))}${n.kind === "view" ? " (draw it)" : ""}</b>
      <span class="row spread"><span>${esc(n.text)}${n.reply ? `<br><small class="muted">Claude: ${esc(n.reply)}</small>` : ""}</span>
      ${can ? `<button class="btn small" data-del="${esc(n.id)}" aria-label="Delete note ${i + 1}">✕ Delete</button>` : ""}</span></li>`).join("")}</ul>` : "";
  const lastIds = (cb.notes && cb.notes.last_lot && cb.notes.last_lot.notes) || [];      // the round just redrawn (FR-011)
  const last = (((cb.notes && cb.notes.characters && cb.notes.characters[c.id]) || {}).notes || []).filter((/** @type {any} */ n) => n.done && lastIds.includes(n.id));
  const lastList = last.length ? `<details class="cast-last" open><summary class="small">Last round: ${last.length} note${last.length === 1 ? "" : "s"} answered</summary><ul class="cast-notes">${last.map((/** @type {any} */ n) => `<li class="done"><b>✓ ${esc(label(n))}</b>
      <span>${esc(n.text)}<br><small class="muted">Claude: ${esc(n.reply || "no answer")}</small></span></li>`).join("")}</ul></details>` : "";
  body.innerHTML = facts([`${b(chars.length)} character${chars.length === 1 ? "" : "s"}`, `${b(done)} approved`,
      chars.some((/** @type {any} */ x) => x.source !== "film") ? `${b(chars.filter((/** @type {any} */ x) => x.source !== "film").length)} from the channel's cast` : ""])
    + `<div class="cast-split"><div class="cast">
      <div class="who" role="tablist" aria-label="Characters">${list}</div>
      <div class="cast-sheet">
        <div class="sheet-head"><div><h2>${esc(c.name || c.id)}</h2><p class="muted small">${esc(CAST_ROLE[c.role] || "")} · ${esc(c.source === "film" ? "new in this film" : c.source)} · rig ${esc(c.rig)}</p></div>
          <div class="row" id="cast-who-act">${castChip(c)}</div></div>
        ${errs.length ? `<ul class="fail small">${errs.map((/** @type {any} */ e) => `<li>${esc(e.code)}: ${esc(e.message)}</li>`).join("")}</ul>` : ""}
        ${c.sheet ? (can ? `<p class="hint small muted"><i class="pin">1</i> Click the exact spot on any picture (the hair, a hand, the hat) to pin a note there.</p>` : "") + groups
          : `<div class="fr missing wide"><b>No cast sheet yet</b><span>Claude draws it in After Effects. If it does not come, After Effects or its bridge is not ready: open After Effects (desktop app tray → After Effects… → Test), then ask Claude to run <code>ae sheet</code> again.</span></div>`}
        ${look ? `<h3>Look</h3><dl class="spec">${look}${paras.length ? `<dt>Used in</dt><dd>${paras.map((p) => cb.passages?.[p] ? `<details class="passage"><summary>${esc(p)}</summary><p class="small">${esc(cb.passages[p])}</p></details>` : esc(p)).join(" ")}</dd>` : ""}</dl>` : ""}
        ${castVoiceBox(c, can)}
        ${c.has_prev ? `<p class="muted small">The sheet before the last redraw is kept: <a href="${castFile(c, "sheet.json", true)}" target="_blank" rel="noopener">previous sheet</a>.</p>` : ""}
        ${can || notes.length ? `<div class="notebox"><p><b>Notes for ${esc(c.name || c.id)}</b> <span class="muted small">· pinned notes appear here; write below for a note about the whole character</span></p>
          ${noteList}${lastList}
          ${can ? `<textarea id="cast-note" maxlength="2000" placeholder="e.g. Make him a bit taller than the hero" aria-label="Note for the whole character"></textarea>
          <div class="row spread"><span class="muted small">"Send notes to Claude" sends every note at once. Claude redraws only the characters with notes.</span>
            <button class="btn small" id="cast-note-add">Add note</button></div><p class="small fail" id="cast-note-msg" role="status"></p>` : ""}</div>` : ""}
      </div></div>
      <aside class="how"><strong>How it works</strong><ol>
        <li>Claude reads the script and lists the film's characters.</li>
        <li>After Effects draws each one: three views, the expressions and poses the script needs, a walk loop.</li>
        <li>Pin notes on the pictures, then send them to Claude: only the characters with notes are drawn again.</li>
        <li>Approve each character, or the whole cast at once. The voice is made only after that.</li>
        <li>Approved characters can be saved to the channel's cast, so the next film uses them without a new review.</li></ol></aside></div>`;
  placePins(body);
  const redraw = () => { doneCast(body, s); castBar(body); };
  castVoiceWire(body, c, redraw);
  body.querySelectorAll(".who [data-who]").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = () => {
    DONE.castWho = /** @type {HTMLElement} */ (el).dataset.who; DONE.castPin = null; redraw();
  }; });
  body.querySelectorAll("[data-pick]").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = (e) => {
    const w = /** @type {HTMLElement} */ (el), img = /** @type {HTMLImageElement} */ (w.querySelector("img")), r = img.getBoundingClientRect();
    const [x, y] = toPicture(img, ((e.clientX - r.left) / r.width) * 100, ((e.clientY - r.top) / r.height) * 100);
    const f = frames.find((/** @type {any} */ q) => q.key === w.dataset.pick);
    DONE.castPin = { who: c.id, frame: w.dataset.pick, file: w.dataset.file, label: f ? f.label : w.dataset.pick,
      x: Math.round(x * 10) / 10, y: Math.round(y * 10) / 10, text: pin ? /** @type {HTMLTextAreaElement} */ (body.querySelector("#pin-note"))?.value : "" };
    redraw();
    /** @type {HTMLElement | null} */ (body.querySelector("#pin-note"))?.focus();
  }; });
  const big = /** @type {HTMLElement | null} */ (body.querySelector("[data-repin]"));
  if (big) big.onclick = (e) => {
    const r = /** @type {HTMLElement} */ (big.querySelector("img")).getBoundingClientRect();
    DONE.castPin.x = Math.round(Math.min(100, Math.max(0, ((e.clientX - r.left) / r.width) * 100)) * 10) / 10;
    DONE.castPin.y = Math.round(Math.min(100, Math.max(0, ((e.clientY - r.top) / r.height) * 100)) * 10) / 10;
    DONE.castPin.text = /** @type {HTMLTextAreaElement} */ (body.querySelector("#pin-note")).value;
    redraw();
  };
  const cancel = body.querySelector("#pin-cancel");
  if (cancel) /** @type {HTMLElement} */ (cancel).onclick = () => { DONE.castPin = null; redraw(); };
  const save = /** @type {HTMLButtonElement | null} */ (body.querySelector("#pin-save"));
  if (save) save.onclick = async () => {
    const text = /** @type {HTMLTextAreaElement} */ (body.querySelector("#pin-note")).value.trim();
    const m = /** @type {HTMLElement} */ (body.querySelector("#pin-msg"));
    if (!text) { m.textContent = "Write what should change."; return; }
    save.disabled = true;
    try {
      const x = await castNoteEdit("cast-note-add", { character: c.id, kind: "note", frame: pin.frame, x: pin.x, y: pin.y, text });
      if (x.status !== "done") { m.textContent = editMsg(x); save.disabled = false; return; }
      DONE.castPin = null; redraw();
    } catch (err) { m.textContent = /** @type {Error} */ (err).message; save.disabled = false; }
  };
  const add = /** @type {HTMLButtonElement | null} */ (body.querySelector("#cast-note-add"));
  if (add) add.onclick = async () => {
    const text = /** @type {HTMLTextAreaElement} */ (body.querySelector("#cast-note")).value.trim();
    const m = /** @type {HTMLElement} */ (body.querySelector("#cast-note-msg"));
    if (!text) { m.textContent = "Write the note first."; return; }
    add.disabled = true;
    try { const x = await castNoteEdit("cast-note-add", { character: c.id, kind: "note", text }); if (x.status !== "done") m.textContent = editMsg(x); else redraw(); }
    catch (err) { m.textContent = /** @type {Error} */ (err).message; }
    add.disabled = false;
  };
  body.querySelectorAll("[data-del]").forEach((el) => { /** @type {HTMLButtonElement} */ (el).onclick = async () => {
    /** @type {HTMLButtonElement} */ (el).disabled = true;
    try { const x = await castNoteEdit("cast-note-delete", { character: c.id, note: /** @type {HTMLElement} */ (el).dataset.del }); if (x.status !== "done") alert(editMsg(x)); }
    catch (err) { alert(/** @type {Error} */ (err).message); }
    redraw();
  }; });
  body.querySelectorAll("[data-ask]").forEach((el) => { /** @type {HTMLButtonElement} */ (el).onclick = async (e) => {
    e.stopPropagation();
    /** @type {HTMLButtonElement} */ (el).disabled = true;
    try { const x = await castNoteEdit("cast-view-toggle", { character: c.id, frame: /** @type {HTMLElement} */ (el).dataset.ask }); if (x.status !== "done") alert(editMsg(x)); }
    catch (err) { alert(/** @type {Error} */ (err).message); }
    redraw();
  }; });
}
/** The approve part of the Cast step: one character, the whole cast, send the notes, save to the channel's cast. @param {HTMLElement} body */
function castBar(body) {
  const cb = RAIL.data && RAIL.data.cast;
  if (!cb || !cb.characters || !cb.characters.length) return;
  const c = cb.characters.find((/** @type {any} */ x) => x.id === DONE.castWho);
  const can = canEdit("cast");
  const act = body.querySelector("#cast-who-act");
  if (act && c && can && c.state !== "approved") {
    const btn = document.createElement("button");
    btn.className = "btn small"; btn.textContent = `Approve ${(c.name || c.id).split(" ")[0]}`;
    btn.disabled = !c.sheet || c.notes_open > 0;
    btn.title = !c.sheet ? "No cast sheet yet" : c.notes_open ? "Send or delete the open notes first" : "";
    btn.onclick = async () => {
      btn.disabled = true; btn.textContent = "Approving…";
      try { const x = await sendEdit("cast", "cast-approve", { character: c.id }); if (x.status !== "done" || x.result.code) alert(editMsg(x)); }
      catch (err) { alert(/** @type {Error} */ (err).message); }
      DONE.drawn = {}; doneRefresh(true);
    };
    act.append(btn);
  }
  const missing = cb.characters.filter((/** @type {any} */ x) => !x.sheet).map((/** @type {any} */ x) => x.name || x.id);
  const nNotes = cb.characters.reduce((/** @type {number} */ a, /** @type {any} */ x) => a + (x.notes_open || 0), 0);
  const blocked = missing.length ? `No cast sheet yet for ${missing.join(", ")}.` : nNotes ? `${nNotes} note${nNotes === 1 ? "" : "s"} to send: Claude redraws those characters, then you approve.` : "";
  approveBar(body, "cast", blocked);
  const bar = body.querySelector(".approve-bar");
  const r = pendingFor("cast");
  if (bar && r) {                                     // "Request changes…" becomes "Send N notes to Claude"
    const ask = /** @type {HTMLElement | null} */ (bar.querySelector("#ask-changes"));
    if (ask) {
      const send = document.createElement("button");
      send.className = "btn"; send.id = "send-notes"; send.disabled = !nNotes;
      send.textContent = nNotes ? `Send ${nNotes} note${nNotes === 1 ? "" : "s"} to Claude` : "Send notes to Claude";
      send.onclick = async () => {
        send.disabled = true;
        const msg = /** @type {HTMLElement} */ (bar.querySelector("#approve-msg"));
        try { await post(`/reviews/${encodeURIComponent(r.id)}/decision`, { value: "revise", note: "" }); route(); }
        catch (err) { msg.className = "fail small"; msg.textContent = /** @type {Error} */ (err).message; send.disabled = false; }
      };
      ask.replaceWith(send);
    }
  }
  const lot = cb.notes && cb.notes.lot;
  if (lot && !r) {
    const p = document.createElement("p"); p.className = "notice small";
    p.textContent = `Claude is redrawing the characters with notes (${lot.notes.length} note${lot.notes.length === 1 ? "" : "s"}). Notes you add now wait for the next round.`;
    body.prepend(p);
  }
  const failedLot = !lot && cb.notes && cb.notes.failed_lot;     // specs/034: the redraw failed; the notes stay open
  if (failedLot) {
    const p = document.createElement("p"); p.className = "notice warn small";
    const again = MODE === "online" && DONE.job && DONE.job.id === failedLot.job && ["failed", "stopped"].includes(DONE.job.status);
    p.textContent = `The last redraw did not finish (${failedLot.error}). Your notes are still open` + (again ? ". " : ": send them again with the next cast review.");
    if (again) {                                   // the same job resumes at Cast, no new credit (specs/034)
      const btn = document.createElement("button");
      btn.className = "primary small"; btn.textContent = "Send notes again";
      btn.onclick = async () => {
        btn.disabled = true;
        try { await post(`/jobs/${encodeURIComponent(failedLot.job)}/cast/resend`, {}); route(); }
        catch (e) { p.append(Object.assign(document.createElement("span"), { className: "fail", textContent: ` ${e.message}` })); btn.disabled = false; }
      };
      p.append(btn);
    }
    body.prepend(p);
  }
  const save = document.createElement("label");
  save.className = "check small cast-save";
  const why = cb.library_available ? "" : "The channel's cast lives in the studio app: run the film from the app to save characters.";
  save.innerHTML = `<input type="checkbox" ${cb.save_to_library && cb.library_available ? "checked" : ""} ${cb.library_available && can ? "" : "disabled"}>
    <span>Save approved characters to the channel's cast</span>${why ? ` <span class="muted">(${esc(why)})</span>` : ""}`;
  const box = /** @type {HTMLInputElement} */ (save.querySelector("input"));
  box.onchange = async () => {
    box.disabled = true;
    try { const x = await sendEdit("cast", "cast-save", { on: box.checked }); if (x.status !== "done") { alert(editMsg(x)); box.checked = !box.checked; } }
    catch (err) { alert(/** @type {Error} */ (err).message); box.checked = !box.checked; }
    box.disabled = false;
  };
  if (bar) bar.append(save); else body.prepend(save);
}

/** Script panel: every paragraph, edit one, run the check, approve (US1). @param {HTMLElement} body */
async function editScript(body) {
  let text = "";
  try { text = await (await fetch(fileUrl("SCRIPT.md"), { credentials: "same-origin", cache: "no-store" })).text(); } catch { return; }
  const paras = [];
  for (const ln of text.split("\n")) {
    const m = ln.match(/^\s*\[(P\d+)\]\s*(.*)$/);
    if (m) paras.push({ id: m[1], text: m[2] });
    else if (paras.length && ln.trim() && !ln.trim().startsWith(">")) paras[paras.length - 1].text += " " + ln.trim();
  }
  const box = document.createElement("div");
  box.className = "edit-script";
  const open = () => Object.keys(RAIL.editing).some((k) => k.startsWith("script:"));
  const draw = () => {
    box.innerHTML = paras.map((p) => {
      const ed = RAIL.editing[`script:${p.id}`] !== undefined, last = RAIL.last[`script:${p.id}`];
      return `<div class="para" data-p="${esc(p.id)}"><div class="row spread"><span class="pid">${esc(p.id)}</span>
          ${last ? `<span class="${last.ok ? "pass" : "fail"} small">${esc(last.text)}</span>` : ""}</div>
        ${ed ? `<textarea maxlength="4000" aria-label="Paragraph ${esc(p.id)}">${esc(RAIL.editing[`script:${p.id}`])}</textarea>
          <div class="row"><button class="primary" data-check>Run script check</button><button class="btn" data-cancel>Cancel</button></div>`
        : `<p>${esc(p.text)}</p>${canEdit("script") ? `<button class="btn small" data-edit>Edit</button>` : ""}`}</div>`;
    }).join("");
    box.querySelectorAll("[data-edit]").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = () => {
      const id = /** @type {HTMLElement} */ (el.closest(".para")).dataset.p;
      RAIL.editing[`script:${id}`] = paras.find((p) => p.id === id).text; draw(); bar();
    }; });
    box.querySelectorAll("[data-cancel]").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = () => {
      delete RAIL.editing[`script:${/** @type {HTMLElement} */ (el.closest(".para")).dataset.p}`]; draw(); bar();
    }; });
    box.querySelectorAll("[data-check]").forEach((el) => { /** @type {HTMLButtonElement} */ (el).onclick = async () => {
      const div = /** @type {HTMLElement} */ (el.closest(".para")), id = div.dataset.p;
      const val = /** @type {HTMLTextAreaElement} */ (div.querySelector("textarea")).value;
      /** @type {HTMLButtonElement} */ (el).disabled = true; /** @type {HTMLElement} */ (el).textContent = "Checking…";
      try {
        const x = await sendEdit("script", "script-para", { para: id, text: val });
        const c = (x.result && x.result.check) || {};
        RAIL.last[`script:${id}`] = { ok: x.status === "done" && x.result.code === 0,
          text: editMsg(x) + (c.score != null ? ` Score ${c.score}/10${c.failed && c.failed.length ? ` · failed: ${c.failed.join(", ")}` : ""}` : "") };
        if (x.status === "done") { delete RAIL.editing[`script:${id}`]; paras.find((p) => p.id === id).text = val.replace(/\s+/g, " ").trim(); }
      } catch (err) { RAIL.last[`script:${id}`] = { ok: false, text: /** @type {Error} */ (err).message }; }
      draw(); bar();
    }; });
  };
  const bar = () => {
    const failed = Object.entries(RAIL.last).some(([k, v]) => k.startsWith("script:") && !(/** @type {any} */ (v)).ok);
    approveBar(body, "script", open() ? "Run the script check on your edits before you approve." : failed ? "The script check does not pass yet." : "");
  };
  body.append(box);
  draw(); bar();
}

/** Shots panel: one frame per shot, change set / camera / acting from the kit's catalogue, keep a shot with a reason,
 * run the shot check, approve and render (US2). @param {HTMLElement} body */
async function editShots(body) {
  const v = RAIL.data;
  /** @type {any} */ let doc = null, checks = null;
  try { checks = await (await fetch(fileUrl("checks.json"), { credentials: "same-origin", cache: "no-store" })).json(); } catch { checks = {}; }
  if (v.editable.shots) {
    try { doc = await (await fetch(fileUrl("scenes.json"), { credentials: "same-origin", cache: "no-store" })).json(); } catch { doc = null; }
  }
  const tier = ((checks || {}).tiers || {}).shots || { issues: [] };
  const issues = tier.issues || [];
  const accepted = (tier.style_accept || {}).reason;
  const stale = (v.steps.find((/** @type {any} */ s) => s.name === "Shots") || {}).base !== "done";   // the files, not the review
  RAIL.changed = RAIL.changed || new Set();
  const box = document.createElement("div");
  box.className = "edit-shots";
  RAIL.shotPage = RAIL.shotPage || 24;
  const draw = () => {
    const scenes = doc ? doc.scenes : [];
    const sel = (/** @type {string} */ id, /** @type {string} */ k, /** @type {string[]} */ list, /** @type {string} */ cur) =>
      `<select data-k="${k}" aria-label="${k} of ${esc(id)}" ${canEdit("shots") ? "" : "disabled"}>${(list.includes(cur) ? list : [cur, ...list]).map((x) =>
        `<option${x === cur ? " selected" : ""}>${esc(x)}</option>`).join("")}</select>`;
    const acts = v.catalog ? [...v.catalog.acts, ...Object.entries(v.catalog.act_prefixes).flatMap(([p, xs]) => (/** @type {string[]} */ (xs)).map((x) => `${p}:${x}`))] : [];
    box.innerHTML = (v.editable.shots ? "" : `<p class="muted small">Shots cannot be changed here: ${esc(v.editable.reason)}. You can still keep a shot with a reason and approve.</p>`)
      + `<div class="row done-actions"><button class="btn" id="run-shots" ${canEdit("shots") ? "" : "disabled"}>Run shot check</button>
        <span class="muted small">${stale ? "The shot check has not run on the current film." : `Shot check: ${tier.pass ? "pass" : "not yet"}`}${accepted ? ` · style accepted: ${esc(accepted)}` : ""}</span></div>
      ${(() => {                                     // warnings about the whole film, not one shot
        const ids = new Set(scenes.map((/** @type {any} */ x) => x.id));
        const fw = issues.filter((/** @type {any} */ i) => !ids.has(i.ref) && (i.severity === "warn" || !i.excepted));
        return fw.length ? `<div class="film-warn" data-id="film"><p class="small"><b>The whole film</b></p>
          ${fw.map((/** @type {any} */ i) => `<p class="small"><span class="tag ${i.severity === "warn" ? "warn" : "bad"}">${esc(i.rule)}</span>
            ${esc(String(i.measure ?? ""))}${i.limit ? ` outside ${esc(String(i.limit))}` : ""}</p>`).join("")}
          ${!accepted && fw.some((/** @type {any} */ i) => i.severity === "warn") ? `<button class="btn small" data-style>Keep the style as it is…</button>` : accepted ? `<p class="small pass">Accepted: ${esc(accepted)}</p>` : ""}
          <span class="msg small">${esc(RAIL.msg.film || "")}</span></div>` : "";
      })()}
      <div class="shot-grid">${scenes.slice(0, RAIL.shotPage).map((/** @type {any} */ s) => {
        const mine = issues.filter((/** @type {any} */ i) => i.ref === s.id);
        const blk = mine.filter((/** @type {any} */ i) => i.severity === "block" && !i.excepted), wrn = mine.filter((/** @type {any} */ i) => i.severity === "warn");
        const cam = typeof s.cam === "string" ? s.cam : (s.cam || {}).name || "";
        const act = ((((s.cast || [])[0] || {}).act || [])[0] || [])[1] || "";
        const changed = RAIL.changed.has(s.id);
        return `<figure class="shot ${changed ? "changed" : blk.length ? "issue" : wrn.length && !accepted ? "warn" : ""}" data-id="${esc(s.id)}">
          <img src="${fileUrl(`.check/shots/${s.id}.jpg`)}?v=${Date.now()}" alt="Frame of ${esc(s.id)}" loading="lazy" onerror="this.style.visibility='hidden'">
          <figcaption><span class="row spread"><code>${esc(s.id)}</code><span class="muted small">${Number(s.dur).toFixed(1)} s</span></span>
          ${v.catalog ? `<span class="sel3">${sel(s.id, "set", v.catalog.sets, s.set)}${sel(s.id, "cam", v.catalog.cams, cam)}${act ? sel(s.id, "act", acts, act) : ""}</span>` : ""}
          ${changed ? `<span class="tag acc">changed · run the shot check</span>` : ""}
          ${blk.map((/** @type {any} */ i) => `<span class="tag bad">${esc(i.rule)}</span> <button class="btn small" data-keep="${esc(i.rule)}">Keep it this way…</button>`).join("")}
          ${!accepted ? wrn.map((/** @type {any} */ i) => `<span class="tag warn">style: ${esc(i.rule)}</span> <button class="btn small" data-style>Keep the style as it is…</button>`).join("") : ""}
          <span class="msg small">${esc(RAIL.msg[s.id] || "")}</span></figcaption></figure>`;
      }).join("")}</div>
      ${scenes.length > RAIL.shotPage ? `<p><button class="btn" id="more-shots">Show more (${scenes.length - RAIL.shotPage} left)</button></p>` : ""}`;
    box.querySelectorAll("select[data-k]").forEach((el) => { /** @type {HTMLSelectElement} */ (el).onchange = async () => {
      const fig = /** @type {HTMLElement} */ (el.closest(".shot")), id = fig.dataset.id, msg = /** @type {HTMLElement} */ (fig.querySelector(".msg"));
      msg.textContent = RAIL.msg[id] = "Saving and drawing the shot again…";
      try {
        const x = await sendEdit("shots", "shot", { shot: id, [/** @type {HTMLElement} */ (el).dataset.k]: /** @type {HTMLSelectElement} */ (el).value });
        if (x.status === "done") RAIL.changed.add(id);
        RAIL.msg[id] = editMsg(x);
      } catch (err) { RAIL.msg[id] = /** @type {Error} */ (err).message; }
      DONE.drawn = {}; doneRefresh(true);                 // the page may have been drawn again meanwhile
    }; });
    box.querySelectorAll("[data-keep], [data-style]").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = () => {
      const fig = /** @type {HTMLElement} */ (el.closest("[data-id]")), id = fig.dataset.id, rule = /** @type {HTMLElement} */ (el).dataset.keep;
      const msg = /** @type {HTMLElement} */ (fig.querySelector(".msg"));
      msg.innerHTML = `<input class="reason" maxlength="400" placeholder="Why keep it? (needed)"> <button class="btn small">Keep</button>`;
      /** @type {HTMLElement} */ (msg.querySelector("button")).onclick = async () => {
        const reason = /** @type {HTMLInputElement} */ (msg.querySelector("input")).value.trim();
        if (!reason) { msg.append(" A reason is needed."); return; }
        try {
          const x = rule ? await sendEdit("shots", "except", { shot: id, rule, reason }) : await sendEdit("shots", "accept-style", { reason });
          RAIL.msg[id] = x.status === "done" ? "Kept." : editMsg(x);
        } catch (err) { RAIL.msg[id] = /** @type {Error} */ (err).message; }
        DONE.drawn = {}; doneRefresh(true);
      };
    }; });
    const more = /** @type {HTMLElement | null} */ (box.querySelector("#more-shots"));
    if (more) more.onclick = () => { RAIL.shotPage += 24; draw(); };
    const run = /** @type {HTMLButtonElement} */ (box.querySelector("#run-shots"));
    run.onclick = async () => {
      run.disabled = true; run.textContent = "Checking every shot…";
      try {
        const x = await sendEdit("shots", "shots-check", {});
        if (x.status === "done") { RAIL.changed.clear(); RAIL.msg = {}; }
      } catch (err) { RAIL.msg.film = /** @type {Error} */ (err).message; }
      DONE.drawn = {}; await doneRefresh(true);
    };
  };
  const bar = () => {
    const open = issues.filter((/** @type {any} */ i) => i.severity === "block" && !i.excepted).length;
    const warns = issues.filter((/** @type {any} */ i) => i.severity === "warn").length && !accepted;
    approveBar(body, "shots", RAIL.changed.size || stale ? "Run the shot check on the current film before you approve."
      : open ? `${open} frame problem(s) open: fix the shot or keep it with a reason.`
      : warns ? "Style warnings are open: fix the shot or keep the style with a reason." : "");
    const b = body.querySelector("#approve"); if (b) b.textContent = "Approve and render";
  };
  body.append(box);
  draw(); bar();
}

/** specs/036 US2: who says the lines and with which voice; a speaker's voice changes only that speaker's lines.
 * @param {any} v @param {boolean} ed */
function speakersBox(v, ed) {
  /** @type {any[]} */ const sps = v.speakers || [];
  if (!sps.length || (sps.length === 1 && sps[0].source === "manual" && !sps[0].issues.length)) return "";
  const txt = (/** @type {any} */ s) => !s ? "no voice yet" : [s.voice || "narrator plays it", s.pitch ? `pitch ${s.pitch > 0 ? "+" : ""}${s.pitch}` : "",
    s.speed && s.speed !== 1 ? `speed ${s.speed}` : ""].filter(Boolean).join(" · ");
  const pitches = ["-4", "-3", "-2", "-1", "0", "1", "2", "3", "4", "5", "6"];
  return `<div class="speakers"><h4>Speakers</h4>${sps.map((sp) => {
    const cur = sp.setting || {}, p = String(cur.pitch || 0);
    const narrOpt = sp.id === "narrator" ? "" : `<option value="@narrator"${cur.mode === "narrator" ? " selected" : ""}>Narrator plays it</option>`;
    const scope = sp.id === "narrator" && (sp.source === "narrator" || !sp.source) ? "channel" : "film";
    return `<div class="spk row" data-sp="${esc(sp.id)}" data-n="${sp.lines.length}" data-scope="${scope}">
      <strong>${esc(sp.name)}</strong>${sp.role ? ` <span class="tag small">${esc(sp.role)}</span>` : ""}
      <span class="muted small">${esc(sp.source || "")} · ${esc(txt(sp.setting))} · ${sp.lines.length} line(s)</span>
      ${sp.issues.map((/** @type {string} */ w) => `<span class="tag warn small">${esc(w)}</span>`).join(" ")}
      ${ed ? `<select class="spk-voice" aria-label="Voice of ${esc(sp.name)}">${narrOpt}${voiceOptions(v, cur.mode === "narrator" ? "" : cur.voice || "")}</select>${LISTEN_BTN}
        <select class="spk-pitch" aria-label="Pitch of ${esc(sp.name)}">${pitches.map((x) => `<option${x === p ? " selected" : ""}>${x}</option>`).join("")}</select>
        <button class="btn small" data-use>Use</button>${scope === "channel" ? `<span class="muted small">for every film of the channel</span>` : ""}` : ""}
      <span class="msg small"></span></div>`;
  }).join("")}</div>`;
}

/** "▶ Listen" after a voice picker: plays the chosen voice's free sample (ElevenLabs preview), no credit spent */
const LISTEN_BTN = `<button type="button" class="btn small" data-listen aria-label="Listen to a sample of the chosen voice">▶ Listen</button>`;
/** @type {HTMLAudioElement | null} */ let LISTEN_AUDIO = null;
document.addEventListener("click", (ev) => {
  const btn = /** @type {HTMLElement | null} */ (/** @type {HTMLElement} */ (ev.target).closest?.("[data-listen]"));
  if (!btn) return;
  ev.preventDefault();
  let sel = /** @type {HTMLElement | null} */ (btn.previousElementSibling);
  if (sel && sel.tagName !== "SELECT") sel = sel.querySelector("select");
  const opt = sel ? /** @type {HTMLSelectElement} */ (sel).selectedOptions[0] : null;
  const url = opt && opt.dataset.preview;
  if (LISTEN_AUDIO) { LISTEN_AUDIO.pause(); LISTEN_AUDIO = null; if (btn.textContent === "■ Stop") { btn.textContent = "▶ Listen"; return; } }
  document.querySelectorAll("[data-listen]").forEach((b) => { b.textContent = "▶ Listen"; });
  if (!url) { btn.textContent = "No sample"; setTimeout(() => { btn.textContent = "▶ Listen"; }, 1500); return; }
  const a = new Audio(url);
  LISTEN_AUDIO = a;
  btn.textContent = "■ Stop";
  a.onended = () => { if (LISTEN_AUDIO === a) { LISTEN_AUDIO = null; btn.textContent = "▶ Listen"; } };
  a.play().catch(() => { btn.textContent = "No sample"; setTimeout(() => { btn.textContent = "▶ Listen"; }, 1500); });
});

/** specs/036: which provider reads a voice id ("el:<id>" is ElevenLabs; "kokoro:<name>" or a bare name is Kokoro). @param {string} id */
function voiceProvider(id) { return String(id || "").startsWith("el:") ? "elevenlabs" : "kokoro"; }

/** The Voice picker: both providers in groups, ElevenLabs voices named with their tags. @param {any} v @param {string} cur */
function voiceOptions(v, cur) {
  /** @type {any[]} */ const rows = v.voice_rows && v.voice_rows.length ? v.voice_rows
    : (v.voices || []).map((/** @type {string} */ x) => ({ id: x, name: x, provider: voiceProvider(x) }));
  const bare = (/** @type {string} */ x) => String(x || "").replace(/^kokoro:/, "");
  const same = (/** @type {any} */ r) => r.id === cur || bare(r.id) === bare(cur);
  const opt = (/** @type {any} */ r) => {
    const tags = [r.cloned ? "cloned" : "", r.library ? "library" : "", r.gender || "", r.accent || ""].filter(Boolean).join(", ");
    const val = r.provider === "kokoro" ? bare(r.id) : r.id;
    return `<option value="${esc(val)}"${same(r) ? " selected" : ""}${r.preview ? ` data-preview="${esc(r.preview)}"` : ""}>${esc(r.name || val)}${tags ? ` (${esc(tags)})` : ""}</option>`;
  };
  const group = (/** @type {string} */ p, /** @type {string} */ label) => {
    const g = rows.filter((r) => r.provider === p);
    return g.length ? `<optgroup label="${label}">${g.map(opt).join("")}</optgroup>` : "";
  };
  const missing = cur && !rows.some(same) ? `<option selected>${esc(cur)}</option>` : "";
  return missing + group("kokoro", "Kokoro (free, on this machine)") + group("elevenlabs", "ElevenLabs");
}

const EMOTION_NAMES = { neutral: "Neutral", whisper: "Whisper", shout: "Shout", laugh: "Laugh", cry: "Cry", sarcastic: "Sarcastic" };
const FX_NAMES = { none: "No effect", phone: "Phone", wall: "Behind a wall", radio: "Radio", hall: "Big hall" };
/** One line's emotion and sound effect (specs/036 FR-030, FR-031): the last make says when the emotion was not acted.
 * @param {any} r @param {any} made @param {boolean} ed */
function toneBox(r, made, ed) {
  const emo = r.emotion || "neutral", fx = r.fx || "none";
  const sel = (/** @type {string} */ cls, /** @type {any} */ names, /** @type {string} */ cur, /** @type {string} */ label) =>
    `<select class="${cls}" aria-label="${label} of ${esc(r.id)}" ${ed ? "" : "disabled"}>${Object.entries(names).map(([k, l]) => `<option value="${k}"${k === cur ? " selected" : ""}>${l}</option>`).join("")}</select>`;
  const not = made && made.emotion === emo && made.emotion_applied === false
    ? ` <span class="tag small muted" title="Only ElevenLabs v3 acts an emotion${["whisper", "shout"].includes(emo) ? "; a softer or louder level stands in" : ""}">not applied with this voice</span>` : "";
  return `<span class="tone small muted">${sel("emo-in", EMOTION_NAMES, emo, "Emotion")} ${sel("fx-in", FX_NAMES, fx, "Effect")}${not}</span>`;
}

/** A Remotion film's Voice panel: one voice track (public/voice.wav) with word marks (episode/words.json). Each line
 * plays its own part of the track; a new voice or speed is sent to Claude, who reads the film again the Remotion way.
 * @param {HTMLElement} body @param {any} v @param {any[]} words */
async function editRmVoice(body, v, words) {
  /** @type {any[]} */ let rows = [];
  /** @type {any} */ let ep = {};
  try { rows = await (await fetch(fileUrl("lines.json"), { cache: "no-store" })).json(); } catch { rows = []; }
  try { ep = await (await fetch(fileUrl("episode/episode.json"), { cache: "no-store" })).json(); } catch { ep = {}; }
  if (!Array.isArray(rows) || !rows.length) {        // no lines: the sentences of the script
    rows = ((ep.script || []).map((/** @type {any} */ b, /** @type {number} */ i) => ({ id: b.id || `P${i + 1}`, text: String(b.text || "") })));
  }
  const norm = (/** @type {string} */ t) => String(t || "").toLowerCase().replace(/[^a-z0-9']+/g, " ").trim().split(/\s+/).filter(Boolean);
  let k = 0;                                          // walk the word marks in order, line by line
  const timed = rows.filter((r) => r && r.text).map((r) => {
    let s = null, e = null;
    for (const t of norm(r.text)) {
      for (let j = k; j < Math.min(k + 4, words.length); j++) {
        if (norm(words[j].w)[0] === t) { if (s === null) s = words[j].s; e = words[j].e; k = j + 1; break; }
      }
    }
    return { id: r.id, text: r.text, s, e };
  });
  const vo = ep.voice || {};
  const el = String(vo.model || "").startsWith("eleven");
  const cur = vo.id ? (el ? `el:${vo.id}` : String(vo.id)) : "";
  const sp = String((vo.settings && vo.settings.speed) || vo.speed || 1);
  const speeds = ["0.85", "0.9", "0.95", "1", "1.05", "1.1", "1.15"];
  const pend = pendingFor("voice");
  const fmt = (/** @type {number} */ x) => `${Math.floor(x / 60)}:${(x % 60).toFixed(1).padStart(4, "0")}`;
  const box = document.createElement("div");
  box.className = "edit-voice";
  box.innerHTML = `<div class="row done-actions"><label>Voice <select id="v-voice">${voiceOptions(v, cur)}</select></label>${LISTEN_BTN}
      <label>Speed <select id="v-speed">${(speeds.includes(sp) ? speeds : [sp, ...speeds]).map((x) => `<option${x === sp ? " selected" : ""}>${x}</option>`).join("")}</select></label>
      <span class="muted small" id="v-confirm"></span></div>
    <p class="muted small">Remotion film: one voice track. ▶ plays each line from it. A new voice or speed goes to Claude, who reads the film again.</p>
    <audio id="rmv-audio" preload="auto" src="${fileUrl("public/voice.wav")}?v=${Date.now()}"></audio>
    <div class="vlines">${timed.map((r) => `<div class="vline" data-id="${esc(r.id)}">${r.s !== null
      ? `<button class="play" data-from="${r.s}" data-to="${r.e}" aria-label="Play ${esc(r.id)}">▶</button>` : `<span class="muted small" title="No word marks for this line">–</span>`}
      <div class="vtxt"><div><code>${esc(r.id)}</code> ${esc(r.text)}</div>${r.s !== null ? `<span class="muted small">${fmt(r.s)}–${fmt(r.e)}</span>` : ""}</div></div>`).join("")}</div>`;
  const a = /** @type {HTMLAudioElement} */ (box.querySelector("#rmv-audio"));
  let stopAt = 0; /** @type {HTMLElement | null} */ let on = null;
  const stop = () => { a.pause(); stopAt = 0; if (on) { on.textContent = "▶"; on.classList.remove("on"); on = null; } };
  a.ontimeupdate = () => { if (stopAt && a.currentTime >= stopAt) stop(); };
  box.querySelectorAll(".play[data-from]").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = () => {
    const was = on === el; stop(); if (was) return;
    const e = /** @type {HTMLElement} */ (el);
    a.currentTime = Number(e.dataset.from); stopAt = Number(e.dataset.to) + 0.05;
    on = e; e.textContent = "❚❚"; e.classList.add("on"); a.play().catch(stop);
  }; });
  const ask = () => {
    const c = /** @type {HTMLElement} */ (box.querySelector("#v-confirm"));
    const sel = /** @type {HTMLSelectElement} */ (box.querySelector("#v-voice")), voice = sel.value;
    const name = sel.selectedOptions[0] ? sel.selectedOptions[0].textContent : voice;
    const speed = /** @type {HTMLSelectElement} */ (box.querySelector("#v-speed")).value;
    const chars = timed.reduce((n, r) => n + r.text.length, 0);
    const cost = voiceProvider(voice) === "elevenlabs" ? ` ElevenLabs: about ${chars} characters (Claude asks for the credit first).` : " Kokoro is free.";
    if (!pend) { c.textContent = "Claude can read it again when the Voice step waits for your review."; return; }
    c.innerHTML = `Claude reads the whole film again with this voice.${esc(cost)} <button class="btn small" id="v-go">Send to Claude</button> <button class="btn small" id="v-no">Cancel</button>`;
    /** @type {HTMLElement} */ (c.querySelector("#v-no")).onclick = () => { c.textContent = ""; };
    /** @type {HTMLElement} */ (c.querySelector("#v-go")).onclick = async () => {
      const note = `Read the narration again with the voice ${name} (${voice}) at speed ${speed} (chosen in the Voice panel).`;
      try { await post(`/reviews/${encodeURIComponent(pend.id)}/decision`, { value: "revise", note }); route(); }
      catch (err) { c.textContent = /** @type {Error} */ (err).message; }
    };
  };
  /** @type {HTMLElement} */ (box.querySelector("#v-voice")).onchange = ask;
  /** @type {HTMLElement} */ (box.querySelector("#v-speed")).onchange = ask;
  body.append(box);
  approveBar(body, "voice");
  return true;
}

/** Voice panel: play each line, fix how a word is said ("say"), make one line again, or change the voice or speed
 * of the whole film after a confirmation on the page (US3). The written words come from the script only. @param {HTMLElement} body */
async function editVoice(body) {
  const v = RAIL.data;
  const rmWords = await fetch(fileUrl("episode/words.json"), { cache: "no-store" }).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  if (rmWords) return editRmVoice(body, v, Array.isArray(rmWords) ? rmWords : (rmWords.words || []));
  /** @type {any[]} */ let rows = [];
  /** @type {any} */ let checks = {};
  try { rows = await (await fetch(fileUrl("lines.json"), { cache: "no-store" })).json(); } catch { rows = []; }
  if (!Array.isArray(rows) || !rows.length) return false;   // specs/076: a Remotion film has no lines.json (its voice is per chapter)
  try { checks = await (await fetch(fileUrl("checks.json"), { cache: "no-store" })).json(); } catch { checks = {}; }
  const issues = (((checks.tiers || {}).voice || {}).issues) || [];
  const first = v.narrator_voice || rows.find((r) => r && r.id) || {};   // FR-041: the narrator as the summary shows it
  RAIL.voiceAll = RAIL.voiceAll ?? rows.length <= 40;
  const box = document.createElement("div");
  box.className = "edit-voice";
  const ed = canEdit("voice");
  const draw = () => {
    const shown = rows.filter((r) => r && r.id && (RAIL.voiceAll || r.say || issues.some((/** @type {any} */ i) => i.ref === r.id)));
    const speeds = ["0.85", "0.9", "0.95", "1", "1.05", "1.1", "1.15"];
    const sp = String(first.speed ?? 1);
    box.innerHTML = `<div class="row done-actions"><label>Voice <select id="v-voice" ${ed ? "" : "disabled"}>${voiceOptions(v, first.voice)}</select></label>${LISTEN_BTN}
      <label>Speed <select id="v-speed" ${ed ? "" : "disabled"}>${(speeds.includes(sp) ? speeds : [sp, ...speeds]).map((x) => `<option${x === sp ? " selected" : ""}>${x}</option>`).join("")}</select></label>
      <span class="muted small" id="v-confirm"></span>
      <span class="seg"><button data-f="all" aria-pressed="${RAIL.voiceAll}">All lines</button><button data-f="some" aria-pressed="${!RAIL.voiceAll}">With say or warnings</button></span></div>
      ${speakersBox(v, ed)}
      ${v.voice_cost && (v.voice_cost.used || v.voice_cost.lines) ? `<p class="muted small">ElevenLabs: ${v.voice_cost.lines} line(s) use it · ${v.voice_cost.used} characters spent on this film so far</p>` : ""}
      ${issues.filter((/** @type {any} */ i) => i.ref === "lines").map((/** @type {any} */ i) => `<p class="notice warn small">${esc(i.measure)}: ${esc(i.fix)}</p>`).join("")}
      <div class="vlines">${shown.map((r) => {
        const mine = issues.filter((/** @type {any} */ i) => i.ref === r.id);
        return `<div class="vline ${mine.length ? "warnl" : ""}" data-id="${esc(r.id)}"><button class="play" data-a="${esc(r.id)}" aria-label="Play ${esc(r.id)}">▶</button>
          <div class="vtxt"><div><code>${esc(r.id)}</code> ${r.speaker && r.speaker !== "narrator" ? `<span class="tag small">${esc(r.speaker)}</span> ` : ""}${esc(r.text)}</div>
            <label class="small muted">say <input class="say-in" maxlength="400" value="${esc(r.say || "")}" placeholder="as written" ${ed ? "" : "disabled"}></label>
            ${toneBox(r, (v.emotions || {})[r.id], ed)}
            ${mine.map((/** @type {any} */ i) => `<span class="tag warn small">${esc(i.rule)}${i.text ? `: ${esc(i.text)}` : ""}</span>`).join(" ")}
            <span class="msg small">${esc(RAIL.msg[r.id] || "")}</span></div>
          <div class="vact">${ed ? `<button class="btn small" data-save>Save say</button><button class="btn small" data-tone>Save tone</button><button class="btn small" data-remake>Remake line</button>` : ""}</div></div>`;
      }).join("") || `<p class="muted">No line has a "say" or a warning.</p>`}</div>`;
    box.querySelectorAll(".seg button").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = () => { RAIL.voiceAll = /** @type {HTMLElement} */ (el).dataset.f === "all"; draw(); }; });
    box.querySelectorAll(".play[data-a]").forEach((el) => { /** @type {HTMLButtonElement} */ (el).onclick = () => {
      const was = DONE.playing === el; stopAudio(); if (was) return;
      const a = new Audio(fileUrl(`voices/${/** @type {HTMLElement} */ (el).dataset.a}.wav`) + `?v=${Date.now()}`);
      DONE.audio = a; DONE.playing = el; el.classList.add("on"); el.textContent = "❚❚";
      a.onended = () => stopAudio(); a.play().catch(() => stopAudio());
    }; });
    const act = async (/** @type {Element} */ el, /** @type {string} */ op) => {
      const line = /** @type {HTMLElement} */ (el.closest(".vline")), id = line.dataset.id;
      RAIL.msg[id] = op === "voice-remake" ? "Making the line again…" : "Saving…";
      /** @type {HTMLElement} */ (line.querySelector(".msg")).textContent = RAIL.msg[id];
      try {
        if (op === "voice-tone") {
          const x = await sendEdit("voice", "voice-tone", { line: id,
            emotion: /** @type {HTMLSelectElement} */ (line.querySelector(".emo-in")).value,
            fx: /** @type {HTMLSelectElement} */ (line.querySelector(".fx-in")).value });
          RAIL.msg[id] = editMsg(x);
        } else if (op === "voice-say") {
          const x = await sendEdit("voice", "voice-say", { line: id, say: /** @type {HTMLInputElement} */ (line.querySelector(".say-in")).value });
          RAIL.msg[id] = editMsg(x) + (x.status === "done" ? " Remake the line to hear it." : "");
        } else {
          const x = await sendEdit("voice", "voice-remake", { line: id });
          RAIL.msg[id] = editMsg(x);
        }
      } catch (err) { RAIL.msg[id] = /** @type {Error} */ (err).message; }
      DONE.drawn = {}; doneRefresh(true);
    };
    box.querySelectorAll(".spk [data-use]").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = async () => {
      const row = /** @type {HTMLElement} */ (el.closest(".spk")), sp = row.dataset.sp || "";
      const val = /** @type {HTMLSelectElement} */ (row.querySelector(".spk-voice")).value;
      const pitch = /** @type {HTMLSelectElement} */ (row.querySelector(".spk-pitch")).value;
      const n = Number(row.dataset.n || 0);
      const msg = /** @type {HTMLElement} */ (row.querySelector(".msg"));
      const el11 = voiceProvider(val) === "elevenlabs";
      if (n > 1 && !confirm(`Make the ${n} lines of ${sp} again${el11 ? " with ElevenLabs (it spends characters)" : ""}?`)) return;
      msg.textContent = "Making the lines again…";
      /** @type {any} */ const args = val === "@narrator" ? { speaker: sp, mode: "narrator", pitch } : { speaker: sp, voice: val, pitch };
      if (sp === "narrator" && row.dataset.scope === "channel") args.scope = "channel";
      args.confirm = "speaker";
      try { const x = await sendEdit("voice", "voice-speaker", args); RAIL.msg = { film: editMsg(x) }; }
      catch (err) { RAIL.msg = { film: /** @type {Error} */ (err).message }; }
      DONE.drawn = {}; doneRefresh(true);
    }; });
    box.querySelectorAll("[data-save]").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = () => act(el, "voice-say"); });
    box.querySelectorAll("[data-remake]").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = () => act(el, "voice-remake"); });
    box.querySelectorAll("[data-tone]").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = () => act(el, "voice-tone"); });
    const ask = () => {                                // the whole film is made again: confirm on the page
      const c = /** @type {HTMLElement} */ (box.querySelector("#v-confirm"));
      const voice = /** @type {HTMLSelectElement} */ (box.querySelector("#v-voice")).value, speed = /** @type {HTMLSelectElement} */ (box.querySelector("#v-speed")).value;
      const chars = rows.reduce((n, r) => n + String((r && (r.say || r.text)) || "").length, 0);
      const cost = voiceProvider(voice) === "elevenlabs" ? ` ElevenLabs will spend about ${chars} characters.` : " Kokoro is free.";
      c.innerHTML = `This makes all ${rows.length} lines again.${esc(cost)} <button class="btn small" id="v-go">Make all again</button> <button class="btn small" id="v-no">Cancel</button>`;
      /** @type {HTMLElement} */ (c.querySelector("#v-no")).onclick = () => draw();
      /** @type {HTMLElement} */ (c.querySelector("#v-go")).onclick = async () => {
        c.textContent = "Making every line again…";
        try { const x = await sendEdit("voice", "voice-set", { voice, speed, confirm: "all" }); RAIL.msg = { film: editMsg(x) }; }
        catch (err) { RAIL.msg = { film: /** @type {Error} */ (err).message }; }
        DONE.drawn = {}; doneRefresh(true);
      };
    };
    /** @type {HTMLElement} */ (box.querySelector("#v-voice")).onchange = ask;
    /** @type {HTMLElement} */ (box.querySelector("#v-speed")).onchange = ask;
  };
  body.append(box);
  draw();
  approveBar(body, "voice", issues.some((/** @type {any} */ i) => i.severity === "block") ? "The voice check has problems: make those lines again." : "");
}

/** Mix panel: pick the music, set the levels inside the allowed ranges, mix again; the picture is not drawn again (US4).
 * @param {HTMLElement} body */
function editMix(body) {
  const r = RAIL.data.mix_ranges, cur = { ...r.defaults, ...(r.current || {}) };
  const ed = canEdit("mix");
  const names = { "seed:7": "Score A (the style's own)", "seed:3": "Score B", "seed:11": "Score C", none: "No music" };
  const box = document.createElement("div");
  box.className = "edit-mix";
  const slider = (/** @type {string} */ k, /** @type {string} */ label, /** @type {number[]} */ rg, /** @type {number} */ val) =>
    `<div class="mixrow"><label for="mx-${k}">${label}</label><input type="range" id="mx-${k}" data-k="${k}" min="${rg[0]}" max="${rg[1]}" step="0.5" value="${val}" ${ed ? "" : "disabled"}>
      <span class="num small" id="mx-${k}-v">${Number(val).toFixed(1)} dB</span></div>`;
  box.innerHTML = `<p class="muted small">A new mix does not draw the picture again: only the sound goes back on the video.</p>
    <div class="choices">${r.music.map((/** @type {string} */ m) => `<button class="choice${m === cur.music ? " on" : ""}" data-m="${m}" ${ed ? "" : "disabled"}>${esc(names[m] || m)}</button>`).join("")}</div>
    ${slider("under", "Music in the pauses (below the voice)", r.under, cur.music_under_voice_db)}
    ${slider("duck", "Music while the voice speaks", r.duck, cur.duck_db)}
    ${slider("sfx", "Sound effects", r.sfx, cur.sfx_db)}
    <div class="row done-actions"><button class="primary" id="mix-go" ${ed ? "" : "disabled"}>Mix again</button><span class="msg small">${esc(RAIL.msg.mix || "")}</span></div>`;
  let music = cur.music;
  box.querySelectorAll(".choice").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = () => {
    music = /** @type {HTMLElement} */ (el).dataset.m;
    box.querySelectorAll(".choice").forEach((x) => x.classList.toggle("on", x === el));
  }; });
  box.querySelectorAll("input[type=range]").forEach((el) => { /** @type {HTMLInputElement} */ (el).oninput = () => {
    /** @type {HTMLElement} */ (box.querySelector(`#mx-${/** @type {HTMLElement} */ (el).dataset.k}-v`)).textContent = `${Number(/** @type {HTMLInputElement} */ (el).value).toFixed(1)} dB`;
  }; });
  /** @type {HTMLElement} */ (box.querySelector("#mix-go")).onclick = async (e) => {
    const btn = /** @type {HTMLButtonElement} */ (e.currentTarget); btn.disabled = true; btn.textContent = "Mixing…";
    const val = (/** @type {string} */ k) => /** @type {HTMLInputElement} */ (box.querySelector(`#mx-${k}`)).value;
    try { const x = await sendEdit("mix", "mix", { music, under: val("under"), duck: val("duck"), sfx: val("sfx") }); RAIL.msg.mix = editMsg(x); }
    catch (err) { RAIL.msg.mix = /** @type {Error} */ (err).message; }
    DONE.drawn = {}; doneRefresh(true);
  };
  body.append(box);
  approveBar(body, "mix");
}

/** Publish panel: pick one of the three titles (with its thumbnail), change the description and hashtags (US5).
 * @param {HTMLElement} body */
async function editPublish(body) {
  /** @type {any} */ let pk = null;
  try { pk = await (await fetch(fileUrl("publish/pack.json"), { cache: "no-store" })).json(); } catch { pk = null; }
  if (!pk || !Array.isArray(pk.titles)) { approveBar(body, "publish"); return; }
  const ed = canEdit("publish");
  let chosen = pk.chosen || 1;
  const box = document.createElement("div");
  box.className = "edit-publish";
  box.innerHTML = `<div class="titles">${pk.titles.map((/** @type {any} */ t, /** @type {number} */ i) => `<label class="title-pick${i + 1 === chosen ? " on" : ""}">
      <input type="radio" name="pub-title" value="${i + 1}" ${i + 1 === chosen ? "checked" : ""} ${ed ? "" : "disabled"}>
      <img class="pub-thumb" title="Click to see it big" src="${fileUrl(`publish/thumbnail-${i + 1}.png`)}" alt="Thumbnail ${i + 1}" onerror="this.onerror=null;this.src=this.src.replace('.png','.jpg')">
      <span><b>${esc(t.text)}</b><span class="muted small">${esc(t.angle)} · on the picture: “${esc((t.thumb || {}).text || "")}”</span></span></label>`).join("")}</div>
    <label class="small muted" for="pub-desc">Description</label><textarea id="pub-desc" maxlength="4000" ${ed ? "" : "disabled"}>${esc(pk.summary || "")}</textarea>
    <label class="small muted" for="pub-tags">Hashtags (3–5, comma between)</label><input id="pub-tags" value="${esc((pk.hashtags || []).join(", "))}" ${ed ? "" : "disabled"}>
    <div class="row done-actions"><button class="primary" id="pub-save" ${ed ? "" : "disabled"}>Save and check</button><span class="msg small">${esc(RAIL.msg.publish || "")}</span></div>`;
  box.querySelectorAll(".pub-thumb").forEach((el) => { /** @type {HTMLElement} */ (el).onclick = (e) => {   // specs/081: see it big
    e.preventDefault(); e.stopPropagation();                // a look is not a pick
    const lb = document.createElement("div"); lb.className = "done-zoom"; lb.setAttribute("role", "dialog");
    lb.setAttribute("aria-label", /** @type {HTMLImageElement} */ (el).alt);
    lb.innerHTML = `<img src="${/** @type {HTMLImageElement} */ (el).src}" alt="${esc(/** @type {HTMLImageElement} */ (el).alt)}">`;
    const close = () => { lb.remove(); document.removeEventListener("keydown", esc_); };
    const esc_ = (/** @type {KeyboardEvent} */ k) => { if (k.key === "Escape") close(); };
    lb.onclick = close; document.addEventListener("keydown", esc_); document.body.append(lb);
  }; });
  box.querySelectorAll("input[name=pub-title]").forEach((el) => { /** @type {HTMLInputElement} */ (el).onchange = () => {
    chosen = Number(/** @type {HTMLInputElement} */ (el).value);
    box.querySelectorAll(".title-pick").forEach((x) => x.classList.toggle("on", x.contains(el)));
  }; });
  /** @type {HTMLElement} */ (box.querySelector("#pub-save")).onclick = async (e) => {
    const btn = /** @type {HTMLButtonElement} */ (e.currentTarget); btn.disabled = true;
    const args = { chosen: String(chosen), description: /** @type {HTMLTextAreaElement} */ (box.querySelector("#pub-desc")).value,
      hashtags: /** @type {HTMLInputElement} */ (box.querySelector("#pub-tags")).value };
    try { const x = await sendEdit("publish", "publish", args); RAIL.msg.publish = editMsg(x) + ((x.result && x.result.check && x.result.check.problems || []).length ? ` ${x.result.check.problems[0]}` : ""); }
    catch (err) { RAIL.msg.publish = /** @type {Error} */ (err).message; }
    DONE.drawn = {}; doneRefresh(true);
  };
  body.append(box);
  approveBar(body, "publish");
}

/** Live updates on a job page: only what changed, so a playing line or the open section stays (specs/025 R5).
 * @param {string} id */
async function refreshJob(id) {
  let j;
  try { j = await get(`/jobs/${encodeURIComponent(id)}`); } catch { return route(); }
  const old = DONE.job;
  if (!old || old.id !== id || old.status !== j.status || (old.review_ids || []).length !== (j.review_ids || []).length) return route();
  DONE.job = j;
  const sp = document.getElementById("step-panel"); if (sp) sp.innerHTML = stepHtml(j);
  const pr = document.getElementById("job-progress"); if (pr) pr.textContent = j.progress ? `${j.progress.done}/${j.progress.total}` : j.now && j.now.stage ? `On ${j.now.stage}` : "—";
  const lg = document.getElementById("job-log");
  if (lg) lg.textContent = j.log.map((/** @type {any} */ l) => `${new Date(l.t).toLocaleTimeString("en-GB")}  ${l.line}`).join("\n") || "No lines yet.";
  await railRefresh();
  if (Object.keys(RAIL.editing).length) return;          // an open edit box stays as it is
  await doneRefresh();
}

async function pageJob(id) {
  const j = await get(`/jobs/${encodeURIComponent(id)}`);
  const pct = j.progress ? Math.round((100 * j.progress.done) / j.progress.total) : null;
  const links = [
    j.links.set && `<a href="#/sets/${esc(j.links.set)}">Measurements: ${esc(j.links.set)}</a>`,
    j.links.film && `<a href="#/films/${esc(j.links.film)}">Film: ${esc(j.links.film)}</a>`,
    j.links.style && `<a href="#/styles/${esc(j.links.style)}">Style: ${esc(j.links.style)}</a>`,
  ].filter(Boolean).join(" · ");
  const revs = j.reviews.map((r) => `<li class="panel"><a href="#/reviews/${esc(r.id)}">${esc(REVIEW[r.kind])}</a>
      ${r.decision ? `<span class="muted">${esc(DECISION[r.decision.value])} · via ${esc(SOURCE[r.decision.source])}</span>` : j.reviews.slice(j.reviews.indexOf(r) + 1).some((/** @type {any} */ x) => x.kind === r.kind) ? `<span class="muted">Sent again later</span>` : `<span class="badge s-waiting_review">Needs your review</span>`}
      ${r.decision && ["reviewer", "autopilot"].includes(r.decision.source) && r.decision.value === "approve" && !(r.reviewer && r.reviewer.undone)
        ? `<button class="small" data-undo-reviewer="${esc(r.id)}" title="Take back this approval: you review the step yourself">Undo reviewer approval</button>` : ""}
      ${r.reviewer && r.reviewer.state === "done" ? reviewerItems(r.reviewer) : ""}</li>`).join("");
  // specs/081: the newest review of each kind that has no decision (an earlier one sent again later is not waited for)
  const open = j.status === "waiting_review" ? j.reviews.filter((/** @type {any} */ r, /** @type {number} */ i) => !r.decision
    && !j.reviews.slice(i + 1).some((/** @type {any} */ x) => x.kind === r.kind)).pop() || null : null;
  $app.innerHTML = `${back("#/", "Jobs")}
    ${head(esc(KIND[j.kind] || j.kind), `${esc(j.name)} ${badge(j.status)}`, j.usage && j.usage.calls
      ? `Claude: ${num(j.usage.calls, 0)} call${j.usage.calls === 1 ? "" : "s"} · ${num(j.usage.tokens_in, 0)} tokens in · ${num(j.usage.tokens_out, 0)} out · ${num(j.usage.tokens, 0)} in total${j.usage.reviewer_tokens ? ` · reviewer ${num(j.usage.reviewer_tokens, 0)} (not counted in the limit)` : ""}${j.cost_usd ? ` · ${usd(j.cost_usd)} through the API key` : ""}` : "")}
    <div class="split"><div>
    ${open && open.kind === "question" ? `<div class="panel decide" id="answer-box"><p class="section-title">The studio has a question</p>
      <div class="md">${open.summary_html}</div>
      <textarea id="answer" maxlength="4000" placeholder="Your answer"></textarea>
      <div class="row" style="margin-top:8px"><button class="primary" id="send-answer">Send</button></div><p id="answer-msg" class="muted" role="status"></p></div>`
    : open && TAB_POINT[open.kind] ? `<p class="notice">This film is waiting for your ${esc((REVIEW[open.kind] || `${open.kind} review`).toLowerCase())}: change what you want below, then approve.</p>`
    : open ? `<p class="notice">This job is waiting for your review: <a href="#/reviews/${esc(open.id)}">${open.kind === "treatment" ? "review the treatment" : "open the review"}</a>.</p>` : ""}
    ${j.status === "queued" ? `<p class="notice">${j.step === "Waiting for a Claude account" ? "Waiting for a Claude account: the studio owner needs to sign one in on AI accounts." : `In the queue${j.queue_position ? `: number ${j.queue_position}` : ""}. It starts by itself when the studio is free.`}</p>` : ""}
    ${MODE === "online" && j.status === "done" && j.links.film ? `<p><a class="button primary" href="${API}/films/${encodeURIComponent(j.links.film)}/download">Download the film</a>
      <a class="button" href="#/films/${esc(j.links.film)}">Watch it</a></p>
      <details class="panel" id="changes"><summary><strong>Request changes</strong> <span class="muted">· makes a new version and keeps this one</span></summary>
        <textarea id="change-note" maxlength="2000" placeholder="What should be different? For example: a slower ending, warmer colours."></textarea>
        ${j.input && j.input.channel ? `<label class="check"><input id="change-lesson" type="checkbox"> <span>Save this as a lesson for ${esc(j.input.channel)} (you approve it on the channel page)</span></label>` : ""}
        <div class="row" style="margin-top:8px"><button class="primary" id="send-changes">Request changes (uses 1 film credit)</button></div>
        <p id="changes-msg" class="muted" role="status"></p></details>` : ""}
    ${j.status === "waiting_resume" ? `<p class="notice">You decided, but the Claude session is no longer waiting. Open Claude Code again and say “continue job ${esc(j.name)}”.</p>` : ""}
    ${j.status === "inactive" ? `<p class="notice">No updates for over 10 minutes: the Claude session may have closed or stopped.</p>` : ""}
    ${j.error ? `<p class="error">${esc(j.error)}</p>` : ""}
    ${j.kind === "film" ? `<div class="panel reviewer-panel" id="reviewer-slot">${reviewerOpenHtml(open)}</div>` : ""}
    ${j.kind === "film" ? `<div class="panel rail-panel" id="rail-slot" hidden></div>` : ""}
    <div class="panel" id="step-panel">${stepHtml(j)}</div>
    ${j.kind === "film" ? `<div class="panel done" id="done-slot" hidden></div>` : ""}
    ${qualityHtml(j.qa)}
    ${j.links.film ? `<div id="tiers-slot"></div>` : ""}
    ${j.lesson_draft ? `<p class="notice">A draft lesson (#${j.lesson_draft.n}) is waiting on the <a href="#/channels/${esc(j.lesson_draft.scope)}">channel page</a>: approve it there.</p>` : ""}
    ${j.status === "done" && j.links.film && j.qa && j.qa.publish ? `<div class="panel" id="publish"><p class="section-title">Publish</p><p class="muted">Loading…</p></div>` : ""}
    ${revs ? `<h2>Reviews</h2><ul class="reviews">${revs}</ul>` : ""}
    <h2>Log</h2><pre class="log" id="job-log">${j.log.map((l) => `${new Date(l.t).toLocaleTimeString("en-GB")}  ${esc(l.line)}`).join("\n") || "No lines yet."}</pre>
    </div><aside class="aside panel"><p class="section-title">Summary</p><dl class="kv">
      <dt>Type</dt><dd>${esc(KIND[j.kind] || j.kind)}</dd>
      <dt>Status</dt><dd>${esc(STATUS[j.status] || j.status)}</dd>
      <dt>Progress</dt><dd id="job-progress">${pct !== null ? `${j.progress.done}/${j.progress.total}` : j.now && j.now.stage ? `On ${esc(j.now.stage)}` : "—"}</dd>
      <dt>Started</dt><dd>${when(j.started_at)}</dd>
      <dt>Updated</dt><dd>${when(j.updated_at)}</dd></dl>
      ${MODE === "online" && !["done", "failed", "stopped"].includes(j.status) ? `<p style="margin-top:14px"><button class="danger" id="stop">Stop this job</button></p>
        <p class="muted" style="font-size:13px">Stopping keeps the film credit used.</p>` : ""}
      ${MODE === "online" && ME && ME.role === "admin" && j.kind === "film" && ["failed", "stopped"].includes(j.status) ? `<p style="margin-top:14px"><button class="primary" id="resume-job">Resume this job</button></p>
        <p class="muted" style="font-size:13px">Goes on from where it stopped, in the same session, with no new charge. Stopped at the token limit? Raise it in Settings first.</p>` : ""}
      ${links ? `<p class="section-title" style="margin-top:18px">Results</p><p style="display:grid;gap:4px;margin:0">${links.replaceAll(" · ", "")}</p>` : ""}
    </aside></div>`;
  if (j.status === "done" && j.links.film && j.qa && j.qa.publish) fillPublish(j.links.film, j.qa.publish);
  if (j.kind === "film") doneOpen(j);
  if (j.links.film) get(`/films/${encodeURIComponent(j.links.film)}`).then((/** @type {any} */ f) => {
    const slot = document.getElementById("tiers-slot");
    if (!slot) return;
    slot.innerHTML = (f.has_video ? `<p class="shot-notes-link"><a class="button" href="#/films/${esc(j.links.film)}">Shot notes</a>
      <span class="muted small">Watch the film shot by shot and write what to fix (specs/029).</span></p>` : "") + tiersHtml(f.tiers);
  }).catch(() => {});
  if (j.kind === "film") reviewerPanel(j, open);
  document.querySelectorAll("button[data-undo-reviewer]").forEach((el) => { /** @type {HTMLButtonElement} */ (el).onclick = async () => {
    const b = /** @type {HTMLButtonElement} */ (el);
    if (!confirm("Take back the reviewer's approval of this step? You then review it yourself.")) return;
    b.disabled = true;
    try { await post(`/reviews/${encodeURIComponent(b.dataset.undoReviewer || "")}/undo-reviewer`); route(); }
    catch (e) { alert(/** @type {Error} */ (e).message); b.disabled = false; }
  }; });
  const sendAnswer = /** @type {HTMLButtonElement | null} */ (document.getElementById("send-answer"));
  if (sendAnswer) sendAnswer.onclick = async () => {
    const note = field("answer").value.trim(), msg = document.getElementById("answer-msg");
    if (!note) { msg.className = "fail"; msg.textContent = "Write your answer first."; return; }
    sendAnswer.disabled = true;
    try { await post(`/reviews/${encodeURIComponent(open.id)}/decision`, { value: "approve", note }); route(); }
    catch (e) { msg.className = "fail"; msg.textContent = e.message; sendAnswer.disabled = false; }
  };
  const sendChanges = /** @type {HTMLButtonElement | null} */ (document.getElementById("send-changes"));
  if (sendChanges) sendChanges.onclick = async () => {
    const note = field("change-note").value.trim(), msg = document.getElementById("changes-msg");
    if (note.length < 3) { msg.className = "fail"; msg.textContent = "Say what should change (at least 3 characters)."; return; }
    sendChanges.disabled = true;
    try {
      const les = /** @type {HTMLInputElement | null} */ (document.getElementById("change-lesson"));
      const nj = await post("/jobs", { kind: "film", revise_of: j.links.film, note, ...(les && les.checked ? { lesson: true } : {}) });
      await loadMe(); location.hash = `#/jobs/${nj.id}`;
    } catch (e) { msg.className = "fail"; msg.textContent = e.message; sendChanges.disabled = false; }
  };
  const resume = /** @type {HTMLButtonElement | null} */ (document.getElementById("resume-job"));      // specs/079
  if (resume) resume.onclick = async () => {
    resume.disabled = true;
    try { await post(`/jobs/${encodeURIComponent(id)}/resume`, {}); } catch (e) { alert(e.message); resume.disabled = false; return; }
    route();
  };
  const stop = /** @type {HTMLButtonElement | null} */ (document.getElementById("stop"));
  if (stop) stop.onclick = async () => {
    if (!confirm("Stop this job? The film credit is not given back.")) return;
    stop.disabled = true;
    try { await post(`/jobs/${encodeURIComponent(id)}/stop`); } catch (e) { alert(e.message); }
    route();
  };
}

// ---------- the reviewer agent (specs/077) ----------
const RV_GROUP = { tech: "Tech", ux: "UI/UX", craft: "Craft" };
const RV_MARK = { pass: "✓", fail: "✗", unsure: "?" };
/** The reviewer's checklist, item by item. @param {any} rv */
function reviewerItems(rv) {
  const items = rv.items || [];
  if (!items.length) return "";
  const bad = items.filter((/** @type {any} */ i) => i.result !== "pass").length;
  return `<details class="rv-items"><summary class="small">Reviewer: ${items.length - bad}/${items.length} items pass${rv.summary ? ` · ${esc(rv.summary)}` : ""}</summary>
    <table class="small"><tbody>${items.map((/** @type {any} */ i) => `<tr class="rv-${esc(i.result)}"><td>${RV_MARK[i.result] || "?"}</td>
      <td>${esc(RV_GROUP[i.group] || i.group)}</td><td><code>${esc(i.id)}</code></td><td>${esc(i.why)}</td></tr>`).join("")}</tbody></table>
    ${(rv.notes || []).length ? `<p class="small"><b>Notes sent:</b></p><ul class="small">${rv.notes.map((/** @type {any} */ n) =>
      `<li><b>${esc(n.target)}</b>${n.at !== undefined ? ` @${Number(n.at).toFixed(1)} s` : ""}: ${esc(n.text)}</li>`).join("")}</ul>` : ""}</details>`;
}
/** What the reviewer is doing with the open review. @param {any} open */
function reviewerOpenHtml(open) {
  const rv = open && open.reviewer;
  const head = `<div class="row"><p class="section-title">Reviewer</p><label class="check small"><input id="rv-on" type="checkbox" disabled>
    <span>Let the reviewer agent approve steps for me</span></label>
    <label class="check small" title="Answers the reviewer's questions with its recommendation, so the film goes on to the end. Never spends credits."><input id="rv-auto" type="checkbox" disabled>
    <span>Autopilot: decide the reviewer's questions for me</span></label><span class="msg small" id="rv-msg"></span></div>
    <p class="muted small" id="rv-state">An independent Claude (Opus) looks at each step like you would: tech, UI/UX and film craft. It approves clean steps, sends fixable problems to Claude (2 rounds at most) and asks you when unsure. Credits, exceptions and questions stay yours.</p>`;
  if (!rv) return head;
  if (rv.state === "running") return head + `<p class="notice">The reviewer is looking at the ${esc(open.kind)}…</p>`;
  if (rv.state === "error") return head + `<p class="notice">The reviewer could not review the ${esc(open.kind)} (${esc(rv.error || "error")}): it waits for you.</p>`;
  if (rv.state === "done" && rv.verdict === "ask") return head + `<div class="notice rv-ask"><p><b>The reviewer asks you about the ${esc(open.kind)}:</b></p>
    ${(rv.questions || []).map((/** @type {any} */ q) => `<p>${esc(q.text)}</p>${(q.options || []).length ? `<ul class="small">${q.options.map((/** @type {string} */ o) =>
      `<li>${esc(o)}${q.recommend && o === q.recommend ? " <b>(recommended)</b>" : ""}</li>`).join("")}</ul>` : ""}${q.recommend && !(q.options || []).includes(q.recommend) ? `<p class="small">Recommended: ${esc(q.recommend)}</p>` : ""}`).join("")}
    <p class="small muted">Decide below with Approve or Send notes to Claude, as usual.</p>${reviewerItems(rv)}</div>`;
  return head;
}
/** The reviewer switch of a film job. @param {any} j @param {any} open */
async function reviewerPanel(j, open) {
  const box = /** @type {HTMLInputElement | null} */ (document.getElementById("rv-on"));
  if (!box) return;
  let s;
  try { s = await get(`/jobs/${encodeURIComponent(j.id)}/reviewer`); } catch { return; }
  const auto = /** @type {HTMLInputElement | null} */ (document.getElementById("rv-auto"));
  box.checked = !!s.on;
  box.disabled = ["done", "failed", "stopped"].includes(j.status);
  if (auto) {
    auto.checked = !!s.autopilot;
    auto.disabled = box.disabled;
    auto.onchange = async () => {
      const m = document.getElementById("rv-msg");
      try { await send("PUT", `/jobs/${encodeURIComponent(j.id)}/reviewer`, { on: box.checked || auto.checked, autopilot: auto.checked });
        if (auto.checked) box.checked = true; if (m) m.textContent = auto.checked ? "Autopilot on" : "Autopilot off"; }
      catch (e) { auto.checked = !auto.checked; if (m) m.textContent = /** @type {Error} */ (e).message; }
    };
  }
  const st = document.getElementById("rv-state");
  if (st && s.on && !(open && open.reviewer)) st.textContent = `On for: ${s.steps.join(", ")}.` + (Object.keys(s.undone || {}).length ? ` You review yourself: ${Object.keys(s.undone).join(", ")}.` : "");
  box.onchange = async () => {
    const m = document.getElementById("rv-msg");
    try { await send("PUT", `/jobs/${encodeURIComponent(j.id)}/reviewer`, { on: box.checked }); if (m) m.textContent = box.checked ? "On" : "Off"; }
    catch (e) { box.checked = !box.checked; if (m) m.textContent = /** @type {Error} */ (e).message; }
  };
}

function metricRows(c) {
  const rows = [
    ["Brightness difference", c.luma_diff, "≤ 0.05", c.luma_diff <= 0.05],
    ["Saturation difference", c.sat_median_diff, "≤ 0.08", c.sat_median_diff <= 0.08],
    ["Very dark area difference (pp)", c.dark_diff_pp, "≤ 5", c.dark_diff_pp <= 5],
    ["Colors matched", c.palette_matched, `≥ ${c.palette_needed}`, c.palette_matched >= c.palette_needed],
  ];
  return rows.map(([n, v, lim, ok]) => `<tr><td>${n}</td><td class="num">${num(v)}</td><td>${lim}</td>
    <td class="${ok ? "pass" : "fail"}">${ok ? "✓ pass" : "✗ not yet"}</td></tr>`).join("");
}

async function pageReview(id) {
  const r = await get(`/reviews/${encodeURIComponent(id)}`);
  if (TAB_POINT[r.kind]) {                          // specs/026: a review point is edited and approved on the job page
    WANT_REVIEW = r.kind; WANT_SCROLL = true;         // … on its own step's section, not the top of the page
    location.replace(`#/jobs/${encodeURIComponent(r.job_id)}`);
    return;
  }
  const c = r.compare;
  const file = (p) => (p || "").split("/").pop();
  const proof = c ? `<div class="pair">
      <figure><img data-zoom src="${API}/sets/${esc(r.set)}/proof/${esc(file(c.ref))}" alt="Reference frame"><figcaption>Reference frame (click to zoom)</figcaption></figure>
      <figure><img data-zoom src="${API}/sets/${esc(r.set)}/proof/${esc(file(c.ours))}" alt="Our frame"><figcaption>Our frame, drawn in code · round ${num(c.round, 0)}</figcaption></figure></div>
      <h2>Four checks</h2><table><tr><th>Check</th><th>Value</th><th>Limit</th><th></th></tr>${metricRows(c)}</table>
      <p>${c.pass ? '<span class="pass">All 4 checks pass.</span>' : '<span class="fail">Not all 4 checks pass yet.</span>'}
      ${r.final_round ? " No revision rounds left." : ""}</p>` : "";
  const d = r.decision;
  const extra = r.final_round ? `<button data-v="accept_anyway">Accept anyway</button><button class="danger" data-v="stop">Stop</button>` : "";
  $app.innerHTML = `${back(`#/jobs/${esc(r.job_id)}`, "Job")}
    ${head("Review", esc(REVIEW[r.kind]), `${r.set ? `Reference set <a href="#/sets/${esc(r.set)}">${esc(r.set)}</a> · ` : ""}sent ${when(r.created_at)}`)}
    ${proof}
    <h2>${c ? "Notes from Claude" : "Summary"}</h2><div class="panel md">${r.summary_html}</div>
    <div class="panel decide" id="decide">${d ? decidedHtml(d, r.kind) : r.kind === "question" ? `
      <p><strong>Your answer</strong> <span class="muted">· the job continues on its own</span></p>
      <textarea id="note" maxlength="4000" placeholder="Your answer"></textarea>
      <div class="row" style="margin-top:8px"><button class="primary" data-v="approve">Send</button></div>
      <p id="msg" class="muted"></p>` : `
      <p><strong>Your decision</strong> <span class="muted">· the job continues on its own, no need to type in the chat</span></p>
      <textarea id="note" placeholder="Note (required when requesting changes)"></textarea>
      <div class="row" style="margin-top:8px"><button class="primary" data-v="approve">Approve</button><button data-v="revise">Request changes</button>${extra}</div>
      <p id="msg" class="muted"></p>`}</div>`;
  zoomable($app);
  (/** @type {NodeListOf<HTMLElement>} */ ($app.querySelectorAll("#decide button[data-v]"))).forEach((b) => b.addEventListener("click", async () => {
    const v = b.dataset.v, note = (/** @type {HTMLInputElement} */ (document.getElementById("note"))).value.trim(), msg = document.getElementById("msg");
    if (v === "revise" && note.length < 3) { msg.textContent = ERR.note_required; msg.className = "fail"; return; }
    if (r.kind === "question" && !note) { msg.textContent = "Write your answer first."; msg.className = "fail"; return; }
    (/** @type {NodeListOf<HTMLButtonElement>} */ ($app.querySelectorAll("#decide button"))).forEach((x) => (x.disabled = true));
    try {
      const res = await post(`/reviews/${encodeURIComponent(id)}/decision`, { value: v, note });
      document.getElementById("decide").innerHTML = decidedHtml(res, r.kind);
      askNotify();
    } catch (e) {
      msg.textContent = e.message; msg.className = "fail";
      if (e.code === "already_decided") setTimeout(route, 800); else (/** @type {NodeListOf<HTMLButtonElement>} */ ($app.querySelectorAll("#decide button"))).forEach((x) => (x.disabled = false));
    }
  }));
}
const decidedHtml = (d, kind = "") => (kind === "question"
  ? `<p class="done-box">You answered (${when(d.at)}): ${esc(d.note)}</p>`
  : `<p class="done-box">Decided: <strong>${esc(DECISION[d.value])}</strong> (via ${esc(SOURCE[d.source])}, ${when(d.at)})
  ${d.note ? `<br>Note: ${esc(d.note)}` : ""}</p>`);

// The stages a film job reports (skill film-make: job step); Storyboard only when the job asked for one
const STAGES = ["Treatment", "Script", "Look", "Storyboard", "Voice", "Music", "Picture", "Mix", "Render", "Self-check", "Publish"];
const OPEN_STATUS = ["queued", "running", "waiting_review", "waiting_resume"];
const ago = (iso) => {
  const m = Math.max(0, Math.round((Date.now() - new Date(iso).getTime()) / 60000));
  return m < 60 ? `${m} min` : `${Math.floor(m / 60)} h ${m % 60} min`;
};
/** A film being made: its stages so far, the current one, progress and time (Films page). */
function filmInProgress(j) {
  const seen = new Set(j.log.map((x) => x.line));
  const now = STAGES.indexOf(j.step);
  const skipped = ((j.qa || {}).script || {}).verdict === "skipped";     // no narration: no Script step (specs/010)
  const stages = STAGES.filter((st) => (st === "Storyboard" ? seen.has(st) : st !== "Script" || !skipped || seen.has(st)));
  const track = stages.map((st) => {
    const i = STAGES.indexOf(st);
    const cls = i === now ? "now" : seen.has(st) || (now >= 0 && i < now) ? "done" : "next";   // agents may change the order
    return `<li class="${cls}">${esc(st)}</li>`;
  }).join("");
  const started = j.log.find((x) => x.line === "Started");
  const pct = j.progress && j.progress.total ? Math.round((100 * j.progress.done) / j.progress.total) : null;
  const note = j.status === "queued"
    ? (j.step === "Waiting for a Claude account" ? "Waiting for a Claude account" : `In the queue${j.queue_position ? `: number ${j.queue_position}` : ""}`)
    : j.status === "waiting_review" ? "Waiting for your answer" : `${esc(j.step)}${started ? ` · ${ago(started.t)} so far` : ""}`;
  const idea = (j.input && j.input.idea) || j.name;
  return `<a class="panel making" href="#/jobs/${esc(j.id)}">
    <div class="making-head"><strong>${esc(idea.length > 90 ? idea.slice(0, 88) + "…" : idea)}</strong>${badge(j.status)}</div>
    <p class="muted small">${j.links && j.links.style ? `Style ${esc(j.links.style)} · ` : ""}${note}</p>
    <ol class="stages">${track}</ol>
    ${pct !== null ? `<div class="bar" title="${pct}%"><span style="width:${pct}%"></span></div><p class="muted small">${esc(j.step)}: ${j.progress.done} / ${j.progress.total}</p>` : ""}
  </a>`;
}
// ---------- choosing several films or styles to delete (specs/058) ----------
/** Tick boxes on the grid cards that carry data-sel: shown on hover, and on every card once one is ticked;
 * a bar then deletes the ticked ones one by one.
 * @param {{ noun: string, path: (id: string) => string, reload: () => Promise<void> }} o */
function selectMode(o) {
  const grid = /** @type {HTMLElement | null} */ ($app.querySelector(".grid"));
  if (MODE !== "online" || !grid) return;
  const cards = /** @type {HTMLElement[]} */ ([...grid.querySelectorAll(".card[data-sel]")]);
  if (!cards.length) return;
  cards.forEach((c) => c.insertAdjacentHTML("afterbegin",
    `<span class="sel-box" role="checkbox" aria-checked="false" tabindex="0" aria-label="Select ${esc(c.dataset.sel || "")}"></span>`));
  grid.insertAdjacentHTML("beforebegin", `<div class="sel-bar" id="sel-bar" hidden><span id="sel-count">0 selected</span>
    <button id="sel-all">Select all</button><button class="danger" id="sel-del">Delete</button><button id="sel-cancel">Cancel</button></div>`);
  const bar = /** @type {HTMLElement} */ (document.getElementById("sel-bar"));
  const del = /** @type {HTMLButtonElement} */ (document.getElementById("sel-del"));
  const picked = () => cards.filter((c) => c.classList.contains("picked"));
  const set = (/** @type {HTMLElement} */ c, /** @type {boolean} */ on) => {
    c.classList.toggle("picked", on); c.querySelector(".sel-box")?.setAttribute("aria-checked", String(on));
  };
  const update = () => {                            // selecting while at least one card is ticked
    const n = picked().length;
    grid.classList.toggle("selecting", n > 0); bar.hidden = !n;
    /** @type {HTMLElement} */ (document.getElementById("sel-count")).textContent = `${n} selected`;
    del.disabled = !n; del.textContent = `Delete ${n}`;
  };
  const toggle = (/** @type {HTMLElement} */ c) => { set(c, !c.classList.contains("picked")); update(); };
  grid.addEventListener("click", (e) => {           // capture: a tick box, or any card while selecting, ticks instead of opening
    const t = /** @type {Element} */ (e.target), c = /** @type {HTMLElement | null} */ (t.closest(".card[data-sel]"));
    if (!t.closest(".sel-box") && !grid.classList.contains("selecting")) return;
    e.preventDefault(); e.stopPropagation();
    if (c) toggle(c);
  }, true);
  grid.addEventListener("keydown", (e) => {
    const t = /** @type {Element} */ (e.target);
    if (!t.classList.contains("sel-box") || (e.key !== " " && e.key !== "Enter")) return;
    e.preventDefault(); e.stopPropagation();
    toggle(/** @type {HTMLElement} */ (t.closest(".card[data-sel]")));
  }, true);
  /** @type {HTMLElement} */ (document.getElementById("sel-all")).onclick = () => { const all = picked().length < cards.length; cards.forEach((c) => set(c, all)); update(); };
  /** @type {HTMLElement} */ (document.getElementById("sel-cancel")).onclick = () => { cards.forEach((c) => set(c, false)); update(); };
  del.onclick = async () => {
    const ids = picked().map((c) => c.dataset.sel || "");
    if (!ids.length || !confirm(`Delete ${ids.length} ${o.noun}${ids.length > 1 ? "s" : ""} for good? This cannot be undone.\n\n${ids.join("\n")}`)) return;
    del.disabled = true; del.textContent = "Deleting…";
    let done = 0; const kept = [];
    for (const id of ids) {
      try { await send("DELETE", o.path(id)); done++; }
      catch (err) { if (/** @type {any} */ (err).code === "not_found") done++; else kept.push(`${id}: ${/** @type {Error} */ (err).message}`); }
    }
    await o.reload();
    const msg = `<div class="notice" id="sel-msg"><p>Deleted ${done}.</p>${kept.length ? `<p>Kept ${kept.length}:</p><ul class="plain">${kept.map((k) => `<li>${esc(k)}</li>`).join("")}</ul>` : ""}</div>`;
    ($app.querySelector(".lead") || $app.querySelector("h1"))?.insertAdjacentHTML("afterend", msg);
  };
}

async function pageFilms() {
  const [{ films }, { jobs }] = await Promise.all([get("/films"), get("/jobs").catch(() => ({ jobs: [] }))]);
  const making = jobs.filter((j) => j.kind === "film" && OPEN_STATUS.includes(j.status));
  $app.innerHTML = `${head("Results", "Films", MODE === "online" ? "Your films: the ones being made, then the finished ones." : "Rendered films in the films/ folder.")}
    ${making.length ? `<h2>In progress</h2><div class="making-list">${making.map(filmInProgress).join("")}</div><h2>Finished</h2>` : ""}
    ${films.length ? `<div class="grid">${films.map((f) => `<a class="panel card" href="#/films/${esc(f.name)}"${f.rendering ? "" : ` data-sel="${esc(f.name)}"`}>
      ${f.has_poster ? `<img src="${API}/films/${esc(f.name)}/poster" alt="">` : ""}<p><strong>${esc(f.name)}</strong>
      ${f.rendering ? '<span class="badge s-running">Rendering</span>' : ""}</p></a>`).join("")}</div>`
    : `<p class="panel muted">${MODE === "online" ? "No finished films yet." : "No films in the films/ folder yet."}</p>`}`;
  selectMode({ noun: "film", path: (n) => `/films/${encodeURIComponent(n)}`, reload: pageFilms });
}

const TIER = { voice: "Voice", plan: "Plan", shots: "Shots", render: "Render", final: "Final" };
/** The film's QC tiers (specs/020): one row per stage, then the open problems. @param {any} t */
function tiersHtml(t) {
  if (!t) return "";
  const rows = t.rows.map((/** @type {any} */ r) => `<tr><td>${esc(TIER[r.tier] || r.tier)}</td>${r.ran
    ? `<td class="${r.pass ? "pass" : "fail"}">${r.pass ? "✓ pass" : "✗ not yet"}${r.skipped_checks ? ` · checks skipped: ${esc(r.skipped_checks)}` : ""}</td>
       <td class="num">${r.problems}</td><td class="num">${r.warnings}${r.style_accepted ? ` <span class="muted">(accepted: ${esc(r.style_accepted)})</span>` : ""}</td>
       <td class="num">${r.exceptions}</td>`
    : `<td class="muted">not run</td><td></td><td></td><td></td>`}</tr>`).join("");
  const open = t.open.map((/** @type {any} */ i) => `<li>${i.warn ? "!" : "✗"} ${esc(TIER[i.tier] || i.tier)} · ${esc(String(i.ref))} · ${esc(i.rule)} ${esc(String(i.measure))}
    <span class="muted">(limit ${esc(String(i.limit))})</span>${i.fix ? ` → ${esc(i.fix)}` : ""}</li>`).join("");
  return `<div class="panel" id="tiers" style="min-width:0"><p class="section-title">Checks by stage</p>
    <div class="table-wrap" style="width:0;min-width:100%"><table><tr><th>Stage</th><th>Result</th><th>Problems</th><th>Warnings</th><th>Exceptions</th></tr>${rows}</table></div>
    ${open ? `<ul class="plain" style="overflow-wrap:anywhere">${open}</ul>${t.open_total > t.open.length ? `<p class="muted">… ${t.open_total - t.open.length} more in CHECKS.md</p>` : ""}` : ""}</div>`;
}

async function pageFilm(name) {
  const f = await get(`/films/${encodeURIComponent(name)}`);
  const base = `${API}/films/${encodeURIComponent(name)}`;
  $app.classList.toggle("wide-film", !!f.has_video);      // room for the Inspector column on the right
  $app.innerHTML = `<div class="film-layout"><div class="film-main"><div class="film-head">${back("#/films", "Films")}${head("Film", esc(f.name), "")}</div>
    ${f.has_video ? `<div id="film-player"><video id="film-video" controls preload="metadata" ${f.has_poster ? `poster="${base}/poster"` : ""}>
        <source src="${base}/video" type="video/mp4">
        ${f.has_subtitles ? `<track kind="subtitles" srclang="vi" label="Subtitles" src="${base}/subtitles.vtt" default>` : ""}
      </video></div><p class="muted">Turn subtitles on or off with the player’s CC button.</p>
      ${MODE === "online" ? `<p class="film-actions" id="film-actions"><a class="button primary" href="${base}/download">Download</a> <button class="danger" id="del-film">Delete this film</button></p>` : ""}`
    : `<p class="notice">${f.rendering ? "The film is still rendering: see progress on the Jobs page." : "No film file yet."}</p>
      ${MODE === "online" && !f.rendering ? `<p class="film-actions"><button class="danger" id="del-film">Delete this film</button></p>` : ""}`}
    ${f.has_video ? `<div id="shots-slot"><div class="panel"><p class="section-title">Shots</p><p class="muted">Loading…</p></div></div>` : ""}
    ${f.engine === "ae" ? `<div id="sound-slot"></div>` : ""}
    ${tiersHtml(f.tiers)}
    ${f.treatment_html ? `<h2>Script (TREATMENT)</h2><div class="panel md">${f.treatment_html}</div>` : ""}
    ${f.credits ? `<h2>Third-party assets (CREDITS)</h2><pre class="log">${esc(f.credits)}</pre>` : ""}</div>
    ${f.has_video ? `<div class="film-side" id="film-side"><aside class="shot-pane sh-inspector film-inspector" id="sh-pane" aria-label="Inspector"><div class="insp-head"><p class="section-title">Inspector</p><p class="muted small">Loading…</p></div></aside></div>` : ""}</div>`;
  const acts = document.getElementById("film-actions"), side = document.getElementById("film-side");
  if (acts && side) side.appendChild(acts);
  if (f.has_video) filmShots(name, f);
  if (f.engine === "ae") filmSound(name);
  const del = document.getElementById("del-film");
  if (del) del.onclick = async () => {
    if (!confirm("Delete this film for good?")) return;
    try { await send("DELETE", `/films/${encodeURIComponent(name)}`); location.hash = "#/films"; } catch (e) { alert(e.message); }
  };
}

// ---------- shots and shot notes on the film page (specs/029) ----------
const SHOT_STATUS = { none: "No notes", ok: "No issue", fix: "Needs fix", fixed: "Fixed" };
const SHOT_FILTERS = [["all", "All"], ["fix", "Needs fix"], ["fixed", "Fixed"], ["none", "No notes"]];
/** m:ss.s @param {number} t */
const mss1 = (t) => { const m = Math.floor(t / 60), s = t - 60 * m; return `${m}:${s.toFixed(1).padStart(4, "0")}`; };
/** The Shots section's state (one film page at a time). @type {any} */
let SH = null;

/** @param {string} name @param {any} f */
async function filmShots(name, f) {
  const slot = document.getElementById("shots-slot");
  if (!slot) return;
  const path = `/films/${encodeURIComponent(name)}`;
  let r;
  try { r = await get(`${path}/shots`); }
  catch (e) { slot.innerHTML = `<div class="panel"><p class="section-title">Shots</p><p class="error">${esc(e.message)}</p></div>`; return; }
  const noInspector = () => { // no shot marks: back to one column, Download / Delete under the film again
    const a = document.getElementById("sh-pane"), acts = document.getElementById("film-actions"), fp = document.getElementById("film-player");
    if (a) a.remove();
    if (acts && fp && fp.parentNode) fp.parentNode.insertBefore(acts, fp.nextSibling);
    $app.classList.remove("wide-film");
  };
  if (r.missing || !r.valid) noInspector();
  if (r.missing) {
    slot.innerHTML = `<div class="panel" id="shots"><p class="section-title">Shots</p><p>This film has no shot marks yet.</p>
      <p class="muted">Make them from the film's page (no new render): <code>sh bin/studio shots export ${esc(name)}</code></p></div>`;
    return;
  }
  if (!r.valid) {
    slot.innerHTML = `<div class="panel" id="shots"><p class="section-title">Shots</p><p class="fail">The shot marks file (shots.json) is not valid:</p>
      <ul class="plain">${r.problems.map((/** @type {any} */ p) => `<li>${p.row ? `Row ${p.row}` : "File"} · ${esc(p.rule)}: ${esc(p.detail)}</li>`).join("")}</ul></div>`;
    return;
  }
  SH = { name, path, api: API + path, f, shots: r.shots, stamp: r.video_stamp, duration: r.duration, sel: 0, filter: "all",
    doc: { version: 1, shots: {} }, base: "", orphans: [], stopper: 0, selfSeek: false, prev: null, pending: [], draft: "", drafts: /** @type {Record<string, {text: string, pending: string[]}>} */ ({}), live: /** @type {Record<string, {id: string, at: number | null}>} */ ({}), liveTimer: 0, pv: /** @type {HTMLVideoElement | null} */ (null),
    pin: true, notesError: "", pps: 34 };
  slot.innerHTML = `<div class="panel shots" id="shots">
    <div class="shots-head"><p class="section-title">Shots</p><span class="muted small">${r.shots.length} shots · ${mss1(r.duration || 0)}</span></div>
    <div class="timeline" id="sh-timeline" role="group" aria-label="Shots on the timeline"></div>
    <div class="sh-legend small muted" id="sh-legend"></div>
    <div class="chips sh-filters" id="sh-filters" role="group" aria-label="Filter shots"></div>

    <div class="sh-strip-wrap">
      <div class="row sh-strip-tools"><label class="small muted sh-zoom">Zoom <input type="range" id="sh-zoom" min="10" max="160" step="1" value="34" aria-label="Timeline zoom"></label>
        <span class="small muted" id="sh-zoom-val">34px/s</span><span class="small muted sh-strip-count">${r.shots.length} shots · ${mss1(r.duration || 0)}</span></div>
      <div class="sh-strip-scroll" id="sh-strip-scroll"><div class="sh-ruler" id="sh-ruler"></div><ol class="sh-strip" id="sh-list"></ol></div>
    </div>
    <div id="sh-orphans"></div>
    <div class="sh-claude"><p class="section-title">Fix with Claude</p>
      <div id="sh-fix"></div>
      <p class="muted small">${(f.engine === "ae" || f.engine === "remotion") && MODE === "online" ? "Or paste" : "Paste"} this into your Claude Code chat. Claude lists the open notes, fixes those shots, renders again, replaces the video and ticks each note with a short reply.</p>
      <div class="row"><code id="sh-claude-text">${esc(`Sửa theo ghi chú phim ${name}`)}</code><button type="button" id="sh-claude-copy">Copy</button></div></div>
  </div>`;
  // the shot player takes the film player's place at the top of the page
  const fp = document.getElementById("film-player");
  if (fp) {
    fp.innerHTML = `<div class="sh-canvas" id="sh-canvas"></div>`;
    // the shot strip (and its filters) sits right under the player: click a shot and watch it without scrolling
    const strip = document.querySelector("#shots .sh-strip-wrap"), filters = document.getElementById("sh-filters");
    if (strip) { fp.appendChild(strip); const tools = strip.querySelector(".sh-strip-tools"); if (filters && tools) tools.prepend(filters); }
    if (window.ResizeObserver) new ResizeObserver(() => alignInspector()).observe(fp);
    window.addEventListener("resize", alignInspector);
  }
  const zm = /** @type {HTMLInputElement} */ (document.getElementById("sh-zoom"));
  zm.oninput = () => { SH.pps = +zm.value; /** @type {HTMLElement} */ (document.getElementById("sh-zoom-val")).textContent = `${SH.pps}px/s`; drawList(); };
  const cp = /** @type {HTMLButtonElement} */ (document.getElementById("sh-claude-copy"));
  cp.onclick = () => copyCommand(cp, `Sửa theo ghi chú phim ${name}`);
  // the selected shot plays in the shot pane itself: one video element kept across redraws (moved, not rebuilt)
  const pv = document.createElement("video");
  pv.id = "sh-pane-video"; pv.className = "sh-pane-video"; pv.controls = true; pv.preload = "metadata"; pv.playsInline = true;
  pv.src = `${SH.api}/video?v=${encodeURIComponent(SH.stamp || "")}`;
  if (f.has_subtitles) { const tr = document.createElement("track"); tr.kind = "subtitles"; tr.srclang = "vi"; tr.label = "Subtitles"; tr.src = `${SH.api}/subtitles.vtt`; tr.default = true; pv.appendChild(tr); }
  pv.addEventListener("loadedmetadata", () => { if (SH && SH.pv === pv && pv.currentTime < 0.01) { SH.selfSeek = true; pv.currentTime = SH.shots[SH.sel].t0 + 0.04; } }, { once: true });   // show the real first frame
  pv.addEventListener("seeking", () => { if (!SH || SH.selfSeek) return; stopShot(); });
  pv.addEventListener("seeked", () => { if (SH) SH.selfSeek = false; });
  ["play", "pause", "ended"].forEach((ev) => pv.addEventListener(ev, playButtonState));
  SH.pv = pv;
  drawShots();
  loadNotes();
}
/** The "Fix with Claude" button of an After Effects film in the app (specs/032 FR-010): a fix job on the open notes,
 * or why it cannot start (not AE, no open notes, the desktop app has no AE), or the run in progress. */
function drawFix() {
  const box = document.getElementById("sh-fix");
  if (!box || !SH) return;
  const f = SH.f;
  if ((f.engine !== "ae" && f.engine !== "remotion") || MODE !== "online") { box.innerHTML = ""; return; }
  const open = Object.values(SH.doc.shots || {}).reduce((k, /** @type {any} */ sh) => k + (sh.notes || []).filter((/** @type {any} */ n) => !n.done).length, 0);
  if (f.lot) {
    box.innerHTML = `<p><button type="button" class="primary" disabled>Fixing…</button> <span class="small">Claude is fixing ${f.lot.notes.length} note${f.lot.notes.length === 1 ? "" : "s"}
      (marked <span class="sh-lot-badge">in this fix</span>). New notes wait for the next run. <a href="#/jobs/${esc(f.lot.job)}">Follow the job</a></span></p>`;
    return;
  }
  const why = !f.ae_ready ? (f.ae_message || "After Effects is not ready on this computer.") : open ? "" : "No open notes: write what is wrong in a shot first.";
  box.innerHTML = `<p><button type="button" class="primary" id="sh-fix-go"${why ? " disabled" : ""}>Fix with Claude</button>
    <span class="small ${why ? "muted" : ""}">${why ? esc(why) : `Claude fixes ${Math.min(open, 10)} open note${open === 1 ? "" : "s"}${open > 10 ? ` (the first 10 in film order; ${open - 10} wait for the next run)` : ""}, rebuilds only those shots in ${f.engine === "remotion" ? "Remotion" : "After Effects"} and replaces the video (the previous one is kept).`}</span></p>
    <p class="error small" id="sh-fix-err" hidden></p>`;
  const go = /** @type {HTMLButtonElement | null} */ (document.getElementById("sh-fix-go"));
  if (go) go.onclick = async () => {
    go.disabled = true;
    try {
      const r = await send("POST", `${SH.path}/fix`, {});
      SH.f.lot = { job: r.job, notes: r.notes };
      drawFix(); drawNotes();
    } catch (e) {
      const err = /** @type {HTMLElement} */ (document.getElementById("sh-fix-err"));
      err.textContent = /** @type {Error} */ (e).message; err.hidden = false; go.disabled = false;
    }
  };
}
/** A film changed on the server (video replaced, notes answered). Only the open page of that film reacts.
 * @param {Event} e */
function onFilmUpdated(e) {
  let id = "";
  try { id = JSON.parse(/** @type {MessageEvent} */ (e).data).id; } catch { return; }
  if (!SH || SH.name !== id || !location.hash.startsWith("#/films/")) return;
  if (SH.liveRefresh) clearTimeout(SH.liveRefresh);
  SH.liveRefresh = setTimeout(() => { SH.liveRefresh = 0; refreshFilmLive(); }, 300);
}
/** The right column (Inspector, then Download / Delete) spans exactly the shot player: from the top of the video to the
 * Prev / Play / Next row. Long notes scroll inside the Inspector. Off on narrow screens (one column). */
function alignInspector() {
  const side = document.getElementById("film-side"), pl = document.getElementById("film-player"), lay = document.querySelector(".film-layout");
  const insp = document.getElementById("sh-pane"), acts = document.getElementById("film-actions");
  if (!side || !insp) return;
  if (!pl || !lay || !$app.classList.contains("wide-film") || window.innerWidth <= 1100) { side.style.marginTop = ""; insp.style.height = ""; return; }
  const pr = pl.getBoundingClientRect();
  side.style.marginTop = `${Math.max(0, Math.round(pr.top - lay.getBoundingClientRect().top))}px`;
  const gap = acts && acts.parentNode === side ? acts.getBoundingClientRect().height + 12 : 0;
  insp.style.height = `${Math.max(260, Math.round(pr.height - gap))}px`;
}
/** True while the person is typing a note or editing one: their box is never rebuilt under them. */
const typingNote = () => !!(document.activeElement && (document.activeElement.id === "sh-note" || document.activeElement.classList.contains("sh-edit-box"))) || !!document.querySelector(".sh-edit-box");
async function refreshFilmLive() {
  if (!SH) return;
  if (SH.f && (SH.f.engine === "ae" || SH.f.engine === "remotion")) {
    try { const f = await get(SH.path); SH.f.lot = f.lot; SH.f.ae_ready = f.ae_ready; SH.f.ae_message = f.ae_message; drawFix(); } catch { /* next event */ }
  }
  try {
    const n = await get(`${SH.path}/notes`);
    if (n.base !== SH.base && !SH.liveTimer) {
      SH.doc = n.doc; SH.base = n.base; SH.orphans = n.orphans || [];
      drawTimeline(); drawFilters(); drawList(); drawOrphans();
      if (typingNote()) refreshPaneStatus(); else drawNotes();
    }
  } catch { /* next event tries again */ }
  try {
    const r = await get(`${SH.path}/shots`);
    if (r.video_stamp && r.video_stamp !== SH.stamp) {
      SH.pendingVideo = r;
      const main = /** @type {HTMLVideoElement | null} */ (document.getElementById("film-video"));
      if ((SH.pv && !SH.pv.paused) || (main && !main.paused)) newVersionBar(true); else applyNewVideo();
    }
  } catch { /* next event tries again */ }
}
/** "A new version of the film is ready" while a video is playing; the person loads it when they want. @param {boolean} on */
function newVersionBar(on) {
  let bar = document.getElementById("sh-newver");
  if (!on) { if (bar) bar.remove(); return; }
  if (bar) return;
  const slot = document.getElementById("shots-slot");
  if (!slot) return;
  bar = document.createElement("div");
  bar.id = "sh-newver"; bar.className = "notice sh-newver"; bar.setAttribute("role", "status");
  bar.innerHTML = `<span>A new version of the film is ready.</span> <button type="button" class="primary" id="sh-newver-load">Load it</button>`;
  slot.prepend(bar);
  /** @type {HTMLElement} */ (bar.querySelector("#sh-newver-load")).onclick = () => applyNewVideo();
}
/** Swap in the replaced video (both players), its shot marks and small pictures; the selected shot stays. */
function applyNewVideo() {
  const r = SH.pendingVideo;
  if (!r) return;
  SH.pendingVideo = null;
  SH.stamp = r.video_stamp;
  if (r.valid) { SH.shots = r.shots; SH.duration = r.duration; SH.sel = Math.min(SH.sel, SH.shots.length - 1); }
  SH.prev = null; SH.f.has_prev = true;
  const src = `${SH.api}/video?v=${encodeURIComponent(SH.stamp)}`;
  const main = /** @type {HTMLVideoElement | null} */ (document.getElementById("film-video"));
  if (main) { main.pause(); main.src = src; main.load(); }
  if (SH.pv) {
    stopShot(); SH.pv.pause();
    const t0 = SH.shots[SH.sel] ? SH.shots[SH.sel].t0 : 0, pv = SH.pv;
    pv.addEventListener("loadedmetadata", () => { SH.selfSeek = true; pv.currentTime = t0 + 0.04; }, { once: true });
    pv.src = src; pv.load();
  }
  newVersionBar(false);
  if (typingNote()) { drawTimeline(); drawFilters(); drawList(); } else drawShots();
}
async function loadNotes() {
  try {
    const n = await get(`${SH.path}/notes`);
    SH.doc = n.doc; SH.base = n.base; SH.orphans = n.orphans || [];
  } catch (e) { SH.notesError = e.message; }
  drawShots();
}
/** Copy, falling back to a selected text box when the clipboard API is refused; "Copied" for 1.5 s.
 * @param {HTMLButtonElement} btn @param {string} text */
async function copyCommand(btn, text) {
  let ok = false;
  try { await navigator.clipboard.writeText(text); ok = true; } catch {
    const t = document.createElement("textarea");
    t.value = text; t.setAttribute("readonly", ""); t.style.position = "fixed"; t.style.opacity = "0";
    document.body.appendChild(t); t.select();
    try { ok = document.execCommand("copy"); } catch { ok = false; }
    t.remove();
  }
  if (!ok) { prompt("Copy this:", text); return; }
  btn.textContent = "Copied";
  setTimeout(() => { btn.textContent = "Copy"; }, 1500);
}
/** @returns {HTMLVideoElement | null} */
/** The video the Shots section drives: the shot pane's own player. @returns {HTMLVideoElement | null} */
const shotVideo = () => (SH && SH.pv) ? SH.pv : /** @type {HTMLVideoElement | null} */ (document.getElementById("film-video"));
/** Status of a shot by id (US2 fills the notes book). @param {string} id */
const shotStatus = (id) => ((SH && SH.doc.shots[id]) || {}).status || "none";
/** @param {any} s */
const shotThumb = (s, w) => `${SH.api}/shots/thumbs/${s.n}/${w}.jpg?v=${encodeURIComponent(SH.stamp || "")}`;
/** img tag that retries every second while the server is still cutting the small pictures (202) */
const thumbImg = (s, w, cls = "") => `<img class="sh-thumb ${cls}" data-src="${shotThumb(s, w)}" alt="" loading="lazy">`;
/** @param {ParentNode} root */
function wireThumbs(root) {
  root.querySelectorAll("img.sh-thumb[data-src]").forEach((el) => {
    const img = /** @type {HTMLImageElement} */ (el), src = img.dataset.src || "";
    let tries = 0;
    img.onerror = () => { if (++tries <= 60) setTimeout(() => { img.src = `${src}&r=${tries}`; }, 1000); };
    img.onload = () => { img.classList.add("ok"); };
    img.src = src;
    img.removeAttribute("data-src");
  });
}
function drawShots() { drawTimeline(); drawFilters(); drawList(); drawPane(); drawOrphans(); }
function drawTimeline() {
  const el = document.getElementById("sh-timeline");
  if (!el) return;
  el.innerHTML = SH.shots.map((/** @type {any} */ s, /** @type {number} */ i) => `<button type="button" class="sh-cell st-${shotStatus(s.id)}${i === SH.sel ? " on" : ""}"
    style="flex-grow:${Math.max(0.001, s.t1 - s.t0).toFixed(3)}" data-i="${i}" title="Shot ${s.n} · ${mss1(s.t0)}–${mss1(s.t1)} · ${esc(SHOT_STATUS[shotStatus(s.id)])}"
    aria-label="Shot ${s.n}, ${esc(SHOT_STATUS[shotStatus(s.id)])}"></button>`).join("");
  el.querySelectorAll("button").forEach((b) => b.addEventListener("click", () => selectShot(+(/** @type {HTMLElement} */ (b).dataset.i || 0), true)));
  const lg = document.getElementById("sh-legend");
  if (lg) lg.innerHTML = ["fix", "fixed", "ok", "none"].map((k) => `<span><i class="sw st-${k}"></i>${SHOT_STATUS[k]}</span>`).join("")
    + `<span><i class="sw sw-on"></i>Selected</span>`;
}
function shotCounts() {
  /** @type {Record<string, number>} */
  const c = { all: SH.shots.length, fix: 0, fixed: 0, none: 0, ok: 0 };
  for (const s of SH.shots) c[shotStatus(s.id)]++;
  return c;
}
function drawFilters() {
  drawFix();                       // the open-note count of "Fix with Claude" follows every change of the notes
  const el = document.getElementById("sh-filters");
  if (!el) return;
  const c = shotCounts();
  el.innerHTML = SHOT_FILTERS.map(([k, label]) => `<button type="button" class="chip${SH.filter === k ? " on" : ""}" data-f="${k}" aria-pressed="${SH.filter === k}">${label}<span>${c[k]}</span></button>`).join("");
  el.querySelectorAll("button").forEach((b) => b.addEventListener("click", () => { SH.filter = /** @type {HTMLElement} */ (b).dataset.f; drawFilters(); drawList(); }));
}
/** Open notes of a shot. @param {string} id */
const openNotes = (id) => ((SH.doc.shots[id] || {}).notes || []).filter((/** @type {any} */ n) => !n.done);
function drawList() {
  const el = document.getElementById("sh-list"), ruler = document.getElementById("sh-ruler");
  if (!el) return;
  const pps = SH.pps || 34, all = SH.filter === "all";
  const rows = SH.shots.map((/** @type {any} */ s, /** @type {number} */ i) => ({ s, i }))
    .filter((/** @type {any} */ x) => all || shotStatus(x.s.id) === SH.filter);
  el.innerHTML = rows.length ? rows.map(({ s, i }) => {
    const st = shotStatus(s.id), open = openNotes(s.id), w = Math.max(44, Math.round((s.t1 - s.t0) * pps)) - (all ? 2 : 0);
    const tip = `Shot ${s.n} · ${mss1(s.t0)}–${mss1(s.t1)} · ${(s.t1 - s.t0).toFixed(1)} s · ${SHOT_STATUS[st]}${open.length ? ` · ${open.length} open: ${String(open[0].text || "(picture)").slice(0, 80)}` : ""}`;
    return `<li class="sh-row sh-clip${i === SH.sel ? " on" : ""}" data-i="${i}" tabindex="0" role="button" aria-label="${esc(tip)}" title="${esc(tip)}" style="width:${w}px">
      <span class="sh-thumbs">${thumbImg(s, "a")}${w >= 90 ? thumbImg(s, "b") : ""}${w >= 140 ? thumbImg(s, "c") : ""}</span>
      <span class="sh-n">${s.n}</span>${open.length ? `<span class="sh-dot" aria-hidden="true">${open.length}</span>` : ""}
      <span class="sh-stripe st-${st}"></span>
    </li>`;
  }).join("") : `<li class="muted">No shots with this status.</li>`;
  if (ruler) { // a time ruler under the clips while the whole film shows (filters break the time line)
    ruler.hidden = !all;
    const step = pps >= 20 ? 5 : 10, total = SH.duration || (SH.shots.length ? SH.shots[SH.shots.length - 1].t1 : 0);
    let t = 0, h = "";
    for (; t <= total; t += step) h += `<span style="left:${Math.round(t * pps)}px">${Math.floor(t / 60)}:${String(Math.round(t % 60)).padStart(2, "0")}</span>`;
    ruler.innerHTML = h; ruler.style.width = `${Math.ceil(total * pps)}px`;
  }
  el.querySelectorAll("li.sh-row").forEach((li) => {
    const go = () => selectShot(+(/** @type {HTMLElement} */ (li).dataset.i || 0), true);
    li.addEventListener("click", go);
    li.addEventListener("keydown", (e) => { if (/** @type {KeyboardEvent} */ (e).key === "Enter" || /** @type {KeyboardEvent} */ (e).key === " ") { e.preventDefault(); go(); } });
  });
  wireThumbs(el);
  if (document.getElementById("sh-msg")) unsavedHint();
}
/** @param {number} i @param {boolean} seek */
function selectShot(i, seek) {
  // each shot keeps its own unsaved note (text and pictures): it never follows you to another shot
  const was = SH.shots[SH.sel];
  if (was) flushLive();
  if (was) { if ((SH.draft || "").trim() || SH.pending.length) SH.drafts[was.id] = { text: SH.draft || "", pending: SH.pending }; else delete SH.drafts[was.id]; }
  SH.sel = Math.max(0, Math.min(SH.shots.length - 1, i));
  const d = SH.drafts[SH.shots[SH.sel].id];
  SH.draft = d ? d.text : ""; SH.pending = d ? d.pending : [];
  stopShot();
  document.querySelectorAll("#sh-timeline .sh-cell").forEach((b) => b.classList.toggle("on", /** @type {HTMLElement} */ (b).dataset.i === String(SH.sel)));
  document.querySelectorAll("#sh-list .sh-row").forEach((b) => b.classList.toggle("on", /** @type {HTMLElement} */ (b).dataset.i === String(SH.sel)));
  const onClip = document.querySelector("#sh-list .sh-row.on");
  if (onClip) onClip.scrollIntoView({ block: "nearest", inline: "nearest" });
  drawPane();
  const v = shotVideo();
  if (seek && v) { v.pause(); SH.selfSeek = true; v.currentTime = SH.shots[SH.sel].t0 + 0.04; }   // just inside the shot: the cut frame belongs to the shot before
}
function stopShot() { if (SH && SH.stopper) { cancelAnimationFrame(SH.stopper); SH.stopper = 0; } }
/** Play one shot from its start and stop at its end (research R4). @param {HTMLVideoElement} v @param {number} t0 @param {number} t1 */
function playRange(v, t0, t1) {
  if (v === shotVideo()) { stopShot(); SH.selfSeek = true; }
  v.currentTime = t0;
  v.play().catch(() => {});
  const tick = () => {
    if (v.currentTime >= t1 - 0.03 || v.ended) { v.pause(); if (v === shotVideo()) SH.stopper = 0; return; }
    const id = requestAnimationFrame(tick);
    if (v === shotVideo()) SH.stopper = id;
  };
  const id = requestAnimationFrame(tick);
  if (v === shotVideo()) SH.stopper = id;
}
function drawPane() {
  const el = document.getElementById("sh-pane"), cv = document.getElementById("sh-canvas");
  if (!el || !cv) return;
  const s = SH.shots[SH.sel], st = shotStatus(s.id);
  cv.innerHTML = `<div class="sh-media" id="sh-media"></div>
    <div class="row sh-nav"><button type="button" id="sh-prev"${SH.sel === 0 ? " disabled" : ""} aria-label="Previous shot">← Prev</button>
      <button type="button" class="primary sh-roundbtn" id="sh-play" aria-label="Play this shot" title="Play this shot"></button>
      <button type="button" id="sh-next"${SH.sel === SH.shots.length - 1 ? " disabled" : ""} aria-label="Next shot">Next →</button>
      <span class="small muted sh-range">${mss1(s.t0)}–${mss1(s.t1)} · ${(s.t1 - s.t0).toFixed(1)} s</span></div>`;
  const nn = ((SH.doc.shots[s.id] || {}).notes || []).length;
  el.innerHTML = `<div class="insp-head">
      <p class="section-title">Inspector</p>
      <div class="sh-pane-head insp-title"><strong>Shot ${s.n}</strong><span class="badge st-badge st-${st}">${SHOT_STATUS[st]}</span></div>
      <div class="insp-tags"><span class="tag">${esc(s.id)}</span><span class="tag">${mss1(s.t0)}–${mss1(s.t1)}</span><span class="tag">${(s.t1 - s.t0).toFixed(1)} s</span>${s.set ? `<span class="tag">${esc(s.set)}</span>` : ""}<span class="tag">${nn} note${nn === 1 ? "" : "s"}</span></div>
    </div>
    ${SH.f.has_prev ? `<div class="insp-sec sh-prev"><button type="button" class="insp-btn" id="sh-prev-version"><span aria-hidden="true">↺</span> Watch the previous version</button><div id="sh-prev-slot"></div></div>` : ""}
    <div id="sh-notes"></div>`;
  const media = cv.querySelector("#sh-media");
  if (media && SH.pv) media.appendChild(SH.pv);   // no poster: the small strip picture blown up looks blurred; the real frame shows
  drawNotes();
  wireThumbs(el);
  zoomable(el);
  /** @type {HTMLElement} */ (cv.querySelector("#sh-prev")).onclick = () => selectShot(SH.sel - 1, true);
  /** @type {HTMLElement} */ (cv.querySelector("#sh-next")).onclick = () => selectShot(SH.sel + 1, true);
  /** @type {HTMLElement} */ (cv.querySelector("#sh-play")).onclick = () => {
    const v = shotVideo();
    if (!v) return;
    if (!v.paused) { stopShot(); v.pause(); playButtonState(); return; }      // playing: the button is a pause button
    playRange(v, s.t0, s.t1);
  };
  playButtonState();
  const pv = /** @type {HTMLElement | null} */ (el.querySelector("#sh-prev-version"));
  if (pv) pv.onclick = () => playPrevious(s.id);
}
/** "▶ Play this shot" while stopped; a round pause button while the shot plays (click it to stop). */
function playButtonState() {
  const b = document.getElementById("sh-play"), v = shotVideo();
  if (!b || !v) return;
  const playing = !v.paused && !v.ended;
  b.setAttribute("aria-label", playing ? "Pause" : "Play this shot");
  b.title = playing ? "Pause" : "Play this shot";
  b.innerHTML = playing ? '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><rect x="6" y="5" width="4" height="14" rx="1" fill="currentColor"/><rect x="14" y="5" width="4" height="14" rx="1" fill="currentColor"/></svg>'
    : '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path d="M8 5.5v13a1 1 0 0 0 1.5.86l10.5-6.5a1 1 0 0 0 0-1.72L9.5 4.64A1 1 0 0 0 8 5.5z" fill="currentColor"/></svg>';
}
/** The same shot (by id) in the one previous video kept by `film replace` (FR-014a). @param {string} id */
async function playPrevious(id) {
  const slot = document.getElementById("sh-prev-slot");
  if (!slot) return;
  try {
    if (!SH.prev) SH.prev = await get(`${SH.path}/shots?prev=1`);
  } catch (e) { slot.innerHTML = `<p class="small fail">${esc(e.message)}</p>`; return; }
  const ps = (SH.prev.shots || []).find((/** @type {any} */ x) => x.id === id);
  if (!ps) { slot.innerHTML = `<p class="small muted">This shot is not in the previous version.</p>`; return; }
  slot.innerHTML = `<p class="small muted">Previous version · shot ${ps.n} · ${mss1(ps.t0)}–${mss1(ps.t1)}</p>
    <video id="sh-prev-video" class="sh-prev-video" controls muted preload="metadata" src="${SH.api}/video?prev=1"></video>`;
  const v = /** @type {HTMLVideoElement} */ (slot.querySelector("video"));
  const main = shotVideo();
  if (main) { stopShot(); main.pause(); }
  const go = () => playRange(v, ps.t0, ps.t1);
  if (v.readyState >= 1) go(); else v.addEventListener("loadedmetadata", go, { once: true });
}

/** One note as a list item. @param {any} n @param {string} sid @param {boolean} canEdit */
function noteHtml(n, sid, canEdit) {
  const s = SH.shots.find((/** @type {any} */ x) => x.id === sid);
  const at = n.at === null || n.at === undefined ? "" : s
    ? `<button type="button" class="link sh-at" data-at="${s.t0 + n.at}" title="Jump to ${mss1(s.t0 + n.at)} in the film">at ${mss1(n.at)}</button>`
    : `<span class="muted">at ${mss1(n.at)}</span>`;
  return `<li class="sh-note${n.done ? " done" : ""}" data-id="${esc(n.id)}">
    ${canEdit ? `<input type="checkbox" class="sh-done" ${n.done ? "checked" : ""} aria-label="Fixed" title="Fixed">` : `<span>${n.done ? "✓" : "•"}</span>`}
    <div class="sh-note-body">
      <div class="sh-note-text">${at} ${esc(n.text)}</div>
      ${n.images && n.images.length ? `<div class="sh-note-imgs">${n.images.map((/** @type {string} */ f) => `<img src="${SH.api}/notes/images/${esc(f)}" data-zoom alt="Picture of this note">`).join("")}</div>` : ""}
      ${n.reply ? `<div class="sh-reply small"><strong>Claude:</strong> ${esc(n.reply)}</div>` : ""}
      ${SH.f && SH.f.lot && (SH.f.lot.notes || []).includes(n.id) ? `<span class="sh-lot-badge small">in this fix</span>` : ""}
      <div class="muted small">${esc(n.by || "")} · ${when(n.updated || n.created)}</div>
    </div>
    ${canEdit ? `<div class="sh-note-tools"><button type="button" class="link sh-edit">Edit</button><button type="button" class="link danger sh-del">Delete</button></div>` : ""}
  </li>`;
}
function drawNotes() {
  const el = document.getElementById("sh-notes");
  if (!el) return;
  const s = SH.shots[SH.sel], sh = SH.doc.shots[s.id] || { status: "none", notes: [] }, st = sh.status || "none";
  el.innerHTML = `${SH.notesError ? `<p class="error">${esc(SH.notesError)}</p>` : ""}
    <div class="insp-sec"><p class="insp-label">Status</p><div class="seg sh-status" role="group" aria-label="Shot status">${["ok", "fix", "fixed"].map((k) => `<button type="button" data-st="${k}" class="${st === k ? "on" : ""}" aria-pressed="${st === k}">${SHOT_STATUS[k]}</button>`).join("")}</div></div>
    <div class="insp-sec"><p class="insp-label">Notes</p><ul class="sh-notes">${(sh.notes || []).filter((/** @type {any} */ n) => !SH.live[s.id] || n.id !== SH.live[s.id].id).map((/** @type {any} */ n) => noteHtml(n, s.id, true)).join("") || (SH.live[s.id] ? "" : `<li class="muted small">No notes on this shot yet.</li>`)}</ul></div>
    <div class="insp-sec sh-add"><p class="insp-label">Add a note</p>
      <textarea id="sh-note" maxlength="2000" rows="3" placeholder="What is wrong in this shot? Type it (saved as you type) or paste a screenshot with Ctrl+V.">${esc(SH.draft || "")}</textarea>
      <div class="sh-pending" id="sh-pending"></div>
      <div class="row sh-add-row">
        <label class="check"><input type="checkbox" id="sh-pin"${SH.pin ? " checked" : ""}> <span>Pin to current time</span></label>
        <label class="button sh-file">Add picture<input type="file" id="sh-file" accept="image/png,image/jpeg,image/webp" hidden></label>
        <span class="muted small" id="sh-count">${(SH.draft || "").length}/2000</span>
        <button type="button" id="sh-add" title="Keep this note and start another one for this shot">New note</button>
      </div>
      <p class="small" id="sh-msg" role="status"></p>
    </div>`;
  drawPending();
  unsavedHint();
  zoomable(el);
  const ta = /** @type {HTMLTextAreaElement} */ (el.querySelector("#sh-note"));
  ta.addEventListener("input", () => { SH.draft = ta.value; /** @type {HTMLElement} */ (el.querySelector("#sh-count")).textContent = `${ta.value.length}/2000`; unsavedHint(); scheduleLive(); });
  ta.addEventListener("blur", () => flushLive());
  ta.addEventListener("paste", (e) => {
    const items = Array.from(/** @type {ClipboardEvent} */ (e).clipboardData?.items || []).filter((it) => it.kind === "file" && it.type.startsWith("image/"));
    if (!items.length) return;                     // text goes into the box as usual
    e.preventDefault();
    items.forEach((it) => { const f = it.getAsFile(); if (f) addPicture(f); });
  });
  const pin = /** @type {HTMLInputElement} */ (el.querySelector("#sh-pin"));
  pin.onchange = () => { SH.pin = pin.checked; };
  const file = /** @type {HTMLInputElement} */ (el.querySelector("#sh-file"));
  file.onchange = () => { Array.from(file.files || []).forEach(addPicture); file.value = ""; };
  /** @type {HTMLElement} */ (el.querySelector("#sh-add")).onclick = () => addNote();
  el.querySelectorAll(".sh-status button").forEach((b) => b.addEventListener("click", () => {
    const k = /** @type {HTMLElement} */ (b).dataset.st;
    saveNotes((doc) => { const x = doc.shots[s.id] || (doc.shots[s.id] = { status: "none", status_by: "auto", notes: [] }); x.status = k; x.status_by = "user"; });
  }));
  wireNoteItems(el, s.id);
}
/** Ticks, edits, deletes and jumps of the notes under `root` (a shot's pane or the gone-shots list). @param {ParentNode} root @param {string} sid */
function wireNoteItems(root, sid) {
  /** @param {any} doc @param {string} id */
  const find = (doc, id) => { const ns = (doc.shots[sid] || {}).notes || []; return { ns, i: ns.findIndex((/** @type {any} */ n) => n.id === id) }; };
  root.querySelectorAll(".sh-note").forEach((li) => {
    const id = /** @type {HTMLElement} */ (li).dataset.id || "";
    const done = /** @type {HTMLInputElement | null} */ (li.querySelector(".sh-done"));
    if (done) done.onchange = () => saveNotes((doc) => { const { ns, i } = find(doc, id); if (i >= 0) ns[i].done = done.checked; });
    const del = /** @type {HTMLElement | null} */ (li.querySelector(".sh-del"));
    if (del) del.onclick = () => {
      if (!confirm("Delete this note?")) return;
      saveNotes((doc) => { const { ns, i } = find(doc, id); if (i >= 0) ns.splice(i, 1); });
    };
    const edit = /** @type {HTMLElement | null} */ (li.querySelector(".sh-edit"));
    if (edit) edit.onclick = () => {
      const body = /** @type {HTMLElement} */ (li.querySelector(".sh-note-text"));
      const cur = find(SH.doc, id);
      if (cur.i < 0) return;
      body.innerHTML = `<textarea maxlength="2000" rows="3" class="sh-edit-box">${esc(cur.ns[cur.i].text)}</textarea>
        <div class="row"><button type="button" class="primary sh-save">Save</button><button type="button" class="sh-cancel">Cancel</button></div>`;
      const box = /** @type {HTMLTextAreaElement} */ (body.querySelector("textarea"));
      box.focus();
      /** @type {HTMLElement} */ (body.querySelector(".sh-cancel")).onclick = () => drawShots();
      /** @type {HTMLElement} */ (body.querySelector(".sh-save")).onclick = () => {
        const text = box.value;
        saveNotes((doc) => { const { ns, i } = find(doc, id); if (i >= 0) ns[i].text = text; });
      };
    };
    const at = /** @type {HTMLElement | null} */ (li.querySelector(".sh-at"));
    if (at) at.onclick = () => { const v = shotVideo(); if (v) { stopShot(); v.currentTime = +(at.dataset.at || 0); } };
  });
}
/** After a save made while typing: the shot's badge and status buttons, without rebuilding the note box. */
function refreshPaneStatus() {
  const s = SH.shots[SH.sel];
  if (!s) return;
  const st = shotStatus(s.id), b = document.querySelector("#sh-pane .sh-pane-head .badge");
  if (b) { b.className = `badge st-badge st-${st}`; b.textContent = SHOT_STATUS[st]; }
  const cur = (SH.doc.shots[s.id] || {}).status || "none";
  document.querySelectorAll("#sh-notes .sh-status button").forEach((x) => { const on = /** @type {HTMLElement} */ (x).dataset.st === cur; x.classList.toggle("on", on); x.setAttribute("aria-pressed", String(on)); });
}
function drawPending() {
  const el = document.getElementById("sh-pending");
  if (!el) return;
  el.innerHTML = SH.pending.map((/** @type {string} */ f, /** @type {number} */ i) => `<span class="sh-pend"><img src="${SH.api}/notes/images/${esc(f)}" data-zoom alt="Picture to add">
    <button type="button" class="link" data-i="${i}" aria-label="Remove this picture">×</button></span>`).join("");
  zoomable(el);
  el.querySelectorAll("button[data-i]").forEach((b) => b.addEventListener("click", () => { SH.pending.splice(+(/** @type {HTMLElement} */ (b).dataset.i || 0), 1); drawPending(); flushLive(); }));
}
/** Save state of the note being typed: "Saving…" while a save waits, then "Saved". */
function unsavedHint() {
  const m = document.getElementById("sh-msg");
  if (!m || (m.textContent && !m.dataset.unsaved)) return;
  const dirty = !!((SH.draft || "").trim() || SH.pending.length), cur = SH.shots[SH.sel];
  m.dataset.unsaved = "1"; m.className = "small muted";
  m.textContent = SH.liveTimer ? "Saving…" : (dirty && cur && SH.live[cur.id] ? "Saved" : "");
}
function scheduleLive() {
  if (SH.liveTimer) clearTimeout(SH.liveTimer);
  SH.liveTimer = setTimeout(() => { SH.liveTimer = 0; flushLive(); }, 1000);
  unsavedHint();
}
/** Typing is the note (no Add button): create the shot's note on the first save, then keep updating that same note;
 * an emptied box removes it. Called after 1 s without typing, on a picture, on leaving the box and on switching shots. */
function flushLive() {
  if (SH.liveTimer) { clearTimeout(SH.liveTimer); SH.liveTimer = 0; }
  const s = SH.shots[SH.sel];
  if (!s) return;
  const text = (SH.draft || "").trim().slice(0, 2000), images = SH.pending.slice();
  let live = SH.live[s.id];
  if (!live) {
    if (!text && !images.length) { unsavedHint(); return; }
    const v = shotVideo();
    let at = null;
    if (SH.pin && v && v.currentTime >= s.t0 && v.currentTime <= s.t1) at = Math.round((v.currentTime - s.t0) * 10) / 10;
    live = SH.live[s.id] = { id: "n-" + Array.from(crypto.getRandomValues(new Uint8Array(4)), (b) => b.toString(16).padStart(2, "0")).join(""), at };
  }
  const id = live.id, at = live.at, sid = s.id;
  if (!text && !images.length) delete SH.live[sid];
  saveNotes((doc) => {
    const x = doc.shots[sid] || (doc.shots[sid] = { status: "none", status_by: "auto", notes: [] });
    const i = x.notes.findIndex((/** @type {any} */ n) => n.id === id);
    if (!text && !images.length) { if (i >= 0) x.notes.splice(i, 1); return; }
    if (i < 0) x.notes.push({ id, at, text, images, done: false });
    else { x.notes[i].text = text; x.notes[i].images = images; }
  }, () => unsavedHint(), true);
}
/** @param {string} text @param {boolean} [bad] */
function shotMsg(text, bad = false) {
  const m = document.getElementById("sh-msg");
  if (m) { m.dataset.unsaved = ""; m.className = `small ${bad ? "fail" : "muted"}`; m.textContent = text; }
}
/** Upload one picture (pasted or chosen) for the note being written. @param {File} file */
async function addPicture(file) {
  const pend = SH.pending;                          // the picture belongs to the shot it was added on
  if (pend.length >= 4) { shotMsg("A note can have up to 4 pictures.", true); return; }
  if (file.size > 10 * 1024 * 1024) { shotMsg("The picture is larger than 10 MB.", true); return; }
  shotMsg("Adding the picture…");
  const fd = new FormData();
  fd.append("file", file, file.name || "pasted.png");
  try {
    const r = await fetch(`${SH.api}/notes/images`, { method: "POST", headers: { "X-Studio": "1" }, body: fd });
    const body = await r.json().catch(() => ({}));
    if (!r.ok) throw failed(r, body);
    pend.push(body.file);
    drawPending();
    shotMsg("");
    if (pend === SH.pending) flushLive();
  } catch (e) { shotMsg(e.message, true); }
}
function addNote() {
  const s = SH.shots[SH.sel];
  if (!(SH.draft || "").trim() && !SH.pending.length) { shotMsg("Type the note or paste a picture first.", true); return; }
  if ((SH.draft || "").length > 2000) { shotMsg("A note can have up to 2,000 characters.", true); return; }
  flushLive();
  delete SH.live[s.id]; delete SH.drafts[s.id];
  SH.draft = ""; SH.pending = [];
  drawPane();
}
/** Save the notes book with the fingerprint read (FR-009); on "changed" apply the same change to the new book once.
 * @param {(doc: any) => void} op @param {() => void} [ok] @param {boolean} [quiet] keep the pane (and the box being typed in) */
async function saveNotes(op, ok, quiet = false) {
  /** @param {string} base @param {any} doc */
  const put = async (base, doc) => {
    const r = await fetch(`${SH.api}/notes`, { method: "PUT", headers: { "Content-Type": "application/json", "X-Studio": "1" },
      body: JSON.stringify({ base, doc }) });
    return { r, body: await r.json().catch(() => ({})) };
  };
  let doc = structuredClone(SH.doc);
  op(doc);
  try {
    let { r, body } = await put(SH.base, doc);
    if (r.status === 409 && body.error && body.error.current) {
      doc = structuredClone(body.error.current.doc);
      op(doc);
      ({ r, body } = await put(body.error.current.base, doc));
      if (r.status === 409) {
        await loadNotes();
        shotMsg("Someone else just changed these notes; they were loaded again. Try once more.", true);
        return;
      }
    }
    if (!r.ok) throw failed(r, body);
    SH.doc = body.doc; SH.base = body.base;
    if (ok) ok();
    if (quiet) { drawTimeline(); drawFilters(); drawList(); refreshPaneStatus(); } else drawShots();
  } catch (e) { shotMsg(e.message, true); }
}
function drawOrphans() {
  const el = document.getElementById("sh-orphans");
  if (!el) return;
  if (!SH.orphans.length) { el.innerHTML = ""; return; }
  el.innerHTML = `<div class="sh-gone"><p class="section-title">Notes of shots that are gone</p>
    <p class="muted small">These shots are not in the film's shot marks any more. Their notes are kept.</p>
    ${SH.orphans.map((/** @type {string} */ id) => `<div class="sh-gone-shot" data-sid="${esc(id)}"><strong>${esc(id)}</strong>
      <ul class="sh-notes">${((SH.doc.shots[id] || {}).notes || []).map((/** @type {any} */ n) => noteHtml(n, id, true)).join("")}</ul></div>`).join("")}</div>`;
  el.querySelectorAll(".sh-gone-shot").forEach((g) => wireNoteItems(g, /** @type {HTMLElement} */ (g).dataset.sid || ""));
  zoomable(el);
}

// ---------- the channel's cast library (specs/034 US3) ----------
/** @param {string} ch @param {string} id @param {string|number} v @param {string} f */
const libFile = (ch, id, v, f) => `${API}/cast-library/${encodeURIComponent(ch)}/${encodeURIComponent(id)}/v${v}/${encodeURIComponent(f)}`;
async function pageCastLib() {
  const lib = await get("/cast-library");
  const intro = head("Browse", "Cast", "Characters approved in a film and saved to their channel. A later film uses them as they are, without a new cast review.");
  if (!lib.available) {
    $app.innerHTML = `${intro}<p class="panel muted">The channel's cast lives in the studio app. Start it with <code>sh bin/studio app start</code> and open the page it prints.</p>`;
    return;
  }
  const chans = lib.channels.filter((/** @type {any} */ c) => c.characters.length);
  $app.innerHTML = intro + (chans.length ? chans.map((/** @type {any} */ ch) => `<h2>${esc(ch.channel)}</h2><div class="grid cast-lib">
    ${ch.characters.map((/** @type {any} */ c) => `<a class="panel card" href="#/cast/${encodeURIComponent(ch.channel)}/${encodeURIComponent(c.id)}">
      <img src="${libFile(ch.channel, c.id, c.latest, c.id === "group" ? "group.jpg" : "front.jpg")}" alt="" loading="lazy" onerror="this.style.visibility='hidden'">
      <strong>${esc(c.name)}</strong>
      <span class="muted small">${esc(CAST_ROLE[c.role] || c.role || "")} · v${c.latest} · rig ${esc(c.rig || "–")}</span>
      <span class="muted small">Approved ${esc((c.approved_at || "").slice(0, 10))} · ${c.films.length} film${c.films.length === 1 ? "" : "s"}</span>
      ${c.new_rig ? `<span class="chip warn">New rig version: ${esc(c.new_rig)}</span>` : ""}
      ${c.pending ? `<span class="chip acc">v${c.pending} waits for approval</span>` : c.preview ? `<span class="chip acc">Preview ready</span>` : ""}</a>`).join("")}</div>`).join("")
    : `<p class="panel muted">No characters saved yet. Approve a cast with "Save approved characters to the channel's cast" ticked.</p>`);
}
/** The pictures of one library sheet, grouped. @param {string} ch @param {string} id @param {string|number} v @param {any[]} frames */
function libSheet(ch, id, v, frames) {
  return CAST_GROUPS.map(([k, l]) => {
    const fs = frames.filter((/** @type {any} */ f) => f.group === k && f.file);
    return fs.length ? `<h3>${esc(l)}</h3><div class="frames">${fs.map((/** @type {any} */ f) => `<figure class="fr ${k === "pose" || k === "walk" ? "tall" : ""} ${k === "group" ? "wide" : ""}">
      ${f.file.endsWith(".mp4") ? `<video src="${libFile(ch, id, v, f.file)}" autoplay muted loop playsinline aria-label="${esc(f.label)}"></video>`
        : `<img src="${libFile(ch, id, v, f.file)}" alt="${esc(f.label)}" loading="lazy">`}<figcaption>${esc(f.label)}</figcaption></figure>`).join("")}</div>` : "";
  }).join("") || `<p class="muted">No pictures.</p>`;
}
/** @param {string} ref */
async function pageCastChar(ref) {
  const [ch, id] = ref.split("/");
  const url = `/cast-library/${encodeURIComponent(ch)}/${encodeURIComponent(id)}`;
  const g = await get(url);
  const c = g.character, frames = (g.sheet && g.sheet.frames) || [];
  const look = palette(c).map(([k, h]) => `<dt>${esc(k)}</dt><dd><span class="sw" style="background:${esc(h)}"></span><span class="muted num">${esc(h)}</span></dd>`).join("");
  const pv = g.preview, pd = g.pending;
  const compare = (/** @type {string} */ title, /** @type {string|number} */ v, /** @type {any} */ x, /** @type {string} */ act) => `<section class="panel lib-compare">
      <div class="row spread"><h2>${title}</h2><div class="row">${act}</div></div>
      <div class="lib-two"><div><p class="muted small">Approved: v${g.v} · rig ${esc(c.rig || "–")}</p>${libSheet(ch, id, g.v, frames)}</div>
        <div><p class="muted small">New: v${esc(String(v))} · rig ${esc((x.character || {}).rig || "–")}</p>${libSheet(ch, id, v, (x.sheet || {}).frames || [])}</div></div>
      ${x.notes ? `<ul class="cast-notes">${Object.values(x.notes.characters || {}).flatMap((/** @type {any} */ y) => y.notes || []).map((/** @type {any} */ n) => `<li><b>${esc(n.text)}</b><br><small class="muted">Claude: ${esc(n.reply || "no answer")}</small></li>`).join("")}</ul>` : ""}
    </section>`;
  const busy = g.job ? `<p class="notice small">Claude is redrawing this character: <a href="#/jobs/${esc(g.job)}">see the job</a>.</p>` : "";
  $app.innerHTML = `${back("#/cast", "Cast")}${head(esc(ch), esc(c.name || id), `${esc(CAST_ROLE[c.role] || c.role || "")} · version ${g.v} · rig ${esc(c.rig || "–")} · approved ${esc(((c.approved || {}).at || "").slice(0, 10))}${c.approved && c.approved.film ? ` in ${esc(c.approved.film)}` : ""}`)}
    ${busy}
    ${g.new_rig && !pv && !g.job ? `<div class="notice row spread"><span><span class="chip warn">New rig version</span> ${esc(g.new_rig)} can draw this character too (for example a new view). Films keep v${g.v} until you update.</span>
      <button class="btn small" id="lib-preview">Preview with ${esc(g.new_rig)}</button></div>` : ""}
    ${pv ? compare(`Preview with the new rig`, `${pv.v}.preview`, pv, `<button class="primary small" id="lib-update">Update ${esc(c.name || id)}</button>`) : ""}
    ${pd ? compare(`Version ${pd.v} waits for your approval`, pd.v, pd, `<button class="primary small" id="lib-approve">Approve v${pd.v}</button>`) : ""}
    <p class="small fail" id="lib-msg" role="status"></p>
    <div class="cast-split"><div class="cast-sheet">${libSheet(ch, id, g.v, frames)}
      ${look ? `<h3>Look</h3><dl class="spec">${look}</dl>` : ""}
      <h3>Films</h3><p>${(c.films || []).map((/** @type {string} */ f) => esc(f)).join(", ") || "–"}</p>
      <h3>Versions</h3><ul class="small">${g.versions.map((/** @type {any} */ v) => `<li>v${v.v} · rig ${esc(v.rig || "–")} · ${v.approved_at ? `approved ${esc(v.approved_at.slice(0, 10))}` : "waiting for approval"}</li>`).join("")}</ul>
      <div class="notebox"><p><b>Notes for ${esc(c.name || id)}</b> <span class="muted small">· Claude redraws the character from them; the result is a new version for you to approve (films keep v${g.v} until then)</span></p>
        <textarea id="lib-note" maxlength="2000" placeholder="e.g. Make the beanie a bit bigger" aria-label="Note for the character"></textarea>
        <div class="row spread"><span class="muted small">Needs After Effects open on this computer.</span><button class="btn small" id="lib-fix" ${g.job ? "disabled" : ""}>Send to Claude</button></div></div>
    </div></div>`;
  const msg = /** @type {HTMLElement} */ (document.getElementById("lib-msg"));
  /** @param {string} id @param {string} path @param {any} body */
  const act = (id, path, body) => {
    const btn = /** @type {HTMLButtonElement | null} */ (document.getElementById(id));
    if (!btn) return;
    btn.onclick = async () => {
      if (typeof body === "function") { body = body(); if (!body) return; }
      btn.disabled = true; msg.textContent = "";
      try { const r = await post(`${url}/${path}`, body); if (r.job) { location.hash = `#/jobs/${r.job}`; return; } pageCastChar(ref); }
      catch (err) { msg.textContent = /** @type {Error} */ (err).message; btn.disabled = false; }
    };
  };
  act("lib-preview", "preview", { rig: g.new_rig });
  act("lib-update", "update", {});
  act("lib-approve", "approve", {});
  act("lib-fix", "fix", () => {
    const t = /** @type {HTMLTextAreaElement} */ (document.getElementById("lib-note")).value.trim();
    if (!t) { msg.textContent = "Write the note first."; return null; }
    return { notes: [t] };
  });
}
/** [(label, #hex)] of a library character (cast.palette in Python). @param {any} c @returns {[string, string][]} */
function palette(c) {
  const specs = c.kind === "group" ? (c.members || []) : [c.spec || {}];
  /** @type {[string, string][]} */ const out = []; const seen = new Set();
  for (const s of specs) for (const k of ["hoodie", "pants", "shoes", "headColor", "rimColor", "stripe", "tie"]) {
    const v = s[k];
    if (typeof v === "string" && !seen.has(v.toLowerCase())) { seen.add(v.toLowerCase()); out.push([k, v]); }
  }
  return out;
}

async function pageSets() {
  const { sets } = await get("/sets");
  $app.innerHTML = `${head("Browse", "Measurements", "Frame-by-frame measurements of the reference video sets you learned from.")}${sets.length ? `<ul class="jobs">${sets.map((s) => `<li><a class="panel job" href="#/sets/${esc(s.set)}">
      <strong>${esc(s.set)}</strong><span class="muted">${s.measured}/${s.videos} videos measured</span>
      <span class="muted">${s.media_removed ? "Reference videos deleted" : MODE === "online" ? "Learning in progress" : "Reference videos still on this machine"}</span></a></li>`).join("")}</ul>`
    : `<p class="panel muted">No reference sets yet.</p>`}`;
}

async function pageSet(name) {
  const s = await get(`/sets/${encodeURIComponent(name)}`);
  const sh = await get(`/sets/${encodeURIComponent(name)}/sheets`);
  const sum = s.summary || {};
  const groups = Object.entries(sum.by_orientation || {}).map(([o, g]) => `<h2>${esc({ landscape: "Landscape", portrait: "Portrait", square: "Square" }[o] || o)} · ${g.videos} video${g.videos === 1 ? "" : "s"}</h2>
    <div class="swatches">${(g.palette || []).map((c) => `<span class="swatch" title="${esc(c.hex)} ${Math.round(c.share * 100)}%" style="background:${esc(c.hex)}"></span>`).join("")}</div>
    <table><tr><th>Measure</th><th>Median</th><th>Min</th><th>Max</th></tr>
    ${Object.entries(g.metrics).map(([k, m]) => `<tr><td title="${esc(k)}">${esc(METRIC[k] || k)}</td><td class="num">${num(m.median)}</td><td class="num">${num(m.min)}</td><td class="num">${num(m.max)}</td></tr>`).join("")}</table>`).join("");
  const warns = [sum.low_count_warning && "Fewer than 5 videos: conclusions are less reliable.",
    (sum.dispersion_warnings || []).length && `Large spread: ${sum.dispersion_warnings.join(", ")}.`,
    (sum.no_speech || []).length && `No speech found: ${sum.no_speech.join(", ")}.`,
    (sum.audio_unverified || []).length && `Original audio not confirmed: ${sum.audio_unverified.join(", ")}.`].filter(Boolean);
  const vids = Object.keys(sh.sheets || {});
  $app.innerHTML = `${back("#/sets", "Measurements")}${head("Measurements", esc(s.set), `${sum.videos_measured ?? 0} videos · ${num(sum.measured_seconds, 1)} seconds measured`)}
    ${warns.map((w) => `<p class="notice">${esc(w)}</p>`).join("")}${groups || '<p class="muted">No summary yet.</p>'}
    <h2>Contact sheets (one tile every 2 seconds)</h2>${sh.removed ? '<p class="muted">Deleted together with the reference videos.</p>' : `
      <div class="row"><select id="sv">${vids.map((v) => `<option>${esc(v)}</option>`).join("")}</select>
      <button id="prev">←</button><span id="pos" class="muted"></span><button id="next">→</button></div>
      <p><img id="sheet" class="shot" data-zoom alt="Contact sheet"></p>`}`;
  if (!sh.removed) {
    let i = 0;
    const show = () => {
      const files = sh.sheets[(/** @type {HTMLInputElement} */ (document.getElementById("sv"))).value]; i = Math.max(0, Math.min(i, files.length - 1));
      (/** @type {HTMLImageElement} */ (document.getElementById("sheet"))).src = `${API}/sets/${encodeURIComponent(name)}/sheets/${files[i]}`;
      document.getElementById("pos").textContent = `${i + 1}/${files.length} · seconds ${i * 2}–${i * 2 + 2}`;
    };
    document.getElementById("sv").onchange = () => { i = 0; show(); };
    document.getElementById("prev").onclick = () => { i--; show(); };
    document.getElementById("next").onclick = () => { i++; show(); };
    show();
  }
  zoomable($app);
}

/** A learned style takes only the rendering engine (camera, character rig, focus set-up) from a library style. */
const ENGINE_TIP = "The look and rules come from the measured videos; only the rendering engine (camera, character rig, focus set-up) is taken from this library style.";

async function pageStyles() {
  const { styles } = await get("/styles");
  $app.innerHTML = `${head("Browse", "My styles", "Styles you learned and saved in my-styles/, ready for making films.")}${styles.length ? `<div class="grid">${styles.map((s) => `<article class="panel card my-card" data-slug="${esc(s.slug)}" data-sel="${esc(s.slug)}" tabindex="0">
      ${s.has_styleframe ? `<img src="${API}/styles/${esc(s.slug)}/styleframe" alt="">` : ""}
      <p><strong>${esc(s.en || s.slug)}</strong><br><span class="muted"${s.source === "learned" ? ` title="${ENGINE_TIP}"` : ""}>${s.source === "learned" ? "engine from" : "based on"} ${s.based_on_in_library
        ? `<a class="base-link" href="#/library/${esc(s.based_on)}">${esc(s.based_on)}</a>` : esc(s.based_on || "–")}${s.source === "learned" ? " · learned from videos" : ""}</span></p>
      <div class="use-row">${useBtn(s.en || s.slug, s.slug)}</div></article>`).join("")}</div>`
    : `<p class="panel muted">No styles yet. Learn one by telling Claude: “Learn the style of the channel …”.</p>`}`;
  (/** @type {NodeListOf<HTMLElement>} */ ($app.querySelectorAll(".my-card"))).forEach((c) => {
    const open = () => { location.hash = `#/styles/${c.dataset.slug}`; };
    c.onclick = (e) => { if (!(/** @type {Element} */ (e.target)).closest("a, button")) open(); };   // the base link and the button do their own thing
    c.onkeydown = (e) => { if (e.key === "Enter" && e.target === c) open(); };
  });
  wireUse($app);
  selectMode({ noun: "style", path: (n) => `/styles/${encodeURIComponent(n)}`, reload: pageStyles });
}

async function pageStyle(slug) {
  const s = await get(`/styles/${encodeURIComponent(slug)}`);
  const ref = s.reference || {};
  $app.innerHTML = `${back("#/styles", "My styles")}${head(esc(slug), esc(s.en || slug), `<span${s.source === "learned" ? ` title="${ENGINE_TIP}"` : ""}>${s.source === "learned" ? "Engine from" : "Based on"}</span> ${s.based_on_in_library ? `<a href="#/library/${esc(s.based_on)}">${esc(s.based_on)}</a>` : esc(s.based_on || "–")} · ${s.source === "learned" ? `learned from ${ref.videos ?? "?"} videos, ${num(ref.measured_seconds, 0)} seconds measured` : "custom style"}${s.created ? ` · saved ${esc(s.created)}` : ""}`)}
    <div class="use-row">${useBtn(s.en || slug, slug)}</div>
    ${s.has_styleframe ? `<p><img class="shot" data-zoom src="${API}/styles/${esc(slug)}/styleframe" alt="Proof frame"></p>` : ""}
    <h2>STYLE.md</h2><div class="panel md">${s.style_html}</div>
    ${s.evidence_html ? `<h2>Evidence</h2><div class="panel md">${s.evidence_html}</div>` : ""}`;
  zoomable($app); wireUse($app);
}

// ---------- style library (004) ----------
let libHash = "#/library";
async function pageLibrary() {
  const lib = await get("/library");
  const params = new URLSearchParams(location.hash.split("?")[1] || "");
  let group = params.get("group") || "", q = params.get("q") || "";
  if (!lib.installed) {
    $app.innerHTML = `${head("Browse", "Library", "")}<p class="notice">The style library is not installed yet. Run <code>sh bin/studio setup</code>, then reload this page.</p>`;
    return;
  }
  const n = lib.styles.length;
  $app.innerHTML = `${head("Browse", "Library", `${n} styles from the pinned library (version ${esc(lib.version)}). Pick one, then make a film with it in Claude Code.`)}
    ${lib.posters.have < lib.posters.total ? `<p class="notice">Posters: ${lib.posters.have}/${lib.posters.total}. Run <code>sh bin/studio setup</code> to download the rest.</p>` : ""}
    ${lib.skipped ? `<p class="muted">${lib.skipped} style${lib.skipped === 1 ? " was" : "s were"} skipped because their files are missing or broken.</p>` : ""}
    <div class="lib-tools">
      <label class="search"><svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>
        <input id="lib-q" type="search" placeholder="Search by name or use…" value="${esc(q)}" aria-label="Search styles"></label>
      <div class="chips" id="lib-groups"></div>
    </div>
    <p class="muted" id="lib-count"></p>
    <div class="lib-grid" id="lib-grid"></div>`;
  const chips = document.getElementById("lib-groups"), grid = document.getElementById("lib-grid"), count = document.getElementById("lib-count");
  const card = (s) => `<article class="panel lib-card" data-slug="${esc(s.slug)}" tabindex="0">
      ${s.has_poster ? `<img src="${API}/library/styles/${esc(s.slug)}/poster" alt="" loading="lazy" decoding="async">`
        : `<div class="poster-ph"><span>${esc(s.en)}</span></div>`}
      <div class="lib-body"><p class="lib-num">#${esc(s.num)} · ${esc(s.category)}</p>
        <h3>${esc(s.en)}</h3>
        <p class="lib-film"><em>${esc(s.film)}</em></p><p class="muted lib-line">${esc(s.line)}</p>
        <p class="pills">${s.uses.map((u) => `<span class="pill">${esc(u)}</span>`).join("")}</p>
        <div class="use-row">${useBtn(s.en, s.slug)}</div></div></article>`;
  const draw = () => {
    const words = fold(q).split(/\s+/).filter(Boolean);
    const hits = lib.styles.filter((s) => (!group || s.category === group)
      && words.every((w) => fold([s.en, s.cn, s.slug, ...s.uses].join(" ")).includes(w)));
    chips.innerHTML = [{ name: "", count: n }, ...lib.groups].map((g) =>
      `<button class="chip ${g.name === group ? "on" : ""}" data-g="${esc(g.name)}">${esc(g.name || "All")} <span>${g.count}</span></button>`).join("");
    count.textContent = hits.length === n ? "" : `${hits.length} of ${n} styles`;
    grid.innerHTML = hits.length ? hits.map(card).join("")
      : `<div class="panel empty-results"><p>No styles match.</p><button id="lib-clear">Clear filters</button></div>`;
    const qs = new URLSearchParams(); if (group) qs.set("group", group); if (q) qs.set("q", q);
    libHash = "#/library" + (qs.toString() ? "?" + qs : "");
    if (location.hash !== libHash) history.replaceState(null, "", libHash);
    (/** @type {NodeListOf<HTMLElement>} */ (chips.querySelectorAll(".chip"))).forEach((c) => (c.onclick = () => { group = c.dataset.g; draw(); }));
    document.getElementById("lib-clear")?.addEventListener("click", () => { group = ""; q = ""; (/** @type {HTMLInputElement} */ (document.getElementById("lib-q"))).value = ""; draw(); });
    (/** @type {NodeListOf<HTMLElement>} */ (grid.querySelectorAll(".lib-card"))).forEach((c) => {
      const open = () => { location.hash = `#/library/${c.dataset.slug}`; };
      c.onclick = open; c.onkeydown = (e) => { if (e.key === "Enter" && e.target === c) open(); };
    });
    wireUse(grid);
  };
  document.getElementById("lib-q").addEventListener("input", (e) => { q = (/** @type {HTMLInputElement} */ (e.target)).value; draw(); });
  draw();
}

async function pageLibStyle(slug) {
  const s = await get(`/library/styles/${encodeURIComponent(slug)}`);
  $app.innerHTML = `${back(libHash, "Library")}${head(`#${esc(s.num)} · ${esc(s.category)}`, esc(s.en), `${esc(s.cn)} · <code>${esc(s.slug)}</code>`)}
    <div class="split"><div>
      ${s.has_poster ? `<img class="shot" data-zoom src="${API}/library/styles/${esc(s.slug)}/poster" alt="Poster of ${esc(s.en)}">`
        : `<div class="poster-ph big"><span>${esc(s.en)}</span></div>`}
      <h2>Style rules (STYLE.md)</h2><div class="panel md">${s.style_html}</div>
    </div><aside class="aside panel"><p class="section-title">Demo film</p>
      <p style="font-weight:600;margin:0 0 4px"><em>${esc(s.film)}</em></p>
      <p class="muted" style="margin:0 0 12px">${esc(s.line)}${s.dur ? ` (${num(s.dur, 1)} s)` : ""}</p>
      ${s.github_url ? `<p><a href="${esc(s.github_url)}" target="_blank" rel="noopener">Watch the demo film on GitHub ↗</a></p>` : ""}
      <p class="section-title" style="margin-top:18px">Good for</p>
      <p class="pills">${s.uses.map((u) => `<span class="pill">${esc(u)}</span>`).join("")}</p>
      <div class="use-row">${useBtn(s.en, s.slug)}</div>
    </aside></div>`;
  zoomable($app); wireUse($app);
}

// ---------- online mode: accounts and new films (specs/007) ----------
const field = (id) => /** @type {HTMLInputElement} */ (document.getElementById(id));
function authPage(title, lead, body, foot = "") {
  document.body.classList.add("guest");
  $app.innerHTML = `<div class="auth-wrap"><div class="auth-brand"><span class="logo">F</span><span>Film Studio</span></div>
    <div class="auth panel"><h1>${title}</h1>${lead ? `<p class="muted">${lead}</p>` : ""}${body}
    <p id="msg" class="muted" role="status"></p></div>${foot ? `<div class="auth-foot">${foot}</div>` : ""}</div>`;
}
/** Wire a form: `fn` sends it; its result is shown, an error is shown in red. The button may say what it is
 *  doing while it waits (data-busy="Signing in…"). */
function onSubmit(fn) {
  const form = /** @type {HTMLFormElement} */ ($app.querySelector("form"));
  const msg = document.getElementById("msg");
  form.onsubmit = async (e) => {
    e.preventDefault();
    const btn = /** @type {HTMLButtonElement} */ (form.querySelector("button[type=submit]"));
    const label = btn.textContent;
    btn.disabled = true; msg.className = "muted"; msg.textContent = "";
    if (btn.dataset.busy) btn.textContent = btn.dataset.busy;
    try { const t = await fn(); if (t) msg.textContent = t; } catch (err) { msg.className = "fail"; msg.textContent = err.message; }
    btn.disabled = false; btn.textContent = label;
  };
}
/** Sign in, then come back here (specs/090 FR-007). */
const NOT_NEXT = /^#\/(login|setup|verify\/|forgot|reset\/)|^(#\/?)?$/;
const loginHash = () => NOT_NEXT.test(location.hash) ? "#/login" : `#/login?next=${encodeURIComponent(location.hash)}`;
/** Where signing in leads: only ever a page of this app (it is set as the hash). */
function afterLogin() {
  const next = new URLSearchParams(location.hash.split("?")[1] || "").get("next") || "";
  return next.startsWith("#/") && !NOT_NEXT.test(next) ? next : "#/";
}
async function pageLogin() {
  if (ME) { location.hash = afterLogin(); return; }         // signed in already
  const setup = await get("/auth/setup").catch(() => ({ needed: false }));
  if (setup.needed) { location.hash = "#/setup"; return; }
  authPage("Welcome back", "Sign in to continue.", `<form class="form">
    <label>Email <input id="email" type="email" autocomplete="email" autofocus required></label>
    <label>Password <input id="password" type="password" autocomplete="current-password" required></label>
    <button class="primary wide" type="submit" data-busy="Signing in…">Sign in</button></form>`,
  `Forgot your password? No account? Ask the studio owner.
    <br>You are the owner? On the studio's computer, run <code>sh bin/studio app reset-password</code>
    <br><a href="/terms" target="_blank" rel="noopener">Terms of use and content policy</a>`);
  onSubmit(async () => {
    await post("/auth/login", { email: field("email").value, password: field("password").value });
    await loadMe(); location.hash = afterLogin();
    return "";
  });
}
/** First visit, no owner yet (specs/008 FR-118): the owner account is made here, with the setup code. */
async function pageSetup() {
  const setup = await get("/auth/setup").catch(() => ({ needed: false }));
  if (!setup.needed) { location.hash = "#/login"; return; }
  authPage("Create the owner account", "The studio has no owner yet. This account owns it: it alone sees Admin and AI accounts and can invite other people. Already signed up with this email? Use the same password: that account becomes the owner.", `<form class="form">
    <label>Email <input id="email" type="email" autocomplete="email" autofocus required></label>
    <label>Password <span class="hint">At least 10 characters.</span>
      <input id="password" type="password" autocomplete="new-password" minlength="10" required></label>
    <label>Password again <input id="password2" type="password" autocomplete="new-password" required></label>
    <button class="primary wide" type="submit" data-busy="Creating…">Create the owner account</button></form>`,
  `<a href="#/login">Already set up? Sign in</a>
    <br><a href="/terms" target="_blank" rel="noopener">Terms of use and content policy</a>`);
  onSubmit(async () => {
    if (field("password").value !== field("password2").value) throw new Error("The two passwords differ.");
    await post("/auth/setup", { email: field("email").value, password: field("password").value });
    await loadMe(); location.hash = "#/admin/claude";
    return "";
  });
}
async function pageVerify(token) {
  authPage("Confirm your email", "", "");
  const msg = document.getElementById("msg");
  try {
    await post("/auth/verify", { token });
    msg.innerHTML = 'Your email is confirmed. <a href="#/login">Log in</a> to make your first film.';
    if (ME) { await loadMe(); msg.innerHTML = 'Your email is confirmed. <a href="#/new">Make your first film</a>.'; }
  } catch (e) { msg.className = "fail"; msg.textContent = e.message; }
}
async function pageNew() {
  const params = new URLSearchParams(location.hash.split("?")[1] || "");
  const [lib, mine, chs] = await Promise.all([get("/library"), get("/styles"), get("/channels").catch(() => ({ channels: [] }))]);
  const topicN = Number(params.get("topic") || 0);
  const topic = topicN && params.get("channel")
    ? (await get(`/channels/${encodeURIComponent(params.get("channel") || "")}/topics`).catch(() => ({ topics: [] }))).topics.find((/** @type {any} */ t) => t.n === topicN)
    : null;
  const q = ME.quota.films, left = Math.max(0, q.limit - q.used), max = ME.limits?.film_max_seconds || 60;
  const want = params.get("style") || "";
  const opt = (slug, name, img) => `<label><input type="radio" name="style" value="${esc(slug)}" ${slug === want ? "checked" : ""} required>
      ${img ? `<img src="${img}" alt="" loading="lazy">` : `<div class="poster-ph"><span>${esc(name)}</span></div>`}<span>${esc(name)}</span></label>`;
  const cards = [...mine.styles.map((s) => opt(s.slug, `${s.en || s.slug} (yours)`, s.has_styleframe ? `${API}/styles/${esc(s.slug)}/styleframe` : "")),
    ...(lib.styles || []).map((s) => opt(s.slug, s.en, s.has_poster ? `${API}/library/styles/${esc(s.slug)}/poster` : ""))].join("");
  $app.innerHTML = `${head("Make", "New film", `You have ${left} of ${q.limit} films left this month.`)}
    ${!ME.verified ? `<p class="notice">Confirm your email first: open the link we sent to ${esc(ME.email)}.</p>` : ""}
    ${left === 0 ? `<p class="notice">You have used all your films for this month. They come back on ${when(ME.quota.resets_at)}.</p>` : ""}
    <form class="form panel">
      ${chs.channels.length ? `<label>Channel <span class="hint">One of <a href="#/channels">your channels</a>: its style, length, language, rules and lessons are used.</span>
        <select id="f-channel"><option value="">No channel</option>${chs.channels.map((/** @type {any} */ c) =>
          `<option value="${esc(c.slug)}" ${params.get("channel") === c.slug ? "selected" : ""}>${esc(c.name)} (${esc(c.language)})</option>`).join("")}</select></label>` : ""}
      <label>Style <span class="hint">Pick the look of the film. <a href="#/library">See the whole library</a>.</span></label>
      <div class="pick" role="radiogroup" aria-label="Style">${cards}</div>
      <div class="row" role="radiogroup" aria-label="Picture engine">
        <label class="check"><input type="radio" name="engine" value="page" checked> <span>Drawn by the studio (web page)</span></label>
        <label class="check"><input type="radio" name="engine" value="ae" ${ME.ae && ME.ae.ready ? "" : "disabled"}> <span>After Effects (on this computer)</span></label>
        <label class="check"><input type="radio" name="engine" value="remotion"> <span>Remotion (What If style rigs)</span></label>
        ${ME.ae && !ME.ae.ready ? `<span class="hint">${esc(ME.ae.message || "After Effects is not ready.")}</span>` : ""}</div>
      <div id="rm-opts" class="form" hidden>
        <label class="check"><input id="rm-full" type="checkbox" checked> <span>Make it step by step on this page: Script, Voice, Design, Animatic, Camera, Actions, Board and Video by parts, Sound, Master, Publish, each approved here</span></label>
        <label class="check"><input id="rm-reviewer" type="checkbox"> <span>Let the reviewer agent approve the steps for me (it asks me when unsure; credits stay mine)</span></label>
        <div class="row" role="radiogroup" aria-label="Who draws the video">
          <label class="check"><input type="radio" name="rm-renderer" value="fframes" ${ME.fframes && ME.fframes.ready ? "checked" : "disabled"}> <span>Fast: fframes on the GPU${ME.fframes && ME.fframes.gpu ? ` (${esc(ME.fframes.gpu)})` : ""}, about 4 times quicker</span></label>
          <label class="check"><input type="radio" name="rm-renderer" value="remotion" ${ME.fframes && ME.fframes.ready ? "" : "checked"}> <span>Remotion (Chrome)</span></label>
          ${ME.fframes && !ME.fframes.ready && ME.fframes.message ? `<span class="hint">${esc(ME.fframes.message)}</span>` : ""}</div>
        <label class="check"><input id="rm-stage" type="checkbox" ${ME.blender && ME.blender.ready ? "" : "disabled"}> <span>Flat characters in 3D sets, drawn with Blender on this computer${ME.blender && ME.blender.ready ? ` (${esc(ME.blender.version)}, ${esc(ME.blender.gpu)})` : ""}. Slower: about a second for every frame</span></label>
        ${ME.blender && !ME.blender.ready && ME.blender.message ? `<span class="hint" id="rm-stage-why">${esc(ME.blender.message)}${ME.role === "admin" ? ` · <a href="#/settings/general">Settings</a>` : ""}</span>` : ""}
        <label>Language <span class="hint">The film's words and voice. A channel's language is used when this is left on Auto.</span>
          <select id="rm-lang"><option value="">Auto</option><option value="en">English</option><option value="vi">Tiếng Việt</option></select></label>
        <p class="hint">A style saved from one of your Remotion films (a template) starts the film with its drawings, look and voice.</p></div>
      <label>Your idea <span class="hint">What happens in the film, who is in it, the mood. Up to 2000 characters.</span>
        <textarea id="idea" minlength="3" maxlength="2000" required placeholder="A late-night bánh mì stall in Saigon, told by the old man who runs it.">${topic ? esc(topic.text) : ""}</textarea></label>
      ${topic ? `<p class="muted">From topic #${topic.n} (${esc(topic.verdict)} ${topic.total}/50).</p>` : ""}
      <label>Length in seconds <span class="hint">Up to ${max} seconds.</span>
        <input id="seconds" type="number" min="5" max="${max}" value="${Math.min(30, max)}" required></label>
      <label class="check"><input id="treat" type="checkbox"> <span>Let me review the treatment (the written plan) before the picture is made</span></label>
      ${pointBoxes("f-reviews", ["script", "cast", "camera", "animatic", "shots"])}
      <div><button class="primary" type="submit" ${left === 0 || !ME.verified ? "disabled" : ""}>Make the film (uses 1 credit)</button></div>
    </form><p id="msg" class="muted" role="status"></p>`;
  $app.querySelector("input[name=style]:checked")?.closest("label")?.scrollIntoView({ block: "nearest" });
  const chSel = /** @type {HTMLSelectElement | null} */ (document.getElementById("f-channel"));
  const fillFromChannel = () => {             // the channel's profile fills the form; the customer may still change it
    const c = chs.channels.find((/** @type {any} */ x) => x.slug === chSel?.value);
    if (!c) return;
    const r = /** @type {HTMLInputElement | null} */ ($app.querySelector(`input[name=style][value="${CSS.escape(c.style)}"]`));
    if (r) { r.checked = true; r.closest("label")?.scrollIntoView({ block: "nearest" }); }
    field("seconds").value = String(Math.min(c.seconds, max));
    const on = reviewsOf(c);                              // the channel's review points, changeable for this film (Cast only stops AE films)
    document.querySelectorAll("#f-reviews input").forEach((x) => { /** @type {HTMLInputElement} */ (x).checked = on.includes(/** @type {HTMLInputElement} */ (x).value); });
  };
  if (chSel) { chSel.onchange = fillFromChannel; if (chSel.value) fillFromChannel(); }
  const rmOpts = /** @type {HTMLElement} */ (document.getElementById("rm-opts"));
  $app.querySelectorAll("input[name=engine]").forEach((x) => x.addEventListener("change", () => {
    rmOpts.hidden = /** @type {HTMLInputElement | null} */ ($app.querySelector("input[name=engine]:checked"))?.value !== "remotion"; }));
  const rmStage = /** @type {HTMLInputElement} */ (document.getElementById("rm-stage"));
  const rmBy = (/** @type {string} */ v) => /** @type {HTMLInputElement} */ ($app.querySelector(`input[name=rm-renderer][value=${v}]`));
  rmStage.onchange = () => {                  // specs/087: these films are drawn by the fast path only
    if (rmStage.checked) rmBy("fframes").checked = true;
    rmBy("remotion").disabled = rmStage.checked;
  };
  onSubmit(async () => {
    const style = /** @type {HTMLInputElement | null} */ ($app.querySelector("input[name=style]:checked"));
    if (!style) throw new Error("Pick a style first.");
    const eng = /** @type {HTMLInputElement | null} */ ($app.querySelector("input[name=engine]:checked"));
    const j = await post("/jobs", { kind: "film", style: style.value, idea: field("idea").value.trim(),
      ...(eng && (eng.value === "ae" || eng.value === "remotion") ? { engine: eng.value } : {}),
      ...(eng && eng.value === "remotion" && /** @type {HTMLInputElement} */ (document.getElementById("rm-full")).checked ? { workflow: "full" } : {}),
      ...(eng && eng.value === "remotion" && /** @type {HTMLInputElement} */ (document.getElementById("rm-reviewer")).checked ? { reviewer: true } : {}),
      ...(eng && eng.value === "remotion" ? { renderer: /** @type {HTMLInputElement | null} */ ($app.querySelector("input[name=rm-renderer]:checked"))?.value || "remotion" } : {}),
      ...(eng && eng.value === "remotion" && rmStage.checked ? { look: "stage" } : {}),
      ...(eng && eng.value === "remotion" && /** @type {HTMLSelectElement} */ (document.getElementById("rm-lang")).value ? { language: /** @type {HTMLSelectElement} */ (document.getElementById("rm-lang")).value } : {}),
      seconds: Number(field("seconds").value), review_treatment: field("treat").checked, reviews: pointsOf("f-reviews"),
      ...(chSel && chSel.value ? { channel: chSel.value } : {}),
      ...(topic && chSel && chSel.value === params.get("channel") ? { topic: topic.n } : {}) });
    await loadMe();
    location.hash = `#/jobs/${j.id}`;
    return "";
  });
}

async function pageLearn() {
  const L = ME.limits, q = ME.quota.learns, left = Math.max(0, q.limit - q.used);
  $app.innerHTML = `${head("Learn", "Learn a style", `The studio watches every frame of a few videos, measures the look and sound,
      and writes a style you can make films with. You review it twice on the way. You have ${left} of ${q.limit} learns left this month.`)}
    ${left === 0 ? `<p class="notice">You have used all your learns for this month. They come back on ${when(ME.quota.resets_at)}.</p>` : ""}
    <form class="form panel" id="learn-form">
      <div class="row" role="radiogroup" aria-label="Source">
        <label class="check"><input type="radio" name="src" value="youtube" checked> <span>From a YouTube channel</span></label>
        <label class="check"><input type="radio" name="src" value="upload"> <span>From my own videos</span></label></div>
      <div id="src-youtube" class="form">
        <label>Channel address <span class="hint">For example https://www.youtube.com/@channel-name</span>
          <input id="channel" type="text" inputmode="url" autocomplete="off" placeholder="https://www.youtube.com/@channel-name"></label>
        <label>Number of recent videos <span class="hint">1 to ${L.learn_max_videos}.</span>
          <input id="count" type="number" min="1" max="${L.learn_max_videos}" value="${Math.min(5, L.learn_max_videos)}"></label>
        <label class="check"><input id="rights" type="checkbox"> <span>${esc(L.rights_text)}</span></label>
      </div>
      <div id="src-upload" class="form" hidden>
        <label>Videos <span class="hint">Up to ${L.learn_max_videos} files, ${L.upload_max_mb} MB and ${L.upload_max_minutes} minutes each.
          They are used only for learning, never shown again, and deleted when the job ends.</span>
          <input id="files" type="file" accept="video/*" multiple></label>
        <ul id="up-list" class="uploads"></ul>
      </div>
      <div><button class="primary" type="submit" ${left === 0 ? "disabled" : ""}>Learn the style (uses 1 learn)</button></div>
    </form><p id="msg" class="muted" role="status"></p>`;
  const show = () => {
    const src = /** @type {HTMLInputElement} */ ($app.querySelector("input[name=src]:checked")).value;
    document.getElementById("src-youtube").hidden = src !== "youtube";
    document.getElementById("src-upload").hidden = src !== "upload";
  };
  $app.querySelectorAll("input[name=src]").forEach((r) => r.addEventListener("change", show));
  onSubmit(async () => {
    const src = /** @type {HTMLInputElement} */ ($app.querySelector("input[name=src]:checked")).value;
    let body;
    if (src === "youtube") {
      if (!field("rights").checked) throw new Error(ERR.rights_required);
      body = { kind: "learn", source: "youtube", channel: field("channel").value.trim(), count: Number(field("count").value), rights_confirmed: true };
    } else {
      const files = Array.from(field("files").files || []);
      if (!files.length) throw new Error("Choose at least one video.");
      if (files.length > L.learn_max_videos) throw new Error(ERR.too_many_videos);
      const list = document.getElementById("up-list"), ids = [];
      list.innerHTML = files.map((f, i) => `<li>${esc(f.name)} <progress id="up-${i}" max="100" value="0"></progress></li>`).join("");
      for (const [i, f] of files.entries()) ids.push(await uploadFile(f, /** @type {HTMLProgressElement} */ (document.getElementById(`up-${i}`))));
      body = { kind: "learn", source: "upload", uploads: ids };
    }
    const j = await post("/jobs", body);
    await loadMe();
    location.hash = `#/jobs/${j.id}`;
    return "";
  });
}
/** Send one video with a progress bar; resolves to its upload id. */
function uploadFile(file, bar) {
  return new Promise((resolve, reject) => {
    const x = new XMLHttpRequest(), form = new FormData();
    form.append("file", file);
    x.open("POST", API + "/uploads");
    x.setRequestHeader("X-Studio", "1");
    x.upload.onprogress = (e) => { if (e.lengthComputable) bar.value = Math.round((100 * e.loaded) / e.total); };
    x.onload = () => {
      let body = {};
      try { body = JSON.parse(x.responseText); } catch { /* not JSON */ }
      if (x.status === 201) { bar.value = 100; resolve(/** @type {any} */ (body).upload_id); }
      else reject(new Error(`${file.name}: ${errText(body, x.status)}`));
    };
    x.onerror = () => reject(new Error(`${file.name}: the upload was interrupted.`));
    x.send(form);
  });
}

// ---------- Settings, owner only (specs/007 US3; tabs and Users after neb-creative-tool, specs/008) ----------
const SETTING = [
  ["youtube_daily_units", "YouTube units a day (YouTube gives 10000)", "int"], ["topics_per_day", "Topics per member a day", "int"],
  ["quota_films_default", "Films per month (default)", "int"],
  ["quota_learns_default", "Learns per month (default)", "int"], ["film_max_seconds", "Longest film (seconds)", "int"],
  ["learn_max_videos", "Videos per learn", "int"], ["upload_max_mb", "Upload size (MB)", "int"],
  ["upload_max_minutes", "Upload length (minutes)", "int"], ["job_token_cap", "Token limit per job", "int"],
  ["concurrency", "Jobs at the same time", "int"],
  ["review_timeout_days", "Stop a job after waiting (days)", "int"], ["model", "Claude model (every Claude call of the studio)", "model"],
];
const SETTINGS_TABS = [["general", "General"], ["users", "Users"], ["usage", "Usage"], ["worker", "Worker"], ["tokens", "API tokens"], ["lessons", "Shared lessons"]];
const ROLE = { admin: "Owner", customer: "Member" };
const usd = (v) => `$${Number(v || 0).toFixed(2)}`;
/** A member opened a page of the owner's (like neb-creative-tool's). */
const ownerOnly = () => { $app.innerHTML = `<div class="empty"><h1>Only the owner can open this</h1>
  <p class="muted">AI accounts and settings are managed by the studio owner. Ask them if something there needs changing.</p>
  <p><a class="button primary" href="#/">Back to the studio</a></p></div>`; };
async function pageSettings(tab = "general") {
  if (ME.role !== "admin") return ownerOnly();
  if (!SETTINGS_TABS.some(([k]) => k === tab)) tab = "general";
  const top = `${head("Owner", "Settings", 'How the studio is run. The AI plans themselves are on the <a href="#/admin/claude">AI accounts</a> page.')}
    <div class="tabs" role="tablist">${SETTINGS_TABS.map(([k, label]) =>
      `<a role="tab" href="#/settings/${k}" class="${k === tab ? "on" : ""}" aria-selected="${k === tab}">${label}</a>`).join("")}</div>`;
  if (tab === "users") return settingsUsers(top);
  if (tab === "worker") return settingsWorker(top);
  if (tab === "tokens") {
    $app.innerHTML = `${top}<div id="tokens"></div>`;
    return tokensSection(document.getElementById("tokens"), "admin");
  }
  if (tab === "usage") return settingsUsage(top);
  if (tab === "lessons") return settingsLessons(top);
  const st = await get("/admin/settings");
  // specs/024: the model list comes from the server (tools/models.json), never typed
  const pick = (/** @type {string} */ k, /** @type {string} */ label, /** @type {string[][]} */ choices) =>
    `<label>${label}<select id="s-${k}">${choices.map(([v, l]) => `<option value="${esc(v)}"${st[k] === v ? " selected" : ""}>${esc(l)}</option>`).join("")}</select></label>`;
  const input = ([k, label, t, choices]) => t === "model" ? pick(k, label, (st.models || []).map((m) => [m.id, m.name]))
    : t === "choice" ? pick(k, label, choices)
    : `<label>${label}<input id="s-${k}" type="${t === "text" ? "text" : "number"}" ${t === "num" ? 'step="0.01"' : ""} value="${esc(st[k])}"></label>`;
  const ytKey = `<section class="panel card-pad" id="yt-key"><h2>YouTube key</h2>
    <p class="muted">For scoring topics with YouTube numbers (specs/013). The key is kept on the server and never shown again.
      ${st.youtube_key_set ? `<strong>Key set (…${esc(st.youtube_key_last4)})</strong>` : "<strong>No key yet.</strong>"}
      Units used today: ${st.youtube_units_today ?? 0} of ${st.youtube_daily_units}.</p>
    <div class="row"><input id="yt-key-input" type="password" autocomplete="off" placeholder="Paste a YouTube Data API key"><button id="yt-key-save">Save key</button>
      ${st.youtube_key_set ? `<button class="danger" id="yt-key-del">Remove</button>` : ""}</div><p id="yt-msg" class="muted" role="status"></p></section>`;
  // specs/036: the owner's ElevenLabs key, tried before it is kept; only the last 4 characters come back
  const el = st.elevenlabs || { set: false };
  const elState = !el.set ? "<strong>No key yet.</strong> Voices are read with Kokoro (free, on this machine)."
    : el.status === "invalid" ? `<strong class="fail">Key …${esc(el.last4)} does not work any more.</strong>`
    : `<strong>Key set (…${esc(el.last4)})</strong> · plan ${esc(el.tier || "?")} · ${el.left ?? "?"} of ${el.limit ?? "?"} characters left`
      + (el.reset_at ? ` · resets ${new Date(el.reset_at * 1000).toLocaleDateString()}` : "") + ` · model ${esc(el.model || "")}`;
  const elKey = `<section class="panel card-pad" id="el-key"><h2>ElevenLabs voices</h2>
    <p class="muted">Adds the voices of your ElevenLabs account (your clones too) next to the Kokoro voices. The key is kept
      encrypted on this machine, only the studio's proxy uses it, and it is never shown again. Commercial use of a voice depends
      on your ElevenLabs plan. ${elState}</p>
    <div class="row"><input id="el-key-input" type="password" autocomplete="off" placeholder="Paste an ElevenLabs API key">
      <button id="el-key-save">${el.set ? "Replace key" : "Save key"}</button>
      ${el.set ? `<button id="el-key-test">Test</button><select id="el-model" aria-label="ElevenLabs model">${["eleven_multilingual_v2", "eleven_v3", "eleven_turbo_v2_5", "eleven_flash_v2_5"]
        .map((m) => `<option${m === el.model ? " selected" : ""}>${m}</option>`).join("")}</select><button class="danger" id="el-key-del">Remove</button>` : ""}</div>
    <p id="el-msg" class="muted" role="status"></p></section>`;
  // specs/087: Blender of this computer, for films with flat characters in 3D sets
  const bl = await get("/admin/blender").catch(() => null);
  const blBox = !bl ? "" : `<section class="panel card-pad" id="blender-box"><h2>Blender (3D scenes)</h2>
    <p class="muted">Draws the sets of films with flat characters in 3D sets. Blender is your own install (blender.org); the studio never
      downloads it. <span id="bl-state">${bl.ready ? `<strong class="pass">Ready</strong> · Blender ${esc(bl.version)} · ${esc(bl.gpu)}`
        : `<strong class="fail">Not ready:</strong> ${esc(bl.message || "")}${bl.fix ? ` → ${esc(bl.fix)}` : ""}`}</span></p>
    <div class="form"><label>blender.exe <span class="hint">Leave empty to use the one that is found${bl.found ? ` (${esc(bl.found)})` : ""}.</span>
      <input id="bl-exe" type="text" autocomplete="off" value="${esc(bl.exe)}" placeholder="C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe"></label>
    <label>Work folder <span class="hint">On a Windows drive with free space. Leave empty for the default.</span>
      <input id="bl-work" type="text" autocomplete="off" value="${esc(bl.work)}" placeholder="E:\\blender-work"></label></div>
    <div class="row"><button id="bl-save">Save</button><button id="bl-test">Test</button></div>
    <p id="bl-msg" class="muted" role="status"></p></section>`;
  // specs/037: the sound library on this machine (Sonniss packs, names and text only) and Freesound CC0 for gaps
  const snd = await get("/admin/sound").catch(() => null);
  const fs = (snd && snd.freesound) || { set: false };
  const sndCount = snd ? Object.entries(snd.by_source || {}).map(([k, n]) => `${n} ${esc(k)}`).join(" · ") || "no sounds yet" : "";
  const sndKey = !snd ? "" : `<section class="panel card-pad" id="sound-lib"><h2>Sound library</h2>
    <p class="muted">Sound effects for After Effects films. Add the folders where you unpacked the Sonniss GDC bundles: the
      studio reads only file names and the text inside the files, never the sounds themselves. Sonniss sounds are used in
      your own films only; members' films get CC0 sounds from Freesound. ${sndCount}${snd.broken ? ` · ${snd.broken} broken files` : ""}
      ${snd.index.running ? " · <strong>indexing…</strong>" : snd.index.last ? ` · last index ${snd.index.last.new} new, ${snd.index.last.gone} gone, ${snd.index.last.secs} s` : ""}</p>
    <ul class="plain">${(snd.roots || []).map((r) => `<li><code>${esc(r.path)}</code> <button class="link danger" data-snd-del="${esc(r.path)}">Remove</button></li>`).join("")}</ul>
    <div class="row"><input id="snd-path" type="text" autocomplete="off" placeholder="/mnt/e/SoundLibrary/Sonniss"><button id="snd-add">Add folder</button>
      <button id="snd-index">Index again</button></div>
    <h3>Freesound (CC0 only)</h3>
    <p class="muted">Fills what the library lacks with public-domain (CC0) sounds. Get a free API key at freesound.org/apiv2/apply.
      ${fs.set ? `<strong>Key set (…${esc(fs.last4)})</strong>` : "<strong>No key yet.</strong>"}</p>
    <div class="row"><input id="fs-key-input" type="password" autocomplete="off" placeholder="Paste a Freesound API key">
      <button id="fs-key-save">${fs.set ? "Replace key" : "Save key"}</button>${fs.set ? `<button class="danger" id="fs-key-del">Remove</button>` : ""}</div>
    <p id="snd-msg" class="muted" role="status"></p></section>`;
  $app.innerHTML = `${top}${ytKey}${elKey}${blBox}${sndKey}<section class="panel card-pad"><h2>Studio</h2><p class="muted">Limits for every member, and how many films run at once.</p>
    <form class="form" id="settings"><div class="admin-grid">${SETTING.map(input).join("")}</div>
      <div><button class="primary" type="submit">Save settings</button></div></form><p id="msg" class="muted" role="status"></p></section>`;
  /** @type {HTMLButtonElement} */ (document.getElementById("yt-key-save")).onclick = async () => {
    const msg = document.getElementById("yt-msg");
    try { await send("PUT", "/admin/youtube-key", { key: field("yt-key-input").value.trim() }); pageSettings("general"); }
    catch (e) { msg.className = "fail"; msg.textContent = e.message; }
  };
  const blMsg = document.getElementById("bl-msg");
  const blRun = (/** @type {() => Promise<any>} */ fn) => async () => {
    blMsg.className = "muted"; blMsg.textContent = "Asking Blender…";
    try { await fn(); await loadMe(); pageSettings("general"); } catch (e) { blMsg.className = "fail"; blMsg.textContent = e.message; }
  };
  if (blMsg) {
    /** @type {HTMLElement} */ (document.getElementById("bl-save")).onclick =
      blRun(() => send("PUT", "/admin/blender", { exe: field("bl-exe").value.trim(), work: field("bl-work").value.trim() }));
    /** @type {HTMLElement} */ (document.getElementById("bl-test")).onclick = blRun(() => send("POST", "/admin/blender/test"));
  }
  const elMsg = document.getElementById("el-msg");
  const elRun = (/** @type {() => Promise<any>} */ fn) => async () => {
    elMsg.className = "muted"; elMsg.textContent = "Checking with ElevenLabs…";
    try { await fn(); pageSettings("general"); } catch (e) { elMsg.className = "fail"; elMsg.textContent = e.message; }
  };
  /** @type {HTMLButtonElement} */ (document.getElementById("el-key-save")).onclick =
    elRun(() => send("PUT", "/admin/elevenlabs-key", { key: field("el-key-input").value.trim() }));
  const elTest = document.getElementById("el-key-test");
  if (elTest) elTest.onclick = elRun(() => send("POST", "/admin/elevenlabs-key/test"));
  const elModel = /** @type {HTMLSelectElement} */ (document.getElementById("el-model"));
  if (elModel) elModel.onchange = elRun(() => send("PUT", "/admin/elevenlabs-model", { model: elModel.value }));
  const elDel = document.getElementById("el-key-del");
  if (elDel) elDel.onclick = async () => { if (confirm("Remove the ElevenLabs key? Voices already made stay.")) { await send("DELETE", "/admin/elevenlabs-key"); pageSettings("general"); } };
  const sndMsg = document.getElementById("snd-msg");
  const sndRun = (/** @type {() => Promise<any>} */ fn) => async () => {
    sndMsg.className = "muted"; sndMsg.textContent = "Working…";
    try { await fn(); pageSettings("general"); } catch (e) { sndMsg.className = "fail"; sndMsg.textContent = e.message; }
  };
  const sndAdd = document.getElementById("snd-add");
  if (sndAdd) sndAdd.onclick = sndRun(() => send("POST", "/admin/sound", { path: field("snd-path").value.trim() }));
  const sndIndex = document.getElementById("snd-index");
  if (sndIndex) sndIndex.onclick = sndRun(() => send("POST", "/admin/sound/index"));
  document.querySelectorAll("[data-snd-del]").forEach((b) => {
    /** @type {HTMLElement} */ (b).onclick = sndRun(() => send("DELETE", `/admin/sound?path=${encodeURIComponent(/** @type {HTMLElement} */ (b).dataset.sndDel || "")}`));
  });
  const fsSave = document.getElementById("fs-key-save");
  if (fsSave) fsSave.onclick = sndRun(() => send("PUT", "/admin/sound/freesound-key", { key: field("fs-key-input").value.trim() }));
  const fsDel = document.getElementById("fs-key-del");
  if (fsDel) fsDel.onclick = async () => { if (confirm("Remove the Freesound key? Sounds already fetched stay.")) { await send("DELETE", "/admin/sound/freesound-key"); pageSettings("general"); } };
  const ytDel = document.getElementById("yt-key-del");
  if (ytDel) ytDel.onclick = async () => { if (confirm("Remove the YouTube key?")) { await send("DELETE", "/admin/youtube-key"); pageSettings("general"); } };
  onSubmit(async () => {
    const data = {};
    for (const [k, , t] of SETTING) {
      const el = field(`s-${k}`);
      data[k] = t === "text" || t === "choice" || t === "model" ? el.value.trim() : Number(el.value);
    }
    await send("PUT", "/admin/settings", data);
    return "Saved.";
  });
}

// ---------- Settings → Worker (specs/009 FR-201-FR-206; layout from neb-creative-tool) ----------
let workerTimer = 0;
const secondsAgo = (n) => (n < 60 ? `${n} s` : n < 3600 ? `${Math.round(n / 60)} min` : `${Math.round(n / 3600)} h`);
async function settingsWorker(top) {
  clearTimeout(workerTimer);
  const w = await get("/admin/worker");
  const live = w.workers.filter((x) => x.state === "running");
  const waiting = w.counts.queued + w.counts.waiting_claude + w.counts.waiting_review > 0;
  const head = live.length
    ? pill(`Running · ${live.some((x) => x.busy_with.length) ? "busy" : "idle"}`, "ok", live.some((x) => x.busy_with.length) ? "pulse" : "")
    : w.workers.length ? pill("Not responding", "bad") : pill("Not running", waiting ? "bad" : "warn");
  const rows = w.workers.map((x) => `<li class="beat"><span class="dot ${x.state === "running" ? "on" : "off"}"></span>
      <strong>${esc(x.id)}</strong> <span class="muted">${x.state === "running"
        ? (x.busy_with.length ? `working on ${x.busy_with.map((id) => `<a href="#/jobs/${esc(id)}">${esc(id)}</a>`).join(", ")}` : "idle")
        : "not responding"}</span><span class="muted beat-ago">last beat ${secondsAgo(x.beat_ago_s)} ago</span></li>`).join("");
  const count = (n, label) => `<div class="stat panel"><b>${n}</b><span class="muted">${label}</span></div>`;
  const job = (j) => {
    const long = j.error && j.error.length > 140;
    return `<li><div class="latest-head">${badge(j.status)} <span class="muted">${esc(KIND[j.kind] || j.kind)}</span>
        <a href="#/jobs/${esc(j.id)}"><strong>${esc(j.name)}</strong></a> <span class="muted small">${esc(j.email || "")}</span>
        <span class="muted small latest-time">${j.updated_at ? `${ago(j.updated_at)} ago` : ""}</span></div>
      ${j.error ? `<p class="fail small clamp">${esc(j.error)}</p>${long ? `<details class="small"><summary class="muted">Details</summary><p class="small">${esc(j.error)}</p></details>` : ""}` : ""}</li>`;
  };
  $app.innerHTML = `${top}
    <section class="panel card-pad"><div class="provider-head" style="padding:0"><div><h2>Status</h2>
      <p class="muted">Read every 5 seconds. Starting and stopping the worker stays in the terminal.</p></div>${head}</div>
      ${rows ? `<ul class="beats">${rows}</ul>` : `<p class="notice${waiting ? " warn" : ""}">No worker is running. Start it in a terminal: <code>sh bin/studio online up</code> on the server, or <code>tools/.venv/bin/python tools/runner/worker.py</code> on this machine.</p>`}
      ${w.render ? `<p class="small" data-render="${esc(w.render.mode)}">Rendering: ${w.render.mode === "gpu"
        ? `<strong>GPU</strong> · ${esc(w.render.renderer || "")}`
        : `software · <span class="muted">${esc(w.render.reason || "")}</span>`}</p>` : ""}
      <div class="stats">${count(w.counts.queued, "jobs queued")}${count(w.counts.running, "jobs running")}${count(w.counts.waiting_review, "waiting for review")}${count(w.counts.waiting_claude, "waiting for a Claude account")}</div></section>
    <section class="panel card-pad"><h2>Latest jobs</h2>${w.latest.length ? `<ul class="latest">${w.latest.map(job).join("")}</ul>` : '<p class="muted">No jobs yet.</p>'}</section>`;
  workerTimer = setTimeout(() => { if (/^#\/settings\/worker/.test(location.hash)) route(); }, 5000);
}

/** Ask for a new password in a window of the page (layout from neb-creative-tool). Resolves to it, or "" when cancelled.
 *  @param {string} email @returns {Promise<string>} */
function askPassword(email) {
  const d = document.createElement("dialog");
  d.className = "ask"; d.setAttribute("aria-labelledby", "ask-title");
  d.innerHTML = `<form class="form" method="dialog"><h2 id="ask-title">New password for ${esc(email)}</h2>
    <label>New password <span class="hint">At least 10 characters. Their browsers are signed out.</span>
      <input id="ask-pw" type="password" autocomplete="new-password" minlength="10" maxlength="200" required autofocus></label>
    <div class="row"><button type="submit" class="primary" value="ok">Change password</button>
      <button type="submit" value="" formnovalidate>Cancel</button></div></form>`;
  document.body.append(d);
  d.showModal();
  return new Promise((done) => d.addEventListener("close", () => {
    const pw = d.returnValue === "ok" ? field("ask-pw").value : "";
    d.remove(); done(pw);
  }));
}

/** Settings → Users: people who can sign in (specs/008 FR-112). */
async function settingsUsers(top) {
  const { users, me } = await get("/admin/users");
  const row = (u) => {
    const self = u.id === me;
    const menu = [
      '<button data-act="password">Reset password</button>',
      !self && `<button data-act="role">${u.role === "admin" ? "Make member" : "Make owner"}</button>`,
      `<button data-act="signout">Sign out everywhere</button>`,
      !self && `<button data-act="toggle">${u.disabled ? "Turn on" : "Turn off"}</button>`,
      !self && '<button data-act="remove" class="danger">Remove</button>',
    ].filter(Boolean).join("");
    return `<li data-id="${esc(u.id)}" data-email="${esc(u.email)}" data-role="${u.role}" data-disabled="${u.disabled}">
      <div class="u-name"><strong title="${esc(u.email)}">${esc(u.email)}</strong>${self ? ' <span class="muted">(you)</span>' : ""}</div>
      <div>${pill(ROLE[u.role] || u.role, u.role === "admin" ? "accent" : "")}${u.disabled ? pill("Off", "bad") : ""}</div>
      <div class="muted"><span class="m-label">Last sign-in: </span>${u.last_login_at ? when(u.last_login_at) : "Never"}</div>
      <div class="num" title="Browsers signed in now">${u.sessions}<span class="m-label"> browser${u.sessions === 1 ? "" : "s"} signed in</span></div>
      <div><details class="menu"><summary aria-label="Actions for ${esc(u.email)}">⋯</summary><div class="menu-list">${menu}</div></details></div></li>`;
  };
  $app.innerHTML = `${top}<section class="panel card-pad">
      <h2>People who can sign in</h2>
      <p class="muted"><strong>Owner</strong>: everything, including AI accounts and Settings. <strong>Member</strong>: makes films and learns styles, but cannot see AI accounts or Settings.</p>
      <p><button class="primary" id="add-user">Add user</button></p>
      <form id="user-form" class="user-form" hidden>
        <input id="u-email" type="email" placeholder="Email" aria-label="Email" autocomplete="off" required>
        <input id="u-password" type="password" placeholder="Password (at least 10 characters)" aria-label="Password" autocomplete="new-password" minlength="10" required>
        <select id="u-role" aria-label="Role"><option value="customer">Member</option><option value="admin">Owner</option></select>
        <button class="primary" type="submit">Add</button><button type="button" id="u-cancel">Cancel</button>
      </form>
      <p id="msg" class="muted" role="status"></p>
      <ul class="users"><li class="u-head"><div>User</div><div>Role</div><div>Last sign-in</div><div class="num">Browsers</div><div></div></li>${users.map(row).join("")}</ul>
      <p class="muted small">Give each person their password yourself. They can change it on their account page.</p></section>`;
  const msg = document.getElementById("msg");
  const act = async (fn, done = "") => {
    msg.className = "muted"; msg.textContent = "";
    try { await fn(); await route(); const m = document.getElementById("msg"); if (m && done) m.textContent = done; }
    catch (e) { msg.className = "error"; msg.textContent = e.message; }
  };
  const form = /** @type {HTMLFormElement} */ (document.getElementById("user-form"));
  const addBtn = document.getElementById("add-user");
  addBtn.addEventListener("click", () => { form.hidden = false; addBtn.hidden = true; field("u-email").focus(); });
  document.getElementById("u-cancel").addEventListener("click", () => { form.hidden = true; addBtn.hidden = false; });
  form.onsubmit = (e) => {
    e.preventDefault();
    const email = field("u-email").value.trim();
    act(() => post("/admin/users", { email, password: field("u-password").value,
      role: /** @type {HTMLSelectElement} */ (document.getElementById("u-role")).value }), `Added ${email}. Give them the password.`);
  };
  (/** @type {NodeListOf<HTMLButtonElement>} */ ($app.querySelectorAll(".users button[data-act]"))).forEach((b) => b.addEventListener("click", () => {
    const li = /** @type {HTMLElement} */ (b.closest("li")), id = encodeURIComponent(li.dataset.id), email = li.dataset.email;
    b.closest("details")?.removeAttribute("open");
    const a = b.dataset.act;
    if (a === "password") {
      askPassword(email).then((pw) => {
        if (pw) act(() => send("PUT", `/admin/users/${id}`, { password: pw }), `New password set for ${email}.`);
      });
    }
    if (a === "role") {
      const role = li.dataset.role === "admin" ? "customer" : "admin";
      if (confirm(`Make ${email} ${role === "admin" ? "an owner? Owners see AI accounts and Settings." : "a member?"} They sign in again.`))
        act(() => send("PUT", `/admin/users/${id}`, { role }));
    }
    if (a === "signout") act(() => post(`/admin/users/${id}/signout`), li.dataset.id === me ? "Your other browsers are signed out." : `${email} is signed out everywhere.`);
    if (a === "toggle") {
      const off = li.dataset.disabled !== "true";
      if (!off || confirm(`Turn off ${email}? They are signed out and their running jobs stop.`))
        act(() => send("PUT", `/admin/users/${id}`, { disabled: off }));
    }
    if (a === "remove" && confirm(`Remove ${email}? They are signed out now; their films and styles are erased within 30 days.`))
      act(() => send("DELETE", `/admin/users/${id}`));
  }));
}

/** Settings → Usage: films, learns, tokens and storage per member; calls and tokens per Claude account, member and
 *  day, all from the studio's own record of each call (specs/008 US4). USD only for the API-key part. */
/** The date range of Settings → Usage from the address (specs/033): range=7|30|90, or from/to; default 30 days. */
function usageRange(params) {
  const day = (d) => d.toISOString().slice(0, 10);
  const today = new Date(Date.now() + 7 * 3600_000);                    // Vietnam days, like the studio's tables
  const f = params.get("from") || "", t = params.get("to") || "";
  if (/^\d{4}-\d{2}-\d{2}$/.test(f) && /^\d{4}-\d{2}-\d{2}$/.test(t)) return { from: f, to: t, range: 0 };
  const n = [7, 30, 90].includes(Number(params.get("range"))) ? Number(params.get("range")) : 30;
  return { from: day(new Date(today.getTime() - (n - 1) * 86400_000)), to: day(today), range: n };
}

/** 1234 → "1.2k", 3400000 → "3.4M" for axes (tables and tips show full numbers). */
const short = (v) => (v >= 1e9 ? `${+(v / 1e9).toFixed(1)}B` : v >= 1e6 ? `${+(v / 1e6).toFixed(1)}M` : v >= 1e3 ? `${+(v / 1e3).toFixed(1)}k` : String(v));
const viaColor = (v) => (v === "api" ? "var(--via-api)" : /^plan:[1-5]$/.test(v) ? `var(--via-${v.slice(5)})` : "var(--via-other)");

/** @type {Record<string, any>} what usageChart drew, for usageChartEvents */
const USAGE_CHARTS = {};

/** A stacked bar chart per day, one segment per via (Claude slot or API key), with a legend, tips and a table view.
 * @param {string} id @param {any} use the /admin/usage answer @param {"calls"|"tokens"} metric (switched in place)
 * @param {(v: string) => string} label HTML name of a via */
function usageChart(id, use, metric, label) {
  const rows = use.days_by_via, vias = use.vias;
  const title = metric === "tokens" ? "Tokens per day" : "Requests per day";
  const val = (d, v) => (d.via[v] ? d.via[v][metric] : 0);
  const tot = (d) => vias.reduce((a, v) => a + val(d, v), 0);
  const sums = vias.map((v) => rows.reduce((a, d) => a + val(d, v), 0));
  const kind = `<span class="seg" role="group" aria-label="Show">${[["calls", "Requests"], ["tokens", "Tokens"]].map(([k, n]) =>
    `<button type="button" data-metric="${k}" aria-pressed="${metric === k}">${n}</button>`).join("")}</span>`;
  const head = `<div class="chart-head"><p class="section-title">${title}</p><span class="range" style="margin:0">${kind}
    ${vias.length ? `<button type="button" class="link" data-table="${id}">Show as table</button>` : ""}</span></div>`;
  if (!vias.length) return `<div class="chart" id="${id}">${head}<p class="muted">No Claude calls in this range.</p></div>`;
  const W = 720, H = 220, L = 44, B = 22, T = 8, n = rows.length, cw = (W - L) / n;
  const max = Math.max(1, ...rows.map(tot));
  const step = Math.pow(10, Math.floor(Math.log10(max / 4))) || 1;
  const nice = [1, 2, 2.5, 5, 10].map((m) => m * step).find((x) => x * 4 >= max) || step * 10;
  const top = nice * 4, y = (v) => T + (H - T - B) * (1 - v / top);
  const grid = [0, 1, 2, 3, 4].map((i) => `<line x1="${L}" x2="${W}" y1="${y(nice * i)}" y2="${y(nice * i)}"/>`).join("");
  const yl = [0, 1, 2, 3, 4].map((i) => `<text x="${L - 6}" y="${y(nice * i) + 4}" text-anchor="end">${short(nice * i)}</text>`).join("");
  const every = Math.ceil(n / Math.max(1, Math.floor((W - L) / 56)));
  const bw = Math.max(1, Math.min(28, cw - (n > 60 ? 1 : 3)));
  const cols = rows.map((d, i) => {
    const x = L + i * cw, total = tot(d);
    let acc = 0;
    const segs = vias.map((v) => {
      const h = val(d, v);
      if (!h) return "";
      const y1 = y(acc + h), y0 = y(acc);
      acc += h;
      const gap = acc < total ? 2 : 0;                                      // 2px surface gap above a segment with one on top
      const hh = Math.max(0.5, y0 - y1 - gap);
      return `<rect x="${x + (cw - bw) / 2}" y="${y1 + gap}" width="${bw}" height="${hh}" rx="${acc === total && bw > 6 ? 2 : 0}" fill="${viaColor(v)}"/>`;
    }).join("");
    const lbl = i % every === 0 ? `<text x="${x + cw / 2}" y="${H - 6}" text-anchor="middle">${d.day.slice(5)}</text>` : "";
    return `<g class="col" tabindex="0" data-i="${i}"><title>${d.day}: ${total.toLocaleString("en-US")}</title><rect class="hit" x="${x}" y="${T}" width="${cw}" height="${H - T - B}"/>${segs}</g><g class="axis">${lbl}</g>`;
  }).join("");
  const legend = vias.map((v, k) => `<li><span class="sw" style="background:${viaColor(v)}"></span>${label(v)} <span class="n">${sums[k].toLocaleString("en-US")}</span></li>`).join("");
  const table = `<div class="table-wrap" hidden><table><tr><th>Day</th>${vias.map((v) => `<th>${label(v)}</th>`).join("")}<th>Total</th></tr>
    ${rows.slice().reverse().map((d) => `<tr><td>${d.day}</td>${vias.map((v) => `<td class="num">${val(d, v).toLocaleString("en-US")}</td>`).join("")}<td class="num">${tot(d).toLocaleString("en-US")}</td></tr>`).join("")}</table></div>`;
  USAGE_CHARTS[id] = { rows, vias, metric, names: Object.fromEntries(vias.map((v) => [v, label(v)])) };
  return `<div class="chart" id="${id}">${head}<svg class="plot" viewBox="0 0 ${W} ${H}" role="img" aria-label="${title}, ${n} days">
    <g class="grid">${grid}</g><g class="axis">${yl}</g>${cols}</svg><ul class="legend">${legend}</ul>${table}</div>`;
}

/** Tips on hover, touch and focus, and the table toggle, for every chart usageChart drew. */
function usageChartEvents() {
  Object.entries(USAGE_CHARTS).forEach(([id, c]) => {
    const box = document.getElementById(id);
    if (!box) return;
    const tip = document.createElement("div");
    tip.className = "chart-tip"; tip.hidden = true; box.appendChild(tip);
    const show = (/** @type {Element} */ g) => {
      const d = c.rows[Number(/** @type {HTMLElement} */ (g).dataset.i)];
      const lines = c.vias.filter((v) => d.via[v]).map((v) => `<div><span class="sw" style="background:${viaColor(v)};width:9px;height:9px;border-radius:2px"></span><span>${c.names[v]}</span><span>${d.via[v][c.metric].toLocaleString("en-US")}</span></div>`);
      const total = c.vias.reduce((a, v) => a + (d.via[v] ? d.via[v][c.metric] : 0), 0);
      tip.innerHTML = `<p>${d.day}</p>${lines.join("")}<div><span>Total</span><span>${total.toLocaleString("en-US")}</span></div>`;
      tip.hidden = false;
      const r = g.getBoundingClientRect(), b = box.getBoundingClientRect();
      const left = Math.min(Math.max(0, r.left - b.left + r.width / 2 - tip.offsetWidth / 2), b.width - tip.offsetWidth);
      tip.style.left = `${left}px`; tip.style.top = `${Math.max(0, r.top - b.top - tip.offsetHeight + 24)}px`;
    };
    box.querySelectorAll(".col").forEach((g) => {
      g.addEventListener("mouseenter", () => show(g)); g.addEventListener("focus", () => show(g));
      g.addEventListener("touchstart", () => show(g), { passive: true });
      g.addEventListener("mouseleave", () => { tip.hidden = true; }); g.addEventListener("blur", () => { tip.hidden = true; });
    });
    const btn = box.querySelector("[data-table]"), tw = /** @type {HTMLElement|null} */ (box.querySelector(".table-wrap"));
    if (btn && tw) btn.addEventListener("click", () => { tw.hidden = !tw.hidden; btn.textContent = tw.hidden ? "Show as table" : "Hide table"; });
  });
  Object.keys(USAGE_CHARTS).forEach((k) => delete USAGE_CHARTS[k]);
}

async function settingsUsage(top) {
  const params = new URLSearchParams(location.hash.split("?")[1] || "");
  const q = params.get("q") || "";
  const rg = usageRange(params);
  let metric = /** @type {"calls"|"tokens"} */ (params.get("metric") === "tokens" ? "tokens" : "calls");
  const [acc, use, claude] = await Promise.all([get("/admin/accounts?q=" + encodeURIComponent(q)),
    get(`/admin/usage?from=${rg.from}&to=${rg.to}`), get("/admin/claude")]);
  const money = use.cost_usd_total > 0;                     // USD only when calls went through the API key (FR-117)
  const cost = (v) => (money ? `<td class="num">${usd(v)}</td>` : "");
  const via = (v) => {
    if (v === "api") return "API key";
    const a = claude.accounts.find((x) => `plan:${x.slot}` === v);
    if (!v.startsWith("plan:")) return esc(v);
    return `${claudeLabel(Number(v.split(":")[1]))}${a && a.email ? ` · ${esc(a.email)}` : a ? "" : " (removed)"}`;
  };
  const rows = acc.accounts.map((a) => `<tr data-id="${esc(a.id)}"><td>${esc(a.email)}${a.role === "admin" ? " (owner)" : ""}</td>
      <td>${a.quota.films.used} / <input type="number" min="0" data-f="quota_films" value="${a.quota_films ?? ""}" placeholder="${a.quota.films.limit}" aria-label="Films limit"></td>
      <td>${a.quota.learns.used} / <input type="number" min="0" data-f="quota_learns" value="${a.quota_learns ?? ""}" placeholder="${a.quota.learns.limit}" aria-label="Learns limit"></td>
      <td class="num">${num(a.tokens_month, 0)}</td><td class="num">${num(a.storage_mb, 1)} MB</td></tr>`).join("");
  const table = (head1, list, first) => `<div class="table-wrap"><table><tr><th>${head1}</th><th>Jobs</th><th>Calls</th><th>Tokens</th>${money ? "<th>Cost</th>" : ""}</tr>
      ${list.map((d) => `<tr><td>${first(d)}</td><td class="num">${d.jobs}</td><td class="num">${num(d.calls, 0)}</td><td class="num">${num(d.tokens, 0)}</td>${cost(d.cost_usd)}</tr>`).join("")
        || `<tr><td colspan="${money ? 5 : 4}" class="muted">No calls yet.</td></tr>`}</table></div>`;
  const tl = use.tiles, tile = (k, x) => `<div class="tile"><p class="k">${k}</p><p class="v">${num(x.calls, 0)} <span class="s">requests</span></p>
      <p class="s">${num(x.tokens, 0)} tokens</p></div>`;
  const span = rg.range ? `Last ${rg.range} days` : `${esc(use.from)} to ${esc(use.to)}`;
  $app.innerHTML = `${top}<div class="tiles">${tile("Today", tl.today)}${tile("Last 7 days", tl.d7)}${tile("Last 30 days", tl.d30)}</div>
    <div class="range" role="group" aria-label="Date range"><span class="seg">${[7, 30, 90].map((n) =>
      `<button type="button" data-range="${n}" aria-pressed="${rg.range === n}">${n} days</button>`).join("")}</span>
      <label>From <input type="date" id="use-from" value="${esc(use.from)}"></label>
      <label>To <input type="date" id="use-to" value="${esc(use.to)}"></label>
      <button type="button" id="use-apply">Apply</button> <span id="use-msg" class="muted" role="status"></span></div>
    <div id="ch-wrap">${usageChart("ch-usage", use, metric, via)}</div>
    <p class="lead">${span}: ${num(use.calls_total, 0)} Claude calls · ${num(use.tokens_total, 0)} tokens${money ? ` · ${usd(use.cost_usd_total)} through the API key` : ""} · storage ${num(use.storage_mb_total, 1)} MB</p>
    <h2>Members</h2>
    <div class="row filters"><label class="search"><svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>
      <input id="acc-q" type="search" placeholder="Search by email" value="${esc(q)}" aria-label="Search by email"></label></div>
    <p class="muted">Films and learns: used / own limit (empty = the default on General). Tokens: this month. To turn someone off, use Users.</p>
    <div class="table-wrap"><table><tr><th>Email</th><th>Films</th><th>Learns</th><th>Tokens this month</th><th>Storage</th></tr>${rows}</table></div>
    <p id="acc-msg" class="muted" role="status"></p>
    <h2>Per Claude account</h2>${table("Account", use.by_claude, (d) => via(d.via))}
    <h2>Per member</h2>${table("Member", use.by_account, (d) => esc(d.email || "(deleted)"))}
    <h2>Per day</h2>${table("Day", use.days.slice().reverse(), (d) => esc(d.day))}`;
  const bindChart = () => {
    usageChartEvents();
    document.querySelectorAll("#ch-wrap [data-metric]").forEach((b) => b.addEventListener("click", () => {
      metric = /** @type {"calls"|"tokens"} */ (/** @type {HTMLElement} */ (b).dataset.metric === "tokens" ? "tokens" : "calls");
      document.getElementById("ch-wrap").innerHTML = usageChart("ch-usage", use, metric, via);
      const p = new URLSearchParams(location.hash.split("?")[1] || "");
      if (metric === "tokens") p.set("metric", "tokens"); else p.delete("metric");
      history.replaceState(null, "", "#/settings/usage?" + p.toString());
      bindChart();
      /** @type {HTMLElement} */ (document.querySelector(`#ch-wrap [data-metric="${metric}"]`)).focus();
    }));
  };
  bindChart();
  const go = (/** @type {Record<string, string>} */ o) => {
    const p = new URLSearchParams();
    if (q) p.set("q", q);
    if (metric === "tokens") p.set("metric", "tokens");
    Object.entries(o).forEach(([k, v]) => p.set(k, v));
    location.hash = "#/settings/usage?" + p.toString();
  };
  $app.querySelectorAll("[data-range]").forEach((b) => b.addEventListener("click", () => go({ range: /** @type {HTMLElement} */ (b).dataset.range || "30" })));
  document.getElementById("use-apply").onclick = () => {
    const f = field("use-from").value, to = field("use-to").value, um = document.getElementById("use-msg");
    const days = f && to ? (Date.parse(to) - Date.parse(f)) / 86400000 + 1 : 0;
    if (!f || !to || !(days >= 1)) { um.className = "fail"; um.textContent = "Choose a start date on or before the end date."; return; }
    if (days > 366) { um.className = "fail"; um.textContent = "Choose at most 366 days."; return; }
    go({ from: f, to });
  };
  const msg = document.getElementById("acc-msg");
  (/** @type {NodeListOf<HTMLInputElement>} */ ($app.querySelectorAll("tr[data-id] input[data-f]"))).forEach((el) => el.addEventListener("change", async () => {
    const id = /** @type {HTMLElement} */ (el.closest("tr")).dataset.id, f = el.dataset.f;
    const body = el.value === "" ? { [f === "quota_films" ? "use_default_films" : "use_default_learns"]: true } : { [f]: Number(el.value) };
    try { await send("PUT", `/admin/accounts/${encodeURIComponent(id)}`, body); msg.className = "muted"; msg.textContent = "Saved."; }
    catch (e) { msg.className = "fail"; msg.textContent = e.message; }
  }));
  const qi = field("acc-q");
  let t = 0;
  qi.addEventListener("input", () => {
    clearTimeout(t);
    t = setTimeout(() => {
      const p = new URLSearchParams(location.hash.split("?")[1] || "");      // keep the range and the chart's kind
      if (qi.value) p.set("q", qi.value); else p.delete("q");
      history.replaceState(null, "", "#/settings/usage?" + p.toString());
      route().then(() => { const n = field("acc-q"); n.focus(); n.setSelectionRange(n.value.length, n.value.length); });
    }, 400);
  });
}

// ---------- AI accounts (specs/008; layout from neb-creative-tool's Accounts page) ----------
const MAX_CLAUDE = 5;
const claudeLabel = (slot) => (slot > 1 ? `Claude #${slot}` : "Claude");
const pill = (text, tone = "", extra = "") => `<span class="badge ${tone ? `t-${tone}` : ""} ${extra}">${esc(text)}</span>`;
/** "in 3 h 20 min (Tue 17:50)", or a date when it is days away. */
function resetLabel(iso) {
  const at = new Date(iso).getTime(), ms = at - Date.now();
  const clock = new Date(at).toLocaleString("en-GB", { weekday: "short", hour: "2-digit", minute: "2-digit" });
  if (ms <= 0) return clock;
  const total = Math.round(ms / 60_000), h = Math.floor(total / 60), m = total % 60;
  if (h >= 48) return new Date(at).toLocaleString("en-GB", { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
  return `in ${h ? `${h} h ` : ""}${m} min (${clock})`;
}
/** One window of a plan: how full it is and when it resets. Amber from 75 %, red from 90 % (FR-119). */
function quotaBar(label, w) {
  const past = w && w.resets_at && new Date(w.resets_at).getTime() < Date.now();
  const pct = !w || w.percent == null ? null : past ? 0 : Math.max(0, Math.min(100, w.percent));
  const tone = pct == null || past ? "none" : pct >= 90 ? "bad" : pct >= 75 ? "warn" : "ok";
  const reset = w && w.resets_at ? (past ? "reset since" : `resets ${resetLabel(w.resets_at)}`) : "";
  return `<div class="quota"><span class="q-label">${label}</span>
    <span class="q-track"><span class="q-fill q-${tone}" style="width:${pct ?? 0}%"></span></span>
    <span class="q-pct">${pct == null ? "?" : `${Math.round(pct)}%`}</span>${reset ? `<span class="muted">${esc(reset)}</span>` : ""}</div>`;
}
function readAgo(iso) {
  const min = Math.round((Date.now() - new Date(iso).getTime()) / 60_000);
  return min < 1 ? "read just now" : min < 90 ? `read ${min} min ago` : `read ${when(iso)}`;
}
async function pageClaude() {
  if (ME.role !== "admin") return ownerOnly();
  const c = await get("/admin/claude");
  const list = c.accounts, login = c.login;
  const live = list.filter((a) => a.state !== "signed_out" && a.state !== "needs_signin" && !a.same_as);
  const rested = (a) => a.state === "limited" && a.rest_until && new Date(a.rest_until).getTime() > Date.now();
  const ready = live.filter((a) => !rested(a)).length, resting = live.filter(rested).length;
  const needs = list.filter((a) => a.state === "needs_signin").length;
  const several = list.length > 1, manual = c.order === "manual";
  const canAdd = list[0].state !== "signed_out" && list.length < MAX_CLAUDE && !login;
  const row = (a) => {
    const name = a.email || claudeLabel(a.slot);
    const title = several && a.email ? `${claudeLabel(a.slot)} · ${a.email}` : name;
    const waiting = login && login.slot === a.slot;
    const signedIn = a.state === "signed_in" || a.state === "limited";
    const first = manual && several && a === list[0];
    const badges = (first ? pill("Used first", "accent") : "") + (signedIn
      ? `${pill("Signed in", "ok")}${a.plan ? pill(a.plan) : ""}${rested(a) ? pill("Limit reached", "bad") : ""}`
      : waiting ? pill("Signing in", "accent", "pulse") : a.state === "needs_signin" ? pill("Needs sign-in", "bad") : pill("Not signed in"));
    const meta = rested(a) ? `Back ${resetLabel(a.rest_until)}. Calls use the other accounts until then.`
      : a.state === "needs_signin" ? "Its sign-in stopped working: sign in again." : !signedIn && !waiting && a.slot === 1 && !several
        ? (c.api_key ? "The API key is used until you sign in." : "Jobs cannot run until you sign in.") : "";
    const menu = [several && !(manual && a === list[0]) && '<button data-act="top">Move to top</button>',
      signedIn && '<button data-act="login">Sign in again</button>', a.state !== "signed_out" && '<button data-act="logout" class="danger">Sign out</button>',
      a.slot > 1 && '<button data-act="remove" class="danger">Remove</button>'].filter(Boolean).join("");
    return `<li data-slot="${a.slot}"><div class="acc-head">
        <div class="acc-name"><h3 title="${esc(name)}">${esc(title)}</h3>${badges}</div>
        <div class="acc-actions">${signedIn ? "" : `<button class="primary" data-act="login" ${waiting ? "disabled" : ""}>${waiting ? "Signing in…" : "Sign in"}</button>`}
          ${menu ? `<details class="menu"><summary aria-label="More for ${esc(name)}">⋯</summary><div class="menu-list">${menu}</div></details>` : ""}</div></div>
      ${meta ? `<p class="acc-meta">${esc(meta)}</p>` : ""}
      ${a.same_as ? `<p class="notice warn">Same Claude account as ${claudeLabel(a.same_as)}: it shares those limits and adds nothing. Sign out here and sign in to another account.</p>` : ""}
      ${a.plan_warning ? `<p class="notice warn">This is a ${esc(a.plan)} plan, not Pro or Max: its limits are small for making films.</p>` : ""}
      ${waiting ? `<div class="signin-box"><p>Sign in with a Claude Pro or Max account in the tab that opened. No tab opened?
          <a href="${esc(login.url)}" target="_blank" rel="noopener noreferrer">Open the sign-in</a>. At the end Claude shows a code: paste it here.</p>
          <form id="code-form" class="code-row"><input id="code" type="text" autocomplete="off" spellcheck="false" placeholder="Code" aria-label="Code" required>
          <button type="submit">Send</button></form><p class="muted small">The link works for 10 minutes.</p></div>` : ""}
      ${signedIn && !a.same_as ? `<div class="usage">${a.usage ? `${quotaBar("5-hour", a.usage.five_hour)}${quotaBar("Weekly", a.usage.seven_day)}
          <p class="muted small">${readAgo(a.usage.at)} · shared with Claude Code and claude.ai</p>`
        : '<p class="muted small">Usage not read yet: it is noted with the next call.</p>'}
        <p class="muted small">The studio used ${num(a.tokens_5h, 0)} tokens on it in the last 5 hours.</p></div>` : ""}
    </li>`;
  };
  $app.innerHTML = `${head("Studio", "AI accounts", "The AI plans and keys the studio makes films with.")}
    <div class="summary panel"><strong>${list.length} account${list.length === 1 ? "" : "s"}</strong>${pill(`${ready} ready`, "ok")}
      ${resting ? pill(`${resting} resting`, "warn") : ""}${needs ? pill(`${needs} need${needs === 1 ? "s" : ""} signing in`, "bad") : ""}
      <span class="summary-end">API key: ${c.api_key ? "set, used only as a fallback" : "not set"}</span></div>
    ${c.ready ? "" : '<p class="error">No Claude account signed in. Jobs cannot run.</p>'}
    ${c.waiting ? `<p class="notice warn">${c.waiting} job${c.waiting === 1 ? " is" : "s are"} waiting for a Claude account. They start as soon as one is signed in.</p>` : ""}
    <section class="provider panel" id="claude-plan">
      <div class="provider-head"><div><div class="acc-name"><h2>Claude · plan</h2>${live.length ? pill(live.length > 1 ? `${live.length} signed in` : "Signed in", "ok") : pill("Not signed in")}</div>
        <p class="muted">Films, styles and the content check run on your Claude Pro or Max plan. When an account reaches its limit, calls move to the next signed-in account.</p></div>
        <button id="refresh">Check again</button></div>
      <p id="msg" class="muted" role="status"></p>
      <ul class="acc-rows">${list.map(row).join("")}</ul>
      <div class="provider-foot">
        ${canAdd ? '<div class="foot-row"><button id="add">Add account</button><span class="muted">Sign in with a different Claude account: calls then rotate over them.</span></div>' : ""}
        ${several ? `<div class="foot-row"><span class="muted">Order</span><div class="seg" role="radiogroup" aria-label="Order">
          <button data-order="auto" role="radio" aria-checked="${!manual}" class="${manual ? "" : "on"}">Auto: least used first</button>
          <button data-order="manual" role="radio" aria-checked="${manual}" class="${manual ? "on" : ""}">Manual: top to bottom</button></div></div>` : ""}
        <details class="how"><summary>How it works</summary><div>
          <p>The sign-in is Claude Code's own, kept on this server in the data folder (claude/). It never goes into a job's sandbox: jobs reach Claude only through the studio.</p>
          <p>Calls count against the plan's limits, shared with Claude Code and claude.ai on the same account.</p>
          <p>Several accounts, Auto: each call goes to the one the studio used least in the last 5 hours. Manual: each call goes to the account at the top, and to the next one only while it is at its limit or needs signing in. Move to top in an account's ⋯ menu.</p>
          <p>An API key (ANTHROPIC_API_KEY on the server) is used only when no Claude account can take a call.</p></div></details>
      </div></section>`;
  const msg = document.getElementById("msg");
  const act = async (fn, busy = "") => {
    msg.className = "muted"; msg.textContent = busy;
    try { await fn(); await route(); } catch (e) { msg.className = "error"; msg.textContent = e.message; }
  };
  (/** @type {NodeListOf<HTMLButtonElement>} */ ($app.querySelectorAll("li[data-slot] button[data-act]"))).forEach((b) => b.addEventListener("click", () => {
    const slot = /** @type {HTMLElement} */ (b.closest("li")).dataset.slot, label = claudeLabel(Number(slot));
    b.closest("details")?.removeAttribute("open");
    if (b.dataset.act === "login") act(async () => {
      const r = await post(`/admin/claude/accounts/${slot}/login`);
      window.open(r.url, "_blank", "noopener");
    }, "Starting the sign-in…");
    if (b.dataset.act === "top") act(() => post(`/admin/claude/accounts/${slot}/top`));
    if (b.dataset.act === "logout" && confirm(`Sign out of ${label}? The studio stops using it. Your Claude account itself is not touched.`))
      act(() => post(`/admin/claude/accounts/${slot}/logout`));
    if (b.dataset.act === "remove" && confirm(`Remove ${label}? It is signed out and taken off the list. Your Claude account itself is not touched.`))
      act(() => send("DELETE", `/admin/claude/accounts/${slot}`));
  }));
  document.getElementById("add")?.addEventListener("click", () => act(async () => {
    const a = await post("/admin/claude/accounts");
    const r = await post(`/admin/claude/accounts/${a.slot}/login`);
    window.open(r.url, "_blank", "noopener");
  }, "Starting the sign-in…"));
  document.getElementById("refresh").addEventListener("click", () => act(() => post("/admin/claude/refresh"), "Checking…"));
  (/** @type {NodeListOf<HTMLButtonElement>} */ ($app.querySelectorAll(".seg button[data-order]"))).forEach((b) => b.addEventListener("click", () => {
    if (!b.classList.contains("on")) act(() => send("PUT", "/admin/claude/order", { mode: b.dataset.order }));
  }));
  const form = /** @type {HTMLFormElement} */ (document.getElementById("code-form"));
  if (form && login) {
    form.onsubmit = (e) => {
      e.preventDefault();
      const btn = /** @type {HTMLButtonElement} */ (form.querySelector("button"));
      btn.disabled = true; btn.textContent = "Sending…";
      act(() => post(`/admin/claude/accounts/${login.slot}/code`, { code: field("code").value.trim() }), "Signing in…")
        .finally(() => { btn.disabled = false; btn.textContent = "Send"; });
    };
    field("code").focus();
  }
}
document.addEventListener("click", (e) => {      // close an open ⋯ menu when clicking elsewhere
  document.querySelectorAll("details.menu[open]").forEach((d) => { if (!d.contains(/** @type {Node} */ (e.target))) d.removeAttribute("open"); });
});

// ---------- account (US4) ----------
async function pageAccount() {
  ME = await get("/me");
  drawAccount();
  const f = ME.quota.films, l = ME.quota.learns;
  $app.innerHTML = `${head("You", "Account", esc(ME.email))}
    <div class="panel"><p class="section-title">This month</p>
      <p>Films: <strong>${Math.max(0, f.limit - f.used)}</strong> of ${f.limit} left · Learns: <strong>${Math.max(0, l.limit - l.used)}</strong> of ${l.limit} left</p>
      <p class="muted">They come back on ${when(ME.quota.resets_at)}.</p></div>
    <h2>API tokens</h2><div id="tokens"></div>
    <h2>Email</h2>
    <div class="panel"><label class="check"><input id="notify" type="checkbox" ${ME.email_notify ? "checked" : ""}>
      <span>Email me when a job is done, fails, or needs my answer</span></label><p id="notify-msg" class="muted" role="status"></p></div>
    <h2>Password</h2>
    <form class="form panel" id="pw-form">
      <label>Current password <input id="old" type="password" autocomplete="current-password" required></label>
      <label>New password <span class="hint">At least 10 characters.</span>
        <input id="new" type="password" autocomplete="new-password" minlength="10" maxlength="200" required></label>
      <label>New password again <input id="new2" type="password" autocomplete="new-password" required></label>
      <div><button class="primary" type="submit">Change password</button></div>
      <p id="pw-msg" class="muted" role="status"></p></form>
    <h2>Delete account</h2>
    <form class="form panel" id="del-form">
      <p class="muted" style="margin:0">You are logged out at once. Your films, styles, uploads and records are deleted for good within 30 days.</p>
      <label>Type your password to confirm <input id="del-pw" type="password" autocomplete="current-password" required></label>
      <div><button class="danger" type="submit">Delete my account</button></div>
      <p id="del-msg" class="muted" role="status"></p></form>`;
  tokensSection(document.getElementById("tokens"), "me");
  const notify = field("notify"), nmsg = document.getElementById("notify-msg");
  notify.onchange = async () => {
    try { ME = await send("PUT", "/me", { email_notify: notify.checked }); nmsg.className = "muted"; nmsg.textContent = "Saved."; }
    catch (e) { nmsg.className = "fail"; nmsg.textContent = e.message; notify.checked = !notify.checked; }
  };
  /** Wire one form of this page to `fn`; its message goes under the form. */
  const wire = (id, msgId, fn) => {
    const form = /** @type {HTMLFormElement} */ (document.getElementById(id)), msg = document.getElementById(msgId);
    form.onsubmit = async (e) => {
      e.preventDefault();
      const btn = /** @type {HTMLButtonElement} */ (form.querySelector("button[type=submit]"));
      btn.disabled = true; msg.className = "muted"; msg.textContent = "";
      try { msg.textContent = await fn(); form.reset(); } catch (err) { msg.className = "fail"; msg.textContent = err.message; }
      btn.disabled = false;
    };
  };
  wire("pw-form", "pw-msg", async () => {
    if (field("new").value !== field("new2").value) throw new Error("The two new passwords differ.");
    try { await send("PUT", "/me", { old_password: field("old").value, password: field("new").value }); }
    catch (e) { throw e.code === "bad_login" ? new Error("The current password is wrong.") : e; }
    return "Your password is changed. Your other browsers are signed out.";
  });
  wire("del-form", "del-msg", async () => {
    if (!confirm("Delete your account and everything in it? This cannot be undone.")) return "";
    await send("DELETE", "/me", { password: field("del-pw").value });
    ME = null; drawAccount();
    authPage("Account deleted", "", `<p>Your account is closed and everything in it is deleted within 30 days. We sent you an email about it.</p>`);
    return "";
  });
}

// ---------- API tokens (specs/009 FR-208-FR-218; layout from neb-creative-tool's Settings → API tokens) ----------
const TOKEN_STATUS = { active: ["Active", "ok"], ended: ["Ended", "bad"], revoked: ["Revoked", ""] };
const EXPIRY = [["7d", "7 days"], ["30d", "30 days"], ["90d", "90 days"], ["1y", "1 year"], ["never", "Never"]];
/** What an agent needs; `secret` fills the token in when it is known (right after it is made). */
function agentInfo(secret) {
  const origin = location.origin, tok = secret || "<token>", mcp = `${origin}/api/mcp`;
  const cmd = `claude mcp add --transport http film-studio ${mcp} --header "Authorization: Bearer ${tok}"`;
  const json = JSON.stringify({ mcpServers: { "film-studio": { type: "http", url: mcp, headers: { Authorization: `Bearer ${tok}` } } } }, null, 2);
  const brief = [`You can use Film Studio through its API.`, `Base URL: ${origin}`,
    `Send on every request: Authorization: Bearer ${tok}`,
    `API reference (OpenAPI): ${origin}/api/v1/openapi.json · readable docs: ${origin}/api/v1/docs`,
    `MCP server: ${mcp} (Claude Code: ${cmd})`,
    `Ask the user before anything that uses a film or learn credit.`,
    `When you make a job, send an Idempotency-Key header (any unique text) and send the same one if you retry.`,
    `Films take minutes: check the job again (GET /api/v1/jobs/<id>) instead of waiting on one request.`,
    `To upload a video, ask for a link with POST /api/v1/uploads/tickets, then PUT the file to it.`].join("\n");
  return { origin, mcp, cmd, json, brief };
}
async function copyText(btn, text) {
  try { await navigator.clipboard.writeText(text); } catch { prompt("Copy this:", text); return; }
  const was = btn.textContent; btn.textContent = "Copied"; setTimeout(() => { btn.textContent = was; }, 1500);
}
function forAgentsBox() {
  const i = agentInfo("");
  const row = (label, value, copy) => `<div class="kv"><span class="muted">${label}</span><code>${esc(value)}</code>${copy ? `<button type="button" data-copy="${esc(value)}">Copy</button>` : ""}</div>`;
  return `<details class="panel card-pad for-agents"><summary><strong>For agents</strong> <span class="muted">· what a script or an AI agent needs</span></summary>
    ${row("Base URL", i.origin, true)}${row("Header", "Authorization: Bearer <token>", false)}
    ${row("API reference", `${i.origin}/api/v1/openapi.json`, true)}${row("Readable docs", `${i.origin}/api/v1/docs`, true)}${row("MCP server", i.mcp, true)}
    <p class="small muted">Claude Code</p><pre class="code">${esc(i.cmd)}</pre><button type="button" data-copy="${esc(i.cmd)}">Copy</button>
    <p class="small muted">Other MCP clients (JSON)</p><pre class="code">${esc(i.json)}</pre><button type="button" data-copy="${esc(i.json)}">Copy</button>
    <p class="small muted">A token acts as you, never with more than your role. It cannot make or see tokens, manage users, touch Claude accounts, or change your password or account. An agent on another computer needs the studio's real address over HTTPS.</p></details>`;
}
/** The token list of one person ("me") or of everyone ("admin", Settings → API tokens). */
async function tokensSection(el, scope) {
  const base = scope === "me" ? "/me/tokens" : "/admin/tokens";
  const { tokens } = await get(base);
  const row = (t) => {
    const [label, tone] = TOKEN_STATUS[t.status] || [t.status, ""];
    return `<li data-id="${esc(t.id)}"><div class="tok-head">
        <div class="tok-name"><strong>${esc(t.name)}</strong> <code class="muted">${esc(t.prefix)}…</code>
          ${scope === "admin" ? `<span class="muted small">${esc(t.owner.email || "(deleted)")}</span>` : ""}</div>
        <div class="tok-badges">${pill(t.role === "admin" ? "Owner" : "Member", t.role === "admin" ? "accent" : "")}${t.can_spend ? pill("Can use credits", "warn") : ""}${pill(label, tone)}</div>
        <details class="menu"><summary aria-label="Actions for ${esc(t.name)}">⋯</summary><div class="menu-list">
          <button data-act="log">Log</button>${t.status === "active" ? '<button data-act="revoke" class="danger">Revoke</button>' : ""}</div></details></div>
      <p class="muted small">${t.requests_today} request${t.requests_today === 1 ? "" : "s"} today${t.blocked_today ? ` · <span class="fail">${t.blocked_today} blocked</span>` : ""} · ${t.rate_per_min}/min ·
        ${t.last_used_at ? `used ${ago(t.last_used_at)} ago` : "never used"} · ${t.revoked_at ? "revoked" : t.expires_at ? `ends ${when(t.expires_at)}` : '<span class="fail">never ends</span>'}</p>
      <div class="tok-log"></div></li>`;
  };
  const owner = ME && ME.role === "admin";
  el.innerHTML = `${scope === "me" ? `<p class="muted">For your own scripts and AI agents (Claude Code and others). A token acts as you.</p>`
      : `<p class="muted">Every person's tokens; you can revoke any. Make one here for your own agents; people you add make theirs on their account page.</p>`}
      <p><button class="primary" id="tok-new">New token</button></p>
      <form id="tok-form" class="form panel" hidden>
        <label>Name <input id="tok-name" maxlength="60" placeholder="Claude Code on my laptop" required></label>
        <div class="admin-grid">
          ${owner ? '<label>Role <select id="tok-role"><option value="customer">Member</option><option value="admin">Owner</option></select></label>' : ""}
          <label>Requests per minute <select id="tok-rate">${[10, 30, 60, 120, 300].map((n) => `<option ${n === 60 ? "selected" : ""}>${n}</option>`).join("")}</select></label>
          <label>Ends <select id="tok-exp">${EXPIRY.map(([v, l]) => `<option value="${v}" ${v === "90d" ? "selected" : ""}>${l}</option>`).join("")}</select></label></div>
        <label class="check"><input id="tok-spend" type="checkbox"> <span>Can use my film and learn credits (make films, learn styles)</span></label>
        <p id="tok-never" class="notice warn small" hidden>A token that never ends stays valid until you revoke it.</p>
        <div><button class="primary" type="submit">Create</button> <button type="button" id="tok-cancel">Cancel</button></div></form>
      <div id="tok-secret"></div>
    <p id="tok-msg" class="muted" role="status"></p>
    ${tokens.length ? `<ul class="tokens panel">${tokens.map(row).join("")}</ul>` : '<p class="panel muted card-pad">No tokens yet.</p>'}
    ${forAgentsBox()}`;
  const msg = /** @type {HTMLElement} */ (el.querySelector("#tok-msg"));
  el.querySelectorAll("button[data-copy]").forEach((b) => b.addEventListener("click", () => copyText(/** @type {HTMLButtonElement} */ (b), /** @type {HTMLElement} */ (b).dataset.copy)));
  el.querySelectorAll(".tokens button[data-act]").forEach((b) => b.addEventListener("click", async () => {
    const li = /** @type {HTMLElement} */ (b.closest("li")), id = encodeURIComponent(li.dataset.id);
    b.closest("details")?.removeAttribute("open");
    if (/** @type {HTMLElement} */ (b).dataset.act === "revoke") {
      if (!confirm("Revoke this token? Anything using it stops working at once.")) return;
      try { await send("DELETE", `${base}/${id}`); await tokensSection(el, scope); } catch (e) { msg.className = "fail"; msg.textContent = e.message; }
      return;
    }
    const box = /** @type {HTMLElement} */ (li.querySelector(".tok-log"));
    if (box.innerHTML) { box.innerHTML = ""; return; }
    const { requests } = await get(`${base}/${id}/log?limit=200`);
    box.innerHTML = requests.length ? `<div class="table-wrap"><table><tr><th>When</th><th>Request</th><th>Result</th><th>IP</th></tr>${requests.map((r) =>
      `<tr><td>${when(r.at)}</td><td><code>${esc(r.method)} ${esc(r.path)}</code></td><td class="${r.outcome === "allowed" || r.outcome === "replay" ? "" : "fail"}">${esc(r.outcome)}</td><td class="muted">${esc(r.ip || "")}</td></tr>`).join("")}</table></div>`
      : '<p class="muted small">No requests yet.</p>';
  }));
  const form = /** @type {HTMLFormElement} */ (el.querySelector("#tok-form")), newBtn = /** @type {HTMLButtonElement} */ (el.querySelector("#tok-new"));
  newBtn.addEventListener("click", () => { form.hidden = false; newBtn.hidden = true; field("tok-name").focus(); });
  el.querySelector("#tok-cancel").addEventListener("click", () => { form.hidden = true; newBtn.hidden = false; });
  const exp = /** @type {HTMLSelectElement} */ (el.querySelector("#tok-exp"));
  exp.addEventListener("change", () => { /** @type {HTMLElement} */ (el.querySelector("#tok-never")).hidden = exp.value !== "never"; });
  form.onsubmit = async (e) => {
    e.preventDefault();
    const role = /** @type {HTMLSelectElement | null} */ (el.querySelector("#tok-role"));
    try {
      const r = await post("/me/tokens", { name: field("tok-name").value.trim(), role: role ? role.value : "customer",
        can_spend: field("tok-spend").checked, rate_per_min: Number(/** @type {HTMLSelectElement} */ (el.querySelector("#tok-rate")).value), expires: exp.value });
      await tokensSection(el, scope);
      const i = agentInfo(r.secret);
      el.querySelector("#tok-secret").innerHTML = `<div class="notice secret-box"><p><strong>Copy it now: it is shown only this once.</strong></p>
        <pre class="code" id="tok-value">${esc(r.secret)}</pre>
        <p><button type="button" class="primary" data-copy="${esc(r.secret)}">Copy token</button>
          <button type="button" data-copy="${esc(i.cmd)}">Copy MCP command</button>
          <button type="button" data-copy="${esc(i.brief)}">Copy for an agent</button></p></div>`;
      el.querySelectorAll("#tok-secret button[data-copy]").forEach((b) => b.addEventListener("click", () => copyText(/** @type {HTMLButtonElement} */ (b), /** @type {HTMLElement} */ (b).dataset.copy)));
    } catch (err) { msg.className = "fail"; msg.textContent = err.message; }
  };
}

async function loadMe() {
  try { ME = await get("/me"); } catch { ME = null; }
  drawAccount();
  return ME;
}
const ICON_UPDOWN = '<svg viewBox="0 0 24 24"><path d="M8 9l4-4 4 4M8 15l4 4 4-4"/></svg>';
/** The signed-in person (layout from neb-creative-tool's sidebar): a card that opens a small menu —
 *  their account, and Log out. In the sidebar on a computer, in the top bar on a phone. */
function userMenu(where) {
  const f = ME.quota.films, owner = ME.role === "admin";
  const films = `${Math.max(0, f.limit - f.used)}/${f.limit} films left this month`;
  const live = document.getElementById("live");
  return `<details class="menu user-menu ${where === "side" ? "up" : ""}"><summary class="user-btn" aria-label="Account menu">
      <span class="avatar">${esc(ME.email[0].toUpperCase())}</span>
      <span class="who"><strong>${esc(ME.email)}</strong><small class="credits">${films}</small></span>${ICON_UPDOWN}</summary>
    <div class="menu-list">
      <div class="menu-head"><strong>${esc(ME.email)}</strong><small>${owner ? "Owner" : "Member"}${where === "side"
        ? ` · <span id="live" class="${live?.className || "live"}">${esc(live?.textContent || "Connecting…")}</span>` : ""}</small></div>
      <a href="#/account">Your account</a>
      ${owner && where === "top" ? '<a href="#/admin/claude">AI accounts</a><a href="#/settings">Settings</a>' : ""}
      <button class="danger" data-logout>Log out</button></div></details>`;
}
function drawAccount() {
  const bar = document.getElementById("acct"), side = document.getElementById("owner");
  document.body.classList.toggle("guest", MODE === "online" && !ME);
  bar.hidden = !(MODE === "online" && ME);
  (/** @type {NodeListOf<HTMLElement>} */ (document.querySelectorAll(".admin-only"))).forEach((el) => (el.hidden = !(ME && ME.role === "admin")));
  if (bar.hidden) return;
  side.classList.add("signed");
  side.innerHTML = userMenu("side");
  bar.innerHTML = userMenu("top");
  document.querySelectorAll("[data-logout]").forEach((b) => b.addEventListener("click", async () => {
    try { await post("/auth/logout"); } catch { /* already logged out */ }
    history.replaceState(null, "", "#/login");     // the next person does not land on this one's page
    location.reload();                 // the sidebar, the menus and live updates start over
  }));
  document.querySelectorAll(".user-menu a").forEach((a) => a.addEventListener("click", () => a.closest("details").removeAttribute("open")));
}

// ---------- Guide (specs/057): Vietnamese how-to articles from docs/guide/ ----------
/** @param {string} [slug] */
async function pageGuide(slug) {
  const { articles } = await get("/guide");
  const cur = slug || (articles[0] && articles[0].slug);
  const a = cur ? await get(`/guide/${encodeURIComponent(cur)}`) : null;
  const list = articles.map((/** @type {any} */ x, /** @type {number} */ i) =>
    `<li><a href="#/guide/${esc(x.slug)}" class="${x.slug === cur ? "on" : ""}"${x.slug === cur ? ' aria-current="page"' : ""}>
      <span class="g-n">${i + 1}</span><span><strong>${esc(x.title)}</strong><small>${esc(x.summary)}</small></span></a></li>`).join("");
  $app.innerHTML = `${head("Guide", "Hướng dẫn", "Cách làm việc với agent và app, học phong cách một kênh, làm một video, video Remotion và quy trình một tập dài. Agent đọc cùng nội dung ở <code>docs/guide/</code>.")}
    <div class="guide"><nav class="guide-list" aria-label="Bài hướng dẫn"><ol>${list}</ol></nav>
      <article class="panel guide-body md" lang="vi">${a ? `<h2>${esc(a.title)}</h2><p class="lead">${esc(a.summary)}</p>${a.html.replace(/^\s*<p>[\s\S]*?<\/p>/, "")}` : "<p>Chưa có bài nào.</p>"}</article></div>`;
  if (slug) document.querySelector(".guide-body")?.scrollIntoView({ block: "start" });
}

// ---------- router, live updates, waiting badge, notifications ----------
/** @type {Array<[RegExp, (id?: string) => Promise<void>, string]>} */
const routes = [
  [/^#\/?(\?.*)?$/, pageJobs, "jobs"], [/^#\/jobs\/([^/?]+)$/, pageJob, "jobs"], [/^#\/reviews\/([^/?]+)$/, pageReview, "jobs"],
  [/^#\/films$/, pageFilms, "films"], [/^#\/films\/([^/?]+)$/, pageFilm, "films"],
  [/^#\/cast$/, pageCastLib, "cast"], [/^#\/cast\/([^/?]+\/[^/?]+)$/, pageCastChar, "cast"],
  [/^#\/sets$/, pageSets, "sets"], [/^#\/sets\/([^/?]+)$/, pageSet, "sets"],
  [/^#\/library(\?.*)?$/, pageLibrary, "library"], [/^#\/library\/([^/?]+)$/, pageLibStyle, "library"],
  [/^#\/styles$/, pageStyles, "styles"], [/^#\/styles\/([^/?]+)$/, pageStyle, "styles"],
  [/^#\/new(\?.*)?$/, pageNew, "new"], [/^#\/learn$/, pageLearn, "learn"], [/^#\/(?:admin|settings)(?:\/(general|users|usage|worker|tokens|lessons))?(\?.*)?$/, pageSettings, "settings"], [/^#\/admin\/claude$/, pageClaude, "ai"],
  [/^#\/account$/, pageAccount, "account"], [/^#\/guide(?:\/([^/?]+))?$/, pageGuide, "guide"],
  [/^#\/channels$/, pageChannels, "channels"], [/^#\/channels\/([^/?]+)$/, pageChannel, "channels"],
];
/** pages open without logging in (online mode) */
const PUBLIC = [
  [/^#\/login(?:\?.*)?$/, pageLogin], [/^#\/setup$/, pageSetup], [/^#\/(?:forgot$|reset\/)/, () => { location.hash = "#/login"; }],
  [/^#\/verify\/([^/?]+)$/, pageVerify],
];
let rendering = null;
async function route() {
  const h = location.hash || "#/";
  $app.classList.remove("wide-film");
  if (MODE === "online") {
    for (const [re, fn] of PUBLIC) {
      const m = h.match(/** @type {RegExp} */ (re));
      if (m) { await /** @type {(id?: string) => Promise<void>} */ (fn)(m[1] && decodeURIComponent(m[1])); return; }
    }
    if (!ME) { location.hash = loginHash(); return; }
    document.body.classList.remove("guest");
  }
  for (const [re, fn, nav] of routes) {
    const m = h.match(re);
    if (!m) continue;
    (/** @type {NodeListOf<HTMLElement>} */ (document.querySelectorAll("nav a, .side-foot a[data-nav]"))).forEach((a) => a.classList.toggle("on", a.dataset.nav === nav));
    const p = fn(m[1] && !m[1].startsWith("?") ? decodeURIComponent(m[1]) : undefined);
    rendering = p;
    try { await p; } catch (e) { if (rendering === p) $app.innerHTML = `<p class="error">${esc(e.message)}</p>${back("#/", "Jobs")}`; }
    return;
  }
  $app.innerHTML = `<p class="error">This page does not exist.</p>${back("#/", "Jobs")}`;
}

let pending = new Set(), seeded = false;
async function refreshPending(announce) {
  try {
    const { reviews } = await get("/reviews?status=pending");
    const ids = new Set(reviews.map((r) => r.id));
    if (announce && seeded) reviews.filter((r) => !pending.has(r.id)).forEach(notify);
    pending = ids; seeded = true;
    document.title = (ids.size ? `(${ids.size}) to review · ` : "") + "Film Studio";
    const c = document.getElementById("nav-count"); c.textContent = String(ids.size); c.hidden = !ids.size; c.title = `${ids.size} to review`;
  } catch { /* server restarting */ }
}
function notify(r) {
  if (!("Notification" in window) || Notification.permission !== "granted") return;
  const n = new Notification("Film Studio: a job needs your review", { body: REVIEW[r.kind] + (r.set ? " · " + r.set : ""), tag: r.id });
  n.onclick = () => { window.focus(); location.hash = `#/reviews/${r.id}`; n.close(); };
}
function askNotify() {
  if (!("Notification" in window) || Notification.permission !== "default" || document.getElementById("ask-notify")) return;
  const p = document.createElement("p");
  p.id = "ask-notify"; p.className = "notice";
  p.innerHTML = `Turn on notifications to know as soon as a job needs your review, even when you are in another window. <button>Turn on notifications</button>`;
  p.querySelector("button").onclick = () => Notification.requestPermission().finally(() => p.remove());
  $app.prepend(p);
}

let JOB_POLL = false;
// specs/081: a running job also refreshes every 5 s, because Claude can work for minutes without a log line (a Board
// check per shot writes no event), and the Now panel and the step being worked on must still move.
setInterval(() => {
  const m = (location.hash || "").match(/^#\/jobs\/([^/]+)$/);
  if (!m || document.hidden || !DONE.job || DONE.job.status !== "running" || !document.getElementById("done-slot")) return;
  const editing = document.activeElement && ["note", "answer", "change-note"].includes(document.activeElement.id)
    || /** @type {HTMLDetailsElement | null} */ (document.getElementById("changes"))?.open;
  if (editing || JOB_POLL) return;
  JOB_POLL = true;                                   // one refresh at a time when the server is slow
  refreshJob(decodeURIComponent(m[1])).finally(() => { JOB_POLL = false; });
}, 5000);

let timer = null;
function onChange() {           // coalesce bursts of events into one refresh
  clearTimeout(timer);
  timer = setTimeout(() => {
    refreshPending(true);
    const h = location.hash || "#/";
    const editing = document.activeElement && ["note", "answer", "change-note"].includes(document.activeElement.id)
      || /** @type {HTMLDetailsElement | null} */ (document.getElementById("changes"))?.open;
    const jobPage = h.match(/^#\/jobs\/([^/]+)$/);
    if (!editing && jobPage && document.getElementById("done-slot")) refreshJob(decodeURIComponent(jobPage[1]));   // specs/025
    else if (!editing && !/^#\/(films\/|sets|styles|library)/.test(h)) route();   // the Films list follows jobs live
  }, 300);
}
function connect() {
  const es = new EventSource(API + "/events");
  const live = () => document.getElementById("live") || document.createElement("small");      // redrawn with the account menu
  es.onopen = () => { live().classList.add("on"); live().textContent = "● Live updates on"; };
  es.onerror = () => { live().classList.remove("on"); live().textContent = "Disconnected, reconnecting…"; };      // EventSource reconnects by itself
  ["job.updated", "review.created", "review.decided"].forEach((t) => es.addEventListener(t, onChange));
  es.addEventListener("film.updated", onFilmUpdated);       // specs/029: the open film page follows outside changes
}

window.addEventListener("hashchange", route);
(async () => {
  try { MODE = (await get("/health")).mode || "local"; } catch { /* old server */ }
  (/** @type {NodeListOf<HTMLElement>} */ (document.querySelectorAll(".online-only"))).forEach((el) => (el.hidden = MODE !== "online"));
  (/** @type {NodeListOf<HTMLElement>} */ (document.querySelectorAll(".local-only"))).forEach((el) => (el.hidden = MODE === "online"));
  if (MODE === "online") {
    await loadMe();
  }
  await route();
  if (MODE === "online" && !ME) {     // live updates and the review badge start after logging in
    const wait = () => { if (ME) { window.removeEventListener("hashchange", wait); refreshPending(false); connect(); } };
    window.addEventListener("hashchange", wait);
    return;
  }
  refreshPending(false); askNotify();
  connect();
})();
