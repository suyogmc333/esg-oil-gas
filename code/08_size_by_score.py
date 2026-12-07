"""Step 8: does the ESG pattern differ by company size? (Section 5.4, equation 10, Figure 7, Appendix Tables A10-A13)

Each month: split eligible companies at the median market value of the previous month-end (ties -> smaller),
then within each size group at the median published score (ties -> low). Four equal-weighted portfolios, net of costs.
Produces output/tableA11_size_spreads.csv, output/fig7_size_checks.csv and output/figA4_size_portfolios.csv
"""
import numpy as np
import pandas as pd
from config import OUT, SCORES, SEED, N_SHUFFLE
from lib import load, run, eligible, nw_mean, holm

P = load()
M, pit, mcap = P['months'], P['pit'], P['mcap']


def groups(t, score, drop=()):
    f = [x for x in eligible(P, t, score) if x not in drop and pd.notna(mcap.at[t - 1, x])]
    if len(f) < 20: return None
    mv = mcap.loc[t - 1, f]; small = list(mv[mv <= mv.median()].index); large = [x for x in f if x not in small]
    out = {}
    for g, mem in (('S', small), ('L', large)):
        s = score.loc[t - 1, mem]; hi = list(s[s > s.median()].index)
        out[g + 'H'], out[g + 'L'], out[g] = hi, [x for x in mem if x not in hi], mem
    return out


def spreads(score, months=M, drop=()):
    G = {t: groups(t, score, drop) for t in months}
    port = {k: run(P, months, lambda t, k=k: (G[t][k] if G[t] and len(G[t][k]) >= 5 else None)).net
            for k in ['SH', 'SL', 'LH', 'LL', 'S', 'L']}
    d = pd.DataFrame(port)
    return d, G


def shuffle(score, G, n=N_SHUFFLE, seed=SEED):
    """Redraw the high-score set at random within each size group each month (before costs)."""
    rng = np.random.default_rng(seed); R = P['ret']
    months = [t for t in M if G[t]]
    arr = {grp: [(R.loc[t, G[t][grp]].values.astype(float), np.isin(G[t][grp], G[t][grp + 'H'])) for t in months] for grp in ('S', 'L')}

    def mean_spread(grp, draw):
        out = []
        for v, hi in arr[grp]:
            h = rng.permutation(hi) if draw else hi
            out.append(v[h].mean() - v[~h].mean())
        return np.mean(out)
    real = {g: mean_spread(g, False) for g in ('S', 'L')}; real['D'] = real['S'] - real['L']
    sims = {k: np.empty(n) for k in ('S', 'L', 'D')}
    for i in range(n):
        s_, l_ = mean_spread('S', True), mean_spread('L', True)
        sims['S'][i], sims['L'][i], sims['D'][i] = s_, l_, s_ - l_
    return {k: (np.sum(np.abs(sims[k]) >= abs(real[k])) + 1) / (n + 1) for k in real}


rows, prim = [], {}
for k in SCORES:
    d, G = spreads(pit[k])
    if k == 'ESG': d.to_csv(OUT / 'figA4_size_portfolios.csv')
    sh = shuffle(pit[k], G)
    tests = [('Smaller companies: High - Low', d.SH - d.SL, sh['S']), ('Larger companies: High - Low', d.LH - d.LL, sh['L']),
             ('Difference: smaller spread - larger spread (primary)', (d.SH - d.SL) - (d.LH - d.LL), sh['D']),
             ('Small/High - all small', d.SH - d.S, None), ('Large/High - all large', d.LH - d.L, None),
             ('Small/Low - all small', d.SL - d.S, None), ('Large/Low - all large', d.LL - d.L, None)]
    for lab, x, ps in tests:
        r = nw_mean(x)
        rows.append(dict(score=k, comparison=lab, mean=round(100 * r['mean'], 1), lo=round(100 * r['lo'], 1), hi=round(100 * r['hi'], 1),
                         p_newey_west=round(r['p'], 3), p_shuffle=None if ps is None else round(ps, 3), months=r['n']))
        if lab.startswith('Difference'): prim[k] = r['p']
H = holm(prim)
t = pd.DataFrame(rows); t['holm_p'] = [round(H[r.score], 2) if r.comparison.startswith('Difference') else None for r in t.itertuples()]
t.to_csv(OUT / 'tableA11_size_spreads.csv', index=False)

# Figure 7 checks (ESG)
chk = []
for lab, months, drop in [('Full period', M, ()), ('From Sep 2020 (post-launch scores)', M[M >= pd.Period('2020-09', 'M')], ()),
                          ('Without Antero Resources', M, ('Antero Resources',)), ('Without April 2020', M[M != pd.Period('2020-04', 'M')], ())]:
    d, _ = spreads(pit['ESG'], months, drop)
    for g, x in (('Smaller', d.SH - d.SL), ('Larger', d.LH - d.LL), ('Difference', (d.SH - d.SL) - (d.LH - d.LL))):
        r = nw_mean(x); chk.append(dict(check=lab, group=g, mean=round(100 * r['mean'], 1), lo=round(100 * r['lo'], 1), hi=round(100 * r['hi'], 1)))
pd.DataFrame(chk).to_csv(OUT / 'fig7_size_checks.csv', index=False)
pd.set_option('display.width', 200)
print(t[t.score == 'ESG'].to_string(index=False)); print(pd.DataFrame(chk).to_string(index=False))
