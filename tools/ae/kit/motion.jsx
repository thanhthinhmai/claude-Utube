// Motion inside the frame (specs/045 US3, T045): the small life that keeps a held shot moving.
// CU.mk.* make the keys ([[t, value]]) and are plain ES3 (tests/ae/test_motionkit.py runs them in node); the CU.*
// functions below put them on After Effects layers. Everything is baked as keys and seeded, so a rebuild gives the
// same frames (no wiggle(), no random() in expressions).
//   CU.faceSwap({t, eyes:[scale props], from:layer, to:layer})   the face changes behind a blink: exactly 2 frames
//                       with the eyes shut (the frame before t and the frame at t), the faces swap at t
//   CU.anticip(prop, v1, t, o)   wind-up, hold, move, overshoot, settle: {back:0.12, hold:0.08, move:0.18, over:0.06}
//   CU.settle(prop, t, amp)      a damped wobble around the value at t that is still within 12 frames
//   CU.shakeDecay(prop, t, amp, o)   a hit or a landing: amp px · e^(−dt/decay) · sin(2π·hz·dt), keyed every frame
//   CU.crowd(people, o)          each person breathes (0.25 Hz ±2 %), glances (every 2–4 s) and blinks (every 3–5 s)
//                                on their own seed; people = [{layer, head, eyes:[scale props]}]
//   CU.crowdReact(people, t, o)  everyone reacts at t (a hop or a lean) with 0–3 frames of spread
//   CU.dustBeam(comp, rect, o)   motes drifting in a beam of light (small soft dots, keyed every 3rd frame)
CU.mk = CU.mk || {};
CU.MOTION_FPS = 30;

CU.mk.rng = function (seed) {           // the same LCG as tools/ae/campath.py: integers below 2^31
  var x = Math.floor(seed || 1) % 2147483647;
  if (!x) { x = 1; }
  return function () { x = (x * 48271) % 2147483647; return x / 2147483647; };
};
CU.mk.lerp = function (a, b, u) {
  if (typeof a === "number") { return a + (b - a) * u; }
  var o = [], i;
  for (i = 0; i < a.length; i++) { o.push(a[i] + (b[i] - a[i]) * u); }
  return o;
};
CU.mk.round = function (t) { return Math.round(t * 1e6) / 1e6; };

CU.mk.faceSwap = function (t, fps) {
  fps = fps || CU.MOTION_FPS;
  var f = Math.round(t * fps), d = 1 / fps;
  return { eyes: [[CU.mk.round((f - 2) * d), 100], [CU.mk.round((f - 1) * d), 8], [CU.mk.round((f + 1) * d), 100]],
           swap: CU.mk.round(f * d) };
};

CU.mk.anticip = function (v0, v1, t, o) {
  o = o || {};
  var back = o.back === undefined ? 0.12 : o.back, hold = o.hold === undefined ? 0.08 : o.hold;
  var move = o.move === undefined ? 0.18 : o.move, over = o.over === undefined ? 0.06 : o.over;
  var wind = o.wind === undefined ? 0.12 : o.wind, past = o.past === undefined ? 0.08 : o.past;
  var a = t + back, b = a + hold, c = b + move, e = c + over, g = e + over;
  return [[CU.mk.round(t), v0], [CU.mk.round(a), CU.mk.lerp(v0, v1, -wind)], [CU.mk.round(b), CU.mk.lerp(v0, v1, -wind)],
          [CU.mk.round(c), CU.mk.lerp(v0, v1, 1 + past)], [CU.mk.round(e), CU.mk.lerp(v0, v1, 1 - past * 0.3)],
          [CU.mk.round(g), v1]];
};

CU.mk.settle = function (v, t, amp, fps) {   // amp in the value's units; done within 12 frames
  fps = fps || CU.MOTION_FPS;
  // the value at t, then +amp, −0.45 amp, +0.18 amp, rest, 3 frames apart: rest on frame 12 (an array moves on y)
  var s = [0, 1, -0.45, 0.18, 0], out = [], k, i;
  for (k = 0; k < s.length; k++) {
    var val;
    if (typeof v === "number") { val = v + amp * s[k]; }
    else { val = []; for (i = 0; i < v.length; i++) { val.push(v[i] + (i === 1 ? amp * s[k] : 0)); } }
    out.push([CU.mk.round(t + k * 3 / fps), val]);
  }
  return out;
};

