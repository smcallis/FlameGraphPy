#!/usr/bin/env python3
#
# files.py	Print file sizes in folded format, for a flame graph.
#
# This helps you understand storage consumed by a file system, by creating
# a flame graph visualization of space consumed.
#
# Copyright (c) 2017 Brendan Gregg.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# 03-Feb-2017   Brendan Gregg   Created this.

from __future__ import annotations

import os
import re
import sys


def usage() -> None:
    print(f"USAGE: {sys.argv[0]} [--xdev] [DIRECTORY]...", file=sys.stderr)
    print(f"   eg, {sys.argv[0]} /Users", file=sys.stderr)
    print("   To not descend directories on other filesystems:", file=sys.stderr)
    print(f"   eg, {sys.argv[0]} --xdev /", file=sys.stderr)
    print("Intended to be piped to flamegraph.py. Full example:", file=sys.stderr)
    print(f"   {sys.argv[0]} /Users | flamegraph.py --hash --countname=bytes > files.svg", file=sys.stderr)
    raise SystemExit(1)


def clean_path(path: str) -> str:
    path = path.replace("/", ";")
    path = re.sub(r"[^;.a-zA-Z0-9-]", "_", path)
    return re.sub(r"^;", "", path)


def main() -> int:
    if len(sys.argv) == 1 or sys.argv[1] in ("--help", "-h"):
        usage()
    filter_xdev = False
    xdev_id: int | None = None
    dirs: list[str] = []
    for arg in sys.argv[1:]:
        if arg == "--xdev":
            filter_xdev = True
        else:
            dirs.append(arg)
    for directory in dirs:
        for root, dirnames, filenames in os.walk(directory):
            entries = [root] + [os.path.join(root, name) for name in filenames]
            for path in entries:
                try:
                    st = os.lstat(path)
                except OSError:
                    continue
                if filter_xdev:
                    if xdev_id is None:
                        xdev_id = st.st_dev
                    elif xdev_id != st.st_dev:
                        if os.path.isdir(path):
                            dirnames[:] = []
                        continue
                print(f"{clean_path(path)} {st.st_size}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
