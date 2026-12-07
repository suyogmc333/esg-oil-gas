"""News event study, revised after a methods review (rules in PLAN_frozen.md, 'Revisions agreed 26 Nov 2026'). Suyog MC.
Runs event_study.py to build the events, then:
  - XLE-adjusted and market-model (own XLE beta, days -250 to -30) returns
  - main inference: one common circular shift of ALL event dates (keeps spacing and same-day clustering), percentile intervals
  - secondary: independent random dates (as before), percentile intervals
  - short sales charged 0.25% each way plus 1% a year borrowing
  - subsets: all, severe, relevant (first labels), and the checks listed in the plan
Optional inputs in D: earnings_dates.csv, prior_flags.csv, labels_suyog.csv, eurusd_daily.csv"""
import sys, io, contextlib, numpy as np, pandas as pd, pickle, re
D = sys.argv[1] if len(sys.argv) > 1 else './in/'
OUT = sys.argv[2] if len(sys.argv) > 2 else './'
sys.argv = ['event_study.py', D, OUT]
with contextlib.redirect_stdout(io.StringIO()):
    exec(open('./event_study.py').read())
E = E.reset_index(drop=True); E['id'] = range(len(E))
rng2 = np.random.default_rng(20261127)
BORROW = 0.01
HS = [5, 20, 60]

# ---------- optional: TotalEnergies in USD (Paris returns x EUR/USD) ----------
USD_TTE = False
try:
    fx = pd.read_csv(D + 'eurusd_daily.csv', index_col=0); fx.index = pd.to_datetime(fx.index).tz_localize(None).normalize()
    col = [c for c in ['EURCL_BID', 'BID', 'MID_PRICE'] if c in fx.columns][0]   # European close, to match the Paris close
    fxr = pd.to_numeric(fx[col], errors='coerce').dropna().pct_change()
    RET['TTEF.PA.USD'] = ((1 + RET['TTEF.PA']) * (1 + fxr.reindex(RET.index)) - 1).where(RET['TTEF.PA'].notna())
    USD_TTE = True
except Exception as err:
    print('EUR/USD not available yet:', str(err)[:60])


# ---------- optional: S&P 500 daily total return for the two-factor check ----------
SPY = None
try:
    sp = pd.read_csv(D + 'spy_daily.csv', index_col=0); sp.index = pd.to_datetime(sp.index).tz_localize(None).normalize()
    SPY = pd.to_numeric(sp.iloc[:, 0], errors='coerce') / 100
    if SPY.notna().sum() < 300: raise ValueError('too few SPY rows')
except Exception as err:
    try:
        lv = pd.read_csv(D + 'spxtr_daily.csv', index_col=0); lv.index = pd.to_datetime(lv.index).tz_localize(None).normalize()
        SPY = pd.to_numeric(lv.iloc[:, 0], errors='coerce').pct_change()
    except Exception:
        SPY = None; print('S&P 500 data not available:', str(err)[:60])


# ---------- per-listing arrays on that listing's trading days (intersected with XLE days) ----------
def arrays(ric):
    r = RET[ric]; days = r.dropna().index; days = days[days.isin(xle.index)]
    rs, rx = r.reindex(days).values, xle.reindex(days).values; n = len(days)
    A = {'days': days}
    car = np.full(n, np.nan); car[:-1] = (rs[:-1] - rx[:-1]) + (rs[1:] - rx[1:]); A['carA_xle'] = car
    a = np.full(n, np.nan); b = np.full(n, np.nan)
    for i in range(250, n):
        y, x = rs[i - 250:i - 29], rx[i - 250:i - 29]; ok = ~np.isnan(y) & ~np.isnan(x)
        if ok.sum() >= 120: b[i], a[i] = np.polyfit(x[ok], y[ok], 1)
    mm = np.full(n, np.nan); mm[:-1] = (rs[:-1] - a[:-1] - b[:-1] * rx[:-1]) + (rs[1:] - a[:-1] - b[:-1] * rx[1:]); A['carA_mm'] = mm
    ls, lx = np.r_[0, np.cumsum(np.log1p(rs))], np.r_[0, np.cumsum(np.log1p(rx))]
    for h in HS:
        for lag, tag in [(0, 'same'), (1, 'next')]:
            v = np.full(n, np.nan); vm = np.full(n, np.nan)
            for i in range(n):
                ie = i + lag
                if ie + h < n:
                    gs = np.exp(ls[ie + h + 1] - ls[ie + 1]); gx = np.exp(lx[ie + h + 1] - lx[ie + 1])
                    v[i] = gs - gx
                    if not np.isnan(b[i]): vm[i] = gs - np.prod(1 + a[i] + b[i] * rx[ie + 1:ie + h + 1])
            A[f'bhar{h}_xle_{tag}'] = v; A[f'bhar{h}_mm_{tag}'] = vm
    if SPY is not None:                       # two-factor: XLE and S&P 500, estimated over days -250 to -30
        rm = SPY.reindex(days).values; co = np.full((n, 3), np.nan)
        for i in range(250, n):
            y, x1, x2 = rs[i - 250:i - 29], rx[i - 250:i - 29], rm[i - 250:i - 29]; ok = ~np.isnan(y) & ~np.isnan(x1) & ~np.isnan(x2)
            if ok.sum() >= 120: co[i] = np.linalg.lstsq(np.c_[np.ones(ok.sum()), x1[ok], x2[ok]], y[ok], rcond=None)[0]
        pred = lambda i, j: co[i, 0] + co[i, 1] * rx[j] + co[i, 2] * rm[j]
        c2 = np.full(n, np.nan)
        for i in range(n - 1): c2[i] = (rs[i] - pred(i, i)) + (rs[i + 1] - pred(i, i + 1))
        A['carA_2f'] = c2
        for lag, tag in [(0, 'same'), (1, 'next')]:
            v2 = np.full(n, np.nan)
            for i in range(n):
                ie = i + lag
                if ie + 20 < n and not np.isnan(co[i, 0]):
                    seg = range(ie + 1, ie + 21)
                    v2[i] = np.prod(1 + rs[ie + 1:ie + 21]) - np.prod([1 + pred(i, j) for j in seg])
            A[f'bhar20_2f_{tag}'] = v2
    return A


