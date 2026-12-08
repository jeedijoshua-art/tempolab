"""Execute production JS in macOS JavaScriptCore with controlled clocks and DOM geometry."""
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(not shutil.which('osascript'), reason='requires macOS JavaScriptCore')
def test_grid_and_transport(tmp_path):
    script = (ROOT/'tests/frontend_harness.js').read_text().split('// PRODUCTION CODE')
    path = tmp_path/'regression.js'
    path.write_text(script[0] + (ROOT/'static/grid.js').read_text() +
                    (ROOT/'static/app.js').read_text() + script[1])
    completed = subprocess.run(['osascript','-l','JavaScript',str(path)],capture_output=True,text=True)
    assert completed.returncode == 0, completed.stderr
