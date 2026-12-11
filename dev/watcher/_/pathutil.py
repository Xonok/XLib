import os
def path_in_scope(path,paths):
	for path_outer in paths:
		if path_in_path(path,path_outer): return True
	return False
def path_in_path(path,path_outer):
	if not path or not path_outer: return False
	path = _normalize(path)
	path_outer = _normalize(path_outer)
	try:
		return os.path.commonpath([path,path_outer]) == path_outer
	except ValueError: #Mixed absolute/relative, or a different drive on Windows.
		return False
def _normalize(path):
	#Does not follow symlinks, on purpose.
	#On windows, makes paths lowercase, since case doesn't matter there anyway.
	return os.path.normpath(os.path.normcase(os.path.abspath(path)))
def fix_paths(paths):
	out = []
	for path in paths:
		if not path: continue
		out.append(_normalize(path))
	return out
def get_fpaths(path,excludes=None,results=None):
	if excludes is None:
		excludes = []
	if results is None:
		results = []
	if path_in_scope(path,excludes):
		return results
	if os.path.isfile(path):
		results.append(path)
	elif os.path.isdir(path):
		for path_inner in os.listdir(path):
			get_fpaths(os.path.join(path,path_inner),excludes,results)
	else:
		pass #Path doesn't exist.
	return results
def get_fpaths_all(paths,excludes=None):
	if excludes is None:
		excludes = []
	results = []
	for path in paths:
		get_fpaths(path,excludes,results)
	return results
