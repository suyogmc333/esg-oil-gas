import pandas as pd, time
try:
    import lseg.data as ld
except ImportError:
    import refinitiv.data as ld
try: ld.open_session()
except Exception: pass
ER = ld.delivery.endpoint_request
FIRMS = {'Exxon Mobil':['XOM.N'], 'Chevron':['CVX.N'], 'Shell':['SHEL.L','SHEL.N'], 'BP':['BP.L','BP.N'],
 'TotalEnergies':['TTEF.PA','TTE.N'], 'Eni':['ENI.MI','E.N'], 'Equinor':['EQNR.OL','EQNR.N'], 'Petrobras':['PETR4.SA','PBR.N'],
 'Ecopetrol':['ECOPETROL.CN','EC.N'], 'YPF':['YPF.N'], 'Suncor Energy':['SU.TO','SU.N'], 'Cenovus Energy':['CVE.TO','CVE.N'],
 'Imperial Oil':['IMO.TO','IMO.A'], 'ConocoPhillips':['COP.N'], 'EOG Resources':['EOG.N'], 'Occidental':['OXY.N'],
 'Devon Energy':['DVN.N'], 'Diamondback':['FANG.OQ'], 'APA Corp':['APA.OQ'], 'Coterra':['CTRA.N'], 'Ovintiv':['OVV.N'],
 'Murphy Oil':['MUR.N'], 'Canadian Natural':['CNQ.TO','CNQ.N'], 'Woodside':['WDS.AX','WDS.N'], 'Hess':['HES.N'],
 'EQT':['EQT.N'], 'Antero Resources':['AR.N'], 'Marathon Petroleum':['MPC.N'], 'Valero':['VLO.N'], 'Phillips 66':['PSX.N'],
 'HF Sinclair':['DINO.N'], 'PBF Energy':['PBF.N']}
EVENTS = [
    (2, 'Antero Resources', '2026-02-13T19:45:12Z'),
    (11, 'BP', '2026-01-23T16:17:40Z'),
    (13, 'BP', '2026-04-16T15:50:23Z'),
    (18, 'BP', '2026-09-29T15:38:00Z'),
    (22, 'Cenovus Energy', '2026-02-02T20:58:39Z'),
    (25, 'Chevron', '2025-10-03T20:19:05Z'),
    (27, 'Chevron', '2025-12-03T12:31:09Z'),
    (30, 'Chevron', '2026-03-11T18:01:33Z'),
    (37, 'Chevron', '2026-10-22T08:06:59Z'),
    (38, 'ConocoPhillips', '2025-09-01T04:31:37Z'),
    (39, 'ConocoPhillips', '2025-11-06T12:32:37Z'),
    (50, 'Devon Energy', '2026-05-28T08:06:50Z'),
    (56, 'EOG Resources', '2025-12-19T01:32:09Z'),
    (65, 'EQT', '2026-05-11T11:47:08Z'),
    (69, 'EQT', '2026-09-29T09:08:00Z'),
    (72, 'Ecopetrol', '2025-10-08T05:12:22Z'),
    (73, 'Ecopetrol', '2025-11-18T15:11:28Z'),
    (75, 'Ecopetrol', '2026-03-03T17:12:22Z'),
    (76, 'Ecopetrol', '2026-04-07T01:12:28Z'),
    (77, 'Ecopetrol', '2026-05-11T23:56:27Z'),
    (78, 'Ecopetrol', '2026-07-12T02:12:16Z'),
    (80, 'Ecopetrol', '2026-09-21T16:12:32Z'),
    (82, 'Eni', '2025-10-06T11:57:26Z'),
    (83, 'Eni', '2025-11-17T14:17:19Z'),
    (86, 'Eni', '2026-03-27T12:11:55Z'),
    (89, 'Eni', '2026-07-21T13:17:27Z'),
    (93, 'Equinor', '2025-10-03T07:07:44Z'),
    (94, 'Equinor', '2025-11-06T08:21:59Z'),
    (95, 'Equinor', '2025-12-16T06:58:09Z'),
    (97, 'Equinor', '2026-03-12T01:08:53Z'),
    (100, 'Equinor', '2026-09-29T11:51:23Z'),
    (103, 'Exxon Mobil', '2025-09-26T10:52:04Z'),
    (109, 'Exxon Mobil', '2026-04-14T13:58:16Z'),
    (110, 'Exxon Mobil', '2026-05-12T17:11:24Z'),
    (112, 'Exxon Mobil', '2026-07-10T02:40:11Z'),
    (114, 'Exxon Mobil', '2026-09-14T08:12:51Z'),
    (115, 'Exxon Mobil', '2026-10-19T20:29:48Z'),
    (116, 'HF Sinclair', '2025-10-31T20:09:16Z'),
    (124, 'Imperial Oil', '2026-04-16T15:18:12Z'),
    (125, 'Imperial Oil', '2026-06-11T19:32:24Z'),
    (127, 'Imperial Oil', '2026-08-18T16:23:23Z'),
    (131, 'Marathon Petroleum', '2026-01-22T09:07:26Z'),
    (132, 'Marathon Petroleum', '2026-03-16T21:20:30Z'),
    (136, 'Marathon Petroleum', '2026-07-23T10:13:13Z'),
    (151, 'PBF Energy', '2025-09-11T01:20:50Z'),
    (152, 'PBF Energy', '2025-10-30T16:23:53Z'),
    (153, 'PBF Energy', '2026-01-27T01:04:53Z'),
    (155, 'PBF Energy', '2026-05-08T18:44:07Z'),
    (163, 'Petrobras', '2025-12-17T19:12:43Z'),
    (164, 'Petrobras', '2026-01-16T08:12:51Z'),
    (172, 'Phillips 66', '2025-10-31T03:59:49Z'),
    (177, 'Phillips 66', '2026-05-18T13:17:07Z'),
    (179, 'Phillips 66', '2026-07-26T20:45:54Z'),
    (181, 'Phillips 66', '2026-10-14T08:07:13Z'),
    (184, 'Shell', '2025-11-15T18:57:03Z'),
    (189, 'Shell', '2026-04-21T08:23:28Z'),
    (192, 'Shell', '2026-07-21T13:17:27Z'),
    (194, 'Shell', '2026-09-16T22:46:43Z'),
    (196, 'Suncor Energy', '2025-11-20T15:52:50Z'),
    (197, 'Suncor Energy', '2026-03-13T18:56:23Z'),
    (198, 'Suncor Energy', '2026-05-11T19:16:28Z'),
    (210, 'TotalEnergies', '2026-06-27T14:41:09Z'),
    (215, 'Valero', '2025-09-22T01:44:55Z'),
    (216, 'Valero', '2026-01-06T19:33:07Z'),
    (217, 'Valero', '2026-02-13T22:01:46Z'),
    (218, 'Valero', '2026-03-24T00:28:53Z'),
    (228, 'Woodside', '2026-07-31T06:37:44Z'),
    (229, 'Woodside', '2026-09-25T08:16:42Z')]

