#!/usr/bin/env python3
#
# stackcollapse.py	collapse multiline stacks into single lines.
#
# Parses a multiline stack followed by a number on a separate line, and
# outputs a semicolon separated stack followed by a space and the number.
# If memory addresses (+0xd) are present, they are stripped, and resulting
# identical stacks are colased with their counts summed.
#
# USAGE: ./stackcollapse.py infile > outfile
#
# Copyright 2011 Joyent, Inc.  All rights reserved.
# Copyright 2011 Brendan Gregg.  All rights reserved.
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
#
# 14-Aug-2011	Brendan Gregg	Created this.

from __future__ import annotations

import fileinput
import re
from collections import defaultdict


def main() -> int:
    headerlines = 3
    includeoffset = False
    collapsed: defaultdict[str, int] = defaultdict(int)
    stack: list[str] = []

    for nr, line in enumerate(fileinput.input(encoding="utf-8")):
        if nr < headerlines:
            continue
        line = line.rstrip("\n")

        count_match = re.match(r"^\s*(\d+)+$", line)
        if count_match:
            joined = ";".join(stack)
            if includeoffset:
                joined = re.sub(r"\+[^+]*$", "", joined)
            collapsed[joined] += int(count_match.group(1))
            stack = []
            continue

        if re.match(r"^\s*$", line):
            continue

        frame = re.sub(r"^\s*", "", line)
        if not includeoffset:
            frame = re.sub(r"\+[^+]*$", "", frame)
        frame = re.sub(r"(::.*)[(<].*", r"\1", frame)
        if frame == "":
            frame = "-"

        inline: list[str] = []
        for func in re.split(r"->", frame):
            func = func.replace(";", ":")
            func = re.sub(r"^L", "", func)
            if inline:
                func += "_[i]"
            inline.append(func)
        stack[0:0] = inline

    for key in sorted(collapsed):
        print(f"{key} {collapsed[key]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
