## /_/_tokenize.py
# A value's name states its type.
__tokenizeline = str
__tokenizetoken = str | None
__tokenize_ESCAPES = {"\\n":"\n","\\r":"\r","\\\\":"\\"}
# Marks a comment token, written raw to the end of the line.
class __tokenizeComment(str):
	def __new__(cls,txt: str):
		if not txt.startswith("//"):
			raise ValueError("a comment must start with //")
		if "\n" in txt or "\r" in txt:
			raise ValueError("a comment cannot contain a newline")
		return super().__new__(cls,txt)

# Split one CSV line into its tokens; a missing line gives [], an empty field None.
def __tokenizetokenize(line: __tokenizeline | None) -> list[__tokenizetoken]:
	if line is None: return []
	if not isinstance(line,str):
		raise TypeError(f"line must be a string, not {type(line).__name__}")
	line = __tokenize_strip_eol(line)
	tokens = []
	i = 0
	while i < len(line):
		i = __tokenize_skip_space(line,i)
		if line.startswith("//",i):
			tokens.append(__tokenizeComment(line[i:].rstrip()))
			return tokens
		if line.startswith('"',i):
			txt,i = __tokenize_quoted(line,i)
		else:
			txt,i = __tokenize_unquoted(line,i)
		tokens.append(txt)
		i += 1
	if not line or line.endswith(","):
		tokens.append(None)
	return tokens

def __tokenize_strip_eol(line: __tokenizeline) -> __tokenizeline:
	if line.endswith("\r\n"): return line[:-2]
	if line.endswith(("\n","\r")): return line[:-1]
	return line
def __tokenize_skip_space(line: __tokenizeline, idx: int) -> int:
	while idx < len(line) and line[idx].isspace():
		idx += 1
	return idx
# Read the quoted field at idx; return its text and the index where it ends.
def __tokenize_quoted(line: __tokenizeline, idx: int) -> tuple[__tokenizetoken, int]:
	idx += 1
	chars = []
	while True:
		if idx == len(line):
			raise ValueError("unterminated quote")
		if line.startswith('""',idx):
			# Ordinary CSV: a doubled quote is one literal quote.
			chars.append('"')
			idx += 2
		elif line[idx:idx + 2] in __tokenize_ESCAPES:
			# Only the escapes serialize writes are decoded; anything else stays raw.
			chars.append(__tokenize_ESCAPES[line[idx:idx + 2]])
			idx += 2
		elif line[idx] == '"':
			idx = __tokenize_skip_space(line,idx + 1)
			if idx < len(line) and line[idx] != ",":
				raise ValueError("a quoted field must be followed by a comma or the end of the line")
			return "".join(chars),idx
		else:
			chars.append(line[idx])
			idx += 1
# Read the unquoted field at idx; return its token and the index where it ends.
def __tokenize_unquoted(line: __tokenizeline, idx: int) -> tuple[__tokenizetoken, int]:
	end = idx
	while end < len(line) and line[end] != ",":
		end += 1
	return line[idx:end].strip() or None,end
##! /_/_tokenize.py
## /_/_serialize.py

# A value's name states its type.
__serializeline = str
__serializevalue = str | int | float | bool | None
__serializeComment = __tokenizeComment
# Escape slashes so literal \n or \r sequences stay text instead of decoding to newlines.
__serialize_ESCAPES = str.maketrans({"\\":"\\\\",'"':'""',"\n":"\\n","\r":"\\r"})

# Join values into one CSV line ending with a newline; no values means no line.
def __serializeserialize(*values: __serializevalue) -> __serializeline | None:
	if not values: return None
	fields = []
	for idx,value in enumerate(values):
		if isinstance(value,__serializeComment):
			if idx < len(values) - 1:
				raise ValueError("a comment must be the last token")
			fields.append(str(value))
		else:
			fields.append(__serialize_encode(value,idx))
	return ",".join(fields) + "\n"

# Pack txt into a comment token for serialize.
def __serializecomment(txt: str) -> __serializeComment:
	return __serializeComment("//" + txt)

# Encode one value as a CSV field.
def __serialize_encode(value: __serializevalue, idx: int) -> str:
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
	return '"' + txt.translate(__serialize_ESCAPES) + '"'
##! /_/_serialize.py
## xcsv.py
"""xcsv's raw layer: CSV lines and their tokens.

tokenize - split a CSV line into its tokens; None (no line) gives [], an empty field is None.
serialize - join values into one CSV line ending in a newline; no values gives None.
comment - turn text into a comment token; serialize writes it raw, last.
Comment - the comment token type; tokenize returns it and comment(txt) makes it.
"""

# A value's name states its type.
line = str
token = str | None
value = str | int | float | bool | None
Comment = __tokenizeComment

def tokenize(line: line | None) -> list[token]:
	return __tokenizetokenize(line)
def serialize(*values: value) -> line | None:
	return __serializeserialize(*values)
def comment(txt: str) -> Comment:
	return __serializecomment(txt)
##! xcsv.py
