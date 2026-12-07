"""News-based ESG event study (LSEG headlines). Suyog MC, 26 Nov 2026. Follows news_event/PLAN_frozen.md.
Inputs (from LSEG Workspace CodeBook): news_raw.csv, news_log.csv, daily_returns.csv (TR.TotalReturn, % per day).
Test A: did the stock react?  CAR vs XLE from the close of day -1 to the close of day +1 (not tradable).
Test B: could an investor still benefit?  Buy-and-hold return vs XLE from the first executable close to 20 trading days later,
        net of 0.25% each way; benefit to a seller/short = -(BHAR) - 0.5%.
Inference: mean with standard errors clustered by event date; placebo with 1,000 random-date sets; Holm across A and B."""
import sys, re, numpy as np, pandas as pd, statsmodels.api as sm, pickle
from statsmodels.stats.multitest import multipletests
D = sys.argv[1] if len(sys.argv) > 1 else './'
OUT = sys.argv[2] if len(sys.argv) > 2 else D
rng = np.random.default_rng(20261126)
WORDS = ['spill', 'leak', 'explosion', 'blast', 'fire', 'fatal', 'killed', 'death', 'injured', 'lawsuit', 'sued', 'sues', 'fine', 'fined',
         'penalty', 'settlement', 'protest', 'pollution', 'contamination', 'emissions', 'flaring', 'methane', 'investigation', 'probe',
         'bribery', 'corruption', 'fraud', 'sanction']
SEVERE = ['spill', 'leak', 'explosion', 'blast', 'fatal', 'killed', 'death', 'injured']
RX = re.compile(r'\b(' + '|'.join(WORDS) + r')\b', re.I); RXS = re.compile(r'\b(' + '|'.join(SEVERE) + r')\b', re.I)
FIRMS = {'Exxon Mobil': ['XOM.N'], 'Chevron': ['CVX.N'], 'Shell': ['SHEL.N', 'SHEL.L'], 'BP': ['BP.N', 'BP.L'],
         'TotalEnergies': ['TTE.N', 'TTEF.PA'], 'Eni': ['E.N', 'ENI.MI'], 'Equinor': ['EQNR.N', 'EQNR.OL'], 'Petrobras': ['PBR.N', 'PETR4.SA'],
         'Ecopetrol': ['EC.N', 'ECOPETROL.CN'], 'YPF': ['YPF.N'], 'Suncor Energy': ['SU.N', 'SU.TO'], 'Cenovus Energy': ['CVE.N', 'CVE.TO'],
         'Imperial Oil': ['IMO.A', 'IMO.TO'], 'ConocoPhillips': ['COP.N'], 'EOG Resources': ['EOG.N'], 'Occidental': ['OXY.N'],
         'Devon Energy': ['DVN.N'], 'Diamondback': ['FANG.OQ'], 'APA Corp': ['APA.OQ'], 'Coterra': ['CTRA.N'], 'Ovintiv': ['OVV.N'],
         'Murphy Oil': ['MUR.N'], 'Canadian Natural': ['CNQ.N', 'CNQ.TO'], 'Woodside': ['WDS.N', 'WDS.AX'], 'Hess': ['HES.N'],
         'EQT': ['EQT.N'], 'Antero Resources': ['AR.N'], 'Marathon Petroleum': ['MPC.N'], 'Valero': ['VLO.N'], 'Phillips 66': ['PSX.N'],
         'HF Sinclair': ['DINO.N'], 'PBF Energy': ['PBF.N']}           # US listing first (preferred), home listing as fallback
CLOSE = {'N': ('America/New_York', '16:00'), 'OQ': ('America/New_York', '16:00'), 'A': ('America/New_York', '16:00'),
         'TO': ('America/Toronto', '16:00'), 'L': ('Europe/London', '16:30'), 'PA': ('Europe/Paris', '17:30'), 'MI': ('Europe/Rome', '17:30'),
         'OL': ('Europe/Oslo', '16:20'), 'SA': ('America/Sao_Paulo', '17:00'), 'CN': ('America/Bogota', '15:55'), 'AX': ('Australia/Sydney', '16:00')}
END_EVENTS = pd.Timestamp('2026-10-31'); COST = 0.0025; H_MAIN = 20; GAP = 20

