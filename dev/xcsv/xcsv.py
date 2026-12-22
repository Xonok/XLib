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
from ._ import _serialize,_table,_tokenize

# A value's name states its type.
line = str
token = str | None
value = str | int | float | bool | None
Comment = _tokenize.Comment
schema = dict[str,int]
CSVError = _table.CSVError
CSVErrorRowIncomplete = _table.CSVErrorRowIncomplete
CSVErrorFieldMissing = _table.CSVErrorFieldMissing
CSVErrorFieldExtra = _table.CSVErrorFieldExtra
CSVErrorFieldForbidden = _table.CSVErrorFieldForbidden
CSVErrorHeaderEmpty = _table.CSVErrorHeaderEmpty
CSVErrorHeaderDuplicate = _table.CSVErrorHeaderDuplicate
CSVErrorCommentObject = _table.CSVErrorCommentObject
CSVErrorValueType = _table.CSVErrorValueType
CSVErrorWriteEmpty = _table.CSVErrorWriteEmpty

def tokenize(line: line | None) -> list[token]:
	return _tokenize.tokenize(line)
def serialize(*values: value) -> line | None:
	return _serialize.serialize(*values)
def comment(txt: str) -> Comment:
	return _serialize.comment(txt)

def read_schema(line:line, skip_optional:bool=False) -> schema:
	return _table.read_schema(line,skip_optional)
def read(line:line, schema:schema, keep_comments:bool=True) -> dict[str,token]:
	return _table.read(line,schema,keep_comments)
def write(schema:schema, **kwargs:value) -> line:
	return _table.write(schema,**kwargs)
