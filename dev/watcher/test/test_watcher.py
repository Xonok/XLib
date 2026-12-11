import os,time,tempfile
from xlib_dev import watcher,xtest
from dev.watcher._ import pathutil

def test_watch():
	scenarios = [
		_case_file_creation,
		_case_file_modification,
		_case_file_removal,
		_case_directory_creation,
		_case_recursion,
		_case_file_in_new_directory,
		_case_file_path_filtering,
		_case_excludes,
	]
	for make in scenarios:
		with tempfile.TemporaryDirectory() as root:
			paths, excludes, actions, check = make(root)
			batches, errors = _observe(paths, excludes, actions)
			xtest.equal(errors, [], f"{make.__name__}: unexpected errors")
			check(batches)

def test_constants():
	xtest.equal(watcher.REMOVE, 0, "REMOVE is 0")
	xtest.equal(watcher.CREATE, 1, "CREATE is 1")
	xtest.equal(watcher.CHANGE, 2, "CHANGE is 2")

def test_path_in_path():
	"""The matcher: equality, whole components, and the filesystem root."""
	root = os.path.abspath(os.sep)
	a = os.path.join(root, "a")
	child = os.path.join(a, "b")
	sibling = os.path.join(root, "ab")
	file_path = os.path.join(root, "target.txt")
	cases = [
		(a, a, True),
		(child, a, True),
		(sibling, a, False),
		(child, root, True),
		(file_path, file_path, True),
		(file_path + ".bak", file_path, False),
		(os.path.join(child, "..", "c"), child, False),
		(a + os.sep, a, True),
	]
	for path, outer, expected in cases:
		xtest.equal(pathutil.path_in_path(path, outer), expected,
			f"{path!r} in {outer!r}")

def test_scope_file_prefix():
	"""A watched file is not a string prefix: its name-prefix sibling stays silent."""
	with tempfile.TemporaryDirectory() as root:
		obs = _observe_file_prefix(root)
	cases = [
		("name-prefix sibling stays out of scope", obs, []),
		("a leaked name-prefix sibling is caught",
			{"events": [(obs["forbidden"], watcher.CHANGE)], "errors": [],
				"forbidden": obs["forbidden"]},
			[f"out-of-scope path reported: {obs['forbidden']}"]),
	]
	for name, observation, expected in cases:
		xtest.equal(observation["errors"], [], f"{name}: unexpected errors")
		xtest.equal(_judge_forbidden(observation), expected, name)

def test_scope_exclude_prefix():
	"""An excluded directory is not a string prefix: its name-prefix sibling stays watched."""
	with tempfile.TemporaryDirectory() as root:
		obs = _observe_directory_prefix(root)
	cases = [
		("name-prefix sibling stays watched", obs, []),
		("a missing name-prefix sibling is caught",
			{"events": [], "errors": [], "required": obs["required"]},
			[f"in-scope path not reported: {obs['required']}"]),
	]
	for name, observation, expected in cases:
		xtest.equal(observation["errors"], [], f"{name}: unexpected errors")
		xtest.equal(_judge_required(observation), expected, name)

def test_scope_new_directory_prefix():
	"""A new directory whose name extends an excluded one is still scanned."""
	with tempfile.TemporaryDirectory() as root:
		obs = _observe_new_directory_prefix(root)
	cases = [
		("new name-prefix directory is scanned", obs, []),
		("a skipped name-prefix directory is caught",
			{"events": [], "errors": [], "required": obs["required"]},
			[f"in-scope path not reported: {obs['required']}"]),
	]
	for name, observation, expected in cases:
		xtest.equal(observation["errors"], [], f"{name}: unexpected errors")
		xtest.equal(_judge_required(observation), expected, name)

def _observe_file_prefix(root):
	"""Driver: watch one file, then touch a sibling whose name extends it."""
	target = os.path.join(root, "target.txt")
	sibling = os.path.join(root, "target.txt.bak")
	with open(target, "w") as f:
		f.write("x")
	with open(sibling, "w") as f:
		f.write("x")
	time.sleep(0.2)
	batches, errors = _observe([target], [], [lambda: _append(sibling)])
	return {"events": _all_events(batches), "errors": errors, "forbidden": sibling}

def _observe_directory_prefix(root):
	"""Driver: exclude one directory, then modify a file in a sibling that extends its name."""
	excluded = os.path.join(root, "ignored")
	sibling = os.path.join(root, "ignored2")
	required = os.path.join(sibling, "x.txt")
	os.mkdir(excluded)
	os.mkdir(sibling)
	with open(required, "w") as f:
		f.write("x")
	time.sleep(0.2)
	batches, errors = _observe([root], [excluded], [lambda: _append(required)])
	return {"events": _all_events(batches), "errors": errors, "required": required}

def _append(path):
	with open(path, "a") as f:
		f.write("y")

def _observe_new_directory_prefix(root):
	"""Driver: exclude one directory, then create a sibling that extends its name."""
	excluded = os.path.join(root, "ignored")
	sibling = os.path.join(root, "ignored2")
	required = os.path.join(sibling, "x.txt")
	os.mkdir(excluded)
	time.sleep(0.2)

	def make():
		os.mkdir(sibling)
		with open(required, "w") as f:
			f.write("x")

	batches, errors = _observe([root], [excluded], [make])
	return {"events": _all_events(batches), "errors": errors, "required": required}

