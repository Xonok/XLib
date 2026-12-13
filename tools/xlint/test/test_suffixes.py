"""Tests for `xlint --suffixes`: the list the commit hook gates on.

The pre-commit hook builds its `git diff --cached` pathspecs from this output
rather than from a list of its own, which had drifted behind xlint's languages.
"""
import subprocess,sys,tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "dev" / "xtest"))
sys.path.insert(0, str(REPO))

import xtest

XLINT = REPO / "tools" / "xlint" / "xlint.py"

def _suffixes():
	"""Run `xlint --suffixes` outside any checkout; return (exit code, stdout)."""
	with tempfile.TemporaryDirectory() as folder:
		result = subprocess.run([sys.executable, str(XLINT), "--suffixes"],
			cwd = folder, capture_output = True, text = True)
	return result.returncode, result.stdout

def test_suffixes_lists_every_language_xlint_checks():
	code, out = _suffixes()
	xtest.equal(code, 0)
	suffixes = out.split()
	for suffix in (".py", ".md", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".html", ".c", ".h", ".sh"):
		xtest.true(suffix in suffixes, "%s is listed" % suffix)

def test_suffixes_needs_no_path():
	"""The hook asks before it has staged files to name, from any directory."""
	code, out = _suffixes()
	xtest.equal(code, 0)
	xtest.contains(".py", out)

if __name__ == "__main__":
	sys.exit(xtest.run(__file__))
