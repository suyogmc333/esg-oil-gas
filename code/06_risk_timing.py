"""Step 6: risk matching and timing tests (Section 5.2, Table 10, Appendix A5; rules in docs/PLAN_risk_timing.md).
Inputs (LSEG Workspace, see lseg_download_daily.py): data/raw/daily_tr_2020.csv (TR.TotalReturn, % per day, USD)
and data/raw/us3m_daily.csv (3-month T-bill yield). Scores: Bloomberg published overall ESG (data/clean/panel.pkl).
Produces output/risk_timing_table.csv, risk_timing_comparisons.csv, C_allocations.csv, risk_timing_results.pkl"""
import sys, numpy as np, pandas as pd, pickle
from config import RAW, OUT as _OUT, CLEAN
D = str(RAW) + '/'
OUT = str(_OUT) + '/'
COST, NB, BLOCK = 0.0025, 10000, 6
rng = np.random.default_rng(20261127)
CAND = {'Exxon Mobil': (['XOM.N'], []), 'Chevron': (['CVX.N'], []), 'Shell': (['SHEL.N', 'RDSa.N'], ['SHEL.L']), 'BP': (['BP.N'], ['BP.L']),
        'TotalEnergies': (['TTE.N', 'TTE.N^L25', 'TTE.N^K25', 'TOT.N'], ['TTEF.PA']), 'Eni': (['E.N'], ['ENI.MI']), 'Equinor': (['EQNR.N'], ['EQNR.OL']),
        'Petrobras': (['PBR.N'], ['PETR4.SA']), 'Ecopetrol': (['EC.N'], ['ECOPETROL.CN']), 'YPF': (['YPF.N'], []), 'Suncor Energy': (['SU.N'], ['SU.TO']),
        'Cenovus Energy': (['CVE.N'], ['CVE.TO']), 'Imperial Oil': (['IMO.A'], ['IMO.TO']), 'ConocoPhillips': (['COP.N'], []), 'EOG Resources': (['EOG.N'], []),
        'Occidental': (['OXY.N'], []), 'Devon Energy': (['DVN.N'], []), 'Diamondback': (['FANG.OQ'], []), 'APA Corp': (['APA.OQ'], []),
        'Coterra': (['CTRA.N', 'CTRA.N^E26'], []), 'Ovintiv': (['OVV.N'], []), 'Murphy Oil': (['MUR.N'], []), 'Canadian Natural': (['CNQ.N'], ['CNQ.TO']),
        'Woodside': (['WDS.N'], ['WDS.AX']), 'Hess': (['HES.N', 'HES.N^G25'], []), 'Marathon Oil': (['MRO.N', 'MRO.N^K24'], []), 'EQT': (['EQT.N'], []),
        'Antero Resources': (['AR.N'], []), 'Marathon Petroleum': (['MPC.N'], []), 'Valero': (['VLO.N'], []), 'Phillips 66': (['PSX.N'], []),
        'HF Sinclair': (['DINO.N', 'HFC.N'], []), 'PBF Energy': (['PBF.N'], [])}
ACQUIRED = {'Marathon Oil', 'Hess', 'Coterra'}

# ---------------- data ----------------
RW = pd.read_csv(D + 'daily_tr_2020.csv', index_col=0); RW.index = pd.to_datetime(RW.index).tz_localize(None).normalize()
RW = RW.apply(pd.to_numeric, errors='coerce') / 100
xle = RW['XLE'].dropna(); DAYS = xle.index
y = pd.read_csv(D + 'us3m_daily.csv', index_col=0); y.index = pd.to_datetime(y.index).tz_localize(None).normalize()
yc = [c for c in ['MID_YLD_1', 'B_YLD_1', 'YLDTOMAT'] if c in y.columns][0] if any(c in y.columns for c in ['MID_YLD_1', 'B_YLD_1', 'YLDTOMAT']) else [c for c in y.columns if pd.to_numeric(y[c], errors='coerce').between(-1, 15).mean() > 0.9][0]
yld = pd.to_numeric(y[yc], errors='coerce').reindex(DAYS).ffill() / 100
gap = pd.Series(DAYS, index=DAYS).diff().dt.days.fillna(1)
RF = (yld.shift(1).bfill() * gap / 360)                                   # daily T-bill return, actual/360

