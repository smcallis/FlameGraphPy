#!/usr/bin/env python3
#
# stackcollapse-aix  Collapse AIX /usr/bin/procstack backtraces
#
# Parse a list of backtraces as generated with the poor man's aix-perf.py
# profiler

from __future__ import annotations

import fileinput
import re
from collections import defaultdict


def main() -> int:
    process = ""
    current = ""
    stacks: defaultdict[str, int] = defaultdict(int)

    def add_current() -> None:
        nonlocal current
        if current != "":
            stacks[process + ";" + current] += 1
            current = ""

    for line in fileinput.input(encoding="utf-8"):
        line = line.rstrip("\n")
        if re.match(r"^\d+:", line):
            add_current()
            match = re.match(r"^\d+: ([^ ]*)", line)
            process = match.group(1) if match else ""
            current = ""
            continue
        if re.match(r"^---------- tid# \d+", line):
            add_current()
            continue
        match = re.match(r"^(0x[0-9abcdef]*) *([^ ]*) ([^ ]*) ([^ ]*)", line)
        if match:
            function = re.sub(r"\(.*\)?", "", match.group(2))
            if re.match(r"^\[.*\]$", function):
                function = match.group(1)
            current = function + ";" + current if current else function

    add_current()
    for key in sorted(stacks):
        print(f"{key} {stacks[key]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
