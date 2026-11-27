// A handwritten canvas and a template shot can share the same spoken-cue overlay renderer.
const artReady = window.ready;
window.ready = (async () => {
  await artReady;
  const marks = await (await fetch('cues.json')).json();
  const drawScene = window.seek;
  const target = document.getElementById('studio-accents');
  const canvas = document.getElementById('stage');
  function fitAccents() {
    const bounds = canvas.getBoundingClientRect();
    target.style.top = bounds.top + 'px';
    target.style.left = bounds.left + 'px';
    target.style.transform = 'scale(' + (bounds.width / canvas.width) + ',' + (bounds.height / canvas.height) + ')';
  }
  fitAccents();
  window.addEventListener('resize', fitAccents);
  const cues = {'七':marks.seven, '偏多少':marks.offset};
  const drawAccents = FB.overlays([
    {kind:'pulse', at:'七', dur:.52, x:846/1920, y:625/1080, color:'#b66b25', size:138},
    {kind:'custom', at:'偏多少', dur:1.35, x:.5, y:769/1080, color:'#b6ecbf',
      render:({local,duration,color})=>{
        const reveal = Math.min(1, Math.max(0, (local-.28)/.44));
        const fade = Math.max(0, Math.min(1,(duration-local)/.16));
        return '<svg width="249" height="15" viewBox="0 0 249 15" style="display:block;opacity:'+fade+'" aria-hidden="true"><path d="M5 7 Q70 12 160 7 T244 6" fill="none" stroke="'+color+'" stroke-width="4" stroke-linecap="round" pathLength="1" stroke-dasharray="1" stroke-dashoffset="'+(1-reveal)+'"/></svg>';
      }},
  ], {at:name=>cues[name], t0:0, t1:marks.end});
  window.seek = async (t, ...args) => {
    const info = await drawScene(t, ...args);
    target.innerHTML = drawAccents(t);
    return info;
  };
  await window.seek(0);
})();
