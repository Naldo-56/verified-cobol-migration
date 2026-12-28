# Verified COBOL migration: build brief

> This is the original brief for version 1, kept for reference. The public overview is in the [README](../README.md).
>
> **Changes from the original brief, decided during the project:**
> - The model that made the translation is described as "a large language model". Its exact id is kept locally and not published (sections 2, 6 and 10).
> - The notes for posts (section 14) are kept outside the repository.
> - The appendix is replaced by a link to [`cobol/LOANCALC.cbl`](../cobol/LOANCALC.cbl), which is an exact copy of it.

## 1. What we are building

An AI model translates a COBOL loan calculator into Python. A test suite then runs both programs on the same 300 loans and compares every output line. A public web page shows what the model got wrong on its first attempt, if anything, and the final result.

**The question it answers:** "Can AI modernise an old program without changing its results, and how would you prove it?"

**Who it is for:** recruiters looking for an AI engineer, and clients who still depend on old software. Both should understand the page in under a minute, without knowing COBOL.

**Suggested repository name:** `verified-cobol-migration`, public, under the MIT licence.

## 2. Rules that must hold

1. **The COBOL program is the reference.** When the two programs disagree, the Python is wrong. Never edit the COBOL to make a test pass.
2. **The first attempt is real.** It comes from a separate model call that sees only the COBOL source (section 6). Save it unedited, even if it is perfect or does not run. Do not write it yourself, because you have read this brief.
3. **No invented results.** Every number on the page and in the README is read from a generated results file.
4. **If the first attempt has no errors, say so.** Do not provoke an error to get a better story.
5. **No secrets.** No API key in the repository or in GitHub Actions. CI never calls a model.
6. **Fictional or public data only.** No client code, names or documents.
7. **Ask me before** creating the GitHub repository, pushing, making it public or turning on GitHub Pages.

## 3. Stack

| Part | Choice |
| --- | --- |
| Reference program | COBOL, compiled with GnuCOBOL 3 (`gnucobol3` on Ubuntu) |
| Translated program | Python 3.12 or later, standard library only, `decimal` for money |
| Tests | pytest |
| Same environment everywhere | Docker |
| Web page | One static page in plain HTML, CSS and JavaScript, no framework |
| Automation | GitHub Actions, Dependabot, GitHub Pages |

## 4. Repository layout

```
cobol/LOANCALC.cbl           reference program, copied from the appendix
python/loancalc.py           final translation
attempts/01/                 first attempt, never edited afterwards
    prompt.md                exact prompt sent
    response.md              raw model answer
    loancalc.py              code extracted from the answer
    meta.json                model id, date, command used
    report.json              comparison result
attempts/02/ ...             one folder per correction round
data/loans.txt               the 300 test loans
data/loans.json              the same loans, with a category and a readable description
tools/generate_loans.py      builds data/ from a fixed seed
tools/compare.py             runs both programs and writes the report
tools/translate.py           calls the model, run by hand only
tools/build_site.py          turns the reports into site data
tools/ecb_rates.py           monthly rate refresh
site/                        static page
tests/
.github/workflows/
Dockerfile
```

## 5. The reference program

The full source is in [`cobol/LOANCALC.cbl`](../cobol/LOANCALC.cbl). It was written for this project and is not taken from a real bank. The public README must say so.

It reads the file named by the environment variable `LOANIN` and writes the file named by `LOANOUT`:

```bash
cobc -x -o build/loancalc cobol/LOANCALC.cbl
LOANIN=data/loans.txt LOANOUT=build/cobol.out ./build/loancalc
```

### Input: one loan per line, 41 characters

| Position | Length | Field | Format |
| --- | --- | --- | --- |
| 1-6 | 6 | Loan id | Text |
| 7-17 | 11 | Amount | 9 digits + 2 decimals, no decimal point |
| 18-23 | 6 | Yearly rate in % | 2 digits + 4 decimals |
| 24-26 | 3 | Term in months | Integer |
| 27-28 | 2 | Deferral in months (interest only) | Integer |
| 29-33 | 5 | Yearly insurance rate in % | 1 digit + 4 decimals |
| 34-41 | 8 | Start date | YYYYMMDD |

### Output: one `H` line per loan, 63 characters

