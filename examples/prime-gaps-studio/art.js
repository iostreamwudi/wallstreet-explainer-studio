const stage = document.getElementById('stage'), g = stage.getContext('2d');
const W=1920,H=1080;
const ink='#152c29', forest='#0e302e', paper='#f3efe4', mint='#a8eed1', green='#087c63', coral='#d6523b', gray='#526761';
const clamp=v=>Math.max(0,Math.min(v,1));
const smooth=v=>{v=clamp(v);return v*v*(3-2*v)};
const at=(t,start,duration)=>smooth((t-start)/duration);
const mix=(a,b,u)=>a+(b-a)*u;
const pulse=(t,c,d=.35)=>clamp((t-c)/d);
let timing,sourceMeta,source;
function layer(alpha,cb){if(alpha<=0)return;g.save();g.globalAlpha*=alpha;cb();g.restore()}
function rect(x,y,w,h,fill){g.fillStyle=fill;g.fillRect(x,y,w,h)}
function txt(str,x,y,size,font,color,align='left',weight='400'){
 g.font=weight+' '+size+'px '+font;g.fillStyle=color;g.textAlign=align;g.textBaseline='alphabetic';g.fillText(str,x,y);
}
function line(x,y,xx,yy,color,width=2){
 g.beginPath();g.moveTo(x,y);g.lineTo(xx,yy);g.strokeStyle=color;g.lineWidth=width;g.lineCap='round';g.stroke();
}
function dot(x,y,r,fill,stroke,w=2){
 if(r<=0)return;g.beginPath();g.arc(x,y,r,0,Math.PI*2);if(fill){g.fillStyle=fill;g.fill()}if(stroke){g.strokeStyle=stroke;g.lineWidth=w;g.stroke()}
}
const paperBase=document.createElement('canvas');paperBase.width=W;paperBase.height=H;
const pg=paperBase.getContext('2d');pg.fillStyle=paper;pg.fillRect(0,0,W,H);
pg.fillStyle='rgba(45,72,54,.12)';
for(let j=0;j<H;j+=24)for(let i=0;i<W;i+=24)pg.fillRect(i+.5,j+.5,1.5,1.5);
function chrome(dark){
 const front=dark?'#b1ccc1':gray; line(102,104,1818,104,dark?'#48625b':'#a3aea1',1.6);
 txt('黎曼猜想  /  素数分布',104,79,28,'Mi',front);
 txt('AI 生成 · 非本人',1816,77,22,'Mi',front,'right');
}
function drawArc(a,b,t,start,h,label){
 const u=at(t,start,.44);if(!u)return;
 const y=609;g.beginPath();
 const ax=mix(a,b,.5);
 for(let i=0;i<=80;i++){
   const s=i*u/80, x=(1-s)*(1-s)*a+2*(1-s)*s*ax+s*s*b, yy=y-4*(1-s)*s*h;
   if(i===0)g.moveTo(x,yy);else g.lineTo(x,yy);
 }
 g.strokeStyle=green;g.lineWidth=5.5;g.stroke();
 layer(at(t,start+.20,.23),()=>txt(label,ax,y-h-13,41,'Mont',green,'center','700'));
}

// Two hinged, constant-length arms put the spoken prime on the same scale as the last one.
function divider(t,stamps,X,bottom){
 let a=2,b=2,prev=2;
 for(const [n,time] of stamps.slice(0,4)){
   const v=at(t,time-.16,.36);
   a=mix(a,prev,v);b=mix(b,n,v);prev=n;
 }
 const l=X(a),r=X(b),mid=(l+r)*.5;
 const hingeY=bottom-Math.sqrt(Math.max(0,239**2-((r-l)*.5)**2));
 const visibility=1-at(t,timing.individually-.25,.46);
 layer(visibility,()=>{
   // Each tip lands on its number. The hinge follows from the length of the two arms.
   for(const end of [l,r]){
     const nearX=mix(mid,end,.88),nearY=mix(hingeY,bottom,.88);
     line(mid+3,hingeY+5,nearX+3,nearY+5,'#d3d4c5',14);
     line(mid,hingeY,nearX,nearY,'#37574f',12);
     line(nearX,nearY,end,bottom,'#7c8271',4);
   }
   line(mid,hingeY-30,mid,hingeY,'#344d46',10);
   dot(mid,hingeY,18,paper,'#37574f',4);dot(mid,hingeY,6,coral);
 });
}

