import pandas as pd
try:
    import lseg.data as ld
except ImportError:
    import refinitiv.data as ld
try: ld.open_session()
except Exception: pass
out = {}
# daily total return (%) for the S&P 500 ETF, same field as the stock returns
try:
    p = ld.get_history('SPY', fields=['TR.TotalReturn'], interval='daily', start='2024-06-01', end='2026-11-25')
    out['SPY'] = p.iloc[:, 0]; print('SPY:', p.shape, p.index.min(), p.index.max())
except Exception as err:
    print('SPY failed:', str(err)[:100])
# backup: S&P 500 total return index level
try:
    q = ld.get_history('.SPXTR', interval='daily', start='2024-06-01', end='2026-11-25')
    print('.SPXTR columns:', list(q.columns)[:6], q.shape)
    q.to_csv('spxtr_daily.csv')
except Exception as err:
    print('.SPXTR failed:', str(err)[:100])
pd.DataFrame(out).to_csv('spy_daily.csv'); print('saved spy_daily.csv')
from IPython.display import HTML, display
import base64
for f in ['spy_daily.csv', 'spxtr_daily.csv']:
    try:
        b64 = base64.b64encode(open(f, 'rb').read()).decode()
        display(HTML(f'<a download="{f}" href="data:text/csv;base64,{b64}" style="font-size:16px;color:#4ea1ff">Download {f}</a>'))
    except Exception:
        print('missing', f)
