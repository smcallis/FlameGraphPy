#!/usr/bin/env python3
#
# stackcollapse-java-exceptions.py	collapse java exceptions (found in logs) into single lines.
#
# Copyright 2018 Paul de Verdiere. All rights reserved.

from __future__ import annotations

import argparse
import fileinput
import re
import sys
from collections import defaultdict


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--shorten-pkgs", action="store_true", default=False)
    parser.add_argument("--no-pkgs", action="store_true", default=False)
    parser.add_argument("--help", action="store_true")
    parser.add_argument("files", nargs="*")
    args = parser.parse_args()
    if args.help:
        print(f"USAGE: {sys.argv[0]} [options] infile > outfile", file=sys.stderr)
        raise SystemExit(0)
    return args


def shorten(func: str, no_pkgs: bool) -> str:
    match = re.match(r"(.*\.)([^.]+\.[^.]+)$", func)
    if not match:
        return func
    pkgs = re.sub(r"(\w)\w*", r"\1", match.group(1))
    return match.group(2) if no_pkgs else pkgs + match.group(2)


def main() -> int:
    args = parse_args()
    collapsed: defaultdict[str, int] = defaultdict(int)
    stack: list[str] = []

    for line in fileinput.input(args.files if args.files else ("-",), encoding="utf-8"):
        line = line.rstrip("\n")
        match = re.match(r"^\s*at ([^\(]*)", line)
        if match:
            func = match.group(1)
            if args.shorten_pkgs or args.no_pkgs:
                func = shorten(func, args.no_pkgs)
            stack.insert(0, func)
        elif stack:
            if re.match(r".*waiting on .*", line):
                continue
            collapsed[";".join(stack)] += 1
            stack = []

    if stack:
        collapsed[";".join(stack)] += 1
    for key in sorted(collapsed):
        print(f"{key} {collapsed[key]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
