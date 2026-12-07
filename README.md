# Replication package

**Do ESG Ratings Give Oil and Gas Investors an Edge? Evidence from Point-in-Time Bloomberg Scores, 2019 to 2026**
Suyog MC, University of California, San Diego, Master of Quantitative Finance Candidate
MGTF 490 Capstone Applied Finance Project, Fall 2026

This package contains the code that produces the paper's tables and figures, plus a precise description of every data series
so that anyone with Bloomberg and LSEG access can rebuild the inputs. The Bloomberg and LSEG data are licensed and
are **not included**. The only data files shipped are the event labels in `data/labels/`, which are my own work.

---

## 1. Quick start

```bash
pip install -r requirements.txt          # Python 3.10 or later; tested with Python 3.13, numpy 2.5,
                                         # pandas 3.0, statsmodels 0.15, openpyxl 3.1, matplotlib 3.11
# put the data files listed in Section 3 into data/raw/ with exactly these names
python run_all.py                        # full run, about 70 minutes (most of it shuffle tests in steps 10 and 11)
QUICK=1 python run_all.py                # same code with few shuffle draws, about 5 minutes, for a fast check
```

Every result is written to `output/` as a CSV file named after the table it reproduces, and every figure to
`output/figures/`. Random draws use fixed
seeds, so a full run gives the same numbers every time. `expected_output/` holds the tables from my own full run,
so a replicator can compare file by file.

## 2. Folder layout

```
README.md                 this file
requirements.txt          Python packages
run_all.py                runs every step in order
code/
  config.py               paths, sample period, costs, seeds, company list and business types
  lib.py                  portfolio engine (equation 3), Newey-West tests, beta adjustment (equation 4), shuffle test, Holm
  ctrl.py                 company characteristics, lagged so each was public at the time
  00_build_panel.py       raw exports -> data/clean/panel.pkl
  01_main_portfolios.py   Tables 6, 7, 8, Table 4 (equation 4 row), Table 12 (post-launch and value-weight rows)
  02_lowg_controls.py     Table 9 (Fama-MacBeth, equation 7; removing groups of companies)
  03_data_versions.py     Table 3 and Figure 2 (when were the scores known; revisions)
  04_lseg_scores.py       Appendix Tables A6 and A7 (second provider)
  05_score_changes.py     Appendix Table A5 (downgrades versus upgrades)
  06_risk_timing.py       Table 10, Appendix A5 (risk matching and timing, equation 8)
  06b_fig_risk_timing.py  Figure 6 and Appendix Figure A2
  07_news_event_study.py  Table 11, Appendix Table A9 (news event study, equation 9)
  08_size_by_score.py     Figure 7, Appendix Tables A10 to A13 (equation 10)
  09_descriptives.py      Table 2 and Appendix Table A2 Panel C (seasonality)
  10_wider_sample.py      Appendix Tables A15 and A16, Table A16's XOP row (capital discipline; survivorship)
  11_business_mix_valuation.py  Appendix Table A14 and Figure 8 (refining split, crack-spread timing, valuation)
  12_energy_funds.py      Appendix Table A17 (energy funds and the average invested dollar)
  13_shell_bp_events.py   Appendix Table A4 (Shell and BP strategy announcements)
  14_more_robustness.py   Table 12 rows for controls and carbon intensity
  15_merge_check.py       Section 3.3 merge check and Appendix Figure A1(a)
  16_figures.py           Figures 1-5, 7, 8, 9 and Appendix Figures A1, A3, A4, A5
  17_descriptives_other.py  Appendix Table A3 (every other variable)
  news/                   event-study code called by step 07, and the LSEG download code for the news data
  lseg_download_daily.py  LSEG download code for the daily returns used in step 06
docs/                     test plans written and dated before the later tests were run
data/raw/                 (empty) licensed Bloomberg, LSEG and Compustat exports go here
data/labels/              event labels: relevance.csv, labels_second.csv, prior_flags.csv
output/                   results, created by the code
expected_output/          the result tables from a full run, for comparison
```

