/* Turkiye mobil abone simulasyonu: 1 yol = 1 abonenin 24 ayi (Ocak 2027 - Aralik 2028).
   Derle:  gcc -O3 -march=native -ffast-math -fopenmp operator.c -o operator -lm
   Calistir: ./operator [yol] [seed] [parametre=deger ...]   -> JSON (stdout)            */
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>
#define T 24
#define NB 3000

/* ---------------- VARSAYIMLAR. [V]=veri, [Y]=kisisel yargi ---------------- */
#define PARAMS \
 X(infl1,.27) X(infl1_sd,.050)      /* [V] 2027 enflasyonu, onceki simulasyondan */ \
 X(infl2,.22) X(infl2_sd,.055)      /* [V/Y] 2028: anket %18,6 + gecmis sapma payi */ \
 X(fatura,545) X(fatura_sig,.50)    /* [V] ARPU ~397-437 TL + KDV/OIV ~%30 */ \
 X(gecmis_zam,.27)                  /* [V] 2026 nominal ARPU artisi ~%25-29 */ \
 X(reel_zam,-.02) X(reel_zam_sd,.05) /* [Y] operator liste fiyatinin enflasyon ustu artisi */ \
 X(taahhut,.75) X(ara_zam,.30)      /* [Y] taahhutlu payi; 6. ayda ara zamli sozlesme payi */ \
 X(sadakat,.06) X(sadakat_sd,.10)   /* [Y] yenilemede eski musteriye ek zam */ \
 X(goc,.06) X(goc_ek,.20)           /* [Y] tarifesi kapanip pahali pakete gecirilen */ \
 X(pazarlik,.30) X(pazarlik_ind,.08)/* [Y] pazarlik edenler ve kazandiklari */ \
 X(yeni_ind,.15)                    /* [Y] baska operatore geciste indirim */ \
 X(gb,26.7) X(gb_sig,1.0)           /* [V] 2026 2.C 23,3 GB, yillik +%31 -> yil sonu ~26,7 */ \
 X(gb_art1,.28) X(gb_art2,.22) X(gb_art_sd,.07) /* [Y] yavaslayan artis */ \
 X(kota_pay,2.0) X(kota_sig,.50) X(kota_art,1.22) /* [Y] kota/kullanim, yenilemede kota artisi */ \
 X(ek_al,.35) X(ek_fiyat,130)       /* [Y]/[V] asanlarin ek paket alma orani; Turkcell 1 GB 130 TL */ \
 X(supriz,.004) X(supriz_tl,150)    /* [Y] ayda beklenmedik ucret */ \
 X(bolge_kesinti,1.0)               /* [Y] yerel kesinti carpani */ \
 X(ulusal,.25)                      /* [Y] operator capinda buyuk ariza / yil */ \
 X(bant,1.3) X(bant_gun,1.5)        /* [Y] ulke capinda sosyal medya kisitlamasi / yil, gun */ \
 X(deprem,.0025)                    /* [V] Marmara M7+ aylik, 30 yillik %47-70 */ \
 X(gecis,.0125)                     /* [V] aylik taban gecis; toplam ~%1,3-1,8 olacak sekilde */
#define X(n,v) static double n=v;
PARAMS
#undef X

typedef struct { uint64_t s[4]; double sp; int has; } R;
static uint64_t sm(uint64_t*x){uint64_t z=(*x+=0x9e3779b97f4a7c15ULL);z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;z=(z^(z>>27))*0x94d049bb133111ebULL;return z^(z>>31);}
static inline uint64_t nx(R*r){uint64_t*s=r->s,o=s[0]+s[3],t=s[1]<<17;s[2]^=s[0];s[3]^=s[1];s[1]^=s[2];s[0]^=s[3];s[2]^=t;s[3]=(s[3]<<45)|(s[3]>>19);return o;}
static inline double U(R*r){return ((nx(r)>>11)+.5)*0x1.0p-53;}
static inline double N(R*r){ if(r->has){r->has=0;return r->sp;} double a,b,q; do{a=2*U(r)-1;b=2*U(r)-1;q=a*a+b*b;}while(q>=1||q==0); q=sqrt(-2*log(q)/q); r->sp=b*q;r->has=1;return a*q;}

