PROPS = {"jar": {"r": .11, "h": .24}}
SURFACES = {"table": {"z": .74, "x": [-.95, .95], "y": [-.4, .4]}, "floor": {"z": 0, "x": [-3, 3], "y": [-3, 1.8]}}
SPOTS = {"door": [2.3, 1.5, 0], "window": [-1.3, 1.8, 1.6]}
LIGHT = {"kind": "POINT", "pos": [0, -2.2, 2.5], "normal": [0, -.6, .8], "power": 95, "shade": "#c9bfe2", "range": [.04, .32]}


def build(k, variant):
    P = (k.mat("#8cc3b4", .9), k.mat("#80b8a9", .9))
    W, WD, TRIM = k.mat("#a9683c", .5, var=.15), k.mat("#7c4a2c", .55, var=.1), k.mat("#f0e2cf", .5)
    q = k.rng(2)
    for i in range(32):
        k.box((-3.1 + .2 * i, 1.85, 1.35), (.2, .1, 2.7), P[i % 2], 0)
        k.box((-3.1 + .2 * i, -1.2, -.03), (.19, 6.2, .05), k.mat(q.choice(["#b9794a", "#b07144", "#c08250"]), .4, var=.1), .005)
    for x in (-3.2, 3.2):
        k.box((x, -1.2, 1.35), (.1, 6.2, 2.7), P[0], 0)
    k.box((0, 1.78, .12), (6.4, .05, .24), TRIM, .01)
    k.box((0, 1.77, .92), (6.4, .06, .06), TRIM, .01)
    k.box((0, 1.79, .52), (6.4, .03, .78), k.mat("#efe0c8", .6), 0)
    k.box((0, 1.78, 2.62), (6.4, .08, .12), TRIM, .02)
    # the window: a bright sky behind bars
    k.box((-1.3, 1.79, 1.65), (1.3, .02, 1.1), k.mat("#bfe3ff", .5, emit=2.2), 0)
    for x in (-1.98, -1.3, -.62):
        k.box((x, 1.76, 1.65), (.08, .07, 1.25), TRIM, .01)
    for z in (1.06, 1.65, 2.24):
        k.box((-1.3, 1.76, z), (1.44, .07, .08), TRIM, .01)
    for s in (-1, 1):
        for i in range(5):
            k.cyl((-1.3 + s * (.72 + i * .06), 1.69 - .02 * (i % 2), 1.62), .045, 1.4, k.mat("#c8503f", .9), .01)
    # the dresser with plates and pots
    k.box((1.35, 1.6, .45), (1.7, .45, .9), W, .02)
    for i in range(3):
        k.box((.8 + .55 * i, 1.36, .45), (.48, .02, .74), WD, .01)
        k.ball((.8 + .55 * i, 1.34, .5), .025, k.mat("#e0b050", .3, .8))
    for z in (1.35, 1.8):
        k.box((1.35, 1.68, z), (1.7, .22, .04), W, .008)
        for i in range(7):
            k.cyl((.65 + .23 * i, 1.68, z + .11), .07, .17, k.mat(("#d29a35", "#c4704f", "#5f9fb0", "#efe0cb", "#8c5a9e", "#8cbf2f", "#d9709a")[(i + int(z * 10)) % 7], .4), .01)
    # the table
    k.box((0, 0, .715), (2.0, .85, .05), W, .012)
    for x in (-.88, .88):
        for y in (-.33, .33):
            k.box((x, y, .35), (.08, .08, .7), WD, .01)
    k.box((0, 0, .742), (.9, .5, .004), k.mat("#f7eedd", .9), 0)
    k.cyl((-.45, .1, .80), .08, .12, k.mat("#d9774a", .6), .01, r2=.1)
    for i in range(12):
        k.ball((-.45 + .07 * k.math.cos(i * 2.4), .1 + .06 * k.math.sin(i * 2.4), .92 + .015 * i), .05, k.mat(("#4f8f3c", "#6bab45")[i % 2], .6), (1.4, .7, .8), (0, .4, i))
    k.lamp("AREA", (-1.3, 1.6, 1.7), 60, (1, .95, .85), look=(0, -.6, .4), size=1.1)
    k.lamp("AREA", (0, -3.4, 2.5), 60, (1, .86, .66), look=(0, .8, .9), size=2.4)
    k.lamp("AREA", (0, .2, 2.6), 46, (1, .86, .66), look=(0, 0, 0), size=2.4)
    k.sky([(0, "#cfe6ff"), (1, "#8fc0f0")], .4)


def props(k, variant):
    def jar():
        G = (k.mat("#6fa52f", .35, emit=.1), k.mat("#92c244", .35, emit=.1))
        k.cyl((0, 0, .1), .088, .19, k.mat("#c9dd86", .2, emit=.15), .01)
        for i in range(11):
            a = i * 2 * k.math.pi / 11
            k.ball((.066 * k.math.cos(a), .066 * k.math.sin(a), .1), .031, G[i % 2], (1, 1, 2.6))
        k.cyl((0, 0, .11), .108, .22, k.glass(), .012)
        k.cyl((0, 0, .235), .1, .035, k.mat("#eebc3a", .2, .85, .18), .006)
        k.box((0, -.111, .1), (.09, .006, .08), k.mat("#fbf3e2", .8), .002)
    return {"jar": jar}
