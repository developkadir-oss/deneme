"""2027 yili icin aylik Monte Carlo. Kullanim: python3 sim2027.py [yol_sayisi] [seed]
Her yol 12 aylik ortak bir sistemdir: olaylar -> petrol/kur -> enflasyon -> faiz -> varliklar."""
import json, sys
import numpy as np

# ---------------- VARSAYIMLAR (degistirip yeniden calistir) ----------------
P = dict(
    # Baslangic, 28 Aralik 2026
    usdtry=51.66, bist=11073.5, gold=3632.0, brent=91.0, spx=7430.9, btc=49000.0,
    tcmb=36.0, fed=4.125,
    # Kur: temel aylik surunme + seyrek sok. Ortalama Aralik 2027 ~ anket (61,89)
    fx_crawl=0.0142, fx_crawl_sd=0.0025, fx_vol=0.008, fx_shock_p=0.010, fx_shock_mu=0.13,
    # Enflasyon: anket 24,1 + gecmis iki yilin sapmasinin (3,8 ve 6,6 puan) yarisi
    infl_target=0.267, infl_trend_sd=0.13, infl_noise=0.0045, infl_pass=0.30, oil_pass=0.02,
    # Olaylar: aylik olasiliklar (ozel yargi olanlar README'de isaretli)
    hormuz_open=0.065, hormuz_esc=0.05, recession=0.020,
    quake_tr30=(0.47, 0.70), m8_rate=0.9,
    # Yillik oynakliklar ve suruklenmeler (log)
    vol=dict(spx=0.16, bist=0.27, gold=0.24, btc=0.58, brent=0.32),
    drift=dict(spx=0.075, bist=0.22, gold=0.05, btc=0.02),
    drift_sd=dict(spx=0.05, bist=0.12, gold=0.08, btc=0.20),
)
M25 = np.array([5.03,2.27,2.46,3.00,1.53,1.37,2.06,2.04,3.23,2.55,0.87,0.89])/100
M26 = np.array([4.84,2.96,1.94,4.18,1.71,0.99,1.78,1.84,1.84,2.58,1.11])/100
PPK = {0,2,3,5,6,8,9,11}          # 21 Oca,18 Mar,22 Nis,10 Haz,22 Tem,16 Eyl,21 Eki,16 Ara
FOMC = {0,2,3,5,6,8,10}           # Ekim toplantisi karar toplantisi degil, Aralik yok
ASSETS = ["spx","bist","gold","btc","brent"]
CORR = np.array([[1,.35,.10,.45,.10],[.35,1,.05,.20,-.05],[.10,.05,1,.10,.10],
                 [.45,.20,.10,1,.05],[.10,-.05,.10,.05,1]])