# ---------------- returns ----------------
RET = pd.read_csv(D + 'daily_returns.csv', index_col=0); RET.index = pd.to_datetime(RET.index).tz_localize(None).normalize()
RET = RET.apply(pd.to_numeric, errors='coerce') / 100
xle = RET['XLE'].dropna()
use = {}
for f, rics in FIRMS.items():
    for r in rics:
        if r not in RET: continue
        v = RET[r].dropna()
        if len(v) and v.index[0] <= pd.Timestamp('2024-07-01') and v.index[-1] >= pd.Timestamp('2025-09-01'):
            use[f] = r; break        # first listing (US preferred) with a full year of history before the news starts
print('listing used:', use); print('no usable returns:', [f for f in FIRMS if f not in use])

# ---------------- news -> events ----------------
N = pd.read_csv(D + 'news_raw.csv')
tcol = [c for c in N.columns if c.lower() in ('versioncreated', 'date', 'timestamp')][0]
N['ts'] = pd.to_datetime(N[tcol], utc=True, errors='coerce')
N = N.dropna(subset=['ts', 'headline'])
N = N.drop_duplicates(subset=['firm', 'storyId'] if 'storyId' in N else ['firm', 'headline', 'ts'])
N['kw'] = N.headline.str.findall(RX).map(lambda l: ','.join(sorted({w.lower() for w in l})))
n_raw = len(N); N = N[N.kw != '']                    # the plan requires the word in the headline itself
N['severe'] = N.headline.map(lambda h: bool(RXS.search(h)))
N = N[N.ts.dt.tz_convert('America/New_York').dt.tz_localize(None) <= END_EVENTS + pd.Timedelta(days=1)]
LOG = pd.read_csv(D + 'news_log.csv') if __import__('os').path.exists(D + 'news_log.csv') else None

ev = []
for f, g in N.sort_values('ts').groupby('firm'):
    if f not in use: continue
    ric = use[f]; tz, cl = CLOSE[ric.split('.')[-1]]
    days = RET[ric].dropna().index; days = days[days.isin(xle.index)]
    last0 = -10 ** 9
    for _, row in g.iterrows():
        loc = row.ts.tz_convert(tz).tz_localize(None)
        d = loc.normalize(); close_t = d + pd.Timedelta(cl + ':00')
        i0 = days.searchsorted(d) if loc <= close_t else days.searchsorted(d + pd.Timedelta(days=1))
        if i0 >= len(days) or i0 < 251: continue
        if days[i0] == d and loc > close_t: i0 += 1          # (safety; searchsorted above already handles it)
        same_day_ok = days[i0] == d and loc <= close_t - pd.Timedelta(minutes=30)
        ie = i0 if same_day_ok else i0 + 1                     # first executable close
        if i0 - last0 < GAP: continue                          # clustering: first headline in any 20-trading-day span
        last0 = i0
        ev.append(dict(firm=f, ric=ric, ts_utc=row.ts, day0=days[i0], i0=i0, ie=ie, entry_day=days[ie] if ie < len(days) else pd.NaT,
                       same_day_entry=same_day_ok, headline=row.headline, kw=row.kw, severe=bool(row.severe)))
E = pd.DataFrame(ev)
print(f'headlines downloaded {n_raw}; with a plan keyword in the headline {len(N)}; events after clustering {len(E)}; firms {E.firm.nunique()}')


def car_row(e):
    r = RET[e.ric]; days = r.dropna().index; days = days[days.isin(xle.index)]
    rs, rx = r.reindex(days), xle.reindex(days)
    est = slice(e.i0 - 250, e.i0 - 29)
    y, x = rs.iloc[est], rx.iloc[est]; ok = y.notna() & x.notna()
    a, b = (np.polyfit(x[ok], y[ok], 1)[::-1] if ok.sum() >= 120 else (np.nan, np.nan))
    out = {}
    w = slice(e.i0, e.i0 + 2)                                  # days 0 and +1 = close of -1 to close of +1
    if e.i0 + 1 < len(days):
        out['carA_xle'] = float((rs.iloc[w] - rx.iloc[w]).sum()); out['carA_mm'] = float((rs.iloc[w] - a - b * rx.iloc[w]).sum())
        out['ar_day0'] = float(rs.iloc[e.i0] - rx.iloc[e.i0])
    for h in [5, 20, 60]:
        if e.ie + h < len(days):
            seg = slice(e.ie + 1, e.ie + h + 1)                 # returns earned after buying at the entry close
            bh = np.prod(1 + rs.iloc[seg]) - np.prod(1 + rx.iloc[seg])
            bm = np.prod(1 + rs.iloc[seg]) - np.prod(1 + a + b * rx.iloc[seg])
            out[f'bhar{h}_xle'] = float(bh); out[f'bhar{h}_mm'] = float(bm)
            out[f'short{h}_net'] = float(-bh - 2 * COST)        # sell/short at entry, buy back after h days, both legs costed
    out['beta'] = b
    return pd.Series(out)


