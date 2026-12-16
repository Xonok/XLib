# XCSV version history

> **Convention:** each entry cites the epiq ref of the release's ticket (e.g. `[ABC1234]`). Entries without a ref were released before this convention.

## 1_0_0 [TSKP7D0]

Raw-layer release: `tokenize`, `serialize`, `comment` and the `Comment` token
type. A line maps to tokens and back, with `//` comments as tagged tokens,
ordinary CSV quoting, backslash escapes for newline/carriage return/backslash,
and Python's `None` for an empty unquoted field.
