"""xcsv's raw layer: CSV lines and their tokens.

tokenize - split a CSV line into its tokens; None (no line) gives [], an empty field is None.
serialize - join values into one CSV line ending in a newline; no values gives None.
comment - turn text into a comment token; serialize writes it raw, last.
Comment - the comment token type; tokenize returns it and comment(txt) makes it.
"""
from ._ import _serialize,_tokenize

# A value's name states its type.
line = str
token = str | None
value = str | int | float | bool | None
Comment = _tokenize.Comment

def tokenize(line: line | None) -> list[token]:
	return _tokenize.tokenize(line)
def serialize(*values: value) -> line | None:
	return _serialize.serialize(*values)
def comment(txt: str) -> Comment:
	return _serialize.comment(txt)
