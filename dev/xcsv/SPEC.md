<!-- spec-origin: ai -->
> **AI-written spec.** Authored by an AI agent, not by the human.

# xcsv raw layer

## Goal

CSV lines and their tokens: tokenize a line into tokens, serialize tokens into
a line, and write and read `//` comments without confusing them with data.

## Modules

- `xcsv.py` — the public interface and type aliases.
- `_/_tokenize.py` — line parsing, quoting, escapes and `Comment`.
- `_/_serialize.py` — value encoding, quoting, escapes and `comment(txt)`.

## API

- `line = str`; `token = str | None`; `value = str | int | float | bool | None`.
- `Comment` — a `str` subtype marked as a comment token.
- `tokenize(line: line | None) -> list[token]` — no line (`None`) gives `[]`.
- `serialize(*values: value) -> line | None` — no values gives `None`.
- `comment(txt: str) -> Comment` — prefixes `//`; rejects newlines.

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
