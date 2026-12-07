"""Step 10: the wider index sample - survivorship and capital discipline (Appendix A8, Tables A15 and A16).

Universe: members of the S&P Oil & Gas E&P Select Industry Index (SPSIOP) and the S&P 500 Energy Index (S5ENRS)
at each December year-end 2018-2025, limited to integrated, producer and refining companies (GICS sub-industry;
Bloomberg's older industry subgroup for delisted members without GICS). Members of December y are held from
April y+1 to March y+2 (last window ends October 2026), equal weight, rebalanced monthly, 0.25% per trade.
Rules fixed in advance: docs/PLAN_capital_discipline.md (copied from the Plan_frozen sheet of pull 14).
Inputs: Bloomberg_pull14_capital_discipline_wider_sample_Loaded.xlsx, Bloomberg_pull14b_fixes_3.xlsx,
Bloomberg_pull7_XLE_returns.xlsx. Produces output/tableA16_survivorship.csv, output/tableA15_capital_discipline.csv
and output/fig9_series.csv (monthly returns for Figure 9) and output/figA5_capital_discipline.csv
"""
import numpy as np
import pandas as pd
import openpyxl
from config import RAW, OUT, COST, SEED, FIRMS, QUICK
from lib import load, perf, nw_mean

P = load()
rf = P['rf']
WB = openpyxl.load_workbook(RAW / 'Bloomberg_pull14_capital_discipline_wider_sample_Loaded.xlsx', read_only=True, data_only=True)
FX = openpyxl.load_workbook(RAW / 'Bloomberg_pull14b_fixes_3.xlsx', read_only=True, data_only=True)
GICS = {'Integrated Oil & Gas': 'Integrated', 'Oil & Gas Exploration & Produc': 'Producer', 'Oil & Gas Refining & Marketing': 'Refiner'}
OLD = {'Oil Comp-Integrated': 'Integrated', 'Oil Comp-Explor&Prodtn': 'Producer', 'Oil Refining&Marketing': 'Refiner'}
BANKRUPT = ['HALCON', 'WHITING', 'CHESAPEAKE', 'CALIFORNIA RESOURCES', 'DENBURY', 'OASIS']
ORIGINAL = {k.split()[0] for k, v in FIRMS.items() if v != 'Pioneer'}


def num(v):
    try:
        x = float(v); return x if np.isfinite(x) else np.nan
    except (TypeError, ValueError):
        return np.nan


cls = {r[0]: OLD.get(r[3]) for r in FX['Classification'].iter_rows(min_row=3, values_only=True) if r[0]}
# bankrupt firms whose index came back empty in pull 14: month-end index from the fixes workbook
fix_tri = {}
rows = list(FX['Bankrupt_returns'].iter_rows(values_only=True))
for j in range(0, len(rows[3]), 4):
    t = rows[3][j]
    if t:
        s = {pd.Timestamp(r[j]).to_period('M'): num(r[j + 1]) for r in rows[6:] if j < len(r) and hasattr(r[j], 'year') and num(r[j + 1]) == num(r[j + 1])}
        fix_tri[t.split()[0]] = pd.Series(s)

members, tri = {}, {}
for y in range(2018, 2026):
    rows = list(WB[f'Y{y}'].iter_rows(values_only=True))
    hdr = rows[2]; tcols = [(j, pd.Period(pd.Timestamp('1 ' + h[4:]), 'M')) for j, h in enumerate(hdr) if isinstance(h, str) and h.startswith('TRI ')]
    fyc = {h: j for j, h in enumerate(hdr) if isinstance(h, str)}
    for r in rows[3:]:
        if not r[0] or str(r[0]).startswith('#'): continue
        typ = GICS.get(r[3]) or cls.get(r[0])
        if typ is None: continue
        tic = r[0].split()[0]
        s = pd.Series({p: num(r[j]) for j, p in tcols}).dropna()
        if tic in fix_tri and len(s) < 2: s = fix_tri[tic]
        tri.setdefault(y, {})[tic] = s.sort_index().pct_change(fill_method=None)
        members.setdefault(y, {})[tic] = dict(name=r[2], type=typ, fcf=num(r[fyc.get(f'FCF FY{y}')]), cfo=num(r[fyc.get(f'CFO FY{y}')]),
                                             capex=num(r[fyc.get(f'Capex FY{y}')]), div=num(r[fyc.get(f'Dividends paid FY{y}')]),
                                             buy=num(r[fyc.get(f'Buybacks FY{y}')]), mv=num(r[fyc.get(f'Market value Dec {y}')]),
                                             fye=str(r[5]), fcf0=num(r[fyc.get(f'FCF FY{y-1}')]), cfo0=num(r[fyc.get(f'CFO FY{y-1}')]),
                                             capex0=num(r[fyc.get(f'Capex FY{y-1}')]), div0=num(r[fyc.get(f'Dividends paid FY{y-1}')]),
                                             buy0=num(r[fyc.get(f'Buybacks FY{y-1}')]))
