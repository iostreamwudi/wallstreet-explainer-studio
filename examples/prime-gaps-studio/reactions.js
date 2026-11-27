// Frame-sampled drawing layers for the number-line, source document and comparison scenes.
const lemon='#ffcd52', apricot='#ffc19b', seafoam='#b6f0cc';
function rounded(x,y,w,h,r,fill,stroke,thickness=2){
 g.beginPath();g.roundRect(x,y,w,h,r);
 if(fill){g.fillStyle=fill;g.fill()}if(stroke){g.strokeStyle=stroke;g.lineWidth=thickness;g.stroke()}
}
function trace(points,shade,width=3){
 g.beginPath();points.forEach(([x,y],i)=>i?g.lineTo(x,y):g.moveTo(x,y));
 g.strokeStyle=shade;g.lineWidth=width;g.lineJoin='round';g.lineCap='round';g.stroke();
}
function penPath(start,control,end,shade,width){
 g.beginPath();g.moveTo(...start);g.quadraticCurveTo(...control,...end);
 g.lineCap='round';g.lineWidth=width;g.strokeStyle=shade;g.stroke();
}
const swing=(t,start,span=.42)=>Math.sin(Math.PI*clamp((t-start)/span));
function panelBubble(x,y,word,back,progress,amplitude,dark){
 const f=40;g.font=f+'px Shu';const w=g.measureText(word).width+51,h=66;
 g.save();g.translate(x,y-8*amplitude);g.rotate(-.045);g.scale(.93+.07*progress,.93+.07*progress);
 rounded(-w,-h/2+6,w,h,18,dark?'#071d19':'#c6c6b3');
 rounded(-w,-h/2,w,h,18,back,ink,3);
 g.beginPath();g.moveTo(-18,28);g.lineTo(-8,47);g.lineTo(-40,29);g.fillStyle=back;g.fill();trace([[-39,29],[-8,47],[-18,29]],ink,3);
 txt(word,-w/2,13,f,'Shu',ink,'center');g.restore();
}
// A retractable tape measure with a face. Its emerging tape is also its pointing hand.
function reel(t,scene){
 const c=timing;let states;
 if(scene==='primes')states=[
 [0,'起点？','ask'],[c.two,'从 2 开始','look'],[c.three,'走 1 格','look'],[c.five,'走 2 格','look'],
 [c.seven,'又是 2 格','smile'],[c.individually,'量量看','focus'],[c.gap+.27,'跨了 4 格！','wow'],[c.small,'又变小了','smile']];
 else if(scene==='source')states=[
 [c.b07start-.19,'查张数表','ask'],[c.zoom+.45,'看这一行','focus'],[c.total+.22,'数出来的','look'],[c.pattern+.54,'算出来的','look']];
 else states=[[c.difficult-.2,'差几格？','ask'],[c.estimate,'从 145 量起','focus'],[c.offset+.27,'约 23 个！','smile']];
 const [since,message,mood]=states.filter(s=>s[0]<=t).at(-1)??states[0];
 const enter=at(t,since,.16), beat=swing(t,since,.38);
 const wink=t>3.3&&t<3.45||t>9.22&&t<9.36||t>13.87&&t<13.99;
 const dark=scene==='compare', x=1691,y=223-Math.sin(t*3.1)*1.8;
 layer(1,()=>{panelBubble(x-121,y-19,message,mood==='wow'?apricot:mood==='smile'?seafoam:'#fff6cf',enter,beat,dark)});
 g.save();g.translate(x,y-beat*7);g.scale(1.28,1.28);g.rotate((mood==='wow'?.058:-.045)+.035*beat);
 // Feet, winding button, rolled shell, side plate and the graduated measuring tape.
 for(const dx of [-32,34]){
   rounded(dx-6,42,14,21,4,'#263e36');
   rounded(dx-18,54+beat*3,33,12,5,dark?'#b9d5bd':'#37594c');
 }
 rounded(7,-73,33,33,7,'#ec8d3f',ink,4);line(14,-66,34,-66,'#8f5b28',3);
 const extension=scene==='primes'?18+18*beat:32+14*beat;
 g.save();g.translate(-45,33);g.rotate(.11);
 rounded(-24-extension,-3,38+extension,19,3,'#fff4c9',ink,3);
 for(let k=0;k<=extension+18;k+=9)line(-k,-1,-k,k%18===0?6:3,ink,2);
 rounded(-26-extension,-6,8,26,3,'#91aaa0',ink,2);g.restore();
 rounded(-62,-59,142,113,[45,49,27,17],'#dd8b34',ink,4);
 rounded(-71,-64,140,113,[46,48,27,16],lemon,ink,5);
 penPath([-54,-36],[-42,-55],[-18,-55],'#fff1b2',5);
 rounded(-55,-32,96,46,19,'#fff2c2',ink,3);
 for(const dx of [-30,13]){
   if(wink || mood==='smile'){penPath([dx-7,-5],[dx,-15],[dx+7,-5],ink,4)}
   else{const r=mood==='wow'?9:7;dot(dx-3,-8+(mood==='focus'?4:0),r,ink);dot(dx-4,-10+(mood==='focus'?4:0),2,'#fff9dd')}
 }
 if(mood==='wow')dot(-3,27,7,ink);
 else penPath([-12,23],[-5,mood==='ask'?19:33],[4,24],ink,3);
 // Three parallel winding notches make the character readable as a tape case.
 for(let j=0;j<3;j++)line(44,20+j*7,55,18+j*7,'#ae752d',2);
 if(mood==='wow'){
  const k=at(t,since,.16);
  layer(k,()=>{line(57,-71,64,-86,coral,5);line(67,-62,81,-72,coral,5)});
 }
 g.restore();
}
function primeCallouts(t,X){
 const c=timing;
 // Show the intervening composite numbers exactly below their own axis positions.
 const skips=[[4,'2 × 2',c.five+.02],[6,'2 × 3',c.seven+.06],
   [8,'2 × 4',c.gap+.28],[9,'3 × 3',c.gap+.39],[10,'2 × 5',c.gap+.50],[12,'3 × 4',c.small-.18]];
 for(const [n,factors,start] of skips){
   const u=at(t,start,.29);if(!u)continue;
   const x=X(n),y=817, p=swing(t,start,.32);
   layer(u,()=>{
     line(x,712,x,mix(714,y-28,u),'#b1aea0',2);
     dot(x,711,3.5,coral);
     g.save();g.translate(x,y+10*(1-u)-3*p);
     rounded(-47,-25,94,50,8,'#f8e3d4','#cba994',1.6);
     txt(factors,0,9,29,'Mont','#704328','center','650');g.restore();
   });
 }
 const u=at(t,c.five+.15,.32);
 layer(u,()=>{line(105,812,131,812,'#bf7250',3);txt('合数',144,822,28,'Mi','#725641')});
 // When the long jump lands, draw a second colour on the same arc and a moving pencil tip.
 function trail(a,b,h,start,color){
   const q=clamp((t-start)/.45);if(q<=0||q>=1)return;
   const pt=s=>[mix(X(a),X(b),s),609-4*s*(1-s)*h];
   const pts=[];for(let i=0;i<=18;i++)pts.push(pt(mix(Math.max(0,q-.28),q,i/18)));
   trace(pts,color,7);const [cx,cy]=pt(q);dot(cx,cy,9,lemon,ink,3);
 }
 trail(2,3,.55*93,c.individually,'#af935a');trail(3,5,.83*93,c.individually+.22,'#af935a');
 trail(7,11,151,c.gap+.25,'#f3a04c');trail(11,13,.83*93,c.big+.15,'#f3a04c');
}
function targetBox(x,y,w,h,p,shade){
 const k=11+15*p;
 for(const [dx,dy,sx,sy] of [[x,y,1,1],[x+w,y,-1,1],[x,y+h,1,-1],[x+w,y+h,-1,-1]])
   trace([[dx,dy+sy*k],[dx,dy],[dx+sx*k,dy]],shade,3.5);
}
function sourceNotes(t,cam){
 const c=timing, b=sourceMeta.textRects;
 const project=r=>({x:cam.left+r.x*cam.scale,y:cam.top+r.y*cam.scale,w:r.w*cam.scale,h:r.h*cam.scale});
 const upper=project(b['1000']);
 const jump=at(t,c.zoom+.91,.42);
 layer(jump*(1-at(t,c.total+.5,.3)),()=>{
    targetBox(upper.x-12,upper.y-5,upper.w+24,upper.h+12,jump,green);
 });
 const pins=[['168','实际','#24664f','#dcf5df',c.total+.22],['145','估计','#8a4b22','#ffdfb9',c.pattern+.52]];
 for(const [key,label,front,back,start] of pins){
   const p=at(t,start,.32);if(!p)continue;const r=project(b[key]);const x=r.x+r.w*.5,y=r.y+r.h+12,base=y+60;
   layer(p,()=>{
     line(x,y,x,mix(y,base-14,p),front,3);dot(x,y,4,front);
     const by=base+10*(1-p);rounded(x-51,by-16,102,45,12,back,front);
     txt(label,x,by+15,27,'Shu',front,'center');
   });
 }
}
function differenceTicks(t){
 const c=timing;const first=c.estimate+.03, p=at(t,first,.88);
 if(!p)return;
 const left=440,right=1480,y=572,n=23;
 line(left,y,left+(right-left)*p,y,'#b5dfb9',4);
 for(let i=0;i<=n;i++){
   const x=mix(left,right,i/n),f=clamp((p-i/n+.015)/.07);
   if(!f)continue;
   const len=(i%5===0?29:15)*f;line(x,y-len,x,y, i===n?lemon:'#b5dfb9',i%5===0?3:2);
 }
 const u=swing(t,c.offset+.12,.36);
 if(u)dot(right,y,16+17*u,null,'#c7edc8',2);
}

