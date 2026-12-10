import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]   # tests/cli/test_smoke_cli.py -> csl-tools/


def run(*args):
    return subprocess.run([sys.executable, '-m', 'csl.main', *args],
                          cwd=ROOT, capture_output=True, text=True)


def test_help():
    result = run('-h')
    assert result.returncode == 0
    assert '{process,export,rtscan}' in result.stdout


def test_export_help_lists_choices():
    result = run('export', '-h')
    assert result.returncode == 0
    assert '--chrom_method' in result.stdout
