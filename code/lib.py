"""Portfolio engine and statistics shared by the analysis scripts."""
import numpy as np
import pandas as pd
import statsmodels.api as sm
from config import COST, MIN_FIRMS, NW_LAGS, CLEAN, N_SHUFFLE, SEED, BETA_WIN, BETA_MIN


def load():
    return pd.read_pickle(CLEAN / 'panel.pkl')


# ---------------------------------------------------------------------------------------
# portfolio engine (equation 3)
# ---------------------------------------------------------------------------------------
def eligible(P, t, score=None):
    """Firms that can be held in month t: a return for month t and (if a score is used)
    a published score at the end of month t-1."""
    r = P['ret'].loc[t] if t in P['ret'].index else pd.Series(dtype=float)
    ok = r.dropna().index
    if score is not None:
        s = score.loc[t - 1] if (t - 1) in score.index else pd.Series(dtype=float)
        ok = [f for f in ok if f in s.index and pd.notna(s[f])]
    return list(ok)


def run(P, months, select, weight='equal', cost=COST):
    """select(t) -> list of firms to hold in month t (or None: no portfolio that month).
    Weights are reset at the start of each month and drift with prices during it.
    Each trade pays `cost` times the value traded, including the first purchase.
    Returns a DataFrame with gross and net monthly returns, turnover and the holdings count."""
    R = P['ret']
    prev = {}          # drifted weights at the end of last month (cash from exits excluded)
    rows = []
    for t in months:
        firms = select(t)
        if not firms:
            rows.append(dict(month=t, gross=np.nan, net=np.nan, turnover=np.nan, n=0)); prev = {}; continue
        if weight == 'equal':
            w = {f: 1 / len(firms) for f in firms}
        else:  # market value at the end of the previous month
            mv = P['mcap'].reindex(index=[t - 1], columns=firms).iloc[0].dropna()
            mv = mv[mv > 0]
            w = (mv / mv.sum()).to_dict()
        tau = sum(abs(w.get(f, 0) - prev.get(f, 0)) for f in set(w) | set(prev))
        r = R.loc[t, list(w)].astype(float)
        gross = float(sum(w[f] * r[f] for f in w))
        net = (1 - cost * tau) * (1 + gross) - 1
        # drift for next month's turnover; firms that leave the sample turn into cash (no sale cost)
        grown = {f: w[f] * (1 + r[f]) for f in w}
        tot = 1 + gross
        nxt = t + 1
        prev = {f: v / tot for f, v in grown.items() if nxt in R.index and pd.notna(R.at[nxt, f])}
        rows.append(dict(month=t, gross=gross, net=net, turnover=tau, n=len(w)))
    return pd.DataFrame(rows).set_index('month')


def halves(P, score, t, which):
    """High = above the cross-sectional median of the score known at the end of t-1; Low = the rest."""
    f = eligible(P, t, score)
    if len(f) < MIN_FIRMS:
        return None
    s = score.loc[t - 1, f]
    hi = list(s[s > s.median()].index)
    return hi if which == 'high' else [x for x in f if x not in hi]


# ---------------------------------------------------------------------------------------
# statistics
# ---------------------------------------------------------------------------------------
def perf(r, rf):
    r = r.dropna(); rf = rf.reindex(r.index)
    v = (1 + r).cumprod()
    n = len(r)
    ex = r - rf
    return dict(end_value=v.iloc[-1], cagr=v.iloc[-1] ** (12 / n) - 1, vol=r.std() * np.sqrt(12),
                max_dd=(v / v.cummax().clip(lower=1) - 1).min(), sharpe=ex.mean() / ex.std() * np.sqrt(12), months=n)


def nw_mean(d, lags=NW_LAGS, ann=12):
    """Mean of a monthly series with a Newey-West 95% interval (equation 5); annualised x12."""
    d = d.dropna()
    m = sm.OLS(d.values, np.ones(len(d))).fit(cov_type='HAC', cov_kwds={'maxlags': lags})
    b, se = m.params[0], m.bse[0]
    return dict(mean=b * ann, lo=(b - 1.96 * se) * ann, hi=(b + 1.96 * se) * ann, p=m.pvalues[0], n=len(d))


