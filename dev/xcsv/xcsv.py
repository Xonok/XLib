"""xcsv's raw layer: one line in, its tokens out.

tokenize - split a CSV line into its tokens; an unquoted empty field is None.
"""
from ._ import _tokenize

# A value's name states its type.
line = str
token = str | None

def tokenize(line: line) -> list[token]:
	return _tokenize.tokenize(line)
