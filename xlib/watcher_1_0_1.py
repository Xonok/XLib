## /_/inotify.py
"""
INTENT
This will be turned into a standalone xlib library once stable and useful.
Release before watcher
"""

import ctypes as _inotify__ctypes
import os as _inotify__os
import select as _inotify__select
import struct as _inotify__struct

_inotify__EVENT_HEADER = _inotify__struct.Struct("=iIII")
_inotify__MODIFY = 0x00000002
_inotify__CLOSE_WRITE = 0x00000008
_inotify__MOVED_FROM = 0x00000040
_inotify__MOVED_TO = 0x00000080
_inotify__CREATE = 0x00000100
_inotify__DELETE = 0x00000200
_inotify__DELETE_SELF = 0x00000400
_inotify__MOVE_SELF = 0x00000800
_inotify__Q_OVERFLOW = 0x00004000
_inotify__IS_IGNORED = 0x00008000
_inotify__IS_DIR = 0x40000000
_inotify__IO = _inotify__MODIFY | _inotify__CLOSE_WRITE | _inotify__MOVED_FROM | _inotify__MOVED_TO | _inotify__CREATE | _inotify__DELETE | _inotify__DELETE_SELF | _inotify__MOVE_SELF
_inotify__INFO = _inotify__Q_OVERFLOW | _inotify__IS_IGNORED | _inotify__IS_DIR
_inotify__WATCH_MASK = _inotify__IO
try:
	_libc = _inotify__ctypes.CDLL(None, use_errno=True)
	_libc.inotify_init.restype = _inotify__ctypes.c_int
	_libc.inotify_init.argtypes = []
	_libc.inotify_add_watch.restype = _inotify__ctypes.c_int
	_libc.inotify_add_watch.argtypes = [_inotify__ctypes.c_int,_inotify__ctypes.c_char_p,_inotify__ctypes.c_uint32]
	_libc.inotify_rm_watch.restype = _inotify__ctypes.c_int
	_libc.inotify_rm_watch.argtypes = [_inotify__ctypes.c_int,_inotify__ctypes.c_int]
	HAS_INOTIFY = True
except AttributeError:
	HAS_INOTIFY = False

def _inotify__create():
	if not HAS_INOTIFY:
		 raise OSError("inotify is not available")
	fd = _libc.inotify_init()
	if fd == -1:
		raise OSError(_inotify__ctypes.get_errno(), "inotify_init failed")
	return fd
def _inotify__add_watch(fd,path):
	wd = _libc.inotify_add_watch(fd,_inotify__os.fsencode(path),_inotify__WATCH_MASK)
	if wd == -1:
		raise OSError(_inotify__ctypes.get_errno(), "inotify_add_watch failed")
	return wd
def _inotify__remove_watch(fd,wd):
	_libc.inotify_rm_watch(fd,wd)
def _inotify__read_events(fd,timeout):
	ready,_,_ = _inotify__select.select([fd],[],[],timeout)
	if not ready:
		return []
	raw = _inotify__os.read(fd,65536)
	events = []
	offset = 0
	while offset < len(raw):
		wd,mask,_,namelen = _inotify__EVENT_HEADER.unpack_from(raw,offset)
		offset += _inotify__EVENT_HEADER.size
		name = raw[offset:offset+namelen].split(b"\0",1)[0]
		offset += (namelen+3) & ~3
		path = _inotify__os.fsdecode(name) if name else ""
		events.append((wd,mask,path))
	return events
def _inotify__destroy(fd):
	if fd != -1:
		_inotify__os.close(fd)
class _inotify__notifier:
	def __init__(self):
		self.fd = _inotify__create()
		self.paths = {}
	def add_watch(self,path):
		wd = _inotify__add_watch(self.fd,path)
		self.paths[wd] = path
	def read(self,timeout):
		events = _inotify__read_events(self.fd,timeout)
		"""
		Want to process events to a form that's useful to outsiders.
		Cases:
		*File modified: True
		*Nothing meaningful happened: False(gets dropped in watcher)
		*File no longer in scope: None(deleted or moved away, remove from watch list)

		Also, maybe the ctypes library should be more boring and
		just do any special-casing done in watcher?
		That sounds better.
		"""
		return [(self.paths[wd],evt) for wd,evt in events]
	def destroy(self):
		_inotify__destroy(self.fd)