def _judge_forbidden(obs):
	"""Verdict: an event for a path outside the watch root."""
	if any(path == obs["forbidden"] for path, _ in obs["events"]):
		return [f"out-of-scope path reported: {obs['forbidden']}"]
	return []

def _judge_required(obs):
	"""Verdict: a path in scope that never arrived."""
	if any(path == obs["required"] for path, _ in obs["events"]):
		return []
	return [f"in-scope path not reported: {obs['required']}"]

def _observe(paths, excludes, actions, wait=0.8, timeout=4.0):
	batches = []
	errors = []

	def cb(events):
		batches.append({k: v for k, v in events.items()})

	try:
		notify = watcher.get_notifier(paths, excludes)
	# ruff: ignore[BLE001] — a failed construction is part of the observation
	except Exception as e:
		errors.append(e)
		return batches, errors
	try:
		time.sleep(0.7)
		for action in actions:
			action()
			until = time.time() + wait
			while time.time() < until:
				try:
					watcher.check_once(notify, cb, 0.1)
				# ruff: ignore[BLE001] — a failed read is part of the observation
				except Exception as e:
					errors.append(e)
					break
		until = time.time() + 0.5
		while time.time() < until:
			try:
				watcher.check_once(notify, cb, 0.1)
			# ruff: ignore[BLE001] — a failed read is part of the observation
			except Exception as e:
				errors.append(e)
				break
	finally:
		try:
			notify.destroy()
		# ruff: ignore[BLE001] — a failed cleanup is part of the observation
		except Exception as e:
			errors.append(e)
	return batches, errors

def _all_events(batches):
	out = []
	for batch in batches:
		for path, evt in batch.items():
			out.append((path, evt))
	return out

def _case_file_creation(root):
	path = os.path.join(root, "a.txt")
	return [root], [], [lambda: open(path, "w").close()], \
		lambda bs: xtest.true(
			any(p == path and e == watcher.CREATE for p, e in _all_events(bs)),
			f"creation not reported: {_all_events(bs)}")

def _case_file_modification(root):
	path = os.path.join(root, "a.txt")
	with open(path, "w") as f:
		f.write("x")
	time.sleep(0.2)
	return [root], [], [lambda: open(path, "a").write("y")], \
		lambda bs: xtest.true(
			any(p == path and e == watcher.CHANGE for p, e in _all_events(bs)),
			f"modification not reported: {_all_events(bs)}")

def _case_file_removal(root):
	path = os.path.join(root, "a.txt")
	with open(path, "w") as f:
		f.write("x")
	time.sleep(0.2)
	return [root], [], [lambda: os.remove(path)], \
		lambda bs: xtest.true(
			any(p == path and e == watcher.REMOVE for p, e in _all_events(bs)),
			f"removal not reported: {_all_events(bs)}")

def _case_directory_creation(root):
	sub = os.path.join(root, "sub")
	return [root], [], [lambda: os.mkdir(sub)], \
		lambda bs: xtest.equal(
			bs, [], f"directory creation should be silent: {_all_events(bs)}")

def _case_recursion(root):
	sub = os.path.join(root, "sub")
	child = os.path.join(sub, "f.txt")

	def mk_sub():
		os.mkdir(sub)

	def mk_child():
		with open(child, "w") as f:
			f.write("x")

	return [root], [], [mk_sub, mk_child], \
		lambda bs: (xtest.true(
			any(p == child and e == watcher.CREATE for p, e in _all_events(bs)),
			f"nested file not reported: {_all_events(bs)}"),
			xtest.true(
				not any(p == sub for p, e in _all_events(bs)),
				f"directory reported: {_all_events(bs)}"))

def _case_file_in_new_directory(root):
	sub = os.path.join(root, "sub")
	child = os.path.join(sub, "f.txt")

	def mk():
		os.mkdir(sub)
		with open(child, "w") as f:
			f.write("x")

	return [root], [], [mk], \
		lambda bs: xtest.true(
			any(p == child and e == watcher.CREATE for p, e in _all_events(bs)),
			f"file in a new directory not reported: {_all_events(bs)}")

def _case_file_path_filtering(root):
	target = os.path.join(root, "target.txt")
	sibling = os.path.join(root, "sibling.txt")
	with open(target, "w") as f:
		f.write("x")
	with open(sibling, "w") as f:
		f.write("x")
	time.sleep(0.2)
	return [target], [], [lambda: open(sibling, "a").write("y")], \
		lambda bs: xtest.true(
			not any(p == sibling for p, e in _all_events(bs)),
			f"sibling leaked: {_all_events(bs)}")

def _case_excludes(root):
	ignored_dir = os.path.join(root, "ignored")
	os.mkdir(ignored_dir)
	ignored_file = os.path.join(ignored_dir, "x.txt")
	kept_file = os.path.join(root, "kept.txt")
	time.sleep(0.2)
	return [root], [ignored_dir], \
		[lambda: open(ignored_file, "w").close(),
		 lambda: open(kept_file, "w").close()], \
		lambda bs: (xtest.true(
			not any(p == ignored_file for p, e in _all_events(bs)),
			f"excluded file leaked: {_all_events(bs)}"),
			xtest.true(
				any(p == kept_file and e == watcher.CREATE for p, e in _all_events(bs)),
				f"non-excluded file not reported: {_all_events(bs)}"))
