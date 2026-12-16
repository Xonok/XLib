# xcsv

A CSV library with `//` comment support, quoting, and schema-aware parsing.
The public API is the raw layer: CSV lines to tokens and tokens back to lines.

`SPEC.md` has the module map, the data flow, and the invariants.

## XLib rules

This library(xcsv) is human-reviewed: AI writes as faster hands and the human
reviews every line. AI may edit it only under that same line-by-line review,
not independently. Its spec and its tests follow the same process.
