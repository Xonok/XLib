# xcsv — agent state

**Purpose:** the working memory for this rewrite, so a `/new` does not lose
context. The human does not review this file; the agent keeps it current, and it
is committed with every commit that touches xcsv (S7; supersedes S6's
end-of-work/once-per-day rule). The human's words are in `SAID.md`; this file is
the agent's state, not a spec and not a decision record.

**Last updated:** 2026-12-11.

## Where it stands

- Scope discussion nearly settled. S1–S7 are recorded in `SAID.md`. No API
	decided, no new code written.
- On 2026-12-11 all old code and documentation moved to `dev/xcsv/old/`: the
	1_1_0 entry file, `_/`, `test/`, `test2.py`, the `xcsv2.py` sketch and `_2/`,
	`SPEC.md`, `VERSIONS.md`, `DRAFT.md` and `README.md`. The root now holds only
	this file, `SAID.md` and `old/`.
- Expected breakage until the new entry file exists: `tools/run_tests.py` still
	lists `dev/xcsv/test`, which is now gone, and `xlib_dev/tests` expects
	`dev/xcsv/xcsv.py`, which is now gone. Both fail; restore them when the new
	entry file lands.
- The released `xlib/xcsv_1_1_0.py` is untouched.
- Format decisions so far:
	- **Newlines:** allowed but escaped; no raw newlines. One line per record.
	- **Comments:** allowed. A comment is a single token starting with `//` and
		 running to the end of the line; no token may follow it. A data token that
		 would start with `//` must be quoted.
	- **Quoting:** ordinary CSV first — comma delimiter, doubled quotes, quote
		 when needed; anything extra uses the most common escape, `\n` for
		 newline.
	- **Empty versus missing:** default leaning, not final — an entirely empty
		 field is null; `""` is an empty string. Missing fields are a table-level
		 concept; raw mode only sees tokens. "We'll get to it."
	- **Foreign CSV:** not a goal; do not actively break it; cheap compatibility
		 only.
- The old implementation is no longer in the root and is not a source of
	assumptions.

## Agent's working read (not a decision)

The three use cases look like one format at three levels of metadata: tokens
only; tokens plus a header; tokens plus a header and schema changes. The log is
the centre — it is the only case that needs the schema-change convention, and it
is what logbase and chat need. The tuple and dictionary cases are the same format
with less metadata and should get no features of their own.

Boundary: xcsv owns the bytes and the file convention — tokens, escaping,
comments, the header row, the schema-change row, what counts as a complete
record. logbase owns behaviour — replay, commit, rollback, rotation,
transactions.

This is the agent's read and is corrected by the human's next statement; it is
not treated as settled.

## Open questions

- Escaping detail: are backslash escapes active only inside quoted fields, or in
	every token? The common reading is quoted-only, with `\\` for a literal
	backslash; confirm during the tokenizer slice.
- Comment boundary: leading whitespace before `//`, and whether escapes are
	processed inside a comment; tokenizer detail.
- Table mode: a short row is null-fill or error? S6 leans null for entirely
	empty fields; not final.
- The header and schema-change row shape; how table mode exposes a schema change.
- Network framing: one line per message, header once per stream? Framing belongs
	to the caller, but the format must not fight it.

## Next

The API. Do not propose signatures or carry over the old xcsv surface until the
human states the API.

## Standing rules

`SAID.md` is authoritative. The mode: the human supplies intent; the AI writes in
small slices; the human reviews every line; nothing is accepted on tests alone.
Never ask him to repeat a standing rule.
