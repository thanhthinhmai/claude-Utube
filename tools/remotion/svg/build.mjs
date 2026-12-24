// specs/082 research R2: bundle a film's stage for Node, to draw its frames as SVG without a browser.
//   node build.mjs <rm dir> <out.cjs>
// Shots import '../../engine' through the stage's links, so links are kept (like render.mjs: symlinks false);
// react, react-dom, remotion and @remotion/player are forced to one copy; font loaders become no-ops.
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const NM = path.join(here, '..', 'node_modules');
const require = createRequire(path.join(here, '..', 'package.json'));
const esbuild = require('esbuild');
const [rm, out] = process.argv.slice(2);
if (!rm || !out) { console.error('usage: node build.mjs <rm dir> <out.cjs>'); process.exit(2); }
const src = path.join(rm, 'src');
const stub = path.join(here, 'fontstub.ts');
await esbuild.build({
  entryPoints: [path.join(here, 'entry.tsx')], bundle: true, platform: 'node', format: 'cjs', outfile: out,
  jsx: 'automatic', logLevel: 'error', preserveSymlinks: true, nodePaths: [NM],
  alias: { react: path.join(NM, 'react'), 'react-dom': path.join(NM, 'react-dom'), remotion: path.join(NM, 'remotion'),
    '@remotion/player': path.join(NM, '@remotion/player') },
  define: { 'process.env.NODE_ENV': '"production"' },
  plugins: [{ name: 'studio', setup(b) {
    b.onResolve({ filter: /^@remotion\/(google-fonts|fonts)(\/|$)/ }, () => ({ path: stub }));
    b.onResolve({ filter: /^studio-episodes$/ }, () => ({ path: path.join(src, 'episodes', 'index.ts') }));
    b.onResolve({ filter: /^studio-config$/ }, () => ({ path: path.join(src, 'studio.config.ts') }));
  } }],
});
console.log(JSON.stringify({ built: out }));