| Position | Length | Field |
| --- | --- | --- |
| 1 | 1 | `H` |
| 2-7 | 6 | Loan id |
| 8-9 | 2 | Status |
| 10-20 | 11 | Monthly payment, without insurance |
| 21-29 | 9 | Monthly insurance |
| 30-40 | 11 | Total interest |
| 41-51 | 11 | Total insurance |
| 52-63 | 12 | Total paid |

### Output: one `D` line per instalment of an accepted loan, 60 characters

| Position | Length | Field |
| --- | --- | --- |
| 1 | 1 | `D` |
| 2-7 | 6 | Loan id |
| 8-10 | 3 | Instalment number |
| 11-18 | 8 | Due date, YYYYMMDD |
| 19-29 | 11 | Interest |
| 30-40 | 11 | Principal |
| 41-49 | 9 | Insurance |
| 50-60 | 11 | Remaining balance |

All amounts have 2 implied decimals. Each `H` line is followed by its `D` lines, and loans keep their input order.

### Status codes, checked in this order

| Code | Meaning |
| --- | --- |
| 00 | Accepted |
| 10 | A numeric field contains something other than digits |
| 20 | Amount below 100 or above 5,000,000 |
| 25 | Yearly rate above 20% or insurance rate above 5% |
| 30 | Term outside 1 to 360 months |
| 40 | Deferral is not shorter than the term |
| 50 | Invalid date, or year outside 1950 to 2099 |

### Behaviour that a translation can easily miss

Use this list to design tests and explain errors. **Never include it in the prompt for the first attempt.**

- The monthly rate is truncated to 8 decimals, not rounded.
- The compound factor is truncated to 9 decimals at every step of the loop.
- Payment, interest and insurance are rounded half away from zero. Python's `round()` and the default `decimal` mode round half to even.
- The last instalment repays the whole remaining balance, so its principal can differ from the others.
- The due day comes from the original start day. A loan started on the 31st goes 28 or 29 February, then back to 31 March.
- A very low rate can become zero once truncated, which selects the zero-rate branch.

### Reference results

These lines come from the reference program, run with GnuCOBOL 3.1.2 on Ubuntu 24.04. Turn them into the first test, to confirm that your copy compiles and behaves the same. They are in [`tests/reference/`](../tests/reference/).

A quick independent check: the exact annuity formula gives 1159.9194 for loan 1 and 577.8053 for loan 3. The program returns 1159.92 and 577.81.

An exact match is achievable: a throwaway Python port matched this program on all 55,500 output lines from 2,011 varied loans, 319 of them accepted. It is not included here, so that it cannot influence the translation.

## 6. The translation experiment

### First attempt

`tools/translate.py` makes one model call with no tools, no access to the repository and no project context. It can use a model provider's command line in print mode or its API. Check the current options in the official documentation, and run it from an empty temporary folder so that no project file is picked up.

Send this prompt, followed by the COBOL source and nothing else:

```
Translate this COBOL program to Python 3.12.
The Python program must produce exactly the same output file, byte for byte,
for any input file. Use only the standard library.
Read the input path from the environment variable LOANIN and the output path
from LOANOUT. Reply with one Python code block and nothing else.
```

Save the prompt, the raw answer, the exact model id and the date. Run the comparison before anyone changes the code.

### Correction rounds

1. Split the 300 loans into 200 **visible** loans and 100 **hidden** loans, with the same mix of categories.
2. If there are differences, start a new call containing the COBOL source, the last Python version and at most 10 differences from the visible loans.
3. Save each round in its own folder. Stop at zero differences, or after 5 rounds.
4. Never show the model a hidden loan. The hidden score tells us whether it understood the program or only patched the examples.
5. After 5 rounds with differences left, stop and show me. We then decide whether a person fixes it, and the page says so.

Read any generated code before running it, and run it in the Docker container without network access.

## 7. The 300 test loans

`tools/generate_loans.py` uses a fixed seed, so it always produces the same files.

| Category | Loans | Purpose |
| --- | --- | --- |
| Ordinary | 120 | Realistic amounts, rates and terms |
| Rounding | 40 | Small amounts and results close to half a cent |
| Zero or tiny rate | 25 | Zero-rate branch and truncation |
| Deferral | 35 | Interest-only months, up to term minus 1 |
| Dates | 35 | Start on the 29th, 30th and 31st, leap years, year changes |
| Limits | 20 | 1 and 360 months, 100 and 5,000,000, 20% |
| Rejected | 25 | Every status code, and records with several errors |

## 8. Tests

