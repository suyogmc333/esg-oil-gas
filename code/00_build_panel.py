"""Step 0: turn the raw Bloomberg exports into one clean monthly panel.

Inputs (data/raw/, see README for the exact Bloomberg requests):
  Bloomberg_pull6_PiT_fix.xlsx            published ESG, E, S, G scores at each month-end (sheet Monthly_A)
  Bloomberg_pull7_XLE_returns.xlsx        month-end total-return index (TOT_RETURN_INDEX_GROSS_DVDS), USD:
                                          sheet Our34_to_Oct26 (the 34 firms) and sheet XLE_others (includes XLE)
  Bloomberg_pull10_size_valuation.xlsx    month-end market value (CUR_MKT_CAP, USD m), sheet MktCap_monthly
  2_Acquired_Firms_Deal_Terms.xlsx        final trading day and deal value for Coterra, Marathon Oil and Hess
  3_RiskFree_Oct2026_1.xlsx               3-month T-bill yield (USGG3M Index), month-end

Output: data/clean/panel.pkl with
  ret     monthly total returns of each firm (decimal), month t = return earned during month t
  xle     XLE monthly total return;  rf  monthly T-bill return (month-end yield / 12)
  pit     dict of published scores (ESG, E, S, G): value known at the END of month t
  mcap    market value at the end of month t (USD m)
"""
import warnings
import numpy as np
import pandas as pd
import openpyxl
from config import RAW, CLEAN, FIRMS, EXCLUDE, START, END

warnings.filterwarnings('ignore')


def sheet(fname, name):
    wb = openpyxl.load_workbook(RAW / fname, read_only=True, data_only=True)
    return [list(r) for r in wb[name].iter_rows(values_only=True)]


def num(v):
    try:
        x = float(v)
        return x if np.isfinite(x) else np.nan
    except (TypeError, ValueError):
        return np.nan


def paired_columns(rows, header_row, first_data_row):
    """Bloomberg BDH layout: one 'date, value' pair of columns per ticker; ticker in header_row."""
    out = {}
    hdr = rows[header_row]
    for j, t in enumerate(hdr):
        if isinstance(t, str) and t.endswith('Equity') and j + 1 <= len(hdr):
            d, v = {}, {}
            for r in rows[first_data_row:]:
                dt, val = r[j], r[j + 1] if j + 1 < len(r) else None
                if hasattr(dt, 'year') and num(val) == num(val):
                    d[pd.Timestamp(dt).to_period('M')] = num(val)
            out[t] = pd.Series(d, dtype=float)
    return out


def value_columns(rows, header_row, first_data_row):
    """Layout with the ticker above the value column and dates in the column to its left."""
    out = {}
    for j, t in enumerate(rows[header_row]):
        if isinstance(t, str) and t.endswith('Equity') and j > 0:
            d = {}
            for r in rows[first_data_row:]:
                if j < len(r) and hasattr(r[j - 1], 'year') and num(r[j]) == num(r[j]):
                    d[pd.Timestamp(r[j - 1]).to_period('M')] = num(r[j])
            out[t] = pd.Series(d, dtype=float)
    return out


# ---- total-return index -> monthly returns --------------------------------------
rows = sheet('Bloomberg_pull7_XLE_returns.xlsx', 'Our34_to_Oct26')
tri = pd.DataFrame(paired_columns(rows, 0, 1)).sort_index()
tri = tri.rename(columns=FIRMS)
rows = sheet('Bloomberg_pull7_XLE_returns.xlsx', 'XLE_others')
xle_tri = paired_columns(rows, 0, 1)['XLE US Equity'].sort_index()

ret = tri.pct_change(fill_method=None)

# acquired firms: Bloomberg's index stops at the final trading day, so add the move from that day
# to month-end implied by the deal terms (computed in the deal-terms workbook), then the firm leaves.
deal = sheet('2_Acquired_Firms_Deal_Terms.xlsx', 'Summary')
names = {'Coterra Energy (CTRA)': 'Coterra', 'Marathon Oil (MRO)': 'Marathon Oil', 'Hess (HES)': 'Hess'}
for r in deal:
    if r[0] in names:
        f, last_day, missing = names[r[0]], pd.Timestamp(r[1]), num(r[9])
        m = last_day.to_period('M')
        s = tri[f].dropna()
        # month of exit: last observation is the final trading day inside month m
        prev = s[s.index < m].iloc[-1]
        last = s[s.index <= m].iloc[-1]
        ret.loc[m, f] = (last / prev) * (1 + missing) - 1
        ret.loc[ret.index > m, f] = np.nan

ret = ret.drop(columns=[c for c in ret.columns if c in EXCLUDE])
xle = xle_tri.pct_change()

