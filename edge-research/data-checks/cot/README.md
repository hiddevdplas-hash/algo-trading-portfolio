# CFTC COT: download, store, release times, revision bound (DESIGN A14 §2; engine owner, 2026-11-17)

| file | what |
|---|---|
| `download.json` | the 45 approved files (futures-only annual 2010–2024: Legacy, Disaggregated, TFF): URL, bytes, sha256, Last-Modified |
| `revision_bound.py` → `revision-bound.json` | A14 §2.3(a): point-in-time weekly pages vs the stored history |

## Download (user approval 2026-11-17, A14 §2.6)
- 45 files, **56,950,748 bytes**, one at a time, 2 s apart, from https://www.cftc.gov/files/dea/history/. Every size equals the HEAD
  Content-Length taken before approval, and no Last-Modified changed in between.
- Raw files: `~/Projects/Algo Trading/data/cftc-cot/`, outside the research store. Nothing from 2025/2026 and no combined futures +
  options file was downloaded.

## Research store (`~/Projects/Algo Trading/data/series-2014-2024/cot/`, built by `tools/series/build_cot.py`)
| report | rows read | stored | cut (released 2025) | first as-of | last release (UTC) | markets |
|---|---|---|---|---|---|---|
| legacy | 180,827 | 180,499 | 328 (as-of 2024-12-31) | 2010-01-05 | 2024-12-30 20:30 | 673 |
| disagg | 146,977 | 146,710 | 267 (as-of 2024-12-31) | 2010-01-05 | 2024-12-30 20:30 | 575 |
| tff | 32,931 | 32,870 | 61 (as-of 2024-12-31) | 2010-07-20 | 2024-12-30 20:30 | 98 |

- Unit test `tests/test_series.py::test_stored_series_end_before_the_locked_period`: every stored release is before 2025-01-01 00:00 UTC.
- The as-of column's label varies by year (2013–2024 Disaggregated / TFF call it `Report_Date_as_MM_DD_YYYY`; values are YYYY-MM-DD).
  Every row is cross-checked against the YYMMDD column.

## Release times (`engine/series.py`)
- **Rule:** the Friday of the as-of week, 15:30 New York, plus one business day per federal holiday or closure on that week's
  Wednesday–Friday.
- **Overrides from cftc.gov:**
  - shutdown 2013 (PR 6745-13, the later end of each catch-up week);
  - shutdown 2018–19 (PR 7864-19);
  - ION incident 2023;
  - every report revised after release, which takes its revision date (COT Historical Special Announcements).
- **Checked against CFTC's published schedules:**
  - 2014-12 → 2015-12 (archived page) and 2026: never earlier;
  - 2026: equal on every date;
  - 2015: later in 3 weeks (two revised weeks, and Veterans Day did not delay CFTC that year).
- **Last-Modified of the point-in-time archive pages** (below) agrees with the release dates, about 15:28 New York on the release day.
  This includes the 2019 catch-up (as-of 2019-02-05 posted 2019-02-22) and ION 2023 (as-of 2023-02-07 posted 2023-03-03).
- The zip of 2024 is dated 2025-01-03 15:47, CFTC's release of the as-of 2024-12-31 report. The rule says 2025-01-06: later, as intended.

## Revision bound (A14 §2.3a)
CFTC's Historical Viewable archive pages are point-in-time copies when their Last-Modified falls within 7 days of the release.
That holds for 2018-06 → 2023-10. The 2014–2018-02 pages were re-posted on 2018-01-17 / 2018-03-17, and the 2024 pages on 2024-10-22.

- **Sample:** 45 pages, read one at a time, 3 s apart.
  - Legacy short format: CME on 33 dates (3 a year, 2014–2024), NYMEX and COMEX on 6 dates each.
  - Markets: Euro FX, Yen, Pound, AUD, E-mini S&P 500, WTI crude, gold.
  - Fields: open interest, non-commercial long / short / spreading, commercial long / short, total reportable long / short,
    non-reportable long / short.
