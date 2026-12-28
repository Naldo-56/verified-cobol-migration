# Final note for version 1: what does not work or was not tested

Last updated 2026-12-28, before the repository was published.

## Not done yet

- **The workflows have never run.** The repository is not on GitHub yet, so CI, Pages, the monthly rate refresh and Dependabot have only been checked locally: the YAML parses, actionlint reports no error, and the same Docker commands pass on this machine. Section 13 of the brief asks for one successful run of each.
- **The page is not published**, so the links to it in both READMEs do not work yet. They assume the address `https://naldo-56.github.io/verified-cobol-migration/`.
- **Two GitHub settings are needed** for the automation to work as described:
  - Settings → Pages → Source: "GitHub Actions".
  - Allow auto-merge, and protect `main` with the `CI / test` check required. Without that check, Dependabot's minor and patch updates would merge without waiting for the tests.

## Not tested, or tested only partly

- **One trap from the brief cannot occur:** "a very low rate can become zero once truncated". With four decimals in the input, the smallest non-zero rate, 0.0001%, becomes a monthly rate of 0.00000008, not zero. Only an exact 0% reaches the zero-rate branch. The page says so.
- **Correction rounds were never exercised for real.** The first attempt matched, so `tools/translate.py --round 2` and its prompt are covered by unit tests only: hidden loans never reach the prompt, at most 10 differences, spread over categories.
- **Input the program never sees in practice:** short or long lines, Windows line endings, an empty file, a missing file. The test loans are all exactly 41 characters. The stress run corrupts field contents but not line lengths.
- **Overflow:** no test loan pushes a total past the size of its COBOL field, because the input limits keep totals small enough. Behaviour on overflow is not compared.
- **The keepalive step in `rates.yml`** re-enables the workflow through the GitHub API every month, to avoid the 60-day inactivity rule. This is a common practice, but it has not been observed over a real 60-day period.
- **Accessibility** was checked with a headless browser (keyboard order, no horizontal scroll at 375 pixels, no script errors) and by reading the colour choices. No screen reader was used, and no automated contrast audit was run.
- **GnuCOBOL version:** the reference results come from GnuCOBOL 3.1.2 (Ubuntu 24.04, used in Docker). Ubuntu 26.04 ships GnuCOBOL 3.2, which was not tested.

## Known limits of the result itself

- One small program written for this project, one model, one run. Another run could give a different translation.
- Equal results on 300 designed loans plus 5,000 random ones, not a proof for every possible input.
- This does not show that AI can migrate a full banking system.
