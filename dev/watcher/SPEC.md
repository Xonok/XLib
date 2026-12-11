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
- `CREATE` is reported when a file is created or moved into scope, including a
	file that arrives inside a directory moved into scope. `CHANGE` when a file
	is modified or closed after writing. `REMOVE` when a file is deleted or
	moved out of scope.
- Directories are an implementation detail: the callback receives file paths
	only, never directories. Watching is recursive, so a caller watches a root
	and need not watch each subfolder.
- A batch is a notification, not a diff. A directory moved out of scope cannot
	be enumerated by inotify, so its files may be reported by polling and not by
	the inotify backend.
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
- **Excludes are matched by whole path components, not string prefixes.** A
	path equal to or under an excluded path is never reported; `cache2` is not
	under `cache`. The same rule decides whether an event path is inside a
	watched root.
- **Paths and excludes are canonicalized with `abspath`, `normpath` and
	`normcase`, and that form is stored and reported, not only compared.**
	Relative inputs resolve against the current directory. On Windows the
	reported paths are lowercase, which reflects the filesystem's own
	case-insensitivity; on POSIX `normcase` is a no-op.
- **Symlinks are not resolved.** `realpath` is deliberately absent, so a
	symlinked root and its target are different paths to the matcher; excludes
	must be supplied in the same form as the watched roots.
- **Constants are bound to one internal definition** in the entry module, not
	redefined in each backend.
- **Directories are internal.** They are traversed so files are picked up, but
	never reported. That keeps the callback uniform — a `REMOVE` path may no
	longer exist, so it cannot be tested for being a directory — and a directory
	moved into scope is reported as the files inside it, so the caller does not
	rescan.
