<!-- spec-origin: ai -->
> **AI-written spec.** Authored by an AI agent, not by the human.

# Watcher

File-watching library. Watches a set of paths (files or directories) and calls a
callback with the changes detected in each read. Uses inotify when available,
polling otherwise.

## Goal

Must be simple to use and require very few lines for common use cases. Watch a
folder and be told when anything in it changes, with exclusions supported from
the start.

## Requirements

- `REMOVE`, `CREATE`, `CHANGE` are exposed by the entry module with values
	0, 1, 2 respectively.
- `watch(callback, paths, excludes)` starts watching. `paths` may be files or
	directories. `excludes` is required.
- The callback receives a dict keyed by the native (absolute, normalized) path
	of each changed file, mapped to one of `REMOVE`/`CREATE`/`CHANGE`. One entry
	per path per batch; duplicates within one read reduce to the lowest-valued
	event.
- `CREATE` is reported when a file or directory is created or moved into
	scope. `CHANGE` when a file is modified or closed after writing. `REMOVE`
	when a file or directory is deleted or moved out of scope (including
	self-events).
- Watching is recursive: newly created subdirectories are watched, and removed
	directories drop their watches.
- A file path is watched through its parent directory and filtered to the
	requested file, so editor inode replacement does not lose the watch.
- Excludes: a path equal to or under an excluded path is never reported.
	Excludes apply when a directory enters scope.
- When inotify is unavailable, a polling fallback detects create, change and
	remove.
- `get_notifier(paths, excludes)` returns a notifier (or the polling fallback)
	without starting a watch loop, so callers can poll with `check_once` or
	`read`.
- `check_once(notify, callback, timeout)` reads once and invokes `callback`
	with the resulting event dict when there are changes.
- `read(notify, timeout)` returns the raw event dict for one read.
- The underlying descriptor is closed on exit, including when the callback
	raises.

## Decisions

- **Signature keeps `excludes` required** (not defaulted), because a non-default
	argument cannot be type-hinted cleanly after a defaulted one; callback and
	paths come first so inline lists read well. (Review, settled.)
- **One event per path per batch.** `IN_MODIFY` + `IN_CLOSE_WRITE` reduce to a
	single `CHANGE`.
- **Interval is the backend timeout, not a batching window.** Inotify delivers
	as soon as events arrive; polling sleeps the interval between scans. It is
	internal (0.5 s) in this API.
- **Excludes are matched relative to the watched roots** (native paths after
	`to_native`).
- **Constants are bound to one internal definition** in the entry module, not
	redefined in each backend.
