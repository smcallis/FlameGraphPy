#!/usr/bin/env python3
#
# stackcollapse-gdb  Collapse GDB backtraces
#
# Copyright 2014 Gabriel Corona. All rights reserved.
#
# CDDL HEADER START
#
# The contents of this file are subject to the terms of the
# Common Development and Distribution License (the "License").
# You may not use this file except in compliance with the License.
#
# You can obtain a copy of the license at docs/cddl1.txt or
# http://opensource.org/licenses/CDDL-1.0.
# See the License for the specific language governing permissions
# and limitations under the License.
#
# When distributing Covered Code, include this CDDL HEADER in each
# file and include the License file at docs/cddl1.txt.
# If applicable, add the following below this CDDL HEADER, with the
# fields enclosed by brackets "[]" replaced with your own identifying
# information: Portions Copyright [yyyy] [name of copyright owner]
#
# CDDL HEADER END

from __future__ import annotations

import fileinput
import re
from collections import defaultdict


def main() -> int:
    current = ""
    stacks: defaultdict[str, int] = defaultdict(int)
    for line in fileinput.input(encoding="utf-8"):
        line = line.rstrip("\n")
        if re.match(r"^Thread", line):
            current = ""
        else:
            match = re.match(r"^#[0-9]* *([^ ]*) ([^ ]*) ([^ ]*) ([^ ]*)", line)
            if match:
                function = match.group(3)
                if not re.match(r"0x[a-zA-Z0-9]*", match.group(1)):
                    function = match.group(1)
                current = function if current == "" else function + ";" + current
            elif current != "":
                stacks[current] += 1
                current = ""
    if current != "":
        stacks[current] += 1
    for key in sorted(stacks):
        print(f"{key} {stacks[key]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
