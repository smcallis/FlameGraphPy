#!/usr/bin/env python3
#
# pkgsplit-perf.py	Split IP samples on package names "/", eg, Java.
#
# Copyright 2017 Netflix, Inc.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# 20-Sep-2016	Brendan Gregg	Created this.

from __future__ import annotations

import fileinput
import re


def main() -> int:
    include_pid = False
    include_tid = False
    for line in fileinput.input(encoding="utf-8"):
        if line.startswith("#"):
            continue
        if re.search(r"xen_hypercall_sched_op|cpu_idle|native_safe_halt", line):
            continue
        match = re.match(r"^\s+(\S.+?)\s+(\d+)/*(\d+)*\s.*?:.*:", line)
        if not match:
            continue
        if match.group(3):
            pid, tid = match.group(2), match.group(3)
        else:
            pid, tid = "?", match.group(2)
        if include_tid:
            pname = f"{match.group(1)}-{pid}/{tid}"
        elif include_pid:
            pname = f"{match.group(1)}-{pid}"
        else:
            pname = match.group(1)
        pname = pname.replace(" ", "_")

        rest = re.sub(r"^.*?:.*?:\s+", "", line)
        rest = re.sub(r" \(.*?\)$", "", rest).rstrip("\n")
        parts = rest.split(" ", 1)
        if len(parts) != 2:
            continue
        func = re.sub(r"^L", "", parts[1])
        func = re.sub(r"[0-9]", "X", func)
        func = func.replace("/", ";")
        print(f"{pname};{func} 1")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
