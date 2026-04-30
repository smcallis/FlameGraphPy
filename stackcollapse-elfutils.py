#!/usr/bin/env python3
#
# stackcollapse-elfutils  Collapse elfutils stack (eu-stack) backtraces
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

import argparse
import fileinput
import re
import sys
from collections import defaultdict


def main() -> int:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--pid", action="store_true", dest="with_pid")
    parser.add_argument("--tid", action="store_true", dest="with_tid")
    parser.add_argument("files", nargs="*")
    args = parser.parse_args()

    pid = ""
    tid = ""
    current = ""
    stacks: defaultdict[str, int] = defaultdict(int)

    def add_current() -> None:
        nonlocal current
        if current != "":
            entry = current
            if args.with_tid:
                entry = f"TID={tid};{entry}"
            if args.with_pid:
                entry = f"PID={pid};{entry}"
            stacks[entry] += 1
            current = ""

    for line in fileinput.input(args.files if args.files else ("-",), encoding="utf-8"):
        line = line.rstrip("\n")
        match = re.match(r"^PID ([0-9]*)", line)
        if match:
            add_current()
            pid = match.group(1)
            continue
        match = re.match(r"^TID ([0-9]*)", line)
        if match:
            add_current()
            tid = match.group(1)
            continue
        match = re.match(r"^#[0-9]* *0x[0-9a-f]* (.*)", line)
        if match:
            current = match.group(1) if current == "" else f"{match.group(1)};{current}"
        elif re.match(r"^#[0-9]* *0x[0-9a-f]*", line):
            current = "[unknown]" if current == "" else "[unknown];" + current

    add_current()
    for key in sorted(stacks):
        print(f"{key} {stacks[key]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
