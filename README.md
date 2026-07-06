# numerology-astrology-calculator

a calculator that generates numerology/chinese astrology results and reports

if you watch GG33 this is the type he yaps about so props to him for popularizing this

update 6/4/2026 - this is still underway, I'll build it out more when I have more time, other projects take precedence

update 6/18/2026. Getting some stuff together.

# Chinese Astrology PDF Generator

Generate Chinese astrology personality reports as PDF files.

---

## Features

- Chinese Zodiac Sign Calculation
- Personality Traits
- Strengths
- Challenges
- Compatibility Report
- Personal Year Forecast
- PDF Export

---

## Requirements

Install Node.js:

https://nodejs.org

Verify installation:

```bash
node -v
npm -v
```

---

## Installation

Clone project:

```bash
git clone https://github.com/f-ritz/numerology-astrology-calculator.git
```

Open project folder:

```bash
cd numerology-astrology-calculator
```

Install dependencies:

```bash
npm install
```

---

## Project Structure

```text
astro-report/

data/
├── animals.json
├── compatibility.json
├── personal-years.json

src/
├── zodiacCalculator.js
├── reportEngine.js

reports/

package.json
README.md
```

---

## Generate a Report

Run:

```bash
node src/reportGenerator.js 17-08-1990
```

Example:

```bash
node src/reportGenerator.js 23-04-1988
```

---

## Output

Generated file:

```text
reports/17-08-1990.pdf
```

---

## Supported Date Format

```text
DD-MM-YYYY
```

Examples:

```text
01-01-2000
17-08-1990
31-12-1985
```

---

## Install New Dependencies

Equivalent to Python requirements.txt:

```bash
npm install PACKAGE_NAME
```

Example:

```bash
npm install pdfkit
```

To update package.json automatically:

```bash
npm install pdfkit --save
```

---

## Future Roadmap

- Web Interface
- React Frontend
<!-- - Advanced Forecasting -->
- GG33-style Zodiac Report
- Multi-page PDF Layout
  <!-- - Desktop App (Electron/Tauri) -->
  <!-- - AI-generated Interpretations -->

```

```

## This is description of attributes of zodiacs in compatibility.json.

Great aspects - are "Trines"
Good aspects - are "Secret Friends"
Bad aspects - are for "Six harms"
Enemy aspects - are for "Oppositions"
Super enemy aspects - are "Punishments"
Self-punishment signs are marked with 'yes/no' toggle.

<!-- Why Ram is Goat? -->
<!-- "Best" is Trine. "Challending" - is Oppositions. -->
