#!/usr/bin/env python3

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import time


def main() -> int:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("-u", dest="user")
    parser.add_argument("-r", dest="sample_count", type=int)
    parser.add_argument("-t", dest="sleep_time", type=float)
    args = parser.parse_args()
    if args.sample_count is None or args.sleep_time is None:
        print(f"Usage: {sys.argv[0]} [ -u user] -r sample_count -t sleep_time")
        return 0

    for _ in range(args.sample_count):
        if args.user:
            output = subprocess.check_output(["/usr/sysv/bin/ps", "-u", args.user], text=True, errors="replace")
            proc = re.findall(r"^\s*(\d+)", "\n".join(output.splitlines()[1:]), re.MULTILINE)
        else:
            proc = [entry for entry in os.listdir("/proc") if re.match(r"^[\d]+$", entry)]
        for pid in proc:
            result = subprocess.run(
                ["/usr/bin/procstack", pid],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                errors="replace",
            )
            sys.stdout.write(result.stdout)
        time.sleep(args.sleep_time)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
