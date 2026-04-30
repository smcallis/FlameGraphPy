#!/usr/bin/env python3
#
# Copyright 2018 Miriam Lauter (lauter.miriam@gmail.com).  All rights reserved.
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
# 13-Apr-2018   Miriam Lauter   Created this.

from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict

SCALE_FACTOR = 1000000


def is_end_of_trace(line: str) -> bool:
    return re.match(r"^(\t|TRACE END)", line) is not None


def add_current_stack(stack: list[str], duration: float, stacks: defaultdict[str, float]) -> None:
    stacks[";".join(stack)] += SCALE_FACTOR * duration


def format_count(value: float) -> str:
    return str(int(value)) if value == int(value) else f"{value:g}"


def main() -> int:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("-h", "--help", action="store_true")
    parser.add_argument("-t", action="store_true", dest="time_mode")
    parser.add_argument("-c", action="store_true", dest="count_mode")
    parser.add_argument("file", nargs="?")
    args = parser.parse_args()
    if args.help or not args.file:
        print("stackcollapse-xdebug.py  collapse php function traces into single lines.")
        print(f"USAGE: {sys.argv[0]} [OPTIONS] infile > outfile")
        return 0 if args.help else 1
    do_time = not args.count_mode

    with open(args.file, encoding="utf-8") as handle:
        for line in handle:
            if line.startswith("TRACE START"):
                break

        stacks: defaultdict[str, float] = defaultdict(float)
        current_stack: list[str] = []
        was_exit = False
        prev_start_time = 0.0

        if do_time:
            for line in handle:
                if is_end_of_trace(line):
                    break
                parts = re.split(r"\t+", line.rstrip("\n"))
                if len(parts) < 4:
                    continue
                is_exit = parts[2]
                current_time = float(parts[3])
                if is_exit != "0":
                    if not current_stack:
                        print("[WARNING] Found function exit without corresponding entrance. Discarding line. Check your input.")
                        continue
                    add_current_stack(current_stack, current_time - prev_start_time, stacks)
                    current_stack.pop()
                else:
                    if current_stack:
                        add_current_stack(current_stack, current_time - prev_start_time, stacks)
                    if len(parts) > 5:
                        current_stack.append(parts[5])
                prev_start_time = current_time
        else:
            for line in handle:
                if is_end_of_trace(line):
                    break
                parts = re.split(r"\t+", line.rstrip("\n"))
                if len(parts) < 3:
                    continue
                if parts[2] == "1":
                    if not was_exit:
                        stacks[";".join(current_stack)] += 1
                    if current_stack:
                        current_stack.pop()
                    was_exit = True
                else:
                    if len(parts) > 5:
                        current_stack.append(parts[5])
                    was_exit = False

    for stack, count in stacks.items():
        print(f"{stack} {format_count(count)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
