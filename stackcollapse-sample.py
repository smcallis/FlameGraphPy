#!/usr/bin/env python3
#
# Uses MacOS' /usr/bin/sample to generate a flamegraph of a process
#
# Copyright (c) 2017, Apple Inc.
#
# Redistribution and use in source and binary forms, with or without
# modification, are permitted provided that the following conditions are met:
#
# 1. Redistributions of source code must retain the above copyright notice,
# this list of conditions and the following disclaimer.
#
# 2. Redistributions in binary form must reproduce the above copyright notice,
# this list of conditions and the following disclaimer in the documentation
# and/or other materials provided with the distribution.
#
# THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
# AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
# IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE
# ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE
# LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR
# CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF
# SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS
# INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN
# CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE)
# ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE
# POSSIBILITY OF SUCH DAMAGE.

from __future__ import annotations

import fileinput
import re
import sys


IGNORE = {
    "libsystem_kernel`__psynch_cvwait",
    "libsystem_kernel`__select",
    "libsystem_kernel`__semwait_signal",
    "libsystem_kernel`__ulock_wait",
    "libsystem_kernel`__wait4",
    "libsystem_kernel`__workq_kernreturn",
    "libsystem_kernel`kevent",
    "libsystem_kernel`mach_msg_trap",
    "libsystem_kernel`read",
    "libsystem_kernel`semaphore_wait_trap",
    "__psynch_cvwait",
    "__select",
    "__semwait_signal",
    "__ulock_wait",
    "__wait4",
    "__workq_kernreturn",
    "kevent",
    "mach_msg_trap",
    "read",
    "semaphore_wait_trap",
}


def main() -> int:
    modules = True
    files: list[str] = []
    for arg in sys.argv[1:]:
        if arg == "MODULES=0":
            modules = False
        else:
            files.append(arg)

    found_stack = False
    level = -1
    nest = 0
    names: dict[int, str] = {}
    times: dict[int, int] = {}

    def print_stack(from_level: int, to_level: int) -> None:
        print_it = names.get(from_level) not in IGNORE
        for lnum in range(from_level, to_level - 1, -1):
            if print_it:
                frames = [names.get(0, "")]
                frames.extend(names.get(i, "") for i in range(1, lnum + 1))
                print(f"{';'.join(frames)} {times.get(lnum, 0)}")
            names.pop(lnum, None)
            times.pop(lnum, None)

    for raw_line in fileinput.input(files if files else ("-",), encoding="utf-8"):
        line = raw_line.rstrip("\n")
        if re.match(r"^Call graph", line):
            found_stack = True
            continue
        if re.match(r"^Total number", line):
            found_stack = False
            print_stack(nest, 0)
            continue
        if not found_stack:
            continue
        indent_match = re.match(r"^    [^0-9]*[0-9]", line)
        if not indent_match:
            continue
        nest = int((len(indent_match.group(0)) - 5) / 2)
        normalized = re.sub(r"^[^0-9]*", "", line)
        fields = normalized.split()
        if not fields:
            continue
        sample_time = int(fields[0])
        fn1 = fields[1] if len(fields) > 1 else ""
        fn2 = fields[2] if len(fields) > 2 else ""
        func = fn1 if fn2 in ("(in", "") else fn1 + "." + fn2
        module_match = re.search(r"\(in [^)]*\)", line)
        if module_match and modules:
            module = module_match.group(0)[4:-1].replace(".dylib", "")
            func = module + "`" + func
        if nest <= level:
            print_stack(level, nest)
        names[nest] = func
        times[nest] = sample_time
        if nest > 0:
            times[nest - 1] = times.get(nest - 1, 0) - sample_time
        level = nest
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
