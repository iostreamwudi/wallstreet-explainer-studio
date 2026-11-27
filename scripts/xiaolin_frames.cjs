// Render a prepared upstream Main composition directly to lossless PNGs.
const fs = require('node:fs');
const path = require('node:path');
const {createRequire} = require('node:module');

async function main() {
  const [dir, out, from, to, concurrency, outDir] = process.argv.slice(2);
  process.chdir(dir);
  const projectRequire = createRequire(path.join(dir, 'package.json'));
  const {bundle} = projectRequire('@remotion/bundler');
  const {selectComposition, openBrowser, renderFrames} = projectRequire('@remotion/renderer');
  const serveUrl = await bundle({
    entryPoint: path.join(dir,'src/index.ts'), publicDir: path.join(dir,'public'),
    outDir,
  });
  const chromiumOptions = {gl: process.env.REMOTION_GL || (process.platform === 'darwin' ? 'angle' : 'swangle')};
  const browser = await openBrowser('chrome', {chromiumOptions});
  try {
    const composition = await selectComposition({serveUrl, id:'Main', puppeteerInstance:browser, inputProps:{}});
    const first = Number(from), last = to === 'end' ? composition.durationInFrames-1 : Number(to);
    if (first < 0 || first > last || last >= composition.durationInFrames) {
      throw Error(`Frame range ${first}–${last} outside Main (0–${composition.durationInFrames-1})`);
    }
    await renderFrames({
      composition, serveUrl, puppeteerInstance:browser, chromiumOptions,
      frameRange:[first,last], imageFormat:'png', outputDir:null, inputProps:{}, muted:true,
      concurrency:Number(concurrency), timeoutInMilliseconds:180000, onStart:()=>{},onFrameUpdate:()=>{},
      onFrameBuffer:(buffer, frame)=>{
        fs.writeFileSync(path.join(out, String(frame-first).padStart(6,'0')+'.png'),buffer,{flag:'wx'});
      },
    });
    fs.writeFileSync(path.join(out,'manifest.json'),JSON.stringify({
      version:1, fps:composition.fps, frames:last-first+1, width:composition.width,
      height:composition.height, firstSourceFrame:first,
    },null,2)+'\n');
  } finally { await browser.close({silent:true}); }
}

main().catch(error=>{console.error(error);process.exit(1);});