static const double SH[12]={.183,.098,.083,.134,.061,.045,.072,.073,.095,.096,.037,.023}; /* TUFE mevsimselligi */
static const double YAZ[12]={0,0,0,0,.02,.06,.09,.09,.02,0,0,0};
enum {Bfat,Breel,Bgb,Btop,Bzarar,Bgun,Bzam,Bn};              /* histogramlar (log izgara) */
static const double LO[Bn]={10,10,.05,100,1,.01,.3}, HI[Bn]={2e4,2e4,5e3,1e6,1e6,1e3,5};
#define EV(E) E(fahis_zam) E(zam40) E(zam50) E(iki_fahis) E(kota_asti) E(kota_6ay) E(ek_paket) E(supriz_ucret) \
 E(cekmeme) E(cekmeme_6ay) E(yerel_kesinti) E(ulusal_kesinti) E(bant_daraltma) E(afet_kesinti) E(gecti) E(iki_gecis) E(cayma) E(sorunsuz) E(uclu)
#define X(n) e_##n,
enum {EV(X) En};
#undef X
static const char*EN[]={
#define X(n) #n,
EV(X)
#undef X
};
typedef struct { uint64_t h[Bn][T][NB]; uint64_t ev[En],evT[En][T],reg[3][2],yog[2][3],hik; double gb[T],fat[T],reel[T],gec,ek,sup,cay,zarar; } S;
static inline void H(S*s,int b,int t,double v){ int i= v<=LO[b]?0:(int)(log(v/LO[b])/log(HI[b]/LO[b])*NB); if(i>=NB)i=NB-1; s->h[b][t][i]++; }