- The COBOL program gives the reference results in section 5.
- For ordinary loans, the COBOL payment is within 0.01 of the exact annuity formula, computed separately in high precision.
- For every accepted loan, the principal amounts add up to the loan amount and the final balance is zero.
- The final Python output is identical to the COBOL output for all 300 loans.
- The generator gives the same files twice.
- The comparator detects a deliberately changed cent, a missing line and an extra line.
- `attempts/01/report.json` is reproducible from the saved first attempt.

`tools/compare.py` reports, for each attempt: loans that match, lines that match, largest difference in cents, results per category, and separate visible and hidden scores. If a program crashes or times out, that is a result to record, not to hide.

## 9. The public page

One page, in English with a French switch, readable on a phone. In this order:

1. **The result in one sentence**, with the final score out of 300.
2. **First attempt against final version**, per category.
3. **What went wrong**, one short card per kind of error: the COBOL line, the Python line, one loan where it shows and the difference in cents. If there was no error, explain which traps were tested instead.
4. **Try a loan:** pick one of the 300 loans and see both schedules side by side, with differences highlighted. Results are precomputed, so there is no server.
5. **How it works**, in three steps, with a link to the repository.
6. **Limits:** one small program written for this project, one model, one run. This does not prove that AI can migrate a full banking system.

Keep the design sober: one accent colour, readable tables, no stock images. Check keyboard navigation, contrast and a 375-pixel-wide screen.

## 10. Public README

Written in English, with a French version in `README.fr.md`. Contents: the result in one sentence, a screenshot, a link to the page, how to run everything with one Docker command, the method, the measured results, the limits, and the licence. State that the translation was made by a large language model.

## 11. CI/CD

Automated pushes must bring something useful. No empty commits.

| Workflow | When | What it does |
| --- | --- | --- |
| `ci.yml` | Every push and pull request | Compiles the COBOL, runs all tests, builds the page |
| `pages.yml` | After CI succeeds on `main` | Publishes the page |
| `rates.yml` | Monthly, and by hand | Fetches the latest euro-area mortgage rate, runs both programs on 12 typical loans at that rate, and commits the data if it changed and both agree |
| Dependabot | Weekly | Proposes updates for GitHub Actions, Docker and Python tools. Minor and patch updates merge only when tests pass |

Points to handle:

- **Rates:** use the European Central Bank's public API, which documents no API key. Its base address appears to be `https://data-api.ecb.europa.eu/service`, and the rates are in the `MIR` dataset. Confirm the address and the exact series key for "cost of borrowing for households for house purchase" in the ECB documentation. Show the rate's month and the source on the page.
- **Failure:** if the API fails or the two programs disagree, the workflow fails and commits nothing.
- **Publishing after an automated commit:** a commit made with the default `GITHUB_TOKEN` does not start other workflows. Make `rates.yml` run the tests and call the publishing workflow itself.
- **Permissions:** give each workflow the minimum it needs. Use current versions of the official actions, checked in their documentation.
- **Inactivity:** GitHub disables scheduled workflows in public repositories after 60 days without repository activity. The monthly commit normally prevents this, but a month with an unchanged rate commits nothing.

## 12. Order of work

1. Copy the COBOL program, compile it and check the reference results.
2. Write the loan generator, the comparator and their tests.
3. **Stop and show me** the test loans and the exact translation command.
4. Run the first attempt and save it. Then run the correction rounds.
5. **Stop and show me** the results, before any text is written about them.
6. Build the page, then the public README.
7. Add the workflows.
8. **Stop and ask** before creating the repository, pushing or publishing.

Use small commits with clear messages.

## 13. Version 1 is finished when

- [ ] One Docker command compiles both programs, runs all tests and passes.
- [ ] The final Python version matches the COBOL on all 300 loans, or the remaining differences are explained on the page.
- [ ] The untouched first attempt and its report are in the repository.
- [ ] The page works on a phone and shows only generated numbers.
- [ ] All workflows have run successfully once.
- [ ] A final note lists what does not work or was not tested.

Out of scope for version 1: other COBOL programs, several models compared, a live model call on the page, user accounts.

## 14. Notes for posts

Keep notes as you work: the first-attempt score, each error with its real lines of code, the number of rounds, and one screenshot. Write only what the reports show. Do not claim previous COBOL experience: the honest angle is an AI engineer testing what a model can do with a language from another era.