def simulate(n, seed, p=P):
    r = np.random.default_rng(seed); f = np.float32
    L = np.linalg.cholesky(CORR)
    out = {k: np.empty((n,12), f) for k in
           ["usdtry","infl_m","infl_y","tcmb","fed","brent","gold","gram","spx","bist","btc"]}
    ev = {k: np.zeros((n,12), bool) for k in ["hormuz","ceasefire","recession","fxshock","quake","m8","election"]}
    # Yol duzeyinde parametre belirsizligi
    crawl = r.normal(p["fx_crawl"], p["fx_crawl_sd"], n)
    itrend = r.normal(1, p["infl_trend_sd"], n)
    vmult = np.exp(r.normal(0, .20, (n,5)))
    dr = {k: r.normal(p["drift"][k], p["drift_sd"][k], n) for k in p["drift"]}
    hz = p["hormuz_open"]*np.exp(r.normal(-.18,.6,n))
    hawk = r.normal(0,.6,n); easing = r.normal(0,1.5,n)
    q30 = r.uniform(*p["quake_tr30"], n); qm = 1-(1-q30)**(1/360)
    shape = (np.log1p(M25)+np.log1p(np.append(M26, .0079)))/2
    shape = shape/shape.sum()
    # Ateskes: tahmin piyasasi birikimli %10 (Mar), %17 (Haz), %33 (Ara)
    cf = np.r_[[1-.90**(1/3)]*3, [1-(.83/.90)**(1/3)]*3, [1-(.67/.83)**(1/6)]*6]
    dec26 = r.normal(.0079,.0025,n)
    loghist = np.log1p(M26)
    lfx = np.full(n, np.log(p["usdtry"])); s = {k: np.full(n, np.log(p[k])) for k in ASSETS}
    rate = np.full(n,p["tcmb"]); fed = np.full(n,p["fed"])
    hop = np.zeros(n,bool); cfd = hop.copy(); rec = hop.copy(); elec_dec = np.full(n,99)
    age = np.full(n,99); lag1 = np.zeros(n); lag2 = np.zeros(n); im = np.empty((n,12))
    ltarget = np.log1p(p["infl_target"])
    for m in range(12):
        # --- olaylar
        opn = ~hop & (r.random(n) < hz); hop |= opn
        esc = ~hop & (r.random(n) < p["hormuz_esc"])
        cfd |= r.random(n) < cf[m]
        nr = ~rec & (r.random(n) < p["recession"]); rec |= nr; age = np.where(nr,0,age+1)
        fxs = r.random(n) < p["fx_shock_p"]*(1+rec)
        ev["quake"][:,m] = r.random(n) < qm
        ev["m8"][:,m] = r.random(n) < 1-np.exp(-p["m8_rate"]/12)
        # Erken secim: her ay %1,6 karar, sandik karardan ~3 ay sonra
        dec = (elec_dec==99) & (r.random(n) < .016); elec_dec[dec] = m
        ev["election"][:,m] = elec_dec+3 == m
        # --- ortak kalin kuyruklu soklar (student-t, 5 s.d., birim varyans)
        z = r.standard_normal((n,5)) @ L.T
        z *= np.sqrt(3/r.chisquare(5,n))[:,None]
        # --- petrol: rejime bagli hedefe donen log surec
        sg = {k: p["vol"][k]*vmult[:,i]/np.sqrt(12) for i,k in enumerate(ASSETS)}
        tgt = np.where(hop, np.log(70), np.log(90-0.5*m))
        d_oil = .18*(tgt-s["brent"]) + sg["brent"]*z[:,4] \
              - opn*r.normal(.12,.05,n) + esc*r.normal(.15,.06,n) - nr*.12
        s["brent"] += d_oil
        # --- kur
        jump = np.where(fxs, r.gamma(4, p["fx_shock_mu"]/4, n), 0)
        d_fx = crawl + p["fx_vol"]*(r.standard_normal(n) - .3*z[:,1]) + jump + .045*ev["quake"][:,m]
        lfx += d_fx
        # --- enflasyon: mevsimsel taban + kur sapmasi (3 aya yayili) + petrol
        surprise = d_fx - p["fx_crawl"]
        pas = p["infl_pass"]*(.5*surprise+.3*lag1+.2*lag2); lag2, lag1 = lag1, surprise
        im[:,m] = ltarget*shape[m]*itrend + pas + p["oil_pass"]*d_oil + r.normal(0,p["infl_noise"],n)
        yoy = np.expm1(loghist[m+1:].sum() + (np.log1p(dec26) if m<11 else 0) + im[:,:m+1].sum(1))*100
        # --- TCMB: yillik enflasyon + ~5,5 puan hedefine dogru, 50 bp adimlarla
        if m in PPK:
            want = yoy + 5.5 + easing
            step = np.clip(np.round((want-rate)*.45*2)/2, -2, 1) + np.where(fxs, 3., 0)
            rate = rate + np.where(np.abs(step)<.75, 0, step)
        # --- Fed
        if m in FOMC:
            u = r.random(n); ph = 1/(1+np.exp(.70-hawk)); 
            fed = fed + np.where(rec, np.where(u<.35,-.5,np.where(u<.75,-.25,0)),
                                 np.where(u<ph,.25,np.where(u>.94,-.25,0)))
        # --- varliklar
        hit = (age<3)
        s["spx"]  += dr["spx"]/12 + sg["spx"]*z[:,0] - hit*.07 + opn*.02 - esc*.015
        s["bist"] += dr["bist"]/12 + sg["bist"]*z[:,1] - hit*.05 + opn*.03 - esc*.02 - fxs*.06 + .5*jump - ev["quake"][:,m]*.20
        s["gold"] += dr["gold"]/12 + sg["gold"]*z[:,2] + hit*.015
        s["btc"]  += dr["btc"]/12 + sg["btc"]*z[:,3] - hit*.10
        out["usdtry"][:,m]=np.exp(lfx); out["infl_m"][:,m]=np.expm1(im[:,m])*100; out["infl_y"][:,m]=yoy
        out["tcmb"][:,m]=rate; out["fed"][:,m]=fed
        for k in ASSETS: out[k][:,m]=np.exp(s[k])
        out["gram"][:,m]=out["gold"][:,m]*out["usdtry"][:,m]/31.1035
        ev["hormuz"][:,m]=hop; ev["ceasefire"][:,m]=cfd; ev["recession"][:,m]=rec; ev["fxshock"][:,m]=fxs
    return out, ev

