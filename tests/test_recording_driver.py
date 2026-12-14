"""One recording driver: the moves and the chapter clock every recording imports
(UR15)."""

import shutil
import subprocess
from pathlib import Path

import pytest


@pytest.mark.skipif(not shutil.which("node"), reason="node is not on PATH")
def test_the_moves_and_the_chapter_clock_ur15():
    test = Path(__file__).parent / "js" / "driver.test.mjs"
    run = subprocess.run(
        ["node", "--test", str(test)], capture_output=True, text=True, encoding="utf-8"
    )
    assert run.returncode == 0, run.stdout + run.stderr