## 3. Data

All Bloomberg data were retrieved between September and November 2026 through the Bloomberg Excel add-in (BDH/BDP/BQL),
then saved as values. LSEG data were retrieved in November 2026 through LSEG Workspace (Python `lseg.data` library).
Compustat segment data come from WRDS. Each file below must be saved in `data/raw/` under the name shown.

### 3.1 Sample

34 companies (Table A1 of the paper): 13 integrated, 16 producers and 5 refiners, each through its US listing
(ordinary shares or depositary receipts). Bloomberg tickers and business types are in `code/config.py`. Pioneer
Natural Resources never enters a portfolio, because Bloomberg replaced its ESG history with Exxon Mobil's after the
2024 acquisition, so the portfolio universe is 33 companies. Return months run from January 2019 to October 2026 (94).

### 3.2 Bloomberg files

| File | Contents | Fields and settings |
|---|---|---|
| `Bloomberg_pull6_PiT_fix.xlsx` | Published (point-in-time) ESG, E, S and G scores of the 34 companies at every month-end, Dec 2018 to Oct 2026 (sheet `Monthly_A`) | BQL `esg_score(dates=range(2018-12-31,2026-10-31), fill=prev)`, and the same with `score_type=environmental / social / governance`, frequency monthly |
| `Bloomberg_pull7_XLE_returns.xlsx` | Month-end total-return index, USD, Dec 2018 to Oct 2026: the 34 companies (sheet `Our34_to_Oct26`) and XLE with other XLE members (sheet `XLE_others`) | `TOT_RETURN_INDEX_GROSS_DVDS`, one date/value column pair per ticker |
| `4_Monthly_Returns_VALUES.xlsx` | Same index for the 13 integrated companies and XLE from Jan 2017, plus the 3-month T-bill yield (used only for 2017-2018 betas) | `TOT_RETURN_INDEX_GROSS_DVDS`; `USGG3M Index PX_LAST` |
| `09a_Panel_returns.xlsx` | Same index for the other 21 companies from Jan 2017 (2017-2018 betas only) | `TOT_RETURN_INDEX_GROSS_DVDS` |
| `3_RiskFree_Oct2026_1.xlsx` | 3-month US Treasury bill yield at each month-end, Jan 2019 to Oct 2026 (sheet `Monthly_RF`) | `USGG3M Index PX_LAST`; monthly risk-free return = month-end yield / 100 / 12 |
| `Bloomberg_pull10_size_valuation.xlsx` | Month-end market value of the 34 companies, USD millions (sheet `MktCap_monthly`) | `CUR_MKT_CAP` |
| `Bloomberg_pull10b_valuation_home_tickers.xlsx` | EV / trailing EBITDA at each year-end 2018-2025, home-market listing for non-US companies | `CURRENT_EV_TO_T12M_EBITDA` |
| `1_ESG_Scores_VALUES.xlsx` | Recalculated fiscal-year ESG, E, S, G scores, 13 integrated companies, FY2018-2025 | `SR001`-`SR004` with override `EQY_FUND_YEAR` |
| `09b_Panel_ESG.xlsx` | Same for the other 21 companies, FY2017-2025 | `SR001`-`SR004` with `EQY_FUND_YEAR` |
| `2_Fundamentals_VALUES.xlsx`, `09c_Panel_fundamentals.xlsx` | Annual debt-to-equity, FY2017-2025 | `TOT_DEBT_TO_TOT_EQY` |
| `2_Acquired_Firms_Deal_Terms.xlsx` | Coterra, Marathon Oil, Hess: final trading day and the return from that day to month-end implied by the deal terms (sheet `Summary`) | price history; deal terms checked on `MA <GO>` |
| `Bloomberg_pull14_capital_discipline_wider_sample_Loaded.xlsx` | Members of `SPSIOP Index` and `S5ENRS Index` at each December 2018-2025, with GICS sub-industry, fiscal-year cash-flow items, market value and the month-end total-return index for the next 15 months (sheets `Y2018`-`Y2025`) | `INDX_MWEIGHT_HIST`; `GICS_SUB_INDUSTRY_NAME`, `CF_FREE_CASH_FLOW`, `CF_CASH_FROM_OPER`, `CAPITAL_EXPEND`, `CF_DVD_PAID`, `CF_DECR_CAP_STOCK`, `CUR_MKT_CAP`, `TOT_RETURN_INDEX_GROSS_DVDS` |
| `Bloomberg_pull14b_fixes_3.xlsx` | Industry for 42 delisted members without GICS; index history for three bankrupt firms | `INDUSTRY_SUBGROUP`; `TOT_RETURN_INDEX_GROSS_DVDS` |
| `Bloomberg_pull14_..._Loaded.xlsx`, sheets `Vehicles` and `ETF_Flows` | Month-end total-return index of energy funds (XLE, XOP, IXC, CRAK, AMLP, USO, UNG), and their shares outstanding and NAV | `TOT_RETURN_INDEX_GROSS_DVDS`; `EQY_SH_OUT`, `FUND_NET_ASSET_VAL` |
| `Bloomberg_pull_5Nov_loaded.xlsx` | Month-end WTI, RBOB and ULSD futures prices, Jan 2018 to Oct 2026 (sheet `Crack`); 3-2-1 crack spread = (2 x RBOB + ULSD) x 0.42 - 3 x WTI, divided by 3, in USD a barrel | `CL1 Comdty`, `XB1 Comdty`, `HO1 Comdty`, `PX_LAST` |
| `Bloomberg_pull8_second_rater_emissions.xlsx` | Scope 1 emissions and revenue at each year-end, 2017-2025 (sheets `Scope1`, `Revenue`) | `GHG_SCOPE_1`, `SALES_REV_TURN` |
| `Bloomberg_pull9_governance_XLEweights.xlsx` | Board size, share of independent directors, CEO also chair, year-ends 2018-2025 | `BOARD_SIZE`, `PCT_INDEPENDENT_DIRECTORS`, `CEO_DUALITY` |
| `Bloomberg_pull10_size_valuation.xlsx`, sheets `Price_Book` and `Div_Yield` | Price-to-book and trailing dividend yield at each year-end | `PX_TO_BOOK_RATIO`, `EQY_DVD_YLD_12M` |
| `7_Daily_Values.xlsx` | Daily total-return index of the 13 integrated companies' US listings and of `IXETR Index`, Jan 2020 to Sep 2026 | `TOT_RETURN_INDEX_GROSS_DVDS` |

