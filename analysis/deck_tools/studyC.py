import json, sys, numpy as np, pandas as pd, statistics as st
sys.path.insert(0,'/home/user/sp500-OHLC/analysis'); import ma_cross
R='/home/user/sp500-OHLC/'; d=json.load(open(R+'data/analysis/report_data.json'))
G=d['xo_grid']; S=G['series']; en=np.array(G['enters']); ex=np.array(G['exits'])
xs=np.mean([np.array(S[k]['cagr'],float)-S[k]['bh'] for k in S],axis=0)
E,X=np.meshgrid(en,ex,indexing='ij'); m=~np.isnan(xs)
print('GRID trend-follow avg',round(np.nanmean(xs[(E>X)&m]),1),'mean-rev avg',round(np.nanmean(xs[(E<X)&m]),1))
ws={}
for suf in ['','_tech','_semi','_aihw']:
    df=pd.read_csv(R+f'data/analysis/breadth_long_weekly{suf}.csv',encoding='utf-8-sig',index_col=0,parse_dates=True)
    for a,b in [(55,40),(50,50)]:
        r=ma_cross.backtest(df['cap_weighted'],df['pct_above_40w'],a,b); ws.setdefault((a,b),[]).append(r['whipsaws'])
print('WHIPSAWS',ws)
# daily closes, shares
o=pd.read_csv(R+'data/weekly_reutin/sp500_ohlc.csv',encoding='utf-8-sig'); o=o[o.Interval=='1d']
c=o.pivot(index='Date',columns='Ticker',values='Close').sort_index(); c.index=pd.to_datetime(c.index)
stk=pd.read_csv(R+'data/weekly_reutin/sp500_stocks.csv',encoding='utf-8-sig').set_index('Ticker')
excl=set(d['excluded']) if isinstance(d['excluded'],list) else set()
cap=stk['Market Cap'].reindex(c.columns); sh=(cap/c.ffill().iloc[-1]).replace([np.inf],np.nan)
sec=stk['Sector'].reindex(c.columns).fillna('financial-services')
ind=stk['Industry'].reindex(c.columns)
semi=set(ind[ind.isin(['semiconductors','semiconductor-equipment-materials'])].index)
tech=set(sec[sec=='technology'].index)
ai=pd.read_csv(R+'data/tableau/AIhardware_en.csv',encoding='utf-8-sig'); aig=dict(zip(ai.stock,ai.ethnic_group)); AI=set(ai.stock)
mv=c.ffill().mul(sh,axis=1); ok=sh.notna()&(c.notna().sum()>=60)
cols=[t for t in c.columns if ok[t]]
idx=mv[cols].sum(axis=1)
hi_d=idx.idxmax(); print('S&P rebuilt daily high',hi_d.date(), 'dist now',round(100*(idx.iloc[-1]/idx.max()-1),1))
# contributions from one year before the high to the high
t0=c.index[c.index.get_indexer([c.index[-1]-pd.DateOffset(years=1)],method="bfill")[0]]
v0=mv.loc[t0,cols]; v1=mv.loc[hi_d,cols]; base=v0.sum()
con=(v1-v0)/base*100; tot=con.sum()
def grp(names): n=[x for x in cols if x in names]; return con[n].sum(), v0[n].sum()/base*100, len(n)
ct,wt,nt=grp(tech); cs,ws_,ns=grp(semi)
print('CONTRIB',t0.date(),'->',hi_d.date(),'total',round(tot,1),'tech',round(ct,1),'w',round(wt,1),'semi',round(cs,1),'w',round(ws_,1),'others n',len(cols)-nt,round(tot-ct,1))
# ex-tech distance from high
ext=[x for x in cols if x not in tech]; ie=mv[ext].sum(axis=1)
print('EX-TECH dist',round(100*(ie.iloc[-1]/ie.max()-1),1),'incl',round(100*(idx.iloc[-1]/idx.max()-1),1))
# 1y EW vs CW (from ewcw chart) and daily cw/ew distance
ML=d['ma_long']['daily']; cw=np.array(ML['cw'],float); ew=np.array(ML['ew'],float)
print('DIST daily cw',round(100*(cw[-1]/np.nanmax(cw)-1),1),'ew',round(100*(ew[-1]/np.nanmax(ew)-1),1))
# --- tech: 2025-07 breadth peak -> 10-02 index high, weekly
tw=pd.read_csv(R+'data/analysis/breadth_long_weekly_tech.csv',encoding='utf-8-sig',index_col=0,parse_dates=True)
pk=tw.loc['2025-07','pct_above_40w'].idxmax(); hiw=tw['cap_weighted'].idxmax()
print('TECH peak wk',pk.date(),round(tw.loc[pk,'pct_above_40w']),'-> high wk',hiw.date(),round(tw.loc[hiw,'pct_above_40w']),'idx +',round(100*(tw.loc[hiw,'cap_weighted']/tw.loc[pk,'cap_weighted']-1),1))
wk=c.resample('W-FRI').last(); wmv=wk.mul(sh,axis=1)
tc=[x for x in cols if x in tech]; a0,a1=pk,hiw
v0=wmv.loc[a0,tc]; v1=wmv.loc[a1,tc]; b=v0.sum(); cn=(v1-v0)/b*100
ai_t=[x for x in tc if x in AI]; oth=[x for x in tc if x not in AI]
r=(wk.loc[a1,tc]/wk.loc[a0,tc]-1)*100
print('TECH contrib total',round(cn.sum(),1),'AI',len(ai_t),round(cn[ai_t].sum(),1),'w0',round(v0[ai_t].sum()/b*100,1),'med AI',round(r[ai_t].median()),'med oth',round(r[oth].median()))
ma40=wk.rolling(40,min_periods=40).mean(); above=(wk>ma40)
def pa(names,t): s=above.loc[t,names]; v=ma40.loc[t,names].notna(); return round(100*s[v].mean())
print('TECH %>40w AI/oth now',pa(ai_t,wk.index[-1]),pa(oth,wk.index[-1]),'at high',pa(ai_t,a1),pa(oth,a1))
aw=pd.read_csv(R+'data/analysis/breadth_long_weekly_aihw.csv',encoding='utf-8-sig',index_col=0,parse_dates=True)
print('AIHW p40 10-02',round(aw.loc['2026-10-02','pct_above_40w']),'now',round(aw['pct_above_40w'].iloc[-1]), 'aihw dd',round(100*(aw['cap_weighted'].iloc[-1]/aw['cap_weighted'].max()-1)))
for nm,f in [('sp',''),('tech','_tech'),('semi','_semi'),('aihw','_aihw')]:
    q=pd.read_csv(R+f'data/analysis/breadth_long_weekly{f}.csv',encoding='utf-8-sig',index_col=0,parse_dates=True)['pct_above_40w']
    s13=q.rolling(13).mean(); below=q<s13; st_=below.iloc[-1]; k=len(q)-1
    while k>0 and below.iloc[k-1]==st_: k-=1
    print('REGIME',nm,'below' if st_ else 'above','since',q.index[k].date(),'p40',round(q.iloc[-1]),'s13',round(s13.iloc[-1]),'s13 4w ago',round(s13.iloc[-5]))
