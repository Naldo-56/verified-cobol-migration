# Final note for version 1: what does not work or was not tested

Last updated 2026-12-28, after the repository was published.

## What has run on GitHub

- **CI** passed on every push to `main`, and **Pages** deployed the page after it. The page is live at `https://naldo-56.github.io/verified-cobol-migration/`.
- **The monthly rate refresh** passed once, started by hand: October 2026, 3.71%, both programs agree on 12/12 loans. The rate had not changed, so it committed nothing and did not republish the page. Its first try failed safely when the ECB API timed out after 60 seconds. It now waits up to 120 seconds and tries three times.
- **Dependabot** opened two major-version updates (Ubuntu 24.04 to 26.04, pytest 8 to 9). The auto-merge workflow ran and correctly left them for a person to review. The pytest update was merged after its CI passed with pytest 9.2.0. The Ubuntu update was closed, and Dependabot now ignores Ubuntu, so the image stays on 24.04 and GnuCOBOL 3.1.2.
- **Settings:** Pages source "GitHub Actions"; auto-merge allowed; a ruleset on `main` requires the CI `test` check and blocks deletion and force pushes. Repository admins can bypass it.

## Not tested, or tested only partly

- **One trap from the brief cannot occur:** "a very low rate can become zero once truncated". With four decimals in the input, the smallest non-zero rate, 0.0001%, becomes a monthly rate of 0.00000008, not zero. Only an exact 0% reaches the zero-rate branch. The page says so.
- **Correction rounds were never exercised for real.** The first attempt matched, so `tools/translate.py --round 2` and its prompt are covered by unit tests only: hidden loans never reach the prompt, at most 10 differences, spread over categories.
- **Input the program never sees in practice:** short or long lines, Windows line endings, an empty file, a missing file. The test loans are all exactly 41 characters. The stress run corrupts field contents but not line lengths.
- **Overflow:** no test loan pushes a total past the size of its COBOL field, because the input limits keep totals small enough. Behaviour on overflow is not compared.
- **The rate commit path has never run.** When the rate changes, the workflow pushes its commit to a `rates/<month>` branch, runs CI there, then moves `main` forward once the `test` check has passed on that commit. This is needed because `main` requires the check. It will run for the first time when the ECB publishes a new month.
- **Dependabot auto-merge of a minor or patch update** has not happened yet. Only major updates have arrived so far, both reviewed by hand.
- **The keepalive step in `rates.yml`** re-enables the workflow through the GitHub API every month, to avoid the 60-day inactivity rule. This is a common practice, but it has not been observed over a real 60-day period.
- **Accessibility** was checked with a headless browser (keyboard order, no horizontal scroll at 375 pixels, no script errors) and by reading the colour choices. No screen reader was used, and no automated contrast audit was run.
- **GnuCOBOL version:** the reference results come from GnuCOBOL 3.1.2 (Ubuntu 24.04, used in Docker). Ubuntu 26.04 ships GnuCOBOL 3.2, which was not tested.

## Known limits of the result itself

- One small program written for this project, one model, one run. Another run could give a different translation.
- Equal results on 300 designed loans plus 5,000 random ones, not a proof for every possible input.
- This does not show that AI can migrate a full banking system.