- **Point-in-time comparisons: 91 (market × week), 10 fields each; all identical** to the stored history (current vintage, including
  the 2022–2024 files re-posted 2026-01-15).
  - The other 86 comparisons (re-posted pages) are identical too.
  - No revision was found. With 0 of 91, the 95% upper bound on the share of revised market-weeks is about 3.3%. Its size can't be
    bounded beyond "none seen".
- **Not covered:**
  - the Disaggregated and TFF trader categories (same positions data, different classification);
  - point-in-time weeks before 2018-06 and in 2024.
- **For the A14 §2.3(c) stress (gatekeeper / sceptic):** the measured bound is 0. A floor perturbation (e.g. ±1% of each position, or
  one week's typical change) would be a choice, not a measurement.

## TFF revision bound (A30 item 4, 2026-12-03)
Engine owner, for IDEA-0003. Method and pass rule from DESIGN A30 item 4, fixed before the check.
Files: `revision_bound_tff.py` → `revision-bound-tff.json` (every comparison, with page URL, Last-Modified, lag to release, both
values and differences).

- **Material:**
  - CFTC's Historical Viewable archive pages for the TFF futures-only report: `financial_lf<mmddyy>.htm` under
    `cotarchives/<year>/futures/`.
  - The page name was confirmed on CFTC's per-date Historical Viewable page (`cot060419`: "Traders in Financial Futures, Futures
    Only").
  - The as-of date in each page header was checked against the plan.
  - Each block was checked for parsing: open interest = longs + spreads of the four reportable groups + nonreportable long. All 45
    passed.
- **Sample:**
  - The Legacy check's Feb / Jun / Oct grid (first as-of on or after the 1st), limited to 2018-06 → 2023-10, taking every other date.
    This gives 9 pages: 2018-06-05, 2019-02-05, 2019-10-01, 2020-06-02, 2021-02-02, 2021-10-05, 2022-06-07, 2023-02-07, 2023-10-03.
  - Each page was compared on 5 markets: 099741, 096742, 232741, 097741, 090741. That is **45 market-weeks** (A30's "about 45").
  - The sample was fixed before any comparison.
  - Pages were read one at a time, 3 s apart, with curl.
  - Before the sample, 3 orientation requests were made: the Historical Viewable index, the 2019-06-04 per-date page, and that week's
    TFF page. The last one was used only to map the page's columns to the stored ones; it is not in the sample and was not counted.
    It matched too.
- **Point-in-time:** all 9 pages have a Last-Modified within 7 days of the release (`engine/series.py`).
  - 8 pages were posted on their release day, about 15:28 New York. This includes the 2019 catch-up (posted 2019-02-22) and ION 2023
    (posted 2023-03-03).
  - The exception is 2018-06-05, posted 2018-06-15 19:21 UTC: 6.99 days after release, together with the next week's report. The
    Legacy check's page for that week has the same date and was counted there too.
  - Without that page: 40 comparisons, still enough to be usable.
- **Point-in-time comparisons: 45, covering 5 of the 5 markets. 0 had any difference.** All three fields matched exactly
  (Asset_Mgr_Positions_Long_All, Asset_Mgr_Positions_Short_All, Open_Interest_All).
  - Largest relative revision: 0 for asset-manager long, 0 for asset-manager short, and 0 for open interest.
  - With 0 of 45, the 95% upper bound on the share of revised market-weeks is about 6.4%. That assumes market-weeks are independent.
    If revisions come as whole re-posted reports, the unit is the page (0 of 9), and the bound is about 28% of report-weeks.
- **Verdict (A30 rule: ≥ 30 point-in-time comparisons across ≥ 4 of 5 markets): usable. Bound = 0 (none seen).**
  - Under A30 item 4's raise-only rule, the G2 COT stress stays at ±1%.
  - The "vintage not point-in-time for TFF" note is not triggered. The card still states "current vintage" (A14 §2.3(d)).
- **Not covered:** point-in-time weeks before 2018-06 and in 2024. Also not covered: TFF fields other than these three, and markets
  other than these five.