function primes(t){
 const c=timing;g.drawImage(paperBase,0,0);chrome(false);
 txt('素数之间，隔多远？',104,274,107,'Shu',ink);
 const gridStart=180,step=111,baseline=625;
 const X=n=>gridStart+(n-1)*step;
 line(X(1)-35,baseline,X(15)+35,baseline,'#8a9a8c',2.5);
 for(let n=1;n<=15;n++){
   const x=X(n);line(x,baseline-11,x,baseline+11,'#7e8f83',2);
   const active=({2:c.two,3:c.three,5:c.five,7:c.seven,11:c.gap+.30,13:c.big+.08})[n];
   layer(active===undefined?1:1-at(t,active-.025,.16),()=>txt(String(n),x,baseline+69,38,'Mont','#688074','center','500'));
 }
 const stamps=[[2,c.two],[3,c.three],[5,c.five],[7,c.seven],[11,c.gap+.30],[13,c.big+.08]];
 divider(t,stamps,X,baseline-19);
 for(const [n,trigger] of stamps){
   const p=at(t,trigger-.025,.16);if(!p)continue;
   const x=X(n);const r=pulse(t,trigger,.40);
   layer(1-r,()=>dot(x,baseline,16+27*r,null,green,3));
   dot(x,baseline,p*14,green);
   layer(p,()=>txt(String(n),x,baseline+95+(1-p)*19,70,'Mont',ink,'center','740'));
 }
 drawArc(X(2),X(3),t,c.individually,.55*93,'+1');
 drawArc(X(3),X(5),t,c.individually+.22,.83*93,'+2');
 drawArc(X(5),X(7),t,c.gap-.10,.83*93,'+2');
 drawArc(X(7),X(11),t,c.gap+.25,151,'+4');
 drawArc(X(11),X(13),t,c.big+.15,.83*93,'+2');
 primeCounter(t);primeCallouts(t,X);reel(t,'primes');
}
const panel={x:106,y:319,w:1708,h:525};
function camera(t){
 const c=timing,r=sourceMeta.row;const u=at(t,c.zoom+.34,1.12);
 const far=panel.w/sourceMeta.width;
 const near=1.76;
 const scale=mix(far,near,u);
 const destX=panel.x+panel.w*.50, destY=panel.y+panel.h*.5;
 const fx=mix(sourceMeta.width*.5,r.x+r.w*.5,u),fy=mix(sourceMeta.height*.32,r.y-24,u);
 return {scale,left:destX-fx*scale,top:destY-fy*scale};
}
function mark(t,key,start){
 const r=sourceMeta.textRects[key],p=at(t,start,.29);
 if(p===0)return;
 g.save(); g.globalCompositeOperation='multiply';rect(r.x-6,r.y+2,(r.w+12)*p,r.h+1,key==='168'?'#b5f0bc':'#ffdbac');g.restore();
}
function photo(t){
 const c=timing,cam=camera(t);
 g.drawImage(paperBase,0,0);chrome(false);
 txt('1,000 以内，有多少素数？',103,258,88,'Shu',ink);
 g.save();g.beginPath();g.rect(panel.x,panel.y,panel.w,panel.h);g.clip();
 rect(panel.x,panel.y,panel.w,panel.h,'#fcfcfa');g.translate(cam.left,cam.top);g.scale(cam.scale,cam.scale);
 g.drawImage(source,0,0);
 const focus=at(t,c.total-.17,.48);
 layer(focus*.88,()=>{
  const tb=sourceMeta.table, cap=sourceMeta.caption, row=sourceMeta.row;
  g.beginPath();g.rect(0,0,source.width,source.height);g.rect(tb.x-6,cap.y-7,tb.w+12,row.y+row.h-cap.y+16);
  g.fillStyle='#f6f5ef';g.fill('evenodd');
 });
 mark(t,'168',c.total+.22);mark(t,'145',c.pattern+.52);g.restore();
 sourceNotes(t,cam);reel(t,'source');
 g.strokeStyle='#9aaa9d';g.lineWidth=2;g.strokeRect(panel.x,panel.y,panel.w,panel.h);
 txt('原网页  ·  The Prime Pages  /  How Many Primes?  ·  表 2',108,898,28,'Mi',gray);
 txt('t5k.org/howmany.html',1810,897,24,'Mont',gray,'right','500');
}
function last(t){
 const c=timing;
 const u=at(t,c.difficult-.20,.36);
 const v=at(t,c.difficult+.09,.51), bar=at(t,c.estimate-.04,.42), delta=at(t,c.offset,.39);
 layer(u,()=>{rect(0,0,W,H,forest);chrome(true)});
 if(!u)return;
 const Y=572,L=440,R=1480;
 layer(v,()=>{
  txt('估计会差多少？',108,260,103,'Shu',paper);
  txt('以 1,000 以内的素数为例',113,340,39,'Mi','#b3cec2');
  line(L-40,Y,R+40,Y,'#52736a',3);
  for(let n=0;n<=23;n++){const x=mix(L,R,n/23);line(x,Y-6,x,Y+6,'#52736a',2)}
 });
 const frozen=camera(c.difficult-.20);
 differenceTicks(t);
 const nodes=[['168',R,'实际个数',mint],['145',L,'估计值  ·  x / ln x','#ffbb91']];
 for(const [value,x,label,color] of nodes){
   const b=sourceMeta.textRects[value],sx=frozen.left+(b.x+b.w*.5)*frozen.scale,sy=frozen.top+(b.y+b.h*.78)*frozen.scale;
   const z=at(t,c.difficult-.18,.82),rise=Math.sin(Math.PI*z)*(value==='145'?155:-75);
   const size=mix(58,117,z);
   layer(Math.min(1,u*3),()=>txt(value,mix(sx,x,z),mix(sy,Y-47,z)-rise,size,'Mont',color,'center','760'));
   layer(v,()=>{dot(x,Y,13,color);txt(label,x,Y+85,37,'Mi',color,'center')});
 }
 layer(bar,()=>{
  line(L,Y+157,L+(R-L)*bar,Y+157,'#c8dfd2',3);
  line(L,Y+145,L,Y+169,'#c8dfd2',3);
  if(bar>.98)line(R,Y+145,R,Y+169,'#c8dfd2',3);
 });
 layer(delta,()=>{
   rect(810,699,300,61,forest);
   txt('相差约 23 个',(L+R)/2,Y+176,44,'Shu',paper,'center');
 });
 layer(u,()=>reel(t,'compare'));
}
function caption(t){
 const c=timing;
 const arr=[[.16,'从二、三、五、七开始'],[c.primes,'素数一个个看'],[c.gap,'间隔忽大忽小'],
 [c.b07start,'把范围拉远'],[c.b07start+1.25,'素数的总数倒有规律'],[c.difficult-.38,'真正难算的'],[c.estimate-.22,'是估计值会偏多少']];
 const a=arr.filter(([s])=>s<=t).at(-1);if(!a || t>c.speechEnd+.55)return;
 g.font='38px Mi';const w=g.measureText(a[1]).width+64,x=(W-w)/2;
 g.fillStyle=t<c.difficult?'#192d29':'#23463e';g.beginPath();g.roundRect(x,957,w,74,14);g.fill();
 const emphasis=[[c.two,'二'],[c.three,'三'],[c.five,'五'],[c.seven,'七'],[c.primes,'素数'],[c.individually,'一个个'],
    [c.gap,'间隔'],[c.big,'忽大'],[c.small,'忽小'],[c.zoom,'拉远'],[c.total,'总数'],[c.pattern,'规律'],
    [c.difficult,'难算'],[c.estimate,'估计值'],[c.offset,'偏多少']];
 const active=emphasis.filter(([start,word])=>start<=t&&start>=a[0]-.05&&a[1].includes(word)).at(-1);
 const left=x+32;
 if(!active){txt(a[1],left,1007,38,'Mi','#fffdf4');return}
 const [start,word]=active,pos=a[1].indexOf(word),prefix=a[1].slice(0,pos),suffix=a[1].slice(pos+word.length);
 txt(prefix,left,1007,38,'Mi','#fffdf4');
 const fx=left+g.measureText(prefix).width;
 txt(word,fx,1007-2*swing(t,start,.22),38,'Mi',lemon);
 const tailX=fx+g.measureText(word).width;
 txt(suffix,tailX,1007,38,'Mi','#fffdf4');
}
window.ready=(async()=>{
 [timing,sourceMeta]=await Promise.all(['cues.json','source.json'].map(x=>fetch(x).then(r=>r.json())));
 source=new Image();source.src='source.png';await source.decode();
 await Promise.all(['100px Shu','40px Mi','750 100px Mont','500 35px Mont'].map(f=>document.fonts.load(f)));
 window.seek=async(t)=>{
   g.save();
   try {
     g.beginPath();
   const u=at(t,timing.b07start-.19,.55);
   if(u<1)primes(t);
   if(u>0){g.save();g.beginPath();g.rect(0,0,W*u,H);g.clip();photo(t);g.restore()}
   if(t>=timing.difficult-.20)last(t);
   caption(t);
   } finally { g.restore(); }
 };
 await window.seek(0);
})();
