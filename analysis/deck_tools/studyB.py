import json, numpy as np, statistics as st
d=json.load(open('/home/user/sp500-OHLC/data/analysis/report_data.json'))
for key in ['ma_long','ma_long_tech','ma_long_semi','ma_long_aihw']:
    x=d[key]['xo']['cw']; E=x['episodes']
    out=[e for e in E if not e['held_tr']]; held=[e for e in E if e['held_tr']]
    rb=[e['rebuy_vs_exit'] for e in E if e.get('rebuy_vs_exit') is not None]
    print(key,'eps',len(E),'out_before_trough',len(out),'held',[(e['peak'][:7],e['depth'],e['s_dd']) for e in held],'rebuy med',round(st.median(rb),1) if rb else None,'trades',x['n_trades'],'exposure',x['exposure'])
    for e in E:
        if e['peak'][:4] in ('2021','2022'): print('   2022 ep', e['depth'], e['s_dd'])
# ^SOX page xo
import re
h=open('/home/user/sp500-OHLC/analysis/reports/sox_review_2026-12-24.html',encoding='utf-8').read()
i=h.index('var D = ')+8; D=json.loads(h[i:h.index('\n',i)].rstrip(';'))
X=D['xo']; print('SOX xo',{k:X[k] for k in ['strat_mdd','bh_mdd','strat_cagr','bh_cagr','holding']},X['last_cross'],'rebuy med',st.median([e['rebuy_vs_exit'] for e in X['episodes'] if e.get('rebuy_vs_exit') is not None]))
print('SOX dd',D['dd'],'close',D['close'],'breadth p40',D['breadth']['p40_now'],D['breadth']['p40_pctile'])
G=d['xo_grid']; S=G['series']; ks=list(S)
# grid average excess cagr per pair: need per-pair arrays
s=S['ma']; print({k:(np.array(s[k]).shape if isinstance(s[k],list) else s[k]) for k in s})
