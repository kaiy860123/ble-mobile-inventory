import { build } from 'esbuild';
import { mkdir, copyFile, cp, writeFile } from 'node:fs/promises';
await mkdir('web/dist', { recursive: true });
const manifest = process.argv.includes('--course-list');
const compiled = await build({ entryPoints: ['web/main.js', 'web/marker.js', 'web/showcase.js', 'web/screen.js'], bundle: true, splitting: true, format: 'esm', target: ['es2022'], outdir: 'web/dist/assets', minify: true, sourcemap: false, metafile: manifest, loader: { '.png': 'file', '.woff2': 'file' } });
if (manifest) {
  await mkdir('artifacts/final-1217', {recursive:true});
  await writeFile('artifacts/final-1217/bundle-list.json', JSON.stringify(compiled.metafile.outputs));
}
await copyFile('web/index.html', 'web/dist/index.html');
await copyFile('web/operations.html', 'web/dist/operations.html');
await copyFile('web/style.css', 'web/dist/style.css');
await copyFile('web/overrides.css', 'web/dist/overrides.css');
await cp('web/public', 'web/dist', { recursive: true });
await copyFile('node_modules/maplibre-gl/LICENSE.txt', 'web/dist/licenses/maplibre-gl-LICENSE.txt');
await copyFile('node_modules/leaflet/LICENSE', 'web/dist/licenses/leaflet-LICENSE.txt');
await writeFile('web/dist/.nojekyll', '');
console.log('Built web/dist for Raspberry Pi or GitHub Pages.');
