#!/usr/bin/env python3
"""Orchestrate the watcher test suite."""
import argparse,os
from xlib_dev import watcher,xtest

HERE = os.path.dirname(os.path.abspath(__file__))
TESTS = os.path.join(HERE,"test")
EXCLUDES = [os.path.join(HERE,"__pycache__"),os.path.join(TESTS,"__pycache__")]

def run():
	return xtest.run([TESTS])

def main():
	p = argparse.ArgumentParser(prog="test.py")
	p.add_argument("--watch", action="store_true", help="rerun on source or test changes")
	args = p.parse_args()
	if not args.watch:
		raise SystemExit(run())
	print("\n=== run ===")
	run()
	try:
		watcher.watch(lambda _: (print("\n=== run ==="), run()), [HERE], EXCLUDES)
	except KeyboardInterrupt:
		print("\nInterrupted.")

if __name__ == "__main__":
	main()
