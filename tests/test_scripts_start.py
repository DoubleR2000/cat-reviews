"""Every published script still finds what it imports: a reader must be able to run it.

Each is loaded the way `python script.py` loads it, in its own process, but its main() does not run.
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPLICATIONS = Path(__file__).resolve().parents[1] / "replications"
LOAD = "import runpy, sys; sys.path[0] = sys.argv[2]; runpy.run_path(sys.argv[1])"


def _why_it_fails(script):
    loaded = subprocess.run([sys.executable, "-B", "-c", LOAD, str(script), str(script.parent)],
                            capture_output=True, text=True)
    return loaded.stderr.strip().splitlines()[-1] if loaded.returncode else None


def test_every_published_script_starts():
    scripts = sorted(REPLICATIONS.glob("*/*.py"))
    assert scripts
    with ThreadPoolExecutor(6) as pool:
        reasons = dict(zip(scripts, pool.map(_why_it_fails, scripts)))
    broken = {f"{s.parent.name}/{s.name}": why for s, why in reasons.items() if why}
    assert not broken
