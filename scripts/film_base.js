// film_base.js —— 每条片都一样的底座（不是镜头）：读时间线、按字取时刻、实拍取帧、镜头登记、按时刻找镜头、字幕、预加载。
// 载入顺序：stage25d.js → film_base.js → moves.js → film.js。画面一律在 film.js 里按这条片自己现写。
// 用法（film.js）：
//   window.ready=(async()=>{
//     const F=await FB.init({counts:['assets/clips/counts.json'],cuts:['jensen'],preload:['stage_navy.jpg'],fonts:['60px Shu','60px Num']});
//     const {cue,B,fr,clipSrc,shot}=F;
//     shot(0,B('b02'),t=>`...这一镜的画面...`);
//     ...
//     return F.go({frame:h=>`<div style="position:absolute;inset:0">${h}</div>`});   // frame 可选：给整帧统一包一层（调色、颗粒）
//   })();
// 时刻一律写成 cue(句id,'词')，不写死秒数；同一个 t 永远画出同一帧。
(()=>{
const C=x=>Math.max(0,Math.min(1,x));
const lat=s=>s.replace(/([A-Za-z0-9][A-Za-z0-9 .,$%-]*[A-Za-z0-9]|[A-Za-z0-9])/g,'<span class="lat">$1</span>');

// Compile time cues once. A returned frame is a pure function of absolute film time.
// x and y locate the centre in stage fractions. dur is in seconds, size in stage pixels.
function overlays(events, {at, t0, t1, tag = 'overlays'}) {
 if (!Array.isArray(events)) throw Error(`${tag}：overlays 要写成数组`);
 if (!Number.isFinite(t0) || !Number.isFinite(t1) || t0 >= t1) throw Error(`${tag}：镜头范围必须是有限、递增的秒数`);
 const kinds = ['tag', 'reaction', 'pulse', 'custom'];
 const escape = s => s.replace(/[&<>"']/g, ch => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[ch]));
 const compiled = events.map((event, i) => {
  const fail = msg => { throw Error(`${tag}.overlays[${i}]：${msg}`); };
  if (!event || typeof event !== 'object' || Array.isArray(event)) fail('每项要写成一个对象');
  const {kind, x, y, dur, color = '#e7b85e', variant, text, render} = event;
  if (!kinds.includes(kind)) fail('kind 可选 ' + kinds.join(' / '));
  const fields = ['kind', 'at', 'dur', 'x', 'y', 'color', 'size'];
  if (kind === 'tag') fields.push('text');
  if (kind === 'custom' || kind === 'reaction') fields.push('variant');
  if (kind === 'custom') fields.push('render');
  for (const key of Object.keys(event)) if (!fields.includes(key)) fail('无法识别参数 ' + key);
  const size = event.size ?? (kind === 'tag' ? 36 : 84);
  if (![x,y].every(n => Number.isFinite(n) && n >= 0 && n <= 1)) fail('x、y 使用 0 到 1 的舞台比例');
  if (!Number.isFinite(dur) || dur <= 0 || !Number.isFinite(size) || size <= 0) fail('dur（秒）、size（舞台像素）必须大于 0');
  if (typeof color !== 'string' || /["';&<>]/.test(color) || !CSS.supports('color', color)) fail('color 需要有效的 CSS 颜色');
  if (kind === 'tag' && (typeof text !== 'string' || !text.trim())) fail('tag 需要 text 短标签');
  if (kind === 'custom' && typeof render !== 'function') fail('custom 需要 render({p,local,t,duration})');
  if (kind === 'reaction' && variant != null && !['curious','surprise','happy'].includes(variant)) fail('reaction.variant 可选 curious / surprise / happy');
  if (event.at == null) fail('缺少 at 口播触发时刻');
  let start;
  try { start = typeof event.at === 'number' ? event.at : at(event.at); }
  catch (error) { fail(error.message); }
  if (!Number.isFinite(start) || start < t0 || start >= t1) fail(`at 必须落在本镜 [${t0}, ${t1}) 秒内，当前为 ${start}`);
  const end = Math.min(start + dur, t1);
  const duration = end - start;
  const anchor = `position:absolute;left:${x*100}%;top:${y*100}%;z-index:82;pointer-events:none;transform:translate(-50%,-50%);color:${color}`;
  return t => {
   if (t < start || t >= end) return '';
   const local = t - start, p = local / duration;
   const enter = 1 - (1 - C(local / Math.min(.16, duration*.25))) ** 3;
   const fade = C((duration - local) / Math.min(.14, duration*.22));
   let inside;
   if (kind === 'tag') {
    inside = `<span style="display:block;padding:.22em .56em .28em;background:#142825;color:#fffaf1;border-left:.15em solid ${color};border-radius:.22em;font:600 ${size}px/1.22 Mi,sans-serif;white-space:nowrap;transform:translateY(${(1-enter)*size*.35}px);opacity:${enter*fade}">${escape(text)}</span>`;
   } else if (kind === 'pulse') {
    const r = 11 + 26 * (1-(1-p)**2);
    inside = `<svg width="${size}" height="${size}" viewBox="0 0 80 80" style="display:block" fill="none" stroke="currentColor"><circle cx="40" cy="40" r="${r}" stroke-width="${4-2*p}" opacity="${(1-p)*enter}"/></svg>`;
   } else if (kind === 'reaction') {
    const happy = variant === 'happy', surprise = variant === 'surprise';
    const pupils = happy ? '<path d="M21 35q4-8 8 0M49 35q4-8 8 0" fill="none" stroke="#162928" stroke-width="3.5" stroke-linecap="round"/>' :
     `<g fill="#162928"><circle cx="${25+2*enter}" cy="32" r="${surprise?4:3}"/><circle cx="${52+2*enter}" cy="32" r="${surprise?4:3}"/></g>`;
    const mouth = surprise ? '<ellipse cx="40" cy="47" rx="4" ry="6" fill="#162928"/>' :
      `<path d="${happy?'M32 45q8 10 16 0':'M36 47q5 1 10-3'}" fill="none" stroke="#162928" stroke-width="3" stroke-linecap="round"/>`;
    inside = `<svg width="${size}" height="${size}" viewBox="0 0 80 80" style="display:block;opacity:${enter*fade};transform:scale(${.8+.2*enter}) rotate(${(1-enter)*-10}deg)"><path d="M12 10h54q6 0 6 6v38q0 6-6 6H36L23 70l2-10H14q-7 0-7-7V17q0-7 5-7Z" fill="currentColor" stroke="#162928" stroke-width="2.5"/>${pupils}${mouth}</svg>`;
   } else {
    inside = render({t, local, p, duration, variant, size, color});
    if (typeof inside !== 'string') fail('render 必须同步返回 HTML 或 SVG 字符串');
   }
   return `<div data-motion-overlay="${kind}" style="${anchor}">${inside}</div>`;
  };
 });
 return t => compiled.map(draw => draw(t)).join('');
}

async function init(o={}){
 const A=o.assets??'assets/';
 const T=await fetch(o.timeline??'timeline.json').then(r=>r.json());
 const stage=document.querySelector(o.stage??'#stage');
 const SW=window.STAGE?.w??1920,SH=window.STAGE?.h??1080;   // 舞台尺寸：竖屏片在 index.html 里写 window.STAGE={w:1080,h:1920}
 const fit=()=>stage.style.transform=`scale(${Math.min(innerWidth/SW,innerHeight/SH)})`;addEventListener('resize',fit);fit();

 // 时间线：B(句) 开口、BE(句) 说完、cue(句,'词') 那个字的时刻；INS 原声插段
 const BT=Object.fromEntries(T.beats.map(b=>[b.id,b]));
 const need=id=>{if(!BT[id])throw Error(`timeline.json 里没有句子 ${id}`);return BT[id];};
 const B=id=>need(id).start,BE=id=>need(id).end;
 const cue=(id,s)=>{const b=need(id),i=b.text.indexOf(s);if(i<0)throw Error(`${id} 里找不到「${s}」`);return b.chars[i][1];};
 const INS=Object.fromEntries((T.inserts||[]).map(i=>[i.id,i]));

 // 实拍帧序列（footage.py extract 写的 counts.json）；没登记的片段直接报错，不出黑屏
 const CL={};
 for(const p of o.counts??[])Object.assign(CL,await fetch(p).then(r=>{if(!r.ok)throw Error('读不到 '+p);return r.json();}));
 const fr=(n,f)=>{if(!CL[n])throw Error(`实拍 ${n} 没有登记帧数（counts.json）`);return `${A}clips/${n}/${String(Math.max(1,Math.min(CL[n],Math.round(f)))).padStart(4,'0')}.jpg`;};
 const clipSrc=(n,t,t0,rate=1)=>fr(n,Math.floor(Math.max(0,t-t0)*30*rate)+1);

 // 抠像（matte.py + matte_clean.py 写的 box.json），之后用 S25.cutP
 if(o.cuts?.length)await S25.loadCuts(o.cuts,A+'cut/');
 await Promise.all((o.preload??[]).map(n=>new Promise(r=>{const im=new Image();im.onload=im.onerror=r;im.src=A+n;})));
 await Promise.all((o.fonts??[]).map(f=>document.fonts.load(f)));

 // 字幕：一句超过 maxLen 个字就按逗号拆成短语，卡着字的时刻替换；原声插段用它自己的中文字幕
 const maxLen=o.subMax??20;
 const SUBS=T.beats.map(b=>({start:b.start,end:b.end+.15,text:b.text,id:b.id}));
 for(const i of T.inserts||[])for(const p of i.parts)SUBS.push({start:p.start,end:p.end,text:p.sub,id:null});
 SUBS.sort((a,b)=>a.start-b.start);for(let i=0;i<SUBS.length-1;i++)SUBS[i].end=Math.min(SUBS[i].end,SUBS[i+1].start);
 function subText(s,t){
  if(s.text.length<=maxLen||!s.id)return s.text.replace(/[。]$/,'');
  const parts=s.text.split(/(?<=[，？：])/).filter(Boolean),chunks=[];let cur='';
  for(const p of parts){if((cur+p).length>maxLen&&cur){chunks.push(cur);cur=p}else cur+=p}if(cur)chunks.push(cur);
  const bb=BT[s.id];let idx=0,acc=0;for(let i=0;i<chunks.length;i++){if(t>=bb.chars[acc][1]-.05)idx=i;acc+=chunks[i].length}
  return chunks[idx].replace(/[，。：]$/,'');}
 const subAt=t=>{const s=SUBS.find(x=>t>=x.start&&t<x.end);return s?{text:s.text,html:`<div class="sub">${lat(subText(s,t))}</div>`}:null;};

 // 镜头登记：shot(起, 止, t=>这一帧的 HTML)
 const shots=[];const shot=(t0,t1,f,overlay)=>{shots.push({t0,t1,f,overlay});return f;};

 function go(g={}){
  // 镜头之间不能有空档或重叠（空档那一段会落到最后一镜上，画面跳）
  const ss=[...shots].sort((a,b)=>a.t0-b.t0),eps=1e-3;
  if(!ss.length)console.error('film.js 一个镜头都没有登记');
  else{if(ss[0].t0>eps)console.error(`0–${ss[0].t0.toFixed(2)} 秒没有镜头`);
   for(let i=0;i<ss.length-1;i++){const a=ss[i],b=ss[i+1];
    if(b.t0>a.t1+eps)console.error(`镜头之间有空档：${a.t1.toFixed(2)}–${b.t0.toFixed(2)}`);
    if(b.t0<a.t1-eps)console.error(`镜头重叠：${b.t0.toFixed(2)} 开始的镜头和上一镜（到 ${a.t1.toFixed(2)}）叠在一起`);}
   if(ss.at(-1).t1<T.duration-eps)console.error(`最后一镜在 ${ss.at(-1).t1.toFixed(2)} 结束，片长 ${T.duration}`);}
  const frame=g.frame??(h=>h),defs=g.defs??S25.DEFS;
  window.timeline=T;window.duration=T.duration;
  // dry=true：只算一遍这一帧（render.mjs --moves 用），不写进页面、不等图片
  window.seek=async(t,dry=false)=>{
   t=Math.max(0,Math.min(T.duration-1/300,t));
   const i=shots.findIndex(x=>t>=x.t0&&t<x.t1),k=i<0?shots.length-1:i,s=shots[k];
   FB.cur={shot:k,t};
   let h=s.f(t);if(s.overlay)h+=s.overlay(t);const sub=subAt(t);if(sub)h+=sub.html;
   if(dry)return {time:t,shot:k};
   stage.innerHTML=defs+frame(h);
   await Promise.all([...document.images].map(im=>im.decode().catch(()=>{})));await document.fonts.ready;
   return {time:t,shot:k,sub:sub?.text??''};
  };
  return window.seek(0);
 }

 const F={T,A,stage,C,B,BE,cue,INS,CL,fr,clipSrc,shot,shots,go,subAt};
 Object.assign(FB,{T,A,fr,clipSrc,CL,shots});
 return F;
}
window.FB={init,overlays,cur:{shot:0,t:0}};
})();
