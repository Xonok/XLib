from . import notifier

def watch(callback,paths,excludes):
	notify = notifier.get(paths,excludes)
	timeout = 0.5
	
	try:
		while True:
			events = notify.read(timeout)
			if not len(events): continue
			callback(events)
	except KeyboardInterrupt:
		print("Interrupted.")
	finally:
		notify.destroy()
def check_once(notify,callback,timeout=0.5):
	events = notify.read(timeout)
	if not len(events): return
	callback(events)
def read(notify,timeout=0.5):
	return notify.read(timeout)
