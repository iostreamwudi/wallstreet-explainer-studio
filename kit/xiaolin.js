// Native Xiaolin plates keep the source clock even when Studio exports at another fps.
(() => {
  function stageSize() {
    return window.STAGE || {w:1920, h:1080};
  }

  function placement(box, fit) {
    const {w,h} = stageSize();
    const bounds = box ?? [0,0,w,h];
    if (!Array.isArray(bounds) || bounds.length !== 4 || !bounds.every(Number.isFinite) ||
        bounds[2] <= 0 || bounds[3] <= 0) throw Error('xiaolin.box expects [left, top, positive width, positive height] in stage pixels');
    if (fit !== 'contain' && fit !== 'cover') throw Error('xiaolin.fit must be contain or cover');
    return bounds;
  }

  async function load(name) {
    const url = new URL(name, document.baseURI);
    if (url.origin !== location.origin) throw Error('Keep native plates in the local film directory');
    const response = await fetch(url);
    if (!response.ok) throw Error('Could not open native Xiaolin manifest: '+url.pathname);
    const m = await response.json();
    if (m.version !== 1 || !Number.isFinite(m.fps) || m.fps <= 0 ||
        ![m.width,m.height,m.frames].every(n => Number.isSafeInteger(n) && n > 0)) {
      throw Error('Invalid native Xiaolin sequence: '+url.pathname);
    }
    // One frame is held until the following source frame starts. The last frame can be held for reading.
    const index = time => {
      if (!Number.isFinite(time)) throw Error('Native clip time must be finite');
      return Math.min(m.frames-1, Math.max(0, Math.floor(time*m.fps+1e-7)));
    };
    const frameURL = n => new URL(String(n).padStart(6,'0')+'.png', url).href;
    const recent = new Map();
    function image(time) {
      const n = index(time);
      if (recent.has(n)) return recent.get(n);
      const img = new Image();
      img.src = frameURL(n);
      const result = img.decode().then(() => img).catch(() => {
        if (recent.get(n) === result) recent.delete(n);
        throw Error('Invalid or missing native frame: '+img.src);
      });
      recent.set(n, result);
      if (recent.size>3) recent.delete(recent.keys().next().value);
      return result;
    }
    function html(time, {box,fit='contain'}={}) {
      const [x,y,w,h] = placement(box, fit);
      // URL.href retains literal ampersands in paths; markup escapes both quotes and ampersands.
      const src = frameURL(index(time)).replace(/&/g,'&amp;').replace(/"/g,'&quot;');
      return '<img alt="" src="'+src+'" style="position:absolute;left:'+x+'px;top:'+y+
        'px;width:'+w+'px;height:'+h+'px;object-fit:'+fit+';pointer-events:none">';
    }
    await Promise.all([image(0),image((m.frames-1)/m.fps)]);
    return Object.freeze({width:m.width,height:m.height,fps:m.fps,frames:m.frames,duration:m.frames/m.fps,index,image,html});
  }

  window.XL = {load};
  if (window.KIT) KIT.scene('xiaolin', {
    vert:stageSize().h>stageSize().w,
    says:'将原生小林分镜的逐帧图像插入讲解',
    need:['plate'],
    help:{plate:'本片 assets 内的原生帧目录/manifest.json', box:'可选 [x,y,w,h]，舞台像素',
          fit:'contain（默认）或 cover',from:'可选，原生片段的起始秒数'},
    async prep(p,c) {
      placement(p.box,p.fit??'contain');
      p._xl = await load(p.plate);
      const start = p.from??0;
      if (!Number.isFinite(start) || start<0 || start>=p._xl.duration) throw Error(c.tag+'：from 超出小林片段范围');
    },
    make(p,c) {
      return t=>p._xl.html(t-c.t0+(p.from??0),p);
    },
  });
})();
