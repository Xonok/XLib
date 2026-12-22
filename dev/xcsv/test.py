"""Run xcsv's checked-in cases."""

from test import raw,table

if __name__ == "__main__":
	raw.test_tokenize()
	raw.test_serialize()
	raw.test_comment()
	raw.test_roundtrip()
	table.test_read_schema()
	table.test_read()
	table.test_write()
	table.test_roundtrip()
