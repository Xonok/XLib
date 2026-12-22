# xcsv — agent state

**Purpose:** working memory for this rewrite across `/new`, not reviewed by the
human, committed with every xcsv commit (S7). Keep it under 80 lines.

**Last updated:** 2026-12-22.

## Layout

`dev/xcsv/`: `xcsv.py` (API), `_/` internals, `test/` (`__init__.py`, `raw.py`, `table.py`), `test.py` (orchestrator), JSON cases, `README.md`, `SPEC.md`, `VERSIONS.md`, `INTENT.md`, `AGENT_STATE.md`, `old/`.

## State

- `_/_tokenize.py`: `line`, `token`, `_ESCAPES`, `Comment`, `tokenize`; helpers `_strip_eol`, `_skip_space`, `_quoted`, `_unquoted`. No imports.
- `_/_serialize.py`: imports `_tokenize`; `line`, `value = str | int | float | bool | None`; `serialize` returns `None` for no values, else quotes and escapes `\n`/`\r`/`\\`; `comment(txt)` returns `Comment` adding `//`, writes raw, last; bad value raises `TypeError` naming idx.
- `xcsv.py`: docstring lists API; imports `_serialize,_table,_tokenize`; aliases/errors bound; wrappers with identical headers (S19).
- `test.py` imports `test.raw` and `test.table` and calls their tests; `test/raw.py` imports `_serialize`/`_tokenize` and runs the JSON cases; `tools/run_tests.py` runs it from its folder.
- `_/_table.py`: `CSVError` direct subtypes (RowIncomplete, FieldMissing/Extra/Forbidden, HeaderEmpty/Duplicate, CommentObject, ValueType, WriteEmpty); `read_schema` rejects empty/duplicate headers; `read`/`write`; `_check_types` pass; `test/table.py` reads `read_schema.json`/`read.json`/`write.json`; committed 2026-12-22.
- Released `xlib/xcsv_1_0_0.py` (raw, 2026-12-16), `xlib/xcsv_1_1_0.py` (table, 2026-12-22) and `xlib/xcsv_1_1_1.py` (type check, 2026-12-22); old releases removed.

## Behavior

- Non-`str` line raises `TypeError`; `None` is no line and gives `[]`; blank/empty line gives `[None]`; unquoted empty field is `None`; tokens trimmed outside quotes.
- `//` at a field's first non-space is one `Comment` token to line end, right-trimmed; quoted `"//x"` and mid-field `//` are data; comments round-trip.
- `Comment` is the public str subtype; its constructor requires `//` and no newline; plain strings starting `//` stay data and quote on write (S33).
- LF, CRLF and CR accepted; LF only on output.
- Ordinary CSV quoting; doubled quotes; mid-field quote literal; junk after a
	closing quote or an unterminated quote raises `ValueError`.
- Quoted fields decode `\n`/`\r`/`\\`; other backslashes and raw newlines stay literal.
- Unicode fields/comments round-trip; only `\n`/`\r` are line breaks and strip matches the tokenizer (S36).
- `tokenize(None)` is `[]`; `serialize()` is `None` (no line); `serialize(None)` is `"\n"`; everything round-trips (S34).
- A newline is part of its line: a file's last newline does not start an empty line; a missing final newline is added in the file mode (S32).
- write fields take str/int/float/bool/None; a Comment object anywhere raises CSVErrorCommentObject, other bad field/comment types raise CSVErrorValueType.

## Open

- Deferred: parser layer (reschema, append-only files), network framing, error suppression/`__error__`; raw-mode CSV errors (TODO comments).
- Design: INTENT S43–S58; schema dict `{name:position}`; `read_schema`/`read`/`write`; comments `__comment__`; direct `CSVError` subtypes.

## Next

Type pass done, xcsv 1_1_1 released/committed 2026-12-22; next is the parser layer (reschema over append-only files) when asked.

## Standing rules

`INTENT.md` is authoritative; he supplies intent, reviews every line, nothing
passes on tests alone. Never ask him to repeat a rule.

- S8: "I wrote it" test; imports expensive; signatures and call graphs first; heavy coverage.
- S10: minimal docs; define types; factor out; Xonok is the name; record preferences.
- S11: structure as perceived-complexity cost — one file first, minimal depth, `test.py` adjacent, data separate only when justified.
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
- S20: S19's architecture intent outranks the older AI-paraphrased rules in `doc/`; written during the autonomy experiment.
- S21: no commit right after finishing; leave changes for his review, then commit when asked.
- S23: import files whole, never names from them; a name stays qualified by its source.
- S24: files in `_/` carry a leading `_` in their name, so imports need no alias.
- S27: blank lines break blocks — API functions grouped by mode, internals by layer (export, sub, helper).
- S28: `txt` not `text`; `token` names only strings/null; `comment(txt)` adds `//` itself.
- S30: tests live in `test/`; `test.py` stays the orchestrator; import the package directly, no path tricks; coupled tests share one file.
- S32: newline belongs to its line; missing final newline is added at file mode.
- S34: `tokenize(None)->[]`; `tokenize("")->[None]`; `serialize()->None`; `serialize(None)->"\n"`.
- S33: `Comment` is a public type; plain strings starting `//` are data, never comments; `comment(txt)` writes one.
- S54: multi-argument typed defs: no space between arg and type hint or around default values (`read(line:line, schema:schema, comments:bool=True)`).
