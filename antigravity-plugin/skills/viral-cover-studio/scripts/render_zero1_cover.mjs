#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';

const usage = 'node scripts/render_zero1_cover.mjs --config cover.json';
const args = process.argv.slice(2);
if (args.includes('--help')) { console.log(usage); process.exit(0); }
const index = args.indexOf('--config');
if (index < 0 || !args[index+1]) throw new Error(usage);
const configPath = path.resolve(args[index+1]);
const inputRoot = path.dirname(configPath);
const cfg = JSON.parse(fs.readFileSync(configPath, 'utf8'));
const mediaTypes = {'.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.webp':'image/webp'};
function imageData(filename) {
  const type = mediaTypes[path.extname(filename).toLowerCase()];
  if (!type) throw new Error('Expected a PNG, JPEG or WebP image: '+filename);
  const bytes = fs.readFileSync(path.resolve(inputRoot, filename));
  return 'data:'+type+';base64,'+bytes.toString('base64');
}
function badge(brand) {
  return brand ? '<span style="font:700 28px sans-serif;color:white">'+brand+'</span>' : '<span></span>';
}
const fontDir = process.env.STUDIO_COVER_FONTS;
const FONTS = [
  ['ShuHei','AlimamaShuHeiTi-Bold.ttf'], ['MiSansH','MiSans-Heavy.otf'],
  ['MiSansB','MiSans-Bold.ttf'],['MiSansM','MiSans-Medium.ttf'],
  ['Montserrat','Montserrat-VF.ttf'],['Mono','SourceCodePro-Semibold.ttf']
].map(([family,name]) => {
  if (!fontDir || !fs.existsSync(path.join(fontDir,name))) return '';
  const data = fs.readFileSync(path.join(fontDir,name)).toString('base64');
  return `@font-face{font-family:'${family}';src:url(data:font/${path.extname(name).slice(1)};base64,${data})}`;
}).join('\n');
if (cfg.image) cfg.image=imageData(cfg.image);
if (cfg.triptychImages) cfg.triptychImages=cfg.triptychImages.map(item => typeof item==='string' ? imageData(item) : {...item,image:imageData(item.image)});
if (!cfg.image && cfg.triptychImages?.length !== 3) throw new Error('Supply image or three triptychImages');
const escape = value => String(value).replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
for (const key of ['tag','brand','kicker','line1','line1Prefix','line1Accent','line2','line2Prefix','line2Accent','subtitle']) if(cfg[key]) cfg[key]=escape(cfg[key]);
if (cfg.stats) cfg.stats=cfg.stats.map(s=>({k:escape(s.k),v:escape(s.v),tone:escape(s.tone||'')}));
if (cfg.indexItems) cfg.indexItems=cfg.indexItems.map(escape);
function buildHtml(cfg, w, h) {
  const isTall = h > 1600;
  const padTop = isTall ? 155 : 62;
  const padBot = isTall ? 260 : 66;
  const accent = cfg.accentColor || "#E3371E";
  const hlColor = cfg.highlightColor || "#F2C94C";
  const imgPos = cfg.imagePosition || (isTall ? "50% 24%" : "50% 20%");
  const mode = cfg.mode || "portrait_bottom";

  if (mode === "cinema_top_index") {
    const rows = (cfg.indexItems || []).map((it, i) => `
      <div class="idx-row"><span class="idx-num">${String(i + 1).padStart(2, "0")}</span><span class="idx-txt">${it}</span></div>
    `).join("");
    return `<!doctype html><html><head><meta charset="utf-8"><style>
    ${FONTS}
    * { box-sizing:border-box; margin:0; padding:0; }
    html, body { width:${w}px; height:${h}px; overflow:hidden; background:#07090E; color:#F5F3EE; }
    .wrap { position:relative; width:${w}px; height:${h}px; overflow:hidden; }
    .bg {
      position:absolute; inset:0;
      background-image:url('${cfg.image}');
      background-size:cover; background-position:${imgPos};
      filter: contrast(1.08) saturate(1.02) brightness(0.92);
    }
    .veil {
      position:absolute; inset:0;
      background: linear-gradient(180deg,
        rgba(6,8,13,0.92) 0%, rgba(6,8,13,0.68) 32%,
        rgba(6,8,13,0.12) 55%, rgba(6,8,13,0.75) 80%, rgba(6,8,13,0.97) 100%);
    }
    .top-bar { position:absolute; top:${padTop}px; left:68px; right:68px; display:flex; justify-content:space-between; align-items:center; }
    .tag-mono { font-family:'Mono',monospace; font-size:20px; letter-spacing:3px; color:rgba(245,243,238,0.75); border-left:3px solid ${accent}; padding-left:14px; }
    .hero-copy { position:absolute; top:${padTop + (isTall ? 140 : 108)}px; left:68px; right:86px; }
    .kicker { font-family:'MiSansB',sans-serif; font-size:32px; letter-spacing:4px; color:#8DB8FF; margin-bottom:18px; }
    .headline { font-family:'ShuHei',sans-serif; font-size:${isTall ? 116 : 110}px; line-height:1.06; letter-spacing:-2px; color:#FFF; }
    .headline .accent { color:${hlColor}; }
    .sub { margin-top:22px; font-family:'MiSansM',sans-serif; font-size:36px; color:rgba(245,243,238,0.86); }
    .index-list { position:absolute; left:68px; right:96px; bottom:${padBot}px; border-top:1px solid rgba(255,255,255,0.22); padding-top:26px; display:flex; flex-direction:column; gap:16px; }
    .idx-row { display:flex; align-items:baseline; gap:20px; }
    .idx-num { font-family:'Mono',monospace; font-size:24px; color:${hlColor}; width:44px; flex-shrink:0; }
    .idx-txt { font-family:'MiSansB',sans-serif; font-size:32px; color:#F5F3EE; letter-spacing:0.5px; }
    </style></head><body>
    <div class="wrap">
      <div class="bg"></div>
      <div class="veil"></div>
      <div class="top-bar">${badge(cfg.brand)}<div class="tag-mono">${cfg.tag || ""}</div></div>
      <div class="hero-copy">
        <div class="kicker">${cfg.kicker || ""}</div>
        <div class="headline">${cfg.line1Prefix || ""}<span class="accent">${cfg.line1Accent || ""}</span><br/>${cfg.line2 || ""}</div>
        <div class="sub">${cfg.subtitle || ""}</div>
      </div>
      <div class="index-list">${rows}</div>
    </div></body></html>`;
  }

  // Default: portrait_bottom — RICH CINEMA COLOR (NEVER grayscale!)
  const statsHtml = (cfg.stats || []).map((s) => `
    <div class="stat-item"><span class="k">${s.k}</span><span class="v ${s.tone || ""}">${s.v}</span></div>
  `).join("");

  const vChartSvg = cfg.showVChart ? `
    <svg style="position:absolute;left:0;right:0;bottom:${padBot + 175}px;width:${w}px;height:220px;opacity:0.52;" viewBox="0 0 1080 220" preserveAspectRatio="none">
      <polyline fill="none" stroke="#FF4D3D" stroke-width="3.2" points="0,72 180,84 320,132 480,192 610,198"/>
      <polyline fill="none" stroke="#5EE07E" stroke-width="4.8" points="610,198 760,110 920,34 1080,16"/>
      <circle cx="610" cy="198" r="7" fill="#FF4D3D"/>
      <circle cx="920" cy="34" r="8" fill="#5EE07E"/>
    </svg>` : "";

  // Support both single real-photo portrait (`image`) AND 3-strip documentary triptych (`triptychImages`: [img1, img2, img3])!
  const bgLayer = Array.isArray(cfg.triptychImages) && cfg.triptychImages.length === 3
    ? `<div style="position:absolute;inset:0;display:grid;grid-template-columns:1fr 1fr 1fr;gap:4px;background:#080A0F;">
        ${cfg.triptychImages.map((item, idx) => {
          const src = typeof item === "string" ? item : item.image;
          const pos = (typeof item === "object" && item.position) ? item.position : (idx === 0 ? "42% 24%" : idx === 1 ? "50% 18%" : "44% 40%");
          return `<div style="background-image:url('${src}');background-size:cover;background-position:${pos};filter:saturate(0.88) contrast(1.14) brightness(0.85);"></div>`;
        }).join("")}
      </div>`
    : `<div class="photo"></div>`;

  return `<!doctype html><html><head><meta charset="utf-8"><style>
  ${FONTS}
  * { box-sizing:border-box; margin:0; padding:0; }
  html, body { width:${w}px; height:${h}px; overflow:hidden; background:#090B0F; color:#F5F3EE; }
  .wrap { position:relative; width:${w}px; height:${h}px; overflow:hidden; background:#090B0F; }
  /* CINEMA COLOR PORTRAIT: preserves natural warm living skin tone + crisp dark contrast (NEVER B&W!) */
  .photo {
    position:absolute; inset:0;
    background-image:url('${cfg.image || ""}');
    background-size:cover; background-position:${imgPos};
    filter: saturate(0.92) contrast(1.12) brightness(0.88);
    transform: scale(1.03);
  }
  /* Rich cinema teal-charcoal shadow veil around edges while keeping face & eyes vividly lit */
  .veil {
    position:absolute; inset:0;
    background:
      linear-gradient(180deg,
        rgba(8,10,15,0.76) 0%,
        rgba(8,10,15,0.12) 22%,
        rgba(8,10,15,0.06) 46%,
        rgba(8,10,15,0.82) 71%,
        rgba(8,10,15,0.98) 92%),
      radial-gradient(circle at 50% 34%, rgba(0,0,0,0) 28%, rgba(7,10,16,0.72) 100%);
  }
  .top-bar { position:absolute; top:${padTop}px; left:68px; right:68px; display:flex; justify-content:space-between; align-items:center; }
  .tag-mono { font-family:'Mono',monospace; font-size:20px; letter-spacing:3px; color:rgba(245,243,238,0.78); border-left:3px solid ${accent}; padding-left:14px; }
  .bottom { position:absolute; left:68px; right:86px; bottom:${padBot}px; }
  .kicker { display:flex; align-items:center; gap:14px; margin-bottom:22px; }
  .kicker-line { width:42px; height:4px; background:${accent}; }
  .kicker-txt { font-family:'MiSansB',sans-serif; font-size:30px; letter-spacing:3px; color:#EDE8DF; }
  .headline { font-family:'ShuHei',sans-serif; font-size:${isTall ? 118 : 112}px; line-height:1.06; letter-spacing:-2px; color:#FFFFFF; }
  .headline .accent { color:${hlColor}; }
  .subq { margin-top:26px; font-family:'MiSansB',sans-serif; font-size:40px; letter-spacing:1px; color:rgba(245,243,238,0.90); }
  .stats { margin-top:40px; padding-top:24px; border-top:1px solid rgba(255,255,255,0.22); display:flex; justify-content:space-between; align-items:baseline; font-family:'Mono',monospace; }
  .stat-item .k { font-family:'MiSansM',sans-serif; font-size:20px; color:rgba(255,255,255,0.58); display:block; margin-bottom:6px; }
  .stat-item .v { font-size:34px; font-weight:700; color:#F5F3EE; letter-spacing:-0.5px; }
  .stat-item .v.red { color:#FF5242; }
  .stat-item .v.green { color:#5EE07E; }
  </style></head><body>
  <div class="wrap">
    ${bgLayer}
    <div class="veil"></div>
    ${vChartSvg}
    <div class="top-bar">${badge(cfg.brand)}<div class="tag-mono">${cfg.tag || ""}</div></div>
    <div class="bottom">
      <div class="kicker"><div class="kicker-line"></div><div class="kicker-txt">${cfg.kicker || ""}</div></div>
      <div class="headline">${cfg.line1 || ""}<br/>${cfg.line2Prefix || ""}<span class="accent">${cfg.line2Accent || ""}</span></div>
      <div class="subq">${cfg.subtitle || ""}</div>
      <div class="stats">${statsHtml}</div>
    </div>
  </div></body></html>`;
}


const targets = [[cfg.out3x4,1080,1440],[cfg.out9x16,1080,1920]].filter(t=>t[0]);
if (!targets.length) throw new Error('Supply out3x4 and/or out9x16 in your spec');
const {chromium} = await import('playwright');
const browser = await chromium.launch({executablePath: process.env.CHROME_BIN || undefined});
try {
  for (const [name,width,height] of targets) {
    const file = path.resolve(inputRoot,name);
    fs.mkdirSync(path.dirname(file),{recursive:true});
    const page=await browser.newPage({viewport:{width,height},offline:true,javaScriptEnabled:false});
    await page.setContent(buildHtml(cfg,width,height),{waitUntil:'load'});
    await page.evaluate(()=>document.fonts.ready);
    await page.screenshot({path:file,type:'jpeg',quality:94});
    await page.close();
    console.log(file);
  }
} finally { await browser.close(); }
