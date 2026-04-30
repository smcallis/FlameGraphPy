#!/usr/bin/env python3
#
# stackcollapse-vsprof.py
#
# Parses the CSV file containing a call tree from a visual studio profiler and produces an output suitable for flamegraph.py.
#
# USAGE: python3 stackcollapse-vsprof.py infile > outfile

from __future__ import annotations

import re
import sys


def massage_function_names(value: str) -> str:
    return re.sub(r"\s+", "", value).strip('"')


def parse_integer(value: str) -> int:
    return int(re.sub(r"[., ]", "", value).strip('"'))


def print_stack_trace(stack: list[str], sample: int) -> None:
    print(f"{';'.join(stack)} {sample}")


def main() -> int:
    if len(sys.argv) != 2:
        print(sys.argv[1] if len(sys.argv) > 1 else "")
        print("Usage : stackcollapse-vsprof.py <in.cvs> > out.txt")
        return 0

    line_parser_rx = re.compile(
        r'^\s*(\d+?),(\"[^\"]+\"|[^,]+),(\"[^\"]+\"|[^,]+),',
        re.X,
    )
    stack: list[str] = []
    previous_samples = 0
    with open(sys.argv[1], encoding="utf-8") as fh:
        for line_number, current_line in enumerate(fh, start=1):
            if line_number == 1 or re.match(r"^\s*$", current_line):
                continue
            match = line_parser_rx.match(current_line)
            if not match:
                raise SystemExit(f"Error in regular expression at line {line_number} : {current_line}")
            level = int(match.group(1))
            function = massage_function_names(match.group(2))
            samples = parse_integer(match.group(3))
            stack_len = len(stack)
            if not level:
                continue
            if level > stack_len + 1:
                raise SystemExit(f"Error in stack at line {line_number} : {current_line}")
            if level <= stack_len:
                print_stack_trace(stack, previous_samples)
                to_remove = level - stack_len - 1
                del stack[to_remove:]
            if stack_len >= 1000:
                raise SystemExit(f"Stack overflow at line {line_number}")
            stack.append(function)
            previous_samples = samples
    print_stack_trace(stack, previous_samples)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
