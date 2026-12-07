"""Step 3: when were the scores known, and does the data version matter? (Section 3.4, Table 3, Figure 2)

Fiscal year in force: for each month, the fiscal year whose recalculated ESG scores best match the published
monthly scores across companies (Spearman rank correlation). Exxon Mobil is excluded from every version.

Produces output/table3_data_versions.csv, output/fig2_fy_in_force.csv, output/fig2_revisions.csv
"""
import numpy as np
import pandas as pd
from config import OUT
from lib import load, adjusted_returns, gap_series, shuffle_p

P = load()
M, pit, fy = P['months'], P['pit'], P['fy']
adj = pd.read_pickle(OUT.parent / 'data' / 'clean' / 'adjusted_returns.pkl') if (OUT.parent / 'data' / 'clean' / 'adjusted_returns.pkl').exists() else adjusted_returns(P)[0]
DROP = ['Exxon Mobil']

# ---- fiscal year behind the published score each month (Figure 2a) ------------------------------
best, fitq = {}, {}
for m in pit['ESG'].index:
    s = pit['ESG'].loc[m].drop(DROP).dropna(); c = {}
    for F in fy['ESG'].index:
        f = fy['ESG'].loc[F].reindex(s.index); ok = f.notna()
        if ok.sum() >= 15:
            c[F] = s[ok].rank().corr(f[ok].rank())
    best[m] = max(c, key=c.get); fitq[m] = sorted(c.values())[-2:]
fyf = pd.Series(best, name='fiscal_year_in_force')
fyf.to_csv(OUT / 'fig2_fy_in_force.csv')
print('rank correlation of the best match (median):', round(np.median([v[1] for v in fitq.values()]), 2),
      ' next best:', round(np.median([v[0] for v in fitq.values()]), 2))

# ---- revisions: recalculated FY score minus the score first published for that FY (Figure 2b) -----
rev = []
for F in sorted(set(fyf)):
    first = fyf[fyf == F].index.min()
    pub = pit['ESG'].loc[first].drop(DROP); rec = fy['ESG'].loc[F].reindex(pub.index)
    d = (rec - pub).dropna()
    rev.append(dict(fiscal_year=F, first_published=str(first), companies=len(d), mean_change=round(d.mean(), 2),
                    share_lower=round((d < 0).mean(), 2)))
pd.DataFrame(rev).to_csv(OUT / 'fig2_revisions.csv', index=False)


def version(k, mapping):
    out = pd.DataFrame(index=pit[k].index, columns=pit[k].columns, dtype=float)
    for m in out.index:
        F = mapping(m)
        if F in fy[k].index:
            out.loc[m] = fy[k].loc[F].reindex(out.columns)
    return out.drop(columns=DROP)


versions = {'Published monthly (what investors saw)': {k: pit[k].drop(columns=DROP) for k in ['ESG', 'G']},
            'Recalculated, same fiscal year and same months': {k: version(k, lambda m: fyf[m]) for k in ['ESG', 'G']},
            'Recalculated, fiscal year = calendar year - 1': {k: version(k, lambda m: m.year - 1) for k in ['ESG', 'G']},
            'Recalculated, fiscal year = calendar year (look-ahead)': {k: version(k, lambda m: m.year) for k in ['ESG', 'G']}}


def side(score):
    """1 if in the high half in month t (ranked on t-1), 0 if low."""
    out = {}
    for t in M:
        s = score.loc[t - 1].dropna() if (t - 1) in score.index else pd.Series(dtype=float)
        s = s[[f for f in s.index if pd.notna(P['ret'].at[t, f])]] if len(s) else s
        if len(s) >= 10:
            for f in s.index: out[(t, f)] = int(s[f] > s.median())
    return pd.Series(out)


base = {k: side(versions['Published monthly (what investors saw)'][k]) for k in ['ESG', 'G']}
rows = []
for name, v in versions.items():
    row = dict(version=name)
    for k in ['ESG', 'G']:
        g = gap_series(P, M, v[k], adj)
        row[f'{k}_gap'] = round(1200 * g.mean(), 1)
        row[f'{k}_p'] = round(shuffle_p(P, M, v[k], adj), 3)
        row[f'{k}_months'] = len(g)
        if not name.startswith('Published'):
            s = side(v[k]); common = s.index.intersection(base[k].index)
            row[f'{k}_other_half'] = f"{100 * (s[common] != base[k][common]).mean():.0f}%"
    rows.append(row)
t3 = pd.DataFrame(rows); t3.to_csv(OUT / 'table3_data_versions.csv', index=False)
pd.set_option('display.width', 200)
print(fyf.groupby(fyf.index.year).agg(lambda x: x.value_counts().to_dict()).to_string())
print(pd.DataFrame(rev).to_string(index=False)); print(t3.to_string(index=False))