# ---- 2017-2018 history, used only to estimate company betas for the first months ------------
# 4_Monthly_Returns_VALUES.xlsx: 13 integrated firms + XLE (TOT_RETURN_INDEX_GROSS_DVDS), from Jan 2017
# 09a_Panel_returns.xlsx: the other 21 firms (same field), from Jan 2017
rows = sheet('4_Monthly_Returns_VALUES.xlsx', 'Monthly')
early = value_columns(rows, 1, 3)
rows = sheet('09a_Panel_returns.xlsx', 'Data')
early.update(value_columns(rows, 2, 5))
early = pd.DataFrame(early).sort_index()
xle_early = early.pop('XLE US Equity').pct_change()
early = early.rename(columns=FIRMS).pct_change(fill_method=None)
early = early.loc[early.index < pd.Period('2019-01', 'M')]
ret_long = pd.concat([early.reindex(columns=ret.columns), ret.loc[ret.index >= pd.Period('2019-01', 'M')]])
xle_long = pd.concat([xle_early[xle_early.index < pd.Period('2019-01', 'M')], xle[xle.index >= pd.Period('2019-01', 'M')]])

# ---- risk-free: 3-month T-bill, month-end yield / 100 / 12 -------------------------
rows = sheet('3_RiskFree_Oct2026_1.xlsx', 'Monthly_RF')
rf = pd.Series({pd.Timestamp(r[0]).to_period('M'): num(r[4]) for r in rows[3:] if hasattr(r[0], 'year')})

# ---- published (point-in-time) scores ----------------------------------------------
rows = sheet('Bloomberg_pull6_PiT_fix.xlsx', 'Monthly_A')
hdr = rows[1]
dates = [pd.Timestamp(r[4]).to_period('M') for r in rows[3:] if hasattr(r[4], 'year')]
data = [r for r in rows[3:] if hasattr(r[4], 'year')]
pit = {k: {} for k in ['ESG', 'E', 'S', 'G']}
for j, t in enumerate(hdr):
    if t in FIRMS:
        for k, key in enumerate(['ESG', 'E', 'S', 'G']):
            pit[key][FIRMS[t]] = pd.Series([num(r[j + k]) for r in data], index=dates)
pit = {k: pd.DataFrame(v).drop(columns=list(EXCLUDE), errors='ignore') for k, v in pit.items()}

# ---- market value -----------------------------------------------------------------------
rows = sheet('Bloomberg_pull10_size_valuation.xlsx', 'MktCap_monthly')
hdr_row = next(i for i, r in enumerate(rows) if any(isinstance(v, str) and v.endswith('Equity') for v in r))
mc = paired_columns(rows, hdr_row, hdr_row + 1)
mcap = pd.DataFrame(mc).sort_index().rename(columns=FIRMS).drop(columns=list(EXCLUDE), errors='ignore')

months = pd.period_range(START, END, freq='M')
rf_long = rf.copy()
rows = sheet('4_Monthly_Returns_VALUES.xlsx', 'Monthly')   # last pair: 3-month T-bill yield, % a year
for r in rows[3:]:
    if hasattr(r[34], 'year') and num(r[35]) == num(r[35]):
        m = pd.Timestamp(r[34]).to_period('M')
        if m < pd.Period('2019-01', 'M'):
            rf_long[m] = num(r[35]) / 100 / 12
rf_long = rf_long.sort_index()

panel = dict(ret=ret, xle=xle, rf=rf, pit=pit, mcap=mcap, months=months,
             ret_long=ret_long, xle_long=xle_long, rf_long=rf_long)
pd.to_pickle(panel, CLEAN / 'panel.pkl')

print(f'returns: {ret.shape[1]} firms, {ret.index.min()} to {ret.index.max()}')
print(f'XLE: {xle.index.min()} to {xle.index.max()};  T-bill: {rf.index.min()} to {rf.index.max()}')
print('published ESG available (firms with a score) at Dec 2018 / Aug 2020 / Oct 2026:',
      *(int(pit['ESG'].loc[pd.Period(p, 'M')].notna().sum()) for p in ['2018-12', '2020-08', '2026-10']))
print(f'market value: {mcap.shape[1]} firms, {mcap.index.min()} to {mcap.index.max()}')

# ---- recalculated fiscal-year scores (SR001-SR004 with the EQY_FUND_YEAR override) ------------
# 1_ESG_Scores_VALUES.xlsx: 13 integrated firms, FY2018-2025; 09b_Panel_ESG.xlsx: the other 21 firms, FY2017-2025
fy = {k: {} for k in ['ESG', 'E', 'S', 'G']}
for fname, first in [('1_ESG_Scores_VALUES.xlsx', 3), ('09b_Panel_ESG.xlsx', 2)]:
    for r in sheet(fname, 'Data')[first:]:
        if r[1] in FIRMS and isinstance(r[2], int):
            for k, j in zip(['ESG', 'E', 'S', 'G'], range(3, 7)):
                fy[k].setdefault(FIRMS[r[1]], {})[r[2]] = num(r[j])
fy = {k: pd.DataFrame(v).sort_index().drop(columns=list(EXCLUDE), errors='ignore') for k, v in fy.items()}
panel['fy'] = fy
pd.to_pickle(panel, CLEAN / 'panel.pkl')
print('fiscal-year scores:', fy['ESG'].shape[1], 'firms, FY', fy['ESG'].index.min(), '-', fy['ESG'].index.max())

