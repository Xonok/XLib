import json
from collections.abc import Callable
from _ import _table,_tokenize

_ERRORS = {
	"CSVErrorHeaderEmpty":_table.CSVErrorHeaderEmpty,
	"CSVErrorHeaderDuplicate":_table.CSVErrorHeaderDuplicate,
	"CSVErrorRowIncomplete":_table.CSVErrorRowIncomplete,
	"CSVErrorFieldMissing":_table.CSVErrorFieldMissing,
	"CSVErrorFieldExtra":_table.CSVErrorFieldExtra,
	"CSVErrorFieldForbidden":_table.CSVErrorFieldForbidden,
	"CSVErrorCommentObject":_table.CSVErrorCommentObject,
	"CSVErrorValueType":_table.CSVErrorValueType,
	"CSVErrorWriteEmpty":_table.CSVErrorWriteEmpty,
}

def test_read_schema() -> None:
	with open("read_schema.json", encoding="utf-8") as file:
		cases = json.load(file)
	for line,skip_optional,expected in cases:
		if isinstance(expected,dict) and "error" in expected:
			_expect_error(_ERRORS[expected["error"]],lambda line=line,skip_optional=skip_optional: _table.read_schema(line,skip_optional))
			continue
		result = _table.read_schema(line,skip_optional)
		assert result == expected, f"{line!r} gave {result!r}, expected {expected!r}"

def test_read() -> None:
	with open("read.json", encoding="utf-8") as file:
		cases = json.load(file)
	for line,schema,keep_comments,expected in cases:
		if isinstance(expected,dict) and "error" in expected:
			_expect_error(_ERRORS[expected["error"]],lambda line=line,schema=schema,keep_comments=keep_comments: _table.read(line,schema,keep_comments))
			continue
		result = _table.read(line,schema,keep_comments)
		assert result == expected, f"{line!r} gave {result!r}, expected {expected!r}"

def test_write() -> None:
	with open("write.json", encoding="utf-8") as file:
		cases = json.load(file)
	for schema,kwargs,expected in cases:
		values = {name:_argument(value) for name,value in kwargs.items()}
		if isinstance(expected,dict):
			_expect_error(_ERRORS[expected["error"]],lambda schema=schema,values=values: _table.write(schema,**values))
			continue
		line = _table.write(schema,**values)
		assert line == expected, f"{schema!r} with {kwargs!r} gave {line!r}, expected {expected!r}"

def test_roundtrip() -> None:
	with open("write.json", encoding="utf-8") as file:
		cases = json.load(file)
	for schema,kwargs,expected in cases:
		if isinstance(expected,dict):
			continue
		result = _table.read(expected,schema)
		desired = {}
		for name in schema:
			value = kwargs.get(name)
			if value is not None and not isinstance(value,str):
				value = str(value)
			desired[name] = value
		comment = kwargs.get("__comment__")
		if comment is not None:
			desired["__comment__"] = comment
		assert result == desired, f"{expected!r} gave {result!r}, expected {desired!r}"

def _argument(value: object) -> object:
	if isinstance(value,dict) and "comment" in value:
		return _tokenize.Comment("//" + value["comment"])
	return value

def _expect_error(error:type[Exception], call:Callable[[], None]) -> None:
	try:
		call()
	except error:
		return
	raise AssertionError(f"expected {error.__name__}")
