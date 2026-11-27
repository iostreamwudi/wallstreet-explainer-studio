# Native small-multiple paper chart. Speech-relative cue times match the 14.4s prime film.
# Board and values are on screen because the handoff follows a number-line closeup.
shot=G('SHOT')
sc=Scene('prime_gaps',0,{'type':'dark','v':1},sway=0)
sc.cam(0,x=960,y=540,s=1)
# Compare differences between consecutive primes. Third through fifth values wait for the audio.
pairs=[
    {'l':'2 → 3','v':1,'dt':.10},
    {'l':'3 → 5','v':2,'dt':.34},
    {'l':'5 → 7','v':2,'dt':.62},
    {'l':'7 → 11','v':4,'dt':1.53,'c':'#b26d26'},
    {'l':'11 → 13','v':2,'dt':2.13},
]
sc.add('paper',-.4,x=900,y=492,w=1470,h=765,kind='col',
       title='相邻素数之间，差几格？',ts=67,
       unit='间隔（格）',bw=144,vs=47,ls=34,bt=.40,gd=.39,cols=pairs,
       hi=[[0,-1],[1.55,3],[2.33,4],[2.65,-1]],anim='up',ad=.46,nodof=True)
show(sc,0,shot.t1)
KF.append(('paper bars',2.12)); KF.append(('smaller interval',2.88))
