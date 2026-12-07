"""Step 12: energy funds and their investors (Appendix A8, Table A17; following Dichev, 2007).

Fund return: compound annual growth of the month-end total-return index, January 2019 to October 2026.
Average invested dollar: the fund's monthly total returns averaged with weights equal to the dollars invested at the
start of each month (shares outstanding x NAV), times 12. Money flowing in before strong months raises it.
Gap = fund return minus this dollar-weighted return. Monthly data, so an approximation.
Input: Bloomberg_pull14_capital_discipline_wider_sample_Loaded.xlsx, sheets Vehicles (TOT_RETURN_INDEX_GROSS_DVDS)
and ETF_Flows (EQY_SH_OUT, FUND_NET_ASSET_VAL). Produces output/tableA17_energy_funds.csv
"""
import numpy as np
import pandas as pd
import openpyxl
from config import RAW, OUT

wb = openpyxl.load_workbook(RAW / 'Bloomberg_pull14_capital_discipline_wider_sample_Loaded.xlsx', read_only=True, data_only=True)
HOLDS = {'XLE': 'S&P 500 energy, by size', 'IXC': 'Global energy, by size', 'CRAK': 'Global refiners',
         'AMLP': 'US pipeline partnerships', 'XOP': 'US producers, equal weight', 'USO': 'Crude oil futures',
         'UNG': 'Natural gas futures'}


def num(v):
    try:
        x = float(v); return x if np.isfinite(x) else np.nan
    except (TypeError, ValueError):
        return np.nan


rows = list(wb['Vehicles'].iter_rows(values_only=True))
tri = {}
for j, t in enumerate(rows[4]):
    if isinstance(t, str) and t.split()[0] in HOLDS:
        tri[t.split()[0]] = pd.Series({pd.Timestamp(r[j]).to_period('M'): num(r[j + 1]) for r in rows[5:] if hasattr(r[j], 'year')})
rows = list(wb['ETF_Flows'].iter_rows(values_only=True))
flows = {}
for j, t in enumerate(rows[3]):
    if isinstance(t, str) and t.split()[0] in HOLDS:
        d = {pd.Timestamp(r[j]).to_period('M'): (num(r[j + 1]), num(r[j + 2])) for r in rows[5:] if hasattr(r[j], 'year')}
        flows[t.split()[0]] = pd.DataFrame(d, index=['shares', 'nav']).T.sort_index()


out = []
for f, lab in HOLDS.items():
    s = tri[f].loc['2018-12':'2026-10']; n = len(s) - 1
    v = s / s.iloc[0]; dd = (v / v.cummax() - 1).min()
    cagr = v.iloc[-1] ** (12 / n) - 1
    fl = flows[f].loc['2018-12':'2026-10']
    w = (fl.shares * fl.nav).shift(1)                       # dollars invested at the start of each month
    r = s.pct_change()
    ok = w.notna() & r.notna()
    mwr = 12 * (w[ok] * r[ok]).sum() / w[ok].sum()
    out.append(dict(fund=f, holds=lab, end_value=round(v.iloc[-1], 2), annual_return_pct=round(100 * cagr, 1),
                    worst_fall_pct=round(100 * dd, 1), average_invested_dollar_pct=round(100 * mwr, 1), gap=round(100 * (cagr - mwr), 1)))
t = pd.DataFrame(out); t.to_csv(OUT / 'tableA17_energy_funds.csv', index=False)
pd.set_option('display.width', 200); print(t.to_string(index=False))
