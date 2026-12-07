#!/usr/bin/env python3
"""Orchestrate the watcher test suite."""
import argparse
from xlib_dev import watcher,xtest

def run():
	return xtest.run(["test"])

def main():
	p = argparse.ArgumentParser(prog="test.py")
	p.add_argument("--watch", action="store_true", help="rerun on source or test changes")
	args = p.parse_args()
	if not args.watch:
		raise SystemExit(run())
	print("\n=== run ===")
	run()
	try:
		watcher.watch(lambda _: (print("\n=== run ==="), run()), ["."], [])
	except KeyboardInterrupt:
		print("\nInterrupted.")

if __name__ == "__main__":
	main()