static void path(R*r,S*s){
  /* makro */
  double L1=log1p(infl1)+infl1_sd/1.27*N(r), L2=log(1+infl2)+.5*(L1-log1p(infl1))+infl2_sd/1.22*N(r);
  double rz=reel_zam+reel_zam_sd*N(r), hist=log1p(.30)/12, hz=log1p(gecmis_zam)/12;
  /* abone */
  double ur=U(r); int reg= ur<.45?0: ur<.85?1:2;               /* buyuksehir / il-ilce / kirsal */
  static const double c0[3]={.05,.08,.18}, on[3]={.003,.005,.011}, ky[3]={.04,.06,.12};
  double bill=fatura*exp(-.5*fatura_sig*fatura_sig+fatura_sig*N(r));
  double zg=N(r), use=log(gb)-.5*gb_sig*gb_sig+gb_sig*zg, ug=.10*N(r);
  double g1=log1p(gb_art1+gb_art_sd*N(r))+ug, g2=log1p(gb_art2+gb_art_sd*N(r))+ug;
  double quota=use+log(kota_pay)+kota_sig*N(r); double q0=log(1.0); if(quota<q0)quota=q0;
  int con=U(r)<taahhut, mid=con&&U(r)<ara_zam, barg=U(r)<pazarlik;
  int per=con?12:6, age=(int)(U(r)*per);                         /* sozlesme yasi */
  double lp=0, lc=0, p0=-hz*age, cp0=-hist*age; if(mid&&age>=6){p0=-hz*(age-6);cp0=-hist*(age-6);}
  int bad=U(r)<c0[reg], angry=0; unsigned f=0; int nf=0,nq=0,nb=0,ng=0; double tot=0,harm=0,days=0;
 
  for(int t=0;t<T;t++){
    int m=t%12; double dc=(t<12?L1:L2)*SH[m]; lc+=dc; lp+=(t<12?L1:L2)*(.5*SH[m]+.5/12)+rz/12;
    age++;
    double hike=0; int renew=0;
    if(age>=per){renew=1;} else if(mid&&age==6) hike=.8*(lp-p0);
    /* gecis karari */
    double hz_=gecis*(1+1.5*bad+1.2*angry); if(renew&&con)hz_+=.05; if(con&&!renew)hz_*=.45;
    int sw=U(r)<hz_;
    if(sw){
      ng++; f|=1u<<e_gecti; if(con&&!renew){ double cb=bill*(.5+2*U(r)); tot+=cb;harm+=cb;s->cay+=cb;f|=1u<<e_cayma; }
      double nb_=bill*exp((lp-p0)-yeni_ind+.10*N(r)); bill=nb_; age=0;p0=lp;cp0=lc; bad=U(r)<c0[reg]; angry=0;
      double nq_=use+log(kota_pay)+kota_sig*N(r); if(nq_>quota)quota=nq_; renew=0;hike=0;
      con=U(r)<taahhut; per=con?12:6; mid=con&&U(r)<ara_zam;
    } else if(renew){
      hike=(lp-p0)+(con?1.:.5)*sadakat+sadakat_sd*(con?1:.6)*N(r)-(barg?pazarlik_ind:0);
      if(U(r)<goc*(con?1:.5)) hike+=goc_ek; if(hike<0)hike=0;
      quota+=log(kota_art)*(con?1:.5); age=0;
    }
    if(hike>0){
      double z=exp(hike), ex=hike-(lc-cp0);                      /* ayni surenin enflasyonuna gore fark */
      H(s,Bzam,0,z); s->hik++;
      if(ex>log(1.15)){nf++;f|=1u<<e_fahis_zam;angry=1;} if(z>1.4)f|=1u<<e_zam40; if(z>1.5)f|=1u<<e_zam50;
      bill*=z; p0=lp;cp0=lc;
    }
    /* kullanim ve kota */
    use+=(t<12?g1:g2)/12; double u=use+YAZ[m]+.30*N(r)-.045, extra=0;
    if(u>quota){ nq++; f|=1u<<e_kota_asti;
      double gbx=exp(u)-exp(quota);
      if(U(r)<ek_al){ double n=ceil(gbx); if(n>3)n=3; extra=n*ek_fiyat*exp(lp); f|=1u<<e_ek_paket; s->ek+=extra; }
      if(nq%3==0&&U(r)<.5){ quota+=log(1.5); bill*=1.12; }        /* ust pakete gecis */
    }
    if(U(r)<supriz){ double x=supriz_tl*exp(lp+.8*N(r)); extra+=x; s->sup+=x; f|=1u<<e_supriz_ucret; }
    /* kapsama ve kesinti (gun) */
    double d=0;
    if(bad){ nb++; f|=1u<<e_cekmeme; if(U(r)<.06)bad=0; } else if(U(r)<on[reg]) bad=1;
    if(U(r)<ky[reg]*bolge_kesinti){ d+=.25*exp(.8*N(r)); f|=1u<<e_yerel_kesinti; }
    if(U(r)<ulusal/12){ d+=.2*exp(.6*N(r)); f|=1u<<e_ulusal_kesinti; angry=1; }
    if(U(r)<deprem&&U(r)<.28){ d+=3*exp(.6*N(r)); f|=1u<<e_afet_kesinti; }
    if(U(r)<bant/12) f|=1u<<e_bant_daraltma;                      /* devlet karari, kesinti gunune eklenmez */
    days+=d; if(t%6==5)angry=0;
    double pay=bill+extra;
    tot+=pay; harm+=extra;
    H(s,Bfat,t,bill);H(s,Breel,t,bill*exp(-lc)); double gbv=u>quota&&extra==0?exp(quota):exp(u); H(s,Bgb,t,gbv);
    s->gb[t]+=gbv;s->fat[t]+=bill;s->reel[t]+=bill*exp(-lc);
    unsigned g=f; while(g){int k=__builtin_ctz(g);s->evT[k][t]++;g&=g-1;}
  }
  if(nf>=2)f|=1u<<e_iki_fahis; if(nq>=6)f|=1u<<e_kota_6ay; if(nb>=6)f|=1u<<e_cekmeme_6ay; if(ng>=2)f|=1u<<e_iki_gecis;
  if(!(f&((1u<<e_fahis_zam)|(1u<<e_kota_asti)|(1u<<e_supriz_ucret)|(1u<<e_cekmeme)|(1u<<e_yerel_kesinti)|(1u<<e_ulusal_kesinti)|(1u<<e_afet_kesinti))))f|=1u<<e_sorunsuz;
  if((f>>e_fahis_zam&1)&&(f>>e_kota_asti&1)&&(f>>e_cekmeme&1))f|=1u<<e_uclu;
  for(int k=0;k<En;k++)s->ev[k]+=f>>k&1;
  s->gec+=ng; s->zarar+=harm; H(s,Btop,0,tot);H(s,Bzarar,0,harm);H(s,Bgun,0,days);
  s->reg[reg][0]++; s->reg[reg][1]+=f>>e_cekmeme&1;
  int y=zg>1.2816; s->yog[y][0]++; s->yog[y][1]+=f>>e_kota_asti&1; s->yog[y][2]+=f>>e_ek_paket&1;
}
static double Q(uint64_t*h,int b,double p){ uint64_t n=0,c=0; for(int i=0;i<NB;i++)n+=h[i]; double t=p*n; for(int i=0;i<NB;i++){ if(c+h[i]>=t&&h[i]) return i==0?0:LO[b]*exp((i+(t-c)/h[i])/NB*log(HI[b]/LO[b])); c+=h[i]; } return HI[b]; }

