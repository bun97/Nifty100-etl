# Sprint 4 Retro (Day 22-28) - Dashboard & Valuation

## what I built
- actual streamlit dashboard, 8 pages total: home, company profile, screener,
  peer comparison, trend analysis, sector analysis, capital allocation map,
  annual reports
- valuation module - FCF yield + flags companies as overvalued/undervalued
  compared to their own sector median P/E instead of one universal number

## what actually went well
this was the first time the project felt "real" instead of just files and
CSVs sitting around. searching a company and instantly seeing its KPIs +
10yr chart pop up felt genuinely satisfying after weeks of terminal output.

testing across different tickers (JIOFIN with barely any history, small
peer groups, extreme filter values) all held up fine without crashing -
guess all that edge case handling from sprint 2 actually paid off here.

## what messed me up
- kept accidentally running individual page files directly with python
  instead of running the main app through streamlit - wasted time on
  "missing ScriptRunContext" warnings before realizing the actual issue
- folder naming mismatch again (dashboard vs dashboards) - same kind of
  dumb typo issue as sprint 2, need to just double check folder names
  before running anything instead of assuming
- found a real bug during actual QA testing, not just coding - home page
  was using mean() for average ROE which got wrecked by a couple outlier
  companies showing 4700%+ ROE (obviously bad data somewhere upstream),
  switched to median() and it instantly looked realistic. good reminder
  that mean is fragile and median is usually the safer default for
  anything with potential outliers

## what to fix next sprint
- actually go figure out why BEL/HAL show such insane ROE numbers instead
  of just switching to median and moving on - feels like a real data
  quality gap that got papered over
- remember: only ever run `streamlit run src/dashboards/app.py`, never the
  individual page files