def parse(raw):
    rows = []
    for it in (raw or {}).get('data', []) or []:
        meta = (it.get('newsItem') or {}).get('itemMeta') or {}
        t = meta.get('title') or [{}]
        rows.append(dict(storyId=it.get('storyId'), headline=t[0].get('$') if isinstance(t, list) and t else None,
                         versionCreated=(meta.get('versionCreated') or {}).get('$')))
    return pd.DataFrame(rows, columns=['storyId', 'headline', 'versionCreated'])

def fetch(q, s, e):
    last = None
    for attempt in range(3):
        try:
            r = ER.Definition(url='/data/news/v1/headlines', method=ER.RequestMethod.GET,
                              query_parameters={'query': q, 'limit': 100, 'dateFrom': s, 'dateTo': e}).get_data()
            if r.is_success: return parse(r.data.raw), None
            last = str(r.errors)[:100]
        except Exception as err:
            last = str(err)[:100]
        time.sleep(2 + 3 * attempt)
    return None, last

# ---- 1. all English headlines in the 10 days before each relevant event (no keyword filter) ----
prior, plog = [], []
for n, (eid, firm, ts) in enumerate(EVENTS):
    q = '(' + ' OR '.join('R:' + r for r in FIRMS[firm]) + ') AND Language:LEN'
    t = pd.Timestamp(ts)
    for d in pd.date_range((t - pd.Timedelta(days=10)).normalize(), t.normalize()):
        s = d.strftime('%Y-%m-%dT00:00:00Z')
        e = (t.strftime('%Y-%m-%dT%H:%M:%SZ') if d.normalize() == t.normalize() else d.strftime('%Y-%m-%dT23:59:59Z'))
        h, err = fetch(q, s, e)
        plog.append(dict(event_id=eid, firm=firm, day=str(d.date()), n=len(h) if h is not None else -1, capped=h is not None and len(h) >= 100, error=err))
        if h is not None and len(h):
            h = h.copy(); h['event_id'] = eid; h['firm'] = firm; prior.append(h)
        time.sleep(0.2)
    if (n + 1) % 10 == 0: print(f'prior news: {n+1}/{len(EVENTS)} events')
pd.concat(prior).to_csv('prior_news.csv', index=False); pd.DataFrame(plog).to_csv('prior_news_log.csv', index=False)
L = pd.DataFrame(plog); print('PRIOR NEWS DONE:', int(L.n[L.n > 0].sum()), 'headlines,', int((L.n < 0).sum()), 'failed,', int(L.capped.sum()), 'capped days')

# ---- 2. earnings / results dates ----
rics = sorted({r for v in FIRMS.values() for r in v})
ok = None
for fields, params in [(['TR.EPSActReportDate'], {'SDate': '2025-01-01', 'EDate': '2026-11-25', 'Frq': 'FQ'}),
                       (['TR.EventStartDate', 'TR.EventType'], {'SDate': '2025-01-01', 'EDate': '2026-11-25', 'EventType': 'RES'}),
                       (['TR.EventStartDate', 'TR.EventType'], {'SDate': '2025-01-01', 'EDate': '2026-12-31', 'EventType': 'ALL'})]:
    try:
        df = ld.get_data(rics, fields=fields, parameters=params)
        if df is not None and len(df.dropna()) > 20:
            df.to_csv('earnings_dates.csv', index=False); ok = fields; break
    except Exception as err:
        print('earnings try failed:', fields, str(err)[:80])
print('EARNINGS:', 'saved with ' + str(ok) if ok else 'NOT FOUND - tell me')

# ---- 3. daily EUR/USD and TotalEnergies NYSE line (for currency check) ----
fx = ld.get_history('EUR=', interval='daily', start='2024-06-01', end='2026-11-25')
fx.to_csv('eurusd_daily.csv'); print('FX DONE:', fx.shape, list(fx.columns)[:6])

# ---- download links ----
from IPython.display import HTML, display
import base64
for f in ['prior_news.csv', 'prior_news_log.csv', 'earnings_dates.csv', 'eurusd_daily.csv']:
    try:
        b64 = base64.b64encode(open(f, 'rb').read()).decode()
        display(HTML(f'<a download="{f}" href="data:text/csv;base64,{b64}" style="font-size:16px;color:#4ea1ff">Download {f}</a>'))
    except Exception:
        print('missing', f)