# choose one listing per company: US codes spliced in priority order if they cover the period, else home listing
use, R = {}, {}
for f, (us, home) in CAND.items():
    s = None
    for ric in us:
        if ric in RW: s = RW[ric].dropna() if s is None else s.combine_first(RW[ric].dropna())
    need_start = pd.Timestamp('2020-09-01')
    ok = s is not None and len(s) and s.index.min() <= need_start and (s.reindex(DAYS[(DAYS >= need_start) & (DAYS <= s.index.max())]).notna().mean() > 0.95)
    if ok: use[f] = '+'.join(r for r in us if r in RW)
    else:
        for ric in home:
            if ric in RW and RW[ric].dropna().index.min() <= need_start:
                s = RW[ric].dropna(); use[f] = ric + ' (home, USD)'; break
        else:
            use[f] = 'NOT AVAILABLE'; s = None
    if s is not None:
        last = s.index.max()
        R[f] = s.reindex(DAYS[DAYS <= last]).fillna(0.0).reindex(DAYS)   # NaN after the last trading day
R = pd.DataFrame(R)
LAST = R.apply(lambda c: c.last_valid_index())
print('listing used:'); [print(f'  {k:20s} {v}') for k, v in use.items()]

P = pd.read_pickle(CLEAN / 'panel.pkl')['pit']['ESG']             # month-end published scores (PeriodIndex)
month_end = pd.Series(DAYS, index=DAYS).groupby(DAYS.to_period('M')).max()   # last trading day of each month
DEC = [d for d in month_end.values if pd.Timestamp('2020-08-01') <= d <= pd.Timestamp('2026-09-30')]   # decisions Aug 2020 .. Sep 2026
EVAL_START_DEC = month_end[pd.Period('2021-08', 'M')]; EVAL_END = month_end[pd.Period('2026-10', 'M')]


def nxt(d): return DAYS[DAYS.searchsorted(d) + 1]


def eligible(d):
    m = pd.Timestamp(d).to_period('M'); sc = P.loc[m] if m in P.index else pd.Series(dtype=float)
    firms = [f for f in R.columns if f in sc.index and pd.notna(sc[f]) and LAST[f] > d and pd.notna(R.loc[d, f])]
    return firms, sc


def target_A(d):
    f, _ = eligible(d); return {x: 1 / len(f) for x in f} if len(f) >= 10 else None


def target_B(d):
    f, sc = eligible(d)
    if len(f) < 10: return None
    s = sc[f]; hi = s[s > s.median()].index
    return {x: 1 / len(hi) for x in hi}


# ---------------- daily engine ----------------
def run(target_fn, first_dec, last_day):
    """Start in cash at the close of first_dec; decisions at month-ends from first_dec; trades at the next close."""
    decs = [d for d in DEC if d >= first_dec]; exe = {nxt(d): d for d in decs}
    days = DAYS[(DAYS > first_dec) & (DAYS <= last_day)]
    hold = {'TBILL': 1.0}; V = [1.0]; idx = [first_dec]; logs = []
    pending = {first_dec: target_fn(first_dec)}
    for t in days:
        # 1) returns of day t on current holdings; acquired names turn into cash the day after their last trade
        for k in list(hold):
            if k == 'TBILL': hold[k] *= 1 + RF[t]
            elif pd.isna(R.at[t, k]):
                hold['TBILL'] = hold.get('TBILL', 0) + hold.pop(k)
            else: hold[k] *= 1 + R.at[t, k]
        # 2) execute the decision taken at the previous close
        if t in exe:
            tgt = pending.get(exe[t])
            if tgt is not None:
                Vt = sum(hold.values()); eq_now = {k: v for k, v in hold.items() if k != 'TBILL'}
                traded = sum(abs(Vt * tgt.get(k, 0) - eq_now.get(k, 0)) for k in set(eq_now) | {k for k in tgt if k != 'TBILL'})
                cost = COST * traded; Vn = Vt - cost
                hold = {k: Vn * w for k, w in tgt.items() if w > 0}
                eqw = sum(w for k, w in tgt.items() if k != 'TBILL')
                logs.append(dict(day=t, decision=exe[t], traded=traded / Vt, cost=cost / Vt, equity=eqw, n=len([k for k in tgt if k != 'TBILL'])))
        # 3) decision at today's close if today is a month-end
        if t in DEC and t < last_day: pending[t] = target_fn(t)
        V.append(sum(hold.values())); idx.append(t)
    W = pd.Series(V, index=idx)
    # exit: sell all equity at the final close
    eq_final = sum(v for k, v in hold.items() if k != 'TBILL'); exit_cost = COST * eq_final
    W.iloc[-1] -= exit_cost
    L = pd.DataFrame(logs)
    if len(L): L = pd.concat([L, pd.DataFrame([dict(day=last_day, decision=None, traded=eq_final / W.iloc[-1], cost=exit_cost / (W.iloc[-1] + exit_cost), equity=0, n=0)])])
    return W, L


