#!/usr/bin/env python3
#
# hotcoldgraph.py	flame/cold stack grapher.
#
# EXPERIMENTAL: This is a work in progress, and may not work properly.
#
# Copyright 2013 Joyent, Inc.  All rights reserved.
# Copyright 2013 Brendan Gregg.  All rights reserved.
#
# CDDL HEADER START
#
# The contents of this file are subject to the terms of the
# Common Development and Distribution License (the "License").
# You may not use this file except in compliance with the License.
#
# You can obtain a copy of the license at usr/src/OPENSOLARIS.LICENSE
# or http://opensource.org/licenses/CDDL-1.0.
# See the License for the specific language governing permissions
# and limitations under the License.
#
# When distributing Covered Code, include this CDDL HEADER in each
# file and include the License file at usr/src/OPENSOLARIS.LICENSE.
# If applicable, add the following below this CDDL HEADER, with the
# fields enclosed by brackets "[]" replaced with your own identifying
# information: Portions Copyright [yyyy] [name of copyright owner]
#
# CDDL HEADER END
#
# 10-Sep-2011	Brendan Gregg	Created this.

from __future__ import annotations

import fileinput
import html
import random
import sys


def color(kind: str) -> str:
    if kind == "hot":
        return f"rgb({205 + random.randrange(50)},{random.randrange(230)},{random.randrange(55)})"
    if kind == "cold":
        return f"rgb({random.randrange(40)},{random.randrange(150)},{205 + random.randrange(50)})"
    return "rgb(0,0,0)"


def flow(nodes: dict[tuple[str, int, float, int], float], tmp: dict[tuple[str, int], float], a: str, b: str, ca: int, cb: int, v: float) -> int:
    left = a.split(",") if a else [""]
    right = b.split(",") if b else [""]
    len_a = len(left) - 1
    len_b = len(right) - 1
    depthmax = len_b
    i = 0
    while i <= len_a:
        if i > len_b or left[i] != right[i]:
            break
        i += 1
    len_same = 0 if ca != cb else i
    for idx in range(len_a, len_same - 1, -1):
        key = (left[idx], idx)
        if key in tmp:
            nodes[(left[idx], idx, v, ca)] = tmp[key]
            del tmp[key]
    for idx in range(len_same, len_b + 1):
        tmp[(right[idx], idx)] = v
    return depthmax


def main() -> int:
    fonttype = "Verdana"
    imagewidth = 1200
    frameheight = 16
    fontsize = 12
    minwidth = 0.1
    ypad1 = fontsize * 4
    ypad2 = fontsize * 2 + 10
    xpad = 10

    nodes: dict[tuple[str, int, float, int], float] = {}
    tmp: dict[tuple[str, int], float] = {}
    data = list(fileinput.input(encoding="utf-8"))
    laststack = ""
    lastcpu = 0
    time = 0.0
    depthmax = 0
    for line in sorted(data):
        parts = line.rstrip("\n").split()
        if len(parts) < 3:
            continue
        stack, cpu, samples = parts[0], int(parts[1]), float(parts[2])
        stack = "," + stack
        depthmax = max(depthmax, flow(nodes, tmp, laststack, stack, lastcpu, cpu, time))
        time += samples
        laststack = stack
        lastcpu = cpu
    depthmax = max(depthmax, flow(nodes, tmp, laststack, "", lastcpu, 0, time))
    if not time:
        raise SystemExit("ERROR: No stack counts found")

    widthpertime = (imagewidth - 2 * xpad) / time
    imageheight = (depthmax * frameheight) + ypad1 + ypad2
    out: list[str] = [
        '<?xml version="1.0" standalone="no"?>\n',
        '<!DOCTYPE svg PUBLIC "-//W3C//DTD SVG 1.1//EN" "http://www.w3.org/Graphics/SVG/1.1/DTD/svg11.dtd">\n',
        f'<svg version="1.1" width="{imagewidth}" height="{imageheight}" onload="init(evt)" viewBox="0 0 {imagewidth} {imageheight}" xmlns="http://www.w3.org/2000/svg" >\n',
        '<defs><linearGradient id="background" y1="0" y2="1" x1="0" x2="0"><stop stop-color="#eeeeee" offset="5%" /><stop stop-color="#eeeeb0" offset="95%" /></linearGradient></defs>\n',
        '<style type="text/css">rect[rx]:hover { stroke:black; stroke-width:1; }</style>\n',
        '<script type="text/ecmascript"><![CDATA[var details; function init(evt) { details = document.getElementById("details").firstChild; } function s(info) { details.nodeValue = info; } function c() { details.nodeValue = " "; }]]></script>\n',
        f'<rect x="0.0" y="0" width="{imagewidth}.0" height="{imageheight}.0" fill="url(#background)"  />\n',
        f'<text text-anchor="middle" x="{int(imagewidth / 2)}" y="{fontsize * 2}" font-size="{fontsize + 5}" font-family="{fonttype}" fill="rgb(0,0,0)" >Flame Graph</text>\n',
        f'<text text-anchor="left" x="{xpad}" y="{imageheight - (ypad2 / 2)}" font-size="{fontsize}" font-family="{fonttype}" fill="rgb(0,0,0)" >Function:</text>\n',
        f'<text text-anchor="left" x="{xpad + 60}" y="{imageheight - (ypad2 / 2)}" font-size="{fontsize}" font-family="{fonttype}" fill="rgb(0,0,0)" id="details" > </text>\n',
    ]

    for (func, depth, etime, cpu), stime in nodes.items():
        samples = etime - stime
        x1 = xpad + stime * widthpertime
        x2 = xpad + etime * widthpertime
        width = x2 - x1
        if width < minwidth:
            continue
        y1 = imageheight - ypad2 - (depth + 1) * frameheight + 1
        y2 = imageheight - ypad2 - depth * frameheight
        pct = (100 * samples) / time
        info = f"{func} ({samples:g} ms, {pct:.2f}%)" if func or depth else f"all ({samples:g} ms, 100%)"
        safe_info = html.escape(info, quote=True).replace("'", "&#39;")
        attrs = f"rx=\"2\" ry=\"2\" onmouseover=\"s('{safe_info}')\" onmouseout=\"c()\""
        out.append(f'<rect x="{x1:0.1f}" y="{y1}" width="{width:0.1f}" height="{y2 - y1:0.1f}" fill="{color("hot" if cpu else "cold")}" {attrs} />\n')
        if width > 50:
            chars = int(width / (0.7 * fontsize))
            text = func[:chars] + (".." if chars < len(func) else "")
            out.append(f'<text text-anchor="left" x="{x1 + 3}" y="{3 + (y1 + y2) / 2}" font-size="{fontsize}" font-family="{fonttype}" fill="rgb(0,0,0)" {attrs}>{html.escape(text)}</text>\n')
    out.append("</svg>\n")
    sys.stdout.write("".join(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