# returns are taken from the sheet of the selection year, so each holding window uses one consistent index series
RETY = {y: pd.DataFrame(v).reindex(pd.period_range('2018-12', '2026-10', freq='M')) for y, v in tri.items()}
# a month missing from the selection-year sheet (e.g. the last column of some sheets did not load) is taken
# from another year's sheet for the same company, where that sheet has it
ANY = pd.concat(RETY.values(), axis=1).T.groupby(level=0).first().T
RETY = {y: f.fillna(ANY.reindex(columns=f.columns)) for y, f in RETY.items()}
# HollyFrontier (HFC UN) came back empty; it is the original sample's HF Sinclair, whose spliced series is used
for y in RETY:
    if 'HFC' in RETY[y].columns:
        RETY[y]['HFC'] = P['ret']['HF Sinclair'].reindex(RETY[y].index)
ORIGINAL = ORIGINAL | {'HFC'}
MONTHS = pd.period_range('2019-04', '2026-10', freq='M')


def holding_year(t):           # Dec-y members are held April y+1 .. March y+2
    return t.year - 1 if t.month >= 4 else t.year - 2


def run_sets(select, zero_bankrupt=False):
    prev, out = {}, {}
    for t in MONTHS:
        RET = RETY[holding_year(t)]
        f = [x for x in select(t) if x in RET.columns and pd.notna(RET.at[t, x])] if t in RET.index else []
        if zero_bankrupt and t in RET.index:
            for x in select(t):
                if x in RET.columns and pd.isna(RET.at[t, x]) and any(b in members[holding_year(t)][x]['name'] for b in BANKRUPT):
                    last = RET[x].last_valid_index()
                    if last is not None and t == last + 1: f.append(x)
        if not f: out[t] = np.nan; prev = {}; continue
        w = {x: 1 / len(f) for x in f}
        r = {x: (-1.0 if pd.isna(RET.at[t, x]) else RET.at[t, x]) for x in f}
        tau = sum(abs(w.get(x, 0) - prev.get(x, 0)) for x in set(w) | set(prev))
        g = sum(w[x] * r[x] for x in f); out[t] = (1 - COST * tau) * (1 + g) - 1
        prev = {x: w[x] * (1 + r[x]) / (1 + g) for x in f if r[x] > -1}
    return pd.Series(out)


def avail(sel):
    return np.mean([len([x for x in sel(t) if x in RETY[holding_year(t)].columns and pd.notna(RETY[holding_year(t)].at[t, x])]) for t in MONTHS])


all_members = lambda t: list(members[holding_year(t)])
outside = lambda t: [x for x in members[holding_year(t)] if x not in ORIGINAL]
inside = lambda t: [x for x in members[holding_year(t)] if x in ORIGINAL]
orig_panel = P['ret'].reindex(MONTHS)


def original33():
    """The original sample as used in the main tests: every company eligible for the score portfolios."""
    from lib import run, eligible
    r = run(P, MONTHS, lambda t: eligible(P, t, P['pit']['ESG']))
    return r.net, r.n.mean()


rows = []
o33, n33 = original33()
# XOP (equal-weighted US producers ETF): month-end total-return index from the Vehicles sheet
vrows = list(WB['Vehicles'].iter_rows(values_only=True)); jx = list(vrows[4]).index('XOP US Equity')
xop = pd.Series({pd.Timestamp(r[jx]).to_period('M'): num(r[jx + 1]) for r in vrows[5:] if hasattr(r[jx], 'year')}).sort_index().pct_change().reindex(MONTHS)
series = {}
for lab, r, n in [('Original 33 companies', o33, n33),
                  ('Original companies that are also in the index sample', run_sets(inside), avail(inside)),
                  ('All index companies', run_sets(all_members), avail(all_members)),
                  ('All index companies, bankrupt shares set to zero', run_sets(all_members, True), avail(all_members)),
                  ('Index companies outside the original sample', run_sets(outside), avail(outside)),
                  ('Index companies outside the original sample, bankrupt shares set to zero', run_sets(outside, True), avail(outside)),
                  ('XLE', P['xle'].reindex(MONTHS), None), ('XOP', xop, None)]:
    series[lab] = r
    p = perf(r, rf)
    rows.append(dict(sample=lab, avg_companies=None if n is None else round(n), end_value=round(p['end_value'], 2),
                     annual_return_pct=round(100 * p['cagr'], 1), worst_fall_pct=round(100 * p['max_dd'], 1), months=p['months']))