int main(int c,char**v){
  long n=c>1?atol(v[1]):1000000; uint64_t seed=c>2?strtoull(v[2],0,10):2027;
  for(int i=3;i<c;i++){ char*e=strchr(v[i],'='); int ok=0; if(e){*e=0;
#define X(nm,d) if(!strcmp(v[i],#nm)){nm=atof(e+1);ok=1;}
    PARAMS
#undef X
    } if(!ok){fprintf(stderr,"bilinmeyen parametre: %s\n",v[i]);return 1;} }
  long C=100000,K=(n+C-1)/C; S*tot=calloc(1,sizeof(S)); double t0=omp_get_wtime();
  #pragma omp parallel
  { S*s=calloc(1,sizeof(S));
    #pragma omp for schedule(dynamic)
    for(long k=0;k<K;k++){ R r={0}; uint64_t x=seed*0x9E3779B97F4A7C15ULL^(uint64_t)k*0xD1342543DE82EF95ULL; for(int i=0;i<4;i++)r.s[i]=sm(&x);
      long m=k==K-1?n-C*k:C; for(long i=0;i<m;i++)path(&r,s); }
    #pragma omp critical
    { for(int b=0;b<Bn;b++)for(int t=0;t<T;t++)for(int i=0;i<NB;i++)tot->h[b][t][i]+=s->h[b][t][i];
      for(int k=0;k<En;k++){tot->ev[k]+=s->ev[k];for(int t=0;t<T;t++)tot->evT[k][t]+=s->evT[k][t];}
      for(int i=0;i<3;i++)for(int j=0;j<2;j++)tot->reg[i][j]+=s->reg[i][j];
      for(int i=0;i<2;i++)for(int j=0;j<3;j++)tot->yog[i][j]+=s->yog[i][j];
      for(int t=0;t<T;t++){tot->gb[t]+=s->gb[t];tot->fat[t]+=s->fat[t];tot->reel[t]+=s->reel[t];}
      tot->hik+=s->hik;tot->gec+=s->gec;tot->ek+=s->ek;tot->sup+=s->sup;tot->cay+=s->cay;tot->zarar+=s->zarar; }
    free(s); }
  uint64_t cnt=0; for(int i=0;i<NB;i++)cnt+=tot->h[Btop][0][i];
  printf("{\"n\":%lu,\"saniye\":%.1f",cnt,omp_get_wtime()-t0);
  const char*bn[]={"fatura","fatura_reel","gb"}; double ps[]={.1,.5,.9};
  for(int b=0;b<3;b++){printf(",\n\"%s\":[",bn[b]);for(int j=0;j<3;j++){printf("%s[",j?",":"");for(int t=0;t<T;t++)printf("%s%.1f",t?",":"",Q(tot->h[b][t],b,ps[j]));printf("]");}
    double*mm=b==0?tot->fat:b==1?tot->reel:tot->gb;printf(",[");for(int t=0;t<T;t++)printf("%s%.1f",t?",":"",mm[t]/n);printf("]]");}
  const char*on2[]={"iki_yil_odeme","ek_masraf","kesinti_gun","tek_zam_carpan"}; double p2[]={.01,.1,.25,.5,.75,.9,.99};
  for(int b=0;b<4;b++){printf(",\n\"%s\":[",on2[b]);for(int j=0;j<7;j++)printf("%s%.3f",j?",":"",Q(tot->h[Btop+b][0],Btop+b,p2[j]));printf("]");}
  printf(",\n\"olay_sayisi\":{");for(int k=0;k<En;k++)printf("%s\"%s\":%lu",k?",":"",EN[k],tot->ev[k]);
  printf("},\n\"birikimli_yuzde\":{");for(int k=0,o=0;k<En;k++)if(tot->evT[k][T-1]){printf("%s\"%s\":[",o++?",\n":"",EN[k]);for(int t=0;t<T;t++)printf("%s%.2f",t?",":"",100.*tot->evT[k][t]/n);printf("]");}
  printf("},\n\"cekmeme_bolge\":[%.4f,%.4f,%.4f],\"kota_yogun_diger\":[%.4f,%.4f]",1.*tot->reg[0][1]/tot->reg[0][0],1.*tot->reg[1][1]/tot->reg[1][0],1.*tot->reg[2][1]/tot->reg[2][0],1.*tot->yog[1][1]/tot->yog[1][0],1.*tot->yog[0][1]/tot->yog[0][0]);
  printf(",\n\"ort\":{\"aylik_gecis_yuzde\":%.3f,\"zam_adedi\":%.2f,\"ek_paket_tl\":%.1f,\"supriz_tl\":%.1f,\"cayma_tl\":%.1f,\"ek_masraf_tl\":%.1f}}\n",100*tot->gec/n/T,1.*tot->hik/n,tot->ek/n,tot->sup/n,tot->cay/n,tot->zarar/n);
}
