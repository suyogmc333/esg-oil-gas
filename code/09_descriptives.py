"""Step 9: descriptive statistics and seasonality (Section 3.3, Table 2, Appendix Table A2 Panel C).
Run after 01_main_portfolios.py. Produces output/table2_descriptives.csv and output/tableA2_seasonality.csv
"""
import warnings
import numpy as np
import pandas as pd
import statsmodels.api as sm
from config import OUT, SCORES
from lib import load, eligible
from ctrl import characteristics

warnings.filterwarnings('ignore')

P = load()
M = P['months']
net = pd.read_csv(OUT / 'portfolio_returns.csv', index_col=0); net.index = pd.PeriodIndex(net.index, freq='M')
adj = pd.read_pickle(OUT.parent / 'data' / 'clean' / 'adjusted_returns.pkl')


def panel_stats(df, name, scale=1.0):
    """df: months x companies. Pooled mean/sd, AR(1) after removing company means, median company AR(1)."""
    d = df.reindex(M) * scale
    x = d.stack().dropna()
    dm = d - d.mean()
    pairs = pd.concat([dm.stack(), dm.shift(1).stack()], axis=1).dropna()
    own = [d[c].dropna().autocorr() for c in d if d[c].notna().sum() > 3]
    return dict(variable=name, obs=len(x), mean=round(x.mean(), 2), sd=round(x.std(), 2),
                ar1_within=round(pairs.corr().iloc[0, 1], 2), median_company_ar1=round(np.nanmedian(own), 2))


def series_stats(s, name, scale=1.0):
    s = s.reindex(M) * scale
    return dict(variable=name, obs=int(s.notna().sum()), mean=round(s.mean(), 2), sd=round(s.std(), 2), ar1_within=round(s.autocorr(), 2))


listed = P['ret'].reindex(M).notna()
Z = {k: pd.DataFrame({t: characteristics(P, t)[k] for t in M}).T for k in ['log_mv', 'ev_ebitda', 'debt_to_equity', 'refining_share']}
rows = [panel_stats(P['ret'], 'Company return (% a month)', 100),
        panel_stats(adj, 'Return after XLE beta adjustment (% a month)', 100),
        series_stats(P['xle'], 'XLE return (% a month)', 100), series_stats(P['rf'], '3-month Treasury bill (% a month)', 100),
        series_stats(net['High-ESG'] - net['All eligible, equal weight'], 'High-ESG minus same companies, no screen (% a month)', 100)]
for k in SCORES:   # scores while the company is listed (score at the end of month t-1, as used for month t)
    sc = P['pit'][k].shift(1).reindex(M).where(listed)
    rows.append(panel_stats(sc, f'Published Bloomberg {k} score (0-10)'))
for k, lab in [('log_mv', 'Log market value (USD millions)'), ('ev_ebitda', 'EV/EBITDA, previous year-end'),
               ('debt_to_equity', 'Debt-to-equity (%)'), ('refining_share', 'Refining share of segment depreciation')]:
    rows.append(panel_stats(Z[k].where(listed), lab))
pd.DataFrame(rows).to_csv(OUT / 'table2_descriptives.csv', index=False)

# seasonality: regress each series on calendar-month dummies; ordinary F-test and Newey-West Wald test
U = net['All eligible, equal weight']
srs = {'XLE': P['xle'].reindex(M), 'Equal-weighted companies': U, 'High-ESG difference': net['High-ESG'] - U,
       'Low-G difference': net['Low-G'] - U}
rows = []
for name, y in srs.items():
    X = pd.get_dummies(pd.Series(y.index.month, index=y.index), prefix='m', drop_first=True).astype(float)
    X = sm.add_constant(X)
    ols = sm.OLS(y.values, X).fit()
    hac = sm.OLS(y.values, X).fit(cov_type='HAC', cov_kwds={'maxlags': 3})
    R = np.eye(X.shape[1])[1:]
    rows.append(dict(series=name, p_ordinary_F=round(float(ols.f_pvalue), 3), p_newey_west=round(float(hac.wald_test(R, scalar=True).pvalue), 3)))
pd.DataFrame(rows).to_csv(OUT / 'tableA2_seasonality.csv', index=False)
pd.set_option('display.width', 200)
print(pd.read_csv(OUT / 'table2_descriptives.csv').to_string(index=False)); print(pd.DataFrame(rows).to_string(index=False))
