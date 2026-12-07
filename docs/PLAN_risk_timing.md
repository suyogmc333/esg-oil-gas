# Risk-matching and timing tests (overall ESG only) — rules fixed 27 Nov 2026, before any daily data for 2020-2024 was downloaded
Suyog MC. Exploratory: the historical sample has already been examined in earlier tests.

Question: does high-ESG selection add value beyond (1) simply taking less sector risk and (2) a simple market-timing rule?

Data
- Daily total returns (dividends reinvested) in USD from LSEG (TR.TotalReturn), Jun 2020 - Oct 2026. US listing used
  where its history covers the whole period (same New York close as XLE); otherwise the home listing converted to USD.
  The listing used for each company is reported.
- Acquired companies (Marathon Oil Nov 2024, Hess Jul 2025, Coterra May 2026): returns run to the last trading day,
  which includes the move to deal value. From the day after, that weight earns the Treasury-bill return until the next
  monthly rebalance (proceeds treated as cash; for all-stock deals this is an approximation).
- XLE daily total return (LSEG). Treasury bill: 3-month US Treasury yield (LSEG US3MT=RR), accrued daily on an
  actual/360 basis over calendar days between trading sessions.
- Scores: Bloomberg published overall ESG score at each month-end (point-in-time series). Only scores published after the
  11 Aug 2020 launch are used: the first decision uses the end-Aug 2020 score. E, S and G are not used here.

Universe and weights (same as the main analysis)
- Eligible at a month-end decision: return series running, published ESG score known. At least 10 companies.
- A = all eligible companies, equal weight. B = companies above the median ESG score (ties go low), equal weight.
- Exxon Mobil enters only once its first published score exists (Sep 2026). Pioneer is excluded.

Timing of decisions and trades (all portfolios)
- Decisions at the last trading day of each month, using information known at that close.
- Trades are executed at the close of the next trading session. Holdings decided earlier keep earning returns until then.
- Between rebalances, weights drift with returns.

Costs: 0.25% of the value of each equity purchase and sale, applied to actual changes in equity holdings (including the
first build, switches into and out of Treasury bills, and rebalancing). Treasury-bill trades are not charged. Costs are
deducted once, on the execution day.

Portfolios
- A: all eligible, fully invested.  B: high-ESG half, fully invested.
- C: A plus Treasury bills. Equity share w = beta_B / beta_A, where each beta comes from a regression (with intercept)
  of the portfolio's daily excess return on XLE's daily excess return over the preceding 252 trading days, ending at
  the decision date. w is limited to 0-100%. If either beta cannot be estimated (fewer than 200 days) or beta_A <= 0,
  the month is flagged and C holds its previous allocation (100% at the start). Months at a limit and flagged months
  are reported.
- D: A when XLE's total-return index at the decision date is above its 200-trading-day simple moving average (including
  that day); otherwise Treasury bills.  E: the same rule applied to B (same signal and execution dates).
- XLE as a reference.

Periods
- Sep 2020 - Aug 2021: portfolios run to build the 252-day history for the betas and the 200-day average.
- Evaluation: Sep 2021 - Oct 2026 (first evaluation day = first trading day of Sep 2021), identical for every portfolio.
  Every portfolio and XLE starts at $1 on that date.

Measures: ending wealth, CAGR, annualised volatility (daily), realised XLE beta (daily regression with intercept over the
evaluation period), maximum drawdown and recovery time (trading days from trough back to the previous peak; 'not
recovered' if never), annual one-way turnover, total trading costs, average equity allocation.

Inference (the two main comparisons only)
- B - C (first test) and E - D (second test): monthly net return differences, annualised arithmetic mean (x12), 95% interval
  and p-value from a moving-block bootstrap with 6-month blocks and 10,000 repetitions (centred, equal-tailed, so the
  interval excludes zero only when p < 0.05). Holm adjustment across the two comparisons.
- Reported regardless of outcome. No other moving-average length, beta window or start date will be tried.

Interpretation rules (fixed now)
- Better net returns with comparable risk -> possible incremental ESG benefit.
- Lower losses with lower returns -> a measurable trade-off.
- Similar outcomes with wide intervals -> not enough precision to establish an advantage.
- Timing helps D and E similarly -> timing is useful; no established extra ESG benefit.

Data note (after download, before running): T-bill series = LSEG US3MT=RR mid yield (MID_YLD_1). TotalEnergies: NYSE ADR
history (TTE.N^L25, to 5 Dec 2025) spliced with the new NYSE line (TTE.N, from 8 Dec 2025; the switch-day return is 0).
Woodside: NYSE line starts Jun 2022, so the ASX listing in USD is used throughout. Marathon Oil: MRO.N^K24 (to 21 Nov 2024).
