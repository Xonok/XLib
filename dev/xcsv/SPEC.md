<!-- spec-origin: ai -->
> **AI-written spec.** Authored by an AI agent, not by the human.

# xcsv

## Goal

CSV lines and their tokens, plus table rows mapped through a header-defined
schema: tokenize a line into tokens, serialize tokens into a line, and read and
write `//` comments without confusing them with data; read a header line into a
schema, map a line to a dict, and map a dict back to a line.

## Modules

- `xcsv.py` — the public interface, type aliases and error bindings.
- `_/_tokenize.py` — line parsing, quoting, escapes and `Comment`.
- `_/_serialize.py` — value encoding, quoting, escapes and `comment(txt)`.
- `_/_table.py` — header schema, line ↔ dict mapping, comments and table errors.

## API

Raw:

- `line = str`; `token = str | None`; `value = str | int | float | bool | None`.
- `Comment` — a `str` subtype marked as a comment token.
- `tokenize(line: line | None) -> list[token]` — no line (`None`) gives `[]`.
- `serialize(*values: value) -> line | None` — no values gives `None`.
- `comment(txt: str) -> Comment` — prefixes `//`; rejects newlines.

Table:

- `schema = dict[str,int]` — header name -> field position.
- `read_schema(line: line, skip_optional: bool = False) -> schema` — header
	line to schema; empty fields and duplicate names raise.
- `read(line: line, schema: schema, keep_comments: bool = True) -> dict[str,token]`
	— map a line's fields to every schema name; add `__comment__` for a trailing
	comment.
- `write(schema: schema, **kwargs: value) -> line` — map fields matching schema
	to one line; `__comment__` writes a trailing comment.
- Errors: `CSVError` is the base; `CSVErrorRowIncomplete`,
	`CSVErrorFieldMissing`, `CSVErrorFieldExtra`, `CSVErrorFieldForbidden`,
	`CSVErrorHeaderEmpty`, `CSVErrorHeaderDuplicate`, `CSVErrorCommentObject`,
	`CSVErrorValueType` and `CSVErrorWriteEmpty` are direct subclasses.

## Invariants

- An empty or whitespace-only line is one empty field: `[None]`; `tokenize(",")`
	is `[None, None]`.
- Tokens are trimmed outside quotes; an empty unquoted field is `None`; `""` is
	the empty string.
- `//` at a field's first non-space starts one comment token to end of line,
	right-trimmed. Quoted `"//x"` and mid-field `//` are data.
- Plain strings starting with `//` are data and are quoted on write; only a
	`Comment` is written raw, and it must be the last token.
- LF, CRLF and CR are accepted on input; output uses LF only. Quoted fields
	escape newline, carriage return and backslash; other backslashes stay
	literal.
- Unicode is preserved; only `\n`/`\r` are line breaks.
- `serialize()` and `tokenize()` are inverses over serializable values and token
	lists, including comments and `None`.

### Table invariants

- `read_schema` validates before filtering: an empty header field (`None`) raises
	`CSVErrorHeaderEmpty`, a repeated name raises `CSVErrorHeaderDuplicate`.
	`skip_optional` drops names starting `_` without changing the other positions.
- `read` returns every schema name: a position the line does not reach raises
	`CSVErrorRowIncomplete`, even for an optional key; a null token gives `None`.
	Positions not in the schema are ignored.
- A comment-only line is the one exception to the schema check: it returns
	`{"__comment__": text}` (`{}` when `keep_comments` is false). Anything before
	the comment makes it a normal line.
- `__comment__` carries the comment text after `//`; write restores the `//`.
- `write` requires every schema key not starting `_` to be present (its value may
	be `None`); optional `_` keys may be omitted. Extra keyword arguments raise
	`CSVErrorFieldExtra`; `__error__` raises `CSVErrorFieldForbidden`.
- `write` values must be `str`, `int`, `float`, `bool` or `None`: any other field
	value raises `CSVErrorValueType`, as does a `__comment__` that is neither
	`None` nor a string. A `Comment` object anywhere among the values raises
	`CSVErrorCommentObject` instead of being written raw.
- `write` emits every position through the highest schema position, filling
	omitted optional keys, `None` and gaps with empty fields. If there is nothing
	to write it raises `CSVErrorWriteEmpty`; it never returns `None`.
