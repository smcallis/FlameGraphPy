#!/usr/bin/env python3
#
# range-perf	Extract a time range from Linux "perf script" output.
#
# Copyright 2017 Netflix, Inc.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# 21-Feb-2017	Brendan Gregg	Created this.

from __future__ import annotations

import argparse
import math
import re
import sys


def main() -> int:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--timeraw", action="store_true")
    parser.add_argument("--timezerosecs", action="store_true")
    parser.add_argument("begin", nargs="?")
    parser.add_argument("end", nargs="?")
    args = parser.parse_args()
    if args.begin in (None, "-h", "--help") or args.end is None:
        print(f"USAGE: {sys.argv[0]} [options] min_seconds max_seconds", file=sys.stderr)
        return 2
    begin = float(args.begin)
    end = float(args.end)
    event_regexp = re.compile(r" +([0-9\.]+): *\S* *(\S+):")
    start = 0.0
    ok = False
    for line in sys.stdin:
        if line.startswith("#"):
            continue
        match = event_regexp.search(line)
        if match:
            ts = float(match.group(1))
            if start == 0:
                start = ts
            if args.timezerosecs:
                current_time = ts - math.floor(start)
            elif not args.timeraw:
                current_time = ts - start
            else:
                current_time = ts
            if current_time >= begin:
                ok = True
            if current_time > end:
                return 0
        if ok:
            sys.stdout.write(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
