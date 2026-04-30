#!/usr/bin/env python3
#
# stackcollapse-bpftrace.py	collapse bpftrace samples into single lines.
#
# USAGE ./stackcollapse-bpftrace.py infile > outfile
#
# Copyright 2018 Peter Sanford.  All rights reserved.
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

from __future__ import annotations

import fileinput
import re


def main() -> int:
    stack: list[str] = []
    in_stack = False
    for line in fileinput.input(encoding="utf-8"):
        line = line.rstrip("\n")
        if not in_stack:
            if re.match(r"^@\[$", line):
                in_stack = True
            else:
                match = re.match(r"^@\[,\s(.*)\]: (\d+)", line)
                if match:
                    print(f"{match.group(1)} {match.group(2)}")
            continue

        match = re.match(r"^,?\s?(.*)\]: (\d+)", line)
        if match:
            if len(match.group(1)):
                stack.append(match.group(1))
            print(f"{';'.join(reversed(stack))} {match.group(2)}")
            in_stack = False
            stack = []
        else:
            stack.append(re.sub(r"^\s+", "", line))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
