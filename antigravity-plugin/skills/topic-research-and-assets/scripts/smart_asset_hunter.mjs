#!/usr/bin/env node
import {parseArgs} from 'node:util';
import {mkdir, writeFile} from 'node:fs/promises';
import path from 'node:path';
import {spawnSync} from 'node:child_process';

const help = `node scripts/smart_asset_hunter.mjs --dom URL --text 'exact phrase' --out evidence.png
node scripts/smart_asset_hunter.mjs --yt-clip URL --start 00:01:12 --end 00:01:17 --out clip.mp4`;
const {values: args} = parseArgs({options: Object.fromEntries(
  ['dom','text','out','yt-clip','start','end','help'].map(key => [key,{type:key === 'help' ? 'boolean' : 'string'}])
)});
if (args.help) { console.log(help); process.exit(0); }
if (!args.out || Boolean(args.dom) === Boolean(args['yt-clip'])) throw new Error(help);
const url = new URL(args.dom || args['yt-clip']);
if (!['http:', 'https:'].includes(url.protocol)) throw new Error('Expected an HTTP(S) source URL');
const output = path.resolve(args.out);
await mkdir(path.dirname(output),{recursive:true});
if (args.dom) {
  if (!args.text?.trim() || !output.toLowerCase().endsWith('.png')) throw new Error(help);
  const {chromium} = await import('playwright');
  const browser = await chromium.launch({executablePath: process.env.CHROME_BIN || undefined});
  try {
    const page = await browser.newPage({viewport:{width:1440,height:1000},deviceScaleFactor:1});
    const response = await page.goto(url.href,{waitUntil:'load',timeout:45000});
    if (response && !response.ok()) throw new Error('Source returned HTTP '+response.status());
    await page.evaluate(() => document.fonts.ready);
    const range = await page.evaluateHandle(phrase => {
      const nodes = [];
      const walker = document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
      let node;
      while ((node = walker.nextNode())) {
        const style = getComputedStyle(node.parentElement);
        if (!['SCRIPT','STYLE','NOSCRIPT'].includes(node.parentElement.tagName) &&
            node.parentElement.getClientRects().length && style.visibility !== 'hidden') nodes.push(node);
      }
      let start = 0;
      const offsets = nodes.map(node => { const value = start; start += node.length; return value; });
      const text = nodes.map(node=>node.textContent).join('');
      const index = text.indexOf(phrase);
      if (index < 0) throw new Error('Exact phrase unavailable on the rendered page');
      const last = index + phrase.length - 1;
      const a = offsets.findLastIndex(value => value <= index);
      const b = offsets.findLastIndex(value => value <= last);
      const target = document.createRange();
      target.setStart(nodes[a],index-offsets[a]);
      target.setEnd(nodes[b],last-offsets[b]+1);
      nodes[a].parentElement.scrollIntoView({block:'center',behavior:'instant'});
      return target;
    },args.text);
    const box = await range.evaluate(target => {
      const {x,y,width,height} = target.getBoundingClientRect();
      if (width <= 0 || height <= 0 || x < 0 || y < 0 || x+width>innerWidth || y+height>innerHeight)
        throw new Error('Text is outside the viewport. Select a shorter excerpt.');
      const hit = document.elementFromPoint(x + width/2, y + height/2);
      const container = target.commonAncestorContainer.nodeType === 1 ? target.commonAncestorContainer : target.commonAncestorContainer.parentElement;
      if (!hit || !(container.contains(hit) || hit.contains(container))) throw new Error('Source text is covered on the page');
      return {x,y,width,height};
    });
    await page.screenshot({path:output,animations:'disabled'});
    const metadata = {source:page.url(),title:await page.title(),text:args.text,retrieved:new Date().toISOString(),
      viewport:{width:1440,height:1000},pixels:box,normalized:{x:box.x/1440,y:box.y/1000,width:box.width/1440,height:box.height/1000}};
    await writeFile(output.replace(/\.png$/i,'.box.json'), JSON.stringify(metadata,null,2)+'\n');
  } finally { await browser.close(); }
} else {
  const seconds = value => {
    if (!/^(?:\d+:){0,2}\d+(?:\.\d+)?$/.test(value || '')) throw new Error(help);
    return value.split(':').reduce((total,part) => total*60+Number(part),0);
  };
  const start = seconds(args.start), end = seconds(args.end);
  if (end<=start || !output.toLowerCase().endsWith('.mp4')) throw new Error(help);
  const r = spawnSync(process.env.YT_DLP_BIN || 'yt-dlp',['--no-playlist','--force-keyframes-at-cuts','--download-sections',
    '*'+start+'-'+end,'-f','bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]','--merge-output-format','mp4','-o',output,'--',url.href],{stdio:'inherit'});
  if (r.error) throw r.error;
  if (r.status !== 0) throw new Error('Segment download failed');
  await writeFile(output.replace(/\.mp4$/i,'.source.json'),JSON.stringify({source:url.href,start,end,retrieved:new Date().toISOString()},null,2)+'\n');
}
