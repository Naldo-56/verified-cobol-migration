import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

COBOL_BIN = ROOT / "build" / "loancalc"


@pytest.fixture(scope="session")
def cobol_bin() -> Path:
    """The compiled reference program. Fails in CI or Docker if it cannot be built."""
    if not COBOL_BIN.exists():
        if shutil.which("cobc") is None:
            if os.environ.get("REQUIRE_COBOL"):
                pytest.fail("cobc not found but REQUIRE_COBOL is set")
            pytest.skip("GnuCOBOL (cobc) is not installed; run the tests in Docker")
        subprocess.run(["make", "build"], cwd=ROOT, check=True)
    return COBOL_BIN


def run_program(binary: Path, input_path: Path, tmp_path: Path) -> list[str]:
    out = tmp_path / "out.txt"
    env = dict(os.environ, LOANIN=str(input_path), LOANOUT=str(out))
    subprocess.run([str(binary)], env=env, check=True, timeout=120)
    return out.read_text(encoding="ascii").splitlines()


@pytest.fixture(scope="session")
def cobol_output(cobol_bin, tmp_path_factory) -> list[str]:
    """COBOL output for the 300 test loans."""
    return run_program(cobol_bin, ROOT / "data" / "loans.txt", tmp_path_factory.mktemp("cobol"))
