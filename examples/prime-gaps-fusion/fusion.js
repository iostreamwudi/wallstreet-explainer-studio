// Keep the Studio voice, captions and tape measure across three original Remotion shots.
const studioReady = window.ready;
window.ready = (async () => {
  await studioReady;
  const drawOpening = window.seek;
  const boards = await Promise.all(['gaps','table','difference'].map(name =>
    XL.load('assets/xiaolin/' + name + '/manifest.json')));
  const marks = [timing.primes, timing.b07start, timing.difficult];
  const modes = ['primes','source','compare'];
  const editorial = '#253b38';

  function sourceHeading() {
    // The paper header stays fixed while the browser window pans to the original row.
    const wash = g.createLinearGradient(0,0,0,284);
    wash.addColorStop(0,'#f4ead3');wash.addColorStop(.72,'#f4ead3');
    wash.addColorStop(1,'rgba(244,234,211,0)');
    g.fillStyle=wash;g.fillRect(0,0,W,284);
    txt('1,000 以内有多少素数？',100,189,76,'Shu',editorial);
    g.font='26px Mi';
    const sourceName='The Prime Pages  /  表 2';
    const labelW=g.measureText(sourceName).width+38;
    rounded(96,863,labelW,49,8,'#f5eddc','#ad9f80',1.5);
    txt(sourceName,115,896,26,'Mi',editorial);
  }

  function brandNote() {
    // Use the native mark's position, with a backing that reads on paper and on the CRT.
    rounded(23,15,239,47,9,'#2b3935');
    txt('AI 生成 · 非本人',41,46,22,'Mi','#fff9e8');
  }

  window.seek = async (t, dry = false) => {
    if(t<marks[0])return drawOpening(t,dry);
    const idx=t<marks[1]?0:t<marks[2]?1:2;
    if(dry)return {time:t,shot:idx+1};
    document.getElementById('studio-accents').innerHTML='';
    const elapsed=t-marks[idx];
    const incoming=await boards[idx].image(elapsed);
    g.save();
    try {
      g.beginPath();
      g.drawImage(incoming,0,0,W,H);
      if(idx===1)sourceHeading();
      if(idx===1 && elapsed<.27) {
        // Wipe the illustration only, keeping the new heading and captions readable.
        const previous=await boards[0].image(marks[1]-marks[0]);
        const edge=Math.round(W*at(elapsed,0,.27));
        g.save();g.beginPath();g.rect(edge,292,W-edge,560);g.clip();
        g.drawImage(previous,0,0,W,H);g.restore();
        if(edge>1&&edge<W-1)line(edge,292,edge,852,'#d5b765',4);
      }
      brandNote();
      g.save();
      // Same speaker through the three styles; leave space above the plot to read its values.
      g.translate(1725,172);g.scale(.77,.77);g.translate(-1691,-223);
      reel(t,modes[idx]);
      g.restore();
      caption(t);
    } finally {g.restore()}
    return {time:t,shot:idx+1};
  };
  await window.seek(0);
})();
