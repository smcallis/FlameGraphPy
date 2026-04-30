#!/usr/bin/env python3
#
# stackcollapse-ljp.py	collapse lightweight java profile reports
#				into single lines stacks.
#
# Copyright 2014 Brendan Gregg.  All rights reserved.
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
# 12-Jun-2014	Brendan Gregg	Created this.

from __future__ import annotations

import fileinput
import re


def main() -> int:
    count: str | None = None
    stack = ""
    for line in fileinput.input(encoding="utf-8"):
        line = re.sub(r"\(.*\)", "", line.rstrip("\n"))
        fields = line.split()
        if fields and fields[0] == "Total":
            if count:
                print(stack, count)
            return 0
        if len(fields) == 3:
            if count:
                print(stack, count)
            count = fields[0]
            stack = fields[2]
        elif len(fields) == 1:
            stack = fields[0] + ";" + stack
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
