from . import _tokenize

# A value's name states its type.
line = str
value = str | int | float | bool | None
Comment = _tokenize.Comment
# Escape slashes so literal \n or \r sequences stay text instead of decoding to newlines.
_ESCAPES = str.maketrans({"\\":"\\\\",'"':'""',"\n":"\\n","\r":"\\r"})

# Join values into one CSV line ending with a newline; no values means no line.
# TODO: use CSVError subtypes for xcsv's input errors.
def serialize(*values: value) -> line | None:
	if not values: return None
	fields = []
	for idx,value in enumerate(values):
		if isinstance(value,Comment):
			if idx < len(values) - 1:
				raise ValueError("a comment must be the last token")
			fields.append(str(value))
		else:
			fields.append(_encode(value,idx))
	return ",".join(fields) + "\n"

# Pack txt into a comment token for serialize.
def comment(txt: str) -> Comment:
	return Comment("//" + txt)

# Encode one value as a CSV field.
def _encode(value:value, idx:int) -> str:
	if value is None: return ""
	if not isinstance(value,(str,int,float,bool)):
		raise TypeError(f"value {idx} must be a string or number, not {type(value).__name__}")
	txt = str(value)
	empty = not txt
	padded = txt.strip() != txt
	has_comma = "," in txt
	has_quote = '"' in txt
	has_line_break = "\n" in txt or "\r" in txt
	has_comment_prefix = txt.startswith("//")
	needs_quote = empty or padded or has_comma or has_quote or has_line_break or has_comment_prefix
	if not needs_quote: return txt
	return '"' + txt.translate(_ESCAPES) + '"'
