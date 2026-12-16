"""Tests for xlint.py — comma spacing in unpacking and calls.

Unpacking targets are always compact: no space after the separator comma.
Calls are compact only between two simple positional arguments — bare names or
literals; keyword arguments and dense arguments are left to readability.
"""
import argparse,sys,tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "dev" / "xtest"))
sys.path.insert(0, str(REPO))

import xtest
from tools.xlint import xlint

def messages(problems):
	return sorted(item[-1] for item in problems)

def test_the_example_reports_unpacking_and_call():
	problems = xlint.check_comma_space(["txt, i = _quoted(line, i)"])
	xtest.equal(messages(problems), ["space after comma in call", "space after comma in unpacking"])

def test_unpacking_target_never_allows_a_space():
	lines = [
		"a, b = pair",
		"for a, b in cases:",
		"\tpass",
		"(a, b), c = value",
		"[a, b] = value",
	]
	xtest.equal(messages(xlint.check_comma_space(lines)), ["space after comma in unpacking"] * 4)

def test_dotted_unpacking_target_is_still_flagged():
	problems = xlint.check_comma_space(["obj.a, obj.b = pair"])
	xtest.equal(messages(problems), ["space after comma in unpacking"])

def test_multiline_and_trailing_commas_are_clean():
	xtest.equal(xlint.check_comma_space(["(a,", "\tb) = pair"]), [])
	xtest.equal(xlint.check_comma_space(["(a,b,) = pair"]), [])

def test_simple_call_arguments_are_flagged():
	lines = ["_quoted(line, i)", "isinstance(line, str)", "line.startswith(\"//\", i)"]
	xtest.equal(messages(xlint.check_comma_space(lines)), ["space after comma in call"] * 3)

def test_multiple_simple_call_commas_report_once_per_line():
	xtest.equal(messages(xlint.check_comma_space(["f(a, b, c)"])), ["space after comma in call"])

def test_keyword_arguments_are_left_alone():
	lines = ["f(a, flush=True)", "f(a=1, b=2)", "f(a, b=1)"]
	xtest.equal(xlint.check_comma_space(lines), [])

def test_dense_arguments_are_left_alone():
	lines = ["f(a.b, c)", "f(a, b.c)", "f(g(x), y)", "f(a + b, c)", "f(a[0], b)", "f(a, *args)"]
	xtest.equal(xlint.check_comma_space(lines), [])

def test_commas_in_strings_and_comments_are_ignored():
	lines = ["f(\"a, b\")", "f(a, b)  # note, here"]
	xtest.equal(messages(xlint.check_comma_space(lines)), ["space after comma in call"])

def test_definitions_and_annotations_are_left_alone():
	lines = ["def _quoted(line: line, idx: int) -> tuple[token, int]:", "\tpass"]
	xtest.equal(xlint.check_comma_space(lines), [])

def test_unparseable_file_reports_nothing():
	xtest.equal(xlint.check_comma_space(["def broken("]), [])

def test_non_ascii_text_before_the_comma_does_not_hide_the_finding():
	xtest.equal(xlint.check_comma_space(["é, b = pair"]),
		[(1, "space after comma in unpacking")])

def _flags(**overrides):
	flags = {attr: False for _,attr in xlint._io._BUILTIN_DISABLES}
	flags.update(overrides)
	return argparse.Namespace(**flags)

def test_check_file_wires_the_rule_and_its_disable_flag():
	with tempfile.TemporaryDirectory() as folder:
		path = Path(folder) / "sample.py"
		path.write_text("x, y = f(a, b)\n", encoding="utf-8")
		enabled = xlint.check_file(path, _flags())
		disabled = xlint.check_file(path, _flags(no_comma_space=True))
	xtest.equal(messages(enabled), ["space after comma in call", "space after comma in unpacking"])
	xtest.equal(messages(disabled), [])

if __name__ == "__main__":
	sys.exit(xtest.run(__file__))
