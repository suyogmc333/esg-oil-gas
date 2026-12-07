"""Monthly company characteristics, lagged so that each was public at the time (Section 3.3)."""
import numpy as np
import pandas as pd

STATE = {'Petrobras', 'Ecopetrol', 'YPF'}
NON_US = {'Shell', 'BP', 'TotalEnergies', 'Eni', 'Equinor', 'Petrobras', 'Ecopetrol', 'YPF', 'Suncor Energy',
          'Cenovus Energy', 'Imperial Oil', 'Canadian Natural', 'Woodside'}


def annual_for_month(tab, t):
    """Fiscal-year value in use in month t: previous fiscal year from April, the year before until March."""
    fy = t.year - 1 if t.month >= 4 else t.year - 2
    return tab.loc[fy] if fy in tab.index else pd.Series(dtype=float)


def characteristics(P, t):
    A = P['annual']
    z = pd.DataFrame(index=P['ret'].columns)
    z['log_mv'] = np.log(P['mcap'].loc[t - 1]).reindex(z.index) if (t - 1) in P['mcap'].index else np.nan
    z['debt_to_equity'] = annual_for_month(A['debt_to_equity'], t).reindex(z.index)
    ye = t.year - 1                                                  # EV/EBITDA from the previous year-end
    z['ev_ebitda'] = A['ev_ebitda'].loc[ye].reindex(z.index) if ye in A['ev_ebitda'].index else np.nan
    z['refining_share'] = annual_for_month(A['refining_share'], t).reindex(z.index)
    return z
