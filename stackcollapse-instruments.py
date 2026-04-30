#!/usr/bin/env python3
#
# stackcollapse-instruments.py
#
# Parses a file containing a call tree as produced by XCode Instruments
# (Edit > Deep Copy) and produces output suitable for flamegraph.py.
#
# USAGE: ./stackcollapse-instruments.py infile > outfile

from __future__ import annotations

import fileinput
import re


def main() -> int:
    stack: list[str] = []
    iterator = iter(fileinput.input(encoding="utf-8"))
    next(iterator, None)
    for line in iterator:
        line = line.rstrip("\n")
        match = re.search(r"\d+\.\d+ (?:min|s|ms)\s+\d+\.\d+%\s+(\d+(?:\.\d+)?) (min|s|ms)\t \t(\s*)(.+)", line)
        if not match:
            raise SystemExit(1)
        func = match.group(4)
        depth = len(match.group(3))
        while len(stack) <= depth:
            stack.append("")
        stack[depth] = func
        prefix = "".join(f"{stack[i]};" for i in range(depth))
        time = float(match.group(1))
        if match.group(2) == "min":
            time *= 60 * 1000
        elif match.group(2) == "s":
            time *= 1000
        print(f"{prefix}{func} {time:.0f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
