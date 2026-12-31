"""The faults the owner and the judges saw in the trial films (specs/086, research R8), each as a wrong and a right scene.
15 that a machine can measure (SC-004), then the faults the trial did not have. Each side is one scene, or two over a cut."""
import json
from pathlib import Path

SET = '''PROPS = {"crate": {"size": [.44, .3, .3], "grips": {"left": [-.22, -.15, .13], "right": [.22, -.15, .13]}}, "jar": {"r": .11, "h": .24}, "lid": {"r": .1, "h": .04},
         "mug": {"r": .045, "h": .1}, "rug": {"size": [1.5, .9, .01]}}
SURFACES = {"table": {"z": .74, "x": [-.95, .95], "y": [-.4, .4]}, "floor": {"z": 0, "x": [-4, 4], "y": [-4, 1.8]}, "seat": {"z": .42, "x": [-2.2, -1.7], "y": [-.9, -.5]}}
SPOTS = {"door": [2.3, 1.5, 0]}
LIGHT = {"kind": "POINT", "pos": [0, -2.2, 2.5], "normal": [0, -.6, .8], "power": 95, "shade": "#c9bfe2", "range": [.04, .32]}


def build(k, variant):
    W, D, T = k.mat("#a9683c", .5, var=.15), k.mat("#7c4a2c", .55, var=.1), k.mat("#f0e2cf", .5)
    q = k.rng(2)
    for i in range(44):
        k.box((-4.3 + .2 * i, 1.85, 1.35), (.2, .1, 2.7), k.mat(("#8cc3b4", "#80b8a9")[i % 2], .9), 0)
        k.box((-4.3 + .2 * i, -1.2, -.03), (.19, 6.2, .05), k.mat(q.choice(["#b9794a", "#b07144", "#c08250"]), .4, var=.1), .005)
    k.box((0, 1.78, .12), (8.8, .05, .24), T, .01)
    k.box((-1.3, 1.79, 1.65), (1.3, .02, 1.1), k.mat("#bfe3ff" if variant != "night" else "#24305c", .5, emit=.8), 0)
    for z in (1.06, 2.24):
        k.box((-1.3, 1.76, z), (1.44, .07, .08), T, .01)
    k.box((1.35, 1.6, .45), (1.7, .45, .9), W, .02)
    k.box((0, 0, .715), (1.9, .8, .05), W, .012)
    for x in (-.88, .88):
        for y in (-.33, .33):
            k.box((x, y, .35), (.08, .08, .7), D, .01)
    k.box((-1.95, -.7, .4), (.5, .4, .04), W, .01)
    for x in (-2.15, -1.75):
        for y in (-.85, -.55):
            k.box((x, y, .19), (.05, .05, .38), D, .01)
    k.lamp("AREA", (-1.3, 1.6, 1.7), 60, (1, .95, .85), look=(0, -.6, .4), size=1.1)
    k.lamp("AREA", (0, -3.4, 2.5), 60, (1, .86, .66), look=(0, .8, .9), size=2.4)
    k.lamp("AREA", (0, .2, 2.6), 46, (1, .86, .66), look=(0, 0, 0), size=2.4)
    k.sky([(0, "#cfe6ff"), (1, "#8fc0f0")], .4)


def props(k, variant):
    W, D = k.mat("#d9a45c", .6, var=.1), k.mat("#8a5a30", .6)

    def crate():
        k.box((0, 0, .15), (.42, .28, .28), k.mat("#6b4526", .8), .005)
        for z in (.05, .15, .25):
            k.box((0, 0, z), (.44, .3, .075), W, .006)
        for x in (-.2, .2):
            k.box((x, -.152, .15), (.04, .012, .29), D, .003)

    def jar():
        k.cyl((0, 0, .1), .088, .19, k.mat("#c9dd86", .2, emit=.15), .01)
        k.cyl((0, 0, .11), .108, .22, k.glass(), .012)

    def lid():
        k.cyl((0, 0, .02), .1, .035, k.mat("#eebc3a", .2, .85, .18), .006)

    def mug():
        k.cyl((0, 0, .05), .045, .1, k.mat("#d9574a", .3), .006)
        k.cyl((0, 0, .098), .037, .006, k.mat("#5a3320", .3), 0)

    def rug():
        k.box((0, 0, .005), (1.5, .9, .01), k.mat("#c8503f", .95), .004)
        k.box((0, 0, .011), (1.3, .7, .003), k.mat("#f0b03c", .95), .001)

    return {"crate": crate, "jar": jar, "lid": lid, "mug": mug, "rug": rug}
'''
CAST = '''import type { Who } from '../../../engine/stage';
import { bun, cap } from '../../../engine/stage';
export const CAST: Record<string, Who> = {
  lead: { coat: '#f2b632', dark: '#d8952a', leg: '#4d5a94', shoe: '#8a4f36', scarf: '#2f9c94', hat: cap('#c8503f', '#a23c36'), hair: '#6b3a2a', kind: 'jacket', buttons: 2 },
  gran: { coat: '#8d5a9e', dark: '#74468a', leg: '#5b4a7a', shoe: '#4a3a5a', hat: bun('#c9c6d8'), hair: '#c9c6d8', glasses: true, kind: 'dress', scarf: '#e98a5c', brow: '#8d86a8' },
};
'''
HEAD = "import * as K from '../../../engine/stage';\nconst { act, carry, dolly, faces, gesture, holdFrom, hug, listen, merge, nod, over, point, reachOut, sit, spring, stage, still, two, walk, during } = K;\n"
WIDE = "cam: (t) => dolly(t, 2, { from: [0, -4.5, 1.5], to: [0, -4.2, 1.45], look: [0, 0, .95], lens: 34 })"