E = pd.concat([E, E.apply(car_row, axis=1)], axis=1)


def clus(y, dates):
    ok = y.notna(); y, dates = y[ok], dates[ok]
    m = sm.OLS(y.values, np.ones(len(y))).fit(cov_type='cluster', cov_kwds={'groups': pd.factorize(dates)[0]})
    mm = sm.OLS(y.values, np.ones(len(y))).fit(cov_type='cluster', cov_kwds={'groups': pd.factorize(pd.to_datetime(dates).dt.to_period('M'))[0]})
    return dict(mean=100 * m.params[0], lo95=100 * m.conf_int()[0][0], hi95=100 * m.conf_int()[0][1], p=m.pvalues[0], n=int(ok.sum()),
                p_month_cluster=mm.pvalues[0], share_negative=float((y < 0).mean()))


# placebo: same firms, same number of events per firm, random day-0 dates with enough data around them
def placebo(col, sub, n_sets=1000):
    """Random day 0 (entry at the next close), drawn from each firm's days with full windows; vectorised."""
    pools = []
    for f, g in sub.groupby('firm'):
        r = RET[g.ric.iloc[0]]; days = r.dropna().index; days = days[days.isin(xle.index)]
        rs, rx = r.reindex(days).values, xle.reindex(days).values
        last = min(len(days) - 62, days.searchsorted(END_EVENTS))
        first = max(251, days.searchsorted(E.day0.min()))          # same calendar span as the real events
        idx = np.arange(first, last)
        if col == 'carA_xle':
            v = (rs[idx] - rx[idx]) + (rs[idx + 1] - rx[idx + 1])
        else:
            h = int(re.findall(r'\d+', col)[0]); cs, cx = np.log1p(rs), np.log1p(rx)
            S, X = np.r_[0, np.cumsum(cs)], np.r_[0, np.cumsum(cx)]
            ie = idx + 1
            v = np.exp(S[ie + h + 1] - S[ie + 1]) - np.exp(X[ie + h + 1] - X[ie + 1])
        pools.append((v, len(g)))
    return np.array([np.nanmean(np.concatenate([rng.choice(v, k) for v, k in pools])) for _ in range(n_sets)])


PL = {}
def vs_random(col, sub):
    """Event mean minus the mean on random dates (same firms, same span); interval and p from the placebo spread."""
    pl = placebo(col, sub, 1000); obs = sub[col].mean(); d = obs - pl.mean(); sd = pl.std()
    p = float((np.sum(np.abs(pl - pl.mean()) >= abs(d)) + 1) / (len(pl) + 1))
    return dict(event_mean=100 * obs, random_mean=100 * pl.mean(), excess=100 * d, ex_lo95=100 * (d - 1.96 * sd), ex_hi95=100 * (d + 1.96 * sd), p_placebo=p)


rows = []
tests = [('A', 'Reaction: close of day -1 to close of day +1, vs XLE', 'carA_xle', E),
         ('B', f'After the news: {H_MAIN} days from the first executable close, vs XLE (gross)', f'bhar{H_MAIN}_xle', E)]
for code, lab, col, sub in tests:
    r = vs_random(col, sub); r.update(clus(sub[col], sub.day0)); r.update(test=code, label=lab); rows.append(r)
MAIN = pd.DataFrame(rows); MAIN['p_holm'] = multipletests(MAIN.p_placebo, method='holm')[1]
b = MAIN.iloc[1]
nb = dict(label=f'Sell/short at the first executable close, hold {H_MAIN} days, net of 0.5% round trip',
          raw_net=-b.event_mean - 200 * COST, beyond_random_short=-b.excess - 200 * COST, lo95=-b.ex_hi95 - 200 * COST, hi95=-b.ex_lo95 - 200 * COST)
