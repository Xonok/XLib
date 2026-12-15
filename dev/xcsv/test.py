"""Run the tokenizer's checked-in cases."""

import json
from _ import _tokenize

_ERRORS = {"TypeError":TypeError, "ValueError":ValueError}

# Run every case; a case is a raw input and its expected tokens, or an error name.
def test_tokenize() -> None:
	with open("tokenize.json", encoding="utf-8") as file:
		cases = json.load(file)
	for raw,expected in cases:
		_check_case(raw,expected)

# Check one case: expected tokens, or an object naming the error.
def _check_case(raw: object, expected: list[_tokenize.token] | dict[str, str]) -> None:
	if isinstance(expected, dict):
		try:
			_tokenize.tokenize(raw)
		except _ERRORS[expected["error"]]:
			return
		raise AssertionError(f"{raw!r} did not raise {expected['error']}")
	elif isinstance(expected, list):
		tokens = _tokenize.tokenize(raw)
		assert tokens == expected, f"{raw!r} gave {tokens!r}, expected {expected!r}"
	else:
		raise AssertionError(f"malformed case result {expected!r}")

if __name__ == "__main__":
	test_tokenize()
