"""Step 11: business mix and valuation (Section 5.5, Appendix A8, Table A14, Figure 8).

Business mix: each month, split the eligible companies at the median refining share (ties go to the light half).
Refining timing: hold the refining-heavy half when the 3-2-1 crack spread rose over the previous six months,
otherwise the light half. Valuation: within each business type, the cheaper half on EV/EBITDA (previous year-end),
compared with a comparator that gives each type the same weight, spread equally over every eligible company of
that type. Adding E, S or G: within each type, rank on the average of the EV/EBITDA percentile (cheaper is better)
and the score percentile (higher is better), and keep the better half.
Produces output/tableA14_business_mix_valuation.csv, output/fig8_refining_gap.csv
Run after 01_main_portfolios.py.
"""
import numpy as np
import pandas as pd
import statsmodels.api as sm
from config import OUT, TYPE, COST, SEED, N_SHUFFLE, QUICK, MIN_FIRMS
from lib import load, run, eligible, perf, nw_mean
from ctrl import characteristics

P = load()
M, rf, pit, crack, R = P['months'], P['rf'], P['pit'], P['crack'], P['ret']
Z = {t: characteristics(P, t) for t in M}
TYPES = ['Integrated', 'Producer', 'Refiner']


def with_data(t, col):
    f = [x for x in eligible(P, t, pit['ESG']) if pd.notna(Z[t].at[x, col])]
    return f if len(f) >= MIN_FIRMS else None


def refining(t, side, shares=None):
    f = with_data(t, 'refining_share')
    if f is None: return None
    s = (shares[t] if shares is not None else Z[t]['refining_share']).reindex(f)
    heavy = list(s[s > s.median()].index)
    return heavy if side == 'heavy' else [x for x in f if x not in heavy]


def timing(t):
    return refining(t, 'heavy' if crack[t - 1] > crack[t - 7] else 'light')


