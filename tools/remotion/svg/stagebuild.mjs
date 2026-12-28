// specs/086: bundle the stage scenes of a film for Node.
//   node stagebuild.mjs <rm dir> <out.cjs> <episode folder inside src/episodes>
import path from 'node:path';
import fs from 'node:fs';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const NM = path.join(here, '..', 'node_modules');
const esbuild = createRequire(path.join(here, '..', 'package.json'))('esbuild');
const [rm, out, slug] = process.argv.slice(2);
if (!slug) { console.error('usage: node stagebuild.mjs <rm dir> <out.cjs> <episode>'); process.exit(2); }
const dir = path.join(rm, 'src', 'episodes', slug, 'stage');
const ids = fs.readdirSync(dir).filter((f) => /^S[0-9]{1,3}[a-z]?\.tsx?$/.test(f)).map((f) => f.replace(/\.tsx?$/, '')).sort();
const src = ids.map((s) => `import ${s} from './${s}';`).join('\n') + `\nimport * as cast from './cast';\nexport const SCENES = { ${ids.join(', ')} };\nexport const CAST = (cast as any).CAST ?? (cast as any).default;\n`;
try {
  await esbuild.build({
    entryPoints: [path.join(here, 'stage.ts')], bundle: true, platform: 'node', format: 'cjs', outfile: out, jsx: 'automatic',
    logLevel: 'silent', preserveSymlinks: true, nodePaths: [NM],
    alias: { react: path.join(NM, 'react'), remotion: path.join(NM, 'remotion') },
    define: { 'process.env.NODE_ENV': '"production"' },
    plugins: [{ name: 'scenes', setup(b) {
      b.onResolve({ filter: /^studio-stage$/ }, () => ({ path: 'scenes', namespace: 'studio' }));
      b.onResolve({ filter: /^studio-kit$/ }, () => ({ path: path.join(rm, 'src', 'engine', 'stage', 'index.tsx') }));
      b.onLoad({ filter: /.*/, namespace: 'studio' }, () => ({ contents: src, loader: 'ts', resolveDir: dir }));
    } }],
  });
} catch (e) {
  const m = e.errors?.[0];
  console.log(JSON.stringify({ error: m ? `${m.location ? `${path.basename(m.location.file)} line ${m.location.line}: ` : ''}${m.text}` : e.message }));
  process.exit(1);
}
console.log(JSON.stringify({ scenes: ids }));
