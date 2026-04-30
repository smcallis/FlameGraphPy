#!/usr/bin/env python3
#
# thcstackcollapse.py	collapse thread hot/cold multiline stacks into
#			single lines.
#
# EXPERIMENTAL: This is a work in progress, and may not work properly.
#
# Copyright 2013 Joyent, Inc.  All rights reserved.
# Copyright 2013 Brendan Gregg.  All rights reserved.
#
# CDDL HEADER START
#
# The contents of this file are subject to the terms of the
# Common Development and Distribution License (the "License").
# You may not use this file except in compliance with the License.
#
# You can obtain a copy of the license at usr/src/OPENSOLARIS.LICENSE
# or http://www.opensolaris.org/os/licensing.
# See the License for the specific language governing permissions
# and limitations under the License.
#
# When distributing Covered Code, include this CDDL HEADER in each
# file and include the License file at usr/src/OPENSOLARIS.LICENSE.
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
    collapsed: defaultdict[str, int] = defaultdict(int)
    stack: list[str] = []
    for nr, line in enumerate(fileinput.input(encoding="utf-8")):
        if nr < 2:
            continue
        line = line.rstrip("\n")
        if re.match(r"^\s*$", line):
            continue
        match = re.match(r"^thread:(\d+) pid:(\d+) tid:(\d+) name:(.*?) oncpu:(\d+) ms:(\d+)$", line)
        if match:
            if int(match.group(6)) > 0:
                key = f"{','.join(stack)} {match.group(1)} {match.group(2)} {match.group(3)} {match.group(4)} {match.group(5)}"
                collapsed[key] += int(match.group(6))
            stack = []
            continue
        frame = re.sub(r"^\s*", "", line)
        frame = re.sub(r"\+.*$", "", frame)
        stack.insert(0, frame if frame else "-")
    for key in sorted(collapsed):
        print(f"{key} {collapsed[key]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
