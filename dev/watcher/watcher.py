from ._ import watcher,notifier

#Events
REMOVE = notifier.REMOVE #0 - file moved out of scope or removed.
CREATE = notifier.CREATE #1 - file moved into scopre or created.
CHANGE = notifier.CHANGE #2 - file changed.
def watch(callback,paths:list[str],excludes:list[str]):
	"""
	On every set of file changes, callback is called with a dict of
	{path: event}, where event is REMOVE, CREATE or CHANGE.
	Example callback:
	def on_change(events):
		for path,evt in events.items():
			#do stuff
	"""
	watcher.watch(callback,paths,excludes)
def get_notifier(paths,excludes):
	return notifier.get(paths,excludes)
def check_once(notify,callback,timeout=0.5):
	return watcher.check_once(notify,callback,timeout)
def read(notify,timeout=0.5):
	return notify.read(timeout)
