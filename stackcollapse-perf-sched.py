#!/usr/bin/env python3
#
# This program generates collapsed off-cpu stacks fit for use by flamegraph.py
# from scheduler data collected via perf_events.
#
# Copyright (c) 2015 by MemSQL. All rights reserved.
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
import sys
from collections import defaultdict


def truthy(value: str | None) -> bool:
    return value not in (None, "", "0", "false", "False")


def get_var(line: str, variable: str) -> str:
    match = re.search(variable + r"=[^\s]+", line)
    if not match:
        return ""
    text = match.group(0)
    return text[len(variable) + 1 :]


def get_timestamp(line: str) -> str:
    match = re.search(r" [^ :]+:", line)
    return match.group(0)[1:-1] if match else "0"


def get_function_name(line: str) -> str:
    fields = line.split()
    if len(fields) <= 2:
        return ""
    return " ".join(fields[1:-1])


def main() -> int:
    record_tid = False
    record_wake_stack = False
    recurse = False
    files: list[str] = []
    args = sys.argv[1:]
    i = 0
    while i < len(args):
        if args[i] == "-v" and i + 1 < len(args):
            name, _, value = args[i + 1].partition("=")
            if name == "record_tid":
                record_tid = truthy(value)
            elif name == "record_wake_stack":
                record_wake_stack = truthy(value)
            elif name == "recurse":
                recurse = truthy(value)
            i += 2
        else:
            files.append(args[i])
            i += 1
    if recurse:
        record_wake_stack = True

    switchpid = "0"
    switchcommand = ""
    switchtime = "0"
    switchstack = ""
    wakecommand = ""
    wakepid = "0"
    wakestack = ""
    stat_next_pid = "0"
    stat_next_command = ""
    stat_delay_ns = 0

    switch_stacks: dict[str, str] = {}
    switch_time: dict[str, str] = {}
    last_switch_stacks: dict[str, str] = {}
    last_switch_time: dict[str, str] = {}
    last_wake_time: dict[str, str] = {}
    stack_times: defaultdict[str, int] = defaultdict(int)

    for line in fileinput.input(files if files else ("-",), encoding="utf-8"):
        line = line.rstrip("\n")
        if not line.startswith("#") and "sched:sched_switch" in line:
            switchcommand = get_var(line, "comm")
            switchpid = get_var(line, "prev_pid")
            switchtime = get_timestamp(line)
            switchstack = ""
            continue

        if switchpid != "0" and re.match(r"^\s", line):
            func = get_function_name(line)
            switchstack = func if switchstack == "" else func + ";" + switchstack
            continue

        if switchpid != "0" and line == "":
            switch_stacks[switchpid] = switchstack
            last_switch_stacks.pop(switchpid, None)
            switch_time[switchpid] = switchtime
            last_switch_time[switchpid] = switchtime
            switchpid = "0"
            switchcommand = ""
            switchstack = ""
            continue

        if not line.startswith("#") and ("sched:sched_stat_sleep" in line or "sched:sched_stat_blocked" in line):
            fields = line.split()
            wakecommand = fields[0] if fields else ""
            wakepid = fields[1] if len(fields) > 1 else "0"
            waketime = get_timestamp(line)
            stat_next_command = get_var(line, "comm")
            stat_next_pid = get_var(line, "pid")
            stat_delay_ns = int(get_var(line, "delay") or 0)
            wakestack = ""
            continue

        if stat_next_pid != "0" and re.match(r"^\s", line):
            func = get_function_name(line)
            wakestack = func if wakestack == "" else wakestack + ";" + func
            continue

        if stat_next_pid != "0" and line == "":
            if stat_next_pid in switch_stacks:
                last_wake_time[stat_next_pid] = waketime
                stack = switch_stacks[stat_next_pid]
                if recurse or record_wake_stack:
                    stack = stack + ";" + wakestack
                    stack += ";" + (f"{wakecommand}-{wakepid}" if record_tid else wakecommand)
                if recurse:
                    if float(last_wake_time.get(wakepid, 0) or 0) > float(last_switch_time.get(stat_next_pid, 0) or 0):
                        stack = stack + ";-;" + last_switch_stacks.get(wakepid, "")
                    last_switch_stacks[stat_next_pid] = stack
                del switch_stacks[stat_next_pid]
                if record_tid:
                    stack_times[f"{stat_next_command}-{stat_next_pid};{stack}"] += stat_delay_ns
                else:
                    stack_times[f"{stat_next_command};{stack}"] += stat_delay_ns
            wakecommand = ""
            wakepid = "0"
            stat_next_pid = "0"
            stat_next_command = ""
            stat_delay_ns = 0

    for stack, ns in stack_times.items():
        us = int(ns / 1000)
        if us > 0:
            print(stack, us)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
