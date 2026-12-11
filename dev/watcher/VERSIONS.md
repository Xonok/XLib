# Watcher version history

> **Convention:** each entry cites the epiq ref of the release's ticket (e.g. `[ABC1234]`). Entries without a ref were released before this convention.

## 1_0_1 [PMR34J4]

Exclusion and scope matching now compares whole path components instead of
string prefixes, so `/a/foo` no longer contains `/a/foobar` and a watched
`target.txt` no longer reports `target.txt.bak`.

Paths and excludes are canonicalized with `abspath`, `normpath` and `normcase`
before they are stored and compared. Trailing separators, `.` and `..`
segments, and Windows case differences therefore match the way the filesystem
does; on POSIX `normcase` is a no-op. Symlinks are still not resolved, now by
decision. The `path.startswith(".")` guard is gone — normalisation happens at
the entry point, not in the matcher.

This removes the prefix-matching limitation recorded in 1_0_0.

## 1_0_0 [MD11WMF]

Initial release of the file-watching library.

Public API: `watch`, `get_notifier`, `check_once`, `read`, and the `REMOVE`,
`CREATE`, `CHANGE` constants.

Watches files and directories recursively — a path may be a file or a directory,
subdirectories are watched as they appear, and exclusions are applied as a
directory enters scope — using inotify when available and a polling fallback
otherwise. The callback receives file paths only: directories are traversed
internally and never reported.

Known limitations in this release:

- A directory moved out of scope is enumerated by the polling backend (one
	`REMOVE` per file) but not by inotify, which cannot see the files inside. A
	batch is a notification, not a diff.
- Exclusion matching compares string prefixes, so an excluded path also excludes
	paths that merely start with the same string (`/a/foo` excludes `/a/foobar`).
