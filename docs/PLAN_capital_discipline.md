# Capital discipline on a wider sample: test plan fixed in advance

Copied from the Plan_frozen sheet of the Bloomberg request workbook (pull 14).

**Written.** 19 Nov 2026, before any of this data was seen. Not to be changed after the data arrives.

**Question.** Did oil and gas companies that showed more capital discipline (more free cash flow, more cash returned, less reinvestment) earn more than comparable companies?

**Universe.** Members of the S&P Oil & Gas Exploration & Production Select Industry Index (SPSIOP, the index XOP tracks) and the S&P 500 Energy Index (S5ENRS) at each December year-end, 2018-2025, in GICS sub-industries Integrated Oil & Gas, Oil & Gas Exploration & Production, or Oil & Gas Refining & Marketing. Equipment, services, storage, transport and coal are excluded. Members who later leave the index or are acquired stay in for the year they were selected.

**Business types.** Integrated, Producer (E&P), Refiner (Refining & Marketing).

**Information timing.** Portfolios formed at the start of April of year y+1 using fiscal year y. For firms whose fiscal year does not end in December, fiscal year y-1 is used. Market value at December y. Held April y+1 to March y+2 (last window ends Oct 2026).

**Main signal.** Capital discipline score = average of three percentile ranks within business type: (1) free cash flow / market value (higher = better), (2) (dividends paid + buybacks) / market value (higher = better), (3) capex / cash from operations (lower = better). Needs at least 2 of the 3.

**Second signal.** Free cash flow / market value alone (one ratio, checks whether the score adds anything).

**Portfolio.** Within each type, the top half by score (floor(n/2) firms, types with at least 2 firms). Equal weight, rebalanced monthly, 0.25% cost per dollar traded including the first build.

**Comparator.** Same business-type weights spread equally across every eligible firm in each type (same method as the cheaper-within-type test).

**Tests.** Net monthly return difference vs the comparator, annualised, with 95% Newey-West interval; shuffle test (score shuffled within type, 1,000 times); XLE beta; results for all firms and separately for firms NOT in the original 33 (the genuinely new evidence).

**Returns.** TOT_RETURN_INDEX_GROSS_DVDS in USD. A missing return is never set to zero; firms are held until their last available month.

**Change before data.** 23 Nov 2026: universe switched from MSCI ACWI Energy to the two S&P indices above because MSCI membership history is not available on the terminal (Field Not Applicable). No data had been seen. Non-US firms now enter only through the original 33-company sample.

**Reporting.** Whatever the result. No change of signal, ratios, timing, universe or weights after seeing results.
