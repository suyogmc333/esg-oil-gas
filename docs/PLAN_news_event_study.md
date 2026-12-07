# News-based ESG event study — plan written and dated 26 Nov 2026, before any news data was downloaded
Suyog MC

Questions
1. Did the stock react when ESG news came out? (spike or drop)
2. Could an investor still benefit after the news was public, trading at the first realistic moment and paying costs?

Status: added after the main results were known, so it is reported as supplementary evidence.

Data
- Headlines with timestamps from LSEG Workspace News, English only, tagged to each company's instrument.
- Daily total returns from LSEG for the 32 companies in the LSEG file and for XLE.
- Each company uses its US listing where one exists for the whole period; otherwise its home listing and that exchange's close.
- Sample period: whatever history LSEG provides, up to 31 Oct 2026. The window is set by data availability, not by results.

Event definition (fixed here, no hand-picking)
- A headline tagged to the company that contains at least one of these words (any case):
  spill, leak, explosion, blast, fire, fatal, killed, death, injured, lawsuit, sued, sues, fine, fined, penalty, settlement,
  protest, pollution, contamination, emissions, flaring, methane, investigation, probe, bribery, corruption, fraud, sanction.
- Clustering: only the first qualifying headline for a company in any 20-trading-day span counts. Later headlines are treated as the same story.
- Severe subset (secondary): headlines with spill, leak, explosion, blast, fatal, killed, death or injured.

Timing
- Timestamps are converted to New York time.
- News day (day 0): the trading day of the headline if it is before that exchange's close; otherwise the next trading day.
- First executable trade: the close of day 0 if the headline came out at least 30 minutes before the close; otherwise the close of day 1.

Measures (abnormal return = stock return minus XLE return; secondary: market-model with XLE beta from days -250 to -30)
- Test A, reaction: cumulative abnormal return from the close of day -1 to the close of day +1. This cannot be traded.
- Test B, after the news: cumulative abnormal return from the first executable trade to 20 trading days later, net of 0.25% each way.
  Benefit to an investor who sells or shorts after bad news = minus that return, minus costs.
- Secondary horizons: 5 and 60 trading days. Secondary: event-day return alone.

Inference
- Mean across events, with standard errors clustered by date.
- Placebo check: the same measures on 1,000 sets of random dates for the same companies, keeping the number of events per company.
- Holm adjustment across Tests A and B. Everything else is labelled exploratory.

Will not do: change the keyword list, the clustering rule or the windows after seeing results.
If the history is too short for a meaningful test (fewer than about 100 events), report that honestly as low power.

Amendment, 26 Nov 2026 (before any news data arrived; decided by running the code on made-up random data)
- On pure-noise data, the mean 20-day return vs XLE was far from zero with a tiny date-clustered p-value, because every
  event window shares the same stretch of XLE returns. So clustered standard errors overstate precision for windows longer
  than a few days.
- Change: the main estimate for each test is the event mean MINUS the mean on random dates (same companies, same number of
  events per company, same calendar span). Its interval and p-value come from the spread of 1,000 random-date sets.
  Holm uses these placebo p-values. Date-clustered and month-clustered results are still reported alongside.
- Each subset gets its own random-date comparison built from that subset's companies and event counts.

Data note, 26 Nov 2026 (after download, before any returns were computed)
- LSEG news history starts 27 Aug 2025. Events therefore run from late Aug 2025 to 31 Oct 2026.
- Listing rule made concrete: the US listing is used if its daily returns start by July 2024 (needed for the
  250-day beta window); otherwise the home listing. TotalEnergies' NYSE line starts only in Dec 2025, so Paris is used.
  Hess was taken over in July 2025, before the news history starts, so it has no events. Coterra stops in May 2026.
- All headline sources are kept (Reuters, other newswires, web news and social posts), as the plan set no source filter.

Relevance check (exploratory), rules written 26 Nov 2026 before any headline was labelled
Purpose: the keyword rule picks up many headlines that are not adverse ESG news about the company. Each of the 242 event
headlines is labelled from its text only (firm name, headline, matched keyword). Returns are not shown while labelling.
Disclosure: before labelling, about 35 events' returns had already been seen (the most extreme reactions and the 'severe'
keyword list), so the labelling is not perfectly blind for those.
RELEVANT = 1 only if the headline reports a new or newly reported adverse ESG event for THIS company (or an operation it runs):
  - an accident at its operations: explosion, fire, spill, leak, injury or death of workers;
  - pollution or emissions breaches, environmental damage or contamination attributed to it;
  - a fine, penalty, sanction, court order or adverse ruling against it, or a settlement it pays;
  - a lawsuit, regulatory investigation or criminal probe against it; corruption, fraud or bribery allegations against it;
  - protests or campaigns aimed at it.
