"""The numbers in both READMEs are generated from the result files."""

import readme_results


def test_readmes_are_up_to_date():
    assert readme_results.main(["--check"]) == 0


def test_both_readmes_have_every_generated_block():
    for path in readme_results.READMES.values():
        text = path.read_text(encoding="utf-8")
        for name in readme_results.BLOCKS:
            assert f"<!-- generated:{name} -->" in text and f"<!-- /generated:{name} -->" in text
