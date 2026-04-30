#!/usr/bin/env python3
#
# stackcollapse-stap.py	collapse multiline SystemTap stacks
#				into single lines.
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
# 16-Feb-2012	Brendan Gregg	Created this.

from __future__ import annotations

import fileinput
import re
from collections import defaultdict


def main() -> int:
    collapsed: defaultdict[str, int] = defaultdict(int)
    stack: list[str] = []
    for line in fileinput.input(encoding="utf-8"):
        line = line.rstrip("\n")
        match = re.match(r"^\s*(\d+)+$", line)
        if match:
            collapsed[";".join(stack)] += int(match.group(1))
            stack = []
            continue
        if re.match(r"^\s*$", line):
            continue
        frame = re.sub(r"^\s*", "", line)
        frame = re.sub(r"\+[^+]*$", "", frame)
        frame = re.sub(r".* : ", "", frame)
        if frame == "":
            frame = "-"
        stack.insert(0, frame)
    for key in sorted(collapsed):
        print(f"{key} {collapsed[key]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
