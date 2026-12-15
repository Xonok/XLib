"""Run xcsv's checked-in cases."""

import json
from _ import _serialize,_tokenize

_ERRORS = {"TypeError":TypeError, "ValueError":ValueError}

# Run every tokenizer case; a case is raw input and its expected tokens, or an error name.
def test_tokenize() -> None:
	with open("tokenize.json", encoding="utf-8") as file:
		cases = json.load(file)
	for raw,expected in cases:
		_check_tokenize(raw,expected)
# Run every serializer case; a case is tokens and the expected line, or an error name.
def test_serialize() -> None:
	with open("serialize.json", encoding="utf-8") as file:
		cases = json.load(file)
	for tokens,expected in cases:
		_check_serialize(tokens,expected)
# Check that serialized lines tokenize back to their tokens.
def test_roundtrip() -> None:
	with open("serialize.json", encoding="utf-8") as file:
		cases = json.load(file)
	for tokens,expected in cases:
		if not isinstance(expected, str): continue
		if not all(isinstance(token,str) or token is None for token in tokens): continue
		# A single None is written as an empty line, which tokenize reads as [].
		if tokens == [None]: continue
		roundtrip = _tokenize.tokenize(expected)
		assert roundtrip == tokens, f"{tokens!r} serialized to {expected!r}, tokenized to {roundtrip!r}"

# Check one tokenizer case: expected tokens, or an object naming the error.
def _check_tokenize(raw: object, expected: list[_tokenize.token] | dict[str, str]) -> None:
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
# Check one serializer case: expected line, or an object naming the error.
def _check_serialize(raw: list[object], expected: str | dict[str, str]) -> None:
	if isinstance(expected, dict):
		try:
			_serialize.serialize(*[_argument(token) for token in raw])
		except _ERRORS[expected["error"]]:
			return
		raise AssertionError(f"{raw!r} did not raise {expected['error']}")
	elif isinstance(expected, str):
		line = _serialize.serialize(*[_argument(token) for token in raw])
		assert line == expected, f"{raw!r} gave {line!r}, expected {expected!r}"
	else:
		raise AssertionError(f"malformed case result {expected!r}")
# Turn a comment tag into a comment token; anything else passes through.
def _argument(token: object) -> object:
	if isinstance(token, dict) and "comment" in token: return _serialize.comment(token["comment"])
	return token

if __name__ == "__main__":
	test_tokenize()
	test_serialize()
	test_roundtrip()