sec = []
for lab, col, sub in [('Event day only, vs XLE', 'ar_day0', E), ('Reaction, market model (XLE beta)', 'carA_mm', E),
                      ('After the news, 5 days, vs XLE', 'bhar5_xle', E), ('After the news, 60 days, vs XLE', 'bhar60_xle', E),
                      (f'After the news, {H_MAIN} days, market model', f'bhar{H_MAIN}_mm', E),
                      ('Severe subset: reaction, vs XLE', 'carA_xle', E[E.severe]), (f'Severe subset: {H_MAIN} days after, vs XLE', f'bhar{H_MAIN}_xle', E[E.severe]),
                      ('Same-day entry possible: reaction', 'carA_xle', E[E.same_day_entry]), ('Next-day entry: reaction', 'carA_xle', E[~E.same_day_entry])]:
    if len(sub) >= 10:
        r = clus(sub[col], sub.day0); r.update(label=lab)
        if col in ('carA_xle', 'bhar5_xle', 'bhar60_xle', f'bhar{H_MAIN}_xle'): r.update(vs_random(col, sub))
        sec.append(r)
SEC = pd.DataFrame(sec)
pd.set_option('display.width', 250); pd.set_option('display.max_colwidth', 110)
print(MAIN.round(4).to_string(index=False)); print(pd.Series(nb).to_string()); print(SEC.round(4).to_string(index=False))
info = dict(n_raw=n_raw, n_kw=len(N), n_events=len(E), n_firms=E.firm.nunique(), first=str(E.day0.min().date()), last=str(E.day0.max().date()),
            events_per_firm=E.firm.value_counts().to_dict(), kw_counts=E.kw.str.split(',').explode().value_counts().to_dict(),
            severe=int(E.severe.sum()), same_day=int(E.same_day_entry.sum()))
if LOG is not None:
    ok = LOG[LOG.n > 0]; info['first_month_with_news'] = str(ok.start.min()); info['failed_calls'] = int((LOG.n < 0).sum()); info['capped_days'] = int(LOG.get('capped', pd.Series(False)).astype(bool).sum())
print(info)
E.to_csv(OUT + 'events.csv', index=False)
pickle.dump(dict(MAIN=MAIN, NB=nb, SEC=SEC, E=E, info=info), open(OUT + 'event_results.pkl', 'wb'))

# ---------------- exploratory: relevance-screened events (labels from headline text only; see plan) ----------------
try:
    REL = pd.read_csv(D + 'relevance.csv')
except FileNotFoundError:
    REL = None
if REL is not None:
    E['relevant'] = REL.set_index('id').relevant.reindex(range(len(E))).values
    S = E[E.relevant == 1]
    rr = []
    for lab, col in [('Reaction: day -1 to +1, vs XLE', 'carA_xle'), ('Event day only, vs XLE', 'ar_day0'),
                     ('After the news, 5 days', 'bhar5_xle'), (f'After the news, {H_MAIN} days', f'bhar{H_MAIN}_xle'),
                     ('After the news, 60 days', 'bhar60_xle')]:
        r = clus(S[col], S.day0); r.update(label=lab)
        if col != 'ar_day0': r.update(vs_random(col, S))
        rr.append(r)
    RELT = pd.DataFrame(rr)
    b = RELT.iloc[3]
    rel_short = dict(raw_net=-b.event_mean - 200 * COST, beyond_random=-b.excess - 200 * COST, lo95=-b.ex_hi95 - 200 * COST, hi95=-b.ex_lo95 - 200 * COST)
    print('\nRELEVANT events:', len(S), 'firms', S.firm.nunique()); print(RELT.round(4).to_string(index=False)); print('short after relevant news:', {k: round(v, 3) for k, v in rel_short.items()})
    R_ = pickle.load(open(OUT + 'event_results.pkl', 'rb')); R_.update(E=E, RELT=RELT, rel_short=rel_short)
    pickle.dump(R_, open(OUT + 'event_results.pkl', 'wb')); E.to_csv(OUT + 'events.csv', index=False)
