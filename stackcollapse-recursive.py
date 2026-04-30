#!/usr/bin/env python3
#
# stackcollapse-recursive  Collapse direct recursive backtraces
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
    stacks: defaultdict[str, float] = defaultdict(float)
    for line in fileinput.input(encoding="utf-8"):
        line = line.rstrip("\n")
        match = re.match(r"^(.*)\s+?(\d+(?:\.\d*)?)$", line)
        if not match or not match.group(1):
            continue
        result: list[str] = []
        last = ""
        for frame in match.group(1).split(";"):
            if frame != last:
                result.append(frame)
                last = frame
        stacks[";".join(result)] += float(match.group(2))
    for key in sorted(stacks):
        value = stacks[key]
        print(f"{key} {int(value) if value == int(value) else value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
