"""sim2027 modelini parcalar halinde cok buyuk yol sayisiyla kosar.
Kullanim: python3 milyar.py <toplam_yol> <parca> <islem> <cikti.json>
Yollar saklanmaz; her degisken-ay icin ince histogram ve sayaclar toplanir."""
import json, sys, time
from multiprocessing import Pool
import numpy as np
import sim2027 as s

# Surekli degiskenler icin sabit izgara: (alt, ust, kutu). Fiyatlar log izgarada.
LIN = dict(infl_m=(-10,40,20000), infl_y=(0,120,24000), tcmb=(0,100,800), fed=(-4,12,128))
LOG = dict(usdtry=(30,1000), brent=(5,1000), gold=(200,60000), gram=(300,200000),
           spx=(300,60000), bist=(300,500000), btc=(100,2e7))
NB = 20000
KEYS = list(LIN)+list(LOG)
def grid(k):
    if k in LIN: a,b,n = LIN[k]; return a,b,n
    a,b = LOG[k]; return np.log(a),np.log(b),NB

def chunk(a):
    i,n = a
    o,e = s.simulate(n,[2027,i])
    H = {}
    for k in KEYS:
        a_,b_,nb = grid(k); v = o[k] if k in LIN else np.log(o[k])
        # Ayrik oranlar (0,125 katlari) kutu ortasina gelsin diye yarim kutu kaydirma
        off = .5 if k in ("tcmb","fed") else 0
        ix = np.clip(((v-a_)*(nb/(b_-a_))+off).astype(np.int32),0,nb-1)
        H[k] = np.stack([np.bincount(ix[:,m],minlength=nb) for m in range(12)])
    c = {"ev_"+k: np.maximum.accumulate(v,axis=1).sum(0) for k,v in e.items()}
    u,y,b = o["usdtry"],o["infl_y"][:,-1],o["bist"]
    q,fx,rc,cf,hz = (e[k].any(1) for k in ("quake","fxshock","recession","ceasefire","hormuz"))
    el = e["election"].any(1)
    c |= {
      "dolar Ara>70":(u[:,-1]>70).sum(), "dolar Ara>80":(u[:,-1]>80).sum(), "dolar Ara>100":(u[:,-1]>100).sum(),
      "enf Ara<20":(y<20).sum(),"enf Ara<25":(y<25).sum(),"enf Ara>30":(y>30).sum(),"enf Ara>40":(y>40).sum(),"enf Ara>50":(y>50).sum(),
      "bist Ara>17200":(b[:,-1]>17200).sum(),"bist yari kayip":(b[:,-1]<s.P["bist"]/2).sum(),
      "brent ay sonu>120":(o["brent"].max(1)>120).sum(),"brent ay sonu>150":(o["brent"].max(1)>150).sum(),"brent ay sonu>200":(o["brent"].max(1)>200).sum(),
      "btc Ara>100k":(o["btc"][:,-1]>1e5).sum(),"btc Ara>200k":(o["btc"][:,-1]>2e5).sum(),"btc Ara<10k":(o["btc"][:,-1]<1e4).sum(),
      "spx Ara>8423":(o["spx"][:,-1]>8423).sum(),"spx %40+ dusus":(o["spx"][:,-1]<s.P["spx"]*.6).sum(),
      "felaket: deprem+kur soku+resesyon":(q&fx&rc).sum(),"kur soku+resesyon":(fx&rc).sum(),
      "sakin: ateskes+Hurmuz, resesyon/kur soku/deprem yok":(cf&hz&~rc&~fx&~q).sum(),
      "hepsi: 6 olay birden":(q&fx&rc&cf&hz&el).sum()}
    return n,H,{k:np.asarray(v,dtype=np.int64) for k,v in c.items()}

def quant(h,k,ps):
    a,b,nb = grid(k); out=[]
    for m in range(12):
        c=np.cumsum(h[m]); t=np.asarray(ps)*c[-1]; j=np.searchsorted(c,t)
        if k in ("tcmb","fed"): x = a+j*(b-a)/nb
        else:
            prev=c[j]-h[m][j]; x = a+(j+(t-prev)/h[m][j])*(b-a)/nb
        out.append(np.exp(x) if k in LOG else x)
    return np.array(out).T

if __name__=="__main__":
    N,C,W = map(int,sys.argv[1:4]); path=sys.argv[4]; K=-(-N//C); t0=time.time()
    n,H,c = 0,{k:0 for k in KEYS},{}
    with Pool(W) as p:
        for d,(dn,dh,dc) in enumerate(p.imap_unordered(chunk,((i,min(C,N-i*C)) for i in range(K))),1):
            n+=dn
            for k in KEYS: H[k]=H[k]+dh[k]
            for k,v in dc.items(): c[k]=c.get(k,0)+v
            if d%max(1,K//40)==0: print(f"{n:,} yol, {time.time()-t0:.0f} sn",flush=True)
    ps=[.001,.01,.1,.5,.9,.99,.999]
    json.dump({"n":n,"saniye":round(time.time()-t0,1),"yuzdelikler":ps,
      "q":{k:quant(H[k],k,ps).round(4).tolist() for k in KEYS},
      "tasma":{k:int(H[k][:,0].sum()+H[k][:,-1].sum()) for k in KEYS},
      "sayac":{k:v.tolist() for k,v in c.items()}},open(path,"w"),indent=1,ensure_ascii=False)
    print("bitti",n,f"{time.time()-t0:.0f} sn")
