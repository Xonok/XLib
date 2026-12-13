"""Tests for the xlint pre-commit hook: every staged language xlint checks.

The hook used to carry its own suffix list, and it fell behind xlint's: a
staged `.js`/`.ts`/`.html` file was never passed to xlint, so those rules were
enforced only by hand. The hook now asks xlint for its suffixes, and these
tests drive the hook the way git does — a real repository with a real index.
"""
import os,subprocess,sys,tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "dev" / "xtest"))
import xtest

HOOK = REPO / "tools" / "hooks" / "pre-commit"

# One staged file per language xlint gained after the hook was written, with
# the rule each must be caught by.
CASES = (
	("bad.js", "var x = 1; \n", "js-trailing"),
	("bad.ts", "let x: number = 1; \n", "js-trailing"),
	("bad.html", "<div> \n</div>\n", "html-trailing"),
)

def _repo(folder, files):
	"""A fresh git repository with `files` staged; return its path."""
	root = Path(folder) / "repo"
	root.mkdir()
	subprocess.run(["git", "init", "-q", str(root)], check = True, capture_output = True)
	for name, content in files.items():
		path = root / name
		path.parent.mkdir(parents = True, exist_ok = True)
		path.write_text(content, encoding = "utf-8")
	subprocess.run(["git", "-C", str(root), "add", "-A"], check = True, capture_output = True)
	return root

def _hook(root):
	"""Run the pre-commit hook in `root`; return (exit code, output)."""
	env = dict(os.environ, XLIB = str(REPO))
	proc = subprocess.run(["sh", str(HOOK)], cwd = str(root), capture_output = True, text = True, env = env)
	return proc.returncode, proc.stdout + proc.stderr

def test_a_staged_file_of_every_language_xlint_checks_blocks_the_commit():
	for name, content, rule in CASES:
		with tempfile.TemporaryDirectory() as folder:
			root = _repo(folder, {name: content})
			code, out = _hook(root)
			xtest.equal(code, 1, "%s must block the commit: %s" % (name, out))
			xtest.contains(rule, out)

def test_a_clean_staged_set_passes():
	files = {"good.js": "var x = 1;\n", "good.html": "<div>\n</div>\n", "good.md": "# title\n"}
	with tempfile.TemporaryDirectory() as folder:
		root = _repo(folder, files)
		code, out = _hook(root)
		xtest.equal(code, 0, "a clean commit passes: %s" % out)

def test_an_unlinted_suffix_is_left_alone():
	"""The hook's scope is xlint's scope: a suffix xlint does not check passes."""
	with tempfile.TemporaryDirectory() as folder:
		root = _repo(folder, {"data.json": '{"a":  1}\n'})
		code, out = _hook(root)
		xtest.equal(code, 0, "a staged .json file is not xlint's business: %s" % out)

if __name__ == "__main__":
	sys.exit(xtest.run(__file__))
