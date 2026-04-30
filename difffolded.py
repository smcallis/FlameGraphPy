#!/usr/bin/env python3
#
# difffolded.py 	diff two folded stack files. Use this for generating
#			flame graph differentials.
#
# USAGE: ./difffolded.py [-hns] folded1 folded2 | ./flamegraph.py > diff2.svg
#
# COPYRIGHT: Copyright (c) 2014 Brendan Gregg.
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
# 28-Oct-2014	Brendan Gregg	Created this.

from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict


def read_folded(path: str, column: int, folded: dict[str, dict[int, float]], striphex: bool) -> float:
    total = 0.0
    with open(path, encoding="utf-8") as file:
        for line in file:
            line = line.rstrip("\n")
            match = re.match(r"^(.*)\s+?(\d+(?:\.\d*)?)$", line)
            if not match:
                continue
            stack = match.group(1)
            count = float(match.group(2))
            if striphex:
                stack = re.sub(r"0x[0-9a-fA-F]+", "0x...", stack)
            folded.setdefault(stack, defaultdict(float))[column] += count
            total += count
    return total


def format_number(value: float) -> str:
    return str(int(value)) if value == int(value) else str(value)


def main() -> int:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("-n", action="store_true", dest="normalize")
    parser.add_argument("-s", action="store_true", dest="striphex")
    parser.add_argument("-h", action="store_true", dest="help")
    parser.add_argument("files", nargs="*")
    args = parser.parse_args()
    if args.help or len(args.files) < 2:
        print(f"USAGE: {sys.argv[0]} [-hns] folded1 folded2 | flamegraph.py > diff2.svg", file=sys.stderr)
        return 2

    folded: dict[str, dict[int, float]] = {}
    total1 = read_folded(args.files[0], 1, folded, args.striphex)
    total2 = read_folded(args.files[1], 2, folded, args.striphex)
    for stack in folded:
        folded[stack].setdefault(1, 0)
        folded[stack].setdefault(2, 0)
        if args.normalize and total1 != total2:
            folded[stack][1] = int(folded[stack][1] * total2 / total1)
        print(f"{stack} {format_number(folded[stack][1])} {format_number(folded[stack][2])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
