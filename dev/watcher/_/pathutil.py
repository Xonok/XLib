import os
def path_in_scope(path,paths):
	for path_outer in paths:
		if path_in_path(path,path_outer): return True
	return False
def path_in_path(path,path_outer):
	if path.startswith("."): return False
	return path.startswith(path_outer)
def to_native(path):
	return os.path.normpath(os.path.abspath(path))
def fix_paths(paths):
	return [to_native(p) for p in paths]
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