CU.mk.shakeDecay = function (t, amp, o) {
  o = o || {};
  var fps = o.fps || CU.MOTION_FPS, decay = o.decay || 0.25, hz = o.hz || 14, out = [], i = 0, dt, a;
  do {
    dt = i / fps;
    a = amp * Math.exp(-dt / decay);
    out.push([CU.mk.round(t + dt), a * Math.sin(2 * Math.PI * hz * dt)]);
    i++;
  } while (a > 0.2 && i < fps * 3);
  out.push([CU.mk.round(t + i / fps), 0]);
  return out;
};

CU.mk.crowd = function (i, seed, dur, o) {
  o = o || {};
  var r = CU.mk.rng((seed || 1) * 1000 + i + 1), out = { breath: [], glance: [], blinks: [] }, t;
  var ph = r() * 4, hz = 0.25 * (0.9 + r() * 0.2), amp = o.breath === undefined ? 2 : o.breath;
  for (t = 0; t <= dur + 1e-9; t += 0.5) {
    out.breath.push([CU.mk.round(t), 100 + amp * Math.sin(2 * Math.PI * hz * t + ph)]);
  }
  t = 0.5 + r() * 2;
  var side = r() < 0.5 ? -1 : 1;
  while (t < dur) {
    var hold = 0.6 + r() * 0.6, deg = side * (4 + r() * 4);
    out.glance.push([CU.mk.round(t), 0], [CU.mk.round(t + 0.15), deg], [CU.mk.round(t + 0.15 + hold), deg], [CU.mk.round(t + 0.3 + hold), 0]);
    side = -side;
    t += 2 + r() * 2;
  }
  t = r() * 3;
  while (t < dur) { out.blinks.push(CU.mk.round(t)); t += 3 + r() * 2; }
  return out;
};

CU.mk.react = function (n, t, seed, fps) {     // the start time of each person's reaction: t + 0–3 frames
  fps = fps || CU.MOTION_FPS;
  var r = CU.mk.rng((seed || 1) * 7919 + 13), out = [], i;
  for (i = 0; i < n; i++) { out.push(CU.mk.round(t + Math.floor(r() * 4) / fps)); }
  return out;
};

CU.mk.dust = function (n, rect, dur, seed) {   // [[t, [[x, y, opacity]...]]] every 0.1 s
  var r = CU.mk.rng(seed || 11), m = [], i, out = [], t;
  for (i = 0; i < n; i++) {
    m.push([rect[0] + r() * (rect[2] - rect[0]), rect[1] + r() * (rect[3] - rect[1]), 0.03 + r() * 0.06,
            0.03 + r() * 0.06, r() * 6.283, 40 + r() * 50]);
  }
  for (t = 0; t <= dur + 1e-9; t += 0.1) {
    var row = [];
    for (i = 0; i < n; i++) {
      var p = m[i], w = (rect[2] - rect[0]) * 0.06, h = (rect[3] - rect[1]) * 0.08;
      row.push([Math.min(rect[2], Math.max(rect[0], p[0] + w * Math.sin(6.283 * p[2] * t + p[4]))),
                Math.min(rect[3], Math.max(rect[1], p[1] + h * Math.sin(6.283 * p[3] * t + p[4] * 1.7))),
                p[5] * (0.6 + 0.4 * Math.sin(6.283 * 0.2 * t + p[4]))]);
    }
    out.push([CU.mk.round(t), row]);
  }
  return out;
};

// ---------- on After Effects layers ----------
CU._hold = function (prop) {
  var i;
  for (i = 1; i <= prop.numKeys; i++) { prop.setInterpolationTypeAtKey(i, KeyframeInterpolationType.HOLD, KeyframeInterpolationType.HOLD); }
};
CU._keysAdd = function (prop, list, base) {    // list values added to base (a number or an array)
  var i;
  for (i = 0; i < list.length; i++) {
    var v = list[i][1];
    if (base !== undefined) { v = typeof base === "number" ? base + v : [base[0] + v, base[1] + v * 0.6].concat(base.length > 2 ? [base[2]] : []); }
    prop.setValueAtTime(list[i][0], v);
  }
};

CU.faceSwap = function (o) {
  var k = CU.mk.faceSwap(o.t, o.fps || (o.comp ? o.comp.frameRate : CU.MOTION_FPS)), i;
  for (i = 0; o.eyes && i < o.eyes.length; i++) {
    var p = o.eyes[i];
    for (var j = 0; j < k.eyes.length; j++) { p.setValueAtTime(k.eyes[j][0], [100, k.eyes[j][1]]); }
    CU._hold(p);
  }
  if (o.from) { CU.opa(o.from).setValueAtTime(0, 100); CU.opa(o.from).setValueAtTime(k.swap, 0); CU._hold(CU.opa(o.from)); }
  if (o.to) { CU.opa(o.to).setValueAtTime(0, 0); CU.opa(o.to).setValueAtTime(k.swap, 100); CU._hold(CU.opa(o.to)); }
  return k;
};

