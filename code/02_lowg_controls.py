"""Step 2: is the low-governance gap really about governance? (Table 9, Figure 5, equation 7)

Fama-MacBeth: each month, regress the XLE-beta-adjusted return of each company (equation 4) on a
low-governance indicator (lower half of the published G score at the previous month-end) and controls;
average the monthly slopes (x12) with Newey-West (3 lags) errors on the monthly series.
Part B repeats the high-minus-low G gap with groups of companies removed.
Produces output/table9_lowg_checks.csv
"""
import numpy as np
import pandas as pd
import statsmodels.api as sm
from config import OUT, TYPE
from lib import load, adjusted_returns, eligible, nw_mean
from ctrl import characteristics, STATE, NON_US

P = load()
M, pit = P['months'], P['pit']
f_adj = OUT.parent / 'data' / 'clean' / 'adjusted_returns.pkl'
adj = pd.read_pickle(f_adj) if f_adj.exists() else adjusted_returns(P)[0]

SPECS = [('Governance only (no other traits)', []),
         ('+ company size', ['log_mv']),
         ('+ size, debt and valuation', ['log_mv', 'debt_to_equity', 'ev_ebitda']),
         ('+ size, debt, valuation, refining share and business type', ['log_mv', 'debt_to_equity', 'ev_ebitda', 'refining_share', 'producer', 'refiner']),
         ('+ all of the above, plus non-US and state-controlled', ['log_mv', 'debt_to_equity', 'ev_ebitda', 'refining_share', 'producer', 'refiner', 'non_us', 'state'])]


def cross_section(t):
    f = [x for x in eligible(P, t, pit['G']) if pd.notna(adj.at[t, x])]
    if len(f) < 10: return None
    g = pit['G'].loc[t - 1, f]
    z = characteristics(P, t).loc[f]
    z['low_g'] = (~(g > g.median())).astype(float)
    z['producer'] = [float(TYPE[x] == 'Producer') for x in f]
    z['refiner'] = [float(TYPE[x] == 'Refiner') for x in f]
    z['non_us'] = [float(x in NON_US) for x in f]
    z['state'] = [float(x in STATE) for x in f]
    z['y'] = adj.loc[t, f].astype(float)
    return z


CS = {t: cross_section(t) for t in M}
rows = []
for lab, ctrls in SPECS:
    b, r2, n = {}, [], []
    for t, z in CS.items():
        if z is None: continue
        d = z[['y', 'low_g'] + ctrls].dropna()
        if len(d) < len(ctrls) + 5: continue
        m = sm.OLS(d.y, sm.add_constant(d[['low_g'] + ctrls], has_constant='add')).fit()
        b[t] = m.params['low_g']; r2.append(m.rsquared); n.append(len(d))
    b = pd.Series(b)
    full, late = nw_mean(b), nw_mean(b[b.index >= pd.Period('2022-01', 'M')])
    rows.append(dict(part='A. Fama-MacBeth', check=lab, full=round(100 * full['mean'], 1), lo=round(100 * full['lo'], 1),
                     hi=round(100 * full['hi'], 1), from_2022=round(100 * late['mean'], 1), months=len(b),
                     firms_per_month=f'{min(n)}-{max(n)}', avg_r2=round(np.mean(r2), 2)))

# Part B: the G gap (low minus high, after the beta adjustment). Companies are ranked on the full eligible
# set as in the main test, then the named group is removed from both halves.
LATAM = {'Petrobras', 'Ecopetrol', 'YPF'}; REF = {f for f, t in TYPE.items() if t == 'Refiner'}


def gap_without(drop):
    out = {}
    for t in M:
        f = [x for x in eligible(P, t, pit['G']) if pd.notna(adj.at[t, x])]
        if len(f) < 10: continue
        s = pit['G'].loc[t - 1, f]; hi = set(s[s > s.median()].index)
        keep = [x for x in f if x not in drop]
        out[t] = adj.loc[t, [x for x in keep if x not in hi]].mean() - adj.loc[t, [x for x in keep if x in hi]].mean()
    return pd.Series(out)


for lab, drop in [('Without Latin American state-controlled companies', LATAM), ('Without refiners', REF), ('Without both groups', LATAM | REF)]:
    g = gap_without(drop); full = nw_mean(g); late = g[g.index >= pd.Period('2022-01', 'M')].mean() * 1200
    rows.append(dict(part='B. Removing companies', check=lab, full=round(100 * full['mean'], 1), lo=round(100 * full['lo'], 1),
                     hi=round(100 * full['hi'], 1), from_2022=round(late, 1), months=full['n']))
loo = [gap_without({f}).mean() * 1200 for f in adj.columns if f in pit['G'].columns]
rows.append(dict(part='B. Removing companies', check='Leaving out any one company', full=f'{min(loo):.1f} to {max(loo):.1f}'))
t9 = pd.DataFrame(rows); t9.to_csv(OUT / 'table9_lowg_checks.csv', index=False)
pd.set_option('display.width', 200); print(t9.to_string(index=False))
