#!/bin/sh
# Build the table, run the conformance suite and the composition cases, and write the summary.
set -eu
python test_compare.py
python make_table.py work
python run_suite.py work
python composition.py work
python summarize.py work results
