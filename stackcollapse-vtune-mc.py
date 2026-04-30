#!/usr/bin/env python3
#
# stackcollapse-vtune-mc.py
#
# Parses the CSV file containing a call tree from Intel VTune memory-consumption profiler and produces an output suitable for flamegraph.py.
#
# AUTHOR: Rohith Bakkannagari
# 27-Nov-2019	UnpluggedCoder		Forked from stackcollapse-vtune.py, for memory-consumption flamegraph

from __future__ import annotations

import argparse
import re
import sys


def main() -> int:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("-s", "--size", action="store_true", dest="acc_size")
    parser.add_argument("file", nargs="?")
    args = parser.parse_args()
    if not args.file:
        print(f"Usage : {sys.argv[0]} [options] allocations.csv > out.folded", file=sys.stderr)
        return 1

    stack: list[str] = []
    row_counter = 0
    with open(args.file, encoding="utf-8") as fh:
        for curr_line in fh:
            if row_counter == 0 and curr_line.startswith("war:"):
                continue
            row_counter += 1
            if row_counter == 1:
                continue
            curr_line = curr_line.rstrip("\n").replace('"', "")
            match = re.search(
                r"(\s*)(.*?),([0-9]*?\.?[0-9]*?),([0-9]*?\.?[0-9]*?),([0-9]*?\.?[0-9]*?),(.*)",
                curr_line,
            )
            if not match:
                raise SystemExit(f"Error in regular expression on the current line {curr_line}")
            func = match.group(2) + "(" + match.group(6) + ")"
            depth = len(match.group(1))
            alloc_bytes = match.group(3)
            allocs = match.group(5)
            while len(stack) <= depth:
                stack.append("")
            stack[depth] = func
            if args.acc_size:
                if alloc_bytes == "":
                    continue
                value = alloc_bytes
            else:
                if float(allocs or 0) == 0:
                    continue
                value = allocs
            prefix = "".join(f"{stack[i]};" for i in range(depth))
            print(f"{prefix}{func} {value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
