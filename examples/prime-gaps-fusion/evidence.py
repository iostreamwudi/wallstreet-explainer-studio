"""Build a native webshot using the genuine PrimePages capture and its measured word boxes."""
import json
from pathlib import Path
import sys
from PIL import Image

src, project = (Path(p) for p in sys.argv[1:3])
crop = (1000, 340, 3230, 1200)
meta = json.loads((src/'source.json').read_text())
subdir = project/'public'/'shots'
subdir.mkdir(parents=True,exist_ok=True)
Image.open(src/'source.png').crop(crop).save(subdir/'prime-page.png')
def box(key):
    r = meta['textRects'][key]
    return [[r['x']-crop[0],r['y']-crop[1],r['w'],r['h']]]
web=dict(k='webshot',t=-1,x=960,y=576,w=1530,h=480,bar=52,src='shots/prime-page.png',
         iw=crop[2]-crop[0],ih=crop[3]-crop[1],url='t5k.org/howmany.html',nodof=True,anim='none',
         marks=[
           dict(t=.95,r=box('1000'),kind='under',c='#167b75',d=.35),
           dict(t=1.74,r=box('168'),kind='hl',c='rgba(78,222,160,.65)',d=.4,spot=True),
           dict(t=2.73,r=box('145'),kind='hl',c='rgba(255,181,72,.76)',d=.44,spot=True)
         ])
def cell_label(key, label, color, onset):
    x, y, w, h = box(key)[0]
    scale = web['w'] / web['iw']
    left = web['x'] - web['w'] / 2
    top = web['y'] - (web['h'] + web['bar']) / 2 + web['bar']
    return dict(k='tag',txt=label,c=color,t=onset,
                x=left + (x+w/2)*scale,y=top + (y+h)*scale + 38,
                size=17,anim='up',ad=.30,nodof=True)

# Labels live in the same camera space as their source cells.
scene=dict(t0=0,bg={'type':'paper'},sway=0,fg=False,fx=[],
           cam=[dict(t=0,x=960,y=540,s=1),dict(t=.45,x=1370,y=550,s=1.93,d=1.1)],
           els=[web,cell_label('168','实际个数','mint',1.78),
                    cell_label('145','估计个数','gold',2.77)])
frames=96
d=dict(total=frames/24,blocks=[dict(t0=0,t1=frames/24,scene='table',aroll='hide')],scenes={'table':scene},
       vsegs=[],subs=[],trans=[],brand={'logo':'','label':'AI 生成 · 非本人'},theme='press')
(project/'src/data/shots.json').write_text(json.dumps(d,ensure_ascii=False))
