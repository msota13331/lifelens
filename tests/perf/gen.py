import json,random,datetime as dt
random.seed(1)
T=dt.date(2026,12,14);start=T-dt.timedelta(days=3*365)
ep=dt.date(1970,1,1)
dn=lambda d:(d-ep).days
items=[];uid=0
def nid():
    global uid;uid+=1;return 'p'+str(uid)
items.append({'id':'settings','kind':'settings','budget':110000,'goalKg':70,'cats':None})
items[-1].pop('cats')
rt=[('sleep','睡眠',23*60+30,7*60,list(range(7))),('life','朝食・身支度',7*60,7*60+45,list(range(7))),('work','仕事',9*60,18*60,[1,2,3,4,5]),('life','夕食・入浴',19*60+30,20*60+30,list(range(7)))]
for c,t,s,e,days in rt:items.append({'id':nid(),'kind':'routine','title':t,'cat':c,'s':s,'e':e,'days':days,'from':start.isoformat()})
kg=80.0;d=start
acts=[('hobby','ゲーム'),('hobby','読書'),('study','資格勉強'),('social','友達とランチ'),('move','ジム'),('other','買い物')]
mcs=['food','food','food','daily','hobby','social','trans','other']
while d<=T:
    base=dn(d)*1440;wd=(d.weekday()+1)%7
    # entries: sleep prev night etc
    items.append({'id':nid(),'kind':'entry','a':base-30,'b':base+7*60+random.randint(-20,20),'cat':'sleep','title':'睡眠'})
    items.append({'id':nid(),'kind':'entry','a':base+7*60+30,'b':base+8*60+10,'cat':'life','title':'朝食・身支度'})
    if wd in (1,2,3,4,5):items.append({'id':nid(),'kind':'entry','a':base+9*60,'b':base+18*60+random.randint(-30,60),'cat':'work','title':'仕事'})
    for k in range(random.randint(1,3)):
        c,t=random.choice(acts);a=base+19*60+k*70+random.randint(0,20)
        items.append({'id':nid(),'kind':'entry','a':a,'b':a+random.randint(30,60),'cat':c,'title':t})
    for k in range(random.randint(1,4)):
        items.append({'id':nid(),'kind':'tx','type':'out','amt':random.choice([380,560,880,1200,2400,3400,5800]),'mc':random.choice(mcs),'memo':'','date':d.isoformat()})
    if d.day==25:items.append({'id':nid(),'kind':'tx','type':'in','amt':320000,'mc':'salary','memo':'給与','date':d.isoformat()})
    if d.day==27:items.append({'id':nid(),'kind':'tx','type':'out','amt':78000,'mc':'home','fixed':True,'memo':'家賃','date':d.isoformat()})
    kg+=-0.008+random.uniform(-0.3,0.3)*0.5
    items.append({'id':'w:'+d.isoformat(),'kind':'w','date':d.isoformat(),'kg':round(kg,1)})
    if wd in (2,5):items.append({'id':nid(),'kind':'wo','date':d.isoformat(),'ex':[{'n':'ベンチプレス','sets':[{'kg':50,'r':10}]*3},{'n':'スクワット','sets':[{'kg':70,'r':8}]*3}]})
    if random.random()<0.4:items.append({'id':nid(),'kind':'plan','title':random.choice(['歯医者','映画','打ち合わせ','買い物']),'cat':'other','date':d.isoformat(),'s':14*60,'e':15*60})
    if random.random()<0.2:items.append({'id':nid(),'kind':'task','title':'やること','due':d.isoformat(),'done':True})
    d+=dt.timedelta(days=1)
items.append({'id':'bal:'+start.isoformat(),'kind':'bal','date':start.isoformat(),'amt':1000000})
json.dump(items,open('tests/perf/data.json','w'),ensure_ascii=False)
print(len(items), round(len(json.dumps(items,ensure_ascii=False))/1e6,2),'MB')