ARR = {ric: arrays(ric) for ric in set(E.ric) | ({'TTEF.PA.USD'} if USD_TTE else set())}
MEAS = ['carA_xle', 'carA_mm'] + [f'bhar{h}_{k}' for h in HS for k in ['xle', 'mm']] + (['carA_2f', 'bhar20_2f'] if SPY is not None else [])


def value(ric, i, same, m):
    A = ARR[ric]
    if i < 0 or i >= len(A['days']): return np.nan
    return A[m][i] if m.startswith('car') else A[f'{m}_{"same" if same else "next"}'][i]


def event_values(sub):
    return pd.DataFrame({m: [value(e.ric, e.i0, e.same_day_entry, m) for e in sub.itertuples()] for m in MEAS}, index=sub.index)


CAL = xle.index[(xle.index >= E.day0.min()) & (xle.index <= END_EVENTS)]


def shift_dist(sub, m):
    """Mean of measure m when every event date is moved by the same k trading days (circular within the event span)."""
    pos = CAL.searchsorted(sub.day0.values); out = []
    for k in range(1, len(CAL)):
        vals = []
        for e, p in zip(sub.itertuples(), pos):
            d = CAL[(p + k) % len(CAL)]; i = ARR[e.ric]['days'].searchsorted(d)
            vals.append(value(e.ric, i, e.same_day_entry, m))
        out.append(np.nanmean(vals))
    return np.array(out)


def indep_dist(sub, m, n_sets=1000):
    pools = []
    for f, g in sub.groupby('firm'):
        A = ARR[g.ric.iloc[0]]; lo = max(251, A['days'].searchsorted(E.day0.min())); hi = A['days'].searchsorted(END_EVENTS)
        key = m if m.startswith('car') else f'{m}_next'
        pools.append((A[key][lo:hi], len(g)))
    return np.array([np.nanmean(np.concatenate([rng2.choice(v, k) for v, k in pools])) for _ in range(n_sets)])


def compare(obs, dist):
    c = dist - dist.mean(); d = obs - dist.mean()
    return dict(event=100 * obs, random=100 * dist.mean(), excess=100 * d, lo95=100 * (d - np.nanpercentile(c, 97.5)),
                hi95=100 * (d - np.nanpercentile(c, 2.5)),
                # equal-tailed p-value from the same distribution as the percentile interval, so p < 0.05 exactly when the interval excludes 0
                p=float(min(1.0, 2 * min((np.sum(c >= d) + 1) / (len(c) + 1), (np.sum(c <= d) + 1) / (len(c) + 1)))), n_draws=len(c))


def run_subset(label, sub, measures=('carA_xle', 'bhar5_xle', 'bhar20_xle', 'bhar60_xle', 'carA_mm', 'bhar20_mm'), with_indep=True):
    V = event_values(sub); rows = []
    for m in measures:
        obs = np.nanmean(V[m]); n = int(V[m].notna().sum())
        r = compare(obs, shift_dist(sub, m)); r.update(subset=label, measure=m, events=n, firms=sub.firm.nunique(), method='common shift')
        rows.append(r)
        if with_indep:
            r2 = compare(obs, indep_dist(sub, m)); r2.update(subset=label, measure=m, events=n, firms=sub.firm.nunique(), method='independent dates')
            rows.append(r2)
    # short at the first executable close, buy back after 20 days: costs 0.25% each way plus 1% a year borrowing
    sh = -V['bhar20_xle'] - 2 * COST - BORROW * 20 / 252
    rows.append(dict(subset=label, measure='short20_net', method='raw, net of costs and borrowing', event=100 * np.nanmean(sh), events=int(sh.notna().sum())))
    return rows


