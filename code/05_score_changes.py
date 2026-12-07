"""Step 5: do returns differ after score downgrades and upgrades? (Section 5.1, Appendix Table A5;
following Galema and Gerritsen, 2025)

Event: a month-end change of at least 0.1 points in a company's published score (scores as shown, two decimals).
Outcome: buy-and-hold return over the next six months minus XLE's over the same months (shorter if the company
leaves the sample). Regression on a downgrade indicator with event-month fixed effects, errors clustered by company;
shuffle p-value from 2,000 reshuffles of the downgrade labels within each event month. Exxon Mobil excluded.
Produces output/tableA5_score_changes.csv
"""
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from config import OUT, SEED, QUICK
from lib import load

P = load()
R, xle, pit = P['ret'], P['xle'], P['pit']


def events(k, start='2019-01', end='2026-04'):
    s = pit[k].drop(columns=['Exxon Mobil'], errors='ignore').round(2); rows = []
    for m in s.index:
        if not (pd.Period(start, 'M') <= m <= pd.Period(end, 'M')) or (m - 1) not in s.index: continue
        for f, c in (s.loc[m] - s.loc[m - 1]).items():
            if pd.notna(c) and abs(c) >= 0.1 - 1e-9:
                win = pd.period_range(m + 1, m + 6, freq='M')
                rr = R.loc[R.index.isin(win), f].dropna()
                if len(rr) == 0: continue
                rows.append(dict(month=str(m), firm=f, down=int(c < 0),
                                 ret=100 * ((1 + rr).prod() - (1 + xle.reindex(rr.index)).prod())))
    return pd.DataFrame(rows)


def test(e, n=100 if QUICK else 2000, seed=SEED):
    fit = smf.ols('ret ~ down + C(month)', e).fit(cov_type='cluster', cov_kwds={'groups': pd.factorize(e.firm)[0]})
    b = fit.params['down']; lo, hi = fit.conf_int().loc['down']
    rng = np.random.default_rng(seed); null = []
    for _ in range(n):
        d = e.copy(); d['down'] = d.groupby('month').down.transform(lambda x: rng.permutation(x.values))
        null.append(smf.ols('ret ~ down + C(month)', d).fit().params['down'])
    p = (np.sum(np.abs(null) >= abs(b)) + 1) / (n + 1)
    return dict(estimate=round(b, 1), lo=round(lo, 1), hi=round(hi, 1), shuffle_p=round(p, 2), r2=round(fit.rsquared, 2),
                events=len(e), companies=e.firm.nunique(), downgrades=int(e.down.sum()), upgrades=int((1 - e.down).sum()))


rows = []
for k in ['ESG', 'E', 'S', 'G']:
    r = test(events(k)); r.update(test=f'{k}: all events'); rows.append(r)
r = test(events('ESG', start='2020-09')); r.update(test='ESG: after the Bloomberg launch only'); rows.append(r)
t = pd.DataFrame(rows); t.to_csv(OUT / 'tableA5_score_changes.csv', index=False)
pd.set_option('display.width', 200); print(t.to_string(index=False))