# ---- annual company characteristics (controls in Table 9) ------------------------------------
# debt-to-equity (TOT_DEBT_TO_TOT_EQY, %) by fiscal year: 2_Fundamentals_VALUES.xlsx (13 firms), 09c_Panel_fundamentals.xlsx (21)
de = {}
for fname, first in [('2_Fundamentals_VALUES.xlsx', 3), ('09c_Panel_fundamentals.xlsx', 2)]:
    for r in sheet(fname, 'Data')[first:]:
        if r[1] in FIRMS and isinstance(r[2], int):
            de.setdefault(FIRMS[r[1]], {})[r[2]] = num(r[8])
de = pd.DataFrame(de).sort_index()

# EV / trailing EBITDA at each year-end (CURRENT_EV_TO_T12M_EBITDA; home-market listing for non-US firms)
ev = {}
rows = sheet('Bloomberg_pull10b_valuation_home_tickers.xlsx', 'EV_EBITDA')
years = [int(str(c)[-4:]) for c in rows[1][2:] if c]
for r in rows[2:]:
    if r[0]:
        name = FIRMS.get(r[1], r[0])
        ev[name] = {y: num(v) for y, v in zip(years, r[2:2 + len(years)])}
ev = pd.DataFrame(ev).sort_index()

# refining share of segment depreciation, Compustat segments (refining = NAICS 3241* or a segment named refining/downstream), as first reported
seg = pd.read_csv(RAW / 'segments_34firms.csv', dtype={'naicss1': str, 'gvkey': str})
seg['fy'] = pd.to_datetime(seg.datadate).dt.year
seg = seg.sort_values('srcdate').groupby(['tic', 'fy', 'stype', 'sid'], as_index=False).first()   # first-reported version
seg['refining'] = seg.naicss1.fillna('').str.startswith('3241') | seg.snms.str.contains('refin|downstream', case=False, na=False)
seg = seg[seg.dps > 0]
# business segments where reported, otherwise operating segments
has_bus = seg[seg.stype == 'BUSSEG'].groupby(['tic', 'fy']).size()
seg = seg[[(st == 'BUSSEG') or ((t, y) not in has_bus.index) for t, y, st in zip(seg.tic, seg.fy, seg.stype)]]
tic2firm = {k.split()[0]: v for k, v in FIRMS.items()}
ref = (seg.groupby(['tic', 'fy']).apply(lambda d: d.loc[d.refining, 'dps'].sum() / d.dps.sum(), include_groups=False)).rename('share').reset_index()
ref['firm'] = ref.tic.map(tic2firm)
ref = ref.dropna(subset=['firm']).pivot(index='fy', columns='firm', values='share')
# Compustat stops reporting segments for the Canadian filers after FY2018; their last reported share is carried
# forward (the paper took later years from company filings). Woodside has no segment data before FY2020, so its
# share is missing until then.
ref = ref.reindex(range(2016, 2026)).ffill()

panel['annual'] = dict(debt_to_equity=de, ev_ebitda=ev, refining_share=ref)
pd.to_pickle(panel, CLEAN / 'panel.pkl')
print('annual data: D/E', de.shape, ' EV/EBITDA', ev.shape, ' refining share', ref.shape)

# ---- 3-2-1 crack spread, USD per barrel: (2 x RBOB + 1 x ULSD) x 42 gallons - 3 x WTI, divided by 3 ----------
# Bloomberg_pull_5Nov_loaded.xlsx, sheet Crack: CL1, XB1 and HO1 Comdty month-end prices (XB1 and HO1 in US cents a gallon)
rows = sheet('Bloomberg_pull_5Nov_loaded.xlsx', 'Crack')
blk = {}
for j, t in zip([0, 3, 6], ['wti', 'rbob', 'ulsd']):
    blk[t] = pd.Series({pd.Timestamp(r[j]).to_period('M'): num(r[j + 1]) for r in rows[2:] if hasattr(r[j], 'year')})
crack = (2 * blk['rbob'] * 0.42 + blk['ulsd'] * 0.42 - 3 * blk['wti']) / 3
panel['crack'] = crack
pd.to_pickle(panel, CLEAN / 'panel.pkl')
c = crack.reindex(months)
print(f'crack spread: mean {c.mean():.1f}, sd {c.std():.1f}, AR(1) {c.autocorr():.2f}')

# ---- carbon intensity: Scope 1 emissions / revenue by year (Bloomberg_pull8_second_rater_emissions.xlsx) ----------
def yearly(sheet_name):
    rows = sheet('Bloomberg_pull8_second_rater_emissions.xlsx', sheet_name)
    yrs = [int(str(c)[-4:]) for c in rows[1][2:11]]
    return pd.DataFrame({FIRMS.get(r[1], r[0]): {y: num(v) for y, v in zip(yrs, r[2:11])} for r in rows[2:] if r[0]})


carbon = (yearly('Scope1') / yearly('Revenue')).drop(columns=['Marathon Oil'] + list(EXCLUDE), errors='ignore')
panel['annual']['carbon_intensity'] = carbon
pd.to_pickle(panel, CLEAN / 'panel.pkl')
print('carbon intensity:', carbon.shape[1], 'firms, years', carbon.index.min(), '-', carbon.index.max())
