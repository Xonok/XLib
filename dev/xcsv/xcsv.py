"""xcsv's raw layer: one line in, its tokens out."""

# A value's name states its type.
line = str
token = str | None

# Split one CSV line into its tokens; an empty field is None.
def tokenize(line: line) -> list[token]:
	if not isinstance(line, str):
		raise TypeError(f"line must be a string, not {type(line).__name__}")
	line = _strip_eol(line)
	if not line.strip(): return []
	tokens = []
	i = 0
	while i < len(line):
		i = _skip_space(line, i)
		if line.startswith("//", i):
			tokens.append(line[i:].rstrip())
			return tokens
		if line.startswith('"', i):
			text, i = _quoted(line, i)
		else:
			text, i = _unquoted(line, i)
		tokens.append(text)
		i += 1
	if line.endswith(","): tokens.append(None)
	return tokens

def _strip_eol(line: line) -> line:
	if line.endswith("\r\n"): return line[:-2]
	if line.endswith(("\n", "\r")): return line[:-1]
	return line

def _skip_space(line: line, idx: int) -> int:
	while idx < len(line) and line[idx].isspace():
		idx += 1
	return idx

# Read the quoted field at idx; return its text and the index where it ends.
def _quoted(line: line, idx: int) -> tuple[token, int]:
	idx += 1
	chars = []
	while True:
		if idx == len(line): raise ValueError("unterminated quote")
		if line.startswith('""', idx):
			# Ordinary CSV: a doubled quote is one literal quote.
			chars.append('"')
			idx += 2
		elif line[idx] == '"':
			idx = _skip_space(line, idx + 1)
			if idx < len(line) and line[idx] != ",":
				raise ValueError("a quoted field must be followed by a comma or the end of the line")
			return "".join(chars), idx
		else:
			chars.append(line[idx])
			idx += 1

# Read the unquoted field at idx; return its token and the index where it ends.
def _unquoted(line: line, idx: int) -> tuple[token, int]:
	end = idx
	while end < len(line) and line[end] != ",":
		end += 1
	return line[idx:end].strip() or None, end
