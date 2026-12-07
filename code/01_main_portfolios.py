"""Step 1: the main stock-selection results (Section 5.1).

Produces
  output/table6_return_and_risk.csv          Table 6
  output/table7_vs_unscreened_and_xle.csv    Table 7 (equations 5 and 6)
  output/table8_high_minus_low.csv           Table 8 (equation 4 adjustment, shuffle test, Holm)
  output/table4_beta_fit.csv                 the equation (4) row of Table 4
  output/portfolio_returns.csv               monthly net returns of every portfolio (for Figures 3 and 4)
  output/table12_robustness.csv              the post-launch and market-value-weight rows of Table 12
"""
import numpy as np
import pandas as pd
from config import OUT, SCORES, N_SHUFFLE, SEED, MIN_FIRMS
from lib import load, run, eligible, halves, perf, nw_mean, alpha_beta, holm, gap_series, shuffle_p, adjusted_returns

P = load()
M, rf, xle, pit = P['months'], P['rf'], P['xle'], P['pit']

# ---------------------------------------------------------------- portfolios (net of costs)
def all_eligible(t):
    f = eligible(P, t, pit['ESG'])
    return f if len(f) >= MIN_FIRMS else None


port = {'All eligible, equal weight': run(P, M, all_eligible),
        'All eligible, by size': run(P, M, all_eligible, weight='mv')}
for k in SCORES:
    for side in ('high', 'low'):
        port[f'{side.capitalize()}-{k}'] = run(P, M, lambda t, k=k, s=side: halves(P, pit[k], t, s))

net = pd.DataFrame({k: v.net for k, v in port.items()})
net.insert(0, 'XLE', xle.reindex(M))
net.to_csv(OUT / 'portfolio_returns.csv')

# ---------------------------------------------------------------- Table 6
rows = []
for k in net:
    p = perf(net[k], rf); ab = alpha_beta(net[k], xle, rf)
    rows.append(dict(portfolio=k, end_value=round(p['end_value'], 2), annual_return_pct=round(100 * p['cagr'], 1),
                     volatility_pct=round(100 * p['vol'], 1), worst_fall_pct=round(100 * p['max_dd'], 1),
                     sharpe=round(p['sharpe'], 2), xle_beta=round(ab['beta'], 2), months=p['months'],
                     avg_holdings=round(port[k].n.mean(), 1) if k in port else None))
t6 = pd.DataFrame(rows); t6.to_csv(OUT / 'table6_return_and_risk.csv', index=False)

# ---------------------------------------------------------------- Table 7
U = net['All eligible, equal weight']
rows = []
for k in ['High-ESG', 'Low-ESG', 'High-E', 'High-S', 'High-G', 'Low-G', 'All eligible, equal weight']:
    d = nw_mean(net[k] - U) if k != 'All eligible, equal weight' else None
    ab = alpha_beta(net[k], xle, rf)
    rows.append(dict(portfolio=k,
                     vs_unscreened=None if d is None else f"{100*d['mean']:+.1f} ({100*d['lo']:+.1f}, {100*d['hi']:+.1f})",
                     vs_unscreened_p=None if d is None else round(d['p'], 3),
                     alpha=f"{100*ab['alpha']:+.1f} ({100*ab['a_lo']:+.1f}, {100*ab['a_hi']:+.1f})",
                     beta=f"{ab['beta']:.2f} ({ab['b_lo']:.2f}, {ab['b_hi']:.2f})", r2=round(ab['r2'], 2), months=ab['n']))
t7 = pd.DataFrame(rows); t7.to_csv(OUT / 'table7_vs_unscreened_and_xle.csv', index=False)

# ---------------------------------------------------------------- equation (4): beta-adjusted returns
adj, fit = adjusted_returns(P)
adj.to_pickle(OUT.parent / 'data' / 'clean' / 'adjusted_returns.pkl')
pd.DataFrame([dict(company_months=len(fit), r2_mean=round(fit.mean(), 2), r2_p10=round(fit.quantile(.1), 2),
                   r2_p90=round(fit.quantile(.9), 2))]).to_csv(OUT / 'table4_beta_fit.csv', index=False)

# ---------------------------------------------------------------- Table 8: high minus low (before costs)
gross = P['ret'].reindex(M)
rows, pv = [], {}
for k in SCORES:
    g0 = gap_series(P, M, pit[k], gross); g1 = gap_series(P, M, pit[k], adj)
    p = shuffle_p(P, M, pit[k], adj); pv[f'{k} high-low (adjusted)'] = p
    rows.append(dict(score=k, gap_before_adjustment=round(1200 * g0.mean(), 1), gap_after_adjustment=round(1200 * g1.mean(), 1),
                     shuffle_p=round(p, 3), gap_after_2022_on=round(1200 * g1.loc[g1.index >= pd.Period('2022-01', 'M')].mean(), 1),
                     months=len(g1)))
for k in SCORES:   # the other four main comparisons: high half vs the same companies held without a screen
    pv[f'High-{k} vs unscreened'] = nw_mean(net[f'High-{k}'] - U)['p']
H = holm(pv)
t8 = pd.DataFrame(rows); t8['holm_p'] = [round(H[f'{k} high-low (adjusted)'], 3) for k in SCORES]
t8.to_csv(OUT / 'table8_high_minus_low.csv', index=False)

# ---------------------------------------------------------------- Table 12: post-launch months; market-value weights
POST = M[M >= pd.Period('2020-09', 'M')]
vw = {'All': run(P, M, all_eligible, weight='mv').net}
for k in ['ESG', 'G']:
    for side in ('high', 'low'):
        vw[f'{side}-{k}'] = run(P, M, lambda t, k=k, s=side: halves(P, pit[k], t, s), weight='mv').net
rows = []
for lab, d in [('Post-launch only: High-ESG vs same companies', (net['High-ESG'] - U).loc[POST]),
               ('Post-launch only: High-E vs same companies', (net['High-E'] - U).loc[POST]),
               ('Post-launch only: High-S vs same companies', (net['High-S'] - U).loc[POST]),
               ('Post-launch only: Low-G vs same companies', (net['Low-G'] - U).loc[POST]),
               ('Market-value weights: High-ESG vs same companies', vw['high-ESG'] - vw['All']),
               ('Market-value weights: Low-G vs same companies', vw['low-G'] - vw['All'])]:
    r = nw_mean(d)
    rows.append(dict(check=lab, mean=round(100 * r['mean'], 1), lo=round(100 * r['lo'], 1), hi=round(100 * r['hi'], 1), months=r['n']))
t12 = pd.DataFrame(rows); t12.to_csv(OUT / 'table12_robustness.csv', index=False)

pd.set_option('display.width', 200)
print(t12.to_string(index=False)); print()
print(t6.to_string(index=False)); print(); print(t7.to_string(index=False)); print(); print(t8.to_string(index=False))
print(); print(pd.read_csv(OUT / 'table4_beta_fit.csv').to_string(index=False))
