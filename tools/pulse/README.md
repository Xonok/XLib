# pulse — local activity recorder

`pulse` records broad, raw signals about how this machine and its herdr/opencode
sessions are used, so questions that are not yet formulated can be answered
later. It deliberately does **not** analyse anything: it writes an append-only
event log, and every answer is a query against it.

The design rule is **capture now, decide later**. Adding a data source after the
fact cannot recover the missing days; adding an analysis to existing data can be
done at any time.

## What is recorded

| Source | Signals |
|---|---|
| `x11` | active window id, `WM_CLASS`, title, pid/comm, window type/state, desktop; title changes |
| `input` | per-second keyboard/mouse **activity counts**: keypresses, clicks by button, scroll, motion events and distance. No key identities, characters or cursor coordinates. |
| `pulse` | 15 s heartbeat: active window, idle ms, herdr focus, load, memory, battery; away/back at 2 min idle |
| `screensaver` | blank, unblank, lock events |
| `herdr` | per-session snapshots and deltas: focused workspace/tab/pane, tab create/rename/close, pane cwd, agent status and agent session id |
| `opencode` | session and message metadata: role/type, seq, timestamps, data length, model, tokens, cost. **Message content is never read.** |
| `git` | commits across configured roots: hash, author, timestamp, subject, refs |
| `fs` | files changed under configured roots: path, mtime, size (no content) |
| `browser` | Firefox/Chromium visit metadata: url, title, visit time |
| `handlog` | `work-<month>.txt` day entries: date, start/stop, computed segments, plan line, flags |
| `tasks` | taskview rows: id, status, title, due, category, tags, importance |

Not recorded: key identities or typed text, clipboard, message bodies, terminal
output, screenshots, audio, or anything sent off the machine. Input is counted,
never content; window titles and browser URLs are captured because they are the
only way to tell where time went, and they stay in the local database.

## Storage

- Database: `~/.local/share/pulse/events.db` (SQLite, WAL, mode 0600)
- Log: `~/.local/share/pulse/pulse.log`
- Config: `~/.config/pulse/config.json` (machine-specific paths live here;
	none are hard-coded in the tool)
- Lock: `~/.local/share/pulse/pulse.lock` (one daemon only)

One event row is the unit:

```
id | ts_ms | rec_ms | source | kind | key | data (JSON)
```

`ts_ms` is when the source says the event happened; `rec_ms` is when it was
recorded. A gap in `rec_ms` is a collector outage; a gap in `ts_ms` is life.
`key` is the entity id (window id, tab id, session id, path, commit hash, …).

### Example queries

```sql
-- time per active window class yesterday
SELECT json_extract(data,'$.class') AS class, count(*) * 15 / 60.0 AS minutes
FROM event WHERE source='pulse' AND kind='sample'
  AND date(ts_ms/1000,'unixepoch','localtime') = date('now','localtime','-1 day')
GROUP BY class ORDER BY minutes DESC;

-- prompts per herdr tab
SELECT json_extract(data,'$.session') AS session, key AS tab, count(*)
FROM event WHERE source='opencode' AND kind='message'
  AND json_extract(data,'$.type')='user'
GROUP BY session, tab;
```

## Install and run

```sh
tools/pulse/pulse.py install \
  --git-root "$HOME/GitHub" \
  --fs-root "$HOME/GitHub" --fs-root "$HOME/Documents" --fs-root "$HOME/Desktop" \
  --handlog-glob "$HOME/Desktop/work-*.txt"
```

Pass the roots that exist on the machine; they are written to the local config
and never hard-coded in the tool.

`install` writes the config if absent, links `~/.local/bin/pulse`, writes an
XFCE autostart entry (`~/.config/autostart/pulse.desktop`) and starts the
daemon. This host has no systemd, so XFCE autostart is the service mechanism;
`pulse` also holds a `flock` so a second copy exits.

Runtime dependencies: `xprop`, `xprintidle`, `xinput` and `xscreensaver-command`
(packages `x11-utils`, `xprintidle`, `xinput`, `xscreensaver`).

```sh
pulse status          # counts, last event per source
pulse tail -n 30      # recent rows
pulse run --once      # one collection pass (for testing)
pulse selftest        # parser/diff checks
```

## Notes and limits

- **X11 only.** The active-window source uses `xprop`, `xprintidle` and
	`xinput`; it is the XFCE session, not Wayland. A window covered by another
	window still reads as "active" — this is focus, not visibility.
- **Input is counted, not captured.** `xinput test-xi2 --root` is aggregated
	once per second: keypresses, buttons, scroll and motion distance. Key codes,
	characters and cursor positions are discarded immediately.
- **Input volume is the largest stream.** One row per second is ~86k rows/day;
	expect roughly 10 MB/day and a few GB/year.
- **Herdr polling is every 10 s**, so a tab focused and left within 10 s can be
	missed. Focus changes are derived from snapshot diffs plus the heartbeat.
- **opencode reads the live database read-only** (`mode=ro`), never writes it.
	Only metadata is selected; `session_message.data` is never read.
- **Browser copies** the live places/History database plus its WAL into a temp
	directory and queries the copy; a locked copy is skipped and retried.
- **Filesystem scanning is a full walk** every 5 minutes over the configured
	roots, recording only recently modified files. It is deliberately not
	inotify-per-directory, because a full scan survives restarts and needs no
	watch budget.
- **The hand log is an estimate of effective hours**, with rounded start/stop
	and deliberate down-adjustment for low focus. The recorder stores it as
	written; it is not a presence record.
- **No retention or aggregation yet.** Events are small (a few MB/day); analysis
	commands can be added once the questions are stable.
