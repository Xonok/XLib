# xcsv — agent state

**Purpose:** working memory for this rewrite, so a `/new` keeps context. Not
reviewed by the human; committed with every xcsv commit (S7). His words are in
`INTENT.md`; this file is state only. **Keep it small: prune at every update,
target under 80 lines.**

**Last updated:** 2026-12-13.

## Layout

`dev/xcsv/`: `xcsv.py` (API), `test.py` (first test, adjacent), `tokenize.json`
(case data, adjacent), `INTENT.md`, `AGENT_STATE.md`, `old/`. No `test/` or
`fixtures/` folder: one data file does not earn one (S11).

## State

- `xcsv.py`: `line = str`, `token = str | None`, `tokenize`, helpers
	`_strip_eol`, `_skip_space`, `_quoted`, `_unquoted`. No imports.
- `test.py` runs `tokenize.json` (79 cases) when run from its own folder:
	`cd dev/xcsv && python3 test.py`. Green, xlint clean. The repo runner does not
	list it; no xtest (S8).
- Committed on `master`; the released `xlib/xcsv_1_1_0.py` is untouched.

## Behavior

- A non-`str` line raises `TypeError`; every token is trimmed outside quotes.
- An empty or whitespace-only line gives `[]`; an empty unquoted field is `None`.
- `//` at a field's first non-space is one comment token to the end of the line,
	right-trimmed; quoted `"//x"` and a mid-field `//` are data.
- LF, CRLF and CR are accepted; LF only on output.
- Ordinary CSV quoting; doubled quotes; a quote mid-field is literal; junk after
	a closing quote or an unterminated quote raises `ValueError`.
- Escapes are not decoded.

## Open

- Escaping (`\n`, `\\`): tokenizer or a later layer?
- An embedded raw newline is not rejected.
- Table mode: short rows, the header row, the schema-change row; network framing.
- `doc/library-structure.md` still says `test/`; xcsv deviates by S11.

## Next

Next session: some code movement and the next API function. A fresh session must
pick this up from `INTENT.md` and this file without prodding (S18). Then:
escaping, the writer, the table layer.

## Standing rules

`INTENT.md` is authoritative; he supplies intent, reviews every line, nothing
passes on tests alone. Never ask him to repeat a rule.

- S8: "I wrote it" test; imports expensive; signatures and call graphs first;
	heavy coverage.
- S10: minimal docs; define types; factor out; Xonok is the name; record
	preferences as they arrive.
- S11: structure as perceived-complexity cost — one file first, minimal depth,
	`test.py` adjacent, data separate only when justified.
- S12: keep this file small; names say what, comments why; API explanation is a
	comment before the def; short guards on one line; one abstraction layer per
	function; blank lines sparingly; shorter code preferred.
- S13: implicit abstraction counts — the name must match the body, or one of
	them changes. Single-line guards need both short length and a pattern read as
	a symbol; a message usually disqualifies the line, and a condition may be
	precomputed into a variable instead. Loop end conditions belong in the
	`while`. Type aliases state the name-type (`line = str`).
- S15: semantic aliases are the types; write `line: line` until the typechecker
	exists, then drop the annotation but keep erroring on a missing one, counting
	an alias as an annotation. Builtin types are exempt (isinstance). Doubled
	quotes are correct quote escaping.
- S16: tests run from their own folder; no cwd defense. No space after a comma
	in calls or tuple unpacking unless a dot is involved; dict pairs are `{k:v}`.
	`isinstance` signals a wider domain; a two-valued check prefers `is None`.
- S17: `i` is a loop index only, never a function parameter; parameters take
	semantic names (`idx` for a position), except on the math side. A value that
	can take several shapes gets a union annotation, explicit branches, and an
	`else` that raises.