# shadow A and B from Aug 2020 for the beta estimates (decisions use only returns up to the decision date)
WA0, _ = run(target_A, DEC[0], EVAL_END); WB0, _ = run(target_B, DEC[0], EVAL_END)
rA, rB = WA0.pct_change().iloc[1:], WB0.pct_change().iloc[1:]
xe = (xle - RF).reindex(DAYS)


def beta(r, d, n=252):
    y_ = (r - RF.reindex(r.index)).loc[:d].iloc[-n:]; x_ = xe.reindex(y_.index)
    ok = y_.notna() & x_.notna()
    if ok.sum() < 200: return np.nan
    return np.polyfit(x_[ok], y_[ok], 1)[0]


CLOG, last_w = [], 1.0
def target_C(d):
    global last_w
    a = target_A(d)
    if a is None: return None
    bA, bB = beta(rA, d), beta(rB, d); flag = ''
    if np.isnan(bA) or np.isnan(bB) or bA <= 0:
        w, flag = last_w, 'flagged: beta not estimable or beta_A <= 0'
    else:
        w = bB / bA; flag = 'at 100% limit' if w > 1 else ('at 0% limit' if w < 0 else '')
        w = min(max(w, 0.0), 1.0)
    last_w = w; CLOG.append(dict(decision=d, beta_A=bA, beta_B=bB, raw_ratio=bB / bA if bA else np.nan, w=w, flag=flag))
    t = {k: v * w for k, v in a.items()}; t['TBILL'] = 1 - w; return t


lvl = (1 + xle).cumprod(); sma = lvl.rolling(200).mean()
SIG = []
def timed(base):
    def f(d):
        b = base(d)
        if b is None: return None
        on = bool(lvl[d] > sma[d]) if pd.notna(sma[d]) else True
        return b if on else {'TBILL': 1.0}
    return f
for d in DEC: SIG.append(dict(decision=d, xle_level=lvl[d], sma200=sma[d], in_equity=bool(lvl[d] > sma[d]) if pd.notna(sma[d]) else None))
SIG = pd.DataFrame(SIG)

PORTS = {}
for name, fn in [('A. All eligible', target_A), ('B. High-ESG', target_B), ('C. All eligible + T-bills (beta-matched to B)', target_C),
                 ('D. All eligible with timing', timed(target_A)), ('E. High-ESG with timing', timed(target_B))]:
    PORTS[name] = run(fn, EVAL_START_DEC, EVAL_END)
xw = (1 + xle.loc[(xle.index > EVAL_START_DEC) & (xle.index <= EVAL_END)]).cumprod(); xw = pd.concat([pd.Series([1.0], index=[EVAL_START_DEC]), xw])
CLOG = pd.DataFrame(CLOG); CLOG = CLOG[CLOG.decision >= EVAL_START_DEC]


