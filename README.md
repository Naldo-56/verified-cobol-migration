# Verified COBOL migration

*[Version française](README.fr.md)*

**Can AI modernise an old program without changing its results, and how would you prove it?**

<!-- generated:summary -->
**300 of 300 loans identical to the cent.** On its first attempt, the large language model `claude-opus-5-5` translated a COBOL loan calculator into Python that writes the same 42,283 output lines as the original, and matches on 5,000 of 5,000 random loans in an extra stress run.
<!-- /generated:summary -->

[![The result page](docs/screenshot.png)](https://naldo-56.github.io/verified-cobol-migration/)

**See the page:** https://naldo-56.github.io/verified-cobol-migration/

The COBOL program in this repository was written for this project. It is not taken from a real bank, and all loans are fictional.

## Run everything

One command builds the container, compiles both programs, runs all tests and builds the page, without network access:

```bash
docker build -t verified-cobol-migration . && docker run --rm --network none verified-cobol-migration
```

To browse the page afterwards:

```bash
docker run --rm --network none --user "$(id -u):$(id -g)" -v "$PWD":/app -w /app \
  verified-cobol-migration make build site
python3 -m http.server --directory site 8000   # then open http://localhost:8000
```

## Method

1. **The COBOL program is the reference.** [`cobol/LOANCALC.cbl`](cobol/LOANCALC.cbl) is a small batch loan calculator, compiled with GnuCOBOL 3.1.2. When the two programs disagree, the Python is wrong. The COBOL is never edited to make a test pass.
2. **One blind first attempt.** [`tools/translate.py`](tools/translate.py) sends a large language model a five-line instruction followed by the COBOL source, and nothing else. The call has no tools and runs from an empty temporary folder, so the model sees no project file. The prompt, the raw answer and the extracted code are saved in [`attempts/01/`](attempts/01/) and never edited.
3. **Test loans built to catch the classic traps.** [`tools/generate_loans.py`](tools/generate_loans.py) builds the loans from a fixed seed, in seven categories: ordinary loans, half-cent rounding, zero and tiny rates, interest-only deferral, end-of-month and leap-year dates, limits, and rejected records. A third of each category is **hidden**: correction rounds may only show the model differences from visible loans, so the hidden score tells whether it understood the program or only patched examples.
4. **Compare every line.** [`tools/compare.py`](tools/compare.py) runs both programs on the same input and compares each output line, byte for byte. It reports matching loans and lines, the largest gap in cents, scores per category and per split. A crash or timeout is recorded as a result.
5. **Correction rounds, if needed.** Up to five rounds, each showing at most ten visible differences.
6. **Stress run.** [`tools/stress.py`](tools/stress.py) compares the final version on thousands of extra random loans from a second seed, never shown to the model.

## Results

<!-- generated:results -->
| Category | Loans | First attempt | Final version | Largest gap |
| --- | ---: | ---: | ---: | ---: |
| Ordinary | 120 | 120 / 120 | 120 / 120 | 0 ¢ |
| Rounding | 40 | 40 / 40 | 40 / 40 | 0 ¢ |
| Zero or tiny rate | 25 | 25 / 25 | 25 / 25 | 0 ¢ |
| Deferral | 35 | 35 / 35 | 35 / 35 | 0 ¢ |
| Dates | 35 | 35 / 35 | 35 / 35 | 0 ¢ |
| Limits | 20 | 20 / 20 | 20 / 20 | 0 ¢ |
| Rejected | 25 | 25 / 25 | 25 / 25 | 0 ¢ |
| Visible loans | 200 | 200 / 200 | 200 / 200 | 0 ¢ |
| Hidden loans (never shown to the model) | 100 | 100 / 100 | 100 / 100 | 0 ¢ |
| **Total** | **300** | **300 / 300** | **300 / 300** | **0 ¢** |

Output lines identical: 42,283 of 42,283 (byte-identical file: yes).

Rounds in total: 1. Final version identical to the first attempt: yes.

Stress run (seed 19590528): 5,000 / 5,000 loans, 770,817 / 770,817 lines identical (3,506 random, 767 at edge values, 727 corrupted).

Latest ECB rate (2026-10): 3.71%, both programs agree on 12 of 12 typical loans.
<!-- /generated:results -->

The page explains the traps the test loans were built to catch, with the COBOL line, the Python line and a loan where each one shows, and lets you compare both schedules for any test loan.

## Automation

| Workflow | When | What it does |
| --- | --- | --- |
| [`ci.yml`](.github/workflows/ci.yml) | Every push and pull request | Builds the container, compiles the COBOL, runs all tests, builds the page |
| [`pages.yml`](.github/workflows/pages.yml) | After CI succeeds on `main` | Publishes the page |
| [`rates.yml`](.github/workflows/rates.yml) | Monthly, and by hand | Fetches the latest euro-area mortgage rate from the ECB, runs both programs on typical loans at that rate, and commits the data only if it changed and both agree |
| Dependabot | Weekly | Updates for GitHub Actions and Python tools (Ubuntu stays on 24.04 for GnuCOBOL 3.1.2); minor and patch updates merge when tests pass |

No workflow calls a model, and the repository holds no API key.

## Repository layout

```
cobol/LOANCALC.cbl      reference program
python/loancalc.py      final translation
attempts/NN/            each attempt: prompt, raw answer, code, metadata, report
data/                   test loans and the latest ECB rate
results/stress.json     stress run summary
tools/                  generator, comparator, translation runner, site builder
site/                   static page (plain HTML, CSS and JavaScript)
tests/                  pytest suite
docs/                   original brief and notes
```

## Limits

- One small program, written for this project. Real systems have files, databases, screens, job schedulers and decades of changes.
- One model and one run. Another run could give a different translation.
- Equal results on these inputs, not a proof of equal results on every possible input.
- This does not prove that AI can migrate a full banking system.

## Licence

[MIT](LICENSE). The translation was made by a large language model; the test harness, data and page are part of this repository.
