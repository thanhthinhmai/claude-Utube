// specs/082 T008: node ffsvg_harness.mjs <W> <H> < markup → {"svg"} or {"error", "unsupported"}
import { toSvg } from '../../tools/remotion/svg/tosvg.mjs';
let s = '';
process.stdin.on('data', (d) => (s += d)).on('end', () => {
  try {
    console.log(JSON.stringify({ svg: toSvg(s, +process.argv[2], +process.argv[3]) }));
  } catch (e) {
    console.log(JSON.stringify({ error: e.message, unsupported: e.unsupported || null }));
  }
});
