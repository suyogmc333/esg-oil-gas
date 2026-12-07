"""Step 7: news event study (Section 5.3, Appendix A6, Table A9; rules in docs/PLAN_news_event_study.md).

Gathers the inputs the event-study code expects into output/news/input/ and runs it:
  news/event_study.py      builds the 242 keyword events from LSEG headlines and runs the first tests
  news/event_study_v2.py   final tests: XLE-adjusted and own-beta returns, common date shifts (296), costs, subsets
LSEG inputs in data/raw/: daily_returns.csv (TR.TotalReturn, % a day), news_raw.csv (headlines with storyId,
versionCreated, firm), news_log.csv, earnings_A-D.csv and earnings_dates.csv (results dates), eurusd_daily.csv,
spy_daily.csv or spxtr_daily.csv. Labels in data/labels/: relevance.csv (first labels, 68 relevant events),
labels_second.csv (blind second labelling), prior_flags.csv (earlier coverage of the 68 events).
Produces output/news/events.csv, event_results_v2.csv (all rows of Table A9) and the console summary.
"""
import shutil
import subprocess
import sys
import pandas as pd
from config import RAW, OUT, ROOT

IN = OUT / 'news' / 'input'; IN.mkdir(parents=True, exist_ok=True)
for f in ['daily_returns.csv', 'news_raw.csv', 'news_log.csv', 'eurusd_daily.csv', 'spy_daily.csv', 'spxtr_daily.csv']:
    if (RAW / f).exists(): shutil.copy(RAW / f, IN / f)
LAB = ROOT / 'data' / 'labels'
shutil.copy(LAB / 'relevance.csv', IN / 'relevance.csv')
shutil.copy(LAB / 'labels_second.csv', IN / 'labels_suyog.csv')
shutil.copy(LAB / 'prior_flags.csv', IN / 'prior_flags.csv')

# results dates: report dates by fiscal quarter (earnings_A, earnings_D, earnings_dates) plus results events (earnings_B, earnings_C)
parts = []
for f, col in [('earnings_dates.csv', 'Report Date'), ('earnings_A.csv', 'Report Date'), ('earnings_D.csv', 'Report Date')]:
    if (RAW / f).exists():
        d = pd.read_csv(RAW / f); parts.append(d.rename(columns={col: 'Date'})[['Instrument', 'Date']])
for f in ['earnings_B.csv', 'earnings_C.csv']:
    if (RAW / f).exists():
        d = pd.read_csv(RAW / f)
        d = d[d['Company Event Type'].isin(['EarningsReleases', 'EarningsCallsAndPresentations', 'SalesAndTradingStatementReleases'])]
        parts.append(d.rename(columns={'Event Start Date': 'Date'})[['Instrument', 'Date']])
e = pd.concat(parts).dropna()
e['Date'] = pd.to_datetime(e['Date'], errors='coerce').dt.normalize()
e.dropna().drop_duplicates().to_csv(IN / 'earnings_dates.csv', index=False)

res = str(OUT / 'news') + '/'
here = ROOT / 'code' / 'news'
subprocess.run([sys.executable, 'event_study.py', str(IN) + '/', res], cwd=here, check=True)
subprocess.run([sys.executable, 'event_study_v2.py', str(IN) + '/', res], cwd=here, check=True)
