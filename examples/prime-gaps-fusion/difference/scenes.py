# Native calculator. Both displayed inputs are the two neighboring cells in the source table.
shot=G('SHOT')
sc=Scene('prime_count_error',0,{'type':'dark','v':1},sway=0)
sc.cam(0,x=960,y=540,s=1)
sc.add('ui',-.4,x=870,y=522,w=1460,h=615,lw=490,
       title='素数计数器',sub='1,000 以内',rtitle='估计误差',
       fields=[dict(l='实际个数  π(x)',v='168',u='个',t=-.15),
               dict(l='估计值  x / ln x',v='≈145',u='个',t=.80)],
       res=[{'l':'实际 − 估计','f':'168 − 145','from':23,'v':23,
             'pre':'约 ','u':'个','t':1.76,'total':True}],
       anim='up',ad=.52,nodof=True)
show(sc,0,shot.t1)
KF.append(('inputs',1.55)); KF.append(('final result',3.00))
