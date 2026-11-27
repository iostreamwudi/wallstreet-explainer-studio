// Photograph a visible publisher passage; return original-pixel rectangles for Xiaolin webshot.
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const {createRequire} = require('node:module');

function playwright() {
  const config = path.join(__dirname, 'local.json');
  const local = fs.existsSync(config) ? JSON.parse(fs.readFileSync(config, 'utf8')) : {};
  for (const p of [process.env.PLAYWRIGHT_FROM, local.playwright_from, __filename, path.join(process.cwd(),'package.json')].filter(Boolean)) {
    try { return createRequire(p)('playwright'); } catch {}
  }
  throw Error('Studio needs Playwright and its Chromium browser for publisher screenshots');
}

// Run in the live page. Build text ranges from the real text, including wrapping and inline elements.
function passage({quote,scroll}) {
  const meta = key => document.querySelector('meta[property="'+key+'"],meta[name="'+key+'"]')?.content || '';
  const root = document.querySelector('article h1')?.closest('article') || document.querySelector('main') || document.body;
  const norm = text => text.replace(/\s+/gu,' ').trim();
  const siteTitle = meta('og:title') || document.title;
  const visible = el => el.getBoundingClientRect().width > 0 && el.getBoundingClientRect().height > 0 && getComputedStyle(el).visibility === 'visible';
  const headings = [...document.querySelectorAll('h1,[role="heading"][aria-level="1"],.article-title,.art-title,.TRS_Editor h2')].filter(visible);
  const heading = headings.find(el=>norm(siteTitle).includes(norm(el.innerText)) && norm(el.innerText)) || headings.find(el=>root.contains(el)) || headings[0];
  const text = norm(quote || heading?.innerText || siteTitle);
  if (!text) throw Error('No visible article heading; choose an exact --quote');
  if (/^(just a moment|access denied|403 forbidden|captcha|verify you are human|安全验证|访问被拒绝)/i.test(siteTitle)) throw Error('Publisher access or verification screen');
  const escape = s => s.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');
  const expression = new RegExp(text.split(' ').map(escape).join('\\s+'),'gu');
  function locate(el) {
    const parts = [];
    const walker = document.createTreeWalker(el,NodeFilter.SHOW_TEXT);
    let combined = '', n;
    while ((n = walker.nextNode())) {
      if (!n.nodeValue || n.parentElement.closest('script,style,template,noscript,[hidden],[aria-hidden="true"]')) continue;
      parts.push({n,start:combined.length});
      combined += n.nodeValue;
    }
    expression.lastIndex=0;
    for (const match of combined.matchAll(expression)) {
      const end = match.index + match[0].length;
      const a = parts.findLast(p=>p.start<=match.index), b=parts.findLast(p=>p.start<end);
      if (!a || !b || !visible(a.n.parentElement)) continue;
      const range = document.createRange();
      range.setStart(a.n,match.index-a.start);
      range.setEnd(b.n,end-b.start);
      if (range.getBoundingClientRect().width>1) return range;
    }
  }
  const range = [...new Set([...(heading?[heading]:[]),root,document.body])].reduce((rng,el)=>rng||locate(el),null);
  if (!range) throw Error('Exact passage is absent or hidden: '+text.slice(0,120));
  if (scroll) {
    range.startContainer.parentElement.scrollIntoView({block:'center',behavior:'instant'});
    const r = range.getBoundingClientRect();
    window.scrollBy({top:r.y-Math.max(110,(innerHeight-r.height)*.32),behavior:'instant'});
    return;
  }
  const rects=[];
  for (const r of range.getClientRects()) {
    if (r.width<1 || r.height<1) continue;
    if (r.top<0 || r.left<0 || r.bottom>innerHeight+1 || r.right>innerWidth+1) throw Error('Requested passage is outside the viewport; choose a shorter excerpt');
    const covering=document.elementFromPoint(r.x+r.width*.5,r.y+r.height*.5);
    if (covering && !range.intersectsNode(covering)) throw Error('Requested passage is covered by a page overlay');
    const line=rects.find(b=>Math.abs(b.y-r.y)<3);
    if (line) {
      const right=Math.max(line.x+line.w,r.right);
      line.x=Math.min(line.x,r.x); line.w=right-line.x; line.h=Math.max(line.h,r.height);
    } else rects.push({x:r.x,y:r.y,w:r.width,h:r.height});
  }
  if (!rects.length) throw Error('Requested passage has no rendered text rectangles');
  const px=rects.map(r=>[r.x,r.y,r.w,r.h].map(v=>Math.round(v*devicePixelRatio)));
  const http = value => {try {const url=new URL(value,document.baseURI);return value && /^https?:$/.test(url.protocol) ? url.href : '';}catch{return '';}};
  const media=[];
  function lead(kind,value,caption) {
    const url=http(value);
    if (url && !media.some(item=>item.url===url)) media.push({kind,url,caption:norm(caption||'').slice(0,250),rights_status:'unverified'});
  }
  lead('image',meta('og:image'),'publisher preview');
  for (const el of root.querySelectorAll('figure img, .wp-block-image img, video, video source, iframe, a[href]')) {
    if (media.length>=24) break;
    if (el.matches('img')) lead('image',el.currentSrc||el.src,el.closest('figure')?.querySelector('figcaption')?.innerText||el.alt);
    if (el.matches('video,video source')) lead('video',el.currentSrc||el.src,el.title);
    if (el.matches('iframe') && /youtube|vimeo|video|players.brightcove/i.test(el.src)) lead('video_embed',el.src,el.title);
    if (el.matches('a') && /\.(mp4|mov|webm)(\?|$)|youtube\.com\/watch|youtu\.be\//i.test(el.href)) lead('video_link',el.href,el.innerText);
  }
  return {url:location.href,canonical_url:http(document.querySelector('link[rel="canonical"]')?.href),
          title:norm(heading?.innerText||siteTitle),publisher:meta('og:site_name')||location.hostname,
          published:meta('article:published_time')||meta('datePublished')||meta('parsely-pub-date')||meta('PubDate')||
                    document.querySelector('article time[datetime],main time[datetime]')?.dateTime||null,
          quote:text,rects_px:px,devicePixelRatio,width:innerWidth*devicePixelRatio,height:innerHeight*devicePixelRatio,
          scroll_css_px:[scrollX,scrollY],media_leads:media};
}

async function main() {
  const [url,out,quote=''] = process.argv.slice(2);
  if (!url || !out || !/^https?:\/\//i.test(url)) throw Error('Usage: node find_news_capture.cjs URL NEW_DIRECTORY [VISIBLE_EXACT_TEXT]');
  const proxy = process.env.CAPTURE_PROXY;
  const browser = await playwright().chromium.launch(proxy?{proxy:{server:proxy}}:{});
  try {
    const page = await browser.newPage({viewport:{width:1440,height:900},deviceScaleFactor:2});
    const response=await page.goto(url,{waitUntil:'domcontentloaded',timeout:35000});
    if (!response || !response.ok()) throw Error('Publisher HTTP '+response?.status());
    await page.waitForFunction(()=>document.readyState==='complete' || !!document.querySelector('h1,article,.article-title'),{},{timeout:6000}).catch(()=>{});
    await page.evaluate(()=>Promise.race([document.fonts.ready,new Promise(resolve=>setTimeout(resolve,3000))]));
    await page.evaluate(passage,{quote,scroll:true});
    await page.waitForTimeout(500);
    await page.evaluate(passage,{quote,scroll:true});
    let details,shot;
    for (let attempt=0;attempt<3;attempt++) {
      const before=await page.evaluate(passage,{quote,scroll:false});
      shot=await page.screenshot({type:'png',animations:'disabled',timeout:9000});
      details=await page.evaluate(passage,{quote,scroll:false});
      if (JSON.stringify(before.rects_px)===JSON.stringify(details.rects_px)) break;
      if (attempt===2) throw Error('Page layout kept moving during the screenshot');
    }
    Object.assign(details,{requested_url:url,captured_at:new Date().toISOString(),screenshot:'source.png',
                 sha256:crypto.createHash('sha256').update(shot).digest('hex'),
                 rights_status:'reference_only',article_media_rights:'check_each_asset_at_source'});
    fs.mkdirSync(out);
    fs.writeFileSync(path.join(out,'source.png'),shot,{flag:'wx'});
    fs.writeFileSync(path.join(out,'source.boxes.json'),JSON.stringify({[details.quote]:details.rects_px},null,2)+'\n',{flag:'wx'});
    fs.writeFileSync(path.join(out,'source.json'),JSON.stringify(details,null,2)+'\n',{flag:'wx'});
  } finally { await browser.close(); }
}
main().catch(error=>{console.error(error.message);process.exitCode=1;});
