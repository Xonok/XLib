# Watcher version history

> **Convention:** each entry cites the epiq ref of the release's ticket (e.g. `[ABC1234]`). Entries without a ref were released before this convention.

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