##! /_/inotify.py
## /_/pathutil.py
import os as _pathutil__os
def _pathutil__path_in_scope(path,paths):
	for path_outer in paths:
		if _pathutil__path_in_path(path,path_outer): return True
	return False
def _pathutil__path_in_path(path,path_outer):
	if not path or not path_outer: return False
	path = _pathutil___normalize(path)
	path_outer = _pathutil___normalize(path_outer)
	try:
		return _pathutil__os.path.commonpath([path,path_outer]) == path_outer
	except ValueError: #Mixed absolute/relative, or a different drive on Windows.
		return False
def _pathutil___normalize(path):
	#Does not follow symlinks, on purpose.
	#On windows, makes paths lowercase, since case doesn't matter there anyway.
	return _pathutil__os.path.normpath(_pathutil__os.path.normcase(_pathutil__os.path.abspath(path)))
def _pathutil__fix_paths(paths):
	out = []
	for path in paths:
		if not path: continue
		out.append(_pathutil___normalize(path))
	return out
def _pathutil__get_fpaths(path,excludes=None,results=None):
	if excludes is None:
		excludes = []
	if results is None:
		results = []
	if _pathutil__path_in_scope(path,excludes):
		return results
	if _pathutil__os.path.isfile(path):
		results.append(path)
	elif _pathutil__os.path.isdir(path):
		for path_inner in _pathutil__os.listdir(path):
			_pathutil__get_fpaths(_pathutil__os.path.join(path,path_inner),excludes,results)
	else:
		pass #Path doesn't exist.
	return results
def _pathutil__get_fpaths_all(paths,excludes=None):
	if excludes is None:
		excludes = []
	results = []
	for path in paths:
		_pathutil__get_fpaths(path,excludes,results)
	return results
##! /_/pathutil.py
## /_/notifier.py
import time as _notifier__time
import os as _notifier__os

_notifier__REMOVE = 0 #Falsy
_notifier__CREATE = 1
_notifier__CHANGE = 2
_notifier__NONE = 99

def _notifier__get(paths,excludes):
	paths = _pathutil__fix_paths(paths)
	excludes = _pathutil__fix_paths(excludes)
	try:
		return _notifier__notifier(paths,excludes)
	except OSError:
		print("Notifier: no inotify available. Falling back to polling.")
		return _notifier__fallback_notifier(paths,excludes)
class _notifier__notifier:
	def __init__(self,paths,excludes):
		self.fd = _inotify__create()
		self.basepaths = {}
		self.wds = {}
		self.paths = paths
		self.excludes = excludes
		for path in paths:
			self.add_watch(path)
	def add_watch(self,path):
		base = path if _notifier__os.path.isdir(path) else _notifier__os.path.dirname(path)
		if _pathutil__path_in_scope(base,self.excludes): return
		if base in self.wds: return
		wd = _inotify__add_watch(self.fd,base)
		self.wds[base] = wd
		self.basepaths[wd] = base
		if _notifier__os.path.isdir(path):
			for fname in _notifier__os.listdir(path):
				child = _notifier__os.path.join(path,fname)
				if _notifier__os.path.isdir(child):
					self.add_watch(child)
	def remove_path(self,path):
		prefix = path + _notifier__os.sep
		for wd,p in list(self.basepaths.items()):
			if p == path or p.startswith(prefix):
				_inotify__remove_watch(self.fd,wd)
				self.basepaths.pop(wd,None)
				self.wds.pop(p,None)
	def read(self,timeout):
		events = _inotify__read_events(self.fd,timeout)
		events_out = {}
		evt_map = {
			_inotify__MODIFY: _notifier__CHANGE,
			_inotify__MOVED_TO: _notifier__CREATE,
			_inotify__MOVED_FROM: _notifier__REMOVE,
			_inotify__CREATE: _notifier__CREATE,
			_inotify__DELETE: _notifier__REMOVE,
			_inotify__DELETE_SELF: _notifier__REMOVE,
			_inotify__MOVE_SELF: _notifier__REMOVE,
			_inotify__CLOSE_WRITE: _notifier__CHANGE
		}
		for wd,mask,path in events:
			if mask & _inotify__IS_IGNORED:
				p = self.basepaths.pop(wd,None)
				if p is not None:
					self.wds.pop(p,None)
				continue
			if mask & _inotify__Q_OVERFLOW:
				#TODO: figure out what to do about this.
				continue
			base = self.basepaths.get(wd)
			if not base: continue
			if mask & _inotify__IS_DIR:
				fullpath = _notifier__os.path.join(base,path) if path else base
				if mask & (_inotify__CREATE | _inotify__MOVED_TO):
					self.add_watch(fullpath)
					fpaths = _pathutil__get_fpaths(fullpath,self.excludes)
					for fpath in fpaths:
						if not _pathutil__path_in_scope(fpath,self.paths): continue
						events_out[fpath] = min(_notifier__CREATE,events_out.get(fpath,_notifier__NONE))
				elif mask & _inotify__MOVED_FROM:
					self.remove_path(fullpath)
				continue
			evt = _notifier__NONE
			for k,v in evt_map.items():
				if mask & k:
					evt = min(evt,v)
			if evt == _notifier__NONE: continue
			fullpath = _notifier__os.path.join(base,path) if path else base
			prev = events_out.get(fullpath,_notifier__NONE)
			included = _pathutil__path_in_scope(fullpath,self.paths)
			excluded = _pathutil__path_in_scope(fullpath,self.excludes)
			if evt < prev and included and not excluded:
				events_out[fullpath] = evt
		return events_out
	def destroy(self):
		_inotify__destroy(self.fd)