RELEVANT = 0 for: news about another company or a government (e.g. YPF judgments against Argentina); the company suing someone
  else or lobbying; policy, market or industry commentary; positive ESG news; anniversaries and retrospectives; crime or
  accidents not at its operations; research papers; tenders and filings unrelated to an adverse event; law-firm adverts
  seeking shareholder plaintiffs (these follow an earlier price fall and carry no new information); unclear headlines.
Limitation: only the first keyword headline in each 20-day cluster is labelled, so a relevant story that came later in a
cluster led by an irrelevant one is not picked up. The relevant subset is therefore a conservative set of clean events.
Tests: Tests A and B and the sell/short benefit, repeated on RELEVANT = 1 events against their own random-date comparison.
Labelled exploratory.

Revisions agreed 26 Nov 2026, before any of the revised results were computed (responding to a methods review)
1. Intervals: the 95% interval is taken from the percentiles of the random-date results (event mean minus the 97.5th and
   2.5th percentiles of the centred random-date means), so interval and p-value come from the same distribution.
2. Naming and exposure: results are called "XLE-adjusted returns". Sensitivity: market-model returns using each stock's
   own XLE beta from days -250 to -30, compared with random dates in the same way. TotalEnergies (Paris listing, EUR,
   closes 11:30 New York time) is (a) excluded and (b) converted to USD with daily EUR/USD, as two checks.
3. Novelty: events within 2 trading days of an earnings/results date are dropped as a check. For the 68 relevant events,
   all English headlines on the company in the 10 days before are reviewed for earlier reports of the same incident;
   those events are dropped as a check. A second, independent labelling of all 242 headlines by Suyog MC (headline text
   only, random order, no dates or returns) is compared with the first; agreement is reported and Panel C is repeated on
   events both label as relevant.
4. Dependence: main random-date test shifts ALL event dates by one common random offset (circular within the event span),
   preserving within-company spacing and same-day clustering; the independent draws are kept as a secondary check.
   Execution: entry and exit at closing prices; 0.25% each way for spread and commission; short sales charged an
   additional 1% a year borrowing fee; the XLE hedge leg is noted as near-costless and not charged.
Note, 26 Nov 2026: prior-coverage review done from headline text in the 10 days before each relevant event (LSEG, all
English headlines; 30 of 68 events had at least one day capped at 100 headlines, so coverage there is incomplete).
18 of 68 events flagged as reported earlier (list and evidence in in/prior_flags.csv). An event counts as reported earlier
if the same incident or case appeared on an earlier trading day than the event's day 0; reports minutes earlier that
fall on the same day 0 do not count. The first earnings-date download returned only annual results dates, so the
earnings check waits for quarterly dates. TotalEnergies converted to USD with the European-close EUR/USD rate.
Note, 26 Nov 2026: quarterly results dates from LSEG (TR.EPSActReportDate by fiscal quarter, plus TR.EventStartDate for results events); 23 of 242 events (8 of 68 relevant) fall within 2 trading days of a results date.
Note, 26 Nov 2026: p-values in the revised study are equal-tailed (twice the smaller tail share of the same random-date distribution used for the percentile interval), so an interval excludes zero exactly when p < 0.05 (up to the +1 correction).
Note, 26 Nov 2026: second labelling by Suyog MC received (sheet 'Answered'); labels used exactly as given. Agreement with
the first labels 93.0% (225 of 242), Cohen's kappa 0.82; 58 events labelled relevant by both, 75 by either.

Addition, 26 Nov 2026, written before the market data was downloaded: two-factor exposure check. Each stock's daily return
is regressed on XLE and the S&P 500 (SPY total return) over trading days -250 to -30; abnormal return = actual minus
a + b1*XLE + b2*SPY. Applied to the reaction and 20-day windows for the 68 relevant events, the 58 both-labeller events
and all 242 events, compared with the same common-shift random dates. Labelled as a sensitivity check.