def S(body, cam=WIDE, place="room", more=""):
    return f"{HEAD}export default stage({{ place: '{place}', {more} {cam},\n{body}\n}});\n"


G = "gran: (t) => act({ at: [-.9, -.75] }, listen(t, 'lead', { mood: 'warm', nods: [.6] }))"
L = "lead: (t) => act({ at: [.9, -.75], look: 'gran', body: 'gran' }, gesture(t, 'R', .3, 1.4))"
CARRY = "crate: (_, w) => { const p = w.pose('lead').at; return { at: [p[0], p[1] - .2, .72], by: 'lead' }; }"
GO = "walk(t, { from: [%s, -.9], to: [%s, -.9], v: .9 })"
RUN = lambda a, b, hold=True: S(f"cast: {{ lead: (t) => act({GO % (a, b)}{', carry(' + repr('crate') + ', ' + repr('hold') + ')' if hold else ''}) }}, " + (f"props: {{ {CARRY} }}" if hold else ""))  # noqa: E731
HUG = ("cast: { lead: (t) => act({ at: [.14, -.95], look: 'gran', body: 'gran', face: { mk: 'smile', lid: .8 } }, hug('gran', Math.max(0, Math.min(1, spring(t, .2, .4))))),"
       " gran: (t) => act({ at: [-.3, %s], look: 'lead', body: 'lead', face: { mk: 'smile', lid: .8 } }, hug('lead', Math.max(0, Math.min(1, spring(t, .35, .4))))) },")
TOUCH = ("touch: [{ who: ['gran', 'lead'], from: 0, to: 9, order: ['gran.legs', 'lead.legs', 'lead.armR', 'lead.handR', 'gran.armL', 'gran.handL', 'gran.body', 'gran.head', 'lead.body', "
         "'gran.armR', 'gran.handR', 'lead.head', 'lead.armL', 'lead.handL'] }],")
NEAR = "cam: (t) => two([-.5, -.9], [.5, -.9], 2.7 - .1 * t, { look: 1.1 })"
MUG = lambda y: f"mug: (_, w) => ({{ at: [.62, {y}, .74], on: 'table' }})"  # noqa: E731
JAR = "jar: (_, w) => w.put('table', .1, -.1{0})"