def cheap(t, score=None):
    f = with_data(t, 'ev_ebitda')
    if f is None: return None
    out = []
    for typ in TYPES:
        m = [x for x in f if TYPE[x] == typ]
        if len(m) < 2: continue
        ev = Z[t].loc[m, 'ev_ebitda']
        key = ev.rank(pct=True) if score is None else (ev.rank(pct=True) + (1 - pit[score].loc[t - 1, m].rank(pct=True))) / 2
        out += list(key.sort_values().index[:len(m) // 2])
    return out


def run_weights(fn):
    """Portfolio with explicit weights each month (drifting within the month, costs as in equation 3)."""
    prev, out = {}, {}
    for t in M:
        w = fn(t)
        if not w: out[t] = np.nan; prev = {}; continue
        tau = sum(abs(w.get(x, 0) - prev.get(x, 0)) for x in set(w) | set(prev))
        g = sum(w[x] * R.at[t, x] for x in w); out[t] = (1 - COST * tau) * (1 + g) - 1
        prev = {x: w[x] * (1 + R.at[t, x]) / (1 + g) for x in w if (t + 1) in R.index and pd.notna(R.at[t + 1, x])}
    return pd.Series(out)


def type_matched(t):
    f, p = with_data(t, 'ev_ebitda'), cheap(t)
    if f is None: return None
    w = {}
    for typ in TYPES:
        k = len([x for x in p if TYPE[x] == typ]); m = [x for x in f if TYPE[x] == typ]
        for x in m: w[x] = k / len(p) / len(m)
    return w


U = run(P, M, lambda t: with_data(t, 'refining_share')).net          # same companies, no screen
heavy, light, tim = (run(P, M, lambda t: refining(t, 'heavy')), run(P, M, lambda t: refining(t, 'light')), run(P, M, timing))
val, comp = run(P, M, cheap), run_weights(type_matched)
rows = []


def row(lab, r, base, comparator):
    p = perf(r, rf); d = nw_mean(r - base)
    rows.append(dict(strategy=lab, end_value=round(p['end_value'], 2), annual_return_pct=round(100 * p['cagr'], 1), comparator=comparator,
                     difference=round(100 * d['mean'], 1), lo=round(100 * d['lo'], 1), hi=round(100 * d['hi'], 1)))


row('Refining-heavy half', heavy.net, U, 'same companies, no screen')
row('Refining-light half', light.net, U, 'same companies, no screen')
row('Refining timing (6-month crack spread rule)', tim.net, U, 'same companies, no screen')
row('Cheaper half on EV/EBITDA within business type', val.net, comp, 'type-matched comparator')
rng = np.random.default_rng(SEED)
n_shuf = 50 if QUICK else 1000
for k in ['E', 'S', 'G']:
    vk = run(P, M, lambda t, k=k: cheap(t, k)).net
    row(f'Adding {k} to the valuation rule', vk, val.net, 'valuation only')
    # shuffle: reassign the score histories at random within business type
    real = (vk - val.net).mean(); null = []
    for _ in range(n_shuf):
        perm = {}
        for typ in TYPES:
            fs = [f for f in pit[k].columns if TYPE.get(f) == typ]
            perm.update(dict(zip(fs, rng.permutation(fs))))
        sc = pit[k].rename(columns=perm)
        pit['_shuf'] = sc
        null.append((run(P, M, lambda t: cheap(t, '_shuf')).net - val.net).mean())
    rows[-1]['shuffle_p'] = round((np.sum(np.abs(null) >= abs(real)) + 1) / (n_shuf + 1), 2)
pit.pop('_shuf', None)
rows[2]['turnover_one_way_month'] = round(tim.turnover.mean() / 2, 2)

# heavy minus light before costs, by period, with a shuffle of refining-share histories across companies
gap = heavy.gross - light.gross
firms = [f for f in R.columns]
shares = {t: Z[t]['refining_share'] for t in M}
periods = {'2019-2021': M[M <= pd.Period('2021-12', 'M')], '2022-Oct 2026': M[M >= pd.Period('2022-01', 'M')], 'Full period': M}
null = {k: [] for k in periods}
for _ in range(50 if QUICK else 1000):
    perm = dict(zip(firms, rng.permutation(firms)))
    sh = {t: shares[t].rename(index=perm) for t in M}
    g = run(P, M, lambda t: refining(t, 'heavy', sh)).gross - run(P, M, lambda t: refining(t, 'light', sh)).gross
    for k, mm in periods.items(): null[k].append(g.reindex(mm).mean())
for k, mm in periods.items():
    d = nw_mean(gap.reindex(mm))
    rows.append(dict(strategy=f'Refining-heavy minus light, before costs, {k}', difference=round(100 * d['mean'], 1),
                     lo=round(100 * d['lo'], 1), hi=round(100 * d['hi'], 1),
                     shuffle_p=round((np.sum(np.abs(null[k]) >= abs(gap.reindex(mm).mean())) + 1) / (len(null[k]) + 1), 3)))

# gaps against the matched comparator, controlling for the refining spread and XLE's return
net = pd.read_csv(OUT / 'portfolio_returns.csv', index_col=0); net.index = pd.PeriodIndex(net.index, freq='M')
X = sm.add_constant(pd.concat([gap.rename('refining_spread'), (P['xle'] - rf).rename('xle_excess')], axis=1).reindex(M))
for k in ['High-ESG', 'Low-G']:
    y = (net[k] - net['All eligible, equal weight']).reindex(M)
    m = sm.OLS(y, X, missing='drop').fit(cov_type='HAC', cov_kwds={'maxlags': 3})
    a, s = m.params['const'], m.bse['const']
    rows.append(dict(strategy=f'{k} vs same companies, after refining spread and XLE', difference=round(1200 * a, 1),
                     lo=round(1200 * (a - 1.96 * s), 1), hi=round(1200 * (a + 1.96 * s), 1)))
t = pd.DataFrame(rows); t.to_csv(OUT / 'tableA14_business_mix_valuation.csv', index=False)
fig8 = pd.DataFrame({'crack_spread': crack.reindex(M), 'heavy_minus_light_gross': gap,
                     'trailing_12m_gap': (1 + heavy.gross).rolling(12).apply(np.prod) - (1 + light.gross).rolling(12).apply(np.prod)})
fig8.to_csv(OUT / 'fig8_refining_gap.csv')
pd.set_option('display.width', 220); print(t.to_string(index=False))