subsets = [('All keyword events', E), ('Severe keywords', E[E.severe]), ('Relevant (first labels)', E[E.relevant == 1]),
           ('All, excluding TotalEnergies', E[E.firm != 'TotalEnergies']), ('Relevant, excluding TotalEnergies', E[(E.relevant == 1) & (E.firm != 'TotalEnergies')])]
if USD_TTE:
    EU = E.copy(); EU.loc[EU.firm == 'TotalEnergies', 'ric'] = 'TTEF.PA.USD'; subsets.append(('All, TotalEnergies in USD', EU))
# earnings overlap
try:
    ed = pd.read_csv(D + 'earnings_dates.csv'); dc = [c for c in ed.columns if 'Date' in c][0]; ic = ed.columns[0]
    ed['d'] = pd.to_datetime(ed[dc], errors='coerce').dt.tz_localize(None).dt.normalize(); ed = ed.dropna(subset=['d'])
    ric2firm = {r: f for f, rs in FIRMS.items() for r in rs}; ed['firm'] = ed[ic].map(ric2firm)
    near = []
    for e in E.itertuples():
        days = ARR[e.ric]['days']; ds = ed.loc[ed.firm == e.firm, 'd']
        idx = days.searchsorted(ds.values); near.append(bool(np.any(np.abs(idx - e.i0) <= 2)) if len(ds) else False)
    E['near_earnings'] = near
    subsets += [('All, excluding earnings +/-2 days', E[~E.near_earnings]), ('Relevant, excluding earnings +/-2 days', E[(E.relevant == 1) & ~E.near_earnings])]
    print('events near earnings:', int(E.near_earnings.sum()), 'of', len(E), '; relevant:', int(E[E.relevant == 1].near_earnings.sum()))
except FileNotFoundError:
    print('earnings dates not available yet')
try:
    pf = pd.read_csv(D + 'prior_flags.csv'); E['prior_coverage'] = E.id.isin(pf.loc[pf.prior_coverage == 1, 'event_id'])
    subsets.append(('Relevant, excluding earlier coverage', E[(E.relevant == 1) & ~E.prior_coverage]))
    if 'near_earnings' in E:
        subsets.append(('Relevant, first reports away from earnings (cleanest)', E[(E.relevant == 1) & ~E.prior_coverage & ~E.near_earnings]))
except FileNotFoundError:
    pass
try:
    lab = pd.read_csv(D + 'labels_suyog.csv'); E['label2'] = E.id.map(lab.set_index('id').label)
    subsets += [('Relevant (second labeller)', E[E.label2 == 1]), ('Relevant (both labellers)', E[(E.label2 == 1) & (E.relevant == 1)])]
except FileNotFoundError:
    pass

rows = []
for lab_, sub in subsets:
    full = lab_ in ('All keyword events', 'Severe keywords', 'Relevant (first labels)')
    rows += run_subset(lab_, sub, with_indep=full) if full else run_subset(lab_, sub, measures=('carA_xle', 'bhar20_xle'), with_indep=False)
if SPY is not None:
    for lab_, sub in subsets:
        if lab_ in ('All keyword events', 'Relevant (first labels)', 'Relevant (both labellers)'):
            rows += [r for r in run_subset(lab_, sub, measures=('carA_2f', 'bhar20_2f'), with_indep=False) if r['measure'] != 'short20_net']
RES = pd.DataFrame(rows)
from statsmodels.stats.multitest import multipletests
main = (RES.subset == 'All keyword events') & (RES.method == 'common shift') & RES.measure.isin(['carA_xle', 'bhar20_xle'])
RES['p_holm'] = np.nan; RES.loc[main, 'p_holm'] = multipletests(RES.loc[main, 'p'], method='holm')[1]
pd.set_option('display.width', 250); pd.set_option('display.max_rows', 200)
print(RES[['subset', 'measure', 'method', 'events', 'event', 'random', 'excess', 'lo95', 'hi95', 'p', 'p_holm', 'n_draws']].round(3).to_string(index=False))
pickle.dump(dict(RES=RES, E=E), open(OUT + 'event_results_v2.pkl', 'wb')); RES.to_csv(OUT + 'event_results_v2.csv', index=False)