tA16 = pd.DataFrame(rows); tA16.to_csv(OUT / 'tableA16_survivorship.csv', index=False)
pd.DataFrame(series).to_csv(OUT / 'fig9_series.csv')


# ---------------- capital discipline (Table A15) ----------------
def signal(y, kind):
    d = pd.DataFrame(members[y]).T
    use0 = ~d.fye.str.startswith('12/')                      # non-December fiscal year: use fiscal year y-1
    for a in ['fcf', 'cfo', 'capex', 'div', 'buy']:
        d[a] = np.where(use0, d[a + '0'], d[a]).astype(float)
    d['fcf_y'] = d.fcf / d.mv
    d['payout_y'] = -(d['div'].fillna(0) + d['buy'].fillna(0)) / d.mv
    d['reinv'] = np.where(d.cfo > 0, -d.capex / d.cfo, np.nan)
    d = d[d.mv > 0]
    if kind == 'fcf':
        d['score'] = d.groupby('type').fcf_y.rank(pct=True)
    else:
        rk = pd.concat([d.groupby('type').fcf_y.rank(pct=True), d.groupby('type').payout_y.rank(pct=True),
                        d.groupby('type').reinv.rank(pct=True, ascending=False)], axis=1)
        d['score'] = rk.mean(axis=1).where(rk.notna().sum(axis=1) >= 2)
    return d


def strategy(kind, only_outside=False, zero=False, shuffle_rng=None):
    picks, comp = {}, {}
    for y in range(2018, 2026):
        d = signal(y, kind).dropna(subset=['score'])
        if only_outside: d = d[~d.index.isin(ORIGINAL)]
        if shuffle_rng is not None:
            d['score'] = d.groupby('type').score.transform(lambda s: shuffle_rng.permutation(s.values))
        top, wt = [], {}
        for typ, g in d.groupby('type'):
            if len(g) < 2: continue
            k = len(g) // 2; top += list(g.sort_values('score', ascending=False).index[:k]); wt[typ] = k
        picks[y] = top; comp[y] = (d[d.type.isin(wt)], wt)
    s = run_sets(lambda t: picks[holding_year(t)], zero)

    def comp_ret():   # same business-type weights, spread equally over every eligible firm of that type
        prev, out = {}, {}
        for t in MONTHS:
            RET = RETY[holding_year(t)]
            d, wt = comp[holding_year(t)]; tot = sum(wt.values())
            avail = [x for x in d.index if x in RET.columns and pd.notna(RET.at[t, x])]
            w = {}
            for typ, k in wt.items():
                m = [x for x in avail if d.at[x, 'type'] == typ]
                for x in m: w[x] = (k / tot) / len(m)
            z = sum(w.values()); w = {x: v / z for x, v in w.items()}
            g = sum(w[x] * RET.at[t, x] for x in w)
            tau = sum(abs(w.get(x, 0) - prev.get(x, 0)) for x in set(w) | set(prev))
            out[t] = (1 - COST * tau) * (1 + g) - 1
            prev = {x: w[x] * (1 + RET.at[t, x]) / (1 + g) for x in w}
        return pd.Series(out)
    return s, comp_ret()


rows = []
for lab, kind, outs, zero in [('Score, all firms', 'score', False, False), ('Score, firms outside the original sample', 'score', True, False),
                              ('Score, all firms, bankrupt shares set to zero', 'score', False, True),
                              ('Free cash flow yield only, all firms', 'fcf', False, False),
                              ('Free cash flow yield only, firms outside the original sample', 'fcf', True, False)]:
    s, c = strategy(kind, outs, zero); r = nw_mean(s - c)
    if lab == 'Score, all firms': pd.DataFrame({'strategy': s, 'comparator': c}).to_csv(OUT / 'figA5_capital_discipline.csv')
    rng = np.random.default_rng(SEED); null = [nw_mean(s_ - c_)['mean'] for s_, c_ in
                                               (strategy(kind, outs, zero, rng) for _ in range(5 if QUICK else 1000))]   # 1,000 shuffles within business type
    p = (np.sum(np.abs(null) >= abs(r['mean'])) + 1) / (len(null) + 1)
    rows.append(dict(version=lab, strategy_return=round(100 * perf(s, rf)['cagr'], 1), comparator_return=round(100 * perf(c, rf)['cagr'], 1),
                     difference=round(100 * r['mean'], 1), lo=round(100 * r['lo'], 1), hi=round(100 * r['hi'], 1), shuffle_p=round(p, 2)))
tA15 = pd.DataFrame(rows); tA15.to_csv(OUT / 'tableA15_capital_discipline.csv', index=False)
pd.set_option('display.width', 200); print(tA16.to_string(index=False)); print(tA15.to_string(index=False))
