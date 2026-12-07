"""Step 17: descriptive statistics for every other variable (Appendix Table A3, Panels A, B, C, E and G).
Panel D (capital-discipline inputs) is written by 10_wider_sample.py and Panel F by 07_news_event_study.py's results.
Produces output/tableA3_other_variables.csv
"""
import warnings
import numpy as np
import pandas as pd
import openpyxl
from config import RAW, OUT, FIRMS
from lib import load

warnings.filterwarnings('ignore')

P = load()


def num(v):
    try:
        x = float(v); return x if np.isfinite(x) else np.nan
    except (TypeError, ValueError):
        return np.nan


def yearly(fname, sheet):
    rows = list(openpyxl.load_workbook(RAW / fname, read_only=True, data_only=True)[sheet].iter_rows(values_only=True))
    yrs = [int(str(c)[-4:]) for c in rows[1][2:] if c and str(c)[-4:].isdigit()]
    return pd.DataFrame({FIRMS.get(r[1], r[0]): {y: num(v) for y, v in zip(yrs, r[2:2 + len(yrs)])} for r in rows[2:] if r[0]})


def stats(df, name, freq, sample, scale=1.0, company=True):
    d = df * scale
    x = d.stack().dropna()
    row = dict(panel=None, variable=name, frequency=freq, sample=sample, obs=len(x), mean=round(x.mean(), 3), sd=round(x.std(), 3))
    if company:
        dm = d - d.mean()
        pairs = pd.concat([dm.stack(), dm.shift(1).stack()], axis=1).dropna()
        own = [d[c].dropna().autocorr() for c in d if d[c].notna().sum() > 3]
        row['ar1_within'] = round(pairs.corr().iloc[0, 1], 3); row['median_company_ar1'] = round(np.nanmedian(own), 3)
    else:
        row['ar1_within'] = round(d.iloc[:, 0].dropna().autocorr(), 3)
    return row


rows = []
# A. LSEG scores by fiscal year
L = pd.read_csv(RAW / 'lseg_esg_33.csv'); L['fy'] = pd.to_datetime(L.Date).dt.year
for col, lab in [('ESG Score', 'LSEG ESG Score (0-100)'), ('Environmental Pillar Score', 'LSEG E pillar'), ('Social Pillar Score', 'LSEG S pillar'),
                 ('Governance Pillar Score', 'LSEG G pillar'), ('ESG Controversies Score', 'LSEG ESG Controversies Score'),
                 ('ESG Combined Score', 'LSEG ESG Combined Score')]:
    w = L.pivot_table(index='fy', columns='company', values=col).sort_index()
    rows.append(dict(stats(w, lab, 'Fiscal year', 'FY2015-2025'), panel='A. LSEG scores'))
w = (L.pivot_table(index='fy', columns='company', values='ESG Controversies Score') >= 100).astype(float).where(L.pivot_table(index='fy', columns='company', values='ESG Controversies Score').notna())
rows.append(dict(stats(w, 'No controversies found (share of company-years)', 'Fiscal year', 'FY2015-2025'), panel='A. LSEG scores'))

# B. Board details (Bloomberg_pull9_governance_XLEweights.xlsx: BOARD_SIZE, PCT_INDEPENDENT_DIRECTORS, CEO also chair)
G9 = 'Bloomberg_pull9_governance_XLEweights.xlsx'
rows.append(dict(stats(yearly(G9, 'Board_Size'), 'Board size (directors)', 'Year-end', '2018-2025'), panel='B. Board details'))
rows.append(dict(stats(yearly(G9, 'Independence'), 'Independent directors (%)', 'Year-end', '2018-2025'), panel='B. Board details'))
ceo = yearly(G9, 'CEO_Chair')
rows.append(dict(stats(ceo, 'CEO also chair (share)', 'Year-end', '2018-2025'), panel='B. Board details'))

# C. Other company characteristics (Bloomberg_pull10_size_valuation.xlsx; pull8 for emissions)
rows.append(dict(stats(yearly('Bloomberg_pull10b_valuation_home_tickers.xlsx', 'Price_Book'), 'Price-to-book, year-end', 'Year-end', '2018-2025'), panel='C. Other characteristics'))
rows.append(dict(stats(yearly('Bloomberg_pull10_size_valuation.xlsx', 'Div_Yield'), 'Dividend yield (%), year-end', 'Year-end', '2018-2025'), panel='C. Other characteristics'))
E8 = 'Bloomberg_pull8_second_rater_emissions.xlsx'
ci = (yearly(E8, 'Scope1') / yearly(E8, 'Revenue')).drop(columns=['Marathon Oil'])           # all 34 firms except Marathon Oil
rows.append(dict(stats(ci, 'Scope 1 carbon intensity (t CO2e per $m revenue)', 'Fiscal year', 'FY2017-2025', scale=1000), panel='C. Other characteristics'))

# E. Daily data (LSEG)
D = pd.read_csv(RAW / 'daily_tr_2020.csv', index_col=0); D.index = pd.to_datetime(D.index)
D = D.apply(pd.to_numeric, errors='coerce').loc['2020-09-01':'2026-10-31']
import pickle
use = pickle.load(open(OUT / 'risk_timing_results.pkl', 'rb'))['use']        # listing used for each company (06_risk_timing.py)
comp = {}
for f, code in use.items():
    if code == 'NOT AVAILABLE': continue
    s_ = None
    for r in code.replace(' (home, USD)', '').split('+'):
        if r in D: s_ = D[r].dropna() if s_ is None else s_.combine_first(D[r].dropna())
    comp[f] = s_
rows.append(dict(stats(pd.DataFrame(comp), 'Company total return (% a day)', 'Daily', 'Sep 2020-Oct 2026'), panel='E. Daily data'))
rows.append(dict(stats(D[['XLE']], 'XLE total return (% a day)', 'Daily', 'Sep 2020-Oct 2026', company=False), panel='E. Daily data'))
y = pd.read_csv(RAW / 'us3m_daily.csv', index_col=0); y.index = pd.to_datetime(y.index)
rows.append(dict(stats(pd.to_numeric(y['MID_YLD_1'], errors='coerce').loc['2020-09-01':'2026-10-31'].to_frame(), '3-month Treasury bill yield (% a year)', 'Daily', 'Sep 2020-Oct 2026', company=False), panel='E. Daily data'))

# G. Funds (monthly), from the energy-fund table inputs
wb = openpyxl.load_workbook(RAW / 'Bloomberg_pull14_capital_discipline_wider_sample_Loaded.xlsx', read_only=True, data_only=True)
vr = list(wb['Vehicles'].iter_rows(values_only=True))
for tk in ['XLE', 'XOP', 'IXC']:
    j = list(vr[4]).index(f'{tk} US Equity')
    s = pd.Series({pd.Timestamp(r[j]).to_period('M'): num(r[j + 1]) for r in vr[5:] if hasattr(r[j], 'year')}).sort_index().pct_change().loc['2019-01':'2026-10']
    rows.append(dict(stats(s.to_frame(), f'{tk} total return (% a month)', 'Monthly', 'Jan 2019-Oct 2026', scale=100, company=False), panel='G. Funds'))

t = pd.DataFrame(rows); t.to_csv(OUT / 'tableA3_other_variables.csv', index=False)
pd.set_option('display.width', 220); print(t.to_string(index=False))
