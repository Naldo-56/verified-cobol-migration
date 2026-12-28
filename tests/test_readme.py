"""The numbers in both READMEs are generated from the result files."""

import readme_results


def test_readmes_are_up_to_date():
    assert readme_results.main(["--check"]) == 0
