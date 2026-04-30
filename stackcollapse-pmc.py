#!/usr/bin/env python3
#
# Copyright (c) 2014 Ed Maste.  All rights reserved.
#
# Redistribution and use in source and binary forms, with or without
# modification, are permitted provided that the following conditions
# are met:
#
# 1. Redistributions of source code must retain the above copyright
#    notice, this list of conditions and the following disclaimer.
# 2. Redistributions in binary form must reproduce the above copyright
#    notice, this list of conditions and the following disclaimer in the
#    documentation and/or other materials provided with the distribution.
#
# THIS SOFTWARE IS PROVIDED BY THE AUTHOR AND CONTRIBUTORS "AS IS" AND
# ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
# IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE
# ARE DISCLAIMED.  IN NO EVENT SHALL THE AUTHOR OR CONTRIBUTORS BE LIABLE
# FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
# DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS
# OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION)
# HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT
# LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY
# OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF
# SUCH DAMAGE.
#
# stackcollapse-pmc.py		collapse hwpmc samples into single lines.

from __future__ import annotations

import fileinput
import re


def main() -> int:
    stack: list[str] = []
    prev_count: str | None = None
    prev_indent = -1
    for line in fileinput.input(encoding="utf-8"):
        match = re.match(r"^( *)[0-9.]+%  \[([0-9]+)\]\s*(\S+)", line)
        if not match:
            continue
        indent = len(match.group(1))
        if indent <= prev_indent and prev_count is not None:
            print(f"{';'.join(reversed(stack[0:prev_indent + 1]))} {prev_count}")
        while len(stack) <= indent:
            stack.append("")
        stack[indent] = match.group(3)
        prev_count = match.group(2)
        prev_indent = indent
    if prev_count is not None:
        print(f"{';'.join(reversed(stack[0:prev_indent + 1]))} {prev_count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
