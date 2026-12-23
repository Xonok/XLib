# skynet — terminal contract

Requirements for the pane. A change that drops one is a regression even if the
numbers still add up.

- **No blinking cursor.** `--watch` hides the cursor on entry and shows it on
	every exit path — Ctrl-C, SIGTERM, an exception. One-shot runs leave it
	alone.
- **No scrollback beyond the current state.** `--watch` draws in the terminal's
	alternate screen, so a replaced frame cannot accumulate in scrollback; the
	normal screen returns on exit. One-shot output is unchanged.
- **inotify first, polling only when it is unavailable.** Database changes are
	read from inotify on the database's directory, through `ctypes`. The wakeup
	is only a hint: it redraws when `db_stamp()` changed, so the WAL and
	shared-memory files that SQLite opens and closes for a read cannot wake the
	tool into redrawing itself. Polling is the fallback for a kernel that has no
	inotify, not a parallel refresh path.
- **A burst of writes is one frame, and the counter still ticks.** Frames are
	floored to one a second, and the wakeups in between coalesce into the next
	one; a resize and a due quota refresh are drawn at once. With nothing to
	show the loop still draws once a second, because the age counter under the
	header counts in seconds. A redraw re-reads only the messages created in
	the last fifteen minutes and the ones that have not finished, and
	reconciles against the whole window when the row count changes or every ten
	minutes — so the cost does not grow with the 28-day window on every write.
- **Fits the height.** The two tables split the rows the pane has; a section
	that leaves rows out says `… +N more`; below six lines the display falls
	back to the one-line counts. A full frame never scrolls its header away.
- **Fits the width.** Model names are truncated and columns are dropped as the
	pane narrows — `Chg` first, then the extra columns, then `Tot`, `In`, `Out`,
	`Ref`, `Msgs` — and the title becomes `Today` / `Window` when the full one
	no longer fits. Every line is at most the pane width.

- **The quota section is one line per source, right-aligned.** The first
	source shares the `=== Skynet ===` title line; each further configured
	source gets its own line, in the order Go, Cursor, Cursor/other,
	OpenRouter. Every line's block sits against the pane's right edge, with the
	space after the title absorbing the spare columns, so the first block does
	not read as part of the title. A line never wraps: its labels abbreviate
	(`G`, `C`, `C/o`, `p`, `t`) and then that source's fields drop from the
	right, so one source narrowing never removes another. `today` is the
	source's spend as a percentage of its sustainable daily allowance; Go takes
	it from the first reading after UTC midnight, while Cursor counts it from
	its message log. `pace` is the average rate with `%/d`. The subscription
	reset is assumed at 00:00Z of the provider's reset date (02:00 local in
	winter) for the pace and today budget, and `(Nd left)` is shown where the
	source has a known end. A configured source that cannot
	be read shows `?`; one that is not configured is omitted. The read is
	synchronous with a three-second timeout and a failure never removes a
	table.

- **The age counter sits under the header, and each row has its own.** The
	line under the title carries `data 3m12s ago` at the left, with that
	line's quota source keeping the right edge; a pane whose only source fits
	on the title line gets a line of its own for the counter. The `Chg`
	column at the right of each table row is that model's own age. Both are
	the time since the visible data last changed: new usage in either table,
	or a quota number that moved. They restart at `0s` on the frame that shows
	the change. What the clock alone moves — a refusal's age beside its count,
	the pace — is not a change, so an idle panel keeps counting instead of
	resetting every minute. One-shot runs print neither: they have no previous
	frame to compare against. Both are cut to the pane width like every other
	line, and `Chg` is dropped first when the pane narrows.

- **No typed input reaches the screen.** Watch mode disables terminal echo so
	text typed while the watch runs does not appear; control signals such as
	Ctrl-C still work. One-shot runs leave the terminal alone.

Enforced by `test/test_render.py` (height and width sweeps),
`test/test_terminal.py` (cursor, alternate screen, inotify),
`test/test_stats.py` (the watch's incremental read),
`test/test_render_table.py`, `test/test_quota.py` (the quota line) and
`test/test_counter.py` (the age counter).
