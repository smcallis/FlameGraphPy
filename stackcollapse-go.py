#!/usr/bin/env python3
#
# stackcollapse-go.py  collapse golang samples into single lines.
#
# Copyright 2017 Sijie Yang (yangsijie@baidu.com).  All rights reserved.
#
#  This program is free software; you can redistribute it and/or
#  modify it under the terms of the GNU General Public License
#  as published by the Free Software Foundation; either version 2
#  of the License, or (at your option) any later version.
#
#  This program is distributed in the hope that it will be useful,
#  but WITHOUT ANY WARRANTY; without even the implied warranty of
#  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#  GNU General Public License for more details.
#
#  You should have received a copy of the GNU General Public License
#  along with this program; if not, write to the Free Software Foundation,
#  Inc., 59 Temple Place - Suite 330, Boston, MA  02111-1307, USA.
#
#  (http://www.gnu.org/copyleft/gpl.html)
#
# 16-Jan-2017   Sijie Yang   Created this.

from __future__ import annotations

import argparse
import fileinput
import re
import sys
from collections import defaultdict


def main() -> int:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--help", action="store_true")
    parser.add_argument("files", nargs="*")
    args = parser.parse_args()
    if args.help:
        print(f"USAGE: {sys.argv[0]} infile > outfile", file=sys.stderr)
        return 0

    state = "ignore"
    stacks: defaultdict[str, int] = defaultdict(int)
    frames: dict[str, str] = {}
    collapsed: defaultdict[str, int] = defaultdict(int)

    for line in fileinput.input(args.files if args.files else ("-",), encoding="utf-8"):
        if line.startswith("#"):
            continue
        line = line.rstrip("\n")
        if state == "ignore":
            if re.search(r"Samples:", line):
                state = "sample"
        elif state == "sample":
            match = re.match(r"^\s*([0-9]+)\s*[0-9]+: ([0-9 ]+)", line)
            if match:
                stacks[match.group(2)] += int(match.group(1))
            elif re.search(r"Locations", line):
                state = "location"
        elif state == "location":
            match = re.match(r"^\s*([0-9]*): 0x[0-9a-f]+ (M=[0-9]+ )?([^ ]+) .*", line)
            if match:
                frames[match.group(1)] = match.group(3)
            elif re.search(r"Mappings", line):
                break

    for stack, count in stacks.items():
        locs = stack.split(" ")
        locs = [frames.get(loc, loc) for loc in locs]
        collapsed[";".join(reversed(locs))] += count

    for key in sorted(collapsed):
        print(f"{key} {collapsed[key]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
