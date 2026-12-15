# A value's name states its type.
line = str
value = str | int | float | bool | None
_ESCAPES = str.maketrans({"\\":"\\\\", '"':'""', "\n":"\\n", "\r":"\\r"})
# Marks a comment token, written raw to the end of the line.
class _Comment(str):
	pass

# Pack txt into a comment token for serialize.
def comment(txt: str) -> str:
	if "\n" in txt or "\r" in txt:
		raise ValueError("a comment cannot contain a newline")
	return _Comment("//" + txt)
# Join values into one CSV line ending with a newline.
def serialize(*values: value) -> line:
	fields = []
	for idx,value in enumerate(values):
		if isinstance(value,_Comment):
			if idx < len(values) - 1:
				raise ValueError("a comment must be the last token")
			fields.append(str(value))
		else:
			fields.append(_encode(value,idx))
	return ",".join(fields) + "\n"

# Encode one value as a CSV field.
def _encode(value: value, idx: int) -> str:
	if value is None: return ""
	if not isinstance(value,(str,int,float,bool)):
		raise TypeError(f"value {idx} must be a string or number, not {type(value).__name__}")
	txt = str(value)
	needs_quote = not txt or txt.strip() != txt or any(c in txt for c in ',"\n\r') or txt.startswith("//")
	if not needs_quote: return txt
	return '"' + txt.translate(_ESCAPES) + '"'