# --- leaders 2024-12-31 -> latest
t0=pd.Timestamp('2024-12-31'); last=c.index[-1]
ret=(c.ffill().loc[last,cols]/c.loc[t0,cols]-1)*100; ret=ret.dropna()
hi52=c[cols].loc[c.index>=last-pd.DateOffset(years=2)].max(); dd=(c.ffill().loc[last,cols]/hi52-1)*100
top=ret.sort_values(ascending=False)
for t in top.index[:10]: print('LEAD',t,round(top[t]),sec[t],aig.get(t,''),round(dd[t]))
t30=top.index[:30]; print('TOP30 tech',sum(1 for t in t30 if t in tech),'AI',sum(1 for t in t30 if t in AI))
v0=mv.loc[t0,cols]; v1=mv.loc[last,cols]; ok2=v0.notna()&v1.notna(); b=v0[ok2].sum(); cn=((v1-v0)/b*100)[ok2]
print('2025- cw',round(cn.sum()),'median',round(ret.median()),'n',len(ret),'up',int((ret>0).sum()))
tc10=cn.sort_values(ascending=False)[:10]; print('TOP10 CONTRIB',round(tc10.sum(),1),'of',round(cn.sum(),1),list(tc10.index))
# AI share of S&P cap, NVDA share of list
capL=cap[[x for x in AI if x in cap.index]]; print('AI share of S&P',round(100*capL.sum()/cap[cols].sum(),1),'NVDA share of list',round(100*cap['NVDA']/capL.sum(),1))
