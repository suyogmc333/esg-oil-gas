"""Step 4: the same test with a second provider, LSEG (Section 5.1, Appendix Tables A6 and A7).

LSEG fiscal-year scores (ESG Score, ESG Controversies Score, ESG Combined Score) are used from the seventh
month after the fiscal year ends. Controversies: 'clean' = score of 100, 'flagged' = below 100.
Input: data/raw/lseg_esg_33.csv (see lseg_download_scores.py). Produces output/tableA6_lseg_portfolios.csv,
output/tableA7_lseg_checks.csv
"""
import numpy as np
import pandas as pd
from config import OUT, MIN_FIRMS, RAW
from lib import load, run, eligible, perf, nw_mean, adjusted_returns

P = load()
M, rf = P['months'], P['rf']
d = pd.read_csv(RAW / 'lseg_esg_33.csv')
d['fye'] = pd.to_datetime(d.Date).dt.to_period('M')
IDX = pd.period_range('2018-01', M[-1], freq='M')


def known(col):
    """Score known at the end of month m: latest fiscal year whose year-end is at least six months earlier,
    so it is first used in the seventh month after the fiscal year-end."""
    out = pd.DataFrame(index=IDX, columns=sorted(d.company.unique()), dtype=float)
    for f, g in d.dropna(subset=[col]).sort_values('fye').groupby('company'):
        for m in IDX:
            ok = g[g.fye + 6 <= m]
            if len(ok): out.at[m, f] = ok[col].iloc[-1]
    return out


C, S, K = known('ESG Controversies Score'), known('ESG Score'), known('ESG Combined Score')


def sel(score, rule):
    def f(t):
        e = eligible(P, t, score)
        return rule(score.loc[t - 1, e]) if len(e) >= MIN_FIRMS else None
    return f


hi = lambda s: list(s[s > s.median()].index)
lo = lambda s: list(s[~(s > s.median())].index)
ports = {'Clean: score of 100': (C, lambda s: list(s[s >= 100].index)), 'Flagged: score below 100': (C, lambda s: list(s[s < 100].index)),
         'Same companies, no screen': (C, lambda s: list(s.index)),
         'ESG Score: high half': (S, hi), 'ESG Score: low half': (S, lo), 'Combined Score: high half': (K, hi), 'Combined Score: low half': (K, lo)}
res = {k: run(P, M, sel(*v)) for k, v in ports.items()}
U = res['Same companies, no screen'].net
rows = []
for k, v in res.items():
    p = perf(v.net, rf)
    row = dict(portfolio=k, firms_avg=round(v.n.mean()), end_value=round(p['end_value'], 2), annual_return_pct=round(100 * p['cagr'], 1),
               worst_fall_pct=round(100 * p['max_dd'], 1))
    if k != 'Same companies, no screen':
        r = nw_mean(v.net - U); row['vs_unscreened'] = f"{100*r['mean']:+.1f} ({100*r['lo']:+.1f}, {100*r['hi']:+.1f})"
    rows.append(row)
pd.DataFrame(rows).to_csv(OUT / 'tableA6_lseg_portfolios.csv', index=False)

# Table A7: clean minus flagged before costs, before and after the XLE beta adjustment; overlap with Bloomberg
f_adj = OUT.parent / 'data' / 'clean' / 'adjusted_returns.pkl'
adj = pd.read_pickle(f_adj) if f_adj.exists() else adjusted_returns(P)[0]
gross = P['ret'].reindex(M)
chk = []
for lab, vals in [('Clean minus flagged, before adjustment', gross), ('Clean minus flagged, after XLE beta adjustment', adj)]:
    g = {}
    for t in M:
        e = [x for x in eligible(P, t, C) if pd.notna(vals.at[t, x])]
        if len(e) < MIN_FIRMS: continue
        s = C.loc[t - 1, e]
        g[t] = vals.loc[t, s[s >= 100].index].mean() - vals.loc[t, s[s < 100].index].mean()
    r = nw_mean(pd.Series(g).dropna())
    chk.append(dict(measure=lab, estimate=round(100 * r['mean'], 1), lo=round(100 * r['lo'], 1), hi=round(100 * r['hi'], 1)))
pit = P['pit']['ESG']
for lab, sc in [('Rank correlation, LSEG ESG Score vs Bloomberg ESG (Decembers 2019-2025)', S),
                ('Rank correlation, LSEG Controversies vs Bloomberg ESG (Decembers 2019-2025)', C)]:
    cors = []
    for y in range(2019, 2026):                       # seven Decembers, 2019-2025
        m = pd.Period(f'{y}-12', 'M')
        a, b = sc.loc[m], pit.loc[m]; ok = a.notna() & b.reindex(a.index).notna()
        cors.append(a[ok].rank().corr(b.reindex(a.index)[ok].rank()))
    chk.append(dict(measure=lab, estimate=round(np.mean(cors), 2), lo=round(min(cors), 2), hi=round(max(cors), 2)))
mv = P['mcap']
cs = []
for m in M:                                           # monthly average
    a, b = C.loc[m], mv.loc[m].reindex(C.columns); ok = a.notna() & b.notna()
    cs.append(a[ok].rank().corr(b[ok].rank()))
chk.append(dict(measure='Rank correlation, LSEG Controversies vs market value (monthly average)', estimate=round(np.mean(cs), 2)))
pd.DataFrame(chk).to_csv(OUT / 'tableA7_lseg_checks.csv', index=False)
pd.set_option('display.width', 200)
print(pd.DataFrame(rows).to_string(index=False)); print(pd.DataFrame(chk).to_string(index=False))
