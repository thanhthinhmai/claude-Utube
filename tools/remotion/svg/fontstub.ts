// specs/082: the frames are drawn by fframes, which loads its own font files; Node has no FontFace to load into.
export const loadFont = (..._a: unknown[]) => ({ fontFamily: '', fonts: {}, unicodeRanges: {}, waitUntilDone: () => Promise.resolve() });