CU.anticip = function (prop, v1, t, o) {
  var v0 = prop.numKeys ? prop.valueAtTime(t, false) : prop.value, k = CU.mk.anticip(v0, v1, t, o), i;
  for (i = 0; i < k.length; i++) { prop.setValueAtTime(k[i][0], k[i][1]); }
  CU.ease(prop, 45);
  return k;
};

CU.settle = function (prop, t, amp) {
  var k = CU.mk.settle(prop.valueAtTime(t, false), t, amp), i;
  for (i = 0; i < k.length; i++) { prop.setValueAtTime(k[i][0], k[i][1]); }
  return k;
};

CU.shakeDecay = function (prop, t, amp, o) {
  var k = CU.mk.shakeDecay(t, amp, o);
  CU._keysAdd(prop, k, prop.valueAtTime(t, false));
  return k;
};

CU.crowd = function (people, o) {
  o = o || {};
  var dur = o.dur || (people.length && people[0].layer ? people[0].layer.containingComp.duration : 10), i, j;
  for (i = 0; i < people.length; i++) {
    var p = people[i], k = CU.mk.crowd(i, o.seed || 1, dur, o);
    if (p.layer) {
      var s = CU.scl(p.layer), s0 = s.value;
      for (j = 0; j < k.breath.length; j++) { s.setValueAtTime(k.breath[j][0], [s0[0], s0[1] * k.breath[j][1] / 100]); }
    }
    if (p.head) {
      var r = CU.rot(p.head), r0 = r.value;
      for (j = 0; j < k.glance.length; j++) { r.setValueAtTime(k.glance[j][0], r0 + k.glance[j][1]); }
      CU.ease(r, 50);
    }
    for (j = 0; p.eyes && j < p.eyes.length; j++) {
      var e = p.eyes[j];
      for (var b = 0; b < k.blinks.length; b++) {
        e.setValueAtTime(k.blinks[b], [100, 100]); e.setValueAtTime(k.blinks[b] + 1 / CU.MOTION_FPS, [100, 8]);
        e.setValueAtTime(k.blinks[b] + 3 / CU.MOTION_FPS, [100, 100]);
      }
      CU._hold(e);
    }
  }
};

CU.crowdReact = function (people, t, o) {
  o = o || {};
  var ts = CU.mk.react(people.length, t, o.seed || 1), i;
  for (i = 0; i < people.length; i++) {
    var P = CU.pos(people[i].layer), v = P.valueAtTime(ts[i], false);
    var up = [v[0], v[1] - (o.hop === undefined ? 18 : o.hop)];
    var k = CU.mk.anticip(v, up, ts[i], { move: 0.12, over: 0.05 });
    for (var j = 0; j < k.length; j++) { P.setValueAtTime(k[j][0], k[j][1]); }
    P.setValueAtTime(k[k.length - 1][0] + 0.25, v);
  }
  return ts;
};

CU.dustBeam = function (comp, rect, o) {
  o = o || {};
  var n = o.count || 40, k = CU.mk.dust(n, rect, comp.duration, o.seed || 11), i, j, out = [];
  for (i = 0; i < n; i++) {
    var L = comp.layers.addShape(), g = L.property("ADBE Root Vectors Group").addProperty("ADBE Vector Group");
    var el = g.property("ADBE Vectors Group").addProperty("ADBE Vector Shape - Ellipse");
    el.property("ADBE Vector Ellipse Size").setValue([o.size || 5, o.size || 5]);
    var fl = g.property("ADBE Vectors Group").addProperty("ADBE Vector Graphic - Fill");
    fl.property("ADBE Vector Fill Color").setValue(CU.hex(o.color || "#FFF4D6"));
    L.name = "dust" + i;
    try { CU.fx(L, "ADBE Gaussian Blur 2").property(1).setValue(2); } catch (e) { }
    for (j = 0; j < k.length; j += 3) { CU.pos(L).setValueAtTime(k[j][0], [k[j][1][i][0], k[j][1][i][1]]); CU.opa(L).setValueAtTime(k[j][0], k[j][1][i][2]); }
    out.push(L);
  }
  return out;
};