# id: (rule, wrong, right); a pair of scenes = over a cut
FAULTS = {
    1: ("card_cut", S(HUG % "-.99", NEAR), S(HUG % "-.8" + TOUCH, NEAR)),
    2: ("cut_hold", [RUN("1.4", "-.4"), S("cast: { lead: (t) => act(" + GO % ("-.45", "-1.6") + ") }", "cam: (t, w) => { const p = w.pose('lead').at; return still([p[0], -2.6, 1.4], [p[0], 0, 1.35], { lens: 40 }); }")],
        [RUN("1.4", "-.4"), S("cast: { lead: (t) => act(" + GO % ("-.45", "-1.6") + ", carry('crate', 'hold')) }, props: { " + CARRY + " }", "cam: (t, w) => { const p = w.pose('lead').at; return still([p[0], -2.6, 1.3], [p[0], 0, 1.1], { lens: 36 }); }")]),
    3: ("cut_heading", [RUN("-1.6", ".2", False), RUN(".25", "-1.5", False)], [RUN("-1.6", ".2", False), RUN(".25", "1.9", False).replace(WIDE, "cam: () => still([3.4, -3.9, 1.5], [1, -.8, 1], { lens: 36 })")]),
    4: ("hand_off", S(f"cast: {{ {G}, lead: (t) => act({{ at: [.6, -.9], L: {{ to: [-46, -112] }}, R: {{ to: [46, -112] }} }}, nod(t, .5)) }}, props: {{ {CARRY} }}"),
        S(f"cast: {{ {G}, lead: (t) => act({{ at: [.6, -.9] }}, carry('crate', 'hold'), nod(t, .5)) }}, props: {{ {CARRY} }}")),
    5: ("floating", S(f"cast: {{ {G}, {L} }}, props: {{ crate: () => ({{ at: [.1, -.7, .6] }}) }}"), S(f"cast: {{ {G}, {L} }}, props: {{ crate: () => ({{ at: [.1, -1.1, 0], on: 'floor' }}) }}")),
    6: ("stiff", S(f"cast: {{ {G}, lead: (t) => act({{ at: [.9, -.75], look: 'gran', body: 'gran', wear: `<path d=\"M20 -190Q${{(70 + 9 * Math.sin(t * 14)).toFixed(1)}} -170 90 ${{(-190 + 16 * Math.cos(t * 14)).toFixed(1)}}\" stroke=\"#2f9c94\" stroke-width=\"14\" fill=\"none\"/>` }}, gesture(t, 'R', .3, 1.4)) }}"),
        S(f"cast: {{ {G}, {L} }}")),
    7: ("face_cut", S(f"cast: {{ {G}, {L} }}", "cam: (t) => still([.9, -3.1 + .1 * t, 1.1], [.9, 0, .8], { lens: 50 })"), S(f"cast: {{ {G}, {L} }}", "cam: (t) => still([.9, -3.1 + .1 * t, 1.4], [.9, 0, 1.3], { lens: 42 })")),
    9: ("cut_prop", [S(f"cast: {{ {G}, {L} }}, props: {{ rug: () => ({{ at: [0, -1.4, 0], on: 'floor', state: 'dry' }}) }}"), S(f"cast: {{ {G}, {L} }}, props: {{ rug: () => ({{ at: [0, -1.4, 0], on: 'floor', state: 'wet' }}) }}", "cam: () => still([1.9, -3.6, 1.9], [0, -.8, .7], { lens: 32 })")],
        [S(f"cast: {{ {G}, {L} }}, props: {{ rug: () => ({{ at: [0, -1.4, 0], on: 'floor', state: 'dry' }}) }}"), S(f"cast: {{ {G}, {L} }}, props: {{ rug: () => ({{ at: [0, -1.4, 0], on: 'floor' }}) }}", "cam: () => still([1.9, -3.6, 1.9], [0, -.8, .7], { lens: 32 })")]),
    10: ("cut_prop", [S(f"cast: {{ {G}, {L} }}, props: {{ {JAR.format('')}, lid: (_, w) => w.put('table', .4, -.1) }}"), S(f"cast: {{ {G}, {L} }}, props: {{ {JAR.format('')} }}", "cam: () => still([1.7, -3.2, 1.8], [0, -.3, .8], { lens: 36 })")],
         [S(f"cast: {{ {G}, {L} }}, props: {{ {JAR.format('')}, lid: (_, w) => w.put('table', .4, -.1) }}"), S(f"cast: {{ {G}, {L} }}, props: {{ {JAR.format('')}, lid: (_, w) => w.put('table', .4, -.1) }}", "cam: () => still([1.7, -3.2, 1.8], [0, -.3, .8], { lens: 36 })")]),
    12: ("pop", S(f"cast: {{ {L}, gran: (t) => t < 1 ? act({{ at: [-.9, -.75], look: 'lead' }}) : act({{ at: [-.9, -.75], look: 'lead', R: {{ to: [64, -150], kind: 'open' }}, L: {{ to: [-64, -150], kind: 'open' }} }}) }}"),
         S(f"cast: {{ {L}, gran: (t) => act({{ at: [-.9, -.75], look: 'lead' }}, gesture(t, 'R', 1, 3), gesture(t, 'L', 1, 3)) }}")),
    13: ("sink", S(f"cast: {{ {G}, lead: (t) => act({{ at: [.5, .55], look: 'gran' }}, reachOut(t, 'L', [.3, .2, .64], .3)) }}"), S(f"cast: {{ {G}, lead: (t) => act({{ at: [.5, .55], look: 'gran' }}, reachOut(t, 'L', [.3, .2, .81], .3)) }}")),
    15: ("order", S(f"cast: {{ {G}, lead: (t) => act({{ at: [.62, .02 + .05 * Math.max(0, Math.min(8, Math.round((t - .8) * 30))) / 8, 0] }}, nod(t, .5)) }}, props: {{ {MUG('.05')} }}", "cam: () => still([.6, -3, 1.4], [.6, 0, 1], { lens: 36 })"),
         S(f"cast: {{ {G}, lead: (t) => act({{ at: [.62, .5] }}, nod(t, .5)) }}, props: {{ {MUG('-.1')} }}", "cam: () => still([.6, -3, 1.4], [.6, 0, 1], { lens: 36 })")),
    16: ("pop", S(f"cast: {{ {L}, gran: (t) => act(t < 1 ? {{ at: [-1.95, -1.12] }} : merge(sit([-1.95, -1.12]), {{ L: {{ to: [-10, -140] }}, R: {{ to: [10, -140] }} }}), {{ look: 'lead' }}) }}", "cam: () => still([-.5, -4.6, 1.5], [-.5, 0, .9], { lens: 34 })"),
         S(f"cast: {{ {L}, gran: (t) => act(sit([-1.95, -1.12]), {{ look: 'lead' }}, nod(t, .8)) }}", "cam: () => still([-.5, -4.6, 1.5], [-.5, 0, .9], { lens: 34 })")),
    21: ("cut_time", [S(f"cast: {{ {G}, {L} }}", more="time: 'noon',"), S(f"cast: {{ {G}, {L} }}", "cam: (t, w) => over(w, [-.9, -.75], [.9, -.75], { back: 1.1 })", more="time: 'night', variant: 'night',")],
         [S(f"cast: {{ {G}, {L} }}", more="time: 'noon',"), S(f"cast: {{ {G}, {L} }}", "cam: (t, w) => over(w, [-.9, -.75], [.9, -.75], { back: 1.1 })", more="time: 'noon',")]),
    22: ("cut_twice", [S(f"cast: {{ {G}, {L} }}"), S(f"cast: {{ {L.replace(chr(39) + 'gran' + chr(39), '0')} }}", place="yard")], [S(f"cast: {{ {G} }}".replace("'lead'", "0").replace("listen(t, 0", "listen(t, 'camera'")), S(f"cast: {{ {L.replace(chr(39) + 'gran' + chr(39), '0')} }}", place="yard")]),
    # what the trial did not have
    31: ("reach", S(f"cast: {{ {G}, lead: (t) => act({{ at: [1.6, -.75] }}, reachOut(t, 'L', [.2, -.5, 1], .3)) }}"), S(f"cast: {{ {G}, lead: (t) => act({{ at: [.6, -.75] }}, reachOut(t, 'L', [.2, -.5, 1], .3)) }}")),
    32: ("slide", S(f"cast: {{ {G}, lead: (t) => act({{ at: [1.4 - .5 * t, -.75], look: 'gran', body: 'gran' }}) }}"), S(f"cast: {{ {G}, lead: (t) => act(walk(t, {{ from: [1.4, -.75], to: [.4, -.75], v: .8, then: 'gran' }})) }}")),
    33: ("face_hidden", S(f"cast: {{ {G}, lead: (t) => act({{ at: [-.72, -1.5], look: 'gran', body: 'gran' }}, nod(t, .5)) }}", "cam: () => still([-.55, -4.4, 1.5], [-.6, 0, 1], { lens: 40 })"), S(f"cast: {{ {G}, {L} }}", "cam: () => still([-.1, -4.4, 1.5], [-.1, 0, 1], { lens: 36 })")),
    34: ("edge_on", S(f"cast: {{ {G}, {L} }}", "cam: () => K.down([0, -.7, 0], 4, .5, { lens: 30 })"), S(f"cast: {{ {G}, {L} }}", "cam: () => still([0, -3.4, 3.4], [0, -.6, .6], { lens: 30 })")),
    35: ("speaker", S(f"cast: {{ {G}, lead: (t) => act({{ at: [.9, -.75], look: 'gran', face: {{ mk: 'talka' }} }}, nod(t, .5)) }}"), S(f"cast: {{ {G}, {L} }}")),
    36: ("cut_place", [S(f"cast: {{ {G}, {L} }}"), S(f"cast: {{ {G.replace('[-.9, -.75]', '[-2.1, -1.6]')}, {L} }}", "cam: () => still([-2.2, -4.8, 1.6], [-.4, -.7, 1], { lens: 30 })")],
         [S(f"cast: {{ {G}, {L} }}"), S(f"cast: {{ {G}, {L} }}", "cam: () => still([-2.2, -4.2, 1.6], [0, -.7, 1], { lens: 32 })")]),
    37: ("cut_180", [S(f"cast: {{ {G}, {L} }}"), S(f"cast: {{ {G}, {L} }}", "cam: () => still([-.6, 1.6, 1.5], [0, -.8, 1], { lens: 24 })")], [S(f"cast: {{ {G}, {L} }}"), S(f"cast: {{ {G}, {L} }}", "cam: (t, w) => over(w, [-.9, -.75], [.9, -.75], { back: 1.1 })")]),
    38: ("cut_jump", [S(f"cast: {{ {G}, {L} }}"), S(f"cast: {{ {G}, {L} }}", "cam: () => still([.2, -4.3, 1.5], [.1, 0, 1], { lens: 35 })")], [S(f"cast: {{ {G}, {L} }}"), S(f"cast: {{ {G}, {L} }}", "cam: () => still([1.9, -2.9, 1.5], [0, -.7, 1.05], { lens: 36 })")]),
    39: ("elbows", S(f"cast: {{ {G}, lead: (t) => act({{ at: [.6, -.9] }}, merge({{ L: {{ ...carry('crate', 'hold').L!, bend: -1 }}, R: {{ ...carry('crate', 'hold').R!, bend: 1 }} }}), nod(t, .5)) }}, props: {{ {CARRY} }}"),
        S(f"cast: {{ {G}, lead: (t) => act({{ at: [.6, -.9] }}, carry('crate', 'hold'), nod(t, .5)) }}, props: {{ {CARRY} }}")),
    40: ("sink", S(f"cast: {{ {G}, lead: (t) => act({{ at: [.5, .55], look: 'gran' }}, reachOut(t, 'L', [.3, .2, .77], .3)) }}"), S(f"cast: {{ {G}, lead: (t) => act({{ at: [.5, .55], look: 'gran' }}, reachOut(t, 'L', [.3, .2, .81], .3)) }}")),
    41: ("card_cut", S(f"cast: {{ {L}, gran: (t) => act(sit([-1.95, -.95]), {{ look: 'lead' }}) }}", "cam: () => still([-.5, -4.6, 1.5], [-.5, 0, .9], { lens: 34 })"),
         S(f"cast: {{ {L}, gran: (t) => act(sit([-1.95, -1.12]), {{ look: 'lead' }}) }}", "cam: () => still([-.5, -4.6, 1.5], [-.5, 0, .9], { lens: 34 })")),
}
CAST2 = '''import type { Who } from '../../../engine/stage2';
import { bun, workcap } from '../../../engine/stage2';
export const CAST: Record<string, Who> = {
  lead: { cut: 'shirt', coat: '#f2b632', leg: '#4d5a94', shoe: '#8a4f36', hat: workcap('#c8503f', '#a23c36', '#6b3a2a'), hair: '#6b3a2a' },
  gran: { build: 'round', cut: 'dress', coat: '#8d5a9e', leg: '#5b4a7a', shoe: '#4a3a5a', hat: bun('#c9c6d8'), hair: '#c9c6d8', glasses: true, brow: '#8d86a8', idle: 'front' },
};
'''
TURN = "cast: { %s, lead: (t) => act({ at: [.9, -.75], look: 'gran', body: 0, R: { to: [58, -150], kind: 'open', ang: %s } }) }"
FINGERS = {                                                   # specs/092: only the cast of engine/stage2 has fingers to look at
    50: ("fingers", S(TURN % (G, "t < 1 ? -90 : 80")), S(TURN % (G, "-90 + 60 * spring(t, .8, .5, 0)"))),
}
TRIAL = [k for k in FAULTS if k < 30]                         # the 15 of the trial films
FRAMES = 60