class _notifier__fallback_notifier:
	def __init__(self,paths,excludes):
		self.paths = paths
		self.excludes = excludes
		self.mtimes = {}
		self.check_paths() #discards output, since this is the first run
	def add_watch(self,path):
		self.paths.append(path)
	def read(self,timeout):
		_notifier__time.sleep(timeout)
		return self.check_paths()
	def check_file(self,path):
		file_exists = _notifier__os.path.exists(path)
		if not file_exists:
			return None
		stat = _notifier__os.stat(path)
		mtime_new = (stat.st_mtime_ns,stat.st_size)
		return mtime_new
	def check_path(self,path,changes):
		mtime_old = self.mtimes.get(path)
		mtime_new = self.check_file(path)
		if mtime_old is None:
			changes[path] = _notifier__CREATE
		elif mtime_new is None:
			changes[path] = _notifier__REMOVE
		elif mtime_old != mtime_new:
			changes[path] = _notifier__CHANGE
		else:
			pass #Unchanged.
		self.mtimes[path] = mtime_new
		if mtime_new is None:
			del self.mtimes[path]
	def check_paths(self):
		fpaths = _pathutil__get_fpaths_all(self.paths,self.excludes)
		events = {}
		for fpath in fpaths:
			self.check_path(fpath,events)
		for fpath in list(self.mtimes.keys()):
			self.check_path(fpath,events)
		return events
	def destroy(self):
		pass
##! /_/notifier.py
## /_/watcher.py

def _watcher__watch(callback,paths,excludes):
	notify = _notifier__get(paths,excludes)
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
def _watcher__check_once(notify,callback,timeout=0.5):
	events = notify.read(timeout)
	if not len(events): return
	callback(events)
def _watcher__read(notify,timeout=0.5):
	return notify.read(timeout)
##! /_/watcher.py
## watcher.py

#Events
REMOVE = _notifier__REMOVE #0 - file moved out of scope or removed.
CREATE = _notifier__CREATE #1 - file moved into scopre or created.
CHANGE = _notifier__CHANGE #2 - file changed.
def watch(callback,paths:list[str],excludes:list[str]):
	"""
	On every set of file changes, callback is called with a dict of
	{path: event}, where event is REMOVE, CREATE or CHANGE.
	Example callback:
	def on_change(events):
		for path,evt in events.items():
			#do stuff
	"""
	_watcher__watch(callback,paths,excludes)
def get_notifier(paths,excludes):
	return _notifier__get(paths,excludes)
def check_once(notify,callback,timeout=0.5):
	return _watcher__check_once(notify,callback,timeout)
def read(notify,timeout=0.5):
	return notify.read(timeout)
##! watcher.py