if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv)>1 else 1_000_000
    seed = int(sys.argv[2]) if len(sys.argv)>2 else 2027
    o, e = simulate(n, seed)
    AY = "Oca Sub Mar Nis May Haz Tem Agu Eyl Eki Kas Ara".split()
    res = {"n":n,"seed":seed,"q":{}}
    print(f"n={n:,} seed={seed}")
    for k,v in o.items():
        q = np.percentile(v,[10,50,90],axis=0); res["q"][k]=q.round(3).tolist()
        print(f"\n{k:7s}"+"".join(f"{a:>9}" for a in AY))
        for lab,row in zip(("p10","p50","p90"),q): print(f"{lab:7s}"+"".join(f"{x:9.2f}" for x in row))
    print("\nBirikimli olasilik (%)"); res["ev"]={}
    for k,v in e.items():
        c = np.maximum.accumulate(v,axis=1).mean(0)*100; res["ev"][k]=c.round(2).tolist()
        print(f"{k:10s}"+"".join(f"{x:7.1f}" for x in c))
    # Yil sonu TL getirileri
    cpi = np.prod(1+o["infl_m"]/100,axis=1)-1
    dep = np.prod(1+np.c_[np.full(n,36.),o["tcmb"][:,:-1]]/1200,axis=1)-1
    R = {"dolar":o["usdtry"][:,-1]/P["usdtry"]-1,"gram":o["gram"][:,-1]/(P["gold"]*P["usdtry"]/31.1035)-1,
         "bist":o["bist"][:,-1]/P["bist"]-1,"btc_tl":o["btc"][:,-1]*o["usdtry"][:,-1]/(P["btc"]*P["usdtry"])-1,
         "politika_faizi_brut":dep}
    A = np.stack(list(R.values()),1); best = A.argmax(1); worst=A.argmin(1)
    print("\nTL getirisi   p10    p50    p90   P(enf. gecer)  P(en iyi) P(en kotu)"); res["ret"]={}
    for i,(k,v) in enumerate(R.items()):
        row=[*np.percentile(v,[10,50,90])*100,(v>cpi).mean()*100,(best==i).mean()*100,(worst==i).mean()*100]
        res["ret"][k]=[round(float(x),1) for x in row]; print(f"{k:20s}"+"".join(f"{x:8.1f}" for x in row))
    x = {"ort enflasyon Ara":o["infl_y"][:,-1].mean(),"ort usdtry Ara":o["usdtry"][:,-1].mean(),"ort brent yil":o["brent"].mean(),
         "P(enf Ara<25)":(o["infl_y"][:,-1]<25).mean()*100,"P(enf Ara>30)":(o["infl_y"][:,-1]>30).mean()*100,
         "P(usdtry Ara>70)":(o["usdtry"][:,-1]>70).mean()*100,"P(tcmb Ara<=30)":(o["tcmb"][:,-1]<=30).mean()*100,
         "P(tcmb Ara>=36)":(o["tcmb"][:,-1]>=36).mean()*100,
         "P(bist>17200)":(o["bist"][:,-1]>17200).mean()*100,"P(bist yil dususle)":(R["bist"]<0).mean()*100,
         "P(spx>8423)":(o["spx"][:,-1]>8423).mean()*100,"P(spx dusus)":(o["spx"][:,-1]<P["spx"]).mean()*100,
         "P(brent herhangi ay sonu>120)":(o["brent"].max(1)>120).mean()*100,"P(btc>100k)":(o["btc"][:,-1]>1e5).mean()*100,
         "P(btc<30k)":(o["btc"][:,-1]<3e4).mean()*100,"P(ons>4800)":(o["gold"][:,-1]>4800).mean()*100,
         "P(fed Ara>4.125)":(o["fed"][:,-1]>4.13).mean()*100}
    res["ozet"]={k:round(float(v),2) for k,v in x.items()}
    print(); [print(f"{k:32s}{v:9.2f}") for k,v in x.items()]
    json.dump(res,open(f"sonuc_{n}_{seed}.json","w"),indent=1)