// The index advances independently of the value: e.g. 7 is prime number 4.
function primeCounter(t){
 const c=timing,events=[[2,c.two],[3,c.three],[5,c.five],[7,c.seven]];
 const index=events.filter(([,start])=>t>=start).length;
 const open=at(t,c.two-.20,.27)*(1-at(t,c.primes-.18,.38));
 if(!open)return;
 const [value,trigger]=events[Math.max(0,index-1)], beat=swing(t,trigger,.34);
 g.save();g.globalAlpha*=open;
 const x=1272+37*(1-open),y=349;
 rounded(x+4,y+6,438,125,15,'#d4d2bc');
 rounded(x,y,438,125,15,'#e3edce','#516958',2);
 // One punched window lights for each prime already encountered.
 for(let n=0;n<4;n++){
  const f=at(t,events[n][1],.18);
  rounded(x+25+n*25,y+20,17,9,4,'#bcc8ae');
  layer(f,()=>rounded(x+25+n*25,y+20,17,9,4,green));
 }
 txt('数到第',x+26,y+88,34,'Shu',ink);
 txt('个素数',x+257,y+88,34,'Shu',ink);
 g.save();g.beginPath();g.rect(x+143,y+33,99,72);g.clip();
 rounded(x+143,y+34,99,67,8,ink);
 const u=at(t,trigger,.26);
 if(index)txt(String(index-1).padStart(2,'0'),x+192,y+85-72*u,49,'Mont',seafoam,'center','700');
 txt(String(index).padStart(2,'0'),x+192,y+85+72*(index?1-u:0),49,'Mont',lemon,'center','700');
 g.restore();
 const ix=x+392,iy=y+75;
 if(index){dot(ix,iy,10+4*beat,green);layer(1-at(t,trigger+.04,.23),()=>dot(ix,iy,15+12*beat,null,green,2))}
 g.restore();
}
