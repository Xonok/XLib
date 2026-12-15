"""xcsv's raw layer: CSV lines and their tokens.

tokenize - split a CSV line into its tokens; an unquoted empty field is None.
serialize - join values into one CSV line, ending with a newline.
comment - turn text into a comment token; serialize writes it raw, last.
"""
from ._ import _serialize,_tokenize

# A value's name states its type.
line = str
token = str | None
value = str | int | float | bool | None

def tokenize(line: line) -> list[token]:
	return _tokenize.tokenize(line)
def serialize(*values: value) -> line:
	return _serialize.serialize(*values)
def comment(txt: str) -> str:
	return _serialize.comment(txt)