def scenes(side: str) -> dict:
    """{shot: (fault, code)} of one side ("wrong" or "right"): S9 alone, S9a and S9b over a cut."""
    out = {}
    for k, (_, *both) in FAULTS.items():
        x = both[side == "right"]
        for tag, code in (("", x),) if isinstance(x, str) else zip("ab", x):
            out[f"S{k}{tag}"] = (k, code)
    return out


def film(d: Path, side: str, kit: str = "stage") -> list:
    """A film of these scenes in the folder d; returns the shots."""
    sc = scenes(side)
    if kit == "stage2":                                        # specs/092: the same cases, and its own, with the second cast
        sc |= {f"S{k}": (k, both[side == "right"]) for k, (_, *both) in FINGERS.items()}
        sc = {s: (k, code.replace("engine/stage'", "engine/stage2'")) for s, (k, code) in sc.items()}
    (d / "episode" / "stage").mkdir(parents=True)
    (d / "blender" / "sets").mkdir(parents=True)
    (d / "public").mkdir()
    for n in ("room", "yard"):
        (d / "blender" / "sets" / f"{n}.py").write_text(SET)
    (d / "episode" / "stage" / "cast.ts").write_text(CAST2 if kit == "stage2" else CAST)
    for s, (_, code) in sc.items():
        (d / "episode" / "stage" / f"{s}.tsx").write_text(code)
    seg = [{"shot": s, "a": i * FRAMES, "b": (i + 1) * FRAMES, "t0": 0, "t1": FRAMES, "line": ""} for i, s in enumerate(sc)]
    (d / "film.json").write_text(json.dumps({"engine": "remotion", "slug": d.name, "fps": 30, "board": False, "renderer": "fframes"}))
    (d / "episode" / "timeline.json").write_text(json.dumps({"slug": d.name, "title": "Faults", "fps": 30, "total": len(seg) * FRAMES, "segments": seg,
                                                              "shots": [{"id": s["shot"], "size": "wide", "key": 40, "len": FRAMES, "first": s["a"]} for s in seg]}))
    (d / "episode" / "shots.tsx").write_text("import React from 'react';\nimport { Stage } from '../../engine/stage';\nimport * as P from './plates';\n"
                                             + "".join(f"export const {s}: React.FC<any> = ({{ t }}) => <Stage view={{P.stage_{s}}} t={{t}} />;\n" for s in sc))
    ids = list(sc)                                            # one case after another: the cut between two cases is a jump in time
    (d / "episode" / "stage" / "ledger.json").write_text(json.dumps({f"{a}>{b}": {"time": True, "why": "another case"} for a, b in zip(ids, ids[1:]) if sc[a][0] != sc[b][0]}))
    ep = json.dumps({"slug": d.name})
    for n, text in (("words.json", "[]"), ("episode.json", ep), ("plates.ts", "export {};\n"), ("index.tsx",
                    "import { defineEpisode, Timeline } from '../../engine';\nimport timeline from './timeline.json';\nimport * as SH from './shots';\n"
                    "export const faults = defineEpisode('Faults', { timeline: timeline as Timeline, shots: SH as any, bg: '#EFE7D4' });\n")):
        (d / "episode" / n).write_text(text)
    return list(sc)
