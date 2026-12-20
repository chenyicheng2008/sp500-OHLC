import json
d=json.load(open('/home/user/sp500-OHLC/data/analysis/report_data.json'))
C=d['concentration']; print('CONC', {k:(round(v,2) if isinstance(v,float) else v) for k,v in C.items() if k!='top10_names'}, C['top10_names'][:10])
SEC=sorted(d['sector'],key=lambda s:-s['cw_3M'])
idx3=[p for p in d['participation'] if p['horizon']=='3M'][0]['index_ret']
print('IDX3M',round(idx3,1))
for s in SEC+d['sector_sim']: print('SEC',s['Sector'],round(s['cw_3M'],1),'p50',round(s['pct_above_50dma']),'p200',round(s['pct_above_200dma']),'w',round(s['weight_pct'],1),'rs3',round(s['rs_3m'],1) if s.get('rs_3m') is not None else None, s.get('style'))
T=d['trend']; print('TREND latest',T['latest'],'weekly',T['weekly_latest'],'pct d/w',T['pctile_daily'],T['pctile_weekly'])
print('names_now',T['names_now']); print('moved',T['moved']); print('then',T['then_date'],'transitions',T['transitions'])
dn=T['daily']; import numpy as np
net=np.array(dn['sec_net'],float); ch=np.diff(net); last21=range(len(ch)-21,len(ch)); k=min(last21,key=lambda i:ch[i]); print('worst1d in month',dn['dates'][k+1],round(ch[k],1))
for key in ['ma_long','ma_long_tech','ma_long_semi','ma_long_aihw']:
    x=d[key]['xo']['cw']; print('XO',key,{k:x[k] for k in ['strat_mdd','bh_mdd','strat_cagr','bh_cagr','holding','n_trades','strat_dd_now','bh_dd_now']}, x['last_cross'], 'pct40',d[key]['pctile'].get('p40'))
    E=x.get('episodes',[]); print('  episodes',len(E),[ (e.get('peak'),e.get('trough'),e.get('bh_dd'),e.get('strat_dd'),e.get('held_trough')) for e in E][-10:])
    tr=x.get('trades',[]); 
print('XO keys', list(d['ma_long']['xo']['cw'].keys()))
G=d['xo_grid']; print('GRID',G['chosen_row'],G['original_row'],G['best_train'],G['best_full'],'beats',G['beats_bh'],'bhmdd',G['bh_mdd_avg'],'mddrank',G['mdd_rank'],'n',G['n_pairs'])
ser=G['series']; print('grid series type',type(ser), (list(ser.keys())[:5] if isinstance(ser,dict) else len(ser)))
