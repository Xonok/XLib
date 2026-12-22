# A value's name states its type.
line = str
token = str | None
_ESCAPES = {"\\n":"\n","\\r":"\r","\\\\":"\\"}
# Marks a comment token, written raw to the end of the line.
class Comment(str):
	def __new__(cls,txt: str):
		if not txt.startswith("//"):
			raise ValueError("a comment must start with //")
		if "\n" in txt or "\r" in txt:
			raise ValueError("a comment cannot contain a newline")
		return super().__new__(cls,txt)

# Split one CSV line into its tokens; a missing line gives [], an empty field None.
# TODO: use CSVError subtypes for xcsv's input errors.
def tokenize(line: line | None) -> list[token]:
	if line is None: return []
	if not isinstance(line,str):
		raise TypeError(f"line must be a string, not {type(line).__name__}")
	line = _strip_eol(line)
	tokens = []
	i = 0
	while i < len(line):
		i = _skip_space(line,i)
		if line.startswith("//",i):
			tokens.append(Comment(line[i:].rstrip()))
			return tokens
		if line.startswith('"',i):
			txt,i = _quoted(line,i)
		else:
			txt,i = _unquoted(line,i)
		tokens.append(txt)
		i += 1
	if not line or line.endswith(","):
		tokens.append(None)
	return tokens

def _strip_eol(line: line) -> line:
	if line.endswith("\r\n"): return line[:-2]
	if line.endswith(("\n","\r")): return line[:-1]
	return line
def _skip_space(line:line, idx:int) -> int:
	while idx < len(line) and line[idx].isspace():
		idx += 1
	return idx
# Read the quoted field at idx; return its text and the index where it ends.
def _quoted(line:line, idx:int) -> tuple[token, int]:
	idx += 1
	chars = []
	while True:
		if idx == len(line):
			raise ValueError("unterminated quote")
		if line.startswith('""',idx):
			# Ordinary CSV: a doubled quote is one literal quote.
			chars.append('"')
			idx += 2
		elif line[idx:idx + 2] in _ESCAPES:
			# Only the escapes serialize writes are decoded; anything else stays raw.
			chars.append(_ESCAPES[line[idx:idx + 2]])
			idx += 2
		elif line[idx] == '"':
			idx = _skip_space(line,idx + 1)
			if idx < len(line) and line[idx] != ",":
				raise ValueError("a quoted field must be followed by a comma or the end of the line")
			return "".join(chars),idx
		else:
			chars.append(line[idx])
			idx += 1
# Read the unquoted field at idx; return its token and the index where it ends.
def _unquoted(line:line, idx:int) -> tuple[token, int]:
	end = idx
	while end < len(line) and line[end] != ",":
		end += 1
	return line[idx:end].strip() or None,end
