# xcsv — agent state

**Purpose:** working memory for this rewrite across `/new`, not reviewed by the
human, committed with every xcsv commit (S7). Keep it under 80 lines.

**Last updated:** 2026-12-15.

## Layout

`dev/xcsv/`: `xcsv.py` (API), `_/` (`__init__.py`, `_tokenize.py` = tokenizer),
`test.py` and `tokenize.json` (adjacent), `INTENT.md`, `AGENT_STATE.md`, `old/`.
No `test/`/`fixtures/` folder; one data file does not earn one (S11).

## State

- `_/_tokenize.py`: `line = str`, `token = str | None`, `tokenize` and helpers
	`_strip_eol`, `_skip_space`, `_quoted`, `_unquoted`. No imports.
- `xcsv.py`: docstring, `from ._ import _tokenize`, own type aliases (not
	mirrored), wrapper `tokenize` with identical header. Files in `_/` start with
	`_` so module names never collide with API names (S24).
- `test.py` imports `_tokenize` from `_` and runs `tokenize.json` (79 cases):
	`cd dev/xcsv && python3 test.py`. Green, xlint clean; not in the runner (S8).
	No path hacks (S22).
- Pending his review in the working tree (no commit, S21); released `xlib/xcsv_1_1_0.py` untouched.

## Behavior

- Non-`str` line raises `TypeError`; tokens are trimmed outside quotes.
- Blank/whitespace line gives `[]`; empty unquoted field is `None`.
- `//` at a field's first non-space is one comment token to line end, right-
	trimmed; quoted `"//x"` and mid-field `//` are data.
- LF, CRLF and CR accepted; LF only on output.
- Ordinary CSV quoting; doubled quotes; mid-field quote literal; junk after a
	closing quote or an unterminated quote raises `ValueError`.
- Escapes are not decoded.

## Open

- Escaping (`\n`, `\\`): tokenizer or a later layer?
- Embedded raw newline is not rejected.
- Comments and data are one token out of `tokenize`; the file layer needs them apart.
- Table mode: short rows, header row, schema-change row; network framing.

## Next

Next: the next API function; then escaping, the writer, the table layer (a fresh
session picks this up from `INTENT.md` and this file without prodding, S18).

## Standing rules

`INTENT.md` is authoritative; he supplies intent, reviews every line, nothing
passes on tests alone. Never ask him to repeat a rule.

- S8: "I wrote it" test; imports expensive; signatures and call graphs first; heavy coverage.
- S10: minimal docs; define types; factor out; Xonok is the name; record preferences.
- S11: structure as perceived-complexity cost — one file first, minimal depth,
	`test.py` adjacent, data separate only when justified.
- S12: keep this file small; names say what, comments why; short guards on one line;
	one abstraction layer per function; blank lines sparingly; shorter code preferred.
- S13: implicit abstraction counts — the name must match the body. Short single-
	line guards need a symbol-like pattern; a message disqualifies the line, so
	precompute a condition. Loop end conditions belong in the `while`.
- S15: semantic aliases are the types; write `line: line` until the typechecker
	exists, then drop the annotation but keep erroring on a missing one, counting
	an alias. Builtin types are exempt (isinstance). Doubled quotes are correct.
- S16: tests run from their own folder; no cwd defense. No space after a comma
	in calls or tuple unpacking unless a dot is involved; dict pairs are `{k:v}`.
	`isinstance` signals a wider domain; a two-valued check prefers `is None`.
- S17: `i` is a loop index only; parameters use semantic names (`idx`), math aside.
	A multi-shape value gets a union annotation, explicit branches, and an `else`.
- S19: the API file wraps internals: a wrapper per public function calls the
	internal version with an identical header; types defined in both files (not
	mirrored), errors mirrored; top docstring lists each API item with a dash.
	Extra notes before a header only if needed. Delay structure calls.
- S20: S19's architecture intent outranks the older AI-paraphrased rules in `doc/`;
	written during the autonomy experiment.
- S21: no commit right after finishing; leave changes for his review, then commit when asked.
- S23: import files whole, never names from them; a name stays qualified by its source.
- S24: files in `_/` carry a leading `_` in their name, so imports need no alias.
