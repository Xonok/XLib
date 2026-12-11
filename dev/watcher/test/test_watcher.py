import os,time,tempfile
from xlib_dev import watcher,xtest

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
