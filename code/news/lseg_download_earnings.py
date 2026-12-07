import pandas as pd, time
try:
    import lseg.data as ld
except ImportError:
    import refinitiv.data as ld
try: ld.open_session()
except Exception: pass
rics = ['XOM.N','CVX.N','SHEL.N','BP.N','TTE.N','TTEF.PA','E.N','EQNR.N','PBR.N','EC.N','YPF.N','SU.N','CVE.N','IMO.A','COP.N','EOG.N',
        'OXY.N','DVN.N','FANG.OQ','APA.OQ','CTRA.N','OVV.N','MUR.N','CNQ.N','WDS.N','WDS.AX','HES.N','EQT.N','AR.N','MPC.N','VLO.N','PSX.N','DINO.N','PBF.N']
tries = [
  ('A', ['TR.EPSActReportDate'], {'SDate': 0, 'EDate': -8, 'Period': 'FQ0', 'Frq': 'FQ'}),
  ('B', ['TR.EventStartDate', 'TR.EventType'], {'SDate': '2025-06-01', 'EDate': '2026-11-25', 'EventType': 'RES'}),
  ('C', ['TR.EventStartDate', 'TR.EventType'], {'SDate': '2025-06-01', 'EDate': '2026-11-25', 'EventType': 'ALL'}),
  ('D', ['TR.EPSActReportDate', 'TR.EPSActReportDate.periodenddate'], {'SDate': '2025-06-01', 'EDate': '2026-11-25', 'Frq': 'FQ', 'Period': 'FQ0'}),
]
saved = []
for tag, fields, params in tries:
    try:
        df = ld.get_data(rics, fields=fields, parameters=params)
        xom = df[df.iloc[:, 0] == 'XOM.N']
        dcol = [c for c in df.columns if 'Date' in c][0]
        ud = pd.to_datetime(xom[dcol], errors='coerce').dropna().dt.date.unique()
        print(tag, 'rows', len(df), '| Exxon dates:', sorted(ud)[-8:])
        df.to_csv(f'earnings_{tag}.csv', index=False); saved.append(f'earnings_{tag}.csv')
    except Exception as err:
        print(tag, 'failed:', str(err)[:90])
    time.sleep(0.5)
from IPython.display import HTML, display
import base64
for f in saved:
    b64 = base64.b64encode(open(f, 'rb').read()).decode()
    display(HTML(f'<a download="{f}" href="data:text/csv;base64,{b64}" style="font-size:16px;color:#4ea1ff">Download {f}</a>'))
