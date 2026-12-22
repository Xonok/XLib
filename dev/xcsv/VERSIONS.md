# XCSV version history

> **Convention:** each entry cites the epiq ref of the release's ticket (e.g. `[ABC1234]`). Entries without a ref were released before this convention.

## 1_1_0 [TSKP7D0]

Table-layer release: `read_schema`, `read`, `write`, the `schema` type and the
`CSVError` family (`CSVError` plus eight direct subtypes). Header lines map to
name -> position schemas, rejecting empty and duplicate names; `read` maps every
schema name to its token (comments under `__comment__`), and `write` writes
every schema position with `__comment__` for a trailing comment. The `1_0_0` raw
API is unchanged.

## 1_0_0 [TSKP7D0]

Raw-layer release: `tokenize`, `serialize`, `comment` and the `Comment` token
type. A line maps to tokens and back, with `//` comments as tagged tokens,
ordinary CSV quoting, backslash escapes for newline/carriage return/backslash,
and Python's `None` for an empty unquoted field.
