"""Step 14: the remaining robustness rows of Table 12.

(a) Gaps after controls: Fama-MacBeth regressions of each company's XLE-beta-adjusted return (equation 4) on a
    high-score indicator (upper half of the published score at the previous month-end) with controls for size (log
    market value), oil beta (the company's XLE beta), business mix (refining share), valuation (EV/EBITDA) and momentum
    (return over months t-12 to t-2). Slope x12 = high-minus-low gap after controls; Newey-West (3 lags) p-value.
(b) Carbon intensity instead of the E score: Scope 1 emissions / revenue (fiscal year used from April of the next year,
    Marathon Oil excluded); low-intensity half minus high-intensity half, before and after the beta adjustment;
    shuffle p-values as in Table 8.
Run after 01_main_portfolios.py. Produces output/table12_controls_carbon.csv
"""
import numpy as np
import pandas as pd
import statsmodels.api as sm
from config import OUT, SCORES, BETA_WIN, BETA_MIN
from lib import load, eligible, nw_mean, gap_series, shuffle_p
from ctrl import characteristics, annual_for_month

P = load()
M, pit, R = P['months'], P['pit'], P['ret']
adj = pd.read_pickle(OUT.parent / 'data' / 'clean' / 'adjusted_returns.pkl')

# company XLE beta known at t-1 (same window as equation 4)
Rl, xl, rfl = P['ret_long'], P['xle_long'], P['rf_long']
ex, xe = Rl.sub(rfl, axis=0), xl - rfl
beta = pd.DataFrame(index=M, columns=R.columns, dtype=float)
for t in M:
    for f in R.columns:
        y = ex.loc[(ex.index >= t - BETA_WIN) & (ex.index < t), f]; x = xe.reindex(y.index); ok = y.notna() & x.notna()
        if ok.sum() >= BETA_MIN: beta.at[t, f] = np.polyfit(x[ok], y[ok], 1)[0]
mom = (1 + Rl).rolling(11).apply(np.prod, raw=True).shift(2) - 1          # months t-12 .. t-2

rows = []
for k in SCORES:
    b = {}
    for t in M:
        f = [x for x in eligible(P, t, pit[k]) if pd.notna(adj.at[t, x])]
        if len(f) < 10: continue
        s = pit[k].loc[t - 1, f]
        z = characteristics(P, t).loc[f, ['log_mv', 'refining_share', 'ev_ebitda']]
        z['beta'] = beta.loc[t, f]; z['momentum'] = mom.loc[t, f] if t in mom.index else np.nan
        z['high'] = (s > s.median()).astype(float); z['y'] = adj.loc[t, f]
        d = z.dropna()
        if len(d) < 12: continue
        m = sm.OLS(d.y, sm.add_constant(d.drop(columns='y'))).fit()
        b[t] = m.params['high']
    r = nw_mean(pd.Series(b))
    rows.append(dict(check=f'{k}: high minus low after controls', estimate=round(100 * r['mean'], 1), p=round(r['p'], 2), months=r['n']))

ci = pd.DataFrame({t: annual_for_month(P['annual']['carbon_intensity'], t) for t in M}).T
low_good = -ci.reindex(columns=R.columns)                 # higher value = lower intensity, so "high half" = low intensity
low_good.index = pd.PeriodIndex(low_good.index, freq='M')
score = low_good.shift(-1)                                 # gap_series ranks on the value at t-1; this keeps month t's annual value
gross = R.reindex(M)
for lab, vals in [('Low minus high carbon intensity, before adjustment', gross), ('Low minus high carbon intensity, after adjustment', adj)]:
    g = gap_series(P, M, score, vals)
    rows.append(dict(check=lab, estimate=round(1200 * g.mean(), 1), p=round(shuffle_p(P, M, score, vals), 2), months=len(g)))
t = pd.DataFrame(rows); t.to_csv(OUT / 'table12_controls_carbon.csv', index=False)
pd.set_option('display.width', 200); print(t.to_string(index=False))
