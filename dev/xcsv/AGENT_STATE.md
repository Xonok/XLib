# xcsv — agent state

**Purpose:** working memory for this rewrite across `/new`, not reviewed by the
human, committed with every xcsv commit (S7). Keep it under 80 lines.

**Last updated:** 2026-12-15.

## Layout

`dev/xcsv/`: `xcsv.py` (API), `_/` internals, `test/` (`__init__.py`, `raw.py`),
`test.py` (orchestrator), JSON cases adjacent, `INTENT.md`, `AGENT_STATE.md`, `old/`.

## State

- `_/_tokenize.py`: `line`, `token`, `_ESCAPES`, `tokenize`; helpers `_strip_eol`, `_skip_space`, `_quoted`, `_unquoted`. No imports.
- `_/_serialize.py`: `line`, `value = str | int | float | bool | None`; `serialize`
	quotes when needed and escapes `\n`/`\r`/`\\` in quotes; `comment(txt)` adds
	`//` itself and writes raw, last; a bad value raises `TypeError` naming idx.
- `xcsv.py`: docstring, `from ._ import _serialize,_tokenize`, own aliases,
	wrappers `tokenize`, `serialize`, `comment` with identical headers (S19).
- `test.py` imports `test.raw` and calls its three test functions; `test/raw.py`
	imports `_serialize`/`_tokenize` and runs the JSON cases. Run from its folder:
	`cd dev/xcsv && python3 test.py`. Cases and roundtrip green.
- Committed on `master`; released `xlib/xcsv_1_1_0.py` untouched.

## Behavior

- Non-`str` line raises `TypeError`; tokens are trimmed outside quotes.
- Blank/whitespace line gives `[]`; empty unquoted field is `None`.
- `//` at a field's first non-space is one comment token to line end, right-trimmed; quoted `"//x"` and mid-field `//` are data.
- LF, CRLF and CR accepted; LF only on output.
- Ordinary CSV quoting; doubled quotes; mid-field quote literal; junk after a
	closing quote or an unterminated quote raises `ValueError`.
- Quoted fields decode `\n`/`\r`/`\\`; other backslashes and raw newlines stay literal.
- A single `None` serializes to an empty line, which tokenizes as `[]`.

## Open

- Comment tokens from `tokenize` are still plain strings; comment tagging open.
- Table mode: short rows, header row, schema-change row; network framing.

## Next

Next: the table layer (S18). Escapes implemented leniently (S26); awaiting review (S21).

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
- S27: blank lines break blocks — API functions grouped by mode, internals by layer (export, sub, helper).
- S28: `txt` not `text`; `token` names only strings/null; `comment(txt)` adds `//` itself.
- S30: tests live in `test/`; `test.py` stays the orchestrator; import the package directly, no path tricks; coupled tests share one file.
