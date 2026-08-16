# Sprint 6 Retro (Day 36-45) - Clustering, API, Testing & Final Delivery

## what I built
- KMeans clustering - grouped all companies into 5 clusters based on
  financial profile (ROE, D/E, NPM, asset turnover), had to winsorize the
  data first bc a couple outlier companies were completely wrecking the
  clusters before that
- full REST API with fastapi - 16 endpoints, interactive docs, health check,
  screener, peer comparison, tearsheet download, all of it
- 16 more tests on top of what I already had, sitting at 73 total now
- integration test comparing API vs database directly, plus a load test
- analyst guide PDF documenting setup, all 8 dashboard screens, screener
  presets, API endpoints AND the actual known limitations honestly instead
  of pretending everything's perfect
- final acceptance criteria check against all 20 gates from the spec

## what actually went well
finally properly fixed that duplicate company count bug that kept showing
up since sprint 5 (92 becoming 93/100 in different places). turned out 8
orphan companies from way back on day 3 were quietly getting included in
financial_ratios and poisoning every downstream count - clustering, pros
cons generator, all of it. found the actual root cause instead of just
noting it again and moving on like I did the last 3 times it showed up.
genuinely satisfying to trace it all the way back and fix it at the source
instead of patching each symptom separately.

also found and fixed a real performance issue during load testing - api
was taking ~2.2 seconds per request which is way too slow, turned out to
be a windows networking quirk with resolving "localhost" specifically, not
even my code's fault. switching to 127.0.0.1 dropped it to ~0.13s. wouldnt
have found that without actually load testing instead of assuming it's fine
bc individual requests felt fast enough manually.

## what messed me up
- typos in filenames strike again - "intergration_test.py" instead of
  "integration_test", "n1p" folder instead of "nlp" (1 vs l, barely
  noticeable). at this point this is clearly my most consistent bug pattern
  across the whole project, not just today
- kept running commands in the same terminal that was supposed to be
  running the API server, killing it accidentally, then confused why
  requests were getting refused

## what to fix if I ever do this again
- slow down and actually read filenames back before running commands,
  especially anything with numbers/letters that look similar
- when something needs two things running at once (server + test), open
  and clearly label two terminals from the start instead of reusing one

## overall - 45 days, done
started not knowing what a python function was, ended with a working etl
pipeline, validated database, full ratio engine, screener, 8-screen
dashboard, pdf reports for all 92 companies, ml clustering, a rest api,
73 passing tests, and real documentation. genuinely proud of this one.