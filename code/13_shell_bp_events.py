"""Step 13: Shell and BP strategy announcements (Appendix A3, Table A4).

Abnormal return = daily return minus the return expected from a market model on the S&P Global 1200 Energy index
(IXETR), estimated over trading days -250 to -30 before each event. Shell minus BP cumulative abnormal return over
days 0 and +1; t = CAR / (standard deviation of the daily Shell-minus-BP abnormal return in the estimation window x sqrt 2).
Input: 7_Daily_Values.xlsx (TOT_RETURN_INDEX_GROSS_DVDS, daily, US listings and IXETR). Produces output/tableA4_shell_bp_events.csv
"""
import warnings
import numpy as np
import pandas as pd
import openpyxl
from config import RAW, OUT

warnings.filterwarnings('ignore')
rows = list(openpyxl.load_workbook(RAW / '7_Daily_Values.xlsx', read_only=True, data_only=True).worksheets[0].iter_rows(values_only=True))


def series(ticker):
    j = rows[0].index(ticker)
    return pd.Series({pd.Timestamp(r[j - 1]): r[j] for r in rows[2:] if hasattr(r[j - 1], 'year') and isinstance(r[j], (int, float))}).sort_index().pct_change()


shell, bp, mkt = series('SHEL US Equity'), series('BP US Equity'), series('IXETR Index')
EVENTS = [('2020-08-04', 'BP announces green pivot (with Q2 results)'), ('2021-05-26', 'Dutch court orders Shell to cut emissions'),
          ('2023-02-07', 'BP scales back its output cut (with Q4 results)'), ('2023-06-14', 'Shell capital markets day: "value over volume"'),
          ('2024-03-14', 'Shell softens its 2030 carbon target'), ('2024-11-12', 'Shell wins appeal against the Dutch ruling'),
          ('2025-02-26', 'BP resets its strategy back to oil and gas')]


def abnormal(r, day0):
    df = pd.concat([r, mkt], axis=1, sort=True).dropna(); i = df.index.searchsorted(pd.Timestamp(day0))
    est = df.iloc[max(0, i - 250):i - 30]
    b, a = np.polyfit(est.iloc[:, 1], est.iloc[:, 0], 1)
    return df.iloc[:, 0] - (a + b * df.iloc[:, 1]), est.index


out = []
for day0, lab in EVENTS:
    a_s, est = abnormal(shell, day0); a_b, _ = abnormal(bp, day0)
    d = (a_s - a_b).dropna(); i = d.index.searchsorted(pd.Timestamp(day0))
    car = d.iloc[i:i + 2].sum(); t = car / (d.reindex(est).std() * np.sqrt(2))
    out.append(dict(date=day0, event=lab, shell_minus_bp_pct=round(100 * car, 1), t=round(t, 1)))
t = pd.DataFrame(out); t.to_csv(OUT / 'tableA4_shell_bp_events.csv', index=False)
pd.set_option('display.width', 200); print(t.to_string(index=False))
