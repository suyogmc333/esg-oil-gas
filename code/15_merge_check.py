"""Step 15: do the two data sources line up? (Section 3.3, Appendix Figure A1a)

LSEG daily total returns (the listing chosen in 06_risk_timing.py) are compounded into calendar months (equation 2)
and compared with Bloomberg's monthly returns, July 2020 to October 2026, excluding each company's exit month.
Run after 06_risk_timing.py. Produces output/merge_check.csv and output/merge_check_pairs.csv
"""
import pickle
import numpy as np
import pandas as pd
from config import RAW, OUT
from lib import load

P = load()
use = pickle.load(open(OUT / 'risk_timing_results.pkl', 'rb'))['use']
D = pd.read_csv(RAW / 'daily_tr_2020.csv', index_col=0)
D.index = pd.to_datetime(D.index).tz_localize(None).normalize()
D = D.apply(pd.to_numeric, errors='coerce') / 100
rows = []
for firm, code in use.items():
    if code == 'NOT AVAILABLE' or firm not in P['ret'].columns: continue
    rics = code.replace(' (home, USD)', '').split('+')
    s = None
    for r in rics:
        if r in D: s = D[r].dropna() if s is None else s.combine_first(D[r].dropna())
    m = (1 + s).groupby(s.index.to_period('M')).prod() - 1
    b = P['ret'][firm]
    last = b.last_valid_index()
    for t in pd.period_range('2020-07', '2026-10', freq='M'):
        if t in m.index and pd.notna(b.get(t)) and t != last:
            rows.append(dict(firm=firm, month=str(t), lseg=m[t], bloomberg=b[t]))
pairs = pd.DataFrame(rows); pairs['gap_pp'] = 100 * (pairs.lseg - pairs.bloomberg).abs()
pairs.to_csv(OUT / 'merge_check_pairs.csv', index=False)
rest = pairs[~pairs.firm.isin(['Woodside', 'TotalEnergies'])]
summary = pd.DataFrame([dict(company_months=len(pairs), correlation=round(pairs.lseg.corr(pairs.bloomberg), 3),
                             share_within_0_5pp=round((pairs.gap_pp <= 0.5).mean(), 2),
                             share_within_0_1pp_excl_woodside_totalenergies=round((rest.gap_pp <= 0.1).mean(), 2))])
summary.to_csv(OUT / 'merge_check.csv', index=False); print(summary.to_string(index=False))
