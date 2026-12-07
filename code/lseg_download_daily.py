import pandas as pd, time
try:
    import lseg.data as ld
except ImportError:
    import refinitiv.data as ld
try: ld.open_session()
except Exception: pass
START, END = '2020-06-01', '2026-11-25'
# US listing first, then possible older/delisted codes, then the home listing (converted to USD by LSEG)
CAND = {'Exxon Mobil':['XOM.N'], 'Chevron':['CVX.N'], 'Shell':['SHEL.N','RDSa.N','SHEL.L'], 'BP':['BP.N','BP.L'],
 'TotalEnergies':['TTE.N','TTE.N^L25','TTE.N^K25','TOT.N','TTEF.PA'], 'Eni':['E.N','ENI.MI'], 'Equinor':['EQNR.N','EQNR.OL'],
 'Petrobras':['PBR.N','PETR4.SA'], 'Ecopetrol':['EC.N','ECOPETROL.CN'], 'YPF':['YPF.N'], 'Suncor Energy':['SU.N','SU.TO'],
 'Cenovus Energy':['CVE.N','CVE.TO'], 'Imperial Oil':['IMO.A','IMO.TO'], 'ConocoPhillips':['COP.N'], 'EOG Resources':['EOG.N'],
 'Occidental':['OXY.N'], 'Devon Energy':['DVN.N'], 'Diamondback':['FANG.OQ'], 'APA Corp':['APA.OQ'], 'Coterra':['CTRA.N','CTRA.N^E26'],
 'Ovintiv':['OVV.N'], 'Murphy Oil':['MUR.N'], 'Canadian Natural':['CNQ.N','CNQ.TO'], 'Woodside':['WDS.N','WDS.AX'],
 'Hess':['HES.N','HES.N^G25'], 'Marathon Oil':['MRO.N','MRO.N^K24'], 'EQT':['EQT.N'], 'Antero Resources':['AR.N'],
 'Marathon Petroleum':['MPC.N'], 'Valero':['VLO.N'], 'Phillips 66':['PSX.N'], 'HF Sinclair':['DINO.N','HFC.N'], 'PBF Energy':['PBF.N'],
 'XLE':['XLE']}

def pull(ric):
    for params in ({'Curn': 'USD'}, None):
        try:
            p = ld.get_history(ric, fields=['TR.TotalReturn'], interval='daily', start=START, end=END, parameters=params) if params \
                else ld.get_history(ric, fields=['TR.TotalReturn'], interval='daily', start=START, end=END)
            s = pd.to_numeric(p.iloc[:, 0], errors='coerce').dropna()
            if len(s): return s, ('USD' if params else 'local')
        except Exception:
            pass
    return None, None

rets, log = {}, []
for firm, rics in CAND.items():
    for ric in rics:
        s, cur = pull(ric)
        log.append(dict(firm=firm, ric=ric, currency=cur, first=str(s.index.min())[:10] if s is not None else '',
                        last=str(s.index.max())[:10] if s is not None else '', days=len(s) if s is not None else 0))
        if s is not None: rets[ric] = s
        time.sleep(0.2)
    best = max([x for x in log if x['firm'] == firm], key=lambda x: x['days'])
    print(f"{firm:20s} best: {best['ric']:12s} {best['first']} -> {best['last']} ({best['days']} days)")
pd.DataFrame(rets).to_csv('daily_tr_2020.csv'); pd.DataFrame(log).to_csv('daily_tr_2020_log.csv', index=False)

# 3-month Treasury yield (daily)
try:
    y = ld.get_history('US3MT=RR', interval='daily', start=START, end=END)
    y.to_csv('us3m_daily.csv'); print('T-bill columns:', list(y.columns)[:6], y.shape)
except Exception as err:
    print('T-bill failed:', str(err)[:100])

from IPython.display import HTML, display
import base64
for f in ['daily_tr_2020.csv', 'daily_tr_2020_log.csv', 'us3m_daily.csv']:
    try:
        b64 = base64.b64encode(open(f, 'rb').read()).decode()
        display(HTML(f'<a download="{f}" href="data:text/csv;base64,{b64}" style="font-size:16px;color:#4ea1ff">Download {f}</a>'))
    except Exception:
        print('missing', f)