### 3.3 Compustat (WRDS)

| File | Contents |
|---|---|
| `segments_34firms.csv` | Compustat Historical Segments for the 34 companies, FY2016-2025: `gvkey, datadate, srcdate, stype, sid, snms, naicss1, sics1, sales, ops, dps, capxs, ias, tic, conm`. Refining share = depreciation (`dps`) of segments with NAICS 3241 or named refining/downstream, divided by total segment depreciation, first-reported version. |

### 3.4 LSEG Workspace files

| File | Contents |
|---|---|
| `daily_tr_2020.csv` | Daily total return `TR.TotalReturn` (% a day, USD) for the 34 companies (US listing first, delisted codes such as `MRO.N^K24`, home listing as fallback) and XLE, Jun 2020 to Nov 2026. Download code: `code/lseg_download_daily.py`. |
| `us3m_daily.csv` | Daily 3-month US Treasury bill yield (`MID_YLD_1`). |
| `lseg_esg_33.csv` | Fiscal-year ESG Score, ESG Controversies Score, ESG Combined Score and pillar scores, FY2015-2025, with columns `company, Instrument, ESG Score, Date, ESG Controversies Score, ESG Combined Score, Environmental Pillar Score, Social Pillar Score, Governance Pillar Score` (`Date` = fiscal year-end). |
| `daily_returns.csv` | Daily `TR.TotalReturn` for the news study, Jun 2024 to Nov 2026. Download code: `code/news/lseg_download_market.py`. |
| `news_raw.csv`, `news_log.csv` | Company news headlines with `storyId, headline, versionCreated, firm`, and the download log. LSEG's dated headlines start on 27 Aug 2025. |
| `earnings_dates.csv`, `earnings_A.csv` to `earnings_D.csv` | Results dates (`TR.EPSActReportDate` by fiscal quarter and company events). Download code: `code/news/lseg_download_earnings.py`. |
| `eurusd_daily.csv`, `spy_daily.csv` (or `spxtr_daily.csv`) | EUR/USD (for TotalEnergies' Paris returns in USD) and S&P 500 daily total return (two-factor check). |

### 3.5 Labels shipped with the package (`data/labels/`)

* `relevance.csv`: for each of the 242 keyword events (ids follow `output/news/events.csv`), 1 if the headline reports a new adverse ESG event at the company. 68 events are relevant.
* `labels_second.csv`: the second, blind labelling (dates and returns hidden), 65 relevant; agreement with the first labels is 93%.
* `prior_flags.csv`: for the 68 relevant events, whether the story had been reported in the previous 10 days (18 had).

## 4. Methods in brief

* **Returns.** Monthly return = TRI(t) / TRI(t-1) - 1 in USD. A taken-over company's last month runs to the month-end value of the consideration. A missing return is never set to zero.
* **Scores.** A portfolio for month t ranks companies on the published score at the end of month t-1. Bloomberg published its scores on 11 Aug 2020; earlier "published" values were filled in later (back-filled), which the paper reports and tests.
* **Portfolios.** Above-median = high half, the rest = low half; at least 10 eligible companies; equal weights reset each month and drifting within it; 0.25% of value traded, including the first purchase (equation 3).
* **Comparators.** XLE, and the same eligible companies held without a screen (main comparison).
* **Beta adjustment (equation 4).** Company XLE beta from the previous 36 months (at least 24), estimated with returns back to 2017.
* **Inference.** Newey-West errors with 3 lags; shuffle tests that reassign whole score histories across companies; Holm adjustment for the eight main comparisons; moving-block bootstrap (6-month blocks) in the risk test; common shifts of all event dates in the news test.
* **Timing of annual data.** Debt-to-equity and refining share: previous fiscal year from April, the year before until March. EV/EBITDA: previous year-end. Market value: previous month-end. LSEG scores: from the seventh month after the fiscal year-end.

The paper's Section 4 gives the full specification; `code/lib.py` follows it line by line.

## 5. Verification against the paper

I re-ran every script from the raw exports and compared each output with the published number.

**Reproduced exactly (to the paper's rounding, occasionally differing by 0.1 where a value sits on a rounding boundary):**
Table 6 (every row); Table 7 (every row); Table 8 gap columns; Table 4 equation (4) row (3,026 company-months, R-squared 0.62);
Table 9 rows "governance only" and "+ company size" and all of Part B; Table 10 and the B-C and E-D tests (-1.1%, interval -4.9% to +1.8%);
Table 11 and Appendix Table A9 Panels A and C (except the rows that remove results releases, below);
Figure 7 and Appendix Table A11 (ESG +14.6, -9.4, difference +24.0 with interval -0.3 to +48.4, Holm 0.21, and every check);
Appendix Table A6; Table 2 (every row except the refining share, see below); seasonality tests (Appendix Table A2 Panel C);
Table 12 post-launch, market-value-weight, controls and carbon-intensity rows; Appendix Table A3 carbon intensity; Appendix Table A16 original-sample, all-index, outside-sample and XLE/XOP rows
(22.0%, 12.4%, 6.8%; XOP 9.4%); Appendix Table A14 valuation rule ($4.77), timing-rule turnover (a quarter of the portfolio a month)
and the Low-G gap after the refining spread and XLE (+4.6%, interval +1.3% to +8.0%); Appendix Table A17 fund returns and worst
falls; Appendix Table A3 Panels A (LSEG scores) and B (board details), price-to-book, and the daily and monthly series in
Panels E and G; the 3-2-1 crack spread in Table 2.

**Reproduced to within simulation noise:** shuffle p-values (Table 8: 0.33, 0.42, 0.88, 0.006 against 0.32, 0.38, 0.88, 0.007;
the original seeds were not kept, so draws differ).

**Close but not identical** (the original scripts for these steps were rebuilt from the paper's description; differences remain):

| Result | Paper | This package | Likely reason |
|---|---|---|---|
| Table 3, recalculated scores, G gap | -5.9 / -1.8 / -4.8 | -5.5 / -0.8 / -7.7 | Month-by-month mapping of the fiscal year in force; FY2017 scores missing for the integrated companies |
| Table 9, rows with debt, valuation, refining and country controls | +6.0 / +5.8 / +3.8 | +5.9 / +6.1 / +5.0 | Refining shares for the Canadian companies came from company filings in the paper; here their last Compustat value is carried forward |
| Table 2, refining share | 3,032 obs, mean 0.17, sd 0.26 | 3,032 obs, mean 0.18, sd 0.29 | Same reason |
| Appendix Table A14, refining split | heavy $5.17, light $4.78, timing $5.39; heavy minus light -26.1 (2019-21), +11.1 (2022-26) | $5.36, $4.62, $5.54; -23.7, +10.5 | Same reason |
| Appendix Table A14, adding E / S / G to valuation | $4.73 / $5.03 / $4.69 | $4.61 / $5.18 / $4.96 | Exact combination rule not recorded |
| Appendix Table A14, High-ESG after refining spread and XLE | -2.2 (-6.6, +2.2) | -2.4 (-6.8, +2.1) | Refining shares, as above |
| Appendix Table A17, average invested dollar | XLE 20.9%, gap -3.9 | 20.3%, gap -3.3 | The paper's exact money-weighting method was not recorded; here: dollar-weighted average monthly return x 12 |
| Appendix Table A4 (Shell minus BP) | -4.2, -0.5, -8.1, +3.2, -0.1, -1.0, +0.7 | -4.4, -0.5, -7.8, +3.2, -0.2, -1.0, +0.7 | Estimation window details |
| Appendix Table A5 (score changes) | ESG +1.7 (-3.2, +6.7), 239 events | +1.7 (-3.1, +6.5), 242 events | Event counting at the edges of the sample |
| Appendix Table A7, clean minus flagged after adjustment | -2.2 | -2.9 | Not identified |
| Appendix Table A9, rows that remove results releases | 60 relevant / 218 all events | 62 / 223 | The results-date file used then flagged a few more events |
| Appendix Table A15 (capital discipline), all firms | 15.4% vs 13.9%, difference 0.0 | 17.1% vs 13.9%, difference +1.1 | Treatment of non-December fiscal years and missing items |
| Appendix Table A16, bankrupt shares set to zero | 10.8% / 4.4% | 10.3% / 3.5% | Which months the six bankrupt firms lose 100% |
| Section 3.3 merge check | 2,462 company-months | 2,432 (correlation 0.998, 94% within 0.5 points, 99% within 0.1 excluding Woodside and TotalEnergies, as in the paper) | Months at the edges of each company's listing |
| Appendix Table A3, dividend yield | 265 obs, mean 4.15 | 257 obs, mean 4.28 | Download date of the year-end values |

None of these differences changes a conclusion in the paper.

Figures: `16_figures.py` and `06b_fig_risk_timing.py` draw every figure in the paper from these outputs. Their styling is
simpler than the published versions, but they plot the same series.

## 6. Data licences

Bloomberg and LSEG data are subject to their providers' terms and are not redistributed.

---

Copyright (c) 2026 Suyog MC. All rights reserved. This code is shared for review and replication of the paper; please contact the author before reusing it.
