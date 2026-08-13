# Sprint 5 Retro (Day 29-35) - NLP, Cash Flow Intelligence & PDF Reports

## what I built
- text parser for analysis.xlsx - pulled real numbers out of messy strings
  like "10 Years:   21%" using regex, correctly rejected stuff like "TTM: 47%"
  instead of guessing what it meant
- auto pros/cons generator - 12 pro rules + 12 con rules based on KPI
  thresholds (ROE>20%, debt free, negative FCF etc), generated 389 pros/cons
  across the universe instead of just the ~8 companies that had them manually
- extended cash flow intelligence - FCF conversion rate, distress pattern
  detection (negative CFO + raising money = red flag), deleveraging
  detection, and FCF CAGR reusing the same edge-case logic from sprint 2
- PDF report generator using reportlab - 92 individual company tearsheets +
  one portfolio summary PDF with all companies and a trend column

## what actually went well
seeing 92 actual PDF files generate with zero failures felt genuinely
satisfying, this is the first deliverable that looks like something you'd
actually hand to someone instead of a csv or database table.

also liked that the distress pattern stuff isnt just theoretical - it
actually flagged 141 real company-years as distressed, which is a proper
signal not just a made up feature.

## what messed me up
- unicode arrows (up/down/flat symbols) showed as broken triangle boxes in
  the PDF bc reportlab's default font cant render them. switched to plain
  text labels instead, obvious in hindsight but wasted a round trip
- same duplicate row issue keeps popping up (92 companies becoming 93/100
  somewhere in a join) - havent actually root caused it yet, keep just
  noting it and moving on which isnt great

## what to fix next sprint
- actually hunt down that duplicate company issue properly instead of
  letting it slide every time it shows up
- when using non-standard characters/symbols in generated files (pdf, etc)
  test render first before assuming it'll just work