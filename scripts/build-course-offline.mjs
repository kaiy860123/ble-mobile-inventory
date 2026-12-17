// Build the classroom presentation only. There is no live-control API in this edition.
import { build } from 'esbuild';
import { readFile, mkdir, writeFile } from 'node:fs/promises';
import { resolve, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root=fileURLToPath(new URL('../',import.meta.url));
const output=resolve(root,'artifacts/final-1217/offline');
const read=(p,encoding='utf8')=>readFile(resolve(root,p),encoding);
const asset=async (type,path)=>`data:${type};base64,${await read(path,'base64')}`;
const [logo,relief,quadcopter]=await Promise.all([
  asset('image/svg+xml','web/public/sar-mark.svg'),
  asset('image/png','web/public/replays/yushan-relief.png'),
  asset('image/png','web/public/quadcopter.png'),
]);
await mkdir(output,{recursive:true});

async function fileEdition(entry, template, filename, files){
  const [html,compiled,...data]=await Promise.all([
    read(template),
    build({entryPoints:[resolve(root,'web/'+entry+'.js')],bundle:true,format:'iife',
      charset:'utf8',target:'es2022',outdir:output,write:false,minify:true,legalComments:'inline',
      loader:{'.png':'dataurl','.woff2':'dataurl'},
      plugins:[{
        name:'offline-assets',
        setup(b){
          // Only the local map can be selected without an Internet connection.
          b.onResolve({filter:/^\.\/flight-(flatmap|basemap)\.js$/},args=>({namespace:'static',path:args.path}));
          b.onResolve({filter:/^@fontsource-variable\//},args=>({namespace:'static',path:args.path}));
          b.onLoad({filter:/.*/,namespace:'static'},args=>args.path.startsWith('@')
            ? {contents:'',loader:'css'} : {contents:'export const FlightBasemap = null, FlightFlatmap = null;',loader:'js'});
        }
      }]}),
    ...files.map(name=>read('web/public/replays/'+name)),
  ]);
  const inline=Object.fromEntries(files.map((k,i)=>[k,JSON.parse(data[i])]));
  if(entry==='showcase')Object.assign(inline,{relief,quadcopter});
  const css=compiled.outputFiles.find(f=>f.path.endsWith('.css')).text;
  const code=compiled.outputFiles.find(f=>f.path.endsWith('.js')).text;
  const payload=JSON.stringify(inline).replaceAll('<','\\u003c');
  const policy=`<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; font-src data:; img-src data: blob:; connect-src 'none'; base-uri 'none'; object-src 'none'">`;
  const offline=html.replace('<head>','<head>'+policy)
    .replaceAll('./sar-mark.svg',logo)
    .replace('href="./"','href="./START.html"')
    .replace('<a href="./operations.html">歷史指揮台與回放</a>','<a href="./screen.html">12/17 實測回放</a>')
    .replace(`<link rel="stylesheet" href="./assets/${entry}.css">`,()=>`<style>${css}</style>`)
    .replace(`<script type="module" src="./assets/${entry}.js"></script>`,()=>
      `<script id="course-replays" type="application/json">${payload}</script><script>${code.replace(/<\/script/gi,'<\\/script')}</script>`);
  if(offline.includes('./assets/') || !offline.includes('id="course-replays"') ||
      /"(?:control_token|identity_domain|session_id|raw_usb)"\s*:|BLE_[0-9a-f]{8,}/i.test(payload)){
    throw new Error('Offline edition must contain only embedded, de-identified media.');
  }
  await writeFile(join(output,filename),offline);
  console.log(filename,Buffer.byteLength(offline),'bytes');
}
await Promise.all([
  fileEdition('showcase','web/index.html','START.html',
    ['mountain-yushan.json','moving-chiayi.json','team-chiayi.json']),
  fileEdition('screen','web/public/screen.html','screen.html',['classroom-recorded.json']),
]);
