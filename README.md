# Chinese Astrology Calculator

An offline Four Pillars (BaZi / 八字) workbench for Windows. It separates calendar calculation, symbolic relationship rules and user-defined weighting. The application does not call an AI service or transmit birth data.

## Downloads

Windows x64 executable builds are published by GitHub Actions after regression tests and a packaged smoke test. **[Download Windows x64 EXE](https://github.com/f-ritz/numerology-astrology-calculator/releases/latest/download/Chinese_Astrology_Calculator.exe)** · [All releases](https://github.com/f-ritz/numerology-astrology-calculator/releases).

The executable is unsigned; Windows SmartScreen may warn.

## Capabilities

- **Natal:** Four Pillars, Chinese characters and transliterations, ten Heavenly Stems, twelve Earthly Branches, polarity, animal, hidden stems, Day Master and Ten Gods.
- **Element balance:** transparent weighted hidden-stem percentages and a clearly labeled heuristic support index.
- **Interactions:** six combinations, clashes, harms, breaks, pair/self punishments, triple harmony, seasonal groups, triple punishment, stem combinations and clashes. Multiple hits are preserved; transformation is not assumed.
- **Luck:** forward/reverse ten-year pillars, optional traditional sex/polarity direction, start age from exact neighboring Jie, natal interaction detail.
- **Annual:** years 1900–2099, configurable year boundary, cross-chart interactions and raw rule totals.
- **Compatibility:** all cross-chart stem/branch pairs and mixed triples. No fixed claim of romantic outcomes.
- **Electional:** date range up to 366 days, user-selected hours, rank by editable natal-versus-candidate interaction weights, detailed results.
- **Calendar:** all 24 apparent-solar-longitude terms, Chinese New Year and daily pillars.
- **Rules/settings:** editable JSON tables and weights, IANA historical time zones or explicit UTC offset, DST fold, Li Chun or civil Chinese New Year year boundary, midnight or 23:00 day rollover, optional approximate true solar time.
- **Exports:** JSON, CSV and paginated monochrome Courier PDF per calculated tab; save/load local input profiles and rule files. PDF uses English transliteration for portability.

## Calculation conventions and limits

Supported birth and search dates: Gregorian 1900–2099. Solar terms are computed with Astronomy Engine's apparent geocentric solar longitude in UTC. The lunar-calendar dependency supplies Chinese New Year dates. The CNY option uses the input civil date and changes the displayed year pillar; the month pillar always follows the Li Chun solar year. Births close to boundaries should be checked against a trusted independent ephemeris and historical time-zone source. IANA data prior to 1970 can be incomplete; fixed offsets allow explicit corrections. True solar time uses longitude and an approximate NOAA equation of time, not a high-precision local solar transit solution. Unknown birth time uses local noon for provisional date pillars and omits the hour. A Jie-boundary warning identifies ambiguous days.

Sexagenary day anchor: 2000-01-07 = Jia Zi. Rat hour spans 23:00–00:59. The selected day rollover determines the stem at late Rat hour. Traditional luck direction uses displayed year stem polarity and selected male/female convention; explicit forward/backward direction is also supported. Start age uses 3 days = 1 year, converting the fractional age into an approximate Gregorian date.

Element balance gives each visible stem one unit and each branch one unit distributed among hidden stems (1; 0.7/0.3; 0.6/0.3/0.1). Support index = peer/resource share plus or minus 10 points by month branch element. This is an illustrative heuristic, not a full traditional strength, structure, favorable element or Useful God calculation. Rule weights are editable illustrative defaults, not empirically established probabilities. Pair punishments and breaks vary by school; configure accordingly. Mixed triples are counted by pillar occurrence, not deduplicated by animal. No Na Yin, symbolic stars, full transformation qualification, event-specific electional doctrine or automated interpretive predictions are claimed.

## Run from source

Python 3.12 recommended.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python app.py
```

For Linux, install the system Tk package if needed. The Windows workflow packages Tcl/Tk, astronomy and calendar libraries, timezone data and PDF support. Internet is required to install dependencies/build, not to use the application.

## Source layout

- `bazi/engine.py` — calendar, pillars, Ten Gods, interactions, cycles and search.
- `bazi/reports.py` — deterministic exports.
- `app.py` — native-widget Tk/ttk GUI.
- `tests/test_engine.py` — calendar anchors, boundary conventions, interaction and export regression checks.

The traditional framework is offered as a research and study instrument; interpretive rules do not establish predictive accuracy. Dependencies retain their own licenses.