def stats(W, L=None):
    r = W.pct_change().iloc[1:]; yrs = len(r) / 252
    ex = r - RF.reindex(r.index); b = np.polyfit(xe.reindex(r.index), ex, 1)[0]
    dd = W / W.cummax() - 1; trough = dd.idxmin(); peak = W.loc[:trough].idxmax()
    rec = W.loc[trough:][W.loc[trough:] >= W[peak]]
    rec_days = (DAYS.searchsorted(rec.index[0]) - DAYS.searchsorted(trough)) if len(rec) else None
    out = dict(end_value=W.iloc[-1], cagr=W.iloc[-1] ** (1 / yrs) - 1, vol=r.std() * np.sqrt(252), beta_xle=b, max_dd=dd.min(),
               dd_peak=str(peak.date()), dd_trough=str(trough.date()), recovery_days=rec_days if rec_days is not None else 'not recovered')
    if L is not None and len(L):
        out.update(turnover_oneway_yr=L.traded.sum() / 2 / yrs, cost_total_pct=100 * L.cost.sum(), cost_pct_yr=100 * L.cost.sum() / yrs,
                   avg_equity=float(pd.Series(L.equity.values[:-1], index=pd.to_datetime(L.day.values[:-1])).reindex(r.index, method='ffill').mean()))
    else: out.update(turnover_oneway_yr=0.0, cost_total_pct=0.0, cost_pct_yr=0.0, avg_equity=1.0)
    return out


TAB = pd.DataFrame({k: stats(*v) for k, v in PORTS.items()} | {'XLE (reference, no costs)': stats(xw)}).T


def monthly(W):
    r = W.pct_change().iloc[1:]; return (1 + r).groupby(r.index.to_period('M')).prod() - 1


def boot(dm):
    x = dm.values; n = len(x); nb = int(np.ceil(n / BLOCK)); starts = np.arange(n - BLOCK + 1)
    means = np.array([np.concatenate([x[s:s + BLOCK] for s in rng.choice(starts, nb)])[:n].mean() for _ in range(NB)])
    p = min(1.0, 2 * min((np.sum(means <= 0) + 1) / (NB + 1), (np.sum(means >= 0) + 1) / (NB + 1)))
    return dict(mean_pct_yr=1200 * x.mean(), lo95=1200 * np.percentile(means, 2.5), hi95=1200 * np.percentile(means, 97.5), p=p, months=n)


M = {k: monthly(v[0]) for k, v in PORTS.items()}
CMP = []
for lab, a, b in [('B - C: high-ESG vs beta-matched unscreened + T-bills', 'B. High-ESG', 'C. All eligible + T-bills (beta-matched to B)'),
                  ('E - D: high-ESG with timing vs all eligible with timing', 'E. High-ESG with timing', 'D. All eligible with timing')]:
    r = boot(M[a] - M[b]); r.update(comparison=lab); CMP.append(r)
CMP = pd.DataFrame(CMP)
from statsmodels.stats.multitest import multipletests
CMP['p_holm'] = multipletests(CMP.p, method='holm')[1]
# supporting (not tested): E - B and D - A
SUP = pd.DataFrame([dict(comparison=l, mean_pct_yr=1200 * (M[a] - M[b]).mean()) for l, a, b in
                    [('E - B: timing applied to high-ESG', 'E. High-ESG with timing', 'B. High-ESG'), ('D - A: timing applied to all eligible', 'D. All eligible with timing', 'A. All eligible')]])
pd.set_option('display.width', 260); pd.set_option('display.max_columns', 30)
print(TAB.round(3).to_string()); print(CMP.round(3).to_string(index=False)); print(SUP.round(2).to_string(index=False))
print('C allocation: mean %.2f, min %.2f, max %.2f; months at 100%%: %d; at 0%%: %d; flagged: %d of %d' % (
    CLOG.w.mean(), CLOG.w.min(), CLOG.w.max(), (CLOG.flag == 'at 100% limit').sum(), (CLOG.flag == 'at 0% limit').sum(), CLOG.flag.str.startswith('flagged').sum(), len(CLOG)))
ev = SIG[(SIG.decision >= EVAL_START_DEC) & (SIG.decision < EVAL_END)]
print('timing: months in equity %d of %d; switches %d' % (ev.in_equity.sum(), len(ev), int((ev.in_equity.astype(int).diff().abs() > 0).sum())))
pickle.dump(dict(PORTS=PORTS, xw=xw, TAB=TAB, CMP=CMP, SUP=SUP, CLOG=CLOG, SIG=SIG, use=use, M=M), open(OUT + 'risk_timing_results.pkl', 'wb'))
TAB.to_csv(OUT + 'risk_timing_table.csv'); CMP.to_csv(OUT + 'risk_timing_comparisons.csv', index=False); CLOG.to_csv(OUT + 'C_allocations.csv', index=False)