def alpha_beta(r, xle, rf, lags=NW_LAGS):
    """Equation (6): r - rf = alpha + beta (XLE - rf) + e, Newey-West errors; alpha x12."""
    df = pd.concat([r - rf, xle - rf], axis=1).dropna()
    X = sm.add_constant(df.iloc[:, 1].values)
    m = sm.OLS(df.iloc[:, 0].values, X).fit(cov_type='HAC', cov_kwds={'maxlags': lags})
    a, b = m.params; sa, sb = m.bse
    return dict(alpha=a * 12, a_lo=(a - 1.96 * sa) * 12, a_hi=(a + 1.96 * sa) * 12,
                beta=b, b_lo=b - 1.96 * sb, b_hi=b + 1.96 * sb, r2=m.rsquared, n=len(df))


def holm(pvals):
    """Holm (1979) step-down adjustment."""
    p = pd.Series(pvals, dtype=float)
    order = p.sort_values().index
    m = len(p); adj = {}; run_max = 0
    for i, k in enumerate(order):
        run_max = max(run_max, (m - i) * p[k]); adj[k] = min(1.0, run_max)
    return pd.Series(adj)[p.index]


def adjusted_returns(P, win=BETA_WIN, minobs=BETA_MIN):
    """Equation (4): x_it = (r_it - rf_t) - beta_i,t-1 (r_XLE,t - rf_t), with beta from the previous
    `win` months (at least `minobs`), using 2017-2018 history for the first months."""
    R, xl, rfl, M = P['ret_long'], P['xle_long'], P['rf_long'], P['months']
    ex, xe = R.sub(rfl, axis=0), xl - rfl
    adj = pd.DataFrame(index=M, columns=R.columns, dtype=float); fit = []
    for t in M:
        for f in R.columns:
            y = ex.loc[(ex.index >= t - win) & (ex.index < t), f]; xx = xe.reindex(y.index)
            ok = y.notna() & xx.notna()
            if ok.sum() >= minobs and pd.notna(P['ret'].at[t, f]):
                b, a = np.polyfit(xx[ok], y[ok], 1)
                adj.at[t, f] = ex.at[t, f] - b * xe[t]
                fit.append(np.corrcoef(xx[ok], y[ok])[0, 1] ** 2)
    return adj, pd.Series(fit)


def gap_series(P, months, score, values):
    """Equal-weighted high-half minus low-half of `values` (gross returns or adjusted returns)."""
    out = {}
    for t in months:
        f = [x for x in eligible(P, t, score) if pd.notna(values.at[t, x])]
        if len(f) < MIN_FIRMS: continue
        s = score.loc[t - 1, f]; hi = s[s > s.median()].index
        lo = [x for x in f if x not in hi]
        out[t] = values.loc[t, hi].mean() - values.loc[t, lo].mean()
    return pd.Series(out)


def shuffle_p(P, months, score, values, n=N_SHUFFLE, seed=SEED):
    """Shuffle test: reassign the score histories at random across companies (each draw swaps whole
    company histories, so every score keeps its persistence), keep months and returns as they are,
    and count how often a random assignment gives a high-minus-low gap at least as large as the real one."""
    rng = np.random.default_rng(seed)
    sets = {}
    for t in months:
        f = [x for x in eligible(P, t, score) if pd.notna(values.at[t, x])]
        if len(f) >= MIN_FIRMS: sets[t] = (f, values.loc[t, f].values.astype(float))
    firms = sorted({x for f, _ in sets.values() for x in f})

    def gap(assign):
        g = []
        for t, (f, v) in sets.items():
            sc = score.loc[t - 1]
            s = np.array([sc.get(assign[x], np.nan) for x in f], dtype=float)
            s = np.where(np.isnan(s), np.nanmedian(s), s)      # a borrowed history with no score that month -> low half
            hi = s > np.median(s)
            g.append(v[hi].mean() - v[~hi].mean())
        return np.mean(g)

    real = gap({x: x for x in firms})
    null = np.array([gap(dict(zip(firms, rng.permutation(firms)))) for _ in range(n)])
    return (np.sum(np.abs(null) >= abs(real) - 1e-15) + 1) / (n + 1)


