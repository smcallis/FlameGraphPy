#!/usr/bin/env python3
#
# stackcollapse-vtune.py
#
# Parses the CSV file containing a call tree from Intel VTune hotspots profiler and produces an output suitable for flamegraph.py.
#
# AUTHOR: Rohith Bakkannagari

from __future__ import annotations

import re
import sys


def main() -> int:
    if len(sys.argv) != 2:
        print(sys.argv[1] if len(sys.argv) > 1 else "")
        print("Usage : stackcollapse-vtune.py <out.cvs> > out.txt")
        return 0

    stack: list[str] = []
    with open(sys.argv[1], encoding="utf-8") as fh:
        for row_counter, curr_line in enumerate(fh, start=1):
            if row_counter == 1:
                continue
            curr_line = curr_line.rstrip("\n").replace('"', "")
            match = re.search(r"(\s*)(.*),(.*),.*,([0-9]*\.?[0-9]+)", curr_line)
            if not match:
                raise SystemExit("Error in regular expression on the current line")
            dll_name = match.group(3)
            func = dll_name + "!" + match.group(2)
            depth = len(match.group(1))
            self_time = float(match.group(4)) * 1000
            while len(stack) <= depth:
                stack.append("")
            stack[depth] = func
            if self_time != 0:
                prefix = "".join(f"{stack[i]};" for i in range(depth))
                print(f"{prefix}{func} {self_time:g}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
