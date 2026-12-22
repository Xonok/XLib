from . import _serialize,_tokenize

class CSVError(Exception): pass
class CSVErrorRowIncomplete(CSVError): pass
class CSVErrorFieldMissing(CSVError): pass
class CSVErrorFieldExtra(CSVError): pass
class CSVErrorFieldForbidden(CSVError): pass
class CSVErrorHeaderEmpty(CSVError): pass
class CSVErrorHeaderDuplicate(CSVError): pass
class CSVErrorCommentObject(CSVError): pass
class CSVErrorValueType(CSVError): pass
class CSVErrorWriteEmpty(CSVError): pass

# A value's name states its type.
line = str
token = str | None
value = str | int | float | bool | None
schema = dict[str,int]

# Read a header line into a name -> position schema; optionally drop _-prefixed names.
def read_schema(line:line, skip_optional:bool=False) -> schema:
	result = {}
	for pos,name in enumerate(_tokenize.tokenize(line)):
		if name is None:
			raise CSVErrorHeaderEmpty(f"header field {pos} is empty")
		if name in result:
			raise CSVErrorHeaderDuplicate(f"duplicate header {name!r}")
		result[name] = pos
	if skip_optional:
		result = {name:pos for name,pos in result.items() if not name.startswith("_")}
	return result

# Read one CSV line into an entry keyed by schema names; comments are kept by default.
def read(line:line, schema:schema, keep_comments:bool=True) -> dict[str,token]:
	tokens = _tokenize.tokenize(line)
	if not tokens: return {}
	comment = tokens.pop() if isinstance(tokens[-1],_tokenize.Comment) else None
	if not tokens:
		return {"__comment__": comment[2:]} if keep_comments else {}
	result = {}
	for name,pos in schema.items():
		if pos >= len(tokens):
			raise CSVErrorRowIncomplete(f"field {name!r} needs position {pos}, line has {len(tokens)} fields")
		result[name] = tokens[pos]
	if comment is not None and keep_comments:
		result["__comment__"] = comment[2:]
	return result

# Write an entry matching schema into one CSV line; every schema position gets a field.
def write(schema:schema, **kwargs:value) -> line:
	if "__error__" in kwargs:
		raise CSVErrorFieldForbidden("writing '__error__' is not allowed")
	for name in kwargs:
		if name != "__comment__" and name not in schema:
			raise CSVErrorFieldExtra(f"unknown field {name!r}")
	for name in schema:
		if not name.startswith("_") and name not in kwargs:
			raise CSVErrorFieldMissing(f"missing required field {name!r}")
	_check_types(kwargs)
	values = [None] * (max(schema.values()) + 1 if schema else 0)
	for name,pos in schema.items():
		if name in kwargs:
			values[pos] = kwargs[name]
	comment = kwargs.get("__comment__")
	if comment is not None:
		values.append(_serialize.comment(comment))
	if not values:
		raise CSVErrorWriteEmpty("nothing to write")
	return _serialize.serialize(*values)

# Check that every supplied value can be written; comment text is plain text, not a Comment.
def _check_types(kwargs:dict[str,value]) -> None:
	for name,value in kwargs.items():
		if value is None: continue
		if isinstance(value,_tokenize.Comment):
			raise CSVErrorCommentObject(f"{name!r} must be plain text, not a Comment")
		if name == "__comment__":
			if not isinstance(value,str):
				raise CSVErrorValueType(f"__comment__ must be a string, not {type(value).__name__}")
		elif not isinstance(value,(str,int,float,bool)):
			raise CSVErrorValueType(f"field {name!r} must be a string or number, not {type(value).__name__}")
