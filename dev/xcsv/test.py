"""Run xcsv's checked-in cases."""

from test import raw

if __name__ == "__main__":
	raw.test_tokenize()
	raw.test_serialize()
	raw.test_comment()
	raw.test_roundtrip()
