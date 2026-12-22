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
# TODO: use CSVError subtypes for xcsv's input errors.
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
def __tokenize_skip_space(line:__tokenizeline, idx:int) -> int:
	while idx < len(line) and line[idx].isspace():
		idx += 1
	return idx
# Read the quoted field at idx; return its text and the index where it ends.
def __tokenize_quoted(line:__tokenizeline, idx:int) -> tuple[__tokenizetoken, int]:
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
def __tokenize_unquoted(line:__tokenizeline, idx:int) -> tuple[__tokenizetoken, int]:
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
# TODO: use CSVError subtypes for xcsv's input errors.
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
def __serialize_encode(value:__serializevalue, idx:int) -> str:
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
## /_/_table.py

class __tableCSVError(Exception): pass
class __tableCSVErrorRowIncomplete(__tableCSVError): pass
class __tableCSVErrorFieldMissing(__tableCSVError): pass
class __tableCSVErrorFieldExtra(__tableCSVError): pass
class __tableCSVErrorFieldForbidden(__tableCSVError): pass
class __tableCSVErrorHeaderEmpty(__tableCSVError): pass
class __tableCSVErrorHeaderDuplicate(__tableCSVError): pass
class __tableCSVErrorCommentObject(__tableCSVError): pass
class __tableCSVErrorValueType(__tableCSVError): pass
class __tableCSVErrorWriteEmpty(__tableCSVError): pass

# A value's name states its type.
__tableline = str
__tabletoken = str | None
__tablevalue = str | int | float | bool | None
__tableschema = dict[str,int]

# Read a header line into a name -> position schema; optionally drop _-prefixed names.
def __tableread_schema(line:__tableline, skip_optional:bool=False) -> __tableschema:
	result = {}
	for pos,name in enumerate(__tokenizetokenize(line)):
		if name is None:
			raise __tableCSVErrorHeaderEmpty(f"header field {pos} is empty")
		if name in result:
			raise __tableCSVErrorHeaderDuplicate(f"duplicate header {name!r}")
		result[name] = pos
	if skip_optional:
		result = {name:pos for name,pos in result.items() if not name.startswith("_")}
	return result

# Read one CSV line into an entry keyed by schema names; comments are kept by default.
def __tableread(line:__tableline, schema:__tableschema, keep_comments:bool=True) -> dict[str,__tabletoken]:
	tokens = __tokenizetokenize(line)
	if not tokens: return {}
	comment = tokens.pop() if isinstance(tokens[-1],__tokenizeComment) else None
	if not tokens:
		return {"__comment__": comment[2:]} if keep_comments else {}
	result = {}
	for name,pos in schema.items():
		if pos >= len(tokens):
			raise __tableCSVErrorRowIncomplete(f"field {name!r} needs position {pos}, line has {len(tokens)} fields")
		result[name] = tokens[pos]
	if comment is not None and keep_comments:
		result["__comment__"] = comment[2:]
	return result

# Write an entry matching schema into one CSV line; every schema position gets a field.
def __tablewrite(schema:__tableschema, **kwargs:__tablevalue) -> __tableline:
	if "__error__" in kwargs:
		raise __tableCSVErrorFieldForbidden("writing '__error__' is not allowed")
	for name in kwargs:
		if name != "__comment__" and name not in schema:
			raise __tableCSVErrorFieldExtra(f"unknown field {name!r}")
	for name in schema:
		if not name.startswith("_") and name not in kwargs:
			raise __tableCSVErrorFieldMissing(f"missing required field {name!r}")
	__table_check_types(kwargs)
	values = [None] * (max(schema.values()) + 1 if schema else 0)
	for name,pos in schema.items():
		if name in kwargs:
			values[pos] = kwargs[name]
	comment = kwargs.get("__comment__")
	if comment is not None:
		values.append(__serializecomment(comment))
	if not values:
		raise __tableCSVErrorWriteEmpty("nothing to write")
	return __serializeserialize(*values)

# Check that every supplied value can be written; comment text is plain text, not a Comment.
def __table_check_types(kwargs:dict[str,__tablevalue]) -> None:
	for name,value in kwargs.items():
		if value is None: continue
		if isinstance(value,__tokenizeComment):
			raise __tableCSVErrorCommentObject(f"{name!r} must be plain text, not a Comment")
		if name == "__comment__":
			if not isinstance(value,str):
				raise __tableCSVErrorValueType(f"__comment__ must be a string, not {type(value).__name__}")
		elif not isinstance(value,(str,int,float,bool)):
			raise __tableCSVErrorValueType(f"field {name!r} must be a string or number, not {type(value).__name__}")
##! /_/_table.py
## xcsv.py
"""xcsv: CSV lines and tables.

tokenize - split a CSV line into its tokens; None (no line) gives [], an empty field is None.
serialize - join values into one CSV line ending in a newline; no values gives None.
comment - turn text into a comment token; serialize writes it raw, last.
Comment - the comment token type; tokenize returns it and comment(txt) makes it.
read_schema - read a header line into a name -> position schema; skip_optional drops _-prefixed names.
read - tokenize a CSV line into a dict keyed by schema names; comments are kept unless keep_comments is false.
write - serialize a dict matching schema into a CSV line, writing every schema position.
CSVError - base class for xcsv's own errors; subclasses name each kind.
CSVErrorRowIncomplete - read found a schema position the line does not reach.
CSVErrorFieldMissing - write is missing a required field.
CSVErrorFieldExtra - write got a field the schema does not name.
CSVErrorFieldForbidden - write got a field it may not write, such as __error__.
CSVErrorHeaderEmpty - read_schema found an empty header field.
CSVErrorHeaderDuplicate - read_schema found the same header name twice.
CSVErrorCommentObject - write got a Comment object where plain text belongs.
CSVErrorValueType - write got a field or comment value that cannot be written as text.
CSVErrorWriteEmpty - write had no field or comment to write.
"""

# A value's name states its type.
line = str
token = str | None
value = str | int | float | bool | None
Comment = __tokenizeComment
schema = dict[str,int]
CSVError = __tableCSVError
CSVErrorRowIncomplete = __tableCSVErrorRowIncomplete
CSVErrorFieldMissing = __tableCSVErrorFieldMissing
CSVErrorFieldExtra = __tableCSVErrorFieldExtra
CSVErrorFieldForbidden = __tableCSVErrorFieldForbidden
CSVErrorHeaderEmpty = __tableCSVErrorHeaderEmpty
CSVErrorHeaderDuplicate = __tableCSVErrorHeaderDuplicate
CSVErrorCommentObject = __tableCSVErrorCommentObject
CSVErrorValueType = __tableCSVErrorValueType
CSVErrorWriteEmpty = __tableCSVErrorWriteEmpty

def tokenize(line: line | None) -> list[token]:
	return __tokenizetokenize(line)
def serialize(*values: value) -> line | None:
	return __serializeserialize(*values)
def comment(txt: str) -> Comment:
	return __serializecomment(txt)

def read_schema(line:line, skip_optional:bool=False) -> schema:
	return __tableread_schema(line,skip_optional)
def read(line:line, schema:schema, keep_comments:bool=True) -> dict[str,token]:
	return __tableread(line,schema,keep_comments)
def write(schema:schema, **kwargs:value) -> line:
	return __tablewrite(schema,**kwargs)
##! xcsv.py